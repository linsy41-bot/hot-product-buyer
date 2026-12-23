#!/usr/bin/env python3
"""爆品周报：取公开榜单 → 整理成草稿 → 你（AI）补判断 → 校验并出报告。只用标准库。

  python3 radar.py collect 目录                      # 联网，只取公开提供下载或允许读取的榜单，每天每份一次
  python3 radar.py trend   目录                      # 美国 21 个品类，近 7 天哪些在涨、哪些在退
  python3 radar.py find    目录 wig,nail             # 某类货在各榜里的位置
  python3 radar.py draft   目录 --date 2026-12-22 [--prev 上次的report.json]
  python3 radar.py render  目录/report.json -o report.html
  python3 radar.py page    研究.md -o 研究.html        # 把写好的研究稿转成手机能看的网页

浏览器打开 AdMapix 三个公开页后，把页面文字存成 目录/today.txt、week.txt、up.txt（没有就跳过）。
退出码：0 正常；2 有错，没有产出；3 没联上网。
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
import re
import statistics
import sys
import urllib.request

from card import HYPE, size
from view import donut, door_html, door_icons, door_text, doors, esc, figure, halves, hero, icon, series, shell, short, yoy, yoy_text

UA = "hot-product-buyer/0.6 (personal product research)"
TOK = "https://tokconnect.com/data/"
DEV = "https://deviantly.ai/trending/"
ADM = "https://www.admapix.com/tiktok-shop/"
MARKETS = {"MX": "墨西哥", "BR": "巴西", "ID": "印尼", "TH": "泰国", "VN": "越南", "PH": "菲律宾", "MY": "马来西亚"}
SLUG = {"MX": "mexico", "BR": "brazil", "ID": "indonesia", "TH": "thailand", "VN": "vietnam", "PH": "philippines", "MY": "malaysia"}
FILES = {"rising.csv": TOK + "shop-rank/rising-products.csv", "new.csv": TOK + "shop-rank/new-products.csv",
         "us.csv": TOK + "shop-best-markets/US.csv", "dev30.json": DEV + "products.json"}
CATS = {"beauty": "美妆个护", "womens-clothing": "女装内衣", "sports-outdoor": "运动户外", "electronics": "手机数码", "toys": "玩具", "mens-clothing": "男装", "fashion-accessories": "配饰假发",
        "home": "家居日用", "furniture": "家具", "health": "保健", "pet-supplies": "宠物", "food-drinks": "食品饮料", "household-appliances": "家电", "shoes": "鞋", "home-textiles": "家纺",
        "tools-hardware": "工具五金", "home-improvement": "家装", "automotive": "汽摩配件", "computers-office": "电脑办公", "kitchenware": "厨具", "luggage-bags": "箱包"}
SHARE = {"Beauty": "美妆个护", "Phones": "手机数码", "Sports": "运动户外", "Womenswear": "女装内衣", "Menswear": "男装", "Home Supplies": "家居日用", "Fashion Accessories": "配饰假发", "Health": "保健",
         "Pet": "宠物", "Food": "食品饮料", "Household": "家电", "Toys": "玩具", "Kitchenware": "厨具", "Tools": "工具五金", "Textiles": "家纺", "Furniture": "家具", "Luggage": "箱包",
         "Computers": "电脑办公", "Automotive": "汽摩配件", "Shoes": "鞋", "Collectibles": "收藏品"}
FILES.update({f"m_{k}.csv": f"{TOK}shop-best-markets/{k}.csv" for k in MARKETS})
FILES.update({f"c_{c}.csv": f"{TOK}shop-best-categories/US-{c}.csv" for c in CATS})
PRODUCT = ADM + "product/x-"  # 后面接商品 ID，会跳到单品页

SKIP = r"gift ?card|\bauction\b|\bbidding\b|\bbreaks?\b|suppy|hobby box|bowman|rate order|e-gift|live nails"
GREY = (r"growth|probiotic|gumm(y|ies)|supplement|softgel|magnesium|pain relief|butt lift|tummy|faja|shaper|shapewear|"
        r"slimming|whiten|purple mouthwash|acne|pheromone|collagen peptide|capsule")
SEASON = r"christmas|xmas|santa|advent|halloween|valentine|holiday haul|snow|ski\b"
BRANDS = ("medicube|melaxin|pacsun|michael kors|jet set travel|voyager extra-small|ashton extra-small|shark|ninja|kodak|crocs|jbl|north face|fear of god|"
          r"hismile|apple|ipad|iphone|airpods|samsung|galaxy|bissell|timberland|covergirl|\bkiss\b|jergens|nex playground|biodance|"
          "playstation|xbox|skil|fivefingers|donna karan|fashion nova|frida|laka|vt cosmetics|illiyoon|althea|ulike|granitestone|ghost energy|reese|life savers")
FOLLOW = ("能跟", "品牌货", "功效类", "看不准")
CALLS = ("先查它", "放着看", "别碰")
STOP = set("the and with for of to in a by on set kit new gift gifts black friday women womens men mens pack piece 2026 upgraded official "
           "extra small large mini light high waist adult adults kids size type model multi portable rechargeable cordless electric up".split())


def flags(name):
    n = name.lower()
    return [t for t, p in (("功效类", GREY), ("节日货", SEASON), ("大牌", BRANDS)) if re.search(p, n)]


def number(v):
    try:
        return float(str(v).replace(",", "").replace("$", ""))
    except ValueError:
        return None


def us_date(s):
    m = re.search(r"([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})", s or "")
    try:
        return dt.datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%b %d %Y").date().isoformat() if m else None
    except ValueError:
        return None


def slurp(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def board(raw):
    """AdMapix 榜单页的可见文字：名次、品名、店铺、价格、件数，格子之间可能是制表符或空行。"""
    m = re.search(r"Updated for ([A-Z][a-z]+ \d{1,2}, \d{4})", raw)
    cells = [x.strip() for x in re.split(r"[\t\n]", raw) if x.strip()]
    out, i = [], 0
    while i < len(cells):
        if cells[i] == str(len(out) + 1):
            j = next((k for k in range(i + 2, min(i + 8, len(cells))) if re.fullmatch(r"\+?[\d,]+ units", cells[k])), None)
            if j:
                mid = cells[i + 1:j]
                price = number(mid[-1]) if re.fullmatch(r"\$[\d,.]+|—", mid[-1]) else None
                out.append(dict(rank=len(out) + 1, raw=mid[0], shop=mid[1] if len(mid) > 2 else "", list_price=price,
                                units=int(cells[j].strip("+").split()[0].replace(",", ""))))
                i = j
        i += 1
    return us_date(m[1]) if m else None, out


def words(s):
    return [w for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in STOP]


def same(a, b):
    x, y = set(words(a)[:12]), set(words(b)[:12])
    return bool(x and y) and len(x & y) >= max(2, 0.6 * min(len(x), len(y)))


def collect(d):
    os.makedirs(d, exist_ok=True)
    today, bad = dt.date.today(), []
    for name, url in FILES.items():
        p = os.path.join(d, name)
        if os.path.exists(p) and dt.date.fromtimestamp(os.path.getmtime(p)) == today:
            continue
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25) as r:
                body = r.read()
            with open(p, "wb") as f:
                f.write(body)
        except OSError as x:
            bad.append(f"{name}：{x}")
    print(f"取到 {len(FILES) - len(bad)} / {len(FILES)} 份公开榜单，放在 {d}")
    if bad:
        print("没取到：\n- " + "\n- ".join(bad))
    print("\n接下来用浏览器打开这三页，把页面文字分别存进去（只读这三页，不翻页、不登录、不写抓取脚本）：")
    for f, u in (("today.txt", "best-sellers?period=daily"), ("week.txt", "best-sellers"), ("up.txt", "trending")):
        print(f"- {f}  {ADM}{u}")
    return 3 if len(bad) == len(FILES) else 0


def lookup(d):
    """品名 → 近 7 天、近 30 天的件数和涨跌，以及商品 ID。新品榜和上升榜自己没有 ID，要靠它补。"""
    out = {}
    for f in [f"c_{c}.csv" for c in CATS]:
        for r in rows(os.path.join(d, f)):
            x = out.setdefault(r["product"], dict(id=r["tiktok_url"].rsplit("/", 1)[-1]))
            x[r["window_days"]] = dict(units=number(r["units"]) or 0, growth=number(r["growth_pct"]))
    return out


def now(book, name, units30=None, launch=None, end=None):
    """最近一周还在不在卖。state：在掉 / 还在卖 / 没查到。"""
    x = book.get(name, {})
    w = x.get("7")
    if not w:
        return dict(id=x.get("id", ""), state="没查到", say="近 7 天没进品类前 50，要开单品页看；单品页打不开或没数据，就当没查成")
    g, days = w["growth"], 30
    if launch and end:
        days = min(30, max(7, (dt.date.fromisoformat(end) - dt.date.fromisoformat(launch)).days + 1))
    pace = w["units"] / 7 / (units30 / days) if units30 else None
    bad = (g is not None and g <= -50) or (pace is not None and pace < 0.5)
    return dict(id=x["id"], state="在掉" if bad else "还在卖",
                say=f"近 7 天约 {w['units']:,.0f} 件" + ("" if g is None else "，收入比前一周几乎归零" if g <= -99 else f"，收入比前一周 {g:+.0f}%") + ("，冲高已过" if bad else ""))


def moves(d):
    """每个品类前 50 名里几个在涨、中位涨跌：(天数, 中位, 在涨, 总数, 品类, 起, 止)。"""
    out = []
    for c in CATS:
        rs = rows(os.path.join(d, f"c_{c}.csv"))
        for n in ("7", "30"):
            g = [number(r["growth_pct"]) for r in rs if r["window_days"] == n and number(r["growth_pct"]) is not None]
            if g:
                end = next(r for r in rs if r["window_days"] == n)
                out.append((n, statistics.median(g), sum(x > 0 for x in g), len(g), c, end["window_start"], end["window_end"]))
    return out


def trend(d):
    out = moves(d)
    if not out:
        print("没有品类榜，先跑 collect", file=sys.stderr)
        return 2
    for n, t in (("7", "近 7 天，比前一个 7 天"), ("30", "近 30 天，比前一个 30 天")):
        part = sorted((x for x in out if x[0] == n), key=lambda x: -x[1])
        if part:
            print(f"\n**{t}**（{part[0][5]} 到 {part[0][6]}，每类只看前 50 名）\n\n| 品类 | 在涨 | 中位涨跌 |\n|---|---:|---:|")
            print("\n".join(f"| {CATS[c]}（{c}） | {up} / {m} | {med:+.1f}% |" for _, med, up, m, c, _, _ in part))
    print(f"\n共 {len({x[4] for x in out})} / {len(CATS)} 个品类。没取全，不要写「只有某几类在涨」。涨跌按收入算，中位是最中间两名的平均。品类在涨不等于里面每样货都在涨，用 find 往下查。")
    return 0


def find(d, terms):
    """在已取到的所有榜里找某类货，例如 wig,nail。按榜列出并汇总，不做结论。"""
    pat = r"(?<![a-z])(" + "|".join(re.escape(t.strip().lower()) for t in terms.split(",") if t.strip()) + r")(?:s|es)?(?![a-z])"
    total, junk = 0, []

    def real(items, key):
        junk.extend(x[key] for x in items if re.search(SKIP, x[key].lower()))
        return [x for x in items if not re.search(SKIP, x[key].lower())]

    def pick(r, *keys):
        return next((number(r[k]) for k in keys if number(r.get(k)) is not None), None)

    for f in sorted(os.listdir(d)):
        if f.endswith(".csv"):
            parts = {}
            for r in rows(os.path.join(d, f)):
                n = r.get("window_days") or ("7" if "units_7d" in r else "30")
                parts.setdefault(n, []).append(r)
            for n, rs in parts.items():
                hit = real([r for r in rs if re.search(pat, r["product"].lower())], "product")
                total += len(hit)
                if not hit:
                    print(f"{f}｜近 {n} 天｜{len(rs)} 个里命中 0 个")
                    continue
                money = lambda r: pick(r, "revenue_usd", "revenue_7d_usd", *(k for k in r if k.startswith("revenue_30d"))) or 0
                pc = next(k for k in rs[0] if k.startswith(("avg_price", "price")))
                grow = [g for g in (pick(r, "growth_pct", "growth_7d_pct", "growth_30d_pct") for r in hit) if g is not None]
                ps = sorted(pick(r, pc) or 0 for r in hit)
                print(f"\n{f}｜近 {n} 天（{rs[0]['window_start']} 到 {rs[0]['window_end']}）｜{len(rs)} 个里命中 {len(hit)} 个，占这张榜收入 {sum(map(money, hit)) / (sum(map(money, rs)) or 1):.0%}，"
                      f"均价中位 {pc[-3:].upper()} {ps[len(ps) // 2]:,.0f}" + (f"，比上一段涨 {sum(g > 0 for g in grow)} 个、跌 {sum(g < 0 for g in grow)} 个" if grow else ""))
                for r in hit[:12]:
                    g = pick(r, "growth_pct", "growth_7d_pct", "growth_30d_pct")
                    print(f"- 第 {r['rank']} 名｜{r['product'][:62]}｜{pick(r, pc):,.0f}｜{pick(r, 'units', 'units_7d', 'units_30d') or 0:,.0f} 件" + (f"｜{g:+.0f}%" if g is not None else "")
                          + f"｜{r['creators'] or '?'} 个达人｜上架 {r['launch_date']}｜{r.get('tiktok_url', '')}")
                if len(hit) > 12:
                    print(f"- 另有 {len(hit) - 12} 个没列")
        elif f in ("today.txt", "week.txt", "up.txt"):
            day, items = read_board(d, f)
            hit = real([x for x in items if re.search(pat, x["raw"].lower())], "raw")
            total += len(hit)
            print(f"\n{f}（全站前 {len(items)}，数据到 {day}）命中 {len(hit)} 个")
            for x in hit:
                print(f"- 第 {x['rank']} 名｜{x['raw'][:62]}｜{x['units']:,} 件")
    if junk:
        print(f"\n竞拍、直播定制这类不算货，另有 {len(set(junk))} 个：" + "；".join(x[:50] for x in sorted(set(junk))[:4]))
    if not total:
        print("\n榜上没有。货可能太散，没长出大单品：换个叫法再查一次，再看 Google Trends 和广告库，不要直接说「不火」。")
    print(f"\n合计命中 {total} 次，同一商品会在几张榜里重复出现。没上榜只说明没进前几十名，不等于没人买。按整个英文词匹配（含复数），品名没写这个词的会漏。")
    return 0


def read_board(d, f):
    p = os.path.join(d, f)
    return board(slurp(p)) if os.path.exists(p) else (None, [])


def top(items, n=10):
    """去掉礼品卡、拍卖这类不是货的，再取前 n 个。"""
    real = [x for x in items if not re.search(SKIP, x["raw"].lower())]
    return real[:n], [x["raw"] for x in items[:n] if x not in real]


def build(d, date, prev=None):
    """从原始榜单文件算出整份草稿。draft 和 drift 都用它。"""
    gaps = []
    day_date, day = read_board(d, "today.txt")
    day_src = dict(name="AdMapix 今日榜", url=ADM + "best-sellers?period=daily", date=day_date)
    if not day:
        gaps.append("单日榜没读到")
    week_date, week = read_board(d, "week.txt")
    week_src = dict(name="AdMapix 近 7 天榜", url=ADM + "best-sellers", date=week_date)
    if not week:
        gaps.append("近 7 天榜没读到")
        p = os.path.join(d, "dev30.json")
        if os.path.exists(p):
            j = json.loads(slurp(p))
            week = [dict(rank=r["rank"], raw=r["name"], shop=r["shop_name"], list_price=None if r["price_flag"] else r["price_usd"], units=r["units"]) for r in j["rows"]]
            week_src = dict(name="Deviantly 近 30 天榜（代替 7 天榜）", url=DEV + "products", date=j["data_to"][:10])
    for s in (day_src, week_src):
        late = (date - dt.date.fromisoformat(s["date"])).days if s["date"] else None
        if late is not None and late > 2:
            gaps.append(f"{s['name']}停在 {s['date']}，晚了 {late} 天")
    is7 = "30 天" not in week_src["name"]
    us, rising, new = (rows(os.path.join(d, f)) for f in ("us.csv", "rising.csv", "new.csv"))
    book = lookup(d)
    if not book:
        gaps.append("品类榜没取到，看不出新品最近一周还在不在卖")
    old = {}
    if prev:
        old = {x["raw"]: x["rank"] for x in json.loads(slurp(prev)).get("week", [])}

    def dress(items):
        for x in items:
            hit = next((r for r in us if same(x["raw"], r["product"])), None)
            x.update(zh="", term="", follow="", note="", flags=flags(x["raw"]), price=number(hit["avg_price_usd"]) if hit else None,
                     url=hit["tiktok_url"] if hit else "")
        return items

    t10, t_out = top(day)
    w10, w_out = top(week)
    dress(t10), dress(w10)
    if day and week and is7:
        for x in t10:
            w = next((y for y in week if y["raw"] == x["raw"]), None)
            x["speed"] = round(x["units"] / (w["units"] / 7), 2) if w else None
            x["fresh"] = w is None
    for i, x in enumerate(w10, 1):
        x["place"] = i
        x["move"] = ("新上榜" if x["raw"] not in old else f"上次第 {old[x['raw']]}") if old else ""

    cand = []

    def add(name, cat, price, units, span, creators, launch, growth=None, extra=None, steady=None):
        if re.search(SKIP, name.lower()):
            return
        # 同一来源里名字不同就是不同的货，不合并；只有跨来源（今日榜对新品榜）才按相似合并
        c = next((x for x in cand if x["raw"] == name or (extra and same(x["raw"], name))), None)
        if not c:
            c = dict(raw=name, category=cat, price=price, units=units, span=span, creators=creators, launch=launch, signals=[], flags=flags(name))
            cand.append(c)
        age = (date - dt.date.fromisoformat(launch)).days if launch else None
        sig = [x for x in (extra, steady) if x]
        if growth and growth >= 50:
            sig.append(f"周收入比上周 +{growth:.0f}%")
        if age is not None and age <= 60 and span == "30 天" and units >= 3000:
            sig.append(f"上架 {age} 天，已卖约 {units:,.0f} 件")
        if creators and creators >= 100:
            sig.append(f"{creators:.0f} 个达人在带")
        c["signals"] += [s for s in sig if s not in c["signals"]]

    for r in rising:
        add(r["product"], r["category"], number(r["price_usd"]), number(r["units_7d"]) or 0, "7 天", number(r["creators"]), r["launch_date"], number(r["growth_7d_pct"]))
    for r in new:
        add(r["product"], r["category"], number(r["price_usd"]), number(r["units_30d"]) or 0, "30 天", number(r["creators"]), r["launch_date"])
    for r in us:
        w = book.get(r["product"], {}).get("7")
        if w and w["growth"] is not None and w["growth"] >= 20:
            add(r["product"], r["category"], number(r["avg_price_usd"]), number(r["units_30d"]) or 0, "30 天", number(r["creators"]), r["launch_date"],
                steady=f"月榜前 50 的老货，近 7 天收入还涨 {w['growth']:.0f}%")
    if day and week and is7:
        for x in day:
            if not any(y["raw"] == x["raw"] for y in week):
                add(x["raw"], "", x["list_price"], x["units"], "1 天", None, "", extra="今日榜有、7 天榜没有，刚冲上来")
    ends = {r["product"]: r["window_end"] for r in new}
    for c in cand:
        c["now"] = now(book, c["raw"], c["units"] if c["span"] == "30 天" else None, c["launch"], ends.get(c["raw"]))
        c["page"] = PRODUCT + c["now"]["id"] if c["now"]["id"] else ""
        if c["now"]["state"] == "在掉":
            c["flags"].append("在掉")
        p = c["price"] or 0
        c["flags"] += [t for t, bad in (("客单太高", p > 150), ("客单太低", 0 < p < 10), ("靠一两个达人", c["creators"] is not None and c["creators"] < 5)) if bad]
    cand.sort(key=lambda c: (len(c["flags"]) > 0, -len(c["signals"]), -(c["price"] or 0) * c["units"]))

    stems, full = {}, {}
    for c in cand:
        if "大牌" in c["flags"]:
            continue
        for o in words(c["raw"])[:7]:
            w = re.sub(r"(ions?|ors?|ers?|ing|ive|s)$", "", o)
            if len(w) >= 3 and c["raw"] not in stems.setdefault(w, []):
                stems[w].append(c["raw"])
                full.setdefault(w, []).append(o)
    clusters = sorted(([w, v] for w, v in stems.items() if len(v) >= 3), key=lambda x: -len(x[1]))[:8]

    crowded = []
    for w, v in clusters:
        if w not in ("toy", "game", "set", "women", "men", "kid") and all(len(set(v) - set(c["raws"])) >= 2 for c in crowded):
            state = {c["raw"]: c["now"]["state"] for c in cand}
            crowded.append(dict(word=max(full[w], key=full[w].count), raws=v, falling=sum(state[n] == "在掉" for n in v), zh="", say=""))
    crowded = crowded[:4]

    cats = {}
    for r in us:
        cats[r["category"]] = cats.get(r["category"], 0) + (number(r["revenue_30d_usd"]) or 0)
    total = sum(cats.values()) or 1
    share = [dict(category=next((z for e, z in SHARE.items() if k.startswith(e)), k or "没标品类"), share=round(v / total * 100)) for k, v in sorted(cats.items(), key=lambda x: -x[1])[:5]]
    heat = sorted((dict(category=CATS[c], up=up, of=n, median=round(med, 1), start=a, end=b) for w, med, up, n, c, a, b in moves(d) if w == "7"), key=lambda x: (-x["up"] / x["of"], -x["median"]))
    abroad = []
    for k, zh in MARKETS.items():
        rs = [r for r in rows(os.path.join(d, f"m_{k}.csv")) if not re.search(SKIP, r["product"].lower())]
        if rs:
            m = {}
            col = next(c for c in rs[0] if c.startswith("revenue_30d"))
            for r in rs:
                m[r["category"]] = m.get(r["category"], 0) + (number(r[col]) or 0)
            abroad.append(dict(market=zh, hot=[c for c, _ in sorted(m.items(), key=lambda x: -x[1])[:3]], url=f"https://tokconnect.com/trends/products/best-sellers-{SLUG[k]}/",
                               date=rs[0]["window_end"], top=[dict(raw=r["product"], units=number(r["units_30d"]), growth=number(r["growth_30d_pct"])) for r in rs[:5]], note=""))
        else:
            gaps.append(f"{zh}榜没取到")
    rep = dict(date=date.isoformat(), headline="", categories_note="", today=t10, week=w10, today_source=day_src, week_source=week_src,
               removed=sorted(set(t_out + w_out)), us_category_share_30d=share, us_top_n=len(us), us_top_end=us[0]["window_end"] if us else "", category_heat=heat, crowded=crowded, picks=[], grey=[], abroad=abroad, actions=[], gaps=gaps,
               candidates=cand[:30] + [c for c in cand[30:] if any(c["raw"] in g["raws"] for g in crowded)], clusters=clusters)
    return rep, cand


def draft(d, date, prev):
    rep, cand = build(d, date, prev)
    t10, w10, crowded, gaps, day_src, week_src = (rep[k] for k in ("today", "week", "crowded", "gaps", "today_source", "week_source"))
    p = os.path.join(d, "report.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f"草稿：{p}\n今日榜 {len(t10)} 个（{day_src['name']}，{day_src['date']}），本周榜 {len(w10)} 个（{week_src['name']}，{week_src['date']}）")
    print(f"剔掉不是货的：{len(rep['removed'])} 个。候选 {len(cand)} 个，先看前 30。")
    print("同款扎堆（同一个词出现在 3 个以上候选里，要自己看是不是同一类货）：")
    for c in crowded:
        say = {x["raw"]: x["now"]["say"] for x in cand}
        print(f"- {c['word']}（{len(c['raws'])} 款，{c['falling']} 款在掉）：" + "；".join(f"{x[:45]}〔{say[x]}〕" for x in c["raws"][:6]))
    dying = [c for c in cand if c["now"]["state"] == "在掉"]
    if dying:
        print(f"冲高已过、不能当潜力品的 {len(dying)} 个：" + "；".join(c["raw"][:40] for c in dying[:6]))
    if gaps:
        print("缺口：" + "；".join(gaps))
    return 0


def drift(r, base):
    """出报告前拿原始榜单重算一遍。榜单里的数字和名次只能是脚本填的，改过就退回。"""
    if not any(os.path.exists(os.path.join(base, f)) for f in ("today.txt", "week.txt", "dev30.json")):
        return ["report.json 旁边没有原始榜单（today.txt、week.txt 或 dev30.json），核不了数，先跑 collect 和 draft"]
    b, e = build(base, dt.date.fromisoformat(r["date"]))[0], []
    row = ("raw", "rank", "units", "list_price", "price", "url", "speed", "fresh")
    for k, zh in (("today", "最近一天榜"), ("week", "近 7 天榜")):
        if [[x.get(f) for f in row] for x in r.get(k, [])] != [[x.get(f) for f in row] for x in b[k]]:
            e.append(f"{zh}和原始榜单对不上，重跑 draft，只填空，不改数字和名次")
    if [(c.get("word"), c.get("raws"), c.get("falling")) for c in r.get("crowded", [])] != [(c["word"], c["raws"], c["falling"]) for c in b["crowded"]]:
        e.append("同款扎堆的词、品名或在掉的款数和原始榜单对不上")
    if [(a.get("market"), a.get("hot"), a.get("date"), a.get("url")) for a in r.get("abroad", [])] != [(a["market"], a["hot"], a["date"], a["url"]) for a in b["abroad"]]:
        e.append("东南亚和拉美的榜单和原始数据对不上")
    for k, zh in (("today_source", "最近一天榜的来源"), ("week_source", "近 7 天榜的来源"), ("category_heat", "品类涨跌"), ("us_category_share_30d", "收入占比"), ("us_top_n", "收入占比的件数"), ("us_top_end", "收入占比的日期"), ("candidates", "候选")):
        if r.get(k) != b[k]:
            e.append(f"{zh}和原始数据对不上，重跑 draft")
    if any(g not in r.get("gaps", []) for g in b["gaps"]):
        e.append("gaps 里少了脚本写的缺口，不能删")
    return e


def check(r, base="."):
    e, today = [], dt.date.fromisoformat(r["date"])
    known = [c["raw"] for c in r.get("candidates", [])] + [n for _, v in r.get("clusters", []) for n in v] + [x["raw"] for k in ("today", "week") for x in r.get(k, [])]
    if not r.get("headline"):
        e.append("headline 要写：这周一句话")
    if not r.get("today") and not r.get("week"):
        e.append("今日榜和本周榜都没有，出不了报告")
    for k in ("today", "week"):
        for x in r.get(k, []):
            if not x.get("zh"):
                e.append(f"{k} 第 {x['rank']} 名缺中文名 zh")
            if x.get("follow") not in FOLLOW:
                e.append(f"{k} 第 {x['rank']} 名 follow 只能是 {FOLLOW}")
            if not TERM(x.get("term")):
                e.append(f"{k} 第 {x['rank']} 名缺 term：买家会搜的英文品名，2 到 4 个词，例如 knee massager，脚本靠它生成看视频、看广告的入口")
    for c in r.get("crowded", []):
        if not c.get("zh") or not c.get("say"):
            e.append(f"扎堆词 {c['word']} 要写 zh 和 say：是不是同一类货，选没选，为什么")
    if len(r.get("picks", [])) > 5:
        e.append("picks 最多 5 个")
    for i, p in enumerate(r.get("picks", []), 1):
        w = f"picks 第 {i} 个"
        for k in ("zh", "why", "doubt", "next"):
            if not p.get(k):
                e.append(f"{w}缺 {k}")
        if not TERM(p.get("term")):
            e.append(f"{w}缺 term：买家会搜的英文品名，2 到 4 个词")
        if p.get("landing") and not str(p["landing"]).startswith("http"):
            e.append(f"{w} landing 要写完整网址")
        for k, zh in (("daily", "每天件数"), ("search", "搜索热度")):
            if p.get(k):
                try:
                    series(dict(p[k], title=p[k].get("title") or zh, unit=p[k].get("unit") or ("件/天" if k == "daily" else "最高点为 100")), base, today)
                except (ValueError, AttributeError, TypeError) as x:
                    e.append(f"{w} {k}：{x}")
        if p.get("call") == "先查它" and not p.get("daily"):
            e.append(f"{w}写「先查它」，要有 daily：打开单品页，把每天的柱子估读成一串数")
        if p.get("follow") not in FOLLOW:
            e.append(f"{w} follow 只能是 {FOLLOW}")
        elif p["follow"] == "品牌货":
            e.append(f"{w}是品牌货，你卖不了，不能当潜力品，换一个")
        if p.get("call") not in CALLS:
            e.append(f"{w} call 只能是 {CALLS}")
        if not p.get("raws") or any(x not in known for x in p["raws"]):
            e.append(f"{w} raws 要照抄榜单里的原名，不能自己编")
        if not any(str(x.get("url", "")).startswith("http") and x.get("text") for x in p.get("evidence", [])):
            e.append(f"{w} evidence 至少要有一条带链接的")
        state = {c["raw"]: c.get("now", {}).get("state") for c in r.get("candidates", [])}
        falling = [x for x in p.get("raws") or [] if state.get(x) == "在掉"]
        if falling and (p.get("call") == "先查它" or (len(falling) == len(p["raws"]) and p.get("call") != "别碰")):
            e.append(f"{w}里有最近一周已经在掉的货（{falling[0][:30]}），冲高已过，不能推荐，换一个或写「别碰」")
        if p.get("call") == "先查它":
            urls = [str(x.get("url", "")) for x in p.get("evidence", [])]
            if len(urls) < 2 or not any("/tiktok-shop/product/" in u for u in urls):
                e.append(f"{w}写「先查它」，要有两条证据，其中一条是单品页（看过最近每天卖多少）")
    for i, g in enumerate(r.get("grey", []), 1):
        if not g.get("zh") or not g.get("note"):
            e.append(f"grey 第 {i} 个要有 zh 和 note")
    for a in r.get("abroad", []):
        if not a.get("note"):
            e.append(f"{a['market']}缺 note：一句话说最热的是什么货")
    if not r.get("actions"):
        e.append("actions 至少写一条：这周该做什么")

    def walk(x, where):
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in ("raw", "raws", "candidates", "clusters", "removed", "url", "shop", "top", "word", "term", "landing", "links", "daily", "search"):
                    walk(v, f"{where}.{k}")
        elif isinstance(x, list):
            for v in x:
                walk(v, where)
        elif isinstance(x, str):
            if size(x) > 90:
                e.append(f"{where} 太长（{size(x):.0f} 字，上限 90）：{x[:20]}…")
            if any(h in x for h in HYPE):
                e.append(f"{where} 有喊口号的词：{x[:20]}")
    walk(r, "report")
    return e


def TERM(t):
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9'&. -]{2,40}", str(t or "")))


def curves(p, base):
    """潜力品的曲线：每天件数（看图估读）和搜索热度。"""
    out = []
    for k, zh, unit in (("daily", "每天件数", "件/天"), ("search", "搜索热度，近五年", "最高点为 100")):
        if p.get(k):
            out.append(series(dict(dict(title=zh, unit=unit, approx=k == "daily"), **p[k]), base))
    return out


def more(p):
    """证据里已经给过的网址，不在「自己看」里再列一遍。"""
    seen = {x["url"] for x in p["evidence"]}
    return [d for d in doors(p["term"], p.get("landing", ""), "US", p.get("links", [])) if d[1] not in seen]


def recap(c):
    v = [(d, x) for d, x in c["points"] if x is not None]
    top = max(v, key=lambda t: t[1])
    a = "约 " if c["approx"] else ""
    return f"{c['title']}：最高 {top[0]:%m-%d} {a}{top[1]:,.0f}，最近 {v[-1][0]:%m-%d} {a}{v[-1][1]:,.0f}" if c["approx"] else f"{c['title']}：最高 {top[0]:%Y-%m} 的 {top[1]:,.0f}，最近 {v[-1][1]:,.0f}" + (f"。{yoy_text(c['points'])}" if yoy_text(c["points"]) else "")


def heat_line(r):
    h = r.get("category_heat") or []
    hot = [f"{x['category']} {x['up']}/{x['of']}" for x in h if x["up"] * 2 >= x["of"]]
    return (f"{len(h)} 个品类里，前 50 名至少一半在涨的有 {len(hot)} 个" + ("：" + "、".join(hot) if hot else "")) if h else ""


def usd(x):
    return f"约 ${x['price']:.0f}" if x.get("price") else (f"标价 ${x['list_price']:.0f}" if x.get("list_price") and x["list_price"] < 1000 else "价格不明")


def speed(x):
    if x.get("fresh"):
        return "刚冲上来"
    s = x.get("speed")
    return "" if s is None else ("在加速" if s >= 1.2 else "在减速" if s <= 0.8 else "平稳")


def gone(c):
    return f"（{c['falling']} 款已在掉）" if c.get("falling") else ""


def line(x, unit):
    return "，".join(t for t in (f"{x['units']:,} 件/{unit}", usd(x), speed(x), x.get("move", ""), x["follow"], x.get("note", "")) if t)


def text(r, base="."):
    o = [f"**爆品周报｜{r['date']}｜美国为主**", "", r["headline"], "", "**这周就做**"] + [f"{i}. {x}" for i, x in enumerate(r["actions"], 1)] + [""]
    if r.get("picks"):
        o.append("**潜力品**")
        for i, p in enumerate(r["picks"], 1):
            o.append(f"{i}. **{p['zh']}｜{p['call']}**。{p['why']}")
            o += [f"   - {recap(c)}（[原图]({c['url']})）" for c in curves(p, base)]
            o += [f"   - 疑点：{p['doubt']}", f"   - 下一步：{p['next']}", "   - 证据：" + "；".join(f"[{x['text']}]({x['url']})" for x in p["evidence"])]
            o.append("   - 自己看：" + door_text(more(p)))
        o.append("")
    for k, t, u in (("week", "近 7 天 Top 10", "周"), ("today", "最近一天 Top 10", "天")):
        if r.get(k):
            s = r[k + "_source"]
            u = "30 天" if "30 天" in s["name"] else u
            o.append(f"**{t if u != '30 天' else '近 30 天 Top 10'}**（美国 TikTok Shop，[{s['name']}]({s['url']})，数据到 {s['date']}）")
            o += [f"{i}. [{x['zh']}]({x.get('url') or doors(x['term'])[0][1]})：{line(x, u)}" for i, x in enumerate(r[k], 1)] + [""]
    if r.get("categories_note") or heat_line(r):
        o += ["**哪几类货在涨**"] + [x for x in (r.get("categories_note"), heat_line(r)) if x] + [""]
    if r.get("crowded"):
        o += ["**同款扎堆**（几家店同时在上的货）"] + [f"- {c['zh']}，{len(c['raws'])} 款{gone(c)}：{c['say']}" for c in r["crowded"]] + [""]
    if r.get("grey"):
        o += ["**功效类，单独看**"] + [f"- {g['zh']}：{g['note']}" for g in r["grey"]] + [""]
    if r.get("abroad"):
        o += ["**东南亚和拉美**（近 30 天）"] + [f"- [{a['market']}]({a['url']})：{a['note']}" for a in r["abroad"]] + [""]
    if r.get("gaps"):
        o += ["没拿到的：" + "；".join(r["gaps"])]
    o += ["件数都是第三方按公开销量估的，只适合比大小。"]
    return "\n".join(o)


MORE = """.pick{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:10px 40px;padding:28px 0;border-top:1px solid var(--line)}.pick:first-of-type{border:0;padding-top:4px}.pick:last-child{padding-bottom:4px}.pick h3{font-size:25px;line-height:1.25;letter-spacing:-.015em;margin:0 0 10px;display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center}
.pick dl{margin:16px 0 0;display:grid;grid-template-columns:auto 1fr;gap:8px 14px;font-size:15px}.pick dt{color:var(--mute);white-space:nowrap}.pick dd{margin:0}.pick>div>.src{margin-top:14px}.two{display:grid;grid-template-columns:1fr 1fr;gap:20px;align-content:start}.two>.fig:only-child{grid-column:1/-1;max-width:480px}
.key{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:13px;color:var(--mute);margin:-6px 0 8px}.key span{display:inline-flex;gap:5px;align-items:center}.key svg{width:14px;height:14px;color:var(--blue)}
.top{list-style:none;padding:0}.top li{display:grid;grid-template-columns:34px minmax(0,1fr) auto;gap:0 12px;padding:13px 0;margin:0;border-top:1px solid var(--line)}.top li:first-child{border:0}.top .rk{font-size:24px;font-weight:800;line-height:1.15;color:#b3bfd1;letter-spacing:-.04em;font-variant-numeric:tabular-nums}.top li:nth-child(-n+3) .rk{color:var(--blue)}
.top .nm{font-weight:650;line-height:1.4}.top .nm a{color:inherit;text-decoration:underline;text-decoration-color:#b9c9e8;text-underline-offset:4px;text-decoration-thickness:1.5px}.top .nm a:hover{color:var(--blue)}.top .qt{text-align:right;line-height:1.35;font-size:13px;color:var(--mute);white-space:nowrap}.top .qt b{display:block;font-size:18px;color:var(--ink);font-variant-numeric:tabular-nums;letter-spacing:-.01em}.top .br{grid-column:2/4;height:7px;border-radius:7px;background:var(--soft);margin:7px 0 8px}.top .br i{display:block;height:7px;border-radius:7px;background:linear-gradient(90deg,#2563eb,#6ba6ff)}
.top .ft{grid-column:2/4;display:flex;gap:10px;align-items:center;font-size:13.5px;color:var(--mute)}.top .ft p{flex:1;min-width:0;line-height:1.5}.top .pill{font-size:12px;padding:1px 9px;margin-right:5px}.ic{display:flex;gap:6px;flex:none}.ic a{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:#eaf0fd;color:#1d4fc4}.ic a:hover{background:var(--blue);color:#fff}.ic svg{width:15px;height:15px}
.list{list-style:none;padding:0}.list li{padding:12px 0;margin:0;border-top:1px solid var(--line)}.list li:first-child{border:0;padding-top:0}.list b{display:block;font-size:16px}.list span{color:var(--mute);font-size:14.5px}
.lands{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}.lands a{display:block;border-radius:14px;background:var(--soft);padding:16px 18px;color:var(--ink);font-size:14.5px;line-height:1.6;text-decoration:none}.lands a:hover{background:#eaf0fd}.lands b{display:block;font-size:17px}
@media(max-width:820px){.pick{grid-template-columns:1fr;gap:20px}}@media(max-width:560px){.two{grid-template-columns:1fr}.top li{grid-template-columns:28px minmax(0,1fr) auto;gap:0 8px}}"""


def page(r, base="."):
    h = esc
    sec = lambda t, b, say="", cls="": f'<section{f" class={cls}" if cls else ""}><h2>{t}</h2>{f"""<p class="say">{say}</p>""" if say else ""}{b}</section>'
    duo = lambda *x: "".join(x) if len([y for y in x if y]) < 2 else f'<div class="duo">{"".join(x)}</div>'

    def table(items):
        o, top = [], max(x["units"] for x in items)
        for i, x in enumerate(items, 1):
            nm = f'<a href="{h(x["url"])}">{h(x["zh"])}</a>' if x.get("url") else h(x["zh"])
            sp = speed(x)
            tags = "".join(f'<span class="pill{c}">{h(t)}</span>' for t, c in ((x["follow"], " go" if x["follow"] == "能跟" else ""), (sp, " no" if sp in ("在加速", "刚冲上来") else ""), (x.get("move", ""), "")) if t and t != "平稳")
            o.append(f'<li><span class="rk">{i}</span><div class="nm">{nm}</div><div class="qt"><b>{x["units"]:,}</b>{h(usd(x))}</div><div class="br"><i class="grow" style="width:{x["units"] / top * 100:.0f}%"></i></div>'
                     f'<div class="ft"><p>{tags}{h(x.get("note", ""))}</p>{door_icons(doors(x["term"]))}</div></li>')
        key = "".join(f"<span>{icon(t)}{t}</span>" for t in ("TikTok 视频", "Meta 广告", "搜索热度"))
        return f'<div class="key">{key}</div><ol class="top">{"".join(o)}</ol>'

    picks = [(p, curves(p, base)) for p in r.get("picks") or []]
    first = [p["zh"] for p, _ in picks if p["call"] == "先查它"]
    heat = r.get("category_heat") or []
    stats = []
    for p, c in picks:
        y = next((yoy(x["points"]) for x in c if not x["approx"] and yoy(x["points"])), None)
        if p["call"] == "先查它" and y and y[1]:
            stats.append((f"{(y[0] / y[1] - 1) * 100:+.0f}%", f"{p['zh']}的搜索，和去年同期比"))
            break
    for k, t in (("week", "30 天" if "30 天" in (r.get("week_source") or {}).get("name", "") else "7 天"), ("today", "一天")):
        if r.get(k):
            stats.append((f"{short(round(r[k][0]['units'], -3 if r[k][0]['units'] >= 10000 else 0))}件", f"{r[k][0]['zh']}，最近 {t}卖得最多"))
            break
    if heat:
        stats.append((f"{sum(x['up'] * 2 >= x['of'] for x in heat)}/{len(heat)}", "个品类里，至少一半商品在涨"))
    waves = [[v for _, v in x["points"]] for _, c in picks for x in c if not x["approx"]] or [[v for _, v in x["points"]] for _, c in picks for x in c] or [[x["units"] for x in r[k]] for k in ("week", "today") if r.get(k)]
    head = hero("爆品周报", f'{r["date"]}，美国为主', "先查" + "、".join(first) if first else "没有要先查的品", r["headline"], stats, waves, "这周的结论")

    b = [sec("这周就做", '<ol class="todo">' + "".join(f"<li>{h(x)}</li>" for x in r["actions"]) + "</ol>", cls="lift")]
    if picks:
        out = []
        for p, c in picks:
            k = {"先查它": "go", "放着看": "wait", "别碰": "no"}[p["call"]]
            ev = "，".join(f'<a href="{h(x["url"])}" rel="noopener noreferrer">{h(x["text"])}</a>' for x in p["evidence"] if str(x["url"]).startswith("http"))
            out.append(f'<div class="pick"><div><h3>{h(p["zh"])}<span class="pill {k}">{h(p["call"])}</span></h3><p>{h(p["why"])}</p><dl><dt>疑点</dt><dd>{h(p["doubt"])}</dd><dt>下一步</dt><dd>{h(p["next"])}</dd></dl>'
                       f'<p class="src">证据：{ev}</p>{door_html(more(p))}</div><div class="two">{"".join(figure(x, 300 if len(c) > 1 else 460) for x in c)}</div></div>')
        b.append(sec("潜力品", "".join(out)))
    x = f'<p class="say">{h(r["categories_note"])}</p>' if r.get("categories_note") else ""
    if heat:
        x += halves([(k["category"], k["up"], k["of"]) for k in heat]) + f'<p class="src" style="margin-top:12px">每类看收入前 50 名里几个在涨，{h(heat[0]["start"])} 到 {h(heat[0]["end"])} 比前一个 7 天。竖线是一半，蓝色是至少一半在涨。来源：<a href="https://tokconnect.com/trends/">TokConnect</a></p>'
    share = r.get("us_category_share_30d")
    b.append(duo(f"<section><h2>哪几类货在涨</h2>{x}</section>" if x else "",
                 sec("钱花在哪几类货上", donut([(k["category"], k["share"]) for k in share]) + f'<p class="src" style="margin-top:14px">只算美国近 30 天收入前 {r.get("us_top_n", 50)} 个商品，不是全平台占比，数据到 {h(r.get("us_top_end") or r["date"])}。来源：<a href="https://tokconnect.com/trends/">TokConnect</a></p>') if share else ""))
    boards = []
    for k, t, u in (("week", "近 7 天 Top 10", "周"), ("today", "最近一天 Top 10", "天")):
        if r.get(k):
            s = r[k + "_source"]
            thirty = "30 天" in s["name"]
            boards.append(sec("近 30 天 Top 10" if thirty else t, table(r[k]), f'件/{"30 天" if thirty else u}，数据到 {h(s["date"])}，来源：<a href="{h(s["url"])}">{h(s["name"])}</a>'))
    b.append(duo(*boards))
    lst = lambda xs: '<ul class="list">' + "".join(f"<li><b>{h(a)}</b><span>{h(c)}</span></li>" for a, c in xs) + "</ul>"
    b.append(duo(sec("同款扎堆", lst((f'{c["zh"]}，{len(c["raws"])} 款{gone(c)}', c["say"]) for c in r["crowded"])) if r.get("crowded") else "",
                 sec("功效类，单独看", lst((g["zh"], g["note"]) for g in r["grey"])) if r.get("grey") else ""))
    if r.get("abroad"):
        b.append(sec("东南亚和拉美", '<div class="lands">' + "".join(f'<a href="{h(a["url"])}"><b>{h(a["market"])}</b>{h(a["note"])}</a>' for a in r["abroad"]) + "</div>", "近 30 天，点开看原榜"))
    tail = "件数都是第三方按公开销量估的，只适合比大小。「约」是实际成交均价，「标价」是页面价。"
    if r.get("removed"):
        tail += f"榜单里的礼品卡、拍卖已剔掉 {len(r['removed'])} 个。"
    if r.get("gaps"):
        tail += "没拿到的：" + "；".join(r["gaps"]) + "。"
    return shell(f'爆品周报 {r["date"]}', head, "".join(b) + f"<footer>{h(tail)}</footer>", MORE)


def research(md):
    """研究稿 markdown → 单文件网页。只认标题、段落、列表、表格、引用、分隔线、粗体、链接；窄屏时表格变成卡片。"""
    def inline(s):
        s = html.escape(s, quote=True)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener noreferrer">\1</a>', s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", s)

    out, para, ls, i = [], [], md.splitlines(), 0
    title = next((re.sub(r"^#+\s*", "", x) for x in ls if x.startswith("#")), "爆品研究")

    def flush():
        if para:
            out.append("<p>" + "<br>".join(map(inline, para)) + "</p>")
            para.clear()

    while i < len(ls):
        x = ls[i].strip()
        m = re.match(r"(#{1,4})\s+(.*)", x)
        if m:
            flush()
            n = 1 if m[2] == title and not any("<h1>" in o for o in out) else max(2, len(m[1]))
            out.append(f"<h{n}>{inline(m[2])}</h{n}>")
        elif x.startswith("|") and i + 1 < len(ls) and re.fullmatch(r"\|[\s:|-]+\|?", ls[i + 1].strip()):
            flush()
            cells = lambda y: [c.strip() for c in y.strip().strip("|").split("|")]
            head, i, body = cells(x), i + 2, []
            while i < len(ls) and ls[i].strip().startswith("|"):
                row = cells(ls[i])
                body.append("<tr>" + "".join(f'<td data-h="{html.escape(head[k] if k < len(head) else "", quote=True)}">{inline(v)}</td>' for k, v in enumerate(row)) + "</tr>")
                i += 1
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>" + "".join(body) + "</tbody></table>")
            continue
        elif re.match(r"([-*]|\d+\.)\s", x):
            flush()
            tag, items = ("ol" if x[0].isdigit() else "ul"), []
            while i < len(ls) and re.match(r"([-*]|\d+\.)\s", ls[i].strip()):
                items.append(f"<li>{inline(re.sub(r'^([-*]|[0-9]+[.])[ ]+', '', ls[i].strip()))}</li>")
                i += 1
            out.append(f"<{tag}>{''.join(items)}</{tag}>")
            continue
        elif x.startswith(">"):
            flush()
            out.append(f"<blockquote>{inline(x.lstrip('> '))}</blockquote>")
        elif re.fullmatch(r"-{3,}", x):
            flush()
            out.append("<hr>")
        elif x:
            para.append(x)
        else:
            flush()
        i += 1
    flush()
    css = """h2{font-size:22px;margin:0 0 12px}h3{font-size:18px;margin:20px 0 6px}h4{font-size:15px;margin:14px 0 4px}p,ul,ol,blockquote{margin:0 0 12px}hr{border:0;border-top:1px solid var(--line);margin:24px 0}
blockquote{border-left:3px solid var(--line);padding-left:12px;color:var(--mute)}table{border-collapse:collapse;width:100%;font-size:14px;margin:0 0 14px}th,td{text-align:left;vertical-align:top;padding:8px 6px;border-top:1px solid var(--line);overflow-wrap:anywhere}th{color:var(--mute);font-weight:500}code{overflow-wrap:anywhere}
@media(max-width:600px){thead{display:none}tr{display:block;background:var(--soft);border:0;border-radius:12px;padding:10px 14px;margin-bottom:10px}td{display:block;border:0;padding:3px 0}td::before{content:attr(data-h);display:block;color:var(--mute);font-size:12px}}"""
    parts, cur = [], []
    for x, nxt in zip(out, out[1:] + ["<h2>"]):
        if x.startswith("<h1>") or x == "<hr>" and nxt.startswith("<h2>"):  # 换大段本来就另起一块
            continue
        if x.startswith("<h2>") and cur:
            parts.append(cur)
            cur = []
        cur.append(x)
    parts += [cur] if cur else []
    return shell(title, hero("爆品研究", "爆款买手", title), "".join(f'<section{" class=lift" if i == 0 else ""}>{"".join(p)}</section>' for i, p in enumerate(parts)), css)


def main():
    p = argparse.ArgumentParser(description="爆品周报")
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("collect")
    a.add_argument("dir")
    a = s.add_parser("trend")
    a.add_argument("dir")
    a = s.add_parser("page")
    a.add_argument("md")
    a.add_argument("-o", "--output", required=True)
    a = s.add_parser("find")
    a.add_argument("dir")
    a.add_argument("terms", help="英文关键词，逗号分隔，例如 wig,nail")
    a = s.add_parser("draft")
    a.add_argument("dir")
    a.add_argument("--date", required=True)
    a.add_argument("--prev")
    a = s.add_parser("render")
    a.add_argument("report")
    a.add_argument("-o", "--output", required=True)
    o = p.parse_args()
    if o.cmd == "collect":
        return collect(o.dir)
    if o.cmd == "trend":
        return trend(o.dir)
    try:
        if o.cmd == "page":
            body = research(slurp(o.md))
            with open(o.output, "w", encoding="utf-8") as f:
                f.write(body)
            print(f"已写入 {o.output}")
            return 0
        if o.cmd == "find":
            return find(o.dir, o.terms)
        if o.cmd == "draft":
            return draft(o.dir, dt.date.fromisoformat(o.date), o.prev)
        with open(o.report, encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, ValueError, KeyError) as x:
        print(f"读不了：{type(x).__name__} {x}", file=sys.stderr)
        return 2
    base = os.path.dirname(os.path.abspath(o.report))
    errs = check(r, base) + drift(r, base)
    if errs:
        print("没有出报告，先改这些：\n- " + "\n- ".join(errs), file=sys.stderr)
        return 2
    with open(o.output, "w", encoding="utf-8") as f:
        f.write(page(r, base))
    print(text(r, base))
    return 0


if __name__ == "__main__":
    sys.exit(main())
