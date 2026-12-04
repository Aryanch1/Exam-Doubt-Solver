#!/usr/bin/env python3
"""Command line interface for the Exam Doubt Solver.

Usage:
    python solve.py "why is the sky blue"
    python solve.py            (then type doubts interactively)
"""

import sys

from solver import format_answer, solve


def main(argv):
    if len(argv) > 1:
        question = " ".join(argv[1:])
        print(format_answer(solve(question)))
        return 0
    print("Exam Doubt Solver. Type a study doubt, or 'quit' to stop.")
    while True:
        try:
            question = input("\nYour doubt: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if question.lower() in {"quit", "exit", "q"}:
            return 0
        if question:
            print()
            print(format_answer(solve(question)))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
