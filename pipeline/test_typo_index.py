import itertools
import sqlite3
import unittest

from typo_index import build_typo_index, signatures


class TypoIndexTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("CREATE TABLE entry(id INTEGER PRIMARY KEY, search_key TEXT)")
        words = [
            "".join(chars)
            for length in range(2, 6)
            for chars in itertools.product("abc", repeat=length)
        ]
        self.db.executemany("INSERT INTO entry(search_key) VALUES(?)",
                            ((word,) for word in words + ["abca"]))
        build_typo_index(self.db)
        self.rows = self.db.execute("SELECT id, search_key FROM entry").fetchall()

    def candidates(self, query):
        vals = sorted(signatures(query))
        marks = ",".join("?" for _ in vals)
        return {row[0] for row in self.db.execute(
            f"SELECT DISTINCT entry_id FROM entry_typo_key WHERE signature IN ({marks})", vals
        )}

    def test_candidate_recall_exhaustive(self):
        for _, query in self.rows:
            if len(query) < 3:
                continue
            edits = {query}
            for i in range(len(query) + 1):
                for char in "abc":
                    edits.add(query[:i] + char + query[i:])
                    if i < len(query):
                        edits.add(query[:i] + char + query[i+1:])
                if i < len(query):
                    edits.add(query[:i] + query[i+1:])
                if i + 1 < len(query):
                    edits.add(query[:i] + query[i+1] + query[i] + query[i+2:])
            expected = {entry_id for entry_id, word in self.rows if word in edits}
            self.assertTrue(expected <= self.candidates(query), query)

    def test_pk_index_used_and_homonyms_preserved(self):
        plan = self.db.execute(
            "EXPLAIN QUERY PLAN SELECT DISTINCT entry_id FROM entry_typo_key WHERE signature IN (?, ?)",
            ("abc", "abca")
        ).fetchall()
        self.assertTrue(any("SEARCH entry_typo_key" in row[3] for row in plan))
        ids = {entry_id for entry_id, word in self.rows if word == "abca"}
        self.assertEqual(len(ids), 2)
        self.assertTrue(ids <= self.candidates("abac"))
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])


if __name__ == "__main__":
    unittest.main()
