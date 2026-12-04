# Exam Doubt Solver

Ask a study doubt in plain words, and get it explained the way a patient
teacher would: the **short answer first**, then the **step by step
reasoning**, then **one memory trick**, then **one practice question** on
the same idea (with its answer, so you can check yourself).

The solver works **fully offline** from a curated knowledge base of 31 core
school concepts across maths, physics, chemistry and biology. For every
concept it also gives the key terms in **Hindi** (Devanagari) and
**Telugu** (Telugu script), so students who think in those languages can
anchor the English term to a word they already know.

If a doubt is not in the knowledge base, the solver says so honestly and
suggests the closest topics it does cover. It never invents an answer.

## Who it helps

- School students who get stuck on homework and have no one to ask at
  that moment.
- Students preparing for exams who want the reasoning, not just the final
  answer, plus a practice question to confirm they understood.
- Learners more comfortable in Hindi or Telugu who meet a technical term
  in English first.

## Topics covered (31)

- **Maths (8):** Pythagoras theorem, quadratic equations, fractions,
  percentages, trigonometry basics, probability, simple interest,
  algebraic identities.
- **Physics (8):** Newton's laws, gravity, electricity basics (Ohm's law),
  why the sky is blue, speed/velocity/acceleration, work and energy,
  reflection of light, sound waves.
- **Chemistry (6):** acids and bases, balancing chemical equations,
  periodic table basics, states of matter, atomic structure, separation
  of mixtures.
- **Biology (9):** photosynthesis, the water cycle, cell structure, the
  human heart, evolution, respiration, the digestive system, food chains,
  climate and weather.

## Install

You need Python 3.9 or newer. The core solver uses only the standard
library. The web API needs Flask:

```bash
pip install -r requirements.txt
```

No internet connection and no API key are needed for the knowledge base.

## How to use

### Command line

```bash
python solve.py "why is the sky blue"
```

Real output:

```
Topic: Why the Sky Is Blue (physics)

Short answer:
Sunlight is a mix of colours. Air molecules scatter the blue part of sunlight in all directions far more than other colours, so blue light reaches your eyes from every part of the sky and the sky looks blue.

Step by step:
  1. Sunlight looks white, but it is really a mixture of all the colours of the rainbow.
  2. As sunlight enters the atmosphere, it bumps into tiny gas molecules in the air.
  3. These molecules scatter (spread out) short wavelengths much more strongly than long ones. This is called Rayleigh scattering.
  4. Blue and violet have the shortest wavelengths, so they get scattered the most, in every direction.
  5. Your eyes are more sensitive to blue than violet, and some violet is absorbed higher up, so the sky appears blue.
  6. At sunset, sunlight travels through much more air; the blue is scattered away before reaching you, leaving the reds and oranges we see.

Memory trick:
Blue bounces best: of all the colours in sunlight, blue is the one air molecules bounce around the most.

Practice question:
Why does the sky appear black to astronauts on the Moon?
Answer: The Moon has almost no atmosphere, so there are no air molecules to scatter sunlight. With no scattered blue light, the sky stays black even in daytime.

Key terms:
  - scattering: Hindi प्रकीर्णन, Telugu వికీర్ణం
  - atmosphere: Hindi वायुमंडल, Telugu వాతావరణం
  - wavelength: Hindi तरंगदैर्ध्य, Telugu తరంగదైర్ఘ్యం
  - sunlight: Hindi सूर्य का प्रकाश, Telugu సూర్యకాంతి
```

Run `python solve.py` with no question to ask doubts interactively.

### When a doubt is not covered

```bash
python solve.py "what is the speed of light in vacuum"
```

```
This doubt is not covered by my knowledge base yet, so I will not guess an answer. Try asking about one of the topics below, or rephrase the doubt using the topic's key words.

Closest topics I do cover:
  - Speed, Velocity and Acceleration (physics)
  - Reflection of Light (physics)
```

### Web API

```bash
python app.py
curl -X POST http://localhost:5000/solve \
     -H "Content-Type: application/json" \
     -d '{"question": "explain photosynthesis in simple words"}'
```

The response is JSON with `matched`, `title`, `subject`, `short_answer`,
`steps`, `memory_trick`, `practice_question`, `practice_answer` and
`key_terms`. `GET /topics` lists every concept, and `GET /health` reports
how many concepts are loaded.

### Optional: answers beyond the base

If the environment variable `GEMINI_API_KEY` is set, a doubt that is not
in the knowledge base is sent to the Gemini API and answered in the same
teacher format. Without the key, such doubts get the honest not-covered
reply above. The key is never required.

## How it works

1. **Knowledge base.** `knowledge_base.json` holds one entry per concept:
   question keywords and phrase patterns, the short answer, the numbered
   explanation steps, the memory trick, a practice question with its
   answer, and 3 to 5 key terms with Hindi and Telugu translations.
2. **Matching.** The doubt is normalised (lowercased, punctuation removed,
   common filler words dropped). Each concept is scored: a matched phrase
   pattern scores 6, a matched multi-word keyword 5, a matched single
   keyword 3, plus a small bonus for title words.
3. **Confidence gate.** The best concept must score at least 6 to count as
   a match. Below that, the solver returns the honest not-covered reply
   with the closest topics (the highest-scoring concepts with any score),
   instead of guessing.
4. **Teacher format.** A match is rendered in a fixed order: short answer,
   step by step, memory trick, practice question and answer, key terms
   with translations.
5. **Optional Gemini fallback.** Only for unmatched doubts, and only when
   `GEMINI_API_KEY` is present in the environment.

## Adding a concept

Open `knowledge_base.json` and add one object to the `concepts` list:

```json
{
  "id": "my-topic",
  "subject": "physics",
  "title": "My Topic",
  "keywords": ["keyword one", "keyword two"],
  "patterns": ["the phrase a student would type"],
  "short_answer": "One or two plain sentences.",
  "steps": ["Step one.", "Step two.", "Step three.", "Step four."],
  "memory_trick": "One short, sticky trick.",
  "practice_question": "One question on the same idea.",
  "practice_answer": "Its worked answer.",
  "key_terms": [
    {"term": "term", "hindi": "हिंदी शब्द", "telugu": "తెలుగు పదం"}
  ]
}
```

Write the explanation the way you would teach it to a younger student:
define every technical word the first time it appears, and end the steps
with one worked example. Then run the tests to confirm the base is still
valid.

## Tests

```bash
python -m unittest discover -s tests -v
```

11 tests cover the knowledge base (count, subjects, completeness),
matching (photosynthesis returns all five parts, a maths doubt returns its
steps, translations are present) and the honest not-covered reply for an
unrelated doubt, plus the Flask endpoints.

## Project structure

```
exam-doubt-solver/
├── knowledge_base.json   # 31 curated concepts, fully offline
├── solver.py             # matching engine + teacher-format rendering
├── solve.py              # command line interface
├── app.py                # Flask API: POST /solve, GET /topics, GET /health
├── requirements.txt      # Flask (only needed for the API)
├── tests/
│   └── test_solver.py    # unittest suite
└── LICENSE               # MIT
```

## License

MIT. Copyright (c) 2026 Aryanmouli Cherupalli.
