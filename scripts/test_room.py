import copy, json, os, re, shutil, subprocess, sys, tempfile, unittest
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import back, brief, card, room, survive

EX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples")


def load(name):
    with open(os.path.join(EX, name), encoding="utf-8") as f:
        return json.load(f)


SAMPLE = load("room.example.json")


def paid(p):
    """样品改成主推入门套装、自己投 Meta 的样子，用来测投广告那几条线。"""
    for o, inbound, ship in zip(p["offers"], (1.5, .7, .7, .275), (7, 4.5, 5.5, 4.5)):
        o.update(duty_rate=.125, inbound=inbound, shipping=ship, ship_quote="测试用", inbound_quote="测试用")
        o.pop("ship_by", None)
    p["main"], p["big_bet"] = 0, "测试用"
    p["kit"]["creator"].update(count=40, gate=60)
    p["budget"] = [dict(name="200 份 3 盒加胶，其中 40 份送达人", usd=1580, offer=1, qty=200), dict(name="Meta 测试，过关才动", usd=1000, ad=True), dict(name="40 份入门套装", usd=870, offer=0, qty=40), dict(name="拍摄", usd=250), dict(name="寄 40 份样的运费", usd=180), dict(name="备用", usd=1120, reserve=True)]
    p["wrong"], p["views"] = ["出厂价是假设的。"], ["钱在「不掉」，不在「好看」。", "先看有没有人买。", "甲油胶先放一放。", "只让买家挑尺码。"]
    p["media"][1].update(do="过关以后", why="达人的视频拿到授权再用。")
    p["answer"], p["lead"] = "先花小钱试一次", "先让达人带货，再投 Meta。"
    p["kit"]["landing"]["offer"] = 0
    p["calendar"][-1]["opens"] = 0
    p["order"]["sell"] = "2027-01-25"
    return p


PLAN = paid(copy.deepcopy(SAMPLE))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "room.html"), encoding="utf-8") as f:
    JS = re.search(r"/\*pure\*/(.*?)/\*end\*/", f.read(), re.S).group(1)
NODE = shutil.which("node")


def js(code):
    """在 node 里跑页面自己的算法，和 Python 对数。"""
    r = subprocess.run([NODE, "-e", JS + ";console.log(JSON.stringify(" + code + "))"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise AssertionError(r.stderr[-600:])
    return json.loads(r.stdout)


class Room(unittest.TestCase):
    def setUp(self):
        self.p = copy.deepcopy(PLAN)
        self.o = self.p["offers"][0]

    def bad(self, word):
        self.assertTrue(any(word in x for x in room.check(self.p)), room.check(self.p))

    def go(self):
        """改到所有关口都过：放手做。"""
        self.o.update(price=99.99, assumed=[], rival=dict(name="甲", price=99.99, spec="一样", url="https://a.example/r"))
        self.p["kit"]["creator"]["offer"] = 0
        self.p["budget"][2].update(qty=200, usd=4350)
        self.p["kit"]["creator"]["gate"] = 150
        self.p["total"] = sum(b["usd"] for b in self.p["budget"])
        self.p["verdict"] = "放手做"
        self.o["known"] = {k: "报价单" for k in room.KNOW}
        self.p["facts"].append(dict(text="同款近 7 天卖了 900 件", url="https://a.example/x", kind="同款销量", number=900, window="近 7 天", date="2026-12-18", market="US"))

    def test_sample(self):
        self.assertEqual(room.check(SAMPLE, EX), [])
        self.assertEqual(room.check(self.p, EX), [])
        h = room.page(SAMPLE, EX)
        self.assertNotRegex(h, r"%%[A-Z]+%%|§|src=\"https?:|@import")
        self.assertEqual([len(room.files(x)) for x in (self.p, SAMPLE)], [8, 9])

    def test_money(self):
        r = room.calc(self.o, 41.06)
        self.assertAlmostEqual(r["left"], 79.99 * .9 - 18 * 1.125 - 1.5 - 7, 6)
        self.assertAlmostEqual(room.calc(dict(self.o, price=r["need"]))["left"], 41.06, 6)
        self.assertAlmostEqual(room.calc(dict(self.o, price=r["need2"]))["aim"], 41.06, 6)
        self.assertAlmostEqual(room.calc(dict(self.o, cost=r["cap"]))["left"], 41.06, 6)
        self.assertAlmostEqual(room.calc(dict(self.o, cost=r["cap2"]))["aim"], 41.06, 6)
        self.assertAlmostEqual(room.talk(self.o, 41.06), r["cap2"], 6)
        self.assertEqual(room.worst(self.p), 3880)

    def test_same_as_card(self):
        o = dict(self.o, inbound=0, duty_rate=0)
        self.assertAlmostEqual(card.economics({"money": {k: o[k] for k in ("price", "cost", "shipping", "fee_rate", "refund_rate")}})["left"], room.calc(o)["left"], 6)

    def test_go_needs_everything(self):
        self.go()
        self.assertEqual(room.judge(self.p), ("放手做", []))
        for k, v in (("number", 0), ("date", "2099-01-01"), ("date", "2026-10-01"), ("window", "累计"), ("url", "http"), ("url", "http://fake"), ("market", "FR")):
            keep = dict(self.p["facts"][-1])
            self.p["facts"][-1][k] = v
            self.assertTrue(room.check(self.p), (k, v))
            self.p["facts"][-1] = keep

    def test_lowered(self):
        self.go()
        self.p["risks"][0]["block"] = True
        self.assertEqual(room.judge(self.p)[0], "别做")
        self.p["risks"][0]["block"] = False
        self.p["facts"][-1]["number"] = 1
        self.assertEqual(room.judge(self.p)[0], "小步试")
        self.o["price"] = 50
        self.assertEqual(room.judge(self.p)[0], "别做")
        self.p["facts"][-1]["seen"] = "看到的"
        self.p["calendar"][-1].pop("opens")
        self.p["calendar"][-1]["name"] = "复核"
        self.bad("结论只能是「别做」")

    def test_creator_needs_profit_too(self):
        self.go()
        self.p["main"] = 1
        self.p["offers"][1].update(assumed=[], target_profit=15)
        self.assertEqual(room.judge(self.p)[0], "小步试")

    def test_duty(self):
        self.o["duty_rate"] = .053
        self.bad("12.5%")
        self.p["duty_free"] = "https://www.federalregister.gov/x"
        self.assertFalse([x for x in room.check(self.p) if "12.5%" in x])
        self.setUp()
        del self.p["duty"]
        self.bad("缺 duty")

    def test_rival(self):
        del self.o["rival"]
        self.bad("缺 rival")
        self.o["rival"] = dict(none="两家店都打不开")
        self.assertFalse([x for x in room.check(self.p) if "rival" in x])
        self.assertIn("没查到买家会拿什么便宜货来比", room.judge(self.p)[1])
        self.o["rival"] = dict(name="乙", price=30, spec="一样", url="https://a.example/r")
        self.assertIn("比「乙」贵 167%，跟到它的价就亏", room.judge(self.p)[1])

    def test_postage(self):
        self.assertEqual((room.postage(.4)[0], room.postage(1)[1], room.postage(1.2)[1], room.postage(50)[2]), (7.33, 9.29, 10.5, 26.39))
        del self.o["ship_quote"]
        self.bad("寄不出去")
        self.o["shipping"] = 9.29
        self.assertFalse([x for x in room.check(self.p) if "寄不出去" in x])
        self.o["ship_by"] = "fbt"
        self.bad("TikTok 官方仓不发")
        self.setUp()
        self.p["offers"][1].update(ship_by="fbt", shipping=3)
        self.bad("起步就要 3.58")
        del self.p["offers"][1]["weight_lb"]
        self.bad("缺 weight_lb")

    def test_freight(self):
        self.assertEqual(room.freight(1, 5), ("空运", 2.09, 4.54))
        self.assertEqual(room.freight(1, 30), ("海运", .73, 1.27))
        del self.o["inbound_quote"]
        self.o["inbound"] = .5
        self.bad("没有货代会接")
        self.o["inbound"] = 4.54
        self.assertFalse([x for x in room.check(self.p) if "没有货代会接" in x])

    def test_small_first_batch(self):
        del self.p["big_bet"]
        self.bad("第一批太重")
        self.go()
        self.bad("第一批太重")  # 放手做也绕不过去

    def test_one_stop_rule(self):
        self.p["stops"][0] = "花到目标的两倍还没出单就停"
        self.bad("另写了一条几倍就停的线")
        self.p["stops"][0] = "花到目标的 3 倍还没出单就停"
        self.assertFalse([x for x in room.check(self.p) if "几倍就停" in x])

    def test_plain_words(self):
        self.p["no_shop"] = "先别买冷流量"
        self.bad("朋友看不懂")

    def test_no_shop(self):
        del self.p["no_shop"]
        self.bad("no_shop")

    def test_landing_sells_one_offer(self):
        self.p["kit"]["landing"]["offer"] = 3
        self.assertIn("$12.99", room.landing(self.p))
        self.assertNotIn("$79.99", room.landing(self.p))
        del self.p["kit"]["landing"]["offer"]
        self.bad("kit.landing 要写 offer")

    def test_whole_batch(self):
        rows, fixed = room.batch(SAMPLE)
        t = room.lot(rows, SAMPLE["offers"], fixed)
        self.assertEqual((rows, fixed), ([dict(offer=1, qty=120, n=105)], 368))
        self.assertAlmostEqual(t["net"], 105 * (29.99 * .69 - 4.5) - 120 * (6.4 * 1.253 + 2.72) - 368, 6)
        self.assertEqual(t["units"], 103)
        self.assertAlmostEqual(room.short(SAMPLE), 120 * (6.4 * 1.253 + 2.72) + 368 - 45 * (29.99 * .69 - 4.5), 6)
        self.p["budget"][3]["usd"] = 2000
        self.assertIn("这批货全卖光也不赚", room.judge(self.p)[1])

    def test_creator_first_then_ads(self):
        """先靠达人卖够、再自己投：前面那几份要付佣金，整批的账得扣掉。"""
        p = copy.deepcopy(SAMPLE)
        p["offers"].append(dict(p["offers"][1], name="简装，自己投", media="tiktok", commission=0))
        base = room.lot(*(lambda r, f: (r, p["offers"], f))(*room.batch(p)))["net"]
        p["main"] = len(p["offers"]) - 1
        rows, fixed = room.batch(p)
        k, o = p["kit"]["creator"], p["offers"][1]
        self.assertEqual(rows, [dict(offer=p["main"], qty=120, n=105, via=1, first=k["gate"])])
        self.assertAlmostEqual(room.lot(rows, p["offers"], fixed)["net"], base + (105 - k["gate"]) * o["price"] * o["commission"], 6)
        if NODE:
            g = js(f"lot({json.dumps(rows)},{json.dumps(p['offers'])},{fixed})")
            for q, v in room.lot(rows, p["offers"], fixed).items():
                self.assertAlmostEqual(v, g[q], 6, q)

    def test_a_no_needs_no_launch_kit(self):
        """说明写着「别做」只给询价单，脚本却硬要样片、邀约和落地页，等于逼人白写。"""
        p = copy.deepcopy(SAMPLE)
        p["verdict"], p["answer"], p["lead"] = "别做", "先别碰", "侵权通知没解决。"
        p["risks"].append(dict(text="收到侵权通知，没解决。", block=True))
        p["stops"], p["wrong"] = [], ["出厂价没有报价。"]  # 原来那条说的是寄样的钱，不寄样就没有这笔账
        full = room.page(copy.deepcopy(p), EX)
        del p["videos"], p["calendar"]
        p["kit"] = dict(rfq=p["kit"]["rfq"])
        p["budget"] = [b for b in p["budget"] if "offer" in b or b.get("reserve")]
        p["total"] = sum(b["usd"] for b in p["budget"])
        self.assertEqual(room.check(p, EX), [])
        self.assertEqual([f[0] for f in room.files(p)], ["供应商询价单.txt"])
        self.assertEqual(room.page(p, EX).count("<section"), full.count("<section"))
        q = copy.deepcopy(SAMPLE)
        del q["kit"]["creator"]
        self.assertEqual(room.check(q, EX), ["缺 kit.creator"])

    def test_nothing_good_is_a_no(self):
        """六个新品全被判成小步试，其中一个四样全是坏消息。"""
        p = copy.deepcopy(SAMPLE)
        p["budget"][3]["usd"] = 2000
        self.assertEqual(room.judge(p, EX)[0], "小步试")  # 有同行在投
        p["facts"] = [f for f in p["facts"] if not f.get("kind")]
        p["series"] = []
        self.assertEqual(room.judge(p, EX), ("别做", [room.NOTHING]))
        p["verdict"] = "别做"
        self.assertIn("想翻案，先看", room.page(p, EX))
        p["verdict"], p["budget"][3]["usd"] = "小步试", SAMPLE["budget"][3]["usd"]
        self.assertEqual(room.judge(p, EX)[0], "小步试")  # 全卖光能赚一点，还值得问一次

    def test_cheaper_one_on_the_shelf(self):
        """自己挑了个贵的来比，备料里却有更便宜、卖得更多的：封面替他说出来。"""
        p = copy.deepcopy(SAMPLE)
        p["series"] = []
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, "资料"))
            shelf = [dict(name="Cheap set", price=9.9, **{"30": dict(units=36093)}), dict(name="Slow set", price=5, **{"30": dict(units=20)}), dict(name="Dear set", price=60, **{"30": dict(units=90000)})]
            f = os.path.join(d, "资料", "brief.json")
            open_write(f, json.dumps(dict(term=p["term"], shelf=shelf)))
            os.mkdir(os.path.join(d, "成品"))
            for base in (d, os.path.join(d, "成品")):
                self.assertTrue(any("Cheap set" in x and "36,093" in x for x in room.judge(p, base)[1]))
            open_write(f, json.dumps(dict(term="别的品", shelf=shelf)))
            self.assertIsNone(room.cheaper(p, d))
        self.assertIsNone(room.cheaper(p, EX))

    def test_page_lists_what_was_not_seen(self):
        p = copy.deepcopy(SAMPLE)
        self.assertEqual(sum("同行在投" in x or "有没有同行" in x for x in room.gaps(p)), 0)
        p["facts"], p["series"] = [f for f in p["facts"] if not f.get("kind")], []
        t = "".join(room.gaps(p))
        for x in ("facebook.com/ads/library", "trends.google.com/explore", "TikTok Shop"):
            self.assertIn(x, t)
        self.assertIn("这次没看到", room.page(p, EX))

    def test_letter_says_it_once(self):
        k = self.p["kit"]["creator"]
        k["notes"] = ["Please disclose that the samples were gifted.", "Stop if hair snags. Any paid reuse needs written permission.", "Please skip battery claims."]
        k["need"] = "your usual size, and a shipping address through TikTok Shop"
        t = room.dm(self.p)
        self.assertIn("- Stop if hair snags.\n- Please skip battery claims.\n", t)
        self.assertNotIn("gifted", t)
        self.assertNotIn("shipping address", t)
        self.assertIn("tell me your usual size.", t)

    def test_not_found_is_not_a_fact(self):
        for t in ("Meta 广告库：当前没有可用内置浏览器，广告数未核", "近 7 天、近 30 天的销量未核实", "缺少内置浏览器，没查搜索热度"):
            self.p["facts"][0]["text"] = t
            self.bad("facts[0] 说的是没查成")
        self.assertFalse(room.hollow("沃尔玛同类 12.99 美元，结账价未核"))
        self.assertFalse(room.hollow("召回库里没查到同名的"))

    def test_ad_money_must_answer(self):
        self.p["videos"] = self.p["videos"][:1]
        self.p["budget"][1]["usd"] = 150
        self.p.pop("total")
        self.bad("不满 10 单看不出好坏")

    def test_proof_of_another_product(self):
        self.assertIn("达人那关只证明有人买「3 盒加胶（达人带）」，「入门套装」还没人买过", room.judge(self.p)[1])

    def test_never_raised(self):
        self.p["verdict"] = "别做"
        self.assertEqual(room.judge(self.p)[0], "别做")

    def test_budget(self):
        for i, k, v, word in ((0, "usd", 900, "200 份"), (0, "usd", -900, "大于 0"), (0, "qty", 0, "正整数"), (1, "usd", 200, "停手线"), (4, "usd", 20, "寄样运费")):
            self.setUp()
            del self.p["total"]
            self.p["budget"][i][k] = v
            self.bad(word)

    def test_reserve(self):
        del self.p["budget"][-1]["reserve"]
        self.bad("备用金")

    def test_two_routes_one_box(self):
        self.p["main"] = 2
        self.p["offers"][2].update(target_profit=1, media="tiktok")
        self.p["verdict"] = "小步试"
        self.assertEqual([x for x in room.check(self.p) if "没进预算" in x], [])
        del self.p["offers"][2]["goods"]
        self.bad("同一箱货")
        self.setUp()
        self.p["offers"][2]["cost"] += 1
        self.bad("同一箱货")

    def test_samples_not_bought(self):
        self.p["kit"]["creator"]["offer"] = 3
        self.bad("没有剩的可卖")

    def test_reserve_is_not_spending(self):
        for i in (0, 1, 3):
            self.setUp()
            self.p["budget"][i]["reserve"] = True
            self.bad("备用金")

    def test_tiktok_ads(self):
        o = self.p["offers"][0]
        o["media"] = "tiktok"
        self.assertEqual(room.judge(self.p)[0], "小步试")
        self.assertIsNone(room.peer(o, self.p))
        self.assertEqual((room.roi(o, 43.24), room.roi(o, 33.24)), ("1.85", "2.41"))
        self.p["cpa"] = dict(value=20, own=True, orders=12, media="tiktok", what="自己的账")
        self.assertEqual(room.peer(o, self.p), 20)
        self.assertEqual(room.check(self.p, EX), [])

    def test_letter_uses_same_commission(self):
        self.assertIn("earn 20% commission", room.dm(self.p))
        self.p["kit"]["creator"]["commission"] = 50
        self.bad("佣金")

    def test_too_good_words(self):
        self.p["kit"]["landing"]["faq"][0]["a"] = "Guaranteed safe for every buyer."
        self.bad("guarantee")
        self.setUp()
        del self.p["kit"]["landing"]["bullets"][0]["check"]
        self.bad("bullets[0]")

    def test_steps_do_not_overlap(self):
        self.p["calendar"][5]["date"] = "2027-02-16"
        self.bad("还没做完验收")
        self.p["calendar"][5]["date"] = "2027-03-03"
        self.bad("最早 2027-03-07")

    def test_main_not_bought(self):
        self.p["budget"] = [b for b in self.p["budget"] if b.get("offer") != 0]
        self.bad("没进预算")

    def test_samples(self):
        self.assertEqual(room.samples(self.p)["need"], 60)
        c = self.p["kit"]["creator"]
        c["gate"] = 30
        self.bad("才回本")
        c.update(gate=60, offer=0)
        self.bad("没有剩的可卖")

    def test_dates(self):
        w = self.p["order"]
        self.assertEqual(str(room.arrive(w)[0]), "2027-01-23")  # 3 天做、2 天交货代、10 天运
        self.assertEqual(str(room.arrive(dict(w, date="2027-01-26"))[0]), "2027-03-02")  # 做完离停工只剩一天，发不走
        shut = [dict(zip(("from", "to", "why"), x)) for x in (("2027-01-14", "2027-01-20", "a"), ("2027-01-10", "2027-01-12", "b"))]
        self.assertEqual(room.arrive(dict(w, closed=shut))[0], room.arrive(dict(w, closed=shut[::-1]))[0])
        self.assertEqual(str(room.latest(w)), "2027-01-10")
        for k, v, word in (("date", "2027-01-15", "赶不上"), ("make_days", -5, "整数"), ("ship_days", 2.5, "整数")):
            self.setUp()
            self.p["order"][k] = v
            self.bad(word)

    def test_made_up_number(self):
        for x in ("一天能赚 888 美元", "一天能赚 $888", "一天能赚 USD 888", "一天能赚 888 美金", "每单净赚 870 美元", "复购率 99%"):
            self.setUp()
            self.p["views"].append(x)
            self.bad("views[4]")
        self.setUp()
        self.p["stops"].append("每条花到 $9999 就停")
        self.bad("9,999")

    def test_unproven_words(self):
        del self.p["kit"]["ads"][0]["check"]
        self.bad("kit.ads[0]")
        self.p["kit"]["landing"]["h1"] = "Nails that survive your week"
        self.bad("h1")

    def test_video(self):
        self.p["videos"][0]["shots"][0]["s"] = 9
        self.bad("第一镜")

    def test_asked(self):
        self.p["asked"] = 3
        h = room.page(self.p, EX)
        self.assertIn("你问的「单盒甲片」：别投广告", h)
        self.assertIn("换成「入门套装」：", h)

    def test_unsafe_text(self):
        self.p["answer"], self.p["videos"][0]["angle"] = "<img src=x>", "</script><b>"
        h = room.page(self.p, EX)
        self.assertNotIn("<img src=x>", h)
        self.assertNotIn("</script><b>", h)

    def test_letters(self):
        t = room.dm(self.p)
        self.assertNotIn("before you post", t)
        self.assertIn("free and that you earn a commission", t)
        self.assertNotIn("估的", room.rfq(self.p))

    def test_blocked_gives_no_launch_files(self):
        p = copy.deepcopy(SAMPLE)
        p["verdict"], p["answer"], p["lead"] = "别做", "先别碰", "侵权通知没解决。"
        p["risks"][0]["block"] = True
        self.assertEqual(room.check(p, EX), [])
        self.assertEqual([x[0] for x in room.files(p)], ["供应商询价单.txt"])
        h = room.page(p, EX)
        self.assertNotIn("Hi [name]", h)
        self.assertNotIn("先确认：你有没有", h)
        self.assertIn("先哪儿都别打", h)

    def test_proof_does_not_carry_over(self):
        p = copy.deepcopy(SAMPLE)
        self.p = p
        p["calendar"][-1].update(do="过关就投 Meta", opens=0)
        self.bad("证明不了那款有人买")
        p["calendar"][-1]["opens"] = 2
        self.bad("付不起广告")
        del p["calendar"][-1]["opens"]
        self.bad("写 opens")
        p["calendar"][-1]["do"] = "先不投 Meta，按真报价重算"
        self.assertEqual(room.check(p, EX), [])

    def test_break_even_is_not_a_target(self):
        self.p = copy.deepcopy(SAMPLE)
        for x, ok in (("套装出厂价谈到 13 美元以下再说", False), ("套装出厂价谈到 5.66 美元以下再说", True)):
            self.p["media"][1]["why"] = x
            self.assertEqual(room.check(self.p, EX) == [], ok, x)

    def test_numbers_say_where_from(self):
        self.p = copy.deepcopy(SAMPLE)
        self.p["offers"][1]["assumed"].remove("cost")
        self.bad("没说从哪来")
        self.p["offers"][1]["known"] = dict(cost="用户给的")
        self.assertEqual(room.check(self.p, EX), [])
        del self.p["facts"][0]["seen"]
        self.bad("缺 seen")

    def test_one_gate_one_date(self):
        for k, v, word in (("lead", "卖满 60 份再说。", "份数只能有一个"), ("lead", "2 月 20 日前见分晓。", "日历里没有这一天"), ("answer", "能做，先花小钱", "封面别写")):
            self.p = copy.deepcopy(SAMPLE)
            self.p[k] = v
            self.bad(word)

    def test_kit_sells_the_main_offer(self):
        self.p = copy.deepcopy(SAMPLE)
        self.p["kit"]["landing"]["offer"] = 0
        self.bad("先别投的货不用写文件")
        self.setUp()
        self.p["videos"][0]["shots"][0]["say"] = "Guaranteed to stay on."
        self.bad("样片台词写了")

    def test_no_samples(self):
        self.p["kit"]["creator"].update(count=0, commission=20)
        self.p["budget"][4]["name"] = "杂费"
        self.assertEqual(room.check(self.p, EX), [])
        self.assertIn("earn 20% commission", room.dm(self.p))
        self.assertNotIn("达人跟进表.csv", [x[0] for x in room.files(self.p)])
        room.page(self.p, EX)

    def test_calendar_file(self):
        t = room.ics(self.p)
        self.assertEqual(t.count("BEGIN:VEVENT"), len(self.p["calendar"]))
        self.assertIn("DTEND;VALUE=DATE:20270301", t)


H = "Ad name,Amount spent (USD),"
OK = (  # (表, [(名字, 花费, 单数)])
    ("Reporting starts," + H + "Results,Result type,Cost per result,Purchase ROAS\n2027-03-01,,\"1,240.50\",14,,88.6,1\n2027-03-01,\"Dishes, day 7\",\"1,118.20\",12,Website purchases,93,1\n2027-03-01,Sizes,122.30,2,Website purchases,61,1\n2027-03-02,Sizes,10,1,Website purchases,10,1\n", [("Dishes, day 7", 1118.2, 12), ("Sizes", 132.3, 3)]),
    ("Ad name,Return on ad spend (ROAS),Amount spent (USD),Purchases\nA,0.8,400,4", [("A", 400, 4)]),
    ("Ad name,Spending limit,Amount spent (USD),Website purchase revenue,CPA (Purchases),Purchases\nA,500,60,239.97,20,3", [("A", 60, 3)]),
    ("Ad name,Total Cost,Impressions,Complete Payment,Clicks\nA,90,12000,3,200", [("A", 90, 3)]),
    ("Ad ID,Ad name,Spend,Purchases\n101,视频A,400,0\n102,视频A,60,4", [("视频A #101", 400, 0), ("视频A #102", 60, 4)]),
    ("Day,Ad name,Cost,Purchases\n2027-03-01,A,25,0.8\n2027-03-02,A,25,0.9\n2027-03-03,A,25,0.7\n2027-03-04,A,25,0.8", [("A", 100, 3)]),
    (H + "Purchases\nA,90,3\nA refund,-$30.00,0\nTotal Makeover Nails,150,0\n汇总,210,3\nTotal: 3 ads,210,3", [("A", 90, 3), ("A refund", -30, 0), ("Total Makeover Nails", 150, 0)]),
    ("素材,花费,订单\n合计,300,9\n甲,100,3\n乙,200,6", [("甲", 100, 3), ("乙", 200, 6)]),
    ("洗碗 118 0\n尺码,64.5,2\n账单：花了 1,200 出 11 单\n（例子）\nA,300,120\n视频 1 118 0", [("洗碗", 118, 0), ("尺码", 64.5, 2), ("账单", 1200, 11), ("A", 300, 120), ("视频 1", 118, 0)]),
    ("戴着干活7天 花了118美元 没出单\n不再猜尺码 花 90 出 3 单", [("戴着干活7天", 118, 0), ("不再猜尺码", 90, 3)]),
    ("素材,花费,取消订单,购买\n甲,200,10,0", [("甲", 200, 0)]), ("Ad name,Spend,Purchases,Refunded orders\nA,90,3,2", [("A", 90, 3)]),
    ("", []))
NO = (  # (表, 提醒里要有的字)：认不准就一条也不判
    (H + "Results,Result type\nA,300,120,Link clicks", "Link clicks"), (H + "Results\nA,300,120", "不一定是购买"), (H + "Impressions\nA,300,12000", "没有「购买」"), ("Ad name,Money,Views,Clicks\nA,300,100,200", "没认出"),
    ("广告名称\t已花费金额 (CNY)\t购买\nA\t700\t3", "不是美元"), ("Ad name,Currency code,Cost,Purchases\nA,CNY,720,3", "不是美元"), ("素材,花费CNY,订单\nA,720,3", "不是美元"), ("素材,已花费金额(人民币),订单\nA,720,3", "不是美元"), ("A ¥720 3", "不是美元"),
    ("视频2 花了 90 出了三单", "没看懂"), ("A 300", "没看懂"),
    ("素材,花费,取消订单\n甲,200,10", "没有「购买」"), ("素材,花费,购买\n甲,,10\n乙,60,1", "花费却是空的"), ("素材,花费,购买\n甲,200,10\n乙,600", "少了几格"), ("素材,花费,购买,订单\n甲,200,10,3", "都像单数"))


class Back(unittest.TestCase):
    def test_whole_campaign_stop_wins(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(EX, "room.example.json"), d)
            p = copy.deepcopy(PLAN)
            open_write(os.path.join(d, "p.json"), json.dumps(p))
            open_write(os.path.join(d, "a.csv"), "A 200 10\nB 900 0")
            r = subprocess.run([sys.executable, "-B", back.__file__, "a.csv", "p.json"], cwd=d, capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.assertIn("全部先停", r.stdout)
        self.assertNotIn("加钱**", r.stdout)
        self.assertEqual(back.settle([("加钱", "达标")], -10, 100), [("加钱", "达标")])

    def test_shown_at_the_line_is_stop(self):
        self.assertEqual(back.call(99.716, 0, 43.24, 33.24)[0], "停")

    def test_creator_gate(self):
        k = dict(gate=45, by="2027-02-28", start="2027-02-05", bad=dict(what="说掉了", days=7, min=30, limit=.1))
        for a, want in (((20, 10, 0, "2027-02-16"), "继续"), ((44, 40, 1, "2027-03-01"), "停"), ((44, 40, 1, "2027-02-28"), "继续"), ((50, 30, 2, "2027-02-20"), "过关"), ((50, 12, 0, "2027-02-20"), "先问人"), ((50, 12, 3, "2027-02-20"), "停"), ((50, 40, 4, "2027-02-20"), "停"), ((50, 40, 3, "2027-02-20"), "过关"), ((5, 1, 2, "2027-02-20"), ""), ((0, 0, 0, "2027-01-20"), "继续")):
            self.assertEqual(back.gate(k, *a)[0], want, a)
        self.assertIn("大约 40 份", back.gate(k, 20, 10, 0, "2027-02-16")[1])

    def test_rule(self):
        for a, want in (((99, 0), "继续"), ((100, 0), "停"), ((90, 3), "继续"), ((300, 10), "加钱"), ((290, 9), "继续"), ((60, 2), "继续"), ((120, 3), "留着"), ((160, 3), "继续"), ((230, 3), "停")):
            self.assertEqual(back.call(*a, 43.24, 33.24)[0], want, a)
        self.assertEqual(back.call(1, 5, -2, -9)[0], "停")
        self.assertIn("调低", back.call(1, 0, 43.24, -1.76)[1])

    def test_loss_never_passes_the_line(self):
        for n in range(30):
            for s in range(0, 2000, 7):
                if back.call(s, n, 43.24, 33.24)[0] != "停":
                    self.assertLess(s - n * 43.24, 99.72)

    def test_read(self):
        for raw, want in OK:
            q = back.parse(raw)
            self.assertEqual((q["warn"], [(x["name"], x["spend"], x["orders"]) for x in q["items"]]), ("", want), raw)

    def test_not_sure_then_no_verdict(self):
        for raw, word in NO:
            q = back.parse(raw)
            self.assertIn(word, q["warn"], raw)
            self.assertEqual(q["items"], [])

    def test_old_winner_running_dry(self):
        q = back.parse("Day,Ad name,Cost,Purchases\n2027-03-01,A,300,20\n2027-03-02,A,60,0\n2027-03-03,A,60,0")
        x = q["items"][0]
        self.assertEqual(x["dry"], 120)
        self.assertEqual(back.call(x["spend"], x["orders"], 43.24, 33.24, dry=x["dry"])[0], "停")
        self.assertEqual(back.call(x["spend"], x["orders"], 43.24, 33.24, dry=60)[0], "加钱")

    def test_which_offer(self):
        os_ = PLAN["offers"]
        self.assertEqual(back.pickoffer(os_, 0, ["单盒甲片"])[0], 3)
        self.assertEqual(back.pickoffer(os_, 0, [], 2)[0], 2)
        self.assertEqual(back.pickoffer(os_, 0, [])[0], 0)
        self.assertIsNone(back.pickoffer(os_, 0, ["甲", "乙"])[0])
        self.assertIn("对不上", back.pickoffer(os_, 0, ["3 盒加胶"])[1])
        self.assertEqual(back.pickoffer(os_, 0, ["3 盒加胶"], 2)[0], 2)

    def test_remember(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(EX, "room.example.json"), d)
            run = lambda t: (open_write(os.path.join(d, "a.csv"), t), subprocess.run([sys.executable, "-B", back.__file__, "a.csv", "room.example.json", "--remember"], cwd=d, capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8")))[1]
            self.assertEqual(run("甲 90 3").returncode, 0)
            self.assertEqual(run(NO[0][0]).returncode, 2)
            self.assertFalse(os.path.exists(os.path.join(d, "profile.json")))
            run("甲 400 10")
            with open(os.path.join(d, "profile.json"), encoding="utf-8") as f:
                c = json.load(f)["cpa"]
        self.assertEqual(c["value"], 40)
        self.assertEqual(room.check(dict(copy.deepcopy(PLAN), cpa=c), EX), [])  # 存下来的，能直接抄进下一份计划

    @unittest.skipUnless(NODE, "没有 node")
    def test_page_matches(self):
        for o, g in zip(PLAN["offers"], js(json.dumps(PLAN["offers"]) + f".map(function(o){{return calc(o,41.06,{room.STOP_X})}})")):
            for k, v in room.calc(o, 41.06).items():
                self.assertAlmostEqual(v, g[k], 6, k)
        for p in (PLAN, SAMPLE):
            rows, fixed = room.batch(p)
            g = js(f"lot({json.dumps(rows)},{json.dumps(p['offers'])},{fixed})")
            for k, v in room.lot(rows, p["offers"], fixed).items():
                self.assertAlmostEqual(v, g[k], 6, k)
        self.assertEqual(js("GROW"), back.GROW)
        cases = [(s, n, a, d) for s in (0, 40, 99.72, 118, 160, 230, 1234.5) for n in (0, 1, 2, 3, 9, 10, 12) for a in (33.24, -2) for d in (0, 120)]
        self.assertEqual(js(json.dumps(cases) + ".map(function(x){return call(x[0],x[1],43.24,x[2],3,x[3])})"), [list(back.call(s, n, 43.24, a, dry=d)) for s, n, a, d in cases])
        logs = [x for x, _ in OK + NO] + ["Day,Ad name,Cost,Purchases\n2027/03/01,A,300,20\n2027/03/02,A,60,0", "Ad name,SKU,Spend,Purchases\nA,单盒甲片,90,3\nA,单盒甲片,9,1"]
        for raw, a, b in zip(logs, js(json.dumps(logs) + ".map(function(x){return parse(x," + json.dumps(back.RULES) + ")})"), map(back.parse, logs)):
            self.assertEqual(a, b, raw)
        says = [["加钱", "达标"], ["停", "x"], ["留着", "没亏"]]
        for g, line in ((-10, 100), (-100, 100), (-99.997, 100), (5, 0)):
            self.assertEqual(js(f"settle({json.dumps(says)},{g},{line})"), [list(x) for x in back.settle(says, g, line)])
        k = dict(gate=45, by="2027-02-28", start="2027-02-05", bad=dict(what="说掉了", days=7, min=30, limit=.1))
        cs = [(s, q, b, d) for s in (0, 20, 45, 80) for q in (0, 12, 30, 41) for b in (0, 2, 3, 4) for d in ("2027-01-20", "2027-02-05", "2027-02-28", "2027-03-01")]
        self.assertEqual(js(json.dumps(cs) + ".map(function(x){return gate(" + json.dumps(k) + ",x[0],x[1],x[2],x[3])})"), [list(back.gate(k, *x)) for x in cs])
        w = dict(PLAN["order"], handoff=room.HANDOFF)
        ds = [f"2027-01-{i:02d}" for i in range(1, 32)] + ["2027-02-10", "2027-02-20"]
        self.assertEqual(js(json.dumps(ds) + ".map(function(d){return new Date(arrive(Object.assign(" + json.dumps(w) + ",{date:d})).land*864e5).toISOString().slice(0,10)})"), [str(room.arrive(dict(w, date=d))[0]) for d in ds])


def open_write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Brief(unittest.TestCase):
    def test_words(self):
        self.assertTrue(brief.tokens("press-on nails") <= brief.tokens("FTVOGUE Press On Nail kit"))
        self.assertEqual(brief.tokens("glasses boxes mattress shoes"), {"glass", "box", "mattress", "shoe"})

    def test_warmth(self):
        w = lambda e, u: dict(end=e, units=u)
        self.assertAlmostEqual(brief.warmth({"7": w("2026-12-18", 700), "30": w("2026-12-18", 3000), "launch": "2024-01-01"}), 1)
        self.assertAlmostEqual(brief.warmth({"7": w("2026-12-18", 700), "30": w("2026-12-18", 1000), "launch": "2026-12-09"}), 1)
        self.assertIsNone(brief.warmth({"7": w("2026-12-18", 700), "30": w("2026-09-18", 300), "launch": ""}))

    def test_recalls_every_word(self):
        old, seen = brief.get, []
        row = [dict(Title="Nail Glue Recalled", RecallDate="2025-01-02T0", URL="https://x.example/1", Products=[])]
        try:
            brief.get = lambda u: seen.append(u) or row
            hit, miss = brief.recalls(["press-on nails", "nail glue", "穿戴甲"])
            self.assertEqual((len(hit), miss, len(seen)), (1, [], 2))
            brief.get = lambda u: None if "glue" in u else []  # 一个查到空，一个没连上：不能说成没有召回
            self.assertEqual(brief.recalls(["press-on nails", "nail glue"]), ([], ["nail glue"]))
        finally:
            brief.get = old


class Zero(unittest.TestCase):
    def test_zero_sales_is_not_demand(self):
        c = load("card.example.json")
        self.assertEqual(card.judge(c)["verdict"], "值得测")
        for x in c["demand"]:
            x.update(number=0, value="0 件")
        self.assertEqual(card.judge(c)["verdict"], "先看着")


class Survive(unittest.TestCase):
    def test_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            head = "window_days,rank,product,revenue_usd,units,window_start,window_end,tiktok_url\n"
            open_write(os.path.join(d, "c_beauty.csv"), head + "".join(f"7,{i + 1},p{i},{7000 - i * 100 if i else 7000},1,2026-12-12,2026-12-18,https://t/{i}\n" for i in range(50)))
            base = dict(category="Beauty and Personal Care", window_start="2026-11-01", window_end="2026-11-30")
            old = [dict(base, product="a", tiktok_url="https://t/0", revenue_30d_usd="30000"), dict(base, product="b", tiktok_url="https://t/x", revenue_30d_usd="60000"), dict(base, product="c", tiktok_url="https://t/y", revenue_30d_usd="9000")]
            r = survive.test(old, d)
        self.assertEqual([x["state"] for x in r["items"]], ["站得住", "腰斩", "说不准"])

    def test_published(self):
        s = brief.ref("survive.json")
        self.assertEqual(s["total"], s["站得住"] + s["降温"] + s["腰斩"] + s["说不准"])


if __name__ == "__main__":
    unittest.main()
