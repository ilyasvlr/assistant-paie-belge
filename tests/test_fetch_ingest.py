from pathlib import Path

from src.fetch import to_markdown
from src.ingest import MAX_CHARS, chunk_document

PAGE = """<main><h1>Préavis</h1><div class="field--name-field-content">
<p>Contrats <strong>à partir du 1<sup>er</sup> août</strong></p>
<table><tr><th>Ancienneté</th><th>Semaines</th></tr><tr><td>6 mois</td><td>6</td></tr></table>
<ul><li><div>Texte perdu au début :</div><ul><li>premier cas</li></ul></li></ul>
Texte sans balise</div></main>"""


def test_page_conversion_keeps_all_text_and_table_titles():
    markdown = to_markdown(PAGE, "https://exemple.be/x", "2026-12-29")
    assert "###### Contrats à partir du 1er août" in markdown
    assert "| 6 mois | 6 |" in markdown
    for text in ("- Texte perdu au début :", "- premier cas", "Texte sans balise"):
        assert text in markdown


def test_each_half_of_a_split_table_keeps_title_and_header():
    rows = "\n".join(f"| ligne {i} avec du texte pour la longueur | {i} |" for i in range(80))
    document = (
        f"# T\n\nSource : https://exemple.be/x (SPF)\n\n###### Avant 2026\n\n| A | B |\n{rows}"
    )
    chunks = chunk_document(document)
    assert len(chunks) > 1
    assert all(c.text.startswith("Avant 2026\n| A | B |") for c in chunks)
    assert all(len(c.text) < MAX_CHARS + 50 for c in chunks)
    assert sum(c.text.count("| ligne") for c in chunks) == 80


def test_dismissal_tables_are_never_mixed():
    file = next(Path("corpus").glob("*indeterminee-11.md"))
    for chunk in chunk_document(file.read_text(encoding="utf-8")):
        assert chunk.text.count("dont l’exécution") <= 1 or "| De" not in chunk.text
