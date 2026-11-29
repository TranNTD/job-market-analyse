from processing.summarize_report import normalize_number, unknown_numbers

# Pure unit test

FACTS = """Ausgewertete Anzeigen: 8
Top-Skills (Anteil der Anzeigen in %):
- AI (Technology): 75.0 % (6 Anzeigen)
- German (Languages): 62.5 % (5 Anzeigen)"""


def test_normalize_number():
    assert normalize_number("75,0") == "75"
    assert normalize_number("62.5") == "62.5"
    assert normalize_number("8") == "8"


def test_no_unknown_numbers_when_all_come_from_facts():
    summary = "- AI wird in 75,0 % von 8 Anzeigen genannt.\n- Deutsch in 62,5 %."
    assert unknown_numbers(summary, FACTS) == set()


def test_invented_number_is_detected():
    summary = "- AI wird in 90 % der Anzeigen genannt."
    assert unknown_numbers(summary, FACTS) == {"90"}