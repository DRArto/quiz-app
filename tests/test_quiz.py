import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from quiz import Quiz, Question, default_bank, filter_questions


def make_question(answer=1, difficulty="easy", category="general"):
    return Question(
        "Pick the second option?",
        ("first", "second", "third"),
        answer,
        category,
        difficulty,
        "Because the question says so.",
    )


class QuestionValidationTests(unittest.TestCase):
    def test_rejects_too_few_choices(self):
        with self.assertRaises(ValueError):
            Question("Only one?", ("yes",), 0)

    def test_rejects_answer_out_of_range(self):
        with self.assertRaises(ValueError):
            Question("Bad index?", ("a", "b"), 2)

    def test_rejects_unknown_difficulty(self):
        with self.assertRaises(ValueError):
            make_question(difficulty="impossible")


class ScoringTests(unittest.TestCase):
    def test_streak_bonus_grows_then_resets_on_a_miss(self):
        quiz = Quiz([make_question() for _ in range(4)])
        points = [quiz.answer(1).points for _ in range(3)]
        self.assertEqual(points, [10, 15, 20])  # easy=10, +5 per streak step
        self.assertEqual(quiz.answer(0).points, 0)
        self.assertEqual(quiz.result.score, 45)
        self.assertEqual(quiz.result.correct_count, 3)

    def test_harder_questions_are_worth_more(self):
        quiz = Quiz([make_question(difficulty="hard")])
        self.assertEqual(quiz.answer(1).points, 30)

    def test_late_answer_scores_zero_even_when_right(self):
        quiz = Quiz([make_question()], time_limit=5)
        record = quiz.answer(1, elapsed=6)
        self.assertFalse(record.correct)
        self.assertIsNone(record.chosen)
        self.assertEqual(record.points, 0)

    def test_answering_after_finish_raises(self):
        quiz = Quiz([make_question()])
        quiz.answer(1)
        self.assertTrue(quiz.finished)
        with self.assertRaises(ValueError):
            quiz.answer(1)

    def test_choice_out_of_range_raises_and_keeps_question(self):
        quiz = Quiz([make_question()])
        with self.assertRaises(ValueError):
            quiz.answer(9)
        self.assertFalse(quiz.finished)


class ResultTests(unittest.TestCase):
    def test_grade_and_missed_review(self):
        quiz = Quiz([make_question() for _ in range(5)])
        for _ in range(4):
            quiz.answer(1)
        quiz.answer(0)
        result = quiz.result
        self.assertEqual(result.grade, "great")  # 4/5 = 80%
        self.assertEqual(len(result.missed), 1)
        rendered = result.render()
        self.assertIn("Correct answer: second", rendered)
        self.assertIn("Because the question says so.", rendered)

    def test_perfect_grade_has_no_review(self):
        quiz = Quiz([make_question()])
        quiz.answer(1)
        self.assertEqual(quiz.result.grade, "perfect")
        self.assertNotIn("Review", quiz.result.render())


class BankTests(unittest.TestCase):
    def test_filter_by_category_and_difficulty(self):
        bank = default_bank()
        tech = filter_questions(bank, category="tech")
        self.assertTrue(tech)
        self.assertTrue(all(q.category == "tech" for q in tech))
        hard_maths = filter_questions(bank, category="maths", difficulty="hard")
        self.assertTrue(all(q.difficulty == "hard" for q in hard_maths))

    def test_seeded_shuffle_is_deterministic(self):
        bank = default_bank()
        first = [q.text for q in filter_questions(bank, count=5, seed=7)]
        second = [q.text for q in filter_questions(bank, count=5, seed=7)]
        self.assertEqual(first, second)
        self.assertEqual(len(first), 5)

    def test_count_must_be_positive(self):
        with self.assertRaises(ValueError):
            filter_questions(default_bank(), count=0)


if __name__ == "__main__":
    unittest.main()
