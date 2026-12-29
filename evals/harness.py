"""Mesure le système sur des questions dont la réponse exacte est connue.

Usage : python -m evals.harness --retrieval-only    recherche seule, quelques secondes
        python -m evals.harness --split dev         questions de réglage (D)
        python -m evals.harness --split refus       réglage des refus (R)
        python -m evals.harness --split test        premier contrôle (T), déjà vu
        python -m evals.harness --split controle    second contrôle (C)

Aucune IA ne note : une réponse est juste si elle contient les chiffres attendus.
"""

import argparse
import json
import re
import time
import unicodedata
from pathlib import Path
from statistics import median

from src.pipeline import ask
from src.retrieve import MODES, Retriever

HERE = Path(__file__).parent


def plain(text: str) -> str:
    """Minuscules, sans accents, espaces simples : « 1 semaine » et « 1  Semaine » se valent."""
    text = unicodedata.normalize("NFKD", text.lower().replace("’", "'"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text)


def score(item: dict, answer: str, answerable: bool, urls: list[str]) -> dict:
    if item.get("refuse"):
        return {"correct": not answerable, "right_source": None}
    return {
        "correct": answerable and all(re.search(fact, plain(answer)) for fact in item["facts"]),
        "right_source": any(url.endswith(item["source"]) for url in urls),
    }


def retrieval_table(retriever: Retriever, items: list[dict]) -> dict:
    """Part des questions pour lesquelles la bonne page est trouvée (et trouvée en premier)."""
    items = [item for item in items if not item.get("refuse")]
    table = {}
    for mode in MODES:
        ranks = []
        for item in items:
            urls = [retriever.chunks[i].url for i in retriever.search(item["question"], mode)]
            ranks.append([url.endswith(item["source"]) for url in urls])
        table[mode] = {
            "found": sum(any(r) for r in ranks),
            "first": sum(r[0] for r in ranks),
            "n": len(items),
        }
    return table


def report(name: str, rows: list[dict]) -> str:
    known = [r for r in rows if r["right_source"] is not None]
    outside = [r for r in rows if r["right_source"] is None]
    lines = [
        f"# Résultats : {name}",
        "",
        f"- Réponses justes : {sum(r['correct'] for r in known)}/{len(known)}",
        f"- Bonne page citée : {sum(r['right_source'] for r in known)}/{len(known)}",
        f"- Questions sans réponse refusées : {sum(r['correct'] for r in outside)}/{len(outside)}",
        f"- Temps médian : {median(r['seconds'] for r in rows):.0f} s",
        "",
    ]
    for r in rows:
        mark = "juste" if r["correct"] else "**FAUX**"
        lines += [f"## {r['id']} ({mark}) {r['question']}", "", r["answer"], ""]
        lines += [f"> {s['quote']}\n>\n> {s['url']}\n" for s in r["sources"]]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "refus", "test", "controle"), default="dev")
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--pause", type=float, default=3, help="secondes de repos pour la machine")
    args = parser.parse_args()
    items = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    items = [i for i in items if i["id"].startswith(args.split[0].upper())]
    retriever = Retriever()
    if args.retrieval_only:
        for mode, s in retrieval_table(retriever, items).items():
            print(f"{mode:8} trouvée {s['found']}/{s['n']}  en premier {s['first']}/{s['n']}")
        return
    rows = []
    for item in items:
        start = time.perf_counter()
        answer = ask(item["question"], retriever)
        seconds = time.perf_counter() - start
        urls = [s.url for s in answer.sources]
        rows.append(
            {"id": item["id"], "question": item["question"], "seconds": round(seconds, 1)}
            | answer.model_dump()
            | score(item, answer.answer, answer.answerable, urls)
        )
        print(item["id"], "juste" if rows[-1]["correct"] else "FAUX", f"{seconds:.0f}s", flush=True)
        time.sleep(args.pause)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{args.split}.md").write_text(report(args.split, rows), encoding="utf-8")
    print(report(args.split, rows))


if __name__ == "__main__":
    main()
