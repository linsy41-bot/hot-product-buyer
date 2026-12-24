#!/usr/bin/env python3
"""热榜回测：把旧榜拿回来，看几周后还剩几件站得住。任何人都能重跑。

  python3 survive.py 旧榜.csv 今天的榜单文件夹 [--days 30] [--json 结果.json]
  python3 survive.py --fetch 旧榜.csv            # 从互联网档案馆取 2026-12-07 存档的美国总榜

按收入比：旧榜那段的日均（中途上架的新品按真正在卖的天数算），对最近 7 天的日均。先按商品 ID 找，换了链接的按品名找。掉出品类前 50 的，拿第 50 名的收入当上限，
所以「腰斩」只在算得死的时候才算；算不死的单列「说不准」。"""
import csv, datetime as dt, json, os, sys, urllib.request
sys.dont_write_bytecode = True
from radar import CATS, UA, junk, number

ARCHIVE = "https://web.archive.org/web/20261207121658id_/https://tokconnect.com/data/shop-best-markets/US.csv"
HEAD = {"beauty": "beauty", "electronics": "phones", "sports-outdoor": "sports", "womens-clothing": "womens", "mens-clothing": "mens", "home": "home supplies",
        "fashion-accessories": "fashion acc", "health": "health", "pet-supplies": "pet", "food-drinks": "food", "household-appliances": "household app", "toys": "toy",
        "kitchenware": "kitchen", "tools-hardware": "tools", "home-textiles": "textile", "furniture": "furniture", "luggage-bags": "luggage", "computers-office": "computer",
        "automotive": "automotive", "shoes": "shoes", "home-improvement": "home improvement"}


def rows(p):
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pid(url):
    """商品 ID。链接后面带 ?ref= 之类的不影响。"""
    return url.split("?")[0].rstrip("/").rsplit("/", 1)[-1]


def kind(name):
    k = name.lower().replace("'", "")
    return next((c for c, v in HEAD.items() if k.startswith(v)), None)


def book(d):
    """最近 7 天：商品 → 收入；品类 → 第 50 名的收入。榜没满 50 名的品类不给上限。"""
    now, floor, span = {}, {}, None
    for c in CATS:
        p = os.path.join(d, f"c_{c}.csv")
        rs = [r for r in rows(p) if r["window_days"] == "7"] if os.path.exists(p) else []
        for r in rs:
            now[pid(r["tiktok_url"])] = now[r["product"]] = number(r["revenue_usd"])
            span = (r["window_start"], r["window_end"])
        if len(rs) >= 50:
            floor[c] = min(number(r["revenue_usd"]) for r in rs)
    return now, floor, span


def test(old, d, days=30):
    now, floor, span = book(d)
    if not span:
        raise ValueError("没有今天的品类榜，先跑 radar.py collect")
    out, key = [], next(k for k in old[0] if k.startswith("revenue_") and k != "revenue_added_usd")
    for r in old:
        if junk(r["product"]):
            continue
        n = days
        if r.get("launch_date") and r.get("window_end"):
            n = min(days, max(1, (dt.date.fromisoformat(r["window_end"]) - dt.date.fromisoformat(r["launch_date"])).days + 1))
        base = number(r[key]) / n
        got = now.get(pid(r["tiktok_url"])) if r.get("tiktok_url") else None
        named = got is None and r["product"] in now
        got = now[r["product"]] if named else got
        top = got if got is not None else floor.get(kind(r["category"]))
        q = None if top is None or not base else top / 7 / base
        sure = got is not None
        state = "说不准" if q is None or (not sure and q >= .5) else "站得住" if q >= .8 else "降温" if q >= .5 else "腰斩"
        out.append(dict(name=r["product"], state=state, left=q and round(q, 3), sure=sure, named=named and bool(r.get("tiktok_url"))))
    n = {s: sum(x["state"] == s for x in out) for s in ("站得住", "降温", "腰斩", "说不准")}
    return dict(total=len(out), **n, seen=sum(x["sure"] for x in out), named=sum(x["named"] for x in out), old=[old[0]["window_start"], old[0]["window_end"]], now=list(span), items=out)


def main():
    a = sys.argv[1:]
    if a[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if a[:1] == ["--fetch"] and len(a) == 2:
        with urllib.request.urlopen(urllib.request.Request(ARCHIVE, headers={"User-Agent": UA}), timeout=40) as r:
            body = r.read()
        if b"window_start" not in body[:600]:
            print("档案馆现在打不开，过几分钟再试", file=sys.stderr)
            return 2
        open(a[1], "wb").write(body)
        print("取到", a[1])
        return 0
    if len(a) < 2:
        print(__doc__)
        return 1
    r = test(rows(a[0]), a[1], int(a[a.index("--days") + 1]) if "--days" in a else 30)
    print(f"旧榜 {r['old'][0]} 到 {r['old'][1]}，{r['total']} 件；看 {r['now'][0]} 到 {r['now'][1]}\n站得住（还有八成以上）{r['站得住']}，降温 {r['降温']}，腰斩（剩不到一半）{r['腰斩']}，说不准 {r['说不准']}\n还在榜上、直接对出来的 {r['seen']} 件，其中换了链接、按品名对的 {r['named']} 件；其余掉出品类前 50，按第 50 名的收入当上限算")
    print("站得住的：" + "；".join(f"{x['name'][:36]} {x['left']:.0%}" for x in r["items"] if x["state"] == "站得住"))
    if "--json" in a:
        json.dump({k: v for k, v in r.items() if k != "items"}, open(a[a.index("--json") + 1], "w"), ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
