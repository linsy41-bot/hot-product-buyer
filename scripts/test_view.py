import datetime as dt, os, tempfile, unittest
import view

S = dict(title="热度", unit="点", url="https://a.com", **{"from": "2026-12-01"})


class T(unittest.TestCase):
    def test_reads_google_table(self):
        self.assertEqual(view.read_table("x\ty1\n\u202aDec 19, 2021\u202c\t12\n\u202aDec 26, 2021\u202c\t<1\n2022年1月2日\t100"), [(dt.date(2021, 12, 19), 12), (dt.date(2021, 12, 26), 0), (dt.date(2022, 1, 2), 100)])
    def test_series_from_file(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "t.txt"), "w", encoding="utf-8") as f: f.write("\n".join(f"Dec {i}, 2026\t{i}" for i in range(1, 8)))
            self.assertEqual(view.series(dict(title="a", unit="b", url="https://a.com", file="t.txt"), d)["points"][-1], (dt.date(2026, 12, 7), 7))
    def test_bad_series_rejected(self):
        for bad in (dict(values=[1, 2, 3]), dict(values=[1, 2, 3, 4, -5]), dict(values=[1, 2, 3, 4, "5"]), dict(file="没有.txt"), dict(values=[1] * 6, url="x"), dict(points=[["2026-12-02", 1], ["2026-12-01", 2]] * 3)):
            with self.assertRaises(ValueError, msg=str(bad)): view.series({**S, **bad})
        with self.assertRaises(ValueError): view.series(dict(S, values=[1] * 9), today=dt.date(2026, 12, 5))
    def test_line_breaks_at_gap(self):
        g = view.line(view.series(dict(S, values=[1, 2, None, 4, 5, 6]))); self.assertEqual(g.count("<polyline"), 2)
        self.assertIn("<svg", view.line(view.series(dict(S, values=[0] * 5))))
    def test_this_year_against_last(self):
        d0, w = dt.date(2024, 12, 1), dt.timedelta(days=7)
        pts = [[str(d0 + w * i), 20 if i % 52 > 3 else 90] for i in range(107)]  # 每年 12 月冲高
        s = view.series(dict(title="搜索热度，近五年", unit="点", url="https://a.com", points=pts)); g = view.versus(s)
        self.assertIn("今年对去年（搜索热度）", g); self.assertEqual(g.count("<polyline"), 2); self.assertIn("第 5 到 8 周平均 20", g)
        self.assertEqual(view.versus(view.series(dict(S, values=list(range(60))))), "")
    def test_links_are_clickable_and_safe(self):
        t = view.linkify("打开 https://a.com/?q=1&b=2 ，<b>"); self.assertIn('<a href="https://a.com/?q=1&amp;b=2"', t); self.assertNotIn("<b>", t)
    def test_donut_adds_rest(self):
        self.assertIn("其他<b>10%", view.donut([("甲", 60), ("乙", 30)])); self.assertNotIn("其他", view.donut([("甲", 100)]))
    def test_doors(self):
        d = dict(view.doors("Knee Massager", "https://www.brand.com/p", "美国"))
        self.assertTrue(d["TikTok 视频"].endswith("/tag/kneemassager")); self.assertTrue(d["Google 广告"].endswith("region=US&domain=brand.com")); self.assertIn("country=US", d["Meta 广告"])
        self.assertNotIn("Google 广告", dict(view.doors("x y", "https://www.amazon.com/dp/1"))); self.assertIn("country=ALL", dict(view.doors("x y", "", "火星"))["Meta 广告"])


class FaultySearchWindow(unittest.TestCase):
    """Google Trends 2026 年春天那段坏数据，不能进图，也不能进判断。"""

    def curve(self, url="https://trends.google.com/trends/explore?q=x", high=100):
        d0 = dt.date(2024, 12, 1)
        v = [high if dt.date(2026, 3, 22) <= d0 + dt.timedelta(7 * i) <= dt.date(2026, 7, 4) else 20 for i in range(108)]
        return view.series({"title": "搜索", "unit": "分", "url": url, "from": d0.isoformat(), "step": 7, "values": v})

    def test_window_is_dropped_and_explained(self):
        s = self.curve()
        self.assertEqual(max(v for _, v in s["points"] if v is not None), 20)
        self.assertIn("数据本身出错", s["note"])

    def test_no_false_peak(self):
        self.assertFalse(view.peaked(self.curve()["points"]))

    def test_plain_dates_and_missing_unit_are_fine(self):
        self.assertEqual(view.read_table("2021-12-19 5\n2021-12-26 <1"), [(dt.date(2021, 12, 19), 5), (dt.date(2021, 12, 26), 0)])
        s = view.series({"title": "搜索", "url": "https://trends.google.com/trends/explore?q=x", "from": "2024-01-07", "step": 7, "values": [1, 2, 3, 4, 5]})
        self.assertEqual(s["unit"], "最高点为 100")

    def test_other_sources_are_left_alone(self):
        self.assertEqual(max(v for _, v in self.curve("https://example.com/x")["points"]), 100)


class NewTrends(unittest.TestCase):
    """新版 Google Trends：看五年每月一个数，看 12 个月每周一个数，最后一段可能没过完。"""
    V = "19 12 9 9 8 8 7 7 8 6 9 13 19 19 33 46 33 24 35 31 34 48 45 56 78 51 41 38 28 27 23 20 21 20 20 32 59 28 23 21 20 20 28 31 24 24 22 44 89 44 29 35 88 70 69 25 20 21 18 36 100".split()

    def raw(self, word="knee massager"):
        name = {v: k for k, v in view.MONTHS.items()}
        return "\n".join(f"{name[(11 + i) % 12 + 1]} {2021 + (11 + i) // 12}, {word}: {v}" for i, v in enumerate(self.V)) + ", Values for this point have partial data available"

    def curve(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "t.txt"), "w", encoding="utf-8") as f:
                f.write(self.raw())
            return view.series(dict(title="搜索", url="https://trends.google.com/explore?q=x", file="t.txt"), d)

    def test_months_are_read_and_the_unfinished_one_is_left_out(self):
        t = view.read_table(self.raw())
        self.assertEqual((len(t), t[0], t[-1]), (60, (dt.date(2021, 12, 1), 19), (dt.date(2026, 11, 1), 36)))
        self.assertIn("12 月还没过完，目前 100", self.curve()["note"])

    def test_weeks_across_new_year(self):
        t = view.read_table("Dec 21 - Dec 28, 2025, r36s: 93\nDec 28, 2025 - Jan 4, 2026, r36s: 58\nJan 4 - Jan 11, 2026, r36s: <1\nDec 20 - Dec 27, 2026, r36s: 100, Values for this point have partial data available")
        self.assertEqual(t, [(dt.date(2025, 12, 21), 93), (dt.date(2025, 12, 28), 58), (dt.date(2026, 1, 4), 0)])

    def test_months_compare_with_the_same_month(self):
        p = self.curve()["points"]
        self.assertEqual((view.yoy_text(p), view.after_text(p)), ("11 月整月 36，去年同月 44", "去年接下来 12 月 89，1 月 44"))
        self.assertIn("去年这时往后", view.versus(self.curve()))

    def test_every_month_touching_the_fault_is_dropped(self):
        self.assertEqual([d.month for d, v in self.curve()["points"] if v is None], [3, 4, 5, 6, 7])

    def test_two_words_in_one_file_are_refused(self):
        self.assertRaises(ValueError, view.read_table, self.raw() + "\n" + self.raw("door hinge"))

    def test_month_rows_from_a_sheet(self):
        self.assertEqual(view.read_table("Month,knee massager\n2021-12,19\n2022-01,<1"), [(dt.date(2021, 12, 1), 19), (dt.date(2022, 1, 1), 0)])


if __name__ == "__main__": unittest.main()
