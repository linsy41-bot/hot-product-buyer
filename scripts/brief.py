#!/usr/bin/env python3
"""一次备齐：一条命令把脚本能查的都查完，只留下必须开浏览器的 2 页。

  python3 brief.py "press on nails" [--words "nail glue,nail kit"] [--price 79.99 --cost 18 --duty 0.253 --inbound 2.5 --ship 7 --fee 0.03 --refund 0.07] [--dir 资料]

查：公开销量榜（近 7 天对近 30 天）、美国召回记录、热榜 19 天后还剩多少、同行出一单花多少。给了成本就先算账，亏的当场说。"""
import argparse, csv, datetime as dt, json, os, re, statistics, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from radar import CATS, UA, fetch, junk, number, rows
from room import calc, day, money

REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references")
PAGE = "https://tokconnect.com/trends/products/best-sellers/"
CPSC = "https://www.saferproducts.gov/RestWebServices/Recall?format=json&ProductName="


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as r:
            return json.load(r)
    except (OSError, ValueError):
        return None


def ref(name):
    with open(os.path.join(REF, name), encoding="utf-8") as f:
        return json.load(f)


def warmth(x):
    """最近一周的日均，是全月日均的几成。新品按真正上架的天数算；两张榜的日期对不上就不算。"""
    a, b = x.get("7"), x.get("30")
    if not a or not b or not b["units"] or abs((day(a["end"]) - day(b["end"])).days) > 3:
        return None
    n = 30
    if x["launch"]:
        n = min(30, max(7, (day(b["end"]) - day(x["launch"])).days + 1))
    return a["units"] / 7 / (b["units"] / n)


def tokens(s):
    return {re.sub(r"(?<=[sxzh])es$|(?<!s)s$", "", w) for w in re.findall(r"[a-z0-9]+", s.lower())}


def shelf(d, words):
    """榜上的同类货：商品 → 近 7 天、近 30 天。words 里任一个词组的每个词都要出现。"""
    want, out = [tokens(w) for w in words], {}
    for c in CATS:
        for r in rows(os.path.join(d, f"c_{c}.csv")):
            if junk(r["product"]) or not any(w <= tokens(r["product"]) for w in want):
                continue
            x = out.setdefault(r["tiktok_url"], dict(name=r["product"], url=r["tiktok_url"], cat=CATS[c], page=f"{PAGE}{c}/", launch=r["launch_date"], price=number(r["avg_price_usd"]), creators=number(r["creators"])))
            x[r["window_days"]] = dict(units=number(r["units"]) or 0, revenue=number(r["revenue_usd"]) or 0, start=r["window_start"], end=r["window_end"])
    for x in out.values():
        x["heat"] = warmth(x)
    return sorted(out.values(), key=lambda x: -((x.get("30") or x.get("7"))["revenue"]))


def recalls(words):
    """每个叫法都查一遍：主货没召回，配件（胶、充电器）可能有。返回 (查到的, 没查成的叫法)。"""
    hit, miss, words = {}, [], [w for w in words if tokens(w)]
    with ThreadPoolExecutor(4) as pool:
        for w, got in zip(words, pool.map(lambda w: get(CPSC + urllib.parse.quote(max(sorted(tokens(w)), key=len))), words)):
            if got is None:
                miss.append(w)
            for r in got or ():
                if tokens(w) <= tokens(r.get("Title", "") + " " + " ".join(p.get("Name", "") for p in r.get("Products", []))):
                    hit[r["URL"]] = dict(date=r["RecallDate"][:10], title=r["Title"], url=r["URL"])
    return sorted(hit.values(), key=lambda r: r["date"], reverse=True), miss


def mine():
    """用户自己的真实出单价（back.py --remember 存的），有就先用它。"""
    try:
        with open("profile.json", encoding="utf-8") as f:
            return json.load(f).get("cpa")
    except (OSError, ValueError):
        return None


def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q.add_argument("term")
    q.add_argument("--words", default="")
    q.add_argument("--dir", default="资料")
    for k, v in (("price", None), ("cost", None), ("inbound", 0), ("duty", None), ("ship", None), ("fee", .03), ("refund", .06), ("profit", 5)):
        q.add_argument("--" + k, type=float, default=v)
    a = q.parse_args()
    d, words = os.path.join(a.dir, "榜单"), [a.term] + [w.strip() for w in a.words.split(",") if w.strip()]
    with ThreadPoolExecutor(2) as pool:
        bad, rec = pool.submit(fetch, d), pool.submit(recalls, words[:6])
        bad, (rec, miss) = bad.result(), rec.result()
    hits, cpa, live = shelf(d, words), ref("cpa.json"), ref("survive.json")
    own, peers = mine(), "，".join(f"{k} {money(v)}" for k, v in cpa["meta"].items())
    print(f"# {a.term}｜{dt.date.today()}｜美国\n")
    if own:
        print(f"**他自己的出单价 {money(own['value'])}**（{own['orders']} 单，{own['date']}，{own['what']}，渠道 {own.get('media', 'meta')}）。同一个渠道的卖法先用这个，把 profile.json 里的 cpa 整段抄进 plan.json\n")
    if a.price and a.cost is not None and a.ship is not None:
        r = calc(dict(price=a.price, cost=a.cost, inbound=a.inbound, duty_rate=.375 if a.duty is None else a.duty, shipping=a.ship, fee_rate=a.fee, commission=0, refund_rate=a.refund, target_profit=a.profit))
        print(f"## 先算账\n卖 {money(a.price)}，广告前剩 {money(r['left'])}（费率 {a.fee:.0%}、退款 {a.refund:.0%}、关税按出厂价 {.375 if a.duty is None else a.duty:.1%}{'，没查税号先按最常见的高档算' if a.duty is None else ''}）。" + ("**还没投广告就亏了。先谈成本或提价，后面不用查。**" if r["left"] <= 0 else ""))
        if r["left"] <= 0:
            return 0
    elif a.price:
        top = a.price * (1 - a.fee - a.refund)
        room = {k: top - v for k, v in ({"他自己": own["value"]} if own else cpa["meta"]).items()}
        best = max(room.values())
        print(f"## 先算账\n卖 {money(a.price)}，扣掉费率 {a.fee:.0%}、退款 {a.refund:.0%} 剩 {money(top)}。" + ("自己投 Meta，**货、关税、头程、寄给买家加起来不能超过**：" + "，".join(f"{k} {money(v)}" if v > 0 else f"{k} 货白送也不够" for k, v in room.items()) + f"。{'' if own else '只回用户他那一行的数。'}超过就别单件投广告：试套装、提价，或者走达人。plan.json 的费率和退款率用同样的数，不然前后对不上。"
              if best > 0 else "**货白送也付不起一单广告。别单件投广告：试套装、提价，或者走达人。**"))
    t = ref("duty.json")
    print(f"\n## 关税（中国货进美国，先算它再算头程）\n{t['how']}。只算后两层，出厂价 $10 的货就要 $2.00 到 $3.75。\n查税号：搜「{a.term} HTSUS ruling China」，海关裁定里有同类货归哪个税号；搜不到就换成材质加最普通的叫法，例如 silicone straw cap；税率查 {t['lookup']}。12.5% 的公告：{t['url']}")
    q = ref("post.json")
    lb = q["lb"]
    print(f"\n## 寄给买家（{q['since']} 起，{q['what']}）\n不满 1 磅 ${lb['0.99'][0]} / ${lb['0.99'][1]} / ${lb['0.99'][2]}；1 磅 ${lb['1'][0]} / ${lb['1'][1]} / ${lb['1'][2]}；2 磅 ${lb['2'][0]} / ${lb['2'][1]} / ${lb['2'][2]}；3 磅 ${lb['3'][0]} / ${lb['3'][1]} / ${lb['3'][2]}。还没算打包。\n官网 {q['url']}\n{q['fbt_what']}：${q['fbt']} 起，{q['fbt_url']}\n没有货代报价，自己网站的单就按中间那档填，别写四五块。")
    f = q["freight"]
    print(f"\n## 中国到美国的头程（{f['seen']} 查）\n空运（{f['air_days']} 天内到）每公斤最低 ${f['air'][0]}，没报价先按 ${f['air'][1]}；海运每公斤最低 ${f['sea'][0]}，先按 ${f['sea'][1]}。1 磅等于 0.4536 公斤。\n{f['what']}\n来源 {' '.join(f['urls'])}")
    print(f"\n## 同行在 Meta 出一单花多少（中位数）\n{peers}\n来源 {cpa['url']}，{cpa['when']}\n")
    print("## 有人买吗（TikTok Shop，每个品类只有前 50 名）")
    if bad:
        print(f"没取到 {len(bad)} 份榜：" + "；".join(bad[:3]))
    if not hits:
        print("前 50 名里没有。不等于没人买：只能写「没进榜」，别写「没需求」。\n**叫法可能太窄。**把大一级的品名加进 --words 再跑一次（查 cordless hair curler，就加 hair curler,curling iron），看同类里谁卖得动。")
    for x in hits[:8]:
        w = x.get("7") or x.get("30")
        print(f"- {x['name'][:58]}｜{x['cat']}｜{money(x['price'])}｜" + "｜".join(f"近 {n} 天 {x[n]['units']:,.0f} 件" for n in ("7", "30") if n in x)
              + (f"｜最近一周是全月日均的 {x['heat']:.0%}" if x["heat"] else "｜只进了一张榜，热度算不出，写「最近一周卖了多少」就行，别写涨跌") + f"｜上架 {x['launch']}｜到 {w['end']}｜{x['url']}")
    if len(hits) > 8:
        with open(os.path.join(a.dir, "同类货.csv"), "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([["商品", "均价", "近 7 天件数", "近 30 天件数", "链接"]] + [[x["name"], x["price"], x.get("7", {}).get("units", ""), x.get("30", {}).get("units", ""), x["url"]] for x in hits])
    if hits:
        print("上面的商品链接多半要过验证码。给用户点的，用它所在的品类榜：" + " ".join(sorted({x["page"] for x in hits[:8]})))
    if len(hits) > 1:
        print(f"共 {len(hits)} 款，均价中位 {money(statistics.median(x['price'] for x in hits))}")
    print(f"\n## 热榜底数\n{live['old'][1]} 前的美国前 {live['total']} 名，{(day(live['now'][1]) - day(live['old'][1])).days} 天后 {live['站得住']} 件站得住，{live['腰斩']} 件日均收入掉了一半以上（只这一批，底数含黑五）。「在榜上」不是理由，看最近一周。")
    print("\n## 美国召回")
    if miss:
        print("「" + "」「".join(miss) + "」没查成，写「召回没查成」，别写没有召回")
    if rec or len(miss) < len([w for w in words[:6] if tokens(w)]):
        print(("其余的叫法，" if miss else "") + "官方库里没搜到同名召回，不等于没有风险" if not rec else "\n".join(f"- {r['date']}｜{r['title']}｜{r['url']}" for r in rec[:4]) + (f"\n共 {len(rec)} 条" if len(rec) > 4 else ""))
    print("只按这几个叫法查的：" + "，".join(words[:6]) + "。更大的品类名、充电器和电池没查，要紧就加进 --words 再跑")
    e = urllib.parse.quote
    print(f"""
## 现在就先回用户一句（两三行，别等查完）
照上面「先算账」和「有人买吗」说：这个价行不行、最近一周还有没有人买、接下来去查什么。没给价的，先说最关键的一个发现。

## 只剩这两页要开浏览器，一次读完
1. 谁在投：https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=US&media_type=all&search_type=keyword_exact_phrase&q={e('"' + a.term + '"')}
   只看首屏，抄 3 到 6 家真卖这个的：主页名、起投日、资料库编号、第一句话、落地页。
2. 搜索热度：https://trends.google.com/explore?date=today%205-y&geo=US&q={e(a.term)}&hl=en-US
   用查找功能按年搜「{dt.date.today().year}, {a.term}:」「{dt.date.today().year - 1}, {a.term}:」，再往前各年，原样存成 {a.dir}/搜索.txt。2026 年 3 月 22 日到 7 月 4 日 Google 的数出过错，别拿那几个月下结论，脚本会自动挖掉。这两年最高都不到 20，数太小看不准，去掉修饰词换个短的再查一次，写明查的是哪个词
再搜三次，一次一句：
- {a.term} patent infringement
- {a.term} HTSUS ruling China（税号和关税）
- {a.term} cheapest {{你要卖的那种规格}}（规格差不多的里头，买家最可能拿来比的便宜货，写进 rival）
这一页给的邮费、头程、官方仓价、同行出单价、关税公告，发布前都打开原页核过，写进 facts 标「自带的」，不用重开。
然后照 examples/room.example.json 写 plan.json，跑 room.py。""")
    json.dump(dict(term=a.term, date=str(dt.date.today()), shelf=hits, recalls=rec, recalls_missed=miss), open(os.path.join(a.dir, "brief.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
