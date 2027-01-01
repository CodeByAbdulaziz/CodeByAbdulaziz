import unittest

from scripts.recent_work import END, START, USERNAME, recent_table, replace_section


def change(day, message="Check sales data", login=USERNAME):
    return {
        "author": {"login": login},
        "sha": "a" * 40,
        "commit": {"committer": {"date": f"2027-01-{day:02d}T12:00:00Z"}, "message": message},
    }


class RecentWorkTests(unittest.TestCase):
    def test_latest_three_public_projects_only(self):
        table = recent_table({
            "qarenha": change(4),
            "csv-check": change(5),
            "smart-energy-monitor": change(1),
            "saudi-retailpulse": change(2),
            "unlisted": change(9),
            "smart-shopping-cart": change(8, login="github-actions[bot]"),
            "arabic-receipt-ocr": None,
        })
        self.assertEqual(table.count("/commit/"), 3)
        self.assertLess(table.index("CSV Check"), table.index("Qarenha"))
        self.assertLess(table.index("Qarenha"), table.index("Saudi RetailPulse"))

    def test_commit_subject_is_plain_text(self):
        table = recent_table({"csv-check": change(1, "Compare A & B <img>\n\nDetails")})
        self.assertIn("Compare A &amp; B &lt;img&gt;", table)
        self.assertNotIn("Details", table)
        self.assertIn("/csv-check/commit/" + "a" * 40, table)

    def test_only_the_marked_section_is_replaced(self):
        old = f"Header\n{START}\nOld\n{END}\nFooter"
        new = replace_section(old, "New")
        self.assertEqual(new, f"Header\n{START}\n\nNew\n\n{END}\nFooter")
        self.assertEqual(replace_section(new, "New"), new)
        for broken in ("", old + START, END + START):
            with self.assertRaises(ValueError):
                replace_section(broken, "New")
