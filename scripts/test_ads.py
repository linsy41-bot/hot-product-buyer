import contextlib, datetime as dt, io, os, sys, tempfile, unittest
import ads
Z = "\u200b"
def en(i, d, who, copy, low=False, state="Active", multi=False):
    return "\n".join([state] + (["Low impression count"] if low else []) + [Z, f"Library ID: {i}", d, "Platforms", Z] + (["This ad has multiple versions"] if multi else [])
                     + ["See ad details", who, "Sponsored", copy] + (["Low impression count"] if low else []) + ["0:00 / 0:24", Z])
LONG = "Tired of a messy counter? This rack keeps lids and ladles in one place."


class T(unittest.TestCase):
    def test_english(self):
        got, skip = ads.parse("\n".join([en(1, "Started running on Feb 2, 2026", "Shop A", LONG, multi=True), en(2, "Started running on Dec 6, 2026", "Shop B", "x", low=True),
                                         en(3, "Started running on Dec 7, 2026", "Shop C", "y"), en(4, "Nov 27, 2026 - Dec 1, 2026", "Shop D", "z", low=True, state="Inactive")]))
        self.assertEqual([(a["id"], a["low"], a["multi"]) for a in got], [("1", False, True), ("2", True, False), ("3", False, False)])
        self.assertEqual((skip, got[0]["start"], got[0]["copy"]), (1, dt.date(2026, 2, 2), LONG))
    def test_chinese(self):
        got, _ = ads.parse(f"投放中\n低展示次数\n{Z}\n资料库编号：9\n2026年6月17日开始投放\n平台\n这条广告有多种版本\n查看广告详情\n达人甲和品牌乙\n赞助内容\n{LONG}\n0:00 / 0:22")
        self.assertEqual((got[0]["who"], got[0]["low"], got[0]["multi"], got[0]["start"]), (["达人甲", "品牌乙"], True, True, dt.date(2026, 6, 17)))
    def test_group(self):
        d = "Started running on Dec 1, 2026"
        g = ads.group(ads.parse("\n".join([en(1, d, "P1 with Brand", "one"), en(2, d, "P2 with Brand", "two"), en(3, d, "M1", LONG), en(4, d, "M2", LONG),
                                           en(5, d, "K1 with Amazon.com", "three"), en(6, d, "K2 with Amazon.com", "four"), en(7, d, "J1 with Joy Creators", "five"), en(8, d, "J2 with Joy Creators", "six")]))[0])
        self.assertEqual(sorted(len(x[2]) for x in g), [1, 1, 1, 1, 2, 2]); self.assertIn("Brand", [x[0] for x in g])
    def run_cli(self, text, *args):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.txt")
            with open(p, "w", encoding="utf-8") as f: f.write(text)
            old, sys.argv = sys.argv, ["ads.py", p, "--date", "2026-12-22", *args]
            try:
                with contextlib.redirect_stdout(io.StringIO()) as o, contextlib.redirect_stderr(io.StringIO()): ads.main()
            finally: sys.argv = old
            return o.getvalue()
    B = "123456789|2026-02-02|||UNice Hair|Ready in 3 seconds #gluelesswig\n223456789|2026-12-20|低展示||Shop B|wig sale\n323456789|2026-12-01||多版本|ISEE HAIR|half wig\n423456789|2026-12-01|||ISEE Hair Beauty with Joy|curly half wig\n坏行|x\n"
    def test_brief_lines(self):
        got, _ = ads.parse(self.B)
        self.assertEqual([(a["id"], a["low"], a["multi"], a["who"]) for a in got], [("123456789", False, False, ["UNice Hair"]), ("223456789", True, False, ["Shop B"]), ("323456789", False, True, ["ISEE HAIR"]), ("423456789", False, False, ["ISEE Hair Beauty", "Joy"])])
    def test_brief_landing(self):
        got, _ = ads.parse("123456789|2026-02-02|||A|buy | now|https://a.com/p?x=1\n")
        self.assertEqual((got[0]["copy"], got[0]["landing"]), ("buy | now", "https://a.com/p?x=1"))
    def test_only_keeps_hashtag_and_warns_unreviewed(self):
        out = self.run_cli(self.B, "--only", "wig"); self.assertIn("留下 4 条", out); self.assertIn("还没逐条看过", out)
        self.assertNotIn("还没逐条看过", self.run_cli(self.B, "--reviewed"))
    def test_alike_brands_flagged(self):
        self.assertEqual(ads.alike(["ISEE HAIR", "ISEE Hair Beauty", "UNice"]), [["ISEE HAIR", "ISEE Hair Beauty"]])
    def test_json_needs_source(self):
        with self.assertRaises(SystemExit): self.run_cli(self.B, "--json", "x.json")


class SameShop(unittest.TestCase):
    def test_same_landing_site_is_one_seller(self):
        got, _ = ads.parse("1000000000001|2026-06-01|||ISEE HAIR|half wig sale|https://iseehair.com/a\n1000000000002|2026-07-01|||ISEE Hair Beauty|new curls|https://www.iseehair.com/b\n"
                           "1000000000003|2026-07-02|||Maker One|on sale|https://www.amazon.com/dp/1\n1000000000004|2026-07-03|||Maker Two|new in|https://www.amazon.com/dp/2\n")
        self.assertEqual(len(ads.group(got)), 3)

    def test_brand_is_the_last_name_on_the_page(self):
        got, _ = ads.parse("1000000000001|2026-06-01|||Daily Life with Sarah with M.Shop|see it|https://m.shop.example/a\n")
        self.assertEqual(ads.group(got)[0][0], "M.Shop")


if __name__ == "__main__": unittest.main()
