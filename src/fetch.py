"""Télécharge les pages officielles et les range en Markdown dans corpus/.

Usage : python -m src.fetch
Réutilisation des textes autorisée si la source est citée :
https://emploi.belgique.be/fr/conditions-dutilisation
"""

import re
import time
import urllib.request
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup, Tag

BASE = "https://emploi.belgique.be/fr/themes/"
CORPUS = Path("corpus")
HEADINGS = ["h2", "h3", "h4", "h5", "h6"]
BLOCKS = [*HEADINGS, "p", "div", "ul", "ol", "li", "table"]


def clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"(\d) (ers?|ère|e|ème)\b", r"\1\2", text)  # « 1 er » vient de <sup>
    return re.sub(r" ([.,)])", r"\1", text)


def tag_text(tag: Tag) -> str:
    return clean(tag.get_text(" "))


def table_to_markdown(table: Tag) -> str:
    rows = [[tag_text(c) for c in row.find_all(["th", "td"])] for row in table.find_all("tr")]
    return "\n".join("| " + " | ".join(row) + " |" for row in rows if any(row))


def is_caption(block: Tag) -> bool:
    """Ligne courte avec du gras et sans ponctuation finale : un titre de tableau sur ce site."""
    text = tag_text(block)
    return bool(block.find(["strong", "b"])) and len(text) < 150 and text[-1] not in ".:;,?"


def blocks(node: Tag, prefix: str = "") -> list[str]:
    """Parcourt la page dans l'ordre. Tout texte est gardé, même hors d'un paragraphe."""
    parts: list[str] = []
    inline: list[str] = []

    def flush() -> None:
        if text := clean(" ".join(inline)):
            parts.append(prefix + text)
        inline.clear()

    for child in node.children:
        if not isinstance(child, Tag):
            inline.append(str(child))
        elif child.name not in BLOCKS and not child.find(BLOCKS):
            inline.append(child.get_text(" "))
        else:
            flush()
            if child.name == "table":
                parts.append(table_to_markdown(child))
            elif child.name in HEADINGS and tag_text(child):
                parts.append("#" * int(child.name[1]) + " " + tag_text(child))
            elif child.name == "p" and not prefix and tag_text(child) and is_caption(child):
                parts.append("###### " + tag_text(child))
            else:
                parts += blocks(child, "- " if child.name == "li" else prefix)
    flush()
    return [part for part in parts if part]


def to_markdown(html: str, url: str, day: str) -> str:
    page = BeautifulSoup(html, "html.parser").find("main")
    head = [f"# {tag_text(page.h1)}", f"Source : {url} (SPF Emploi, consulté le {day})"]
    return "\n\n".join(head + blocks(page.select_one(".field--name-field-content"))) + "\n"


def main() -> None:
    lines = (CORPUS / "sources.txt").read_text(encoding="utf-8").splitlines()
    for path in (line for line in lines if line and not line.startswith("#")):
        request = urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            html = response.read().decode("utf-8")
        target = CORPUS / f"{path.replace('/', '__')}.md"
        target.write_text(to_markdown(html, BASE + path, date.today().isoformat()), "utf-8")
        print(target.name, flush=True)
        time.sleep(0.5)  # rester discret avec le serveur


if __name__ == "__main__":
    main()
