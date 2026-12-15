"""Offline integration checks using the shipped articles and their annotations."""
import unittest

from evaluation import Evaluation, evaluate, OUTPUT
from webapp import Batch, analyze_batch, demo


class NewsAnalysisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.articles = demo()[:10]
        cls.batch = analyze_batch(Batch(articles=cls.articles, count=3,
                                        tasks={"Related", "Topic", "Cluster", "Summary"}))

    def test_originals_and_references(self):
        self.assertFalse(self.batch["notices"])
        rows = self.batch["rows"]
        originals = {a.name: a.text for a in self.articles}
        self.assertEqual(len(rows), len(originals))
        for row in rows:
            self.assertNotIn("Category", row)
            text = originals[row["FileName"]]
            self.assertEqual(row["Document"], text)
            self.assertEqual(row["Summary"], "".join(text[a:b] for a, b in row["SummarySpans"]))
            self.assertNotIn(row["FileName"], [item["file"] for item in row["Related"]])
            for key in ("Topic", "Cluster"):
                profile = row[key]
                members = {r["FileName"] for r in rows if r[key]["id"] == profile["id"]}
                self.assertEqual(profile["size"], len(members))
                self.assertTrue(profile["name"] and profile["extracts"])
                for item in profile["extracts"]:
                    self.assertIn(item["file"], members)
                    self.assertIn(item["text"], originals[item["file"]])

    @unittest.skipUnless((OUTPUT / "eval_classification.joblib").exists(), "requires classification model")
    def test_evaluate_only_selected_files_in_given_order(self):
        files = ["news_0008.txt", "news_0002.txt", "news_0005.txt"]
        report = evaluate(Evaluation(task="classification", source="selected",
                                     methods=["SVM"], files=files, size=len(files)))
        self.assertEqual(report["truth"], ["体育", "娱乐", "教育"])
        self.assertEqual(report["files"], files)
        self.assertEqual(sum(map(sum, report["scores"]["SVM"]["matrix"])), len(files))


if __name__ == "__main__":
    unittest.main()
