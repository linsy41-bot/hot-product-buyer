import contextlib
import copy
import csv
import datetime as dt
import io
import os
import tempfile
import unittest

import card
import memo
import radar
from test_card import B

DAY = dt.date(2026, 12, 24)
GOOD = """# 示例货海外市场简报｜2026-12-24

> 数据截至 2026-12-24，未注明币种的均为美元，销量为第三方估算。搜索热度各市场以自己的最高点为 100，不做跨市场比较

## 核心结论

- **甲国在涨**：先去甲国
- **乙国退潮**：不进
- **卖混装**：避开单品比价

## 一、哪些市场在火

| 市场 | 阶段 | 关键数据 | 建议动作 |
|---|---|---|---|
| 甲 | 上升 | [搜索热度](https://trends.google.com/explore?q=a) 40 到 80 | 小批量测试 |
| 乙 | 退潮 | [搜索热度](https://trends.google.com/explore?q=b) 35 到 6 | 不进 |
| 丙 | 高位 | [报道](https://example.com/c) | 看着 |

## 二、谁在买、在意什么

- **最大的不满是破损**：[42 条评价](https://example.com/r)里六成是一星

## 三、竞品卖什么、卖多少钱

| 市场 | 产品 | 价格 | 近期表现 |
|---|---|---|---|
| 甲 | [A](https://example.com/products/a) | 27 | 在卖 |
| 甲 | [B](https://example.com/products/b) | 22 | 在卖 |
| 乙 | [C](https://example.com/products/c) | 15 | 售罄 |

## 四、什么素材跑得好

| 方向 | 代表素材 | 投了几天 | 起投 |
|---|---|---|---|
| 演示 | [广告 1](https://www.facebook.com/ads/library/?id=1) | 50 | 11-04 |
| 避雷 | [广告 2](https://www.facebook.com/ads/library/?id=2) | 20 | 12-04 |
| 拼盘 | [广告 3](https://www.facebook.com/ads/library/?id=3) | 9 | 12-15 |

## 五、建议怎么做

- 主推混装，按假设成本每单剩 7.1
- 三条可直接拍的脚本见下
- 1 月 8 日看日销，低于 200 件就暂停备货

## 六、风险提示

- 没有儿童产品证书不发货

> 数据范围：未覆盖 Amazon 销量
"""


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as o, contextlib.redirect_stderr(io.StringIO()) as x:
        r = f(*a)
    return r, o.getvalue() + x.getvalue()


def weeks(vals, end=dt.date(2026, 12, 13), step=7):
    n = len(vals)
    return "\n".join(f"{end - dt.timedelta(days=step * (n - 1 - i))} {v}" for i, v in enumerate(vals))


class Brief(unittest.TestCase):
    def bad(self, *swap):
        md = GOOD
        for a, b in swap:
            self.assertIn(a, md)
            md = md.replace(a, b)
        return "".join(memo.brief(md, DAY))

    def test_good_brief_passes(self):
        """「可直接拍的脚本」是给对方拍视频用的，不算对内的话。"""
        self.assertEqual(memo.brief(GOOD, DAY), [])

    def test_words_for_ourselves_are_sent_back(self):
        """2026-12-24 用户的原话：「我需要直接对外的东西」「我不需要你思考过程」。"""
        for s in ("我可能错在哪", "搜索没读到", "换你来做", "脚本算出来的", "这份由 Codex 写", "上一版写错了"):
            self.assertIn("对内的话", self.bad(("- 没有儿童产品证书不发货", "- " + s)), s)

    def test_six_blocks_in_order(self):
        self.assertIn("缺「谁在买", self.bad(("## 二、谁在买、在意什么", "## 二、别的")))
        self.assertIn("缺「风险」", self.bad(("## 六、风险提示", "## 六、其他")))

    def test_numbers_need_a_way_to_check(self):
        self.assertIn("没有能点开的链接", self.bad(("[A](https://example.com/products/a)", "A")))
        self.assertIn("没有出处", self.bad(("[42 条评价](https://example.com/r)里六成是一星", "64% 是一星")))
        self.assertIn("没写价格", self.bad(("| 27 |", "| 不清楚 |")))

    def test_money_and_stop_line(self):
        self.assertIn("假设", self.bad(("按假设成本每单剩 7.1", "每单剩 7.1")))
        self.assertIn("停手线", self.bad(("，低于 200 件就暂停备货", "")))
        self.assertIn("要有日期", self.bad(("1 月 8 日看日销", "节后看日销")))

    def test_safety_line_is_not_ours_to_draw(self):
        """2026-12-24 的教训：试跑的稿子自己定了「最高档不超过 55°C」，同类货正是因为烫伤被投诉。"""
        t = self.bad(("- 三条可直接拍的脚本见下", "- 样品最高档 30 分钟不超过 55°C 算通过"))
        self.assertIn("安全线不能自己定", t)
        self.assertNotIn("安全线", self.bad(("- 三条可直接拍的脚本见下", "- 要工厂给第三方温度检测报告")))
        self.assertNotIn("安全线", self.bad(("- 三条可直接拍的脚本见下", "- 同行 [A](https://example.com/products/a) 写最高 65°C，不超过它")))

    def test_views_are_not_sales(self):
        t = self.bad(("投了几天 | 起投", "播放 | 备注"))
        self.assertIn("发布日期", t)
        self.assertIn("播放不代表成交", t)

    def test_header_and_scope_note(self):
        self.assertIn("第一行写成", self.bad(("｜2026-12-24", "")))
        self.assertIn("重查再发", self.bad(("简报｜2026-12-24", "简报｜2026-09-01")))
        self.assertIn("不做跨市场比较", self.bad(("，不做跨市场比较", "")))
        self.assertIn("数据范围", self.bad(("> 数据范围：未覆盖 Amazon 销量", "")))

    def test_a_kind_of_goods_is_not_a_product(self):
        """2026-12-23 的教训：通篇「开斋节长袍」「半头套」，没有具体货，网页照样出。"""
        vague = "# 研究\n\n## 有机会的\n\n### 开斋节长袍\n\n英国很多人搜，值得看。\n"
        self.assertIn("开斋节长袍", "".join(memo.concrete(vague)))
        real = vague.replace("值得看", "[这款](https://a.com/products/abaya)卖 39 美元，近 7 天 200 件")
        self.assertEqual(memo.concrete(real), [])
        self.assertTrue(memo.concrete(vague.replace("值得看", "[广告](https://www.facebook.com/ads/library/?q=abaya)卖 39 美元，近 7 天 200 件")))  # 搜索页不是一件货
        self.assertEqual(memo.concrete("# 研究\n\n没找到值得做的。\n"), [])

    def test_stop_line_too_small(self):
        md = GOOD.replace("## 六、风险提示", "- 任一条花到 US$1.97 还没有单就暂停\n\n## 六、风险提示", 1)
        self.assertTrue(any("$1.97" in x for x in memo.brief(md, DAY)))
        self.assertFalse(any("停手线写花到" in x for x in memo.brief(md.replace("1.97", "45"), DAY)))

    def test_account(self):
        with contextlib.redirect_stdout(io.StringIO()) as o:
            import sys
            old, sys.argv = sys.argv, ["memo.py", "--money", "29.99", "--cost", "4.5", "--duty", "0.25", "--inbound", "1.8", "--ship", "6", "--commission", "0.12", "--refund", "0.1,0.2"]
            try:
                self.assertEqual(memo.main(), 0)
            finally:
                sys.argv = old
        self.assertIn("| 29.99 | 8.17 | 5.17 |", o.getvalue())
        self.assertIn("假设", o.getvalue())


class Curves(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)

    def put(self, name, text):
        p = os.path.join(self.t.name, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def test_stage(self):
        cases = {"上升": [20] * 40 + [22, 25, 28, 30, 32, 40, 55, 60, 70, 80, 90, 95], "退潮": [30] * 10 + [90, 100, 95, 80] + [40] * 14 + [30] * 12 + [10] * 12, "高位": [40] * 40 + [90, 88, 92, 95, 90, 91, 93, 90, 88, 92, 90, 91], "看不清": [0, 3] * 26}
        for want, v in cases.items():
            n, out = quiet(radar.stage, [self.put("X.txt", weeks(v))])
            self.assertEqual(n, 0)
            self.assertIn(f"| X | {want}", out, want)
        self.assertIn("不能拿两个市场的数比大小", out)

    def test_small_words_do_not_look_hot(self):
        """2026-12-24 的教训：四个国家的小词 11 月全是 0，12 月一起冒头；泰国三成的周是 0，却判成回落。"""
        self.assertIn("看不清，前面一直是 0", quiet(radar.stage, [self.put("MX.txt", weeks([0] * 48 + [29, 60, 93, 100]))])[1])
        self.assertIn("看不清，量太小", quiet(radar.stage, [self.put("TH.txt", weeks([60, 70, 0, 80] * 13))])[1])

    def test_same_as_last_year_looks_seasonal(self):
        self.assertIn("像季节", quiet(radar.stage, [self.put("BR.txt", weeks([88, 90, 92, 95] + [15] * 40 + [40, 60, 80, 90, 92, 95, 93, 94]))])[1])

    def test_hidden_summer_is_called_out(self):
        """挂脖风扇的高点正好在 Google 出错那段，去掉以后别写成退潮。"""
        self.assertIn("过季", quiet(radar.stage, [self.put("US.txt", weeks([5] * 14 + [90] * 14 + [30] * 12 + [8] * 12))])[1])

    def test_stage_refuses_five_year_curve(self):
        with self.assertRaises(ValueError):
            radar.stage([self.put("US.txt", "\n".join(f"{y}-{m:02d} 50" for y in range(2022, 2026) for m in range(1, 13)))])

    def test_season(self):
        """2026-12-23 的教训：榜上在涨的按摩器，往年 2 月搜索要掉六七成。"""
        gift = "\n".join(f"{y}-{m:02d} {90 if m == 12 else 30}" for y in range(2022, 2026) for m in range(1, 13))
        self.assertIn("节后会塌", quiet(radar.season, [self.put("gift.txt", gift)])[1])
        young = "\n".join(f"2026-{m:02d} 30" for m in range(1, 12))
        self.assertIn("换一个同用途", quiet(radar.season, [self.put("new.txt", young)])[1])


class Holiday(unittest.TestCase):
    """2026-12-24 的教训：赶情人节的货，拿 2 月比 12 月看不出名堂。"""

    def look(self, by, m=2):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "w.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write("\n".join(f"{y}-{k:02d} {by(y, k)}" for y in range(2022, 2026) for k in range(1, 13)))
            return quiet(radar.season, [p], m)[1]

    def test_holiday_goods(self):
        t = self.look(lambda y, k: {1: 80, 2: 90 + y - 2022}.get(k, 1))
        self.assertIn("真跟这个节走", t)
        self.assertNotIn("不算真跟", t)
        self.assertIn("不补货", t)

    def test_winter_goods_are_not_holiday_goods(self):
        self.assertIn("不算真跟", self.look(lambda y, k: {11: 40, 12: 55, 1: 60, 2: 32}.get(k, 5)))

    def test_nobody_searches(self):
        self.assertIn("几乎没人搜", self.look(lambda y, k: 60 if k == 8 else 0))

    def test_default_table_points_to_the_month_option(self):
        self.assertIn("--month", self.look(lambda y, k: {1: 80, 2: 90}.get(k, 1), None))


HEAD = "window_days,rank,product,avg_price_usd,revenue_usd,units,growth_pct,creators,commission_pct,launch_date,window_start,window_end,tiktok_url\n"


class Lists(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        for n, s in {"c_shoes.csv": HEAD + "7,1,FiveFingers Mary Jane,40,9000,3163,30,150,10,2026-10-01,2026-12-12,2026-12-18,https://www.tiktok.com/view/product/9\n",
                     "c_beauty.csv": HEAD + "30,1,Curl Headband,9,9000,900,999.9,15,10,2024-04-12,2026-11-19,2026-12-18,https://www.tiktok.com/view/product/8\n",
                     "m_MX.csv": "rank,product,category,avg_price_mxn,revenue_30d_mxn,units_30d,growth_30d_pct,creators,commission_pct,launch_date,window_start,window_end,new_this_week,tiktok_url\n1,Rizador,Beauty,800,100,1413,400.9,100,9,2026-11-27,2026-11-19,2026-12-18,no,https://www.tiktok.com/view/product/7\n"}.items():
            with open(os.path.join(self.t.name, n), "w", encoding="utf-8") as f:
                f.write("\ufeff" + s)

    def test_goods_outside_the_candidates_can_be_written(self):
        """2026-12-23 的教训：五趾鞋就在榜上，因为不在候选里，连「别碰」都写不进去。"""
        r = dict(date="2026-12-22", headline="一句话", week=[dict(raw="x", rank=1, units=1, zh="x", follow="能跟", term="toe shoes")], actions=["做一件事"], candidates=[],
                 picks=[dict(zh="五趾鞋", term="toe shoes", follow="看不准", call="别碰", raws=["FiveFingers Mary Jane"], why="近 7 天约 3,163 件，但有专利。", doubt="专利还有效。", next="不做。", evidence=[dict(text="专利", url="https://patents.google.com/patent/US7805860B2/en")])])
        self.assertEqual(radar.check(r, self.t.name), [])
        self.assertEqual(radar.made_up(r, self.t.name), [])
        self.assertIn("3,163 件", "".join(radar.facts(r, r["picks"][0], self.t.name)))
        r["picks"][0]["raws"] = ["Rizador"]
        self.assertIn("墨西哥", "".join(radar.facts(r, r["picks"][0], self.t.name)))
        r["picks"][0]["raws"] = ["编出来的货"]
        self.assertIn("照抄", "".join(radar.check(r, self.t.name)))

    def test_growth_that_means_nothing(self):
        out = quiet(radar.find, self.t.name, "curl,rizador")[1]
        self.assertIn("前一段几乎没卖", out)
        self.assertIn("2026-11-27 才上架", out)
        self.assertNotIn("+401%", out)
        self.assertNotIn("新上架", out)

    def test_exclude_and_next_steps(self):
        out = quiet(radar.find, self.t.name, "curl,-headband")[1]
        self.assertIn("去掉 1 个", out)
        self.assertIn("便宜货很难上榜", out)
        self.assertIn("子类目榜", out)
        self.assertEqual(quiet(radar.find, self.t.name, "-headband")[0], 2)

    def test_research_page_takes_a_curve(self):
        with open(os.path.join(self.t.name, "s.txt"), "w", encoding="utf-8") as f:
            f.write(weeks([50] * 110))
        p = radar.research('# 研究\n\n![half wig](s.txt "https://trends.google.com/explore?q=half%20wig")\n', self.t.name)
        self.assertIn("<svg", p)
        for bad in ("![x](https://a.com/x.png)", "![x](nope.png)"):
            with self.assertRaises(ValueError):
                radar.research("# 研究\n\n" + bad + "\n", self.t.name)


class Card(unittest.TestCase):
    def setUp(self):
        self.c = copy.deepcopy(B)
        self.c["demand"] = self.c["demand"][:1]

    def test_assumed_cost_is_marked_and_caps(self):
        self.c["money"].update(assumed=["cost", "shipping"], prices=[21.99, 28.99])
        self.assertEqual(card.check(self.c), [])
        j = card.judge(self.c)
        t = card.text(self.c, j)
        self.assertEqual(j["verdict"], "先看着")
        for s in ("货成本、每单运费是假设的数", "卖 21.99 剩", "按假设的数算"):
            self.assertIn(s, t)
        self.assertIn("保本 CPA，按假设的数", card.page(self.c, j))
        self.c["money"]["assumed"] = ["随便"]
        self.assertIn("assumed", "".join(card.check(self.c)))

    def test_accessory_is_not_the_product(self):
        self.c["demand"][0]["scope"] = "配件"
        self.assertEqual(card.check(self.c), [])
        j = card.judge(self.c)
        self.assertEqual(j["verdict"], "先看着")
        self.assertIn("配件，不算有人买主货", card.text(self.c, j))

    def test_cover_says_which_word(self):
        """2026-12-23 的教训：看雪季用的 snow brush 放在第一条，首屏就印成吹雪枪跌了 56%。"""
        def curve(word, last):
            pts = [[str(dt.date(2024, 11, 3) + dt.timedelta(days=7 * i)), 20 if i < 104 else last] for i in range(110)]
            return dict(title=word + " 的搜索", unit="最高点为 100", url="https://trends.google.com/explore?geo=US&q=" + word.replace(" ", "%20"), points=pts)
        self.c["series"] = [curve("snow brush", 10), curve(self.c["term"], 80)]
        self.c["trend"] = dict(call="说不准", why="只有一年多")
        self.assertEqual(card.check(self.c), [])
        p = card.page(self.c, card.judge(self.c))
        self.assertIn(self.c["term"] + " 的搜索，和去年同期比", p)
        self.assertNotIn("snow brush 的搜索，和去年同期比", p)


if __name__ == "__main__":
    unittest.main()
