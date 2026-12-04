"""Core matching engine for the Exam Doubt Solver.

Fully offline: doubts are matched against a curated JSON knowledge base
using keyword and phrase scoring. If nothing matches confidently, the
engine says so honestly and suggests the closest topics instead of
inventing an answer.

Optional: if the environment variable GEMINI_API_KEY is set, a doubt that
is not covered by the knowledge base can be sent to the Gemini API for an
answer in the same teacher format. The key is never required.
"""

import json
import os
import re
import urllib.request
from pathlib import Path

KB_PATH = Path(__file__).with_name("knowledge_base.json")

# Minimum score for a concept to be treated as a confident match.
CONFIDENCE_THRESHOLD = 6

STOPWORDS = {
    "what", "is", "the", "a", "an", "of", "in", "on", "how", "does", "do",
    "why", "explain", "please", "me", "tell", "about", "and", "or", "to",
    "for", "with", "are", "was", "were", "can", "you", "i", "my", "it",
    "this", "that", "give", "an", "example", "between", "difference",
}


def load_knowledge_base(path=KB_PATH):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data["concepts"]


def _normalize(text):
    return re.sub(r"[^a-z0-9\s]", " ", text.lower())


def _tokens(text):
    return [t for t in _normalize(text).split() if t and t not in STOPWORDS]


def score_concept(question, concept):
    """Score how well a doubt matches one concept.

    Phrase patterns are the strongest signal, then multi-word keywords,
    then single keywords that appear as whole words in the doubt.
    """
    q_norm = " " + _normalize(question).strip() + " "
    q_tokens = set(_tokens(question))
    score = 0
    for pattern in concept.get("patterns", []):
        if pattern.lower() in q_norm:
            score += 6
    for keyword in concept.get("keywords", []):
        kw = keyword.lower()
        if " " in kw:
            if kw in q_norm:
                score += 5
        elif kw in q_tokens:
            score += 3
    # Title words are a mild extra signal.
    title_hits = sum(1 for t in _tokens(concept["title"]) if t in q_tokens)
    score += title_hits
    return score


def rank_concepts(question, concepts):
    ranked = sorted(
        ((score_concept(question, c), c) for c in concepts),
        key=lambda pair: pair[0],
        reverse=True,
    )
    return ranked


def _teacher_answer(concept, score):
    return {
        "matched": True,
        "concept_id": concept["id"],
        "subject": concept["subject"],
        "title": concept["title"],
        "score": score,
        "short_answer": concept["short_answer"],
        "steps": concept["steps"],
        "memory_trick": concept["memory_trick"],
        "practice_question": concept["practice_question"],
        "practice_answer": concept["practice_answer"],
        "key_terms": concept["key_terms"],
        "source": "knowledge_base",
    }


def _closest_topics(ranked, limit=3):
    topics = []
    for score, concept in ranked:
        if score > 0:
            topics.append(
                {"title": concept["title"], "subject": concept["subject"]}
            )
        if len(topics) >= limit:
            break
    return topics


def _gemini_answer(question):
    """Ask the Gemini API for a teacher-format answer. Returns None on
    any failure, so the caller can fall back to the honest reply."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None
    prompt = (
        "You are a patient school teacher. A student asks: "
        f"\"{question}\"\n"
        "Answer in exactly this structure, in simple language:\n"
        "SHORT ANSWER: one or two sentences.\n"
        "STEP BY STEP: numbered steps explaining the reasoning.\n"
        "MEMORY TRICK: one short trick to remember it.\n"
        "PRACTICE QUESTION: one question on the same idea, followed by its answer."
    )
    payload = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.0-flash:generateContent?key=" + api_key
    )
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None
    return {
        "matched": True,
        "concept_id": None,
        "subject": None,
        "title": "Answer from the wider collection",
        "score": None,
        "text": text,
        "key_terms": [],
        "source": "gemini",
    }


def solve(question, concepts=None):
    """Answer one doubt. Returns a dict: either a teacher-format answer
    for the matched concept, or an honest not-covered reply carrying the
    closest topics in the base."""
    if concepts is None:
        concepts = load_knowledge_base()
    question = (question or "").strip()
    if not question:
        return {
            "matched": False,
            "message": "Please ask a study doubt, for example: why is the sky blue?",
            "closest_topics": [],
            "source": "knowledge_base",
        }
    ranked = rank_concepts(question, concepts)
    best_score, best = ranked[0]
    if best_score >= CONFIDENCE_THRESHOLD:
        return _teacher_answer(best, best_score)
    gemini = _gemini_answer(question)
    if gemini is not None:
        return gemini
    return {
        "matched": False,
        "message": (
            "This doubt is not covered by my knowledge base yet, so I will "
            "not guess an answer. Try asking about one of the topics below, "
            "or rephrase the doubt using the topic's key words."
        ),
        "closest_topics": _closest_topics(ranked),
        "source": "knowledge_base",
    }


def format_answer(result):
    """Render a solve() result as plain text, teacher style."""
    lines = []
    if not result["matched"]:
        lines.append(result["message"])
        if result.get("closest_topics"):
            lines.append("")
            lines.append("Closest topics I do cover:")
            for topic in result["closest_topics"]:
                lines.append(f"  - {topic['title']} ({topic['subject']})")
        return "\n".join(lines)
    if result.get("source") == "gemini":
        return result["text"]
    lines.append(f"Topic: {result['title']} ({result['subject']})")
    lines.append("")
    lines.append("Short answer:")
    lines.append(result["short_answer"])
    lines.append("")
    lines.append("Step by step:")
    for i, step in enumerate(result["steps"], 1):
        lines.append(f"  {i}. {step}")
    lines.append("")
    lines.append("Memory trick:")
    lines.append(result["memory_trick"])
    lines.append("")
    lines.append("Practice question:")
    lines.append(result["practice_question"])
    lines.append(f"Answer: {result['practice_answer']}")
    if result.get("key_terms"):
        lines.append("")
        lines.append("Key terms:")
        for term in result["key_terms"]:
            lines.append(
                f"  - {term['term']}: Hindi {term['hindi']}, Telugu {term['telugu']}"
            )
    return "\n".join(lines)
