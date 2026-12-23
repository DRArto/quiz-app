"""Day 2 of 99: a small dependency-free quiz app.

Features
--------
- A built-in question bank across categories and difficulties.
- Deterministic shuffling with a seed, so a quiz can be replayed or shared.
- Streak scoring: consecutive correct answers earn a growing bonus.
- Optional per-question time limit (answers that arrive late score zero).
- A missed-question review at the end, with the correct answer and why.

Run ``python3 quiz.py`` for a scripted demo, or ``python3 quiz.py --play``
to answer in the terminal.
"""

from __future__ import annotations

import argparse
import random
import time
from dataclasses import dataclass, field

POINTS = {"easy": 10, "medium": 20, "hard": 30}
STREAK_BONUS = 5  # extra points per step of a correct-answer streak


@dataclass(frozen=True)
class Question:
    text: str
    choices: tuple[str, ...]
    answer: int  # index into choices
    category: str = "general"
    difficulty: str = "easy"
    explanation: str = ""

    def __post_init__(self) -> None:
        if len(self.choices) < 2:
            raise ValueError("a question needs at least two choices")
        if not 0 <= self.answer < len(self.choices):
            raise ValueError("answer index out of range")
        if self.difficulty not in POINTS:
            raise ValueError(f"unknown difficulty: {self.difficulty!r}")

    @property
    def correct_choice(self) -> str:
        return self.choices[self.answer]


@dataclass
class AnswerRecord:
    question: Question
    chosen: int | None  # None means the answer timed out
    correct: bool
    points: int


@dataclass
class QuizResult:
    records: list[AnswerRecord] = field(default_factory=list)

    @property
    def score(self) -> int:
        return sum(r.points for r in self.records)

    @property
    def max_score(self) -> int:
        # Base points only; streak bonuses can push the score above this.
        return sum(POINTS[r.question.difficulty] for r in self.records)

    @property
    def correct_count(self) -> int:
        return sum(1 for r in self.records if r.correct)

    @property
    def total(self) -> int:
        return len(self.records)

    @property
    def missed(self) -> list[AnswerRecord]:
        return [r for r in self.records if not r.correct]

    @property
    def grade(self) -> str:
        if not self.total:
            return "no questions answered"
        ratio = self.correct_count / self.total
        if ratio == 1:
            return "perfect"
        if ratio >= 0.8:
            return "great"
        if ratio >= 0.6:
            return "good"
        if ratio >= 0.4:
            return "keep practising"
        return "warm-up round"

    def render(self) -> str:
        lines = [
            f"Score: {self.score} points "
            f"({self.correct_count}/{self.total} correct) — {self.grade}"
        ]
        if self.missed:
            lines.append("\nReview your misses:")
            for record in self.missed:
                q = record.question
                lines.append(f"- {q.text}")
                lines.append(f"  Correct answer: {q.correct_choice}")
                if q.explanation:
                    lines.append(f"  Why: {q.explanation}")
        return "\n".join(lines)


class Quiz:
    """One run through a set of questions, in order."""

    def __init__(
        self,
        questions: list[Question],
        *,
        seed: int | None = None,
        time_limit: float | None = None,
    ) -> None:
        if not questions:
            raise ValueError("a quiz needs at least one question")
        self.questions = list(questions)
        if seed is not None:
            random.Random(seed).shuffle(self.questions)
        self.time_limit = time_limit
        self.result = QuizResult()
        self._streak = 0
        self._index = 0

    @property
    def current(self) -> Question | None:
        if self._index >= len(self.questions):
            return None
        return self.questions[self._index]

    @property
    def finished(self) -> bool:
        return self.current is None

    def answer(self, choice: int, *, elapsed: float = 0.0) -> AnswerRecord:
        """Answer the current question.

        ``elapsed`` is how long the player took, in seconds. If a time
        limit is set and it was exceeded, the answer scores zero even
        when the choice was right.
        """
        question = self.current
        if question is None:
            raise ValueError("the quiz is already finished")
        if not 0 <= choice < len(question.choices):
            raise ValueError("choice index out of range")

        timed_out = self.time_limit is not None and elapsed > self.time_limit
        correct = not timed_out and choice == question.answer
        if correct:
            points = POINTS[question.difficulty] + STREAK_BONUS * self._streak
            self._streak += 1
        else:
            points = 0
            self._streak = 0

        record = AnswerRecord(
            question=question,
            chosen=None if timed_out else choice,
            correct=correct,
            points=points,
        )
        self.result.records.append(record)
        self._index += 1
        return record


def filter_questions(
    bank: list[Question],
    *,
    category: str | None = None,
    difficulty: str | None = None,
    count: int | None = None,
    seed: int | None = None,
) -> list[Question]:
    """Pick questions from a bank, optionally filtered and shuffled."""
    picked = [
        q
        for q in bank
        if (category is None or q.category == category)
        and (difficulty is None or q.difficulty == difficulty)
    ]
    if seed is not None:
        random.Random(seed).shuffle(picked)
    if count is not None:
        if count < 1:
            raise ValueError("count must be at least 1")
        picked = picked[:count]
    return picked


def default_bank() -> list[Question]:
    """The built-in question bank. Write your own by making Question objects."""
    return [
        Question(
            "Which planet is known as the Red Planet?",
            ("Venus", "Mars", "Jupiter", "Mercury"),
            1, "science", "easy", "Iron oxide dust gives Mars its rusty colour.",
        ),
        Question(
            "What is 15% of 200?",
            ("20", "25", "30", "35"),
            2, "maths", "easy", "10% of 200 is 20, and 5% is 10, so 15% is 30.",
        ),
        Question(
            "Which language runs natively in web browsers?",
            ("Python", "Java", "JavaScript", "C++"),
            2, "tech", "easy", "Browsers ship a JavaScript engine.",
        ),
        Question(
            "How many sides does a hexagon have?",
            ("5", "6", "7", "8"),
            1, "maths", "easy", "'Hex' is Greek for six.",
        ),
        Question(
            "Which organ pumps blood around the human body?",
            ("Liver", "Lung", "Heart", "Kidney"),
            2, "science", "easy", "The heart beats about 100,000 times a day.",
        ),
        Question(
            "What does 'HTTP' stand for?",
            (
                "HyperText Transfer Protocol",
                "High Throughput Transfer Process",
                "HyperText Transmission Program",
                "Host Transfer Text Protocol",
            ),
            0, "tech", "medium", "It is the protocol browsers use to fetch pages.",
        ),
        Question(
            "If a train travels 60 km in 45 minutes, what is its average speed?",
            ("60 km/h", "75 km/h", "80 km/h", "90 km/h"),
            2, "maths", "medium", "60 km in 0.75 h is 60 / 0.75 = 80 km/h.",
        ),
        Question(
            "Which gas do plants absorb for photosynthesis?",
            ("Oxygen", "Nitrogen", "Carbon dioxide", "Helium"),
            2, "science", "medium",
            "Plants take in carbon dioxide and release oxygen.",
        ),
        Question(
            "In Python, what does len('quiz') return?",
            ("3", "4", "5", "Error"),
            1, "tech", "medium", "'quiz' has four characters.",
        ),
        Question(
            "Which data structure serves items first-in, first-out?",
            ("Stack", "Queue", "Tree", "Graph"),
            1, "tech", "hard", "A queue is FIFO; a stack is last-in, first-out.",
        ),
        Question(
            "What is the next prime number after 29?",
            ("31", "33", "35", "37"),
            0, "maths", "hard", "30 is even and 31 has no divisors but 1 and itself.",
        ),
        Question(
            "Which element has the chemical symbol 'Fe'?",
            ("Lead", "Fluorine", "Iron", "Zinc"),
            2, "science", "hard", "Fe comes from 'ferrum', Latin for iron.",
        ),
    ]


def play_interactively(quiz: Quiz) -> QuizResult:
    while not quiz.finished:
        question = quiz.current
        assert question is not None
        print(f"\n[{question.category} · {question.difficulty}] {question.text}")
        for i, choice in enumerate(question.choices, start=1):
            print(f"  {i}. {choice}")
        started = time.monotonic()
        raw = input("Your answer (number): ").strip()
        elapsed = time.monotonic() - started
        try:
            choice = int(raw) - 1
            record = quiz.answer(choice, elapsed=elapsed)
        except ValueError:
            print("That was not a valid choice; it counts as a miss.")
            # Record the miss by answering a deliberately wrong choice.
            wrong = (question.answer + 1) % len(question.choices)
            record = quiz.answer(wrong, elapsed=elapsed)
        if record.correct:
            print(f"Correct! +{record.points} points")
        elif record.chosen is None:
            print(f"Too slow — the answer was {question.correct_choice}.")
        else:
            print(f"Not quite — the answer was {question.correct_choice}.")
    print("\n" + quiz.result.render())
    return quiz.result


def demo() -> QuizResult:
    """A scripted run: four correct in a row (streak bonus), then a miss."""
    quiz = Quiz(filter_questions(default_bank(), count=5, seed=2), seed=2)
    answers = []
    for i, question in enumerate(quiz.questions):
        choice = question.answer if i < 4 else (question.answer + 1) % len(question.choices)
        record = quiz.answer(choice)
        answers.append(
            f"{'✓' if record.correct else '✗'} {question.text} (+{record.points})"
        )
    print("\n".join(answers))
    print("\n" + quiz.result.render())
    return quiz.result


def main() -> None:
    parser = argparse.ArgumentParser(description="A small dependency-free quiz app.")
    parser.add_argument("--play", action="store_true", help="answer questions yourself")
    parser.add_argument("--category", help="only ask questions from this category")
    parser.add_argument("--difficulty", choices=sorted(POINTS), help="only this difficulty")
    parser.add_argument("--count", type=int, default=5, help="how many questions (default 5)")
    parser.add_argument("--seed", type=int, default=2, help="shuffle seed (default 2)")
    parser.add_argument(
        "--time-limit", type=float, default=None,
        help="seconds allowed per question when playing",
    )
    args = parser.parse_args()

    if not args.play:
        demo()
        return
    questions = filter_questions(
        default_bank(),
        category=args.category,
        difficulty=args.difficulty,
        count=args.count,
        seed=args.seed,
    )
    if not questions:
        raise SystemExit("No questions match that category/difficulty.")
    play_interactively(Quiz(questions, time_limit=args.time_limit))


if __name__ == "__main__":
    main()
