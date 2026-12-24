#!/usr/bin/env python3
"""开投作战室：一份 plan.json → 一个能拖价格、能播样片、能拿走文件的网页，外加一个可以直接用的文件夹。

  python3 room.py plan.json [-o 作战室.html] [--kit 开投包]

AI 只写判断和文案；账、日期、预算、停手线都在这里算。对不上就不出页面，并说清差在哪。"""
import csv, datetime as dt, io, json, math, os, re, sys, traceback
sys.dont_write_bytecode = True
from back import GROW, RULES, gate
from card import HYPE, STOP_X
from view import STYLE, doors, esc, figure, hero, peaked, series, versus, yoy, yoy_text

HERE = os.path.dirname(os.path.abspath(__file__))
CALLS = {"放手做": "go", "小步试": "wait", "别做": "no"}
RATES = ("fee_rate", "commission", "refund_rate")
COSTS = ("cost", "inbound", "shipping")
SHOP = "https://ads.tiktok.com/help/article/requirements-to-register-as-a-seller-on-tiktok-shop"
HANDOFF = 2  # 做好以后，交给货代还要两天：停工前一天做完也发不走
LINK = r"https?://[^/\s.]+(\.[^/\s.]+)+"
PROOF = r"\b(we|i) (wore|tested|tried|used)\b|\bworn\b|\bfull week\b|\b\d+ days?\b|non-?toxic|zero damage|surviv|\blast(s|ed|ing)?\b|\bnever\b|guarant|waterproof|damage[- ]?free|\bgentle|\bsafe|clinical|\bcures?\b|\bday \d|#1|\bbest\b"
MONEY = r"(?:\$|USD\s?|US\$)\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s*(万|亿)?\s*(?:美元|美金|刀|USD)"
SWEAR = r"guarantee|100%|completely safe|never (?:fall|break|fail|peel)|risk[- ]free|clinically|cures?\b|fda[- ](?:approved|certified|registered)"
KNOW = {"cost": "出厂价", "inbound": "头程", "duty_rate": "关税", "shipping": "寄给买家", "fee_rate": "平台和支付费率", "refund_rate": "退款率", "weight_lb": "重量"}
SEEN = ("看到的", "搜到的", "你给的", "自带的")
EMPTY = "未核|没核|未查|没查(?!到)|未读|没读|无法读|读不[了到]|没有可用|(?:没有|缺少)内置浏览器"  # 没查成，不是查到了
SOLD = r"(?:卖(?:不)?(?:满|到|够|出)|不到|不满)\s*(\d+)\s*份"
DATE = r"(\d{1,2})\s*月\s*(\d{1,2})\s*[日号]"
LAUNCH = r"(?:开|投|加)\s*(?:Meta|Google|广告|TikTok 广告)"
EACH = r"每单|一单|每份|每件|每条|净赚|落袋"
PIC = {
    "hand": '<rect x="25" y="24" width="10" height="34" rx="5"/><rect x="37" y="13" width="10" height="42" rx="5"/><rect x="49" y="15" width="10" height="40" rx="5"/><rect x="61" y="25" width="10" height="32" rx="5"/><path d="M25 52v14c0 13 9 21 23 21s23-8 23-21V50M25 64C14 58 11 48 16 45s9 6 14 11"/><path d="M27 28h6M39 17h6M51 19h6M63 29h6" stroke-width="5"/>',
    "tips": '<path d="M20 30c0-9 12-9 12 0v16c0 6-12 6-12 0zM44 20c0-9 13-9 13 0v18c0 6-13 6-13 0z"/><path d="M66 34c4-8 15-3 12 6l-6 14c-3 6-14 1-11-5zM26 66c-6-7 3-15 9-8l10 12c4 6-5 12-9 8zM56 64c1-9 13-7 12 2l-3 15c-2 6-13 4-11-2z"/>',
    "sizes": '<path d="M10 40c0-8 10-8 10 0v18H10zM26 34c0-9 12-9 12 0v24H26zM44 30c0-10 13-10 13 0v28H44zM63 34c0-9 12-9 12 0v24H63zM80 42c0-7 9-7 9 0v16h-9z"/><g fill="#fff" stroke="none" font-size="9" font-weight="700" text-anchor="middle" font-family="sans-serif"><text x="15" y="72">0</text><text x="32" y="72">2</text><text x="50.500" y="72">4</text><text x="69" y="72">6</text><text x="84" y="72">8</text></g>',
    "sink": '<path d="M22 58V28c0-14 26-14 26 0v5M14 58h16M42 33h12M48 40v4M48 49v4"/><path d="M8 62h80l-7 20c-1 4-4 6-8 6H23c-4 0-7-2-8-6z"/><circle cx="60" cy="54" r="4"/><circle cx="70" cy="48" r="6"/><circle cx="78" cy="56" r="3"/>',
    "bill": '<path d="M26 12h44v70l-7-5-7 5-8-5-7 5-8-5-7 5z"/><path d="M36 28h24M36 38h24M36 48h14M36 62h10M54 62h6"/>',
    "timer": '<circle cx="48" cy="54" r="30"/><path d="M48 54V34M40 12h16M48 12v12M72 28l6-6M48 54l12 8"/>',
    "calendar": '<rect x="16" y="20" width="64" height="60" rx="7"/><path d="M16 38h64M32 12v14M64 12v14M30 52l8 8 14-14M60 60h8"/>',
    "box": '<path d="M14 34l34-16 34 16v34L48 84 14 68zM14 34l34 16 34-16M48 50v34M31 26l34 16"/>',
    "tube": '<path d="M34 12h28l-4 50H38zM40 62h16v10H40zM44 72l4 12 4-12M42 26h12M42 34h12"/>',
    "mirror": '<circle cx="48" cy="38" r="26"/><path d="M48 64v22M34 86h28M36 34c3-8 9-12 16-12"/>',
    "phone": '<rect x="28" y="8" width="40" height="80" rx="8"/><path d="M42 16h12M40 78h16M38 34h20M38 44h20M38 54h12"/>',
    "door": '<path d="M22 86V20h52v66M14 86h68M32 32h32M38 40h20M62 58v6"/>',
    "tag": '<path d="M14 46L46 14h32v32L46 78z"/><circle cx="65" cy="27" r="4"/><path d="M38 46l12 12M46 38l12 12"/>',
    "truck": '<path d="M8 26h48v42H8zM56 40h16l14 14v14H56"/><circle cx="26" cy="72" r="8"/><circle cx="70" cy="72" r="8"/>',
    "face": '<path d="M26 44c0-34 44-34 44 0 0 20-10 34-22 34S26 64 26 44z"/><path d="M38 44v2M58 44v2M40 60c5 5 11 5 16 0M26 40c10 0 20-6 24-14 4 8 12 12 20 14"/>',
    "split": '<rect x="10" y="20" width="76" height="56" rx="6"/><path d="M48 20v56M22 60l8-14 8 14M60 60l8-24 8 24"/>',
    "check": '<rect x="18" y="12" width="60" height="72" rx="7"/><path d="M30 32l5 5 9-9M52 33h16M30 50l5 5 9-9M52 51h16M30 68l5 5 9-9M52 69h16"/>',
}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


DUTY = json.loads(read(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "duty.json")))
POST = json.loads(read(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "post.json")))
JARGON = {"冷流量": "没见过你的人", "增量净单": "广告多带来的单", "净贡献": "落袋", "CPA": "一单广告费", "ROAS": "ROI", "归因": "算成谁带来的"}


def postage(lb):
    """USPS 官网商业价：[最近, 中间, 最远]。超出表就按最后一档，只当下限用。"""
    return next((v for k, v in POST["lb"].items() if lb <= float(k)), POST["lb"]["10"])


def day(s):
    return dt.date.fromisoformat(s)


def cn(d):
    return f"{d.month} 月 {d.day} 日"


def money(x):
    return ("-" if x < 0 else "") + f"${abs(x):,.2f}"


def calc(o, cpa=None):
    """一单的账。页面里的 calc() 和这里是同一套公式，test_room.py 会核对两边。cost 是出厂价，inbound 是摊到每件的头程，duty_rate 是关税占出厂价的几成。"""
    keep = 1 - sum(o.get(k, 0) for k in RATES)
    out_go = landed(o) + o.get("shipping", 0)
    left = o["price"] * keep - out_go
    aim = left - o.get("target_profit", 0)
    out = dict(keep=keep, left=left, aim=aim, stop=max(0, aim * STOP_X))
    if cpa is not None and keep > 0:
        out.update(need=(cpa + out_go) / keep, need2=(cpa + out_go + o.get("target_profit", 0)) / keep, cap=o["cost"] + (left - cpa) / (1 + o.get("duty_rate", 0)), cap2=o["cost"] + (aim - cpa) / (1 + o.get("duty_rate", 0)))
    return out


def talk(o, cpa=None):
    """出厂价谈到多少，付完广告还留得住想留的利润。保本价在 calc() 的 cap，那只是不亏。"""
    return o["cost"] + (calc(o)["aim"] - (cpa or 0)) / (1 + o.get("duty_rate", 0))


def peer(o, p):
    """跟谁比出单价。Meta 的数只管 Meta 的卖法，没有同一个渠道的数就返回 None。"""
    c = p.get("cpa") or {}
    return c.get("value") if o["media"] == c.get("media", "meta") else None


def who(p):
    return "你自己的出单价" if (p.get("cpa") or {}).get("own") else "同行中位数"


def roi(o, x):
    """每单广告费压到 x，后台的 ROI 是多少。往上取，填进后台不会亏。"""
    return f"{math.ceil(o['price'] / x * 100 - 1e-9) / 100:.2f}" if x > 0 else "做不到"


def landed(o):
    return o["cost"] * (1 + o.get("duty_rate", 0)) + o.get("inbound", 0)


def hollow(t):
    """整句只说「没查成」，一个查到的数都没有。"""
    return bool(re.search(EMPTY, t)) and not re.search(r"\d", re.sub(r"\d+\s*(?:天|日)|前\s*\d+(?:\s*名)?", "", t))


def carton(p, i):
    """写了同一个 goods 的卖法，是同一箱货。"""
    return p["offers"][i].get("goods") or i


def batch(p):
    """这批货进了多少、寄完样能卖多少，和货以外的开销。自己投之前先靠达人卖的，前 gate 份按达人那种卖法算，要付佣金。"""
    k, rows = p["kit"]["creator"], []
    sent = k.get("count") or 0
    for b in p["budget"]:
        if "offer" in b:
            take = min(sent, b["qty"]) if sent and carton(p, b["offer"]) == carton(p, k["offer"]) else 0
            sent -= take
            i = p["main"] if carton(p, b["offer"]) == carton(p, p["main"]) else b["offer"]
            r = dict(offer=i, qty=b["qty"], n=b["qty"] - take)
            if k.get("count") and k["offer"] != i and carton(p, k["offer"]) == carton(p, i):
                r.update(via=k["offer"], first=min(k.get("gate") or 0, r["n"]))
            rows.append(r)
    return rows, worst(p) - sum(b["usd"] for b in p["budget"] if "offer" in b)


def freight(lb, days):
    """一份货从中国运到美国：(走法, 底价, 没报价时先填多少)。"""
    f = POST["freight"]
    k, name = ("air", "空运") if days <= f["air_days"] else ("sea", "海运")
    return (name, *(round(lb * .4536 * x, 2) for x in f[k]))


def lot(rows, offers, fixed):
    """整批全卖光、广告花完，是赚是亏；卖到几成才回本（超过 1 就是卖光也不够）。"""
    back = spent = 0
    net = lambda o: o["price"] * (1 - sum(o.get(k, 0) for k in RATES)) - o["shipping"]
    for r in rows:
        o, d = offers[r["offer"]], r.get("first", 0)
        back += (r["n"] - d) * net(o) + (d * net(offers[r["via"]]) if d else 0)
        spent += r["qty"] * landed(o)
    need = (spent + fixed) / back if back > 0 else None
    n = sum(r["n"] for r in rows)
    units = math.ceil(need * n - 1e-9) if need else None
    return dict(net=back - spent - fixed, need=need, units=units, share=units / n if units else None)


def short(p):
    """卖到关口那一刻，整批还差多少才回本（负数就是已经回本）。没寄样就没有这一条。"""
    k, (rows, fixed) = p["kit"]["creator"], batch(p)
    if not k.get("count"):
        return None
    o = p["offers"][k["offer"]]
    return sum(r["qty"] * landed(p["offers"][r["offer"]]) for r in rows) + fixed - k["gate"] * (o["price"] * (1 - sum(o.get(x, 0) for x in RATES)) - o["shipping"])


def samples(p):
    """寄样要卖几份才回本：样品的货、寄样运费，除以达人带一份落袋多少。没有寄样返回 None。"""
    k = p["kit"]["creator"]
    if not k.get("count"):
        return None
    o = p["offers"][k["offer"]]
    cost, left = k["count"] * (landed(o) + k["post"]), calc(o)["left"]
    return dict(cost=cost, need=math.ceil(round(cost / left, 6)) if left > 0 else None)


def worst(p):
    """最坏亏多少：除了备用金，花出去的全打水漂。"""
    return sum(b["usd"] for b in p["budget"] if not b.get("reserve"))


def arrive(w):
    """下单日 → 到货日。做货或交货代撞上停工，就等复工后重新排。返回 (到货日, 撞上的那段)。"""
    a, hit = day(w["date"]), None
    ready = a + dt.timedelta(w["make_days"])
    for c in sorted(w.get("closed", ()), key=lambda c: c["from"]):
        if ready + dt.timedelta(HANDOFF) >= day(c["from"]) and a <= day(c["to"]):
            hit, a = c, day(c["to"]) + dt.timedelta(1)
            ready = a + dt.timedelta(w["make_days"])
    return ready + dt.timedelta(HANDOFF + w["ship_days"]), hit


def latest(w):
    """最晚哪天下单还赶得上开卖。"""
    d = day(w["sell"])
    for i in range(400):
        x = d - dt.timedelta(i)
        if arrive(dict(w, date=str(x)))[0] <= d:
            return x


def figures(p):
    """正文里能出现的美元数。返回 (一单的账, 全部)：说「每单」的，只认前一组。"""
    cpa = (p.get("cpa") or {}).get("value")
    unit, pool = [cpa or 0], [sum(b["usd"] for b in p["budget"]), worst(p)] + [b["usd"] for b in p["budget"]]
    for o in p["offers"]:
        cpa = peer(o, p)
        r = calc(o, cpa)
        unit += [o["price"], landed(o), o["cost"] * o.get("duty_rate", 0), o["cost"] * o.get("duty_rate", 0) + o.get("inbound", 0), *(o.get(k, 0) for k in COSTS), o.get("target_profit", 0), o["price"] * o["commission"], *(v for k, v in r.items() if k != "keep"), r["aim"] * 2, r["left"] - (cpa or 0), r["aim"] - (cpa or 0)]
        unit.append(talk(o, cpa))
        for k in (.8, .9, 1.1, 1.2, 1.3, 1.5):
            unit += [calc(dict(o, cost=o["cost"] * k), cpa)["left"], calc(dict(o, price=o["price"] * k), cpa)["left"], o["cost"] * k]
        pool.append(r["stop"] * len(p["videos"]))
        if (o.get("rival") or {}).get("price"):
            unit += [o["rival"]["price"], abs(o["price"] - o["rival"]["price"]), calc(dict(o, price=o["rival"]["price"]))["left"]]
    if samples(p):
        pool.append(samples(p)["cost"])
    rows, fixed = batch(p)
    pool += [lot(rows, p["offers"], fixed)["net"], short(p) or 0]
    for k in (.7, .8, .9, 1.1, 1.2, 1.3):
        pool.append(lot(rows, [dict(o, cost=o["cost"] * k) for o in p["offers"]], fixed)["net"])
    for f in p["facts"] + p["risks"]:
        pool += dollars(f["text"]) if re.match(LINK, str(f.get("url", ""))) else []
    return unit, unit + pool


def dollars(s):
    out = []
    for m in re.finditer(MONEY, s):
        v = float((m.group(1) or m.group(2)).replace(",", ""))
        out.append(v * {"万": 1e4, "亿": 1e8}.get(m.group(3), 1))
    return out


def percents(s):
    return [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*[%％]", s)]


def halts(p):
    """停手条件。达人这条路的两条由脚本写，份数和日期只有一个出处。"""
    k = p["kit"]["creator"]
    if not k.get("count"):
        return list(p.get("stops") or ())
    b = k["bad"]
    return [f"{cn(day(k['by']))}前，达人带货没卖满 {k['gate']} 份：不补货，也不开广告。", f"收到货满 {b['days']} 天的买家，至少问到 {b['min']} 个，{b['what']}的到了 {b['limit']:.0%}：停卖，先换货。"] + list(p.get("stops") or ())


def passed(p, c):
    """这一步的过关条件。达人带货那一步没写，就用关口。"""
    k = p["kit"]["creator"]
    if c.get("gate") or not k.get("count") or c.get("end") != k["by"]:
        return c.get("gate")
    b = k["bad"]
    return f"卖满 {k['gate']} 份；收到货满 {b['days']} 天的买家至少问到 {b['min']} 个，{b['what']}的不到 {b['limit']:.0%}"


def prose(p):
    yield from ((k, p.get(k) or "") for k in ("answer", "lead", "hot_say"))
    for k in ("views", "wrong", "stops"):
        yield from ((f"{k}[{i}]", x) for i, x in enumerate(p.get(k) or ()))
    yield from ((f"media[{i}]", x["do"] + "；" + x.get("why", "")) for i, x in enumerate(p["media"]))
    yield from ((f"risks[{i}]", x["text"]) for i, x in enumerate(p["risks"]))
    yield from ((f"calendar[{i}]", x["do"] + "；" + x.get("gate", "")) for i, x in enumerate(p["calendar"]))


def thin(p):
    """「别做」只给询价单，页面也不放样片、日历、邀约、广告和落地页，所以不逼人写。没写的补成空的。"""
    if p.get("verdict") == "别做":
        k = p.setdefault("kit", {})
        for d, q, v in ((p, "videos", []), (p, "calendar", []), (k, "creator", {}), (k, "ads", []), (k, "landing", {}), (k, "verify", [])):
            d.setdefault(q, v)
    return p.get("verdict") == "别做"


def check(p, base=None):
    e, no = [], thin(p)
    for k in ("title", "answer", "lead", "verdict", "checked_on", "term", "offers", "main", "media", "budget", "order", "calendar", "videos", "kit", "facts", "views", "risks", "wrong"):
        if p.get(k) in (None, "", []) and not (no and k in ("calendar", "videos")):
            e.append(f"缺 {k}")
    e += [f"缺 kit.{k}" for k in ("rfq", *(() if no else ("creator", "ads", "landing", "verify"))) if p.get("kit") and not p["kit"].get(k)]
    if e:
        return e
    good = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e9
    count = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
    if p["verdict"] not in CALLS:
        e.append("verdict 只能写：" + "、".join(CALLS))
    if len(p["answer"]) > 40:
        e.append(f"answer 有 {len(p['answer'])} 个字，封面一句话最多 40 个字")
    for i, o in enumerate(p["offers"]):
        known = o.get("known") or {}
        blank = [k for k in KNOW if k in o and k not in (o.get("assumed") or ()) and not str(known.get(k) or "").strip() and not (k == "inbound" and o.get("inbound_quote") or k == "shipping" and o.get("ship_quote"))]
        if blank:
            e.append(f"offers[{i}] 的 {'、'.join(blank)} 没说从哪来。你估的写进 assumed；用户给的、报价单上的、网页上查到的写进 known，例如 {{\"cost\": \"用户给的\"}}")
        if any(not good(o.get(k)) for k in ("price", *COSTS, *RATES, "duty_rate", "target_profit")):
            e.append(f"offers[{i}] 的 price、cost（出厂价）、inbound（摊到每件的头程，不含关税）、duty_rate（关税占出厂价的几成，例如 0.253）、shipping（寄给买家）、fee_rate、commission、refund_rate、target_profit 都要是不小于 0 的数")
        elif sum(o[k] for k in RATES) >= .95 or o["price"] <= 0:
            e.append(f"offers[{i}]：费率写成小数，例如 0.05；加起来不能吃光售价；售价要大于 0")
        if o.get("media") not in ("meta", "tiktok", "creator"):
            e.append(f"offers[{i}].media 写 meta（自己投 Meta）、tiktok（自己投 TikTok Shop 广告）或 creator（达人卖出才付佣金）")
        if p.get("market", "US") == "US" and good(o.get("shipping")):
            lb, fbt = o.get("weight_lb"), o.get("ship_by") == "fbt"
            if not good(lb) or not lb:
                e.append(f"offers[{i}] 缺 weight_lb：打包好一份多重，几磅。邮费按它查，拍脑袋填的邮费最容易把账算反")
            elif not o.get("inbound_quote") and good(o.get("inbound")) and count((p.get("order") or {}).get("ship_days")) and o["inbound"] < freight(lb, p["order"]["ship_days"])[1]:
                name, low, mid = freight(lb, p["order"]["ship_days"])
                e.append(f"offers[{i}].inbound 写了 {o['inbound']:g}，没有货代会接：{lb:g} 磅一份，{p['order']['ship_days']} 天到只能{name}，公开价最低也要 {low:.2f}，一般 {mid:.2f}。没有报价就填 {mid:.2f}，或者改走海运、把 ship_days 改长；真有更低的报价，把谁报的写进 inbound_quote")
            if fbt and o.get("media") == "meta":
                e.append(f"offers[{i}] 是自己网站的单，TikTok 官方仓不发。去掉 ship_by，按 USPS 填")
            elif fbt and o["shipping"] < POST["fbt"]:
                e.append(f"offers[{i}].shipping 写了 {o['shipping']:g}，TikTok 官方仓起步就要 {POST['fbt']}")
            elif not fbt and not o.get("ship_quote") and o["shipping"] < postage(lb)[0]:
                a, b, c = postage(lb)
                e.append(f"offers[{i}].shipping 写了 {o['shipping']:g}，寄不出去：{lb:g} 磅，USPS 官网商业价最近也要 {a:.2f}，中间 {b:.2f}，最远 {c:.2f}，还没算打包。没有报价就按中间那档填；走 TikTok 官方仓写 \"ship_by\": \"fbt\"；真有更低的报价，把谁报的写进 ship_quote")
        v = o.get("rival") or {}
        if v and not v.get("none") and not (v.get("name") and good(v.get("price")) and v["price"] and v.get("spec") and re.match(LINK, str(v.get("url", "")))):
            e.append(f"offers[{i}].rival 要有 name、price、spec（人家这个价给什么）、url；真没查到就写 {{\"none\": \"为什么没查到\"}}")
        if not v and i in (p["main"], p.get("asked", p["main"])):
            e.append(f"offers[{i}] 缺 rival：规格差不多的里头，买家最可能拿来比的那个便宜货，卖多少、给什么。你不查等于装没看见")
        if p.get("market", "US") == "US" and p.get("origin", "中国") == "中国" and good(o.get("duty_rate")) and o["duty_rate"] < DUTY["extra"] and not re.match(LINK, str(p.get("duty_free", ""))):
            e.append(f"offers[{i}].duty_rate 写了 {o['duty_rate']:g}。{DUTY['since']} 起中国货一律另加 {DUTY['extra']:.1%}，关税 = {DUTY['how']}。真有豁免，把依据的链接写进 duty_free")
    n = len(p["offers"])
    if not count(p["main"]) or p["main"] >= n or not count(p.get("asked", 0)) or p.get("asked", 0) >= n:
        e.append("main 和 asked 要指向 offers 里的一个，从 0 数")
    for i, b in enumerate(p["budget"]):
        if not good(b.get("usd")) or not b["usd"]:
            e.append(f"budget[{i}] 的 usd 要大于 0，不能拿负数凑平")
        if "offer" in b and (not count(b["offer"]) or b["offer"] >= n or not count(b.get("qty")) or not b["qty"]):
            e.append(f"budget[{i}] 写了 offer，就要有正整数的 qty，offer 从 0 数")
        if b.get("reserve") and (b.get("ad") or "offer" in b):
            e.append(f"budget[{i}]「{b['name']}」是要花掉的钱，不能算备用金")
    if sum(bool(b.get("reserve")) for b in p["budget"]) > 1:
        e.append("备用金只能有一行。别的都是要花的，花了就可能亏")
    w, c, k = p["order"], p["kit"]["creator"], p["kit"]["landing"]
    if not (no and not k) and (not count(k.get("offer")) or k["offer"] >= n):
        e.append("kit.landing 要写 offer：这页卖的是第几种卖法。按钮上的价自动用它的，h1、bullets、inside 也只能写它盒里有的")
    if any(o.get("media") in ("tiktok", "creator") for o in p["offers"]) and not p.get("no_shop"):
        e.append("有走 TikTok Shop 的卖法，就要写 no_shop：用户没有能在当地卖货的 TikTok 店，那该怎么办。一句话，别让他订完货才发现开不了店")
    if p.get("market", "US") == "US" and not ((p.get("duty") or {}).get("hts") and p["duty"].get("parts") and re.match(LINK, str(p["duty"].get("url", "")))):
        e.append("缺 duty：hts（税号）、parts（几层关税怎么加出来的）、url（税号或裁定的依据）")
    elif p.get("market", "US") == "US" and not p.get("duty_free"):
        e += [f"offers[{i}].duty_rate 是 {o['duty_rate']:.1%}，duty.parts 里写的几个数没有它。两边对上" for i, o in enumerate(p["offers"]) if good(o.get("duty_rate")) and not any(abs(x - o["duty_rate"] * 100) < .06 for x in percents(p["duty"]["parts"]))]
    if not count(w.get("make_days")) or not count(w.get("ship_days")):
        e.append("order 的 make_days、ship_days 要是不小于 0 的整数")
    if c.get("count") and not (count(c["count"]) and count(c.get("offer")) and c["offer"] < n and good(c.get("post")) and count(c.get("gate"))):
        e.append("kit.creator 要寄样，就写全：offer（寄哪款）、count（几份）、post（寄一份的运费）、gate（卖满几份才算过关）")
    b = c.get("bad") or {}
    if c.get("count") and not (c.get("by") in [x.get("end") for x in p["calendar"]] and b.get("what") and count(b.get("min")) and b["min"] >= 20 and count(b.get("days")) and good(b.get("limit")) and 0 < b["limit"] < 1):
        e.append("kit.creator 还要写：by（哪天前卖满，和日历里达人带货那一步的 end 同一天）和 bad（什么抱怨到几成就停），例如 {\"what\": \"说掉了\", \"days\": 10, \"min\": 30, \"limit\": 0.1}：收到货满 10 天的买家至少问到 30 个，说掉了的到一成就停。min 不少于 20")
    if not no and not c.get("count") and not good(c.get("commission")):
        e.append("kit.creator 不寄样，也要写 commission：给达人几成佣金，例如 20")
    try:
        ds = [day(x["date"]) for x in p["calendar"]] + [day(w["date"]), day(w["sell"]), day(p["checked_on"])]
        if any(day(x["end"]) < day(x["date"]) for x in p["calendar"] if x.get("end")) or any(day(x["to"]) < day(x["from"]) for x in w.get("closed", ())):
            e.append("calendar 或 closed 里有结束早于开始的")
    except (KeyError, ValueError) as x:
        e.append(f"日期写成 2027-01-08 这样，有一个读不出来：{x}")
    cpa = p.get("cpa")
    if cpa and not (good(cpa.get("value")) and cpa["value"] and cpa.get("what") and (cpa.get("own") is True and good(cpa.get("orders")) and cpa["orders"] >= 10 or re.match(LINK, str(cpa.get("url", ""))))):
        e.append("cpa 要有大于 0 的 value、what（是谁的数）和 url；用户自己的写 own: true 和 orders（满 10 单）")
    if any(o.get("media") == "meta" for o in p["offers"]) and not cpa:
        e.append("有要投 Meta 的卖法，就要给 cpa：同行出一单花多少，带来源。没有它，「能不能投」就是拍脑袋")
    if e:
        return e
    main, have, box = p["offers"][p["main"]], {}, lambda i: carton(p, i)
    for i, o in enumerate(p["offers"]):
        same = next(x for j, x in enumerate(p["offers"]) if box(j) == box(i))
        if abs(landed(o) - landed(same)) > .005:
            e.append(f"offers[{i}] 和「{same['name']}」写的是同一箱货（goods 一样），到美国仓的价却不一样")
    r = calc(main, peer(main, p))
    for i, b in enumerate(p["budget"]):
        if "offer" in b:
            o = p["offers"][b["offer"]]
            have[box(b["offer"])] = have.get(box(b["offer"]), 0) + b["qty"]
            if abs(landed(o) * b["qty"] - b["usd"]) > 1:
                e.append(f"budget[{i}]「{b['name']}」：{b['qty']} 份 × 到美国仓的价 {landed(o):.2f}（出厂价、关税、头程）= {landed(o) * b['qty']:.0f}，写的却是 {b['usd']}")
    total = sum(b["usd"] for b in p["budget"])
    if abs(total - p.get("total", total)) > 1:
        e.append(f"预算加起来是 {total:,.0f}，total 写的是 {p['total']:,.0f}")
    if box(p["main"]) not in have:
        e.append(f"主推的「{main['name']}」没进预算，拿什么卖。和别的卖法是同一箱货，就给这几种卖法写同一个 goods")
    ads, burn = sum(b["usd"] for b in p["budget"] if b.get("ad")), r["stop"] * len(p["videos"])
    if main["media"] == "creator" and ads:
        e.append("主推是达人带，这一轮不投广告，预算里就别有广告费。并进备用金；真要投，把主推换成投广告的那种卖法")
    if main["media"] != "creator" and r["left"] > 0:
        if r["aim"] <= 0:
            e.append(f"「{main['name']}」每单想留 {main['target_profit']}，可广告前总共才剩 {r['left']:.2f}")
        if ads < burn:
            e.append(f"{len(p['videos'])} 条素材都跑到停手线要 {burn:,.0f}，广告预算只有 {ads:,.0f}（广告那几行写 \"ad\": true）")
        elif r["aim"] > 0 and ads < r["aim"] * GROW - .5:
            e.append(f"广告预算 {ads:,.0f} 按每单 {r['aim']:.2f} 只够买 {ads / r['aim']:.0f} 单，不满 {GROW} 单看不出好坏，等于白花。加到 {r['aim'] * GROW:,.0f}，或者这一轮不投、只走达人")
    if worst(p) > total * .4 + 1 and p["verdict"] != "别做" and not p.get("big_bet"):
        e.append(f"一件没卖出就要亏 {worst(p):,.0f}，占全部预算的 {worst(p) / total:.0%}，第一批太重。第一批减到最坏亏 {total * .4:,.0f} 以内；非要这么多，把理由写进 big_bet")
    if not any(b.get("reserve") for b in p["budget"]):
        e.append("预算里留一笔备用金，写 \"reserve\": true。最坏亏多少，是按备用金以外全打水漂算的")
    s = samples(p)
    if s:
        o, got = p["offers"][c["offer"]], have.get(box(c["offer"]), 0)
        if got <= c["count"]:
            e.append(f"要寄 {c['count']} 份「{o['name']}」给达人，只进了 {got} 份，没有剩的可卖")
        if s["need"] is None:
            e.append(f"「{o['name']}」达人带一份就亏，别寄样")
        elif c["gate"] < s["need"]:
            e.append(f"寄 {c['count']} 份样要花 {s['cost']:,.0f}，卖满 {s['need']} 份才回本，gate 只写了 {c['gate']}")
        elif c["gate"] > got - c["count"] > 0:
            e.append(f"gate 要卖 {c['gate']} 份，寄完样只剩 {got - c['count']} 份")
        if not any(abs(b["usd"] - c["count"] * c["post"]) <= 1 for b in p["budget"] if not (b.get("ad") or b.get("reserve") or "offer" in b)):
            e.append(f"预算里没有寄样运费：{c['count']} 份 × {c['post']} = {c['count'] * c['post']:.0f}")
    land, hit = arrive(w)
    if land > day(w["sell"]):
        d = latest(w)
        e.append(f"货 {land} 才到{'（撞上' + hit['why'] + '）' if hit else ''}，开卖写的是 {w['sell']}，赶不上" + (f"；最晚 {d} 下单" if d else ""))
    if day(w["date"]) < day(p["checked_on"]):
        e.append("下单日在查证日之前")
    if ds[:-3] != sorted(ds[:-3]):
        e.append("calendar 要按日期排")
    if ds[0] < day(p["checked_on"]):
        e.append("calendar 第一步在查证日之前")
    for x, y in zip(p["calendar"], p["calendar"][1:]):
        if passed(p, x) and day(y["date"]) <= day(x.get("end", x["date"])):
            e.append(f"「{x['name']}」还没做完验收，「{y['name']}」就开始了。往后排")
    if k and box(k["offer"]) != box(p["main"]):
        e.append(f"落地页卖的是「{p['offers'][k['offer']]['name']}」，主推的却是「{main['name']}」。先别投的货不用写文件，改成主推的那款")
    if sorted(a["angle"] for a in p["kit"]["ads"]) != sorted(v["angle"] for v in p["videos"]):
        e.append("kit.ads 和 videos 要一条对一条，angle 写一样的")
    for x in p["calendar"]:
        t = x["name"] + "；" + x["do"]
        if any(not re.search("[不别没]$", t[:m.start()]) for m in re.finditer(LAUNCH, t)) or "opens" in x:
            i = x.get("opens")
            if not count(i) or i >= n:
                e.append(f"「{x['name']}」这一步要开广告，写 opens：投的是第几种卖法。只是复核，就把「开、投」去掉")
            elif box(i) != box(p["main"]):
                e.append(f"「{x['name']}」要投「{p['offers'][i]['name']}」，可这一轮卖的是「{main['name']}」，它卖得动证明不了那款有人买。改成「复核」，那款另做一轮小测")
            elif fit(p["offers"][i], peer(p["offers"][i], p), who(p))[1] == "no":
                e.append(f"「{x['name']}」要投「{p['offers'][i]['name']}」，按现在的账付不起广告。改成「重新算账」")
    if c.get("count"):
        after, b = [x for x in p["calendar"] if x["date"] > c["by"]], c["bad"]
        ok = day(c["by"]) + dt.timedelta(b["days"])
        if after and day(after[0]["date"]) < ok:
            e.append(f"「{after[0]['name']}」排在 {after[0]['date']}，太早：最后几天买的人还没用满 {b['days']} 天。最早 {ok}")
        s0, (rs, fx) = samples(p), batch(p)
        fine = {c["gate"], s0["need"], lot(rs, p["offers"], fx)["units"], *(x["n"] for x in rs), *(x["qty"] for x in rs)}
        e += [f"{q} 写了「{m.group()}」，关口是 {c['gate']} 份。份数只能有一个" for q, t in prose(p) if not q.startswith(("views", "wrong", "hot_say", "risks")) for m in re.finditer(SOLD, t) if int(m.group(1)) not in fine]
    days = {(d.month, d.day) for d in [*ds, *(day(x["end"]) for x in p["calendar"] if x.get("end")), land, latest(w) or land, *(day(x[q]) for x in w.get("closed", ()) for q in ("from", "to"))]} | {(int(a), int(b_)) for f in p["facts"] for a, b_ in re.findall(DATE, f["text"])}
    e += [f"{q} 写了「{m.group()}」，日历里没有这一天" for q, t in (*prose(p), ("no_shop", p.get("no_shop") or "")) if not q.startswith(("views", "wrong", "hot_say", "risks")) for m in re.finditer(DATE, t) if (int(m.group(1)), int(m.group(2))) not in days]
    for q, t in (*prose(p), ("no_shop", p.get("no_shop") or "")):
        for part in re.split(r"[，。；！？\n]", t):
            if re.search(r"(出厂价|货价|拿货价)[^，]{0,10}(以下|以内|不超过|低于|谈到|压到|降到)", part):
                top = max(talk(o, peer(o, p)) for o in p["offers"])
                e += [f"{q} 说出厂价谈到 {v:,.2f} 美元就行，可留得住利润的价最高 {top:,.2f}，再往上只是保本或者亏" for v in dollars(part) if v > top + .01 and v not in [o["cost"] for o in p["offers"]]]
    for where, s in (*prose(p), ("no_shop", p.get("no_shop") or "")):
        for a, b in JARGON.items():
            if a in s:
                e.append(f"{where} 写了「{a}」，朋友看不懂。换成「{b}」")
        if re.search("停|目标|出单价|广告费", s) and any(x not in ("3", "三") for x in re.findall(r"([\d.]+|[一二两三四五六])\s*倍", s)):
            e.append(f"{where} 另写了一条几倍就停的线，和页面上的打架：页面按目标的 {STOP_X} 倍算好了，还会跟着改价变。删掉这句")
    if p["verdict"] == "别做" and re.match(r"能|可以|值得|放手", p["answer"]):
        e.append("verdict 是别做，answer 却说能做。封面第一句改掉")
    if p["verdict"] == "小步试" and re.match(r"能做|可以做|值得做|放手|能卖", p["answer"]):
        e.append(f"结论是小步试，封面别写「能做」。写清花多少钱买一个什么答案，例如「可以花 {worst(p):,.0f} 美元试一次，别指望这批赚钱」")
    if c.get("count") and "commission" in c and abs(c["commission"] - p["offers"][c["offer"]]["commission"] * 100) > .01:
        e.append("kit.creator 的佣金和算账用的不一样。删掉它，邀约会自动用 offers 里的")
    if len(p["videos"]) != len({v["angle"] for v in p["videos"]}):
        e.append("几条素材的角度重复了")
    for i, v in enumerate(p["videos"]):
        n = sum(x["s"] for x in v["shots"])
        if n > 20:
            e.append(f"videos[{i}] 有 {n} 秒，最多 20 秒")
        if v["shots"][0]["s"] > 3:
            e.append(f"videos[{i}] 第一镜超过 3 秒，人早划走了")
        for x in v["shots"]:
            if len(x.get("say", "").split()) > x["s"] * 3.5 + 1:
                e.append(f"videos[{i}] 「{x['say']}」{x['s']} 秒念不完")
            if x.get("pic") and x["pic"] not in PIC:
                e.append(f"videos[{i}] 没有图标 {x['pic']}，可用：" + " ".join(PIC))
    for i, f in enumerate(p["facts"]):
        if hollow(f["text"]):
            e.append(f"facts[{i}] 说的是没查成，不叫事实。挪到 wrong，写清缺的是什么、去哪补")
        if f.get("seen") not in SEEN:
            e.append(f"facts[{i}] 缺 seen：打开原页看过写「看到的」，只在搜索结果里见过写「搜到的」，用户说的写「你给的」，备料那一页自带的写「自带的」")
        if f.get("kind") == "同行在投" and not re.search(r"facebook\.com/ads/library|library\.tiktok\.com|adstransparency\.google\.com", str(f.get("url", ""))):
            e.append(f"facts[{i}] 写了同行在投，链接要能直接打开那条广告（Meta、TikTok 或 Google 的广告库）")
        if not re.match(LINK, str(f.get("url", ""))):
            e.append(f"facts[{i}] 没有能打开的链接。没有链接的不叫事实，放进 views 或 wrong")
        if f.get("kind") == "同款销量" and not (good(f.get("number")) and f.get("window") in ("近 7 天", "近 30 天") and f.get("date") and 0 <= (day(p["checked_on"]) - day(f["date"])).days <= 14 and f.get("market") == p.get("market")):
            e.append(f"facts[{i}] 是同款销量，要写 market（和 plan 的 market 一样，别拿别国的数）、number、window（近 7 天 / 近 30 天）和 date（那段时间的最后一天，不能晚于查证日，也不能早过 14 天）")
    k = p["kit"]
    for i, a in enumerate(k["ads"]):
        if not a.get("check") and re.search(PROOF, " ".join((a["text"], a["headline"], a["desc"])).lower()):
            e.append(f"kit.ads[{i}] 写了还没证明的话（用过、耐用、安全、几天），加 \"check\"：先做到什么才能发")
    if re.search(PROOF, (k["landing"].get("h1", "") + " " + k["landing"].get("sub", "")).lower()):
        e.append("落地页的 h1 和 sub 只写卖的是什么，别写还没证明的效果。效果放进 bullets，加 \"check\": true")
    for i, b in enumerate(k["landing"].get("bullets", ())):
        if not b.get("check") and re.search(PROOF, (b["h"] + " " + b["p"]).lower()):
            e.append(f"落地页 bullets[{i}] 是要证明的话，加 \"check\": true")
    for t, x in (("落地页", k["landing"]), ("广告文案", [[a["text"], a["headline"], a["desc"]] for a in k["ads"]]), ("样片台词", [s.get("say", "") for v in p["videos"] for s in v["shots"]]), ("达人邀约", [str(v) for v in c.values()])):
        m = re.search(SWEAR, json.dumps(x, ensure_ascii=False).lower())
        if m:
            e.append(f"{t}写了「{m.group()}」，这种保证说不得。换成你真做得到的具体说法")
    raw = json.dumps(p, ensure_ascii=False)
    e += [f"文案里有「{h}」，删掉" for h in HYPE if h in raw]
    unit, pool = figures(p)
    near = lambda v, xs: any(abs(v - abs(x)) <= max(.51, abs(x) * .005) for x in xs)
    rates = [o[k] * 100 for o in p["offers"] for k in RATES] + [x for f in p["facts"] + p["risks"] for x in percents(f["text"])]
    for k, t in prose(p):
        for part in re.split(r"[，。；！？\n]", t):
            for v in dollars(part):
                if not near(v, pool):
                    e.append(f"{k} 写了 {v:,.2f} 美元，账、预算和事实里都没有这个数")
                elif re.search(EACH, part) and not near(v, unit):
                    e.append(f"{k} 说每单 {v:,.2f} 美元，一单的账里没有这个数")
        if k in ("answer", "lead") or k.startswith("views"):
            e += [f"{k} 写了 {x:g}%，费率和事实里都没有" for x in percents(t) if not any(abs(x - y) < .6 for y in rates)]
    if not e:
        call, why = judge(p, base)
        if call != p["verdict"]:
            e.append(f"按账和证据，结论只能是「{call}」：{'；'.join(why)}。把 verdict、answer、lead 一起改了再跑，别让封面和账各说各的")
    return e


def fit(o, cpa, name="同行中位数"):
    """单看账，这种卖法行不行：(角标, 颜色, 为什么不行)。"""
    r, paid = calc(o, cpa), o["media"] != "creator"
    if r["left"] <= 0:
        return "别做", "no", "卖一单就亏，还没算广告费"
    if paid and cpa is not None and r["left"] < cpa:
        return "别投广告", "no", f"一单最多花得起 {money(r['left'])}，{name}要 {money(cpa)}"
    if paid and cpa is None:
        return ("先小测", "wait", f"没有出单价可比，一单广告费压到 {money(r['aim'])} 以内") if r["aim"] > 0 else ("利润太薄", "wait", "")
    return ("账过得去", "go", "") if r["aim"] >= (cpa or 0) else ("利润太薄", "wait", "")


def short_name(s):
    return s if len(s) <= 32 else s[:32].rsplit(" ", 1)[0]


def cheaper(p, base):
    """备料时榜上搜到、比主推和自己挑的那个对手都便宜，还卖得动的同类货。别只挑贵的来比。"""
    o = p["offers"][p["main"]]
    top = min(o["price"] / 1.1, (o.get("rival") or {}).get("price") or o["price"])
    for d in ("资料", os.path.join("..", "资料"), "."):
        try:
            b = json.loads(read(os.path.join(base, d, "brief.json")))
        except (OSError, ValueError):
            continue
        n = lambda x: ((x.get("30") or {}).get("units") or 0)
        xs = [x for x in b.get("shelf", ()) if x.get("price") and x["price"] < top and n(x) >= 1000] if str(b.get("term", "")).lower() == str(p.get("term", "")).lower() else []
        return max(xs, key=n) if xs else None
    return None


NOTHING = "没看到同款有人买，没看到同行在投，搜的人也没见涨，这批货全卖光还亏"


def judge(p, base=None):
    """结论由脚本把关，只降不升。返回 (结论, 为什么不是更高)。"""
    o = p["offers"][p["main"]]
    cpa = peer(o, p)
    r, why, call = calc(o, cpa), [], p["verdict"]
    name, tone, bad = fit(o, cpa, who(p))
    if tone == "no":
        return "别做", [bad]
    stuck = [f"这一关没过，不能卖：{x['text'].rstrip('。')}" for x in p["risks"] if x.get("block")]
    if stuck:
        return "别做", stuck
    if tone == "wait":
        why.append("没有同一个渠道的出单价可比，得先花小钱试" if o["media"] != "creator" and cpa is None else f"付完{who(p)}，每单只剩 {money(r['left'] - cpa)}，不到想留的 {money(o['target_profit'])}" if o["media"] != "creator" else f"每单落袋 {money(r['left'])}，不到想留的 {money(o['target_profit'])}")
    guess = [n for k, n in KNOW.items() if k in o.get("assumed", ())]
    if guess:
        why.append("、".join(guess[:3]) + (f"等 {len(guess)} 项" if len(guess) > 3 else "") + "还是假设")
    sold, seen, rise = any(f.get("kind") == "同款销量" and f.get("number", 0) >= 10 for f in p["facts"]), any(f.get("kind") == "同行在投" for f in p["facts"]), False
    if not sold:
        why.append("还没看到同款最近 30 天卖出 10 件以上")
    if not seen:
        why.append("还没看到同行在投广告")
    if not p.get("series"):
        why.append("搜索热度没查")
    v = o.get("rival") or {}
    if v.get("none"):
        why.append("没查到买家会拿什么便宜货来比")
    elif v and o["price"] > v["price"] * 1.1:
        why.append(f"比「{v['name']}」贵 {o['price'] / v['price'] - 1:.0%}" + ("，跟到它的价就亏" if calc(dict(o, price=v["price"]))["left"] <= 0 else ""))
    x = cheaper(p, base) if base else None
    if x:
        why.append(f"热榜上有更便宜的同类：「{short_name(x['name'])}」均价 {money(x['price'])}，近 30 天卖了 {x['30']['units']:,.0f} 件（一份装几个可能不一样）")
    k = p["kit"]["creator"]
    if k.get("count") and carton(p, k["offer"]) != carton(p, p["main"]):
        why.append(f"达人那关只证明有人买「{p['offers'][k['offer']]['name']}」，「{o['name']}」还没人买过")
    rows, fixed = batch(p)
    flat = bool(rows) and lot(rows, p["offers"], fixed)["net"] <= 0
    if flat:
        why.append("这批货全卖光也不赚")
    for x in p.get("series", ()) if base else ():
        s = series(x, base)
        q = s["points"]
        y = yoy(q)
        rise = rise or bool(y and y[0] > y[1] * 1.1 and not peaked(q, s["now"]))
        if y and y[0] < y[1] * .9:
            why.append("搜的人比去年同期少")
        if peaked(q, s["now"]):
            why.append("搜索已经从高点掉下来不少")
    if flat and not (sold or seen or rise) and (base or not p.get("series")):
        return "别做", [NOTHING]
    if call == "放手做" and why:
        call = "小步试"
    return call, why


def film_text(v):
    t, out = 0, [f"# {v['angle']}", ""]
    for i, s in enumerate(v["shots"], 1):
        out.append(f"{i}. {t}–{t + s['s']} 秒｜{s.get('how', '')}｜{s['see']}" + (f"\n   台词：{s['say']}" if s.get("say") else ""))
        t += s["s"]
    return "\n".join(out + ["", f"要准备：{v['prep']}", f"可能死在：{v['fail']}"]) + "\n"


def table(rows):
    f = io.StringIO()
    csv.writer(f).writerows(rows)
    return "\ufeff" + f.getvalue()


def track(p):
    """达人跟进表：寄了几份就几行。"""
    k = p["kit"]["creator"]
    return table([["达人", "主页链接", "答应日期", "寄出", "收到", "视频链接", "发布", "播放", "卖出", "退货", f"{k['bad']['what']}的人数", "书面答应投广告（是/否）"]] + [[f"第 {i} 个"] + [""] * 11 for i in range(1, k["count"] + 1)])


def listing(p):
    """TikTok Shop 商品页文案：和落地页同一份内容，价格用主推的。"""
    k, o = p["kit"]["landing"], p["offers"][p["main"]]
    tag = lambda b: "【先做到，再写】" if b.get("check") else ""
    return "\n".join([f"标题：{k['h1']}", f"价格：${o['price']:.2f}", "", k["sub"], "", *(f"- {tag(b)}{b['h']}: {b['p']}" for b in k["bullets"]), "", "In the box:", *(f"- {x}" for x in k["inside"]), "", "How to use:", *(f"{i}. {x}" for i, x in enumerate(k["steps"], 1)), "", *(f"Q: {q['q']}\nA: {q['a']}" for q in k["faq"])]) + "\n"


def ics(p):
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//hot-product-buyer//room//CN"]
    for i, c in enumerate(p["calendar"]):
        a, clean = day(c["date"]), lambda s: s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
        out += ["BEGIN:VEVENT", f"UID:{p['checked_on']}-{i}-{abs(hash_(p['title'] + c['do']))}@hot-product-buyer", f"DTSTAMP:{p['checked_on'].replace('-', '')}T000000Z", f"DTSTART;VALUE=DATE:{a:%Y%m%d}",
                f"DTEND;VALUE=DATE:{day(c.get('end', c['date'])) + dt.timedelta(1):%Y%m%d}", "SUMMARY:" + clean(c["name"]), "DESCRIPTION:" + clean(c["do"] + ("\n过关条件：" + passed(p, c) if passed(p, c) else "") + "\n日期按假设的天数排，拿到报价再改"),
                "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + clean(c["name"]), "TRIGGER:-P1D", "END:VALARM", "END:VEVENT"]
    return "\r\n".join(out + ["END:VCALENDAR", ""])


def hash_(s):
    n = 0
    for c in s:
        n = (n * 131 + ord(c)) % 1000000007
    return n


def rfq(p):
    k, w = p["kit"]["rfq"], p["order"]
    ask = ["样品多少钱，几天能寄出", "每款分开报：出厂价，按数量分档；每箱几件、多重、多大", "交到上面这个地址，运费、关税分别多少", f"有没有现货；{cn(day(w['date']))}下单，哪天能发", *k["ask"],
           f"用到专利的，发专利号和授权书：写明哪几款、能不能卖到{p.get('market_name', '美国')}、到哪天", *(f"{cn(day(c['from']))}到 {cn(day(c['to']))}这段放不放假，哪天恢复发货" for c in w.get("closed", ()))]
    return "\n".join(["你好，我想先打样，合适就长期拿货。", "", f"要的货：{k['what']}", "规格：", *(f"- {x}" for x in k["specs"]), f"数量：{k['qty']}", f"交到：[你的货代仓地址和邮编，或{p.get('market_name', '美国')}收货邮编]", "", "麻烦一次报清楚：",
                      *(f"{i}. {x}" for i, x in enumerate(ask, 1)), "", "报价请注明含不含税。谢谢。"]) + "\n"


SAID = r"disclos|commission|gifted|\bpaid\b|written (?:permission|agreement)|video in (?:our |an )?ads?\b|no positive review|honest (?:opinion|feedback|review)|sent (?:me|it|you|this|them)\b.*\bfree"


def fresh(t):
    """邀约里固定几句已经说过的（免费寄、要披露、投广告另谈），AI 又写一遍的就去掉。"""
    return " ".join(x for x in re.split(r"(?<=[.!?”\"])\s+", t.strip()) if x and not re.search(SAID, x, re.I))


def dm(p):
    k, d = p["kit"]["creator"], day(p["order"]["sell"])
    need = re.sub(r",?\s*(?:and|plus)\s+[^,]*\baddress\b[^,]*$", "", k.get("need") or "")
    return (f"Hi [name],\n\n{k['why_you']}\n\nI'd like to send you {k['product']}, free. There's no script. Please say what you really think, good or bad.\n\nThe idea: {k['idea']}\n\n"
            f"You'd earn {p['offers'][k['offer']]['commission'] * 100 if k.get('count') else k['commission']:g}% commission on orders through your TikTok Shop link. Returned orders don't count.\n\nA few quick notes:\n" + "".join(f"- {x}\n" for x in map(fresh, k["notes"]) if x)
            + "- Please say in the video that we sent it free and that you earn a commission, and turn on TikTok's content disclosure.\n- If yours does well, I may ask to run it as an ad. We'd agree on that, and what I pay you for it, in writing first.\n\n"
            f"If it sounds fun, just say yes{' and tell me ' + need if need else ''}. I'll send a sample request through TikTok Shop, so there's no need to share your address here. Samples go out around {d:%B} {d.day}.\n\n[your name], [brand]\n")


def landing(p):
    k, x = p["kit"]["landing"], lambda s: esc(s)
    o = p["offers"][k["offer"]]
    ph = lambda s, h=300: f'<div class="ph" style="min-height:{h}px"><span>PHOTO<br>{x(s)}</span></div>'
    fact = lambda b: x(b["p"]) + (' <mark title="上线前核对">先核对</mark>' if b.get("check") else "")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{x(k['h1'])}</title><style>
*{{box-sizing:border-box}}body{{margin:0;font:17px/1.6 -apple-system,"Segoe UI",Roboto,sans-serif;color:#1d1a1a;background:#fffaf7}}.draft{{background:#ffe9a8;font-size:13px;line-height:1.5;padding:10px 18px}}.w{{max-width:1040px;margin:0 auto;padding:0 20px}}header{{padding:18px 0;font-weight:800;letter-spacing:.04em}}
.top{{display:grid;grid-template-columns:1fr 1fr;gap:40px;align-items:center}}h1{{font-size:clamp(34px,5.4vw,60px);line-height:1.05;letter-spacing:-.03em;margin:0 0 16px}}h2{{font-size:28px;letter-spacing:-.02em;margin:56px 0 18px}}.sub{{font-size:19px;color:#5d5350;margin:0 0 22px}}.buy{{display:block;text-align:center;background:#1d1a1a;color:#fff;text-decoration:none;border-radius:14px;font-weight:700;font-size:18px;padding:17px}}.fine{{font-size:14px;color:#7d716d;text-align:center;margin:10px 0 0}}
.ph{{border:2px dashed #e2c9bd;border-radius:20px;background:#fff1ea;display:grid;place-items:center;text-align:center;color:#a5705a;font-size:14px;font-weight:600;padding:20px}}.three{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}}.three div{{background:#fff;border-radius:18px;padding:20px}}.three b{{display:block;font-size:18px;margin-bottom:6px}}mark{{background:#ffe9a8;font-size:12px;border-radius:5px;padding:1px 6px;white-space:nowrap}}ul,ol{{padding-left:1.2em}}li{{margin:8px 0}}.two{{display:grid;grid-template-columns:1fr 1fr;gap:36px;align-items:center}}details{{border-top:1px solid #eadfd9;padding:15px 0}}summary{{font-weight:700;cursor:pointer}}details p{{margin:8px 0 0;color:#5d5350}}.end{{margin:56px 0 40px}}
@media(max-width:760px){{.top,.two,.three{{grid-template-columns:1fr;gap:22px}}h2{{margin-top:42px}}}}</style></head><body>
<div class="draft">文案和版式参考稿，不能直接投广告。上线前：换成你自己拍的图；标「先核对」的话，样品做到了才留；方括号换成真的；接上结账；补齐页脚四个政策页。</div>
<div class="w"><header>{x(k.get('brand', 'YOUR BRAND'))}</header><div class="top"><div>{ph(k['photos'][0], 380)}</div><div><h1>{x(k['h1'])}</h1><p class="sub">{x(k['sub'])}</p><a class="buy" href="#pay">{x(k['cta'])} · ${o['price']:.2f}</a><p class="fine">{x(k['fine'])}</p></div></div>
<h2>{x(k.get('why_title', 'Why it works'))}</h2><div class="three">{''.join(f"<div><b>{x(b['h'])}</b>{fact(b)}</div>" for b in k['bullets'])}</div>
<div class="two"><div><h2>What's in the box</h2><ul>{''.join(f'<li>{x(i)}</li>' for i in k['inside'])}</ul></div>{ph(k['photos'][1])}</div>
<div class="two">{ph(k['photos'][2])}<div><h2>How to use it</h2><ol>{''.join(f'<li>{x(i)}</li>' for i in k['steps'])}</ol></div></div>
<h2>Questions, answered</h2>{''.join(f"<details><summary>{x(q['q'])}</summary><p>{x(q['a'])}</p></details>" for q in k['faq'])}
<div class="end"><a class="buy" href="#pay">{x(k['cta'])} · ${o['price']:.2f}</a><p class="fine" id="pay">[Draft: connect your checkout here]</p></div><p class="fine" style="padding-bottom:40px">[Privacy policy] · [Refund policy] · [Terms] · [Contact email and address]</p></div></body></html>"""


def files(p):
    """拿走就能用的文件：(文件名, 标题, 给谁用, 内容, 预览)。"""
    ask = ("供应商询价单.txt", "供应商询价单", "中文，发给 1688 或工厂", rfq(p), "")
    if p["verdict"] == "别做":
        return [ask]  # 先别做的货，只留询价和核实用的，不给邀约、广告和落地页
    total, ads, o, k = sum(b["usd"] for b in p["budget"]), p["kit"]["ads"], p["offers"][p["main"]], p["kit"]["creator"]
    later = "" if any(b.get("ad") for b in p["budget"]) else "，这一轮不投，先放着"
    guess = lambda b: "" if "offer" not in b else "出厂价是假设" if "cost" in p["offers"][b["offer"]].get("assumed", ()) else "出厂价已核对"
    span = lambda c: cn(day(c["date"])) + ("到 " + cn(day(c["end"])) if c.get("end") else "")
    return [ask,
            ("达人邀约.txt", "达人邀约", "英文，先把方括号换成真的", dm(p), ""),
            *([("达人跟进表.csv", "达人跟进表", f"{k['count']} 行，边寄边填，复核那天照它算", track(p), f"{k['count']} 行，每个达人一行：寄出、收到、发布、播放、卖出、退货、{k['bad']['what']}")] if k.get("count") else []),
            *([("商品页文案.txt", "商品页文案", "英文，贴进 TikTok Shop", listing(p), "")] if o["media"] != "meta" else []),
            ("广告文案.csv", "广告文案", f"英文 {len(ads)} 组，对应 {len(p['videos'])} 条样片{later}", table([["angle", "primary_text", "headline", "description", "先做到才能发"]] + [[a["angle"], a["text"], a["headline"], a["desc"], a.get("check", "")] for a in ads]), "\n\n".join((f"【先做到：{a['check']}】\n" if a.get("check") else "") + f"{a['headline']}\n{a['text']}\n{a['desc']}" for a in ads)),
            ("分镜.md", "分镜和台词", "发给拍摄的人", "\n---\n\n".join(film_text(v) for v in p["videos"]), ""),
            ("日历.ics", "日历", "双击导入，提前一天提醒", ics(p), "\n".join(f"{span(c)}：{c['name']}" for c in p["calendar"])),
            ("预算.csv", "预算表", "Excel 能直接打开", table([["用在哪", "美元", "数量", "单价", "依据"]] + [[b["name"], b["usd"], b.get("qty", ""), round(landed(p["offers"][b["offer"]]), 2) if "offer" in b else "", guess(b)] for b in p["budget"]] + [["合计", total, "", "", ""]]), "\n".join(f"{b['name']}：${b['usd']:,.0f}" for b in p["budget"]) + f"\n合计：${total:,.0f}"),
            ("落地页.html", "落地页草稿", f"英文，卖的是「{p['offers'][p['kit']['landing']['offer']]['name']}」，文案和版式参考，不能直接上线{later}", landing(p), "")]


def door(url, text="打开看"):
    return f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(text)}</a>'


def gaps(p):
    """下单前该自己点开看、可这次没看到的。命令行版没有浏览器，常缺这几样。"""
    d = dict((t, u) for t, u in doors(p.get("term") or "", market=p["market"]))
    kinds, o = {f.get("kind") for f in p["facts"]}, []
    if "同行在投" not in kinds and "Meta 广告" in d:
        o.append(f"{door(d['Meta 广告'], '有没有同行在投')}：投满 30 天还开着的，满 3 家才算有人赚到钱")
    if not p.get("series") and "搜索热度" in d:
        o.append(f"{door(d['搜索热度'], '搜的人是多是少')}：上个月和去年同月比，低了就别压货")
    if "同款销量" not in kinds and p.get("term"):
        o.append(f"有没有人按你这个价买：在 TikTok Shop 搜 {esc(p['term'])}，看价钱差不多的那几条卖了多少")
    return o


def hot(p, base):
    s = json.loads(read(os.path.join(HERE, "..", "references", "survive.json")))
    kinds = (("ok", "站得住", "#16a37b"), ("cool", "降温", "#f0b04b"), ("half", "掉了一半以上", "#cfd7e4"), ("dunno", "说不准", "#fff"))
    n = [s["站得住"], s["降温"], s["腰斩"], s["说不准"]]
    order = [k[0] for k, c in zip(kinds, n) for _ in range(c)]
    a, b = (cn(day(s["old"][0])) + "到 " + cn(day(s["old"][1]))), (cn(day(s["now"][0])) + "到 " + cn(day(s["now"][1])))
    moved = f"（{s['named']} 件换了链接，按品名对的）" if s.get("named") else ""
    then = f'{(day(s["now"][1]) - day(s["old"][1])).days} 天后'
    left = (f'<div><h3 style="margin:0 0 6px;font-size:18px">上一张热榜的 {s["total"]} 件，{then} {s["腰斩"]} 件日均收入掉了一半以上</h3><div class="seg" role="group" aria-label="切换时间"><button>上榜那个月</button><button>{then}</button></div>'
            f'<div class="dots" id="dots" role="img" aria-label="{s["total"]} 件里，{then} {"，".join(f"{c} 件{k[1]}" for k, c in zip(kinds, n) if c)}">' + "".join(f'<i class="s-{x}" style="--k:{i}"></i>' for i, x in enumerate(order)) + "</div>"
            '<div class="key">' + "".join(f'<span><i style="background:{k[2]}"></i>{k[1]} <b>{c}</b></span>' for k, c in zip(kinds, n) if c) + "</div>"
            f'<p class="src">美国 TikTok Shop 收入前 {s["total"]} 名，{a}的日均收入，对 {b}。这是热榜货的一般下场，不是说你这个品。底数里有黑五，会放大跌幅，也只是这一批。{esc(s.get("also", ""))}第三方估算，{door(s["url"], "旧榜存档")}，用 survive.py 能重算：{s["seen"]} 件还在榜上{moved}；其余掉出了品类前 50，按第 50 名的收入当上限算。</p></div>')
    cs = [series(x, base) for x in p.get("series", ())]
    right = "".join(f"<div>{figure(c, 460)}{versus(c, 460, 330)}</div>" for c in cs[:1])
    if right:
        y = yoy_text(cs[0]["points"])
        right = f'<div><h3 style="margin:0 0 6px;font-size:18px">{esc(p.get("hot_say") or "你要卖的这个" + ("：" + y if y else ""))}</h3>{right}<p class="src">搜的人多，说明这类货有人要，不等于某一家的链接不会凉。</p></div>'
    return f'<div class="duo" style="margin:0;gap:36px">{left}{right or "<p>这个货的搜索热度没查，不知道货到时还热不热。</p>"}</div>'


def page(p, base="."):
    thin(p)
    call, why = judge(p, base)
    cpa, o, m = (p.get("cpa") or {}).get("value"), p["offers"][p["main"]], p.get("market_name", "美国")
    r, w, total = calc(o, peer(o, p)), p["order"], sum(b["usd"] for b in p["budget"])
    land, fs, paid = arrive(w)[0], files(p), o["media"] != "creator"
    curves = [[v for _, v in series(x, base)["points"]] for x in p.get("series", ())]
    k, idle = p["kit"]["creator"], call == "别做"
    batch_ = ("§lot", "整批全卖光，扣完货、寄样和拍摄" + ("、广告" if any(b.get("ad") for b in p["budget"]) else ""))
    risk = ("§worst", "一件没卖出，最多亏这么多")
    top = hero("开投作战室", f"{m}，{p['checked_on']} 查证", p["answer"], p["lead"] + ("§why" if why else ""),
               [risk, batch_, (cn(day(k["by"])), f"达人没卖满 {k['gate']} 份，就停"), ("§land", f"货到{m}，§from下单")] if k.get("count") and not paid else
               [("§cap", f"{o['name']}：" + (f"每单广告费到这就保本，想留 {money(o['target_profit'])} 就压到 §aim" if paid else "每单落袋")), risk, batch_, ("§land", f"货到{m}，§from下单")], curves, p["title"], (call, CALLS[call]))
    old = ""
    if p.get("asked", p["main"]) != p["main"]:
        q = p["offers"][p["asked"]]
        name, tone, bad = fit(q, peer(q, p), who(p))
        old = f'<span class="badge {tone}">你问的「{esc(q["name"])}」：{name}</span> '
    top = re.sub(r'<span class="badge (\w+)">[^<]*</span>', lambda x: old + f'<span class="badge {x[1]}" id="h-call">' + (f"换成「{esc(o['name'])}」：" if old else "") + f"<span>{call}</span></span>", top, count=1)
    rows, fixed = batch(p)
    whole = lot(rows, p["offers"], fixed)["net"] if rows else 0
    for k, v in {"§lot": f'<i id="h-lot">{"赚" if whole > 0 else "亏"} {money(abs(whole))}</i>', "§worst": f'<i id="h-worst">${worst(p):,.0f}</i>', "§cap": f'<i id="h-cap">{money(r["left"])}</i>', "§aim": f'<i id="h-aim">{money(r["aim"])}</i>', "§land": f'<i id="h-land">{cn(land)}</i>', "§from": f'<i id="h-from">{cn(day(w["date"]))}</i>',
                 "§why": f'<br><span id="h-why" style="display:block;margin-top:12px;font-size:.92em;color:#dbe6fa"><b>为什么{"只是" if call == "小步试" else "是"}「{call}」</b>（一共三档：放手做、小步试、别做）：{esc("；".join(why))}。</span>'}.items():
        top = top.replace(k, v)
    big = max(b["usd"] for b in p["budget"])
    bud = '<div class="bud">' + "".join(f'<div{" class=ad" if b.get("ad") else ""}><span>{esc(b["name"])}</span><b>${b["usd"]:,.0f}</b><u><i style="width:{b["usd"] / big:.0%}"></i></u></div>' for b in p["budget"]) + "</div>"
    x = samples(p)
    if x:
        k = p["kit"]["creator"]
        bud += f'<p class="src" style="margin-top:14px;font-size:14px">送 {k["count"]} 份样，货加运费 ${x["cost"]:,.0f}。达人带货卖满 <b id="smp">{x["need"]} 份</b>，寄样这笔钱才回来，关口定在 {k["gate"]} 份。<b id="smpno" class="no"></b><b>过关只说明有人买，不等于整批回本。</b></p>'
    if idle:
        bud = f'<p class="shop">结论是「别做」，这笔钱先别动。真照这份预算花，一件没卖出要亏 {money(worst(p))}。</p>'
    bud += '<p class="src" id="lot" style="margin-top:14px;font-size:14px"></p>'
    ask = (f'<p class="shop"><b>先确认：你有没有能在{m}卖货的 TikTok 店？</b>没有的话，{esc(p["no_shop"])} {door(SHOP, "开店要求")}</p>' if p.get("no_shop") and not idle else "")
    lack = gaps(p)
    if lack and (not idle or NOTHING in why):
        ask += f'<div class="shop"><b>{"想翻案，先看" if idle else "下单前，自己花几分钟看"} {len(lack)} 样，这次没看到：</b><ol style="margin:4px 0 0;padding-left:20px">' + "".join(f"<li>{x}</li>" for x in lack) + "</ol></div>"
    med = f'<p class="shop"><b>先哪儿都别打。</b>要翻案，得先解决：{esc("；".join(why) or "封面说的那一条")}。</p>' if idle else '<ol class="order">' + "".join(f'<li><b>{esc(m["name"])}：{esc(m["do"])}</b>{esc(m["why"])}</li>' for m in p["media"]) + "</ol>"
    steps = [(day(c["date"]), day(c["end"]) if c.get("end") else None, c["name"], c["do"], passed(p, c), "") for c in p["calendar"]] + [(day(c["from"]), day(c["to"]), c["why"], "下单和补货都躲开这段", None, "shut") for c in w.get("closed", ())]
    line = '<ul class="line">' + "".join(f'<li class="{k}"><time>{cn(a)}{f"<br>到 {cn(b)}" if b else ""}</time><div><b>{esc(n)}</b><small>{esc(t)}</small>{f"<small><b>过关条件：</b>{esc(g)}</small>" if g else ""}</div></li>' for a, b, n, t, g, k in sorted(steps, key=lambda x: x[0])) + "</ul>"
    when = f'<div class="when"><label>我打算 <input type="date" id="order" value="{w["date"]}"> 下单</label><p id="when" aria-live="polite"></p><span class="meta">{f"最晚 {cn(latest(w))}下单。" if latest(w) else ""}生产 {w["make_days"]} 天、交货代 {HANDOFF} 天内、运到{m} {w["ship_days"]} 天，都是假设</span></div>'
    if idle:
        line = '<p class="shop">结论是「别做」，日历先不排。</p>'
        when = ""
    kit = "".join(f'<article><h3>{esc(t)}<small>{esc(s)}</small></h3><pre tabindex="0">{esc(v or x)}</pre><div class="row">' + (f'<button class="btn" data-a="copy" data-f="{i}">复制</button>' if not n.endswith(".ics") and n != "预算.csv" else "") + f'<button class="btn{"" if n.endswith(".ics") or n == "预算.csv" else " lite"}" data-a="save" data-f="{i}">下载</button></div></article>' for i, (n, t, s, x, v) in enumerate(fs if idle else fs[:-1]))
    last = len(fs) - 1
    kit += "<article><h3>别的文件这次不给<small>结论是「别做」，邀约、广告、落地页拿了也不该发</small></h3></article>" if idle else (f'<article class="wide"><div style="display:flex;flex-direction:column;gap:12px"><h3>{esc(fs[last][1])}<small>{esc(fs[last][2])}</small></h3><div><b>上线前逐条核对，做不到就删：</b><ul style="margin-top:8px">' + "".join(f"<li>{esc(x)}</li>" for x in p["kit"]["verify"])
            + f'</ul></div><div class="row"><button class="btn" data-a="save" data-f="{last}">下载网页</button><button class="btn lite" data-a="copy" data-f="{last}">复制代码</button></div></div><iframe id="page" data-f="{last}" title="落地页预览" sandbox></iframe></article>')
    facts = ('<div class="duo" style="margin:0;gap:36px"><div><h3 style="margin:0 0 10px;font-size:17px">查到的，都能点开</h3><ul>' + "".join(f'<li>{esc(f["text"])} <small class="seen">{esc(f["seen"])}</small> {door(f["url"])}</li>' for f in p["facts"]) + (f'<li>关税：{esc((p["duty"].get("hts") or "") + " " + p["duty"]["parts"])} {door(p["duty"]["url"])} {door(DUTY["url"], "12.5% 的公告")}</li>' if p.get("duty") else "") + (f'<li>{esc(p["cpa"]["what"])}：{money(cpa)} {door(p["cpa"]["url"]) if p["cpa"].get("url") else ""}</li>' if cpa else "")
             + '</ul></div><div><h3 style="margin:0 0 10px;font-size:17px">我的看法，可以不同意</h3><ul>' + "".join(f"<li>{esc(x)}</li>" for x in p["views"]) + "</ul></div></div>")
    k0 = p["kit"]["creator"]
    data = dict(lot=dict(zip(("rows", "fixed"), batch(p)), gate=p["kit"]["creator"].get("gate") if p["kit"]["creator"].get("count") else None, sent=p["kit"]["creator"].get("offer"), count=p["kit"]["creator"].get("count") or 0, post=p["kit"]["creator"].get("post") or 0), creator=dict({q: k0[q] for q in ("gate", "by", "bad")}, start=next(c["date"] for c in p["calendar"] if c.get("end") == k0["by"])) if k0.get("count") and not idle else None, rules=RULES, title=p["title"], main=p["main"], times=STOP_X, cpa=p.get("cpa"), offers=[{k: v for k, v in x.items() if k != "url"} for x in p["offers"]], order=dict(w, handoff=HANDOFF), market=m, call=call, ads=sum(b["usd"] for b in p["budget"] if b.get("ad")), pics=PIC,
                films=[dict(v, text=film_text(v)) for v in p["videos"]], files=[dict(name=n, text=x, copy=v if n == "广告文案.csv" else "") for n, _, _, x, v in fs])
    data["order"].setdefault("closed", [])
    out = read(os.path.join(HERE, "room.html"))
    for k, v in dict(TITLE=esc(p["title"]), STYLE=STYLE, HERO=top, HOT=hot(p, base), ASK=ask, MEDIA=med, TOTAL=f"${total:,.0f}", BUDGET=bud, WHEN=when, LINE=line, KIT=kit,
                     STOPS='<h3 style="font-size:17px;margin:22px 0 8px">还有这几条</h3><ul>' + "".join(f"<li>{esc(x)}</li>" for x in halts(p)) + "</ul>" if halts(p) else "",
                     RISKS="<ul>" + "".join(f'<li>{esc(x["text"])} {door(x["url"], "依据") if x.get("url") else ""}</li>' for x in p["risks"]) + "</ul>", WRONG="<ul>" + "".join(f"<li>{esc(x)}</li>" for x in p["wrong"]) + "</ul>", FACTS=facts,
                     FOOT="只用公开信息，销量是第三方估算。标「假设」的是假设，不是报价。没替你下单、投放或联系任何人。").items():
        out = out.replace(f"%%{k}%%", v)
    return out.replace("%%DATA%%", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if a else 1
    base = os.path.dirname(os.path.abspath(a[0]))
    try:
        p = json.loads(read(a[0]))
        e = check(p, base)
        if e:
            print("没有出作战室，先改这些：\n- " + "\n- ".join(e), file=sys.stderr)
            return 2
        html = page(p, base)
    except (ValueError, KeyError, TypeError) as x:
        print(f"没有出作战室，plan.json 缺了或写错了：{x!r}，读到这里停的：{traceback.extract_tb(x.__traceback__)[-1].line[:110]}。对照 examples/room.example.json", file=sys.stderr)
        return 2
    o = a[a.index("-o") + 1] if "-o" in a else os.path.join(base, "作战室.html")
    open(o, "w", encoding="utf-8").write(html)
    call, why = judge(p, base)
    m = p["offers"][p["main"]]
    cpa = peer(m, p)
    r, x = calc(m, cpa), samples(p)
    print(f"作战室：{os.path.abspath(o)}")
    if "--kit" in a:
        d = a[a.index("--kit") + 1]
        os.makedirs(d, exist_ok=True)
        for n, _, _, t, _ in files(p):
            open(os.path.join(d, n), "w", encoding="utf-8", newline="").write(t)
        print(f"开投包：{os.path.abspath(d)}，{len(files(p))} 个文件")
    print(f"结论：{call}" + (f"（{'；'.join(why)}）" if why else ""))
    if p.get("asked", p["main"]) != p["main"]:
        q = p["offers"][p["asked"]]
        print(f"用户问的「{q['name']}」：{'，'.join(t for t in fit(q, peer(q, p), who(p))[::2] if t)}")
    print(f"「{m['name']}」卖出才付佣金，每单落袋 {money(r['left'])}" if m["media"] == "creator" else f"「{m['name']}」每单广告前剩 {money(r['left'])}，想留 {money(m['target_profit'])} 就压到 {money(r['aim'])}" + (f"；{who(p)} {money(cpa)}，至少卖 {money(r['need'])} 才付得起" if cpa else ""))
    if m["media"] != "creator":
        print(f"后台 ROI 低于 {roi(m, r['left'])} 就是亏，目标填 {roi(m, r['aim'])} 以上")
        print(f"一条素材净亏到 {money(r['stop'])} 就停，{len(p['videos'])} 条都停，广告这边最多亏 {money(r['stop'] * len(p['videos']))}")
    rows, fixed = batch(p)
    if rows:
        t = lot(rows, p["offers"], fixed)
        print(f"这批货全卖光{'、广告花完' if any(b.get('ad') for b in p['budget']) else ''}：" + (f"赚 {money(t['net'])}，卖到 {t['units']} 份（{t['share']:.0%}）才回本" if t["net"] > 0 else f"还亏 {money(-t['net'])}" + ("" if call == "别做" else "，这一批买的是答案，不是利润")))
    if short(p) and short(p) > 0:
        print(f"达人卖到关口 {p['kit']['creator']['gate']} 份时，整批还差 {money(short(p))} 没收回来。别说成「回本」")
    v = m.get("rival") or {}
    if v.get("price"):
        print(f"买家会拿来比的「{v['name']}」卖 {money(v['price'])}（{v['spec']}），跟到这个价每单{'落袋' if m['media'] == 'creator' else '广告前剩'} {money(calc(dict(m, price=v['price']))['left'])}")
    if p.get("no_shop"):
        print(f"回复里先问一句：有没有能在当地卖货的 TikTok 店？没有的话，{p['no_shop']}")
    print(f"最坏全亏掉 ${worst(p):,.0f}（货没卖出" + ("、广告花光" if any(b.get("ad") for b in p["budget"]) else "") + f"）\n{p['order']['date']} 下单，货 {arrive(p['order'])[0]} 到，最晚 {latest(p['order'])} 下单" + (f"\n只算寄样那笔钱，要卖满 {x['need']} 份才回来" if x else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
