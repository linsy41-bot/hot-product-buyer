import copy, json, os, unittest
import card
B = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "card.example.json"), encoding="utf-8"))


class T(unittest.TestCase):
    def setUp(self): self.c = copy.deepcopy(B); self.c["demand"] = self.c["demand"][:1]
    def v(self):
        self.assertEqual(card.check(self.c), []); return card.judge(self.c)
    def test_curve_needs_a_reading(self):
        """2026-12-23 的教训：足部按摩器每年圣诞都冲高，卡上却因为比上周高印成「变热」。"""
        self.c["trend"] = None; self.assertIn("trend", "".join(card.check(self.c)))
        import datetime as dt
        pts = [[str(dt.date(2025, 11, 30) + dt.timedelta(days=7 * i)), 90 if i < 5 else 20 if i < 50 else 80] for i in range(55)]
        self.c["series"] = [{"title": "搜索热度", "unit": "最高点为 100", "url": "https://example.com/t", "points": pts}]
        self.c["trend"] = {"call": "真在涨", "why": "比上周高"}; self.assertIn("没比去年高", "".join(card.check(self.c)))
        self.c["trend"]["call"] = "季节货"; j = self.v()
        self.assertIn("季节货：比上周高", card.text(self.c, j)); self.assertIn("去年同期 90", card.text(self.c, j)); self.assertIn("去年同期 90", card.page(self.c, j))
    def test_cover_shows_verdict_first(self):
        j = self.v(); p = card.page(self.c, j)
        self.assertLess(p.index(f'>{j["verdict"]}</span><h1>'), p.index("谁在花钱投")); self.assertIn("投得最久的一条广告", p)
    def test_one_row_per_seller(self):
        a = self.c["ads"]["items"][0]; self.c["ads"]["items"] = [dict(a, started_on=f"2026-11-{d}") for d in range(10, 20)] + self.c["ads"]["items"][1:]
        j = self.v(); self.assertEqual([x["count"] for x in card.rows(j)], [10, 1]); self.assertIn("，共 10 条", card.page(self.c, j)); self.assertIn("另有 1 家拿不准", card.text(self.c, j))
    def test_ok(self):
        j = self.v(); self.assertEqual(j["verdict"], "值得测"); self.assertEqual(j["ads"][0]["days"], 42)
        self.assertAlmostEqual(j["eco"]["cpa"], 39.9 * .87 - 14); self.assertAlmostEqual(j["eco"]["stop"], (39.9 * .87 - 14 - 6) * 3); self.assertEqual(j["eco"]["tests"], 3)
    def test_nobody_buying_is_never_worth_testing(self):
        """2026-12-23 评审的教训：只有同类广告和搜索，没有任何人买，也放行过「值得测」。"""
        self.c["demand"] = [dict(self.c["demand"][0], type="search", metric="搜索热度")]; self.c["demand"][0].pop("window")
        self.assertEqual(self.v()["verdict"], "先看着"); self.assertIn("有人买", "".join(self.v()["down"]))
        for touch in (dict(window="累计"), dict(scope="同类"), dict(date="2026-11-01"), dict(market="GB"), dict(source="搜到的")):
            self.c["demand"] = [dict(copy.deepcopy(B)["demand"][0], **touch)]; self.assertEqual(self.v()["verdict"], "先看着", touch)
        self.c["demand"] = [{k: v for k, v in B["demand"][0].items() if k != "window"}]; self.assertIn("window", "".join(card.check(self.c)))
    def test_search_past_its_peak_caps_verdict(self):
        self.c["trend"] = {"call": "冲过了", "why": "掉回来了"}; self.assertEqual(self.v()["verdict"], "先看着")
    def test_profit_and_loss_limits(self):
        m = self.c["money"]; m["target_profit"] = 30; self.assertEqual(self.v()["verdict"], "先看着"); self.assertIn("留不出", card.text(self.c, self.v()))
        m.update(target_profit=6, max_loss=50); j = self.v(); self.assertEqual((j["eco"]["tests"], j["verdict"]), (1, "值得测")); self.assertIn("先测 1 条", card.text(self.c, j))
        m["max_loss"] = 20; j = self.v(); self.assertEqual((j["eco"]["tests"], j["verdict"]), (0, "先看着")); self.assertIn("1 条都测不完", card.page(self.c, j))
        m.update(target_profit=None, max_loss=None); j = self.v(); self.assertEqual(j["verdict"], "值得测"); self.assertIn("每单想留多少利润、这次最多亏多少", card.text(self.c, j))
    def test_saved_habits_fill_the_blanks_only(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "profile.json"), "w", encoding="utf-8") as f: json.dump({"currency": "USD", "shipping": 5, "fee_rate": 0.04, "max_loss": 100}, f)
            self.c["money"].update(shipping=None, max_loss=None); self.assertEqual(card.habits(self.c, d), ["运费", "最多亏多少"])
            self.assertEqual((self.c["money"]["shipping"], self.c["money"]["fee_rate"]), (5, 0.05)); self.assertIn("存的常用数", card.text(self.c, dict(self.v(), habits=["运费"])))
            self.c["money"] = {"currency": "GBP", "price": 9}; self.assertEqual(card.habits(self.c, d), [])
    def test_ad_check_failed_downgrades(self):
        self.c["ads"] = {"status": "没查成", "items": []}; self.assertIn("ads.tried", "".join(card.check(self.c)))  # 没开过浏览器，不许说没查成
        self.c["ads"].update(tried="命令行版，没有浏览器", url="https://www.facebook.com/ads/library/?q=x"); j = self.v()
        self.assertEqual(j["verdict"], "先看着"); self.assertIn("麻烦你贴一下", card.text(self.c, j)); self.assertIn("?q=x", card.text(self.c, j))
        p = card.page(self.c, j); self.assertIn("卡在：命令行版，没有浏览器", p); self.assertIn('<a href="https://www.facebook.com/ads/library/?q=x"', p[p.index("请你补一下"):])
    def test_missing_money_downgrades(self):
        self.c["money"]["cost"] = None; j = self.v(); self.assertEqual(j["verdict"], "先看着"); self.assertIn("货成本", "".join(j["down"]))
    def test_snippets_do_not_count(self):
        self.c["demand"][0]["source"] = "搜到的"; self.assertEqual(self.v()["verdict"], "先看着")
    def test_other_market_does_not_count(self):
        self.c["demand"][0]["market"] = "SG"; self.assertEqual(self.v()["verdict"], "先看着")
    def test_low_impression_only(self):
        for a in self.c["ads"]["items"]: a["low_impression"] = True
        self.assertEqual(self.v()["verdict"], "先看着")
    def test_loss_is_no(self):
        self.c["money"]["cost"] = 40; self.assertEqual(self.v()["verdict"], "别碰")
    def test_no_counterexample(self):
        self.c["against"] = []; self.assertEqual(self.v()["verdict"], "先看着")
    def test_blocker_caps_verdict(self):
        self.c["blockers"] = [{"text": "有专利诉讼", "url": "https://example.com/case", "source": "看到的"}]; self.assertEqual(self.v()["verdict"], "先看着")
    def test_same_operator_counts_once(self):
        for a in self.c["ads"]["items"]: a.update(operator="同一家", started_on="2026-12-15")
        j = self.v(); self.assertEqual(j["sellers"], 1); self.assertEqual(j["verdict"], "先看着")
    def test_trend_needs_two_dates(self):
        self.assertEqual(self.v()["trends"], [])
        old = dict(self.c["demand"][0], date="2026-12-15", number=3000, value="3K+"); self.c["demand"].append(old)
        self.assertIn("降了", self.v()["trends"][0])
    def test_rank_direction(self):
        s = dict(self.c["demand"][0], type="rank", window="此刻榜位", metric="榜位", number=5, value="#5", lower_is_better=True)
        self.c["demand"] = [s, dict(s, date="2026-12-15", number=50, value="#50")]; self.assertIn("升了", self.v()["trends"][0])
    def test_example_shows_a_trend(self):
        self.c = copy.deepcopy(B); self.assertIn("升了", self.v()["trends"][0])
    def test_scope(self):
        self.c["ads"]["scope"] = "同类"; self.assertIn("不是有销量的那条链接", card.text(self.c, self.v()))
        del self.c["ads"]["scope"]; self.assertTrue(any("scope" in e for e in card.check(self.c)))
    def test_bad_input(self):
        for k, val in (("checked_on", "昨天"), ("verdict", "冲"), ("next", []), ("headline", "必爆")):
            c = copy.deepcopy(B); c[k] = val; self.assertTrue(card.check(c), k)
        c = copy.deepcopy(B); c["against"][0]["url"] = "javascript:alert(1)"; self.assertTrue(card.check(c))
        c = copy.deepcopy(B); c["ads"]["items"][0]["started_on"] = "2027-01-01"; self.assertTrue(card.check(c))
    def test_too_long(self):
        self.c["risks"] = ["长" * 71]; self.assertTrue(card.check(self.c))
    def test_curve_and_doors(self):
        j = self.v(); p = card.page(self.c, j); t = card.text(self.c, j)
        self.assertIn("<polyline", p); self.assertIn("domain=shop.example.com", p); self.assertIn("[开箱视频](https://example.com/video)", t)
        self.c["term"] = ""; self.assertTrue(any("term" in e for e in card.check(self.c)))
    def test_escape(self):
        self.c["headline"] = "<script>x</script>"; self.assertNotIn("<script>", card.page(self.c, self.v()))


if __name__ == "__main__": unittest.main()
