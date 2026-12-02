"""Reduit le payload complet a ce qu'un destinataire a le droit de voir.

Masquer un menu ne protege rien : tout ce qui est dans le payload se lit dans
la source de la page. Les autres ecoles et le reste de l'ecole sont donc
FUSIONNES avant le rendu, ce que permettent des statistiques additives.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict

from .rapport import CHAMPS, CHAMPS_PERM, CHAMPS_QUESTIONS



PART_MIN_COENSEIGNANT = 0.25


I = {c: i for i, c in enumerate(CHAMPS)}


IQ = {c: i for i, c in enumerate(CHAMPS_QUESTIONS)}


IP = {c: i for i, c in enumerate(CHAMPS_PERM)}


ECO_AUTRES = 0


# Code permanent d'eleve (4 lettres, 8 chiffres) : ne doit figurer dans aucun rapport.
CODE_PERMANENT = re.compile(r"\b[A-Z]{4}\d{8}\b")


_COPIES = {"ECO", "ANNEE", "CD_COURS", "COURS_PARENT", "DESCR_ABREG"}


_VIDES = {"GROUPE": "", "ENSEIGNANT": "", "ENSEIGNANT_ID": "", "NB_ENSEIGNANTS": 0,
          "ELEVES_JOINT": None, "ELEVES_MODERATION_JOINT": None}


_COPIES_Q = {"ECO", "ANNEE", "CD_COURS", "COURS_PARENT", "TYPE_QUEST", "NO_QUEST", "SCORE_MAX",
             "PASSATION", "CORRIGE"}


_VIDES_Q = {"GROUPE": "", "ENSEIGNANT": "", "ENSEIGNANT_ID": "", "NB_ENSEIGNANTS": 0}


def enseignants_par_cellule(lignes: list[dict], annee: int | None = None) -> tuple[dict, dict]:
    """({cellule: enseignants}, {(ecole, id): nom}) pour l'annee exportee
    (None : toutes les annees)."""
    porteurs: dict[tuple, set] = defaultdict(set)
    noms: dict[tuple, str] = {}
    for r in lignes:
        if annee is not None and int(r["ANNEE"]) != annee:
            continue
        eco = int(r["ECO"])
        cle = (eco, int(r["ANNEE"]), str(r["CD_COURS"]).strip(), r["GROUPE"])
        majoritaire = r.get("ENSEIGNANT_ID") or ""
        if majoritaire:
            porteurs[cle].add(majoritaire)
            noms[(eco, majoritaire)] = r.get("ENSEIGNANT") or ""
        tous = json.loads(r["ENSEIGNANTS"]) if r.get("ENSEIGNANTS") else []
        total = sum(c for _, _, c in tous)
        for ens_id, nom, c in tous:
            if total and c / total >= PART_MIN_COENSEIGNANT:
                porteurs[cle].add(ens_id)
                noms[(eco, ens_id)] = nom
    return dict(porteurs), noms


def fusionner(cellules: list, eco) -> list:
    """Une cellule anonyme par (annee, cours), sous l'ECO donne."""
    lots: dict[tuple, list] = defaultdict(list)
    for c in cellules:
        lots[(c[I["ANNEE"]], c[I["CD_COURS"]])].append(c)
    sortie = []
    for lot in lots.values():
        s = [None] * len(CHAMPS)
        for champ, i in I.items():
            if champ in _COPIES:
                s[i] = lot[0][i]
            elif champ in _VIDES:
                s[i] = _VIDES[champ]
            elif champ.startswith("HIST_"):
                h: dict = defaultdict(int)
                for c in lot:
                    for v, n in c[i] or []:
                        h[v] += n
                s[i] = [[v, n] for v, n in sorted(h.items())] or None
            else:
                vals = [c[i] for c in lot if c[i] is not None]
                s[i] = sum(vals) if vals else None
        s[I["ECO"]] = eco
        sortie.append(s)
    return sortie


def fusionner_questions(cellules: list, eco) -> list:
    """Une cellule anonyme par (annee, cours, type, question, bareme, passation).

    La passation reste dans la cle : chacune a son corrige (CORRIGE copie)."""
    lots: dict[tuple, list] = defaultdict(list)
    for c in cellules:
        lots[tuple(c[IQ[k]] for k in ("ANNEE", "CD_COURS", "TYPE_QUEST",
                                       "NO_QUEST", "SCORE_MAX", "PASSATION"))].append(c)
    sortie = []
    for lot in lots.values():
        s = [None] * len(CHAMPS_QUESTIONS)
        for champ, i in IQ.items():
            if champ in _COPIES_Q:
                s[i] = lot[0][i]
            elif champ in _VIDES_Q:
                s[i] = _VIDES_Q[champ]
            elif champ == "DISTRIB":
                d: dict = defaultdict(int)
                for c in lot:
                    for k, n in (c[i] or {}).items():
                        d[k] += n
                s[i] = dict(sorted(d.items())) or None
            else:
                vals = [c[i] for c in lot if c[i] is not None]
                s[i] = sum(vals) if vals else None
        s[IQ["ECO"]] = eco
        sortie.append(s)
    return sortie


def codes_matiere(m: dict) -> set:
    """Codes du cours et de ses competences."""
    return {m["parent"]} | {c for c, _ in m["competences"]}


def _liste(m) -> list:
    """Une matiere, ou une liste de matieres, en liste."""
    return list(m) if isinstance(m, (list, tuple)) else [m]


def _codes(m) -> set:
    """Codes de cours d'une matiere ou d'une liste de matieres."""
    return set().union(*(codes_matiere(x) for x in _liste(m)))


class Contexte:
    """Le payload complet d'une variante, et ce qu'il faut pour le reduire.

    annee : l'annee exportee, ou None pour toutes les annees du payload (un
    fichier qui garde son menu Annee). Partout ou une methode prend `m`, elle
    accepte une matiere ou une liste de matieres (un fichier qui en reunit
    plusieurs garde son menu Matiere)."""

    def __init__(self, payload: dict, porteurs: dict, noms_ens: dict, annee: int | None = None):
        self.payload = payload
        self.porteurs = porteurs
        self.noms_ens = noms_ens
        self.annee = annee

    def _de_l_annee(self, annee) -> bool:
        return self.annee is None or annee == self.annee

    def _porteurs(self, eco, annee, cours, groupe) -> set:
        return self.porteurs.get((eco, annee, str(cours).strip(), groupe), set())

    def _du_cours(self, m):
        codes = _codes(m)
        cel = [c for c in self.payload["cellules"]
               if self._de_l_annee(c[I["ANNEE"]]) and c[I["CD_COURS"]] in codes]
        celq = [c for c in self.payload["cellules_questions"]
                if self._de_l_annee(c[IQ["ANNEE"]]) and c[IQ["CD_COURS"]] in codes]
        return cel, celq

    def _criteres_du_cours(self, m) -> list:
        """Cellules par critere : meme forme que les cellules par question."""
        codes = _codes(m)
        return [c for c in self.payload.get("cellules_criteres") or []
                if self._de_l_annee(c[IQ["ANNEE"]]) and c[IQ["CD_COURS"]] in codes]

    def _repartir_q(self, celq, eco, ens_id, nom) -> tuple[list, list, list]:
        """(siennes, reste de l'ecole, autres ecoles) de cellules par question
        ou par critere ; les siennes prennent l'enseignant du fichier."""
        siensq, resteq, autresq = [], [], []
        for c in celq:
            if c[IQ["ECO"]] != eco:
                autresq.append(c)
            elif ens_id in (self._porteurs(eco, c[IQ["ANNEE"]], c[IQ["CD_COURS"]], c[IQ["GROUPE"]])
                            or {c[IQ["ENSEIGNANT_ID"]]}):
                c = list(c)
                c[IQ["ENSEIGNANT_ID"]], c[IQ["ENSEIGNANT"]] = ens_id, nom
                siensq.append(c)
            else:
                resteq.append(c)
        return siensq, resteq, autresq

    def _perms(self, m, eco, ens_id: str | None = None) -> list:
        codes = _codes(m)
        return [p for p in self.payload["cellules_perm"]
                if p[IP["ECO"]] == eco and self._de_l_annee(p[IP["ANNEE"]])
                and p[IP["CD_COURS"]] in codes
                and (ens_id is None or p[IP["ENSEIGNANT_ID"]] == ens_id)]

    def _cadre(self, m, eco, siens, cellules, cellules_q, perms, cellules_c=()) -> dict:
        """Payload reduit. `siens` : les cellules du destinataire. Sans annee
        fixee, le fichier ne garde que les annees et les matieres ou il en a :
        ailleurs, il n'y aurait que les reperes (reste de l'ecole, CSSL)."""
        nom = next((e["nom"] for e in self.payload["ecoles"] if e["id"] == eco), f"École {eco}")
        matieres = _liste(m)
        cellules_c = list(cellules_c)
        if self.annee is not None:
            annees = [self.annee]
        else:
            annees = sorted({c[I["ANNEE"]] for c in siens})
            garder = set(annees)
            cellules = [c for c in cellules if c[I["ANNEE"]] in garder]
            cellules_q = [c for c in cellules_q if c[IQ["ANNEE"]] in garder]
            cellules_c = [c for c in cellules_c if c[IQ["ANNEE"]] in garder]
            perms = [p for p in perms if p[IP["ANNEE"]] in garder]
            codes_siens = {c[I["CD_COURS"]] for c in siens}
            matieres = [x for x in matieres if codes_matiere(x) & codes_siens] or matieres
        codes = set().union(*(codes_matiere(x) for x in matieres))
        return {"cellules": cellules, "cellules_questions": cellules_q,
                "cellules_criteres": cellules_c,
                "cellules_perm": perms, "ecoles": [{"id": eco, "nom": nom}],
                "annees": annees, "matieres": matieres,
                "descriptions": [d for d in self.payload.get("descriptions", [])
                                 if d[0] in codes and d[1] in annees]}

    def enseignant(self, m, eco: int, ens_id: str) -> dict:
        cel, celq = self._du_cours(m)
        nom = self.noms_ens.get((eco, ens_id), "")
        siens, reste, autres = [], [], []
        for c in cel:
            if c[I["ECO"]] != eco:
                autres.append(c)
            elif ens_id in self._porteurs(eco, c[I["ANNEE"]], c[I["CD_COURS"]], c[I["GROUPE"]]):
                c = list(c)
                c[I["ENSEIGNANT_ID"]], c[I["ENSEIGNANT"]] = ens_id, nom
                siens.append(c)
            else:
                reste.append(c)
        siensq, resteq, autresq = self._repartir_q(celq, eco, ens_id, nom)
        siensc, restec, autresc = self._repartir_q(self._criteres_du_cours(m), eco, ens_id, nom)
        return self._cadre(
            m, eco, siens,
            siens + fusionner(reste, eco) + fusionner(autres, ECO_AUTRES),
            siensq + fusionner_questions(resteq, eco) + fusionner_questions(autresq, ECO_AUTRES),
            self._perms(m, eco, ens_id),
            siensc + fusionner_questions(restec, eco) + fusionner_questions(autresc, ECO_AUTRES))

    def ecole(self, m, eco: int, detail: bool = False) -> dict:
        """Rapport d'une ecole. Sans `detail`, ses cellules perdent groupe et
        enseignant et ses questions sont fusionnees en une ligne. Avec
        `detail`, elles les gardent (vues « Par groupe » et « Par enseignant »
        du fichier, test de permutation compris) ; seules les listes nominatives
        de moderation restent retirees. Les autres ecoles sont fusionnees
        dans les deux cas."""
        cel, celq = self._du_cours(m)
        vides = ("ELEVES_MODERATION_JOINT",) if detail else (
            "GROUPE", "ENSEIGNANT", "ENSEIGNANT_ID", "NB_ENSEIGNANTS", "ELEVES_MODERATION_JOINT")
        siens, autres = [], []
        for c in cel:
            if c[I["ECO"]] != eco:
                autres.append(c)
                continue
            c = list(c)
            for champ in vides:
                c[I[champ]] = _VIDES[champ]
            siens.append(c)
        def reduire_q(lot):
            siensq = [c for c in lot if c[IQ["ECO"]] == eco]
            return ((siensq if detail else fusionner_questions(siensq, eco))
                    + fusionner_questions([c for c in lot if c[IQ["ECO"]] != eco], ECO_AUTRES))
        return self._cadre(
            m, eco, siens,
            siens + fusionner(autres, ECO_AUTRES),
            reduire_q(celq),
            self._perms(m, eco) if detail else [],
            reduire_q(self._criteres_du_cours(m)))

    def _ids_enseignants(self, cel, eco) -> set:
        ids = set()
        for c in cel:
            if c[I["ECO"]] == eco:
                ids |= self._porteurs(eco, c[I["ANNEE"]], c[I["CD_COURS"]], c[I["GROUPE"]])
        return ids

    def enseignants_de(self, m, eco: int) -> list[str]:
        cel, _ = self._du_cours(m)
        return sorted((i for i in self._ids_enseignants(cel, eco) if self.noms_ens.get((eco, i))),
                      key=lambda i: self.noms_ens[(eco, i)])

    def matieres_de(self, matieres: list, eco: int, ens_id: str | None = None) -> list:
        """Matieres (dans l'ordre de `matieres`) ou l'ecole — ou, avec
        `ens_id`, cet enseignant — a au moins une cellule."""
        sortie = []
        for m in matieres:
            cel, _ = self._du_cours(m)
            if ens_id is None:
                if any(c[I["ECO"]] == eco for c in cel):
                    sortie.append(m)
            elif ens_id in self._ids_enseignants(cel, eco):
                sortie.append(m)
        return sortie

    def sans_enseignant(self, m, eco: int) -> list[tuple[str, str, int]]:
        cel, _ = self._du_cours(m)
        # Le cours parent d'une matiere a competences double ses competences :
        # seules ces dernieres comptent.
        parents = {x["parent"] for x in _liste(m) if x["competences"]}
        return sorted(
            (c[I["CD_COURS"]], c[I["GROUPE"]], c[I["N_FINAL"]] or 0)
            for c in cel
            if c[I["ECO"]] == eco and c[I["CD_COURS"]] not in parents
            and not any(self.noms_ens.get((eco, i))
                        for i in self._porteurs(eco, c[I["ANNEE"]], c[I["CD_COURS"]], c[I["GROUPE"]])))


def differe_g85(red: dict, red_g85: dict) -> bool:
    """La bascule des groupes exclus change-t-elle ce fichier ?"""
    return (red["cellules"] != red_g85["cellules"]
            or red["cellules_questions"] != red_g85["cellules_questions"]
            or red.get("cellules_criteres") != red_g85.get("cellules_criteres"))


def a_absents(red: dict) -> bool:
    """Ce fichier compte-t-il un absent a l'epreuve ?"""
    return any(c[I[f"N_{p}_ABS"]] for c in red["cellules"] for p in ("BRUT", "MODR", "FINAL"))


def noms_enseignants(red: dict) -> set:
    """Noms d'enseignants portes par un payload reduit."""
    return ({c[I["ENSEIGNANT"]] for c in red["cellules"] if c[I["ENSEIGNANT"]]}
            | {c[IQ["ENSEIGNANT"]] for c in red["cellules_questions"] if c[IQ["ENSEIGNANT"]]}
            | {c[IQ["ENSEIGNANT"]] for c in red.get("cellules_criteres") or []
               if c[IQ["ENSEIGNANT"]]})


def noms_eleves(cellules: list) -> set:
    """Noms d'eleves presents dans des cellules."""
    noms = set()
    for c in cellules:
        for champ in ("ELEVES_JOINT", "ELEVES_MODERATION_JOINT"):
            for pt in c[I[champ]] or []:
                noms.add(pt[0])
    return noms


def verifier_fichier(html: str, permis_eleves: set, tous_eleves: set,
                     permis_ens: set, tous_ens: set) -> list[str]:
    """Noms (et codes permanents) presents dans le fichier sans y avoir droit."""
    fuites = ["code permanent"] if CODE_PERMANENT.search(html) else []
    for nom in sorted(tous_eleves - permis_eleves):
        if json.dumps(nom, ensure_ascii=False) in html:
            fuites.append(f"élève {nom}")
    for nom in sorted(tous_ens - permis_ens):
        if nom and json.dumps(nom, ensure_ascii=False) in html:
            fuites.append(f"enseignant {nom}")
    return fuites


def nom_fichier(texte: str) -> str:
    """Texte utilisable comme nom de fichier."""
    return re.sub(r'[<>:"/\\|?*]+', "-", texte).strip(" .")
