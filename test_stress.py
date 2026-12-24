import unittest
from evals.stress_score import score, summarize
from evals.stress_data import allocation, build
from evals.task_density import plan


class StressTests(unittest.TestCase):
    def setUp(self):
        self.refs = [dict(task="Check "+noun, owner="Bo", deadline="Friday", segment=q)
                     for q,noun in zip((1,3,5),("slides","forms","notes"))]

    def evaluate(self, actions, status=200):
        return score({"expected_actions":self.refs},
                     {"output":{"actions":actions},"status":status})

    def test_duplicate_cannot_hide_a_miss(self):
        metrics = self.evaluate([self.refs[0],self.refs[0],self.refs[2]])
        self.assertEqual((metrics["tp"],metrics["fp"],metrics["fn"]), (2,1,1))
        self.assertEqual(metrics["duplicates"],1)
        self.assertEqual(metrics["middle_gap_pp"],100)
        self.assertIsNone(metrics["positions"][1]["recall"])

    def test_field_errors(self):
        result = self.evaluate([dict(self.refs[0],owner="Pat",deadline="by Friday")])
        self.assertEqual(result["owner_accuracy"],0)
        self.assertEqual(result["deadline_accuracy"],1)
        self.assertEqual(result["tp"],1)

    def test_failure_is_separate(self):
        failed = self.evaluate([],502)
        empty = self.evaluate([])
        self.assertIsNone(failed["recall"])
        self.assertEqual(empty["recall"],0)
        result = summarize([failed,empty,self.evaluate(self.refs)])
        self.assertEqual(result["micro_recall"],0.5)
        self.assertEqual(result["macro_precision"],{"n":1,"value":1})
        self.assertEqual(result["end_to_end_recall"],1/3)

    def test_no_credit_for_negation_or_wrong_verb(self):
        self.assertEqual(self.evaluate([dict(task="Do not check slides"),
                                        dict(task="Archive notes")])["tp"],0)

    def test_allocation(self):
        for r in plan():
            self.assertEqual(sum(allocation(r["expected_tasks"],r["distribution"])), r["expected_tasks"])

    def test_repeatable_if_local_tokenizer_available(self):
        import shadow
        enc = shadow.local_encoding()
        if not enc:
            self.skipTest("No local tokenizer cache")
        for r in plan():
            if r["input_tokens"] > 5000:
                break
            case = build(r,enc)
            self.assertEqual(build(r,enc),case)
            self.assertEqual(len(enc.encode_ordinary(case["transcript"])),r["input_tokens"])
            self.assertEqual(len(case["expected_actions"]),r["expected_tasks"])
