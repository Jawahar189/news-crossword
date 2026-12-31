import json
import unittest
from pathlib import Path

from check_puzzle import check
from player import LIMITS, play, retrieve, tokens
from run import INITIAL, update


class EngineTests(unittest.TestCase):
    def test_misses(self):
        for persona, limit in LIMITS.items():
            questions = [(str(i), "____ scored today", 4) for i in range(8)]
            result = play(persona, questions, [], lambda k, g: False)
            self.assertTrue(result["gave_up"])
            self.assertEqual(len(result["attempts"]), limit)

    def test_reset(self):
        responses = iter([False, False, True, False, False])
        p = play("sports_fan", [(str(i), "____ wins race", 4) for i in range(5)],
                 ["John wins race"], lambda k, g: next(responses))
        self.assertFalse(p["gave_up"])
        self.assertEqual(p["words_solved"], 1)

    def test_context(self):
        self.assertEqual(retrieve("____ wins race", 4, [tokens("Jane wins race")])[0], "JANE")
        self.assertEqual(retrieve("____ wins race", 4, [tokens("Jane leads polls")])[0], "")

    def test_feedback(self):
        policy = dict.fromkeys(INITIAL, 1)
        self.assertEqual(update(policy, dict.fromkeys(policy, 5))[0], policy)
        self.assertEqual(sum(update(policy, dict.fromkeys(policy, 4))[0].values()), 2)
        scores = dict(sports=8, entertainment=7, current_affairs=5)
        self.assertEqual(update(policy, scores)[0]["current_affairs"], 2)

    def test_outputs(self):
        paths = sorted(Path("results").glob("*-?.json"))
        self.assertEqual(len(paths), 8)
        days = set()
        for path in paths:
            puzzle = json.loads(path.read_text(encoding="utf8"))
            self.assertEqual(check(puzzle), [])
            days.add(puzzle["news_date"])
            self.assertEqual(puzzle["puzzle_id"], path.stem)
        self.assertEqual(len(days), 8)


if __name__ == "__main__":
    unittest.main()