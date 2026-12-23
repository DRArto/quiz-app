# Quiz App — Day 2 of 99

A small, dependency-free Python quiz app: a built-in question bank across
science, maths and tech, deterministic shuffling with a seed, streak
scoring, an optional per-question time limit, and a review of every
question you missed — with the correct answer and why.

Part of a 99-projects series, one original project per day. The project
list was inspiration only; this implementation is original.

## Run

Scripted demo (four correct in a row, then a miss, so you can see the
streak bonus and the missed-question review):

```bash
python3 quiz.py
```

```
✓ How many sides does a hexagon have? (+10)
✓ Which element has the chemical symbol 'Fe'? (+35)
✓ Which organ pumps blood around the human body? (+20)
✓ Which gas do plants absorb for photosynthesis? (+35)
✗ Which data structure serves items first-in, first-out? (+0)

Score: 100 points (4/5 correct) — great

Review your misses:
- Which data structure serves items first-in, first-out?
  Correct answer: Queue
  Why: A queue is FIFO; a stack is last-in, first-out.
```

Play it yourself:

```bash
python3 quiz.py --play
python3 quiz.py --play --category tech --difficulty hard --count 3
python3 quiz.py --play --time-limit 15   # seconds allowed per question
```

## Scoring

| Difficulty | Base points |
|---|---|
| easy | 10 |
| medium | 20 |
| hard | 30 |

Consecutive correct answers earn a streak bonus: +5 for the second in a
row, +10 for the third, and so on. A miss (or running out of time)
resets the streak.

## Use as a library

```python
from quiz import Quiz, Question, default_bank, filter_questions

questions = filter_questions(default_bank(), category="science", count=3, seed=7)
quiz = Quiz(questions, time_limit=20)
while not quiz.finished:
    question = quiz.current
    print(question.text, question.choices)
    quiz.answer(0, elapsed=3.2)   # choice index + seconds taken
print(quiz.result.render())

# Or bring your own questions:
mine = [Question("2 + 2?", ("3", "4"), 1, "maths", "easy", "Basic addition.")]
```

Invalid questions (fewer than two choices, answer index out of range,
unknown difficulty), out-of-range choices, and answering after the quiz
has finished all raise `ValueError`.

## Tests

```bash
python3 -m unittest discover -s tests -v
```
