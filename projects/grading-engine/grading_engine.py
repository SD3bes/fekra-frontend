"""Automated Student Assessment & Grading Engine (Python 3, Tkinter, SQLite).

Run:  python grading_engine.py
Only the standard library is used. Results are saved in results.db.
"""
import csv
import json
import random
import sqlite3
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUIZ_SIZE = 10
SECONDS_PER_QUIZ = 300
PASS_MARK = 60


def load_questions(path=HERE / "questions.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class Quiz:
    """A randomized set of questions: question order and option order are shuffled."""

    def __init__(self, bank, size=QUIZ_SIZE, rng=None):
        rng = rng or random.Random()
        self.items = []
        for question in rng.sample(bank, min(size, len(bank))):
            options = list(question["options"])
            correct = options[question["answer"]]
            rng.shuffle(options)
            self.items.append({"topic": question["topic"], "q": question["q"],
                               "options": options, "answer": options.index(correct)})

    def grade(self, answers):
        """answers[i] is the chosen option index, or None when skipped."""
        correct = sum(1 for item, chosen in zip(self.items, answers) if chosen == item["answer"])
        total = len(self.items)
        return correct, total, round(100 * correct / total, 1)


class GradeBook:
    def __init__(self, path=HERE / "results.db"):
        self.db = sqlite3.connect(path)
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS results (
                   id INTEGER PRIMARY KEY, student TEXT NOT NULL, correct INTEGER,
                   total INTEGER, percent REAL, seconds INTEGER, taken_at TEXT)""")
        self.db.commit()

    def save(self, student, correct, total, percent, seconds):
        with self.db:
            self.db.execute(
                "INSERT INTO results (student, correct, total, percent, seconds, taken_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (student, correct, total, percent, seconds, time.strftime("%Y-%m-%d %H:%M")))

    def rows(self):
        return self.db.execute(
            "SELECT student, correct, total, percent, seconds, taken_at "
            "FROM results ORDER BY percent DESC, seconds ASC").fetchall()

    def stats(self):
        count, average, best, passed = self.db.execute(
            "SELECT COUNT(*), AVG(percent), MAX(percent), SUM(percent >= ?) FROM results",
            (PASS_MARK,)).fetchone()
        return {"attempts": count, "average": round(average or 0, 1),
                "best": best or 0, "pass_rate": round(100 * (passed or 0) / count, 1) if count else 0}

    def export_csv(self, path):
        with open(path, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            writer.writerow(["student", "correct", "total", "percent", "seconds", "taken_at"])
            for row in self.rows():
                name = row[0]
                if name.startswith(("=", "+", "-", "@")):  # stop spreadsheet formula injection
                    name = "'" + name
                writer.writerow((name,) + tuple(row[1:]))

    def close(self):
        self.db.close()


def run_app():
    import tkinter as tk
    from tkinter import filedialog, messagebox

    bank = load_questions()
    book = GradeBook()
    root = tk.Tk()
    root.title("Fekra Tech Grading Engine")
    root.geometry("640x480")
    frame = tk.Frame(root, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    state = {"job": None}

    def clear():
        if state["job"]:
            root.after_cancel(state["job"])
            state["job"] = None
        for child in frame.winfo_children():
            child.destroy()

    def label(text, size=11, bold=False, **pack):
        widget = tk.Label(frame, text=text, wraplength=580, justify="left",
                          font=("Segoe UI", size, "bold" if bold else "normal"))
        widget.pack(anchor="w", **pack)
        return widget

    def home():
        clear()
        label("Python Assessment", 20, True, pady=(0, 8))
        label(f"{min(QUIZ_SIZE, len(bank))} random questions, {SECONDS_PER_QUIZ // 60} minutes.")
        label("Student name", pady=(16, 2))
        name = tk.Entry(frame, width=32, font=("Segoe UI", 12))
        name.pack(anchor="w")
        name.focus()

        def start():
            if not name.get().strip():
                messagebox.showinfo("Name needed", "Type your name to start.")
                return
            quiz_screen(name.get().strip(), Quiz(bank))

        tk.Button(frame, text="Start quiz", command=start, width=18).pack(anchor="w", pady=14)
        tk.Button(frame, text="Teacher dashboard", command=dashboard, width=18).pack(anchor="w")

    def quiz_screen(student, quiz):
        answers = [None] * len(quiz.items)
        started = time.monotonic()
        position = {"i": 0}

        def finish():
            seconds = min(SECONDS_PER_QUIZ, int(time.monotonic() - started))
            correct, total, percent = quiz.grade(answers)
            book.save(student, correct, total, percent, seconds)
            clear()
            label(f"{percent}%", 36, True)
            verdict = "Passed" if percent >= PASS_MARK else "Not passed yet"
            label(f"{verdict}: {correct} of {total} correct in {seconds} s.", 13, pady=8)
            tk.Button(frame, text="Back to start", command=home).pack(anchor="w", pady=12)

        def show():
            clear()
            i = position["i"]
            item = quiz.items[i]
            clock = label("", 11, True)
            label(f"Question {i + 1} of {len(quiz.items)}  ·  {item['topic']}", pady=(8, 4))
            label(item["q"], 14, True, pady=(0, 10))
            choice = tk.IntVar(value=-1 if answers[i] is None else answers[i])

            def pick():
                answers[i] = choice.get()

            for index, text in enumerate(item["options"]):
                tk.Radiobutton(frame, text=text, variable=choice, value=index, command=pick,
                               font=("Segoe UI", 11)).pack(anchor="w")

            def go(step):
                position["i"] += step
                show()

            buttons = tk.Frame(frame)
            buttons.pack(anchor="w", pady=16)
            tk.Button(buttons, text="Previous", command=lambda: go(-1),
                      state="normal" if i else "disabled").pack(side="left")
            if i < len(quiz.items) - 1:
                tk.Button(buttons, text="Next", command=lambda: go(1)).pack(side="left", padx=8)
            tk.Button(buttons, text="Submit", command=finish).pack(side="left", padx=8)

            def tick():
                left = SECONDS_PER_QUIZ - int(time.monotonic() - started)
                if left <= 0:
                    state["job"] = None
                    finish()
                    return
                clock.config(text=f"Time left {left // 60:02d}:{left % 60:02d}")
                state["job"] = root.after(500, tick)

            tick()

        show()

    def dashboard():
        clear()
        stats = book.stats()
        label("Teacher dashboard", 18, True, pady=(0, 8))
        label(f"Attempts {stats['attempts']}  ·  Average {stats['average']}%  ·  "
              f"Best {stats['best']}%  ·  Pass rate {stats['pass_rate']}%", pady=(0, 10))
        table = tk.Listbox(frame, font=("Consolas", 10), height=14)
        table.pack(fill="both", expand=True)
        for student, correct, total, percent, seconds, taken in book.rows():
            table.insert("end", f"{student[:20]:<20} {correct}/{total}  {percent:>5}%  {seconds:>4}s  {taken}")

        def export():
            path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="results.csv")
            if path:
                book.export_csv(path)

        buttons = tk.Frame(frame)
        buttons.pack(anchor="w", pady=10)
        tk.Button(buttons, text="Export CSV", command=export).pack(side="left")
        tk.Button(buttons, text="Back", command=home).pack(side="left", padx=8)

    home()
    root.mainloop()
    book.close()


if __name__ == "__main__":
    run_app()
