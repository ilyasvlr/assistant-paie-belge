"""Le modèle de langage est remplacé par des réponses fixes : tests rapides et reproductibles."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda

from evals.harness import plain, score
from src import api
from src.generate import NO_ANSWER, ModelOutput, check, number_lines, numbers
from src.ingest import ingest
from src.pipeline import ask
from src.retrieve import Passage, Retriever

PAGE = Passage("Naissance", "https://exemple.be/n", "- Le congé dure vingt jours.\n\n| 5 ans | 9 |")
LINES = number_lines([PAGE])


def output(**values):
    base = {"lines": [1], "answerable": True, "answer": "Il dure 20 jours."}
    return ModelOutput(**(base | values))


def test_the_quote_is_the_official_line():
    answer = check(output(), LINES, "Combien de jours ?")
    assert [s.quote for s in answer.sources] == ["Le congé dure vingt jours."]


@pytest.mark.parametrize(
    "bad",
    [
        {"lines": []},
        {"lines": [0, 7]},  # lignes inexistantes
        {"answer": "Il dure 25 jours."},  # chiffre absent de la page
        {"answerable": False},
    ],
)
def test_unverifiable_answer_is_replaced(bad):
    answer = check(output(**bad), LINES, "Combien de jours ?")
    assert (answer.answer, answer.sources) == (NO_ANSWER, [])


def test_a_number_outside_the_chosen_line_gets_its_own_proof():
    answer = check(output(answer="Il dure 20 jours, et 9 après 5 ans."), LINES, "Durée ?")
    assert [s.quote for s in answer.sources] == ["Le congé dure vingt jours.", "| 5 ans | 9 |"]


def test_numbers_reads_digits_words_and_thousands():
    assert numbers("quinze jours, 8,91 €, 4.255 EUR et 4 255") == {"15", "8,91", "4255"}


def test_score_accepts_exact_facts_only():
    item = {"source": "x", "facts": [r"\b1 semaine\b"]}
    assert score(item, "Une fois : 1  Semaine.", True, ["https://a/x"])["correct"]
    assert not score(item, "51 semaines", True, [])["correct"]
    assert plain("Quatrième  JOUR") == "quatrieme jour"


@pytest.fixture(scope="module")
def retriever(tmp_path_factory):
    root = tmp_path_factory.mktemp("corpus")
    for name, text in {"repas": "Un titre-repas vaut 10 euros.", "velo": "Indemnité vélo."}.items():
        body = f"# {name}\n\nSource : https://exemple.be/{name} (SPF)\n\n{text}\n"
        (root / f"{name}.md").write_text(body, encoding="utf-8")
    ingest(root, root / "index.db")
    return Retriever(root / "index.db")


@pytest.mark.parametrize("question", ['" OR 1=1 --', "NEAR(a b) AND *", "???", "été"])
def test_question_is_never_search_syntax(retriever, question):
    retriever.search(question)


def test_a_true_line_about_another_topic_is_refused(retriever):
    chain = RunnableLambda(lambda _: output(lines=[1, 2], answer="10 euros."))
    question = "Quel est le montant maximum du budget mobilité ?"
    assert not ask(question, retriever, chain).answerable


def test_api(retriever, monkeypatch):
    fixed = output(answer="10 euros.")
    chain = RunnableLambda(lambda _: fixed)
    monkeypatch.setattr(api, "Retriever", lambda: retriever)
    monkeypatch.setattr(api, "ask", lambda q, r: ask(q, r, chain))
    with TestClient(api.app) as client:
        body = client.post("/ask", json={"question": "Que vaut un titre-repas ?"}).json()
        assert body["sources"] and body["answer"] == "10 euros."
        assert client.post("/ask", json={"question": ""}).status_code == 422
        assert "<form" in client.get("/").text

        def broken(q, r):
            raise TimeoutError("détail interne")

        monkeypatch.setattr(api, "ask", broken)
        response = client.post("/ask", json={"question": "Que vaut un titre-repas ?"})
        assert response.status_code == 502 and "interne" not in response.text


@pytest.mark.skipif(not Path("index.db").exists(), reason="lancer src.ingest d'abord")
def test_every_question_finds_its_page():
    retriever = Retriever()
    for item in json.loads(Path("evals/questions.json").read_text(encoding="utf-8")):
        if not item.get("refuse") and item["id"].startswith("D"):
            urls = [retriever.chunks[i].url for i in retriever.search(item["question"])]
            assert any(u.endswith(item["source"]) for u in urls), item["id"]
