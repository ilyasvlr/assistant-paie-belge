"""Trouve les passages officiels qui peuvent répondre à une question.

Trois modes, gardés pour mesurer ce que chaque étape apporte :
vector (par le sens), hybrid (sens + mots exacts), rerank (hybrid + relecture par un modèle).
"""

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src import config
from src.ingest import Chunk
from src.models import EMBED_MODEL, embed, reranker

MODES = ("vector", "hybrid", "rerank")
CANDIDATES = 20  # pris dans chaque recherche avant fusion
RRF_K = 60  # constante habituelle de la fusion par rang
TOP_K = 4
MAX_PASSAGE_CHARS = 4000


@dataclass(frozen=True)
class Passage:
    title: str
    url: str
    text: str


def fts_query(question: str) -> str:
    """Chaque mot est mis entre guillemets : la question n'est jamais lue comme une commande."""
    return " OR ".join(f'"{word}"' for word in re.findall(r"\w+", question))


class Retriever:
    def __init__(self, index: Path = config.INDEX_PATH):
        if not index.exists():
            raise FileNotFoundError(f"{index} absent : lancer `python -m src.ingest`")
        # Lecture seule : les requêtes simultanées de l'API peuvent partager la connexion.
        self.db = sqlite3.connect(f"file:{index}?mode=ro", uri=True, check_same_thread=False)
        built_with = self.db.execute("SELECT embed_model FROM meta").fetchone()[0]
        if built_with != EMBED_MODEL:
            raise ValueError(f"Index construit avec {built_with} : relancer `python -m src.ingest`")
        rows = self.db.execute("SELECT title, url, text, vector FROM chunks ORDER BY id").fetchall()
        self.chunks = [Chunk(*row[:3]) for row in rows]
        # ponytail: parcours complet, suffisant jusqu'à ~100 000 morceaux ; ensuite pgvector.
        self.matrix = np.stack([np.frombuffer(row[3], dtype=np.float32) for row in rows])

    def _by_meaning(self, question: str) -> list[int]:
        scores = self.matrix @ embed([question], "query")[0]
        return [int(i) for i in np.argsort(-scores)[:CANDIDATES]]

    def _by_words(self, question: str) -> list[int]:
        if not (query := fts_query(question)):
            return []
        sql = "SELECT rowid FROM words WHERE words MATCH ? ORDER BY rank LIMIT ?"
        return [row[0] for row in self.db.execute(sql, (query, CANDIDATES))]

    def search(self, question: str, mode: str = "rerank", k: int = TOP_K) -> list[int]:
        """Renvoie les numéros des meilleurs morceaux, du plus au moins pertinent."""
        ranked = self._by_meaning(question)
        if mode != "vector":
            fused: dict[int, float] = {}
            for ranking in (ranked, self._by_words(question)):
                for rank, i in enumerate(ranking, start=1):
                    fused[i] = fused.get(i, 0.0) + 1 / (RRF_K + rank)
            ranked = sorted(fused, key=lambda i: -fused[i])[:CANDIDATES]
        if mode == "rerank":
            texts = [self.chunks[i].indexed_text for i in ranked]
            scores = dict(zip(ranked, reranker().rerank(question, texts), strict=True))
            ranked = sorted(ranked, key=lambda i: -scores[i])
        return ranked[:k]

    def passages(self, found: list[int]) -> list[Passage]:
        """Ajoute à chaque morceau ses voisins : une exception est souvent juste à côté."""
        wanted: dict[str, set[int]] = {}
        for i in found:
            url = self.chunks[i].url
            near = {n for n in (i - 1, i, i + 1) if 0 <= n < len(self.chunks)}
            wanted.setdefault(url, set()).update(n for n in near if self.chunks[n].url == url)
        result = []
        for url, numbers in wanted.items():
            # Les morceaux trouvés d'abord : si la place manque, ce sont les voisins qui sautent.
            kept: list[int] = []
            for i in sorted(numbers, key=lambda n: (n not in found, n)):
                if sum(len(self.chunks[k].text) for k in [*kept, i]) <= MAX_PASSAGE_CHARS:
                    kept.append(i)
            text = "\n\n".join(self.chunks[i].text for i in sorted(kept))
            result.append(Passage(self.chunks[numbers.pop()].title, url, text))
        return result
