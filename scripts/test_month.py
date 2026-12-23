import contextlib
import io
import json
import os
import tempfile
import unittest

import month

H30 = "rank,product,category,avg_price_usd,revenue_30d_usd,units_30d,growth_30d_pct,creators,commission_pct,launch_date,window_start,window_end,new_this_week,tiktok_url\n"
HC = "window_days,rank,product,avg_price_usd,revenue_usd,units,growth_pct,creators,commission_pct,launch_date,window_start,window_end,tiktok_url\n"
URL = "https://www.tiktok.com/view/product/"
ADS = ("1000000000001|2026-06-01|||Brand A|Neck pain after work? Try this mat tonight|https://a.example/products/mat\n"
       "1000000000002|2026-12-10|||Shop B|Neck pain after work? Try this mat tonight|https://b.example/products/mat\n"
       "1000000000003|2026-12-15|低展示||Shop C|Another mat|https://c.example/mat\n"
       "1000000000004|2026-12-01|||Garage Sale|Old sofa|\n")


class Month(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = t.name
        os.mkdir(os.path.join(self.d, "b"))
        goods = [("Steady Mat", 3000, 700, "2025-01-01"), ("Gust Lamp", 3000, 210, "2025-01-01"), ("Cool Fan", 3000, 420, "2025-01-01"), ("Fresh Toy", 1000, 350, "2026-12-09"), ("Gone Cup", 3000, None, "2025-01-01")]
        self.put("b/us.csv", H30 + "".join(f"{i},{n},Beauty and Personal Care,20,60000,{m},{999.9 if n == 'Fresh Toy' else -10},50,15,{l},2026-11-19,2026-12-18,no,{URL}{i}\n" for i, (n, m, w, l) in enumerate(goods, 1)))
        self.put("b/c_beauty.csv", HC + "".join(f"7,{i},{n},20,9000,{w},5,50,15,{l},2026-12-12,2026-12-18,{URL}{i}\n" for i, (n, m, w, l) in enumerate(goods, 1) if w)
                 + f"30,1,Steady Mat,20,60000,3000,-10,50,15,2025-01-01,2026-11-19,2026-12-18,{URL}1\n")
        self.put("ads.txt", ADS)

    def put(self, name, s):
        with open(os.path.join(self.d, name), "w", encoding="utf-8") as f:
            f.write(s)

    def draft(self, prev=None):
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
            month.draft(os.path.join(self.d, "b"), "2026-12-23", prev)
        return json.loads(o.getvalue())

    def full(self):
        r = self.draft()
        pick = lambda n, raw: dict(zh=n, term="massage mat", raws=[raw], call="先看着", how="讲人的故事", learn="先说场景", trap="退货多", lines=[dict(who="A", say="下班脖子疼", url="https://x.example")],
                                   prices=[dict(who="A", usd=99, url="https://a.example")], ads=dict(file="ads.txt", date="2026-12-23", url="", drop=["1000000000004"]))
        r.update(headline="结论", lead="说明", actions=["做一", "做二"], playbook=[], picks=[pick("垫子", "Steady Mat"), pick("灯", "Gust Lamp"), pick("玩具", "Fresh Toy")])
        return r

    def test_states_follow_the_agreed_lines(self):
        s = {x["raw"]: (x["heat"], x["state"]) for x in self.draft()["rows"]}
        self.assertEqual(s, {"Steady Mat": (100, "站得住"), "Gust Lamp": (30, "一阵风"), "Cool Fan": (60, "降温"), "Fresh Toy": (150, "站得住"), "Gone Cup": (None, "对不上")})

    def test_young_goods_get_a_second_number(self):
        x = {x["raw"]: x for x in self.draft()["rows"]}["Fresh Toy"]
        self.assertEqual((x["heat_real"], x["fresh"], x["growth"]), (50, True, None))

    def test_same_copy_is_one_seller_and_low_reach_is_ignored(self):
        c = month.camp(self.full()["picks"][0], self.d)
        self.assertEqual((c["sellers"], c["n"], c["new"], c["days"], c["who"]), (1, 2, 1, 205, "Brand A"))

    def test_complete_report_renders(self):
        r = self.full()
        self.assertEqual(month.check(r, self.d), [])
        p = month.page(r, self.d)
        self.assertIn("看到 1 家", p)
        self.assertIn("按实际天数算是 50%", p)

    def test_public_version_does_not_carry_the_whole_chart(self):
        r = self.full()
        self.assertIn("Gone Cup", month.page(r, self.d))
        p = month.page(r, self.d, True)
        self.assertNotIn("Gone Cup", p)
        self.assertNotIn('title="第', p)

    def test_changed_numbers_are_refused(self):
        r = self.full()
        r["rows"][0]["units"] = 98765
        self.assertTrue(any("数字不许改" in x for x in month.check(r, self.d)))
        r = self.full()
        r["picks"][0]["how"] = "一周卖了 9,999 件"
        self.assertTrue(any("9,999 件" in x for x in month.check(r, self.d)))

    def test_latest_day_is_worked_out_and_must_match_the_product(self):
        r = self.full()
        r["picks"][0]["latest"] = [dict(raw="Steady Mat", units=30, date="2026-12-21", url="https://www.admapix.com/tiktok-shop/product/x-1")]
        self.assertEqual(month.check(r, self.d), [])
        self.assertIn("是全月日均的 30%", month.page(r, self.d))
        for bad in (dict(date="2026-12-10"), dict(raw="Gust Lamp"), dict(url="https://www.admapix.com/")):
            q = json.loads(json.dumps(r))
            q["picks"][0]["latest"][0].update(bad)
            self.assertTrue(any("latest" in x for x in month.check(q, self.d)))

    def test_missing_boards_stop_the_report(self):
        r = self.full()
        r["folder"] = "nowhere"
        self.assertTrue(month.check(r, self.d))

    def test_streak_counts_periods(self):
        self.assertEqual({x["raw"]: x["streak"] for x in self.draft(self.draft())["rows"]}["Steady Mat"], 2)


if __name__ == "__main__":
    unittest.main()
