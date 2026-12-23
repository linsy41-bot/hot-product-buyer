import contextlib
import copy
import datetime as dt
import io
import json
import os
import tempfile
import unittest

import radar

PAGE = """TikTok Shop best sellers
Updated for Dec 21, 2026 (US Eastern)
#\tProduct\tShop\tPrice\tDaily units
1\t
Demo eGift Card | Food
\t
Cards
\t$6.50\t9,000 units
2\t
Paw Floor Lamp for Dogs
\t
Shop A
\t$25.00\t1,500 units
3\t
TikTok Shop product 1
\t—\t$10.00\t+800 units
"""
RISE = "\ufeffrank,product,category,price_usd,revenue_7d_usd,growth_7d_pct,units_7d,creators,launch_date,window_start,window_end\n1,Demo Heat Wrap,Health,40,60000,80,1500,200,2026-01-01,2026-12-12,2026-12-18\n"
NEW = ("\ufeffrank,product,category,price_usd,revenue_30d_usd,units_30d,creators,launch_date,window_start,window_end\n"
       + "".join(f"{i},{n} Projector Toy,Pet Supplies,25,90000,{4000 + i},150,2026-12-01,2026-11-19,2026-12-18\n" for i, n in enumerate(("Paw", "Cat", "Ladybug"), 1)))
# 2026-12-22 的教训：宠物投影玩具 30 天 14,432 件，最近一周只剩 786 件，却被当成首选推荐
CAT = ("\ufeffwindow_days,rank,product,avg_price_usd,revenue_usd,units,growth_pct,creators,commission_pct,launch_date,window_start,window_end,tiktok_url\n"
       "7,1,Cat Projector Toy,25,9000,2500,20,150,10,2026-12-01,2026-12-12,2026-12-18,https://www.tiktok.com/view/product/111\n"
       "7,2,Paw Projector Toy,25,900,150,-47.3,150,10,2026-12-01,2026-12-12,2026-12-18,https://www.tiktok.com/view/product/222\n"
       "7,3,Projector nails online bidding,25,900,150,-10,150,10,2026-12-01,2026-12-12,2026-12-18,https://www.tiktok.com/view/product/333\n")


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as o:
        r = f(*a)
    return r, o.getvalue()


class RadarTest(unittest.TestCase):
    def test_numbers_changed_by_hand_are_sent_back(self):
        """2026-12-22 的教训：Codex 用「模拟值」填满过一张 Top 10。"""
        self.assertEqual(radar.drift(copy.deepcopy(self.r), self.d), [])
        for touch in (lambda r: r["week"][0].update(units=99999), lambda r: r["today"].reverse() or r["today"].append(dict(raw="Made Up", rank=9, units=1)),
                      lambda r: r["candidates"][0]["now"].update(state="在涨吧"), lambda r: r.update(category_heat=[dict(category="假", up=50, of=50)])):
            r = copy.deepcopy(self.r)
            touch(r)
            self.assertTrue(radar.drift(r, self.d))
        with tempfile.TemporaryDirectory() as empty:
            self.assertTrue(radar.drift(self.r, empty))

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = self.t.name
        for n, s in (("today.txt", PAGE), ("week.txt", PAGE.replace("Daily", "7-day").replace("1,500", "7,000")), ("rising.csv", RISE), ("new.csv", NEW), ("c_pet-supplies.csv", CAT)):
            with open(os.path.join(self.d, n), "w", encoding="utf-8") as f:
                f.write(s)
        quiet(radar.draft, self.d, dt.date(2026, 12, 22), None)
        with open(os.path.join(self.d, "report.json"), encoding="utf-8") as f:
            self.r = json.load(f)

    def tearDown(self):
        self.t.cleanup()

    def filled(self):
        r = copy.deepcopy(self.r)
        for k in ("today", "week"):
            for x in r[k]:
                x.update(zh="测试品", term="paw lamp", follow="能跟", note="")
        for c in r["crowded"]:
            c.update(zh="投影类", say="是同一类，选了。")
        r.update(headline="一句话", actions=["做一件事"], picks=[dict(zh="投影玩具", follow="能跟", raws=["Cat Projector Toy"], term="cat projector toy", landing="https://shop.example.com/a", daily={"from": "2026-12-12", "values": [100, 200, None, 400, 380, 360, 350], "url": "https://example.com/p"}, call="先查它", why="三家同时上。", doubt="节后可能掉。", next="查广告库。",
                 evidence=[dict(text="单品页", url="https://www.admapix.com/tiktok-shop/product/x-111"), dict(text="广告库", url="https://example.com/b")])])
        return r

    def test_board(self):
        day, rows = radar.board(PAGE)
        self.assertEqual((day, len(rows)), ("2026-12-21", 3))
        self.assertEqual((rows[1]["raw"], rows[1]["shop"], rows[1]["list_price"], rows[1]["units"]), ("Paw Floor Lamp for Dogs", "Shop A", 25.0, 1500))
        self.assertEqual(rows[2]["units"], 800)

    def test_gift_card_removed_and_speed(self):
        self.assertEqual([x["raw"] for x in self.r["today"]][0], "Paw Floor Lamp for Dogs")
        self.assertEqual(self.r["today"][0]["speed"], 1.5)
        self.assertEqual(len(self.r["removed"]), 1)

    def test_cluster_keeps_separate_listings(self):
        words = {w: v for w, v in self.r["clusters"]}
        self.assertEqual(len(words["project"]), 3)

    def test_missing_market_is_reported(self):
        self.assertTrue(any("墨西哥" in g for g in self.r["gaps"]))

    def test_blank_report_rejected(self):
        self.assertTrue(any("headline" in e for e in radar.check(self.r)))

    def test_good_report_renders(self):
        r = self.filled()
        self.assertEqual(radar.check(r), [])
        self.assertIn("爆品周报", radar.page(r))
        self.assertIn("投影玩具", radar.text(r))

    def test_invented_product_rejected(self):
        r = self.filled()
        r["picks"][0]["raws"] = ["Made Up Thing"]
        self.assertTrue(any("照抄" in e for e in radar.check(r)))

    def test_first_check_needs_two_sources(self):
        r = self.filled()
        r["picks"][0]["evidence"].pop()
        self.assertTrue(any("两条证据" in e for e in radar.check(r)))

    def test_brand_cannot_be_pick(self):
        r = self.filled()
        r["picks"][0]["follow"] = "品牌货"
        self.assertTrue(any("品牌货" in e for e in radar.check(r)))

    def test_crowded_needs_a_verdict(self):
        r = self.filled()
        self.assertEqual((r["crowded"][0]["word"], r["crowded"][0]["falling"]), ("projector", 1))
        r["crowded"][0]["say"] = ""
        self.assertTrue(any("常见词" in e for e in radar.check(r)))
        self.assertIn("词一样，不一定是同一种货", radar.text(self.filled()))

    def test_collapsed_product_cannot_be_recommended(self):
        c = {x["raw"]: x for x in self.r["candidates"]}
        self.assertEqual([c[n + " Projector Toy"]["now"]["state"] for n in ("Paw", "Cat", "Ladybug")], ["在掉", "还在卖", "没查到"])
        self.assertTrue(c["Cat Projector Toy"]["page"].endswith("x-111"))
        for call in ("先查它", "放着看"):
            r = self.filled()
            r["picks"][0].update(raws=["Paw Projector Toy"], call=call)
            self.assertTrue(any("冲高已过" in e for e in radar.check(r)), call)

    def test_first_check_needs_product_page(self):
        r = self.filled()
        r["picks"][0]["evidence"][0]["url"] = "https://example.com/a"
        self.assertTrue(any("单品页" in e for e in radar.check(r)))

    def test_trend_table(self):
        n, out = quiet(radar.trend, self.d)
        self.assertEqual(n, 0)
        self.assertIn("| 宠物（pet-supplies） | 1 / 3 | -10.0% |", out)
        self.assertIn("共 1 / 21 个品类", out)

    def test_research_page(self):
        p = radar.research("## 标题 <x>\n\n**粗** [链](https://a.com) [坏](javascript:1)\n\n| 商品 | 量 |\n|---|---:|\n| 甲 | 1 |\n\n- 一\n- 二\n\n---\n> 引\n")
        for s in ("<h1>标题 &lt;x&gt;</h1>", "<b>粗</b>", 'href="https://a.com"', '<td data-h="商品">甲</td>', "<li>一</li><li>二</li>", "<hr>", "<blockquote>引"):
            self.assertIn(s, p)
        self.assertNotIn('href="javascript', p)

    def test_find(self):
        n, out = quiet(radar.find, self.d, "projector")
        self.assertEqual(n, 0)
        self.assertIn("命中 3 个", out)
        self.assertIn("不算货，另有 1 个", out)
        self.assertIn("不要直接说", quiet(radar.find, self.d, "zzz")[1])
        self.assertIn("合计命中 0 次", quiet(radar.find, self.d, "project")[1])  # 整词：project 不该命中 projector

    def test_escapes_html(self):
        r = self.filled()
        r["today"][0]["zh"] = "<script>x</script>"
        self.assertNotIn("<script>x", radar.page(r))

    def test_old_board_flagged(self):
        for n in ("today.txt", "week.txt"):
            with open(os.path.join(self.d, n), "w", encoding="utf-8") as f:
                f.write(PAGE.replace("Dec 21", "Dec 17"))
        _, out = quiet(radar.draft, self.d, dt.date(2026, 12, 22), None)
        self.assertIn("晚了 5 天", out)

    def test_charts_and_doors_in_report(self):
        r = self.filled()
        self.assertEqual((r["category_heat"][0]["category"], r["category_heat"][0]["up"], r["category_heat"][0]["of"]), ("宠物", 1, 3))
        p, t = radar.page(r), radar.text(r)
        for s in ("<polyline", "1/3", "tiktok.com/tag/pawlamp", "adstransparency.google.com/?region=US&amp;domain=shop.example.com", "没采到"):
            self.assertIn(s, p)
        for s in ("最高 12-15 约 400，最近 12-18 约 350", "[落地页](https://shop.example.com/a)", "tiktok.com/tag/catprojectortoy"):
            self.assertIn(s, t)
        self.assertLess(t.index("这周就做"), t.index("Top 10"))

    def test_cover_leads_with_the_conclusion(self):
        r = self.filled()
        for x in r["picks"]:
            x["call"] = "放着看"
        self.assertIn("1 个候选，还差广告没查</h1>", radar.page(r))
        p = r["picks"][0]
        keep = p.pop("daily")
        self.assertIn("1 个候选，还差广告和日销没查</h1>", radar.page(r))
        p.update(daily=keep)
        p["evidence"][1]["url"] = "https://www.facebook.com/ads/library/?q=x"
        self.assertIn("看过了，没有要先查的品</h1>", radar.page(r))
        self.assertIn("这周没挑出潜力品</h1>", radar.page(dict(r, picks=[])))
        r["picks"][0]["call"] = "先查它"
        self.assertIn(f"先查{r['picks'][0]['zh']}</h1>", radar.page(r))

    def test_no_search_curve_no_cover_lines(self):
        """2026-12-23 评审的教训：没有搜索数据时，封面拿 Top 10 的件数画线，看着像需求在掉。"""
        r = self.filled()
        self.assertNotIn('class="art"', radar.page(r))
        r["picks"][0]["search"] = {"from": "2026-11-01", "step": 7, "values": [1, 2, 3, 4, 5, 6], "url": "https://example.com/t"}
        self.assertIn('class="art"', radar.page(r))

    def test_numbers_in_words_are_checked_too(self):
        """2026-12-23 评审的教训：潜力品说明里的 1,219 件改成 98,765 也能出报告。"""
        r = self.filled()
        r["picks"][0]["why"] = "近 7 天约 2,500 件，比前一周 +20%，150 个达人在带，最高一天约 400 件"
        self.assertEqual(radar.drift(r, self.d), [])
        for bad in ("近 7 天约 98,765 件", "收入涨 107%", "有 999 个达人在带", "约 9.8 万件"):
            r["picks"][0]["why"] = bad
            self.assertIn("没有这个数", "".join(radar.drift(r, self.d)), bad)
        r = self.filled()
        r["headline"] = "一天卖 98,765 件"
        self.assertIn("headline", "".join(radar.drift(r, self.d)))
        self.assertIn("近 7 天约 2,500 件，收入比前一周 +20%，150 个达人在带，2026 年 12 月 1 日上架", radar.text(self.filled()))

    def test_long_and_short_names_are_the_same_thing(self):
        """2026-12-23 评审的教训：除尘枪 8 月就上架，因为两家品名长短不同没对上，被写成「刚冲上来」。"""
        long = "Gray Cordless Electric Dust Cleaner - Portable Specialty Power Tools with 6 Adjustable Speed Gears"
        self.assertEqual(radar.match({"3-in-1 Cordless High Torque Wrench Power Tools Kit": {}, "Gray Cordless Electric Dust Cleaner": {}}, long), "Gray Cordless Electric Dust Cleaner")
        self.assertEqual(radar.match({"Magnesium Complex for Women": {}}, "Toplux Magnesium Complex 8 Essential Magnesium Supplement"), "")
        tea = {"Loaded Tea, 32oz": {"7": {"units": 33454}}, "The Loaded Tea Shop, 1 Packet": {"7": {"units": 900}}}
        self.assertEqual(radar.match(tea, "Loaded Tea - Single Packet | 32oz Hydration Powder", 33848), "Loaded Tea, 32oz")
        x = dict(unseen=18, week_units=17331, week_end="2026-12-18", launch="2026-08-31")
        self.assertIn("7 天榜前 18 名里没看到。另一家榜查得到：到 12-18 那 7 天约 17,331 件，2026 年 8 月 31 日上架", radar.unseen(x))
        self.assertEqual(radar.usd(dict(price=16.55, list_price=29.8)), "均价 $17，标价 $30")

    def test_disguised_voucher_links_are_junk(self):
        self.assertTrue(radar.junk("{k Đ-ón.kèm } v-o c h ờ sh op"))
        for ok in ("Nước giặt quần áo thơm đặc biệt cho bé", "La Milly S กลูต้าลามิลลี่เอส อร่อย", "Infinix Smart 20 HD, (up to 6GB 3GB + 64GB 120Hz Smooth"):
            self.assertFalse(radar.junk(ok), ok)

    def test_recommendation_needs_curve_and_term(self):
        r = self.filled()
        del r["picks"][0]["daily"]
        self.assertTrue(any("要有 daily" in e for e in radar.check(r)))
        r = self.filled()
        r["week"][0]["term"] = "爪子灯"
        self.assertTrue(any("缺 term" in e for e in radar.check(r)))


if __name__ == "__main__":
    unittest.main()
