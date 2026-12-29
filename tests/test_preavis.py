import pytest

from src.preavis import answer_notice, bounds, parse_seniority


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        (
            "Préavis pour licencier quelqu'un engagé en mars 2015, 6 mois d'ancienneté ?",
            "6 semaines",
        ),
        ("Licenciement, engagé le 01/07/2026, 5 mois d'ancienneté, quel préavis ?", "5 semaines"),
        ("Licenciement, engagé en août 2026, 5 mois d'ancienneté, quel préavis ?", "1 semaine."),
        ("Licenciement après 19 ans, contrat de juin 2026 : préavis ?", "52 semaines"),
        ("Licenciement après 18 ans, contrat de mars 2014 : préavis ?", "57 semaines"),
        ("Je démissionne après 10 ans, engagé en 2016, quel préavis ?", "13 semaines"),
        ("Je démissionne après 4 mois, engagé en mai 2026, quel préavis ?", "2 semaines"),
    ],
)
def test_official_tables(question, expected):
    answer, source = answer_notice(question)
    assert expected in answer
    assert source["url"].startswith("https://emploi.belgique.be/")


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Quel préavis après 3 ans d'ancienneté ?", "licenciement ou d'une démission et le mois"),
        ("Quel préavis de licenciement après 3 ans ?", "précisez le mois et l'année"),
        ("Préavis de licenciement, engagé en 2026, 4 mois ?", "précisez le mois et l'année"),
        ("Préavis de licenciement, engagé en 2010, 16 ans ?", "avant 2014"),
    ],
)
def test_asks_instead_of_guessing(question, expected):
    answer, source = answer_notice(question)
    assert expected in answer and source is None


def test_other_questions_are_left_to_the_search():
    assert answer_notice("Quel est le préavis en France après 3 ans ?") is None
    assert answer_notice("Combien de jours de congé après 3 ans ?") is None
    assert (
        answer_notice("Licenciement en 2019, 5 ans, autre emploi : quel contre-préavis ?") is None
    )
    assert answer_notice("Préavis de licenciement à la pension, engagé en 2015, 11 ans ?") is None
    assert answer_notice("Comment notifier un préavis ?") is None


def test_parsing():
    assert parse_seniority("après 5 ans et 2 mois") == 62
    assert bounds("De 0 à moins de 3 mois") == (0, 3)
    assert bounds("De 24 mois à moins de 3 ans") == (24, 36)
    assert bounds("A partir de 8 ans") == (96, float("inf"))
