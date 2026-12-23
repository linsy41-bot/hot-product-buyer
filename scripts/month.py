#!/usr/bin/env python3
"""爆品月报（周期复盘）：近 30 天收入前 50 的货，现在还剩几成热度，海外卖家是怎么投的。只用标准库，不联网。

用法：
  python3 radar.py collect 榜单                                       先取公开榜单
  python3 month.py draft 榜单 --date 2026-12-23 [--prev 上期/month.json] > month.json
  python3 month.py render month.json -o 月报.html
draft 写好所有数字；headline、lead、actions、playbook、picks 由你填。件数、涨跌、几成热度、在投家数都由脚本算，改了出不了报告。
"""
import argparse
import datetime as dt
import json
import os
import sys

import ads as adlib
from radar import CATS, MORE, SHARE, TERM, flags, junk, moves, near, number, rows, said, ymd
from view import doors, door_html, esc, figure, hero, series, shell, versus, yoy, yoy_text

TOP = 50
HOLD, HALF, FRESH = 80, 50, 60  # 剩八成以上站得住，不到五成一阵风；上架不满 60 天算新冒头
STATES = (("站得住", "go"), ("降温", "wait"), ("一阵风", "no"), ("对不上", "na"))
CALLS = ("值得细查", "先看着", "别跟")


def state(heat):
    return "对不上" if heat is None else "站得住" if heat >= HOLD else "降温" if heat >= HALF else "一阵风"


def ledger(d, prev=None):
    """近 30 天收入前 50，每件配上近 7 天的件数。按商品编号对，不按名字猜。"""
    week, old = {}, {x["id"]: x.get("streak", 1) for x in (prev or {}).get("rows", [])}
    pid = lambda r: r["tiktok_url"].rsplit("/", 1)[-1]
    for c in CATS:
        for r in rows(os.path.join(d, f"c_{c}.csv")):
            if r["window_days"] == "7" and number(r["units"]):
                week[pid(r)] = (number(r["units"]), r["window_start"], r["window_end"])
    out, span = [], None
    for r in [r for r in rows(os.path.join(d, "us.csv")) if not junk(r["product"])][:TOP]:
        i, m, w = pid(r), number(r["units_30d"]), week.get(pid(r))
        span = span or (r["window_start"], r["window_end"])
        age = (dt.date.fromisoformat(r["window_end"]) - dt.date.fromisoformat(r["launch_date"])).days + 1 if r["launch_date"] else None
        heat = round(w[0] / 7 / (m / 30) * 100) if w and m else None
        x = dict(rank=int(r["rank"]), raw=r["product"], zh="", id=i, url=r["tiktok_url"], category=next((v for k, v in SHARE.items() if r["category"].startswith(k)), r["category"]),
                 price=number(r["avg_price_usd"]), units=int(m), growth=None if (number(r["growth_30d_pct"]) or 0) >= 999 else number(r["growth_30d_pct"]), week_units=w and int(w[0]),
                 heat=heat, state=state(heat), creators=int(number(r["creators"]) or 0), commission=number(r["commission_pct"]), launch=r["launch_date"], age=age,
                 fresh=age is not None and age < FRESH, tags=flags(r["product"]), streak=old.get(i, 0) + 1)
        if w and age and age < 30:  # 口径按 30 天平均；上架不满 30 天的会显得偏高，另给一个按实际天数算的
            x["heat_real"] = round(w[0] / 7 / (m / age) * 100)
        out.append(x)
    wk = next(iter(week.values()), (0, "", ""))
    return out, span, (wk[1], wk[2])


def heatmap(d):
    """每个品类前 50 名里，30 天和 7 天各有几个在涨。"""
    o = {}
    for n, _, up, of, c, _, _ in moves(d):
        o.setdefault(c, dict(category=CATS[c], of=of))["m" if n == "30" else "w"] = up
    return sorted((x for x in o.values() if "m" in x and "w" in x), key=lambda x: x["m"] - x["w"])


def draft(d, date, prev=None):
    out, span, wk = ledger(d, prev)
    if not out:
        print("没有 30 天榜，先跑 radar.py collect", file=sys.stderr)
        return 2
    r = dict(kind="month", date=date, folder=os.path.abspath(d), window=span, week=wk, headline="", lead="", actions=["", "", ""], playbook=[dict(title="", say="", url="")],
             picks=[dict(zh="", term="", raws=[], call="先看着", how="", lines=[dict(who="", say="", url="")], prices=[dict(who="", usd=0, url="")], learn="", trap="",
                         ads=dict(file="", date=date, url="", drop=[]), latest=[], search=dict(file="", url=""))], rows=out, heat=heatmap(d), gaps=[])
    if prev:
        r["prev"] = prev["window"]
    json.dump(r, sys.stdout, ensure_ascii=False, indent=1)
    n = {s: sum(x["state"] == s for x in out) for s, _ in STATES}
    print("\n" + "，".join(f"{k} {v}" for k, v in n.items()) + f"；新冒头 {sum(x['fresh'] for x in out)}", file=sys.stderr)
    for x in out:
        print(f"{x['rank']:>2} {x['state']} {'' if x['heat'] is None else str(x['heat']) + '%'} {x['raw'][:60]} ${x['price']} {'新 ' if x['fresh'] else ''}{'、'.join(x['tags'])}", file=sys.stderr)
    return 0


def camp(p, base):
    """从存下来的广告库原文里数：几家在投、最久那条、近 30 天新起几条。低展示的不算。"""
    a = p["ads"]
    with open(os.path.join(base, a["file"]), encoding="utf-8") as f:
        got, _ = adlib.parse(f.read())
    day = dt.date.fromisoformat(a["date"])
    got = [x for x in got if x["id"] not in set(a.get("drop") or []) and not x["low"] and x["start"] <= day]
    if not got:
        raise ValueError(f"「{p['zh']}」的广告原文里没有可用的广告")
    g = sorted(adlib.group(got), key=lambda t: t[2][0]["start"])
    return dict(sellers=len(g), n=len(got), new=sum((day - x["start"]).days < 30 for x in got), days=(day - g[0][2][0]["start"]).days, who=g[0][0], start=g[0][2][0]["start"],
                url=f"https://www.facebook.com/ads/library/?id={g[0][2][0]['id']}")


def camp_text(c):
    return f"看到 {c['sellers']} 家、{c['n']} 条，{c['new']} 条是近 30 天新起的。最久的是 {c['who']}，投了 {c['days']} 天"


def curve(p, base):
    s = p.get("search")
    return series(dict(dict(title="搜索热度，近五年", unit="最高点为 100"), **s), base) if s and s.get("url") else None


def fresh_day(p, r):
    """榜单会落后几天，单品页有更新的一天就补上。占全月日均几成由脚本算。"""
    o = []
    for x in p.get("latest") or []:
        row = next(y for y in r["rows"] if y["raw"] == x["raw"])
        o.append((row, x, round(x["units"] / (row["units"] / 30) * 100)))
    return o


def nums(r, p=None, base="."):
    """这期报告里真有的数。写进正文的件数、达人数、百分数都要对得上。"""
    rs = [x for x in r["rows"] if p is None or x["raw"] in p.get("raws", [])]
    o = [v for x in rs for v in (x["units"], x["growth"], x["week_units"], x["heat"], x["creators"], x["commission"], x.get("heat_real")) if v is not None]
    if p is None:
        n = len(r["rows"])
        o += [v for s, _ in STATES for k in [sum(x["state"] == s for x in r["rows"])] for v in (k, k / n * 100)]
        o += [v for h in r["heat"] for v in (h["m"] / h["of"] * 100, h["w"] / h["of"] * 100)]
    for q in r["picks"] if p is None else [p]:
        o += [v for _, x, k in fresh_day(q, r) for v in (x["units"], k)]
        c = curve(q, base)
        y = c and yoy(c["points"])
        o += [(y[0] / y[1] - 1) * 100] if y and y[1] else []
    return o


def check(r, base="."):
    e, web = [], lambda u: str(u or "").startswith("http")
    try:
        d = r["folder"] if os.path.isabs(r["folder"]) else os.path.join(base, r["folder"])
        fresh, span, _ = ledger(d)
        old = {x["id"]: x for x in fresh}
        if len(fresh) != len(r["rows"]) or list(span) != list(r["window"]):
            e.append("rows 或 window 和榜单对不上，重跑 draft")
        for x in r["rows"]:
            o = old.get(x["id"], {})
            bad = [k for k in ("rank", "raw", "units", "week_units", "heat", "state", "growth", "price", "creators", "commission", "launch") if o.get(k) != x.get(k)]
            if bad:
                e.append(f"「{x['raw'][:30]}」的 {'、'.join(bad)} 和榜单不一样，数字不许改")
        if r["heat"] != heatmap(d):
            e.append("heat 和品类榜对不上，重跑 draft")
    except (OSError, KeyError, ValueError, TypeError) as x:
        return [f"读不回榜单，没法核数：{type(x).__name__} {x}。folder 要指向 collect 存下来的文件夹"]
    for k, most in (("headline", 26), ("lead", 90)):
        if not r.get(k) or len(r[k]) > most:
            e.append(f"{k} 必填，压到 {most} 字内")
    if not (2 <= len(r.get("actions") or []) <= 3 and all(r["actions"])):
        e.append("actions 要 2 到 3 条")
    if not 3 <= len(r.get("picks") or []) <= 6:
        e.append("picks 要 3 到 6 件，站得住、一阵风、新冒头都要有例子")
    known = {x["raw"] for x in r["rows"]}
    for p in r.get("picks") or []:
        n = p.get("zh") or "没写名字的"
        e += [f"潜力品「{n}」缺 {k}" for k in ("zh", "how", "learn", "trap") if not p.get(k)]
        if not TERM(p.get("term")):
            e.append(f"「{n}」的 term 写 2 到 4 个词的英文品名")
        if p.get("call") not in CALLS:
            e.append(f"「{n}」的 call 只能是 {CALLS}")
        if not p.get("raws") or not set(p["raws"]) <= known:
            e.append(f"「{n}」的 raws 要原样抄 rows 里的 raw")
        for k, need in (("lines", "say"), ("prices", "usd")):
            if not p.get(k) or not all(x.get("who") and x.get(need) and web(x.get("url")) for x in p[k]):
                e.append(f"「{n}」的 {k} 每条要有 who、{need} 和能点开的 url")
        for x in p.get("latest") or []:
            i = next((y["id"] for y in r["rows"] if y["raw"] == x.get("raw") and x["raw"] in p.get("raws", [])), None)
            if not i or i not in str(x.get("url")) or not isinstance(x.get("units"), (int, float)) or not r["window"][1] < str(x.get("date")) <= r["date"]:
                e.append(f"「{n}」的 latest 要写 raw（在 raws 里）、units、date（比榜单更新）和这件货自己的单品页 url")
        if any("latest" in x and n in x for x in e):
            continue
        try:
            camp(p, base)
            mine = nums(r, p, base)
        except (OSError, KeyError, ValueError, TypeError) as x:
            e.append(f"「{n}」的广告原文或搜索曲线读不出来：{x}")
            continue
        e += [f"「{n}」的 {k} 写了「{t}」，榜单和曲线里没有这个数" for k in ("how", "learn", "trap") for t, v, g in said(p.get(k)) if not near(v, g, mine)]
    for x in r.get("playbook") or []:
        if not x.get("title") or not x.get("say") or not web(x.get("url")):
            e.append("playbook 每条要有 title、say 和一条能点开的例子 url")
    if e:
        return e
    every = nums(r, None, base)
    text = [("headline", r["headline"]), ("lead", r["lead"])] + [("actions", a) for a in r["actions"]] + [("playbook", x["say"]) for x in r.get("playbook") or []]
    return [f"{k} 写了「{t}」，榜单里没有这个数，删掉或改对" for k, s in text for t, v, g in said(s) if not near(v, g, every)]


def name(x):
    return x["zh"] or x["raw"][:34].strip()


def pace(x):
    a, b = round(x["units"] / 30), x["week_units"] and round(x["week_units"] / 7)
    return f"全月一天 {a:,} 件，最近一周一天 {b:,} 件" if b else f"全月一天 {a:,} 件，近 7 天没进品类前 50"


def shop(p, r):
    """这件货在 TikTok Shop 的行情，一条链接一句，全部由脚本写。"""
    o = []
    for x in [x for x in r["rows"] if x["raw"] in p["raws"]]:
        t = f"均价 ${x['price']:.0f}，佣金 {x['commission']:.0f}%，{x['creators']:,} 个达人在带。{pace(x)}" + (f"，是全月的 {x['heat']}%，{x['state']}" if x["heat"] is not None else "")
        if "heat_real" in x:
            t += f"。上架才 {x['age']} 天，按实际天数算是 {x['heat_real']}%"
        o.append((x["raw"][:26].strip() + "：" if len(p["raws"]) > 1 else "") + t)
    return o


CSS = MORE + """.sq{display:grid;grid-template-columns:repeat(25,1fr);gap:5px;margin:2px 0 14px}.sq>*{aspect-ratio:1;border-radius:5px;display:block}.s-go{background:#16a37b}.s-wait{background:#f0b04b}.s-no{background:#e2625c}.s-na{background:#c6cfdd}
.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:26px}.cols h3{font-size:16px;margin:0 0 2px;display:flex;align-items:baseline;gap:8px}.cols h3 b{font-size:34px;letter-spacing:-.03em;line-height:1.1}.cols h3 i{width:11px;height:11px;border-radius:3px;align-self:center}.cols .say{font-size:13.5px;color:var(--mute);margin:0 0 10px}
.ht{list-style:none;padding:0}.ht li{margin:0;padding:9px 0;border-top:1px solid var(--line);display:grid;grid-template-columns:1fr auto;gap:2px 10px;font-size:14.5px}.ht a{color:inherit;font-weight:600}.ht b{font-variant-numeric:tabular-nums}.ht u{grid-column:1/-1;height:6px;border-radius:6px;background:var(--soft);display:block;position:relative;text-decoration:none}.ht u i{display:block;height:6px;border-radius:6px;max-width:100%}.ht span{grid-column:1/-1;font-size:12.5px;color:var(--mute)}
.say2{margin:0;padding:0;list-style:none}.say2 li{margin:0 0 8px;background:var(--soft);border-radius:4px 14px 14px 14px;padding:10px 14px;font-size:15px;line-height:1.55}.say2 a{display:block;font-size:12.5px;margin-top:2px}
.bars{display:grid;gap:7px;font-size:13.5px;margin:10px 0 22px}.bars div{display:grid;grid-template-columns:7.6em 1fr 4em;gap:10px;align-items:center}.bars u{height:14px;border-radius:0 6px 6px 0;background:var(--soft);text-decoration:none}.bars u i{display:block;height:14px;border-radius:0 6px 6px 0;background:#a9bfe9}.bars .tt i{background:var(--blue)}.bars b{font-variant-numeric:tabular-nums;text-align:right}.bars .tt{font-weight:650}
.play{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}.play div{background:var(--soft);border-radius:16px;padding:18px 20px}.play h3{margin:0 0 6px;font-size:17px;line-height:1.4}.play p{font-size:14.5px}.play a{font-size:13px;display:inline-block;margin-top:8px}
.db{display:grid;grid-template-columns:repeat(2,1fr);gap:0 40px;font-size:14px}.db div{display:grid;grid-template-columns:5.2em 1fr 4.6em;gap:12px;align-items:center;padding:7px 0;border-top:1px solid var(--line)}.db svg{width:100%;height:16px;display:block;overflow:visible}.db b{text-align:right;font-weight:500;color:var(--mute);font-variant-numeric:tabular-nums}.db .hot b{color:var(--go);font-weight:700}
.kk{display:flex;gap:18px;flex-wrap:wrap;font-size:13px;color:var(--mute);margin:-4px 0 12px}.kk span{display:inline-flex;gap:7px;align-items:center}.kk i{width:11px;height:11px;border-radius:50%}
@media(max-width:820px){.cols{grid-template-columns:1fr}.db{grid-template-columns:1fr}}@media(max-width:560px){.sq{grid-template-columns:repeat(10,1fr);gap:6px}.bars div{grid-template-columns:6.6em 1fr 3.6em}}"""


def page(r, base=".", brief=False):
    h, rs = esc, r["rows"]
    sec = lambda t, b, say="", cls="": f'<section{f" class={cls}" if cls else ""}><h2>{t}</h2>{f"""<p class="say">{say}</p>""" if say else ""}{b}</section>'
    by = {s: [x for x in rs if x["state"] == s] for s, _ in STATES}
    first = rs[0]
    stats = [(f"{len(by['站得住'])}/{len(rs)}", "件现在还站得住"), (f"{len(by['一阵风'])}件", "热度剩不到一半")]
    if first["state"] == "一阵风":
        stats.append((f"{first['heat']}%", f"收入第一的 {name(first)}，现在只剩这点热度"))
    cs = [(p, curve(p, base), camp(p, base)) for p in r["picks"]]
    note = next((c["note"] for _, c, _ in cs if c and c["note"]), "")
    span = f"{r['window'][0]} 到 {r['window'][1][5:]}，美国 TikTok Shop"
    head = hero("爆品月报", span, r["headline"], r["lead"], stats, [[v for _, v in c["points"]] for _, c, _ in cs if c], "这个月的结论")
    b = [sec("记住这几条", '<ol class="todo">' + "".join(f"<li>{h(a)}</li>" for a in r["actions"]) + "</ol>", cls="lift")]

    color = dict(STATES)
    left = lambda x: "" if x["heat"] is None else f"，最近一周是全月的 {x['heat']}%"
    # 公开版的方格不带品名、名次和链接，不然一悬停就是整张榜
    sq = "".join(f'<span class="s-{color[x["state"]]}"></span>' if brief else f'<a class="s-{color[x["state"]]}" href="{h(x["url"])}" title="第 {x["rank"]} 名 {h(name(x))}：{x["state"]}{left(x)}" aria-label="第 {x["rank"]} 名 {h(name(x))}，{x["state"]}" rel="noopener noreferrer"></a>' for x in rs)
    tip = {"站得住": "剩八成以上", "降温": "剩五成到八成", "一阵风": "剩不到五成"}

    def col(s, show=5):
        xs = sorted(by[s], key=lambda x: (not x["zh"], x["rank"]))
        li = [f'<li><a href="{h(x["url"])}" rel="noopener noreferrer">{h(name(x))}</a><b>{x["heat"]}%</b><u><i class="s-{color[s]} grow" style="width:{min(100, x["heat"])}%"></i></u><span>${x["price"]:.0f}，{pace(x)}</span></li>' for x in xs]
        more = f'<details><summary>看其余 {len(li) - show} 件</summary><ul class="ht">{"".join(li[show:])}</ul></details>' if len(li) > show and not brief else f'<p class="src">另有 {len(li) - show} 件</p>' if len(li) > show else ""
        return f'<div><h3><i class="s-{color[s]}"></i><b>{len(xs)}</b>{s}</h3><p class="say">{tip[s]}</p><ul class="ht">{"".join(li[:show])}</ul>{more}</div>'
    lost = f'<p class="src" style="margin-top:16px">灰色 {len(by["对不上"])} 件近 7 天没进品类前 50，查不到最近的数，不等于没人买{"" if brief else "：" + h("、".join(name(x) for x in by["对不上"]))}</p>' if by["对不上"] else ""
    b.append(sec("全月前 50 名，现在还剩几成热度", f'<div class="sq">{sq}</div><div class="cols">{"".join(col(s) for s in ("站得住", "降温", "一阵风"))}</div>{lost}', f"一格一件货，按全月收入从高到低排。百分数是最近一周的日均，占全月日均多少。榜单到 {ymd(r['window'][1])}为止"))

    o = []
    for p, c, m in cs:
        k = {"值得细查": "go", "先看着": "wait", "别跟": "no"}[p["call"]]
        mine = [x for x in rs if x["raw"] in p["raws"]]
        price = [("TikTok Shop", sum(x["price"] * x["units"] for x in mine) / sum(x["units"] for x in mine), "", "tt")] + [(x["who"], x["usd"], x["url"], "") for x in p["prices"]]
        top = max(x[1] for x in price)
        bars = "".join(f'<div class="{t}"><span>{f"""<a href="{h(u)}" rel="noopener noreferrer">{h(w)}</a>""" if u else h(w)}</span><u><i class="grow" style="width:{v / top * 100:.0f}%"></i></u><b>${v:,.0f}</b></div>' for w, v, u, t in price)
        now = "".join(f'<dt>最新</dt><dd>{h(row["raw"][:26].strip() + "：" if len(p["raws"]) > 1 else "")}{ymd(x["date"])}卖了约 {x["units"]:,} 件，是全月日均的 {k}% <a href="{h(x["url"])}" rel="noopener noreferrer">单品页</a></dd>' for row, x, k in fresh_day(p, r))
        say = "".join(f'<li>{h(x["say"])}<a href="{h(x["url"])}" rel="noopener noreferrer">{h(x["who"])}{"" if x["who"][-1] > "一" else " "}的广告</a></li>' for x in p["lines"])
        right = f'<div class="fig"><figcaption>同类货卖多少钱（美元）</figcaption><div class="bars">{bars}</div></div>' + ((versus(c, 460, 330) or figure(c, 460)) if c else "")
        o.append(f'<div class="pick"><div><h3>{h(p["zh"])}<span class="pill {k}">{h(p["call"])}</span></h3><p>{h(p["how"])}</p><dl><dt>在投</dt><dd>{h(camp_text(m))} <a href="{h(m["url"])}" rel="noopener noreferrer">看那条</a></dd>'
                 f'{"".join(f"<dt>行情</dt><dd>{h(t)}</dd>" for t in shop(p, r))}{now}<dt>能学</dt><dd>{h(p["learn"])}</dd><dt>坑</dt><dd>{h(p["trap"])}</dd></dl>{door_html(doors(p["term"], market="US"))}</div><div><p class="fig"><b style="font-size:14px">他们的素材怎么开口</b>（中文转述）</p><ul class="say2" style="margin:8px 0 20px">{say}</ul>{right}</div></div>')
    b.append(sec(f"海外卖家怎么投：{len(cs)} 件货拆开看", "".join(o), "家数和天数只算广告库里不登录能看到的，不是全部。看不到花费、成交和 ROAS。" + (f"搜索曲线 {h(note)}" if note else "")))
    if r.get("playbook"):
        b.append(sec("他们的共同打法", '<div class="play">' + "".join(f'<div><h3>{h(x["title"])}</h3><p>{h(x["say"])}</p><a href="{h(x["url"])}" rel="noopener noreferrer">看例子</a></div>' for x in r["playbook"]) + "</div>"))
    new = [x for x in rs if x["fresh"]]
    if new:
        b.append(sec("上架不满 60 天就进了前 50", '<ul class="list">' + "".join(f'<li><b><a href="{h(x["url"])}" rel="noopener noreferrer">{h(name(x))}</a></b><span>{ymd(x["launch"])}上架，均价 ${x["price"]:.0f}，{pace(x)}，{x["state"]}</span></li>' for x in new) + "</ul>"))
    db = "".join(f'<div class="{"hot" if x["w"] > x["m"] else ""}" title="{h(x["category"])}：近 30 天 {x["m"]} 个在涨，近 7 天 {x["w"]} 个"><span>{h(x["category"])}</span>'
                 f'<span style="position:relative;height:14px;background:linear-gradient(#e2e8f2,#e2e8f2) 0 50%/100% 2px no-repeat"><i style="position:absolute;top:5px;height:4px;border-radius:4px;background:{"#bfe5d8" if x["w"] > x["m"] else "#dfe5ee"};left:{min(x["m"], x["w"]) / x["of"] * 100:.0f}%;width:{abs(x["w"] - x["m"]) / x["of"] * 100:.0f}%"></i><i style="position:absolute;top:1px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:#aab6c8;left:{x["m"] / x["of"] * 100:.0f}%"></i><i style="position:absolute;top:1px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:#2563eb;left:{x["w"] / x["of"] * 100:.0f}%"></i></span>'
                 f'<b>{x["m"]} → {x["w"]}</b></div>' for x in r["heat"])
    b.append(sec("哪几类货在回暖", f'<div class="kk"><span><i style="background:#aab6c8"></i>近 30 天</span><span><i style="background:#2563eb"></i>近 7 天</span></div><div class="db">{db}</div>', "每类前 50 名里，收入比前一段时间高的有几个。越往右，在涨的越多"))
    keep = [x for x in rs if x.get("streak", 1) > 1]
    if r.get("prev"):
        b.append(sec("连着几期都在榜", '<ul class="list">' + "".join(f"<li><b>{h(name(x))}</b><span>连续 {x['streak']} 期，{x['state']}</span></li>" for x in keep) + "</ul>" if keep else "<p>没有</p>", f"上一期是 {r['prev'][0]} 到 {r['prev'][1]}"))
    tail = (f"榜单：TokConnect 公开下载，近 30 天 {r['window'][0]} 到 {r['window'][1]}，近 7 天 {r['week'][0]} 到 {r['week'][1]}。件数和均价都是第三方估算，只适合比大小。独立站价格是 {r['date']} 美国站的页面价，不含运费。"
            + ("" if r.get("prev") else "公开销量榜只有 30 天，做不了季度销量对比，每期存下来，攒够 3 期才行。") + ("没拿到的：" + "；".join(r["gaps"]) + "。" if r.get("gaps") else ""))
    return shell(f'爆品月报 {r["window"][1]}', head, "".join(b) + f"<footer>{h(tail)}</footer>", CSS)


def text(r, base="."):
    o = [f"**爆品月报**（{r['window'][0]} 到 {r['window'][1]}，美国）", "", r["headline"], "", r["lead"], ""] + [f"{i}. {a}" for i, a in enumerate(r["actions"], 1)]
    o += ["", "**前 50 名现在的热度**：" + "，".join(f"{s} {sum(x['state'] == s for x in r['rows'])}" for s, _ in STATES), "", "**怎么投的**"]
    for p in r["picks"]:
        c = curve(p, base)
        o.append(f"- **{p['zh']}｜{p['call']}**：{p['how']} {camp_text(camp(p, base))}。" + "".join(f"{ymd(x['date'])}卖了约 {x['units']:,} 件，是全月日均的 {k}%。" for _, x, k in fresh_day(p, r)) + (f"搜索{yoy_text(c['points'])}。" if c and yoy_text(c["points"]) else "") + f"坑：{p['trap']}")
    return "\n".join(o)


def main():
    p = argparse.ArgumentParser(description="爆品月报")
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("draft")
    a.add_argument("dir")
    a.add_argument("--date", required=True)
    a.add_argument("--prev")
    a = s.add_parser("render")
    a.add_argument("report")
    a.add_argument("-o", "--output", required=True)
    a.add_argument("--brief", action="store_true", help="要公开发出去时用：每组只列前 5 件，不整张转发别人的榜")
    o = p.parse_args()
    try:
        if o.cmd == "draft":
            prev = json.load(open(o.prev, encoding="utf-8")) if o.prev else None
            return draft(o.dir, dt.date.fromisoformat(o.date).isoformat(), prev)
        with open(o.report, encoding="utf-8") as f:
            r = json.load(f)
        base = os.path.dirname(os.path.abspath(o.report))
        errs = check(r, base)
    except (OSError, ValueError, KeyError) as x:
        print(f"读不了：{type(x).__name__} {x}", file=sys.stderr)
        return 2
    if errs:
        print("没有出报告，先改这些：\n- " + "\n- ".join(errs), file=sys.stderr)
        return 2
    with open(o.output, "w", encoding="utf-8") as f:
        f.write(page(r, base, o.brief))
    print(text(r, base))
    return 0


if __name__ == "__main__":
    sys.exit(main())
