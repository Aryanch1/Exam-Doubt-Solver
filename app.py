"""Flask API for the Exam Doubt Solver.

Run:
    python app.py
Then:
    curl -X POST http://localhost:5000/solve \
         -H "Content-Type: application/json" \
         -d '{"question": "why is the sky blue"}'
"""

from flask import Flask, jsonify, request

from solver import load_knowledge_base, solve

app = Flask(__name__)
CONCEPTS = load_knowledge_base()


@app.get("/health")
def health():
    return jsonify({"status": "ok", "concepts": len(CONCEPTS)})


@app.get("/topics")
def topics():
    return jsonify(
        [
            {"id": c["id"], "title": c["title"], "subject": c["subject"]}
            for c in CONCEPTS
        ]
    )


@app.post("/solve")
def solve_route():
    data = request.get_json(silent=True) or {}
    question = data.get("question", "")
    if not isinstance(question, str) or not question.strip():
        return jsonify({"error": "JSON body must contain a 'question' string."}), 400
    return jsonify(solve(question, CONCEPTS))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
