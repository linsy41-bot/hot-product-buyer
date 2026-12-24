#!/usr/bin/env python3
"""开投以后对账：把广告后台导出的表（或一行一条的「素材名 花费 单数」）读进来，逐条说停、留、加。

  python3 back.py 导出.csv plan.json [--offer 第几种卖法] [--remember]

--remember：用户说「记住」才加，把他自己的真实出单价存进当前目录的 profile.json，下次先用他自己的数。"""
import csv, datetime as dt, io, json, os, re, sys
sys.dont_write_bytecode = True

ENOUGH = 10  # 满 10 单，出单价才拿来代替同行中位数
GROW = 10  # 满几单才看得出好坏
NUM = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+"
# 怎么认表头和句子。只写在这里，room.py 会原样放进页面，两边用同一份。读错一列，「停」会变成「加钱」，所以认不准就不判
RULES = dict(
    plain=r"^[\s$(−-]*(?:[\d,]*\.)?\d[\d,]*\)?\s*$",
    name=[r"^(ad name|广告名称|素材|creative|video)", r"ad ?set|广告组", r"campaign|广告系列|计划", r"name|名称"], name_not=r"id$|编号|type|类型",
    spend=[r"^amount spent|已花费", r"spend|spent|花费|消耗|^(total )?cost *(\(.*)?$"], spend_not=r"\bper\b|每|单次|return|roas|roi|回报|rate|率|limit|cap\b|budget|上限|预算",
    order=[r"^(purchases?|购买|购买次数|购买数|成交|成交数|成交单数|订单|订单数|单数|orders?)$", r"^(website |网站)(purchases?|购买(次数)?)$", r"purchase|购买|成交|订单|orders|付款|complete payment|完成支付"], result=[r"results|成效|转化|conversions"],
    order_not=r"\bper\b|/|每|单次|value|价值|金额|amount|roas|roi|return|回报|rate|率|cost|cpa|成本|费用|revenue|收入|gmv|type|类型|indicator|指标|id$|编号|取消|退|未付|待付|未支付|待支付|发起|放弃|cancel|refund|unpaid|pending|initiat|abandon",
    kind=[r"(result|成效|conversion|转化).*(type|类型|indicator|指标)"], buy=r"purchase|购买|成交|订单|order|付款|complete.?payment",
    ad=[r"^(ad|creative|video|素材|广告|视频)[ _]?(id|编号)$"], goods=[r"^(sku|product|商品|产品)"], goods_not=r"id$|编号|type|类型|链接|url|price|价",
    date=[r"day|date|日期|reporting|天$"], money=[r"currency|币种|货币"], other=r"[¥￥€£]|人民币|(^|[^A-Z])(CNY|RMB|EUR|GBP|CAD|AUD|JPY|HKD|SGD|MXN|BRL)([^A-Z]|$)",
    total=r"^(totals?|合计|总计|汇总|小计|summary|all|全部)( *[:：].*)?$|^results from",
    spent=r"(?:花费|花|用|消耗)了?\s*\$?\s*(" + NUM + ")", sold="(" + NUM + r")\s*单", none=r"没(?:有)?出?单|一单(?:都|也)?没|零单|没成交",
    tail=r"^(.*?)[\s,，、:：$]+(" + NUM + r")\s*(?:美元|美金|刀|usd)?[\s,，、/]+(" + NUM + r")\s*单?\s*$", split=r",\s+|，|、|\t")


def money(x):
    return ("-" if x < 0 else "") + f"${abs(x):,.2f}"


def call(spend, n, left, aim, times=3, dry=0):
    """一条素材 → (停 / 继续 / 留着 / 加钱, 为什么)。left：每单广告前剩多少；aim：再扣掉想留的利润；dry：最后一次出单之后又花了多少。
    不管出没出过单，净亏（花掉的减赚回的）到停手线就停。老素材最近一直空烧，到线也停。"""
    if left <= 0:
        return "停", "卖一单就亏，先改价或谈成本"
    if aim <= 0:
        return "停", "每单想留的比能剩的还多，先把「每单想留」调低再看"
    stop, lost = aim * times, spend - n * left
    if lost >= stop - .005:  # 按分比，页面上看着到线了就是到线了
        return "停", f"净亏 {money(lost)}，过了停手线 {money(stop)}" + ("" if n else "，一单没出")
    if dry >= stop - .005:
        return "停", f"最近花了 {money(dry)} 一单没出，过了停手线 {money(stop)}，别把之前赚的贴进去"
    if not n:
        return "继续", f"还没出单，再花 {money(stop - lost)} 还没有就停"
    cpa = spend / n
    if cpa <= aim:
        return ("加钱", f"一单花 {money(cpa)}，低于目标 {money(aim)}，一次加两成，看两天再加") if n >= GROW else ("继续", f"一单花 {money(cpa)}，达标，但才 {n} 单，满 {GROW} 单再加钱")
    if cpa <= left:
        return "留着", f"一单花 {money(cpa)}，没亏，但留不够你要的利润，先别加钱"
    return "继续", f"一单花 {money(cpa)}，超过保本的 {money(left)}，再花 {money(stop - lost)} 没新单就停"


def settle(says, gain, line):
    """整场净亏过了线，就一起停。不能一边说全停，一边叫其中一条加钱。"""
    if line <= 0 or -gain < line - .005:
        return says
    return [(a, why) if a == "停" else ("停", f"整场净亏过了 {money(line)}，先一起停" + ("。单看它是达标的，要重开先开它" if a == "加钱" or "达标" in why else "")) for a, why in says]


def amount(s):
    m = re.search(NUM, str(s))
    return float(m.group().replace(",", "")) * (-1 if re.match(r"\s*[(−-]", str(s)) else 1) if m else 0.


def has(pattern, s):
    return bool(re.search(pattern, s, re.A))


def parse(raw):
    """→ dict(items, warn, note, goods)。认得 Meta、TikTok、Google 后台导出的中英文表头；没有表头就按「名字 花费 单数」或一句话读。
    有 warn 就一条也不判。"""
    raw, R = raw.lstrip("\ufeff"), RULES
    out = dict(items=[], warn="", note="", goods=[])
    if has(R["other"], raw):
        return dict(out, warn="里面有不是美元的钱，先换算成美元再贴")
    sep = "\t" if "\t" in raw.split("\n")[0] else ","
    rows, got, same = [r for r in csv.reader(io.StringIO(raw), delimiter=sep) if any(c.strip() for c in r)], [], True
    plain = lambda r, i: len(r) > i and has(R["plain"], r[i])

    def pick(head, pats, bad=None):
        return next((i for p in pats for i, h in enumerate(head) if has(p, h.strip().lower()) and not (bad and has(bad, h.strip().lower()))), None)
    top = next((k for k, h in enumerate(rows[:8]) if len(h) > 1 and pick(h, R["spend"], R["spend_not"]) is not None and any(plain(r, pick(h, R["spend"], R["spend_not"])) for r in rows[k + 1:])), None)
    if top is not None:
        h = rows[top]
        a, b, c = pick(h, R["name"], R["name_not"]), pick(h, R["spend"], R["spend_not"]), pick(h, R["order"], R["order_not"])
        d, g, t, y = pick(h, R["ad"]), pick(h, R["goods"], R["goods_not"]), pick(h, R["kind"]), pick(h, R["date"])
        sure = c is not None
        c = c if sure else pick(h, R["result"], R["order_not"])
        twin = next(([i for i, x in enumerate(h) if has(q, x.strip().lower()) and not has(R["order_not"], x.strip().lower())] for q in R["order"] if has(q, h[c].strip().lower())), []) if sure else []
        if c is None:
            return dict(out, warn="表里没有「购买」这一列。在广告后台加上「购买」，再导出一次")
        cell = lambda r, i: r[i].strip() if i is not None and len(r) > i else ""
        rest = [r for r in rows[top + 1:] if sum(bool(x.strip()) for x in r) > 1 and (a is None or (cell(r, a) and not has(R["total"], cell(r, a).lower())))]
        for r in rest:
            if len(r) <= max(b, c):
                return dict(out, warn=f"「{(cell(r, a) or cell(r, 0))[:30]}」这行少了几格，花费和单数对不上。补齐再贴")
            if amount(r[c]) and not re.search(NUM, r[b]):
                return dict(out, warn=f"「{(cell(r, a) or cell(r, 0))[:30]}」有单数，花费却是空的。补上花费再贴")
            if any(amount(cell(r, i)) != amount(r[c]) for i in twin):
                return dict(out, warn="、".join(f"「{h[i].strip()}」" for i in twin) + "都像单数，数还不一样。只留真正付了钱的那一列再贴")
        if not sure:
            odd = [x for x in (cell(r, t) for r in rest if amount(r[c])) if not has(R["buy"], x.lower())]
            if t is None or odd:
                return dict(out, warn=f"「{h[c].strip()}」" + (f"里是「{odd[0]}」，" if odd and odd[0] else "") + "不一定是购买。确定是购买，就把这个表头改成「购买」再贴；不确定，就在广告后台加上「购买」再导出")
        for r in rest:
            if cell(r, g) and cell(r, g) not in out["goods"]:
                out["goods"].append(cell(r, g))
        got = [(r[a] if a is not None else f"第 {i} 行", amount(r[b]), amount(r[c]), cell(r, d), cell(r, y)[:10].replace("/", "-")) for i, r in enumerate(rest, 1)]
        same = d is None and y is None
    elif len(rows) > 1 and len(rows[0]) > 2 and not any(plain(rows[0], i) for i in range(len(rows[0]))) and any(sum(plain(r, i) for i in range(len(r))) > 1 for r in rows[1:]):
        return dict(out, warn="没认出「花费」那一列。把表头改成「素材、花费、购买」再贴")
    else:
        for x in filter(None, (x.strip() for x in raw.splitlines())):
            cs = next((v for v in (re.split(R["split"], x), x.split(",")) if len(v) == 3 and plain(v, 1) and plain(v, 2)), None)
            m, k, z, e = re.search(R["spent"], x, re.A), re.search(R["sold"], x, re.A), has(R["none"], x), re.search(R["tail"], x.lower(), re.A)
            if cs:
                got.append((cs[0], amount(cs[1]), amount(cs[2]), "", ""))
            elif m and (z or k):
                got.append((x[:m.start()], amount(m.group(1)), 0 if z else amount(k.group(1)), "", ""))
            elif e:
                got.append((x[:e.end(1)], amount(e.group(2)), amount(e.group(3)), "", ""))
            elif re.search(r"\d", x):
                return dict(out, warn=f"这行没看懂：「{x[:30]}」。写成「素材名 花费 单数」，没出单写 0")
    seen = {}
    for n, s, k, i, y in got:
        n = n.strip(" \t,，、:：$")
        if not n or has(R["total"], n.lower()):
            continue
        if (i or n) in seen and same:
            out["note"] = "有同名的，合在一起算了。要是不同的广告，导出时带上「广告 ID」"
        x = seen.setdefault(i or n, dict(name=n, id=i, days=[]))
        x["days"].append((y, s, k))
    for x in seen.values():
        k, sold = sum(v[2] for v in x["days"]), [v[0] for v in x["days"] if v[2] > 0]
        dated = all(re.match(r"\d{4}-\d\d-\d\d$", v[0], re.A) for v in x["days"])
        out["items"].append(dict(name=x["name"] + (f" #{x['id'][-4:]}" if x["id"] and sum(y["name"] == x["name"] for y in seen.values()) > 1 else ""), spend=round(sum(v[1] for v in x["days"]), 2), orders=int(k + 1e-6),
                                 dry=round(sum(v[1] for v in x["days"] if v[0] > max(sold)), 2) if sold and dated else 0))
    return out


def total(items, left):
    s, n = sum(x["spend"] for x in items), sum(x["orders"] for x in items)
    return dict(spend=s, orders=n, cpa=s / n if n else None, gain=n * left - s)


def pickoffer(offers, main, goods, want=None):
    """这张表按哪种卖法算 → (第几个, 为什么不能算)。表里写了商品名，就认表里的。"""
    paid = [i for i, o in enumerate(offers) if o["media"] != "creator"]
    if len(goods) > 1:
        return None, f"表里有 {len(goods)} 种商品，每种利润不一样，一次只贴一种"
    hit = [i for i in paid if goods and goods[0].strip() == offers[i]["name"]]
    if hit or want in paid:
        return (hit or [want])[0], ""
    if goods and paid:
        return None, f"表里的商品是「{goods[0].strip()}」，和计划里的名字对不上，不能猜是哪种。加 --offer 说清楚：" + "，".join(f"{i} 是「{offers[i]['name']}」" for i in paid)
    return (main if main in paid else paid[0], "") if paid else (None, "这份计划没有自己投广告的卖法")


def gate(k, sold, asked, bad, today):
    """达人带货那条路怎么收手 → (停/继续/先问人/过关, 为什么)。asked 是收到货满几天、真问到的买家，bad 是里面抱怨的。"""
    b, d = k["bad"], dt.date.fromisoformat
    pct, by = f"{b['limit'] * 100:g}%", f"{d(k['by']).month} 月 {d(k['by']).day} 日"
    if bad > asked:
        return "", f"{b['what']}的有 {bad} 个，比问到的 {asked} 个还多，填反了"
    if bad and bad >= b["limit"] * max(asked, b["min"]) - 1e-9:
        return "停", f"问到 {asked} 个，{bad} 个{b['what']}，" + (f"到了 {pct}" if asked >= b["min"] else f"就算问满 {b['min']} 个、剩下的都没事，也到了 {pct}") + "。停卖，先换货"
    if sold >= k["gate"]:
        if asked >= b["min"]:
            return "过关", f"卖了 {sold} 份，{b['what']}的不到 {pct}。这只说明有人买，补货前按真报价重算一遍"
        return "先问人", f"卖够 {k['gate']} 份了，可收到货满 {b['days']} 天的买家才问到 {asked} 个，还差 {b['min'] - asked} 个。先别补货，也别投广告"
    if d(today) > d(k["by"]):
        return "停", f"过了 {by}，只卖了 {sold} 份，不到 {k['gate']} 份。不补货，也不开广告"
    if d(today) < d(k["start"]):
        return "继续", f"达人还没开始发。{by}前要卖满 {k['gate']} 份"
    gone, whole = (d(today) - d(k["start"])).days + 1, (d(k["by"]) - d(k["start"])).days + 1
    return "继续", f"还差 {k['gate'] - sold} 份，还有 {whole - gone} 天。照现在的速度，到那天大约 {sold * whole // gone} 份"


def main():
    from room import calc, day, read
    a = [x for x in sys.argv[1:] if x != "--remember"]
    if a[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if "--creator" in a:
        try:
            i = a.index("--creator")
            sold, asked, bad = (int(x) for x in a[i + 1:i + 4])
            today = a[a.index("--date") + 1] if "--date" in a else str(dt.date.today())
            p = json.loads(read(a[0]))
            k = p["kit"]["creator"]
            say, why = gate(dict(k, start=next(c["date"] for c in p["calendar"] if c.get("end") == k["by"])), sold, asked, bad, str(day(today)))
        except (ValueError, KeyError, StopIteration, OSError) as x:
            print(f"没法对：{x!r}。写成 back.py plan.json --creator 卖了几份 问到几个买家 几个抱怨；计划里要有 kit.creator 的 gate、by、bad", file=sys.stderr)
            return 2
        print(f"**{say}**｜{why}" if say else why)
        return 0 if say else 2
    want = a.pop(a.index("--offer") + 1) if "--offer" in a[:-1] else None
    if want is not None and not want.isdigit():
        print(f"--offer 后面写数字，从 0 数，现在是「{want}」", file=sys.stderr)
        return 2
    want = int(want) if want is not None else None
    a = [x for x in a if x != "--offer"]
    if len(a) < 2:
        print(__doc__)
        return 1
    p = json.loads(read(a[1]))
    with open(a[0], encoding="utf-8-sig") as f:
        q = parse(f.read())
    i, no = pickoffer(p["offers"], p["main"], q["goods"], want)
    if q["warn"] or no or not q["items"]:
        print(q["warn"] or no or "没读到「素材、花费、单数」三列", file=sys.stderr)
        return 2
    o, items = p["offers"][i], q["items"]
    r, ads = calc(o), sum(b["usd"] for b in p["budget"] if b.get("ad"))
    t = total(items, r["left"])
    line = r["stop"] * len(p["videos"])
    says = settle([call(x["spend"], x["orders"], r["left"], r["aim"], dry=x["dry"]) for x in items], t["gain"], line)
    print(f"按「{o['name']}」（{o['place']}）算：保本 {money(r['left'])}，目标 {money(r['aim'])}。换一种卖法，加 --offer 第几个（从 0 数）\n" + "\n".join("- {}｜花 {}｜{} 单｜**{}**｜{}".format(x["name"], money(x["spend"]), x["orders"], *say) for x, say in zip(items, says)))
    print(f"一共花 {money(t['spend'])}，出 {t['orders']} 单，扣完货和广告{'赚' if t['gain'] >= 0 else '亏'} {money(abs(t['gain']))}（退款按 {o['refund_rate']:.0%} 估的；样品、拍摄、备货没算）")
    if line > 0 and -t["gain"] >= line - .005:
        print(f"整场净亏过了 {money(line)}，全部先停")
    if ads and t["spend"] >= ads:
        print(f"广告预算 ${ads:,.0f} 已经花完，再加钱就是动备用金")
    if q["note"]:
        print(q["note"])
    if o["media"] == "tiktok":
        print("TikTok 的 GMV Max 会把自然单、达人单也算成广告带来的。先减掉不投广告时的单数，不然会错把素材留下")
    if t["orders"] < ENOUGH:
        print(f"才 {t['orders']} 单，满 {ENOUGH} 单再拿你自己的出单价代替同行中位数")
    elif "--remember" in sys.argv:
        f = "profile.json"
        d = json.loads(read(f)) if os.path.exists(f) else {"currency": "USD"}
        d["cpa"] = dict(value=round(t["cpa"], 2), own=True, orders=t["orders"], media=o["media"], what=f"{o['name']}，连试死的素材一起算", date=str(dt.date.today()))
        with open(f, "w", encoding="utf-8") as g:
            json.dump(d, g, ensure_ascii=False, indent=1)
        print(f"记住了：你自己的出单价 {money(t['cpa'])}，存在 {os.path.abspath(f)}")
    else:
        print(f"你自己的出单价 {money(t['cpa'])}。要不要记住，下次先用它？（用户说记住，就加 --remember 再跑一次）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
