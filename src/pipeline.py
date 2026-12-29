"""De la question à la réponse sourcée.

Usage : python -m src.pipeline "Quel est le montant maximum d'un titre-repas ?"
"""

import sys

from langchain_core.runnables import Runnable

from src.generate import Answer, Source, generate
from src.preavis import answer_notice
from src.retrieve import Retriever


def ask(question: str, retriever: Retriever, chain: Runnable | None = None) -> Answer:
    if notice := answer_notice(question):
        text, found = notice
        if found is None:
            return Answer(answer=text, answerable=False, sources=[])
        source = Source(title=found["title"], url=found["url"], quote=found["quote"])
        return Answer(answer=text, answerable=True, sources=[source])
    return generate(question, retriever.passages(retriever.search(question)), chain)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(ask(sys.argv[1], Retriever()).model_dump_json(indent=2))
