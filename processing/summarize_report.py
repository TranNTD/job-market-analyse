"""Generates a short AI summary of the current report numbers and stores it."""
import os
import re

import requests

from processing.db import get_connection

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
PROMPT_VERSION = "v1"
FALLBACK = "Keine KI-Zusammenfassung verfügbar."
MAX_LENGTH = 800

PROMPT_TEMPLATE = """Du bist Business Analyst und fasst einen Bericht über Stellenanzeigen zusammen.
Schreibe genau 3 kurze Stichpunkte auf Deutsch, jeder höchstens 20 Wörter lang und beginnend mit "- ".
Regeln:
- Verwende ausschließlich Zahlen aus den Daten unten. Erfinde keine Zahlen, Ursachen oder Trends.
- Wenn weniger als 30 Anzeigen ausgewertet wurden, weise im letzten Stichpunkt auf die kleine Datenbasis hin.
- Keine Einleitung, keine Überschrift, nur die 3 Stichpunkte.

Daten:
{facts}
"""

NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


def load_facts(conn) -> tuple[str, object]:
    """Reads the report numbers and returns them as text lines, plus the Stichtag."""
    relevant_jobs, employers, data_as_of = conn.execute(
        "SELECT relevant_jobs, employers, data_as_of FROM v_kpis"
    ).fetchone()
    skills = conn.execute(
        "SELECT skill, category, job_count, share_pct FROM v_top_skills LIMIT 10"
    ).fetchall()

    lines = [
        f"Ausgewertete Anzeigen: {relevant_jobs}",
        f"Arbeitgeber: {employers}",
        "Top-Skills (Anteil der Anzeigen in %):",
    ]
    for skill, category, job_count, share_pct in skills:
        lines.append(f"- {skill} ({category}): {share_pct} % ({job_count} Anzeigen)")
    return "\n".join(lines), data_as_of


def ask_llm(prompt: str) -> str:
    """Sends the prompt to the local Ollama server and returns the answer."""
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,                   # one complete answer instead of word by word
            "options": {"temperature": 0.2},   # low = less creative, more consistent
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["response"].strip()


def normalize_number(text: str) -> str:
    """'75,0' → '75', '62.5' → '62.5', '10' → '10' – so numbers can be compared."""
    value = text.replace(",", ".")
    if "." in value:
        value = value.rstrip("0").rstrip(".")
    return value


def unknown_numbers(summary: str, facts: str) -> set[str]:
    """Returns all numbers in the summary that do NOT appear in the facts."""
    # TODO: 1. find all numbers in facts with NUMBER.findall(...), normalize each one → a set
    #       2. do the same for summary
    #       3. return the numbers that are in the summary set but not in the facts set
    #          (hint: set difference with "-")
    numbers_in_fact = set(normalize_number(i) for i in NUMBER.findall(facts))
    numbers_in_summary = set(normalize_number(i) for i in NUMBER.findall(summary))
    return numbers_in_summary - numbers_in_fact



def main() -> None:
    with get_connection() as conn:
        facts, data_as_of = load_facts(conn)

        try:
            summary = ask_llm(PROMPT_TEMPLATE.format(facts=facts))
            model = MODEL
        except requests.RequestException as error:
            print(f"LLM not reachable ({error}), using fallback text")
            summary, model = FALLBACK, "none"

        unknown = unknown_numbers(summary, facts)
        needs_review = bool(unknown) or len(summary) > MAX_LENGTH
        if unknown:
            print(f"Warning: numbers not found in the data: {sorted(unknown)}")

        conn.execute(
            """INSERT INTO report_summary
                   (data_as_of, model, prompt_version, summary_text, needs_review)
               VALUES (%s, %s, %s, %s, %s)""",
            (data_as_of, model, PROMPT_VERSION, summary, needs_review),
        )

    print("Summary stored:")
    print(summary)


if __name__ == "__main__":
    main()