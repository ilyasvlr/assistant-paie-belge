"""Calcule un préavis en lisant le tableau officiel, sans modèle de langage.

Un petit modèle se trompe de ligne ou de tableau. Le bon choix ne demande que trois
informations : qui rompt le contrat, la date d'engagement et l'ancienneté.
"""

import re
from pathlib import Path

from src.ingest import chunk_document

CORPUS = Path("corpus")
FIN = "contrats-de-travail__fin-du-contrat-de-travail__fin-du-contrat-duree-indeterminee"
PAGES = {"licenciement": f"{FIN}-11.md", "démission": f"{FIN}-1.md"}
# Début de chaque régime (année, mois), dans l'ordre des tableaux de la page.
REGIMES = {
    "licenciement": [(2014, 1), (2026, 6), (2026, 8)],
    "démission": [(2014, 1), (2026, 8)],
}
MONTHS = (
    "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
)
# Cas soumis à d'autres règles que les tableaux généraux : laissés à la recherche.
SPECIAL_CASES = re.compile(
    r"france|français|cdd|durée déterminée|contre-préavis|autre emploi|nouvel emploi|pension"
    r"|prépension|rcc|motif grave|faute grave|essai|étudiant|intérim|domestique"
)
SOURCE_BEFORE_2014 = "Pour un contrat commencé avant 2014, le calcul se fait en deux parties"
MISSING = {
    "qui": "s'il s'agit d'un licenciement ou d'une démission",
    "date": "le mois et l'année d'engagement",
}


def parse_kind(text: str) -> str | None:
    quits = bool(re.search(r"démission|je (quitte|pars)", text))
    fired = bool(re.search(r"licenci|renvo|l'employeur (rompt|met fin)", text))
    if quits == fired:
        return None
    return "démission" if quits else "licenciement"


def parse_seniority(text: str) -> int | None:
    """Ancienneté en mois : « 5 ans et 2 mois » → 62."""
    match = re.search(r"(\d+) ans?(?: et (\d+) mois)?|(\d+) mois", text)
    if not match:
        return None
    years, extra, months = (int(g or 0) for g in match.groups())
    return years * 12 + extra + months


def parse_hiring(text: str) -> tuple[int, int | None] | None:
    names = "|".join(MONTHS)
    if match := re.search(rf"({names}) (20\d\d|19\d\d)", text):
        return int(match[2]), MONTHS.index(match[1]) + 1
    if match := re.search(r"\b\d{1,2}[/.-](\d{1,2})[/.-](\d{4})\b", text):
        return int(match[2]), int(match[1])
    if match := re.search(r"\b(20\d\d|19\d\d)\b", text):
        return int(match[1]), None
    return None


def pick_regime(kind: str, hiring: tuple[int, int | None]) -> int | None:
    """Numéro du tableau, -1 avant 2014, None si l'année seule ne permet pas de trancher."""
    year, month = hiring
    starts = REGIMES[kind]

    def regime(m: int) -> int:
        return sum((year, m) >= start for start in starts) - 1

    if month is None and regime(1) != regime(12):
        return None
    return regime(month or 1)


def bounds(label: str) -> tuple[int, float]:
    """« De 5 ans à moins de 6 ans » → (60, 72). Sans maximum : l'infini."""
    values = [
        int(n) * (12 if unit == "ans" else 1) for n, unit in re.findall(r"(\d+) ?(ans|mois)", label)
    ]
    if label.startswith("De 0"):
        return 0, values[-1]
    return values[0], values[1] if len(values) > 1 else float("inf")


def lookup(kind: str, regime: int, months: int) -> dict | None:
    chunks = chunk_document((CORPUS / PAGES[kind]).read_text(encoding="utf-8"))
    titles = [t for t in dict.fromkeys(c.text.split("\n")[0] for c in chunks) if "Contrats" in t]
    if len(titles) != len(REGIMES[kind]):
        raise ValueError("Les tableaux de préavis ont changé sur le site : vérifier REGIMES")
    for chunk in chunks:
        if not chunk.text.startswith(titles[regime] + "\n"):
            continue
        for label, weeks in re.findall(r"^\| (.*\d.*) \| (\d+) \|$", chunk.text, re.MULTILINE):
            low, high = bounds(label)
            if low <= months < high:
                quote = f"{titles[regime]}\n{label} : {weeks} semaine(s)"
                return {
                    "weeks": int(weeks),
                    "title": chunk.title,
                    "url": chunk.url,
                    "quote": quote,
                }
    return None


def answer_notice(question: str) -> tuple[str, dict | None] | None:
    """(réponse, source), ou None si la question ne demande pas un calcul de préavis belge."""
    text = question.lower().replace("’", "'")
    if "préavis" not in text or SPECIAL_CASES.search(text):
        return None
    months = parse_seniority(text)
    if months is None:
        return None
    kind, hiring = parse_kind(text), parse_hiring(text)
    regime = pick_regime(kind, hiring) if kind and hiring else None
    if regime is None:
        needs = [MISSING["qui"]] * (kind is None) + [MISSING["date"]] * (
            kind is None and hiring is None or kind is not None
        )
        return f"Pour calculer le préavis, précisez {' et '.join(needs)}.", None
    if regime == -1:
        return (
            f"{SOURCE_BEFORE_2014} et n'est pas pris en charge. Consultez la page du SPF Emploi.",
            None,
        )
    found = lookup(kind, regime, months)
    if found is None:
        return "Le tableau officiel ne donne pas de délai pour cette ancienneté.", None
    unit = "semaine" if found["weeks"] == 1 else "semaines"
    who = "l'employeur" if kind == "licenciement" else "le travailleur"
    return f"En cas de {kind}, {who} doit respecter un préavis de {found['weeks']} {unit}.", found
