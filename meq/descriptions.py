"""Fiche Excel des descriptions de questions : creation et lecture.

Une ligne par question d'une epreuve : le code de cours de la competence
evaluee (065420, 055410...), l'annee scolaire, le type de question
(facultatif) et le numero de question, avec la description affichee dans le
rapport (en-tete de la colonne, infobulle de chaque case). L'epreuve change chaque annee : une description ne vaut que pour
son annee scolaire.

Aucune donnee nominative : la fiche peut circuler librement.
"""
from __future__ import annotations

import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from .enseignants import _cle
from .lecture import ErreurLecture, _source
from .rapport import MATIERES

ONGLET = "Questions"
ENTETES = ("Code cours", "Année scolaire", "Type", "No question", "Description")
LARGEURS = (14, 16, 8, 12, 70)
LIGNES_ENTETE_MAX = 20
LONGUEUR_MAX = 200
ALIAS_COLONNES = {
    "code cours": "cours", "code de cours": "cours", "cours": "cours", "cd_cours": "cours",
    "annee scolaire": "annee", "annee": "annee", "an_epreu": "annee",
    "type": "type", "type de question": "type", "type_quest": "type",
    "no question": "no", "no": "no", "numero": "no", "question": "no", "no_quest": "no",
    "description": "description", "contenu": "description", "libelle": "description",
}
CONSIGNES = (
    "Une ligne par question : le code de cours de l'épreuve, l'année scolaire, le numéro de "
    "question et sa description.",
    "Code cours : celui de la compétence évaluée par l'épreuve (liste ci-dessous). « 065-420 » "
    "et « 65420 » sont acceptés.",
    "Année scolaire : « 2025-2026 » (ou « 2025-26 »). Une année seule désigne la passation de "
    "juin : 2026 = 2025-2026.",
    "Type : facultatif. Vide, la description vaut pour la question de ce numéro, quel que soit "
    "son type. À remplir (OB, DC, AD...) seulement si deux types partagent un même numéro.",
    "No question : le numéro du rapport par question (« Q3 »). « #3 », « Q3 » et « 3 » sont acceptés.",
    f"Description : courte, {LONGUEUR_MAX} caractères au plus (le surplus est coupé).",
    "L'épreuve change chaque année : remplissez une ligne par question ET par année.",
    "",
    "Exemple : 065420 | 2025-2026 | | 3 | Division de polynômes",
    "",
    "Codes de cours des épreuves :",
    *(f"{code} : {m['nom']} — {nom}" for m in MATIERES for code, nom in m["competences"]
      if code in m["exam"]),
    *(f"{m['parent']} : {m['nom']}" for m in MATIERES if not m["competences"]),
)


def _codes_epreuves() -> dict:
    """{code saisi: code de l'epreuve}. Un cours parent a epreuve unique
    renvoie a cette epreuve ; l'anglais (deux epreuves) exige le code exact."""
    codes = {}
    for m in MATIERES:
        for code in m["exam"]:
            codes[code] = code
        if len(m["exam"]) == 1:
            codes[m["parent"]] = m["exam"][0]
    return codes


def code_cours(valeur) -> str | None:
    """Code d'epreuve sur 6 chiffres, ou None. « 065-420 », 65420, « 065420 »."""
    chiffres = re.sub(r"\D", "", str(valeur if valeur is not None else "").split(".")[0])
    if not chiffres or len(chiffres) > 6:
        return None
    return _codes_epreuves().get(chiffres.zfill(6))


def annee_scolaire(valeur) -> int | None:
    """Millesime de septembre : « 2025-2026 », « 2025-26 », « 25-26 » -> 2025 ;
    une annee seule est celle de la passation de juin : 2026 -> 2025."""
    texte = str(valeur if valeur is not None else "").strip()
    m = re.fullmatch(r"(\d{2}|\d{4})\s*[-–/]\s*(\d{2}|\d{4})", texte)
    if m:
        debut = int(m.group(1))
        return debut + 2000 if debut < 100 else debut
    m = re.fullmatch(r"(\d{4})(?:\.0+)?", texte)
    if m:
        return int(m.group(1)) - 1
    return None


def numero(valeur) -> int | None:
    """« #3 », « Q3 », « 3 », 3.0 -> 3."""
    m = re.fullmatch(r"[#Qq\s]*(\d+)(?:\.0+)?", str(valeur if valeur is not None else "").strip())
    return int(m.group(1)) if m else None


def creer_modele(chemin, questions=(), existantes=None) -> None:
    """Ecrit la fiche. questions : [(code, annee, type, no)], vide pour une fiche
    vierge ; existantes : {(code, annee, type, no): description} deja connues."""
    existantes = existantes or {}
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = ONGLET
    ws.append(ENTETES)
    for i, (cellule, largeur) in enumerate(zip(ws[1], LARGEURS), start=1):
        cellule.font = Font(bold=True, color="FFFFFF")
        cellule.fill = PatternFill("solid", fgColor="4A5568")
        cellule.alignment = Alignment(vertical="center")
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = largeur
    ws.freeze_panes = "A2"
    for code, annee, type_q, no in questions:
        ws.append([code, f"{annee}-{annee + 1}", type_q or "", no,
                   existantes.get((code, annee, type_q or "", no))
                   or existantes.get((code, annee, "", no), "")])
    for rangee in ws.iter_rows(min_row=2, max_col=2):
        for cellule in rangee:
            cellule.number_format = "@"   # sinon Excel transforme 065420 en 65420

    consignes = wb.create_sheet("Consignes")
    consignes.column_dimensions["A"].width = 120
    for ligne in CONSIGNES:
        consignes.append([ligne])
    wb.active = 0
    wb.save(chemin)


def _colonnes(rangees) -> tuple[dict, int] | None:
    for no in range(1, LIGNES_ENTETE_MAX + 1):
        rangee = next(rangees, None)
        if rangee is None:
            return None
        trouve = {}
        for i, c in enumerate(rangee):
            champ = ALIAS_COLONNES.get(_cle(c))
            if champ and champ not in trouve:
                trouve[champ] = i
        if {"cours", "annee", "no", "description"} <= set(trouve):
            return trouve, no
    return None


def lire_modele(chemin) -> tuple[list[dict], list[str]]:
    """([{CD_COURS, ANNEE, TYPE_QUEST, NO_QUEST, DESCRIPTION}], [motifs des
    lignes ignorees]). TYPE_QUEST vaut "" quand le type n'est pas precise.
    Une meme cle repetee : la derniere ligne l'emporte."""
    chemin = Path(chemin)
    try:
        wb = openpyxl.load_workbook(_source(chemin, ""), read_only=True, data_only=True)
    except ErreurLecture:
        raise
    except Exception as e:
        raise ErreurLecture(f"{chemin.name} est illisible ({type(e).__name__}).") from None
    try:
        ws = wb[ONGLET] if ONGLET in wb.sheetnames else wb.worksheets[0]
        return lire_rangees(ws.iter_rows(values_only=True), chemin.name)
    finally:
        wb.close()


def _texte(v) -> str:
    """Cellule en texte ; vide pour None et NaN (table issue d'un CSV)."""
    return "" if v is None or v != v else str(v)


def lire_rangees(rangees, nom: str) -> tuple[list[dict], list[str]]:
    """Comme lire_modele, sur des rangees deja lues (en-tete compris) : une
    feuille, ou une table importee telle quelle d'un CSV de la fiche."""
    rangees = iter(rangees)
    entete = _colonnes(rangees)
    if entete is None:
        raise ErreurLecture(f"Colonnes introuvables dans {nom}. "
                            f"Attendu : {', '.join(ENTETES)}.")
    pos, no_entete = entete
    lignes: dict[tuple, dict] = {}
    ignorees: list[str] = []
    for no_ligne, rangee in enumerate(rangees, start=no_entete + 1):
        val = lambda champ: (_texte(rangee[pos[champ]])
                             if champ in pos and pos[champ] < len(rangee) else "")
        description = " ".join(val("description").split())
        if not description:
            continue
        code = code_cours(val("cours"))
        annee = annee_scolaire(val("annee"))
        no = numero(val("no"))
        type_q = val("type").strip().upper()
        if code is None:
            ignorees.append(f"Ligne {no_ligne} : code de cours « {val('cours')} » non reconnu.")
        elif annee is None:
            ignorees.append(f"Ligne {no_ligne} : année scolaire « {val('annee')} » illisible.")
        elif no is None:
            ignorees.append(f"Ligne {no_ligne} : numéro de question « {val('no')} » illisible.")
        else:
            lignes[(code, annee, type_q, no)] = {
                "CD_COURS": code, "ANNEE": annee, "TYPE_QUEST": type_q, "NO_QUEST": no,
                "DESCRIPTION": description[:LONGUEUR_MAX]}
    return list(lignes.values()), ignorees


def charger_dossier(dossier, motif: str = "*.xlsx") -> tuple[list[dict], list[str]]:
    """Toutes les fiches d'un dossier (motif glob), par ordre alphabetique ; une cle
    repetee d'un fichier a l'autre : le dernier fichier l'emporte. Un fichier
    illisible est signale dans les motifs et ignore."""
    dossier = Path(dossier)
    if not dossier.is_dir():
        return [], []
    lignes: dict[tuple, dict] = {}
    motifs: list[str] = []
    for fichier in sorted(dossier.glob(motif)):
        if fichier.name.startswith("~$"):   # verrou d'Excel
            continue
        try:
            trouvees, ignorees = lire_modele(fichier)
        except ErreurLecture as e:
            motifs.append(str(e))
            continue
        motifs += [f"{fichier.name}, {m[0].lower()}{m[1:]}" for m in ignorees]
        for l in trouvees:
            lignes[(l["CD_COURS"], l["ANNEE"], l["TYPE_QUEST"], l["NO_QUEST"])] = l
    return list(lignes.values()), motifs
