"""Découpe les documents en morceaux et construit l'index de recherche (un fichier SQLite).

Usage : python -m src.ingest
"""

import os
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src import config
from src.models import EMBED_MODEL, embed

MAX_CHARS = 1400  # environ 400 tokens, sous la limite de 512 du modèle


@dataclass(frozen=True)
class Chunk:
    title: str
    url: str
    text: str

    @property
    def indexed_text(self) -> str:
        return f"{self.title}\n{self.text}"


def split_blocks(blocks: list[str]) -> list[str]:
    """Regroupe les paragraphes. Un tableau coupé en deux garde sa ligne de titres."""
    pieces: list[str] = []
    current = ""
    for block in blocks:
        lines = block.split("\n")
        header = lines[0] if block.startswith("|") else ""
        units = lines if len(block) > MAX_CHARS else [block]
        for number, unit in enumerate(units):
            separator = "\n" if number else "\n\n"
            if current and len(current) + len(unit) + 2 > MAX_CHARS:
                pieces.append(current)
                current = header if number else ""
                separator = "\n"
            current = f"{current}{separator}{unit}" if current else unit
    return [*pieces, current] if current else pieces


def chunk_document(markdown: str) -> list[Chunk]:
    """Un morceau ne mélange jamais deux sections et commence par le chemin de ses titres."""
    title, source, *blocks = markdown.strip().split("\n\n")
    title = title.removeprefix("# ")
    url = re.search(r"https://\S+", source)[0]
    chunks: list[Chunk] = []
    path: dict[int, str] = {}
    section: list[str] = []

    def flush() -> None:
        heading = " > ".join(path[level] for level in sorted(path))
        for piece in split_blocks(section):
            chunks.append(Chunk(title, url, f"{heading}\n{piece}".strip()))
        section.clear()

    for block in blocks:
        if match := re.match(r"(#{2,6}) (.+)", block):
            flush()
            level = len(match[1])
            path = {k: v for k, v in path.items() if k < level} | {level: match[2]}
        else:
            section.append(block)
    flush()
    return chunks


def write_index(chunks: list[Chunk], vectors: np.ndarray, path: Path) -> None:
    """Écrit à côté puis remplace d'un coup : personne ne lit un index à moitié construit."""
    temporary = path.with_name(path.name + ".tmp")
    temporary.unlink(missing_ok=True)
    db = sqlite3.connect(temporary)
    try:
        with db:
            db.execute("CREATE TABLE meta (embed_model TEXT NOT NULL)")
            db.execute("INSERT INTO meta VALUES (?)", (EMBED_MODEL,))
            db.execute(
                "CREATE TABLE chunks (id INTEGER PRIMARY KEY, title TEXT NOT NULL, "
                "url TEXT NOT NULL, text TEXT NOT NULL, vector BLOB NOT NULL)"
            )
            db.execute(
                "CREATE VIRTUAL TABLE words USING fts5("
                "body, tokenize='unicode61 remove_diacritics 2')"
            )
            for i, (c, vector) in enumerate(zip(chunks, vectors, strict=True)):
                row = (i, c.title, c.url, c.text, vector.tobytes())
                db.execute("INSERT INTO chunks VALUES (?, ?, ?, ?, ?)", row)
                db.execute("INSERT INTO words (rowid, body) VALUES (?, ?)", (i, c.indexed_text))
    finally:
        db.close()
    os.replace(temporary, path)


def ingest(corpus: Path, index: Path) -> int:
    files = sorted(corpus.glob("*.md"))
    if not files:
        raise SystemExit(f"Aucun document dans {corpus} : lancer `python -m src.fetch`")
    chunks = [c for f in files for c in chunk_document(f.read_text(encoding="utf-8"))]
    write_index(chunks, embed([c.indexed_text for c in chunks], "passage"), index)
    return len(chunks)


if __name__ == "__main__":
    print(ingest(Path("corpus"), config.INDEX_PATH), "morceaux indexés")
