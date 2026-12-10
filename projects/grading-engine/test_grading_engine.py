import random
import tempfile
import unittest
from pathlib import Path

from grading_engine import GradeBook, Quiz, load_questions


class GradingTests(unittest.TestCase):
    def setUp(self):
        self.bank = load_questions()

    def test_shuffling_keeps_the_right_answer(self):
        by_text = {q["q"]: q["options"][q["answer"]] for q in self.bank}
        for item in Quiz(self.bank, rng=random.Random(1)).items:
            self.assertEqual(item["options"][item["answer"]], by_text[item["q"]])

    def test_grading(self):
        quiz = Quiz(self.bank, size=4, rng=random.Random(2))
        right = [item["answer"] for item in quiz.items]
        self.assertEqual(quiz.grade(right), (4, 4, 100.0))
        self.assertEqual(quiz.grade([None] * 4), (0, 4, 0.0))

    def test_gradebook_stats_and_export(self):
        with tempfile.TemporaryDirectory() as folder:
            book = GradeBook(Path(folder) / "t.db")
            self.assertEqual(book.stats()["attempts"], 0)
            book.save("Mona", 8, 10, 80.0, 90)
            book.save("=cmd", 4, 10, 40.0, 60)
            self.assertEqual(book.stats(), {"attempts": 2, "average": 60.0, "best": 80.0, "pass_rate": 50.0})
            book.export_csv(Path(folder) / "out.csv")
            text = (Path(folder) / "out.csv").read_text(encoding="utf-8-sig")
            self.assertIn("'=cmd", text)
            book.close()


if __name__ == "__main__":
    unittest.main()
