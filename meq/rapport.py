"""Rendu du rapport HTML : un seul fichier autonome, sans bibliotheque externe."""
from __future__ import annotations

import datetime
import json
from pathlib import Path

from .calculs import SEUIL_ECART_POIDS, SEUIL_TRANCHES

APP_VERSION = "1.0.0"
ASSETS = Path(__file__).parent / "assets"



def safe_json_for_script(data) -> str:
    """JSON sur a inserer dans une balise script."""
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return (
        payload
        .replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


# competences : dans l'ordre du programme (C1, C2, C3) — l'ordre d'affichage.
# ponderations : {code: [numero, % du resultat]}, affiche « C1 · Resoudre (30 %) ».
# Le numero est explicite, pas deduit du code : en ST/ATS, Pratique (420) est C1.
MATIERES = [
    {
        "cle": "cst", "nom": "Mathématique — CST (4e sec.)",
        "parent": "063414",
        "competences": [("063410", "Résoudre"), ("063420", "Utiliser")],
        "ponderations": {"063410": ["C1", 30], "063420": ["C2", 70]},
        "exam": ["063420"],
    },
    {
        "cle": "sn", "nom": "Mathématique — SN (4e sec.)",
        "parent": "065426",
        "competences": [("065410", "Résoudre"), ("065420", "Utiliser")],
        "ponderations": {"065410": ["C1", 30], "065420": ["C2", 70]},
        "exam": ["065420"],
    },
    {
        "cle": "ts", "nom": "Mathématique — TS (4e sec.)",
        "parent": "064426",
        "competences": [("064410", "Résoudre"), ("064420", "Utiliser")],
        "ponderations": {"064410": ["C1", 30], "064420": ["C2", 70]},
        "exam": ["064420"],
    },
    {
        "cle": "st", "nom": "Science et technologie (4e sec.)",
        "parent": "055444",
        "competences": [("055420", "Pratique"), ("055410", "Théorie")],
        "ponderations": {"055420": ["C1", 40], "055410": ["C2", 60]},
        "exam": ["055410"],
    },
    {
        "cle": "ats", "nom": "Applications technologiques et scientifiques (4e sec.)",
        "parent": "057416",
        "competences": [("057420", "Pratique"), ("057410", "Théorie")],
        "ponderations": {"057420": ["C1", 40], "057410": ["C2", 60]},
        "exam": ["057410"],
    },
    {
        "cle": "histoire", "nom": "Histoire du Québec et du Canada (4e sec.)",
        "parent": "085404",
        "competences": [],
        "exam": ["085404"],
    },
    {
        "cle": "francais", "nom": "Français, langue d'enseignement (5e sec.)",
        "parent": "132506",
        "competences": [("132510", "Lire"), ("132520", "Écrire"),
                        ("132530", "Communiquer")],
        "ponderations": {"132510": ["C1", 40], "132520": ["C2", 50], "132530": ["C3", 10]},
        "exam": ["132520"],
    },
    {
        "cle": "anglais", "nom": "Anglais, langue seconde (5e sec.)",
        "parent": "134504",
        "competences": [("134510", "Communiquer"), ("134520", "Comprendre"),
                        ("134530", "Écrire")],
        "ponderations": {"134510": ["C1", 40], "134520": ["C2", 30], "134530": ["C3", 30]},
        "exam": ["134510", "134530"],
    },
    {
        "cle": "anglais_enr", "nom": "Anglais, langue seconde — enrichi (5e sec.)",
        "parent": "136506",
        "competences": [("136530", "Communiquer"), ("136540", "Comprendre"),
                        ("136550", "Écrire")],
        "ponderations": {"136530": ["C1", 34], "136540": ["C2", 33], "136550": ["C3", 33]},
        "exam": ["136540", "136550"],
    },
]


SEUIL_PASSAGE = 60


SEUIL_SANS_RISQUE = 70


N_MIN_AFFICHAGE = 5


CHAMPS = [
    "ECO", "ANNEE", "CD_COURS", "COURS_PARENT", "DESCR_ABREG",
    "GROUPE", "ENSEIGNANT", "ENSEIGNANT_ID", "NB_ENSEIGNANTS",
    "N_BRUT", "SOM_BRUT", "SOMCAR_BRUT", "HIST_BRUT",
    "N_MODR", "SOM_MODR", "SOMCAR_MODR", "HIST_MODR",
    "N_MEQ", "SOM_MEQ", "SOMCAR_MEQ", "HIST_MEQ",
    "N_FINAL", "SOM_FINAL", "SOMCAR_FINAL", "HIST_FINAL",
    "N_MODERATION", "SOM_MODERATION", "SOMCAR_MODERATION", "HIST_MODERATION",
    "N_TRIPLE", "SOM_B", "SOM_M", "SOM_Q",
    "SOM_BB", "SOM_MM", "SOM_QQ", "SOM_BM", "SOM_BQ", "SOM_MQ",
    "ELEVES_JOINT", "ELEVES_MODERATION_JOINT",
    "N_BRUT_ABS", "SOM_BRUT_ABS", "SOMCAR_BRUT_ABS", "HIST_BRUT_ABS",
    "N_MODR_ABS", "SOM_MODR_ABS", "SOMCAR_MODR_ABS", "HIST_MODR_ABS",
    "N_FINAL_ABS", "SOM_FINAL_ABS", "SOMCAR_FINAL_ABS", "HIST_FINAL_ABS",
    "N_POIDS", "SOM_POIDS_FB", "SOM_POIDS_MB", "SOM_POIDS_EB2",
    "N_POIDS_ELEVE", "SOM_POIDS_ELEVE", "SOMCAR_POIDS_ELEVE", "HIST_POIDS_ELEVE",
    "N_ECART_FINAL", "SOM_ECART_FINAL", "SOMCAR_ECART_FINAL", "HIST_ECART_FINAL",
]


# Poids officiel de l'epreuve dans le resultat final : le scenario de base
# auquel se compare le poids reel de l'examen.
POIDS_EXAMEN = 0.5


_CHAMPS_JSON = {"HIST_BRUT", "HIST_MODR", "HIST_MEQ", "HIST_FINAL",
                "HIST_MODERATION", "ELEVES_JOINT", "ELEVES_MODERATION_JOINT",
                "HIST_BRUT_ABS", "HIST_MODR_ABS", "HIST_FINAL_ABS",
                "HIST_POIDS_ELEVE", "HIST_ECART_FINAL"}


CHAMPS_QUESTIONS = [
    "ECO", "ANNEE", "CD_COURS", "COURS_PARENT",
    "GROUPE", "ENSEIGNANT", "ENSEIGNANT_ID", "NB_ENSEIGNANTS",
    "TYPE_QUEST", "NO_QUEST", "SCORE_MAX", "N", "SOM", "SOMCAR",
    # Infobulle par question : passation, bonne lettre (choix multiples) et
    # distribution additive des reponses — voir calculs._cle_distribution.
    "PASSATION", "CORRIGE", "DISTRIB",
]


# Libelles par defaut des criteres de correction, {code d'epreuve: {code: libelle}}.
# Une ligne de la fiche des descriptions (No question = code du critere) les
# remplace pour son annee. 42 et 43 sont des nombres d'erreurs (le rapport le
# reconnait aux cotes, pas au libelle). Libelles et ponderations de la grille
# ministerielle (cinq criteres cotes A a E); les regroupements 30 et 40 sont
# ceux de l'export. Chaque libelle est une paire [abrege, complet] : l'abrege
# titre la colonne, le complet s'affiche au survol et dans l'infobulle.
LIBELLES_CRITERES = {
    "132520": {
        "30": ["Contenu et organisation", "Contenu et organisation"],
        "31": ["Adaptation (30 %)", "Adaptation à la situation de communication (30 %)"],
        "32": ["Cohérence (20 %)", "Cohérence du texte (20 %)"],
        "40": ["Langue", "Langue"],
        "41": ["Vocabulaire (5 %)", "Vocabulaire approprié (5 %)"],
        "42": ["Syntaxe et ponct. (25 %)", "Construction de phrases et ponctuation (25 %)"],
        "43": ["Orthographe (20 %)", "Orthographe d'usage et grammaticale (20 %)"],
    },
}


CHAMPS_PERM = [
    "ECO", "ANNEE", "CD_COURS", "ENSEIGNANT_ID", "TYPE_QUEST", "NO_QUEST",
    "N", "ECART", "P", "Q",
]


SEUIL_SIGNIF = 0.05


TITRE_DEFAUT = "Épreuves ministérielles — rapport détaillé"


def _decoder(valeur, champ):
    """Decode les champs stockes en JSON."""
    if champ not in _CHAMPS_JSON:
        return valeur
    if not valeur:
        return None
    if isinstance(valeur, (list, dict)):
        return valeur
    try:
        return json.loads(valeur)
    except (TypeError, ValueError):
        return None


def _cellules_comme_questions(rows, codes_connus, exiger_bareme: bool) -> tuple[list, int]:
    """Lignes de calculs (questions ou criteres) en cellules CHAMPS_QUESTIONS."""
    cellules, ignorees = [], 0
    i_distrib = CHAMPS_QUESTIONS.index("DISTRIB")
    for r in rows or []:
        code = str(r.get("CD_COURS") or "").strip()
        if code not in codes_connus:
            ignorees += 1
            continue
        try:
            eco = int(r["ECO"])
            annee = int(r["ANNEE"])
        except (TypeError, ValueError, KeyError):
            ignorees += 1
            continue
        if exiger_bareme and not r.get("SCORE_MAX"):
            ignorees += 1
            continue
        ligne = [r.get(c) for c in CHAMPS_QUESTIONS]
        if isinstance(ligne[i_distrib], str):
            try:
                ligne[i_distrib] = json.loads(ligne[i_distrib]) or None
            except ValueError:
                ligne[i_distrib] = None
        ligne[CHAMPS_QUESTIONS.index("ECO")] = eco
        ligne[CHAMPS_QUESTIONS.index("ANNEE")] = annee
        cellules.append(ligne)
    return cellules, ignorees


def build_payloads(rows: list[dict], rows_questions: list[dict] | None = None,
                   rows_perm: list[dict] | None = None, matieres: list | None = None,
                   descriptions: list[dict] | None = None,
                   rows_criteres: list[dict] | None = None) -> dict:
    """Charge utile du rapport, a partir des lignes de calculs.py.

    matieres : sous-ensemble de MATIERES a retenir (defaut : toutes). Un cours
    hors de cette liste est ecarte, comme un cours inconnu.
    descriptions : lignes de descriptions.lire_modele() (CD_COURS, ANNEE,
    TYPE_QUEST, NO_QUEST, DESCRIPTION), affichees dans l'analyse par question.
    rows_criteres : calculs.aggreger_criteres(), l'analyse par critere.
    """
    matieres = MATIERES if matieres is None else matieres
    codes_connus = set()
    for m in matieres:
        codes_connus.add(m["parent"])
        codes_connus |= {c for c, _ in m["competences"]}

    cellules = []
    ecoles: dict = {}
    annees = set()
    ignorees = 0

    for r in rows:
        code = str(r.get("CD_COURS") or "").strip()
        if code not in codes_connus:
            ignorees += 1
            continue
        try:
            eco = int(r["ECO"])
            annee = int(r["ANNEE"])
        except (TypeError, ValueError, KeyError):
            ignorees += 1
            continue

        annees.add(annee)
        if eco not in ecoles:
            ecoles[eco] = str(r.get("NOM_ECO") or "").strip() or f"École {eco}"

        cellules.append([_decoder(r.get(c), c) for c in CHAMPS])

    cellules_questions, ignorees_questions = _cellules_comme_questions(
        rows_questions, codes_connus, exiger_bareme=True)
    cellules_criteres, _ = _cellules_comme_questions(
        rows_criteres, codes_connus, exiger_bareme=False)
    i_type = CHAMPS_QUESTIONS.index("TYPE_QUEST")
    for c in cellules_criteres:
        c[i_type] = str(c[i_type] or "")

    cellules_perm = []
    for r in rows_perm or []:
        code = str(r.get("CD_COURS") or "").strip()
        if code not in codes_connus:
            continue
        try:
            eco = int(r["ECO"])
            annee = int(r["ANNEE"])
        except (TypeError, ValueError, KeyError):
            continue
        ligne = [r.get(c) for c in CHAMPS_PERM]
        ligne[CHAMPS_PERM.index("ECO")] = eco
        ligne[CHAMPS_PERM.index("ANNEE")] = annee
        cellules_perm.append(ligne)

    # [code, annee, type ("" = tous), no, texte] : aucune donnee nominative.
    lignes_descriptions = []
    for r in descriptions or []:
        code = str(r.get("CD_COURS") or "").strip()
        texte = str(r.get("DESCRIPTION") or "").strip()
        try:
            annee, no = int(r["ANNEE"]), int(r["NO_QUEST"])
        except (TypeError, ValueError, KeyError):
            continue
        if code in codes_connus and texte:
            lignes_descriptions.append(
                [code, annee, str(r.get("TYPE_QUEST") or "").strip().upper(), no, texte])

    return {
        "cellules": cellules,
        "cellules_questions": cellules_questions,
        "cellules_criteres": cellules_criteres,
        "cellules_perm": cellules_perm,
        "descriptions": lignes_descriptions,
        "ecoles": [{"id": e, "nom": n} for e, n in sorted(ecoles.items())],
        "annees": sorted(annees),
        "matieres": matieres,
        "ignorees": ignorees,
        "ignorees_questions": ignorees_questions,
    }


def _esc_html(texte: str) -> str:
    """Echappe un texte pour le HTML."""
    return (texte.replace("&", "&amp;").replace("<", "&lt;")
                 .replace(">", "&gt;").replace('"', "&quot;"))


NOTE_SOURCE_DEFAUT = ("rapports Charlemagne du ministère, agrégés au grain école × année scolaire × "
                      "cours × groupe.")


def build_html(payloads: dict, questions_disponibles: bool = False,
               payloads_g85: dict | None = None, export: dict | None = None,
               nom_css: str = "Centre de services", groupes_exclus=(),
               noms_courts: dict | None = None,
               libelles_groupes: dict | None = None,
               seuil_sans_risque: int = SEUIL_SANS_RISQUE,
               cibles: dict | None = None, nom_cible: str = "cible",
               objectifs_passage: dict | None = None,
               objectifs_sans_risque: dict | None = None,
               notes: dict | None = None, assets: dict | None = None,
               version: str = APP_VERSION, rapport_filtre: str | None = None) -> str:
    """Rend le rapport.

    payloads_g85 : variante incluant les groupes exclus.
    export : None pour le rapport du centre de services (menus complets), sinon
    {"type": "enseignant"|"ecole", "ecole", "enseignant", "titre", "g85", "absents",
    "detail"}. Il fige les menus ; la confidentialite vient des payloads, deja
    reduits. "detail" (export ecole) : le payload garde groupes et enseignants
    (Contexte.ecole(detail=True)), et le menu de vue propose « Resultats
    combines », « Par groupe » et « Par enseignant ».
    libelles_groupes : {numero de groupe: libelle affiche}, ex. {"85": "École maison"}.

    Reglages propres a un centre de services (les valeurs par defaut donnent le
    rapport de l'outil public) :
      seuil_sans_risque : seuil de la « zone sans risque », en %.
      cibles : {cle de matiere: % vise} sur la zone sans risque, libellee nom_cible.
      objectifs_passage : % vise sur la note de passage, par ecole :
        {eco: %} (toutes matieres) ou {eco: {cle de matiere: %}}.
      objectifs_sans_risque : idem sur la zone sans risque, affiche a cote
        de la cible `cibles`.
      notes : HTML des notes methodologiques — "source" (remplace la source par
        defaut), "sommaire" (ajoute a la note Sommaire), "cibles" (un <li> de plus),
        "groupes_exclus" (libelle de la case a cocher des groupes exclus),
        "note_groupes_exclus" (phrase des notes sur les groupes exclus).
      assets : {nom de fichier: texte} remplacant styles.css, partage.css,
        export.css ou export.js (pour un rapport integre a une autre suite).
      version : numero affiche au pied du rapport.
      rapport_filtre : cle du rapport chez un hote qui sait generer un fichier
        filtre (ecole, enseignant, matiere) ; la page expose alors ses filtres
        courants dans window.RAPPORT_FILTRE. None (defaut, outil public) :
        rien n'est expose, et aucun bouton n'apparait.
    """
    payloads_g85 = payloads_g85 or payloads
    notes = notes or {}
    assets = assets or {}
    lire = lambda nom: assets[nom] if nom in assets else (ASSETS / nom).read_text(encoding="utf-8")
    groupes = ", ".join(sorted(groupes_exclus))

    html = lire("gabarit.html")
    for cle, valeur in (
        ("__NOTE_GROUPES_EXCLUS__", notes.get("note_groupes_exclus") or (
            f"Les groupes <strong>{_esc_html(groupes)}</strong> sont exclus par défaut&nbsp;; "
            "la case à cocher du bandeau les réintègre. " if groupes else "")),
        ("__NOM_CSS__", _esc_html(nom_css)),
        ("__NOTE_SOURCE__", notes.get("source", NOTE_SOURCE_DEFAUT)),
        ("__NOTE_SOMMAIRE__", notes.get("sommaire", "")),
        ("__NOTE_CIBLES__", notes.get("cibles", "")),
        ("__LIBELLE_GROUPES_EXCLUS__",
         notes.get("groupes_exclus", f"Inclure les groupes exclus ({_esc_html(groupes)})")),
        ("__GROUPES_EXCLUS__", _esc_html(groupes)),
        ("__STYLE_GROUPES_EXCLUS__", "" if groupes else ' style="display:none"'),
        ("__NOMS_COURTS_JSON__", safe_json_for_script(noms_courts or {})),
        ("__LIBELLES_GROUPES_JSON__", safe_json_for_script(
            {str(k): v for k, v in (libelles_groupes or {}).items()})),
        ("__TITRE__", _esc_html((export or {}).get("titre") or TITRE_DEFAUT)),
        ("__EXPORT_MODE_JSON__", safe_json_for_script(export)),
        ("__RAPPORT_FILTRE_JSON__", safe_json_for_script(rapport_filtre)),
        ("__CSS_TEXT__", lire("styles.css")),
        ("__CSS_PARTAGE__", lire("partage.css")),
        ("__EXPORT_CSS__", lire("export.css")),
        ("__EXPORT_JS__", lire("export.js")),
        ("__CELLULES_JSON__", safe_json_for_script(payloads["cellules"])),
        ("__CELLULES_G85_JSON__", safe_json_for_script(payloads_g85["cellules"])),
        ("__CELLULES_QUESTIONS_JSON__", safe_json_for_script(payloads.get("cellules_questions") or [])),
        ("__CELLULES_QUESTIONS_G85_JSON__", safe_json_for_script(payloads_g85.get("cellules_questions") or [])),
        ("__CHAMPS_QUESTIONS_JSON__", safe_json_for_script(CHAMPS_QUESTIONS)),
        ("__CELLULES_CRITERES_JSON__", safe_json_for_script(payloads.get("cellules_criteres") or [])),
        ("__CELLULES_CRITERES_G85_JSON__", safe_json_for_script(payloads_g85.get("cellules_criteres") or [])),
        ("__LIBELLES_CRITERES_JSON__", safe_json_for_script(LIBELLES_CRITERES)),
        ("__CELLULES_PERM_JSON__", safe_json_for_script(payloads.get("cellules_perm") or [])),
        ("__CHAMPS_PERM_JSON__", safe_json_for_script(CHAMPS_PERM)),
        ("__DESCRIPTIONS_JSON__", safe_json_for_script(payloads.get("descriptions") or [])),
        ("__SEUIL_SIGNIF_JSON__", safe_json_for_script(SEUIL_SIGNIF)),
        ("__ECOLES_JSON__", safe_json_for_script(payloads["ecoles"])),
        ("__ANNEES_JSON__", safe_json_for_script(payloads["annees"])),
        ("__MATIERES_JSON__", safe_json_for_script(payloads["matieres"])),
        ("__CHAMPS_JSON__", safe_json_for_script(CHAMPS)),
        ("__SEUIL_PASSAGE_JSON__", safe_json_for_script(SEUIL_PASSAGE)),
        ("__SEUIL_SANS_RISQUE_JSON__", safe_json_for_script(seuil_sans_risque)),
        ("__SEUIL_SANS_RISQUE__", str(seuil_sans_risque)),
        ("__OBJECTIFS_PASSAGE_JSON__", safe_json_for_script(objectifs_passage or {})),
        ("__OBJECTIFS_SANS_RISQUE_JSON__", safe_json_for_script(objectifs_sans_risque or {})),
        ("__CIBLES_JSON__", safe_json_for_script(cibles or {})),
        ("__NOM_CIBLE_JSON__", safe_json_for_script(nom_cible)),
        ("__N_MIN_JSON__", safe_json_for_script(N_MIN_AFFICHAGE)),
        ("__POIDS_EXAMEN_JSON__", safe_json_for_script(POIDS_EXAMEN)),
        ("__SEUIL_ECART_POIDS_JSON__", safe_json_for_script(SEUIL_ECART_POIDS)),
        ("__SEUIL_ECART_POIDS__", str(SEUIL_ECART_POIDS)),
        ("__POIDS_EXAMEN_PCT__", f"{POIDS_EXAMEN * 100:g}"),
        ("__POIDS_EXAMEN_DEC__", f"{POIDS_EXAMEN:g}".replace(".", ",")),
        ("__SEUIL_TRANCHES_JSON__", safe_json_for_script(SEUIL_TRANCHES)),
        ("__QUESTIONS_JSON__", safe_json_for_script(bool(questions_disponibles))),
        ("__GENERATED_AT__", datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("__APP_VERSION__", version),
    ):
        html = html.replace(cle, valeur)
    return html
