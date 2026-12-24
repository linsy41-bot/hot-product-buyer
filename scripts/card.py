#!/usr/bin/env python3
"""爆款卡：校验证据、算天数和保本线、必要时降档，输出文字卡和单文件网页。只用标准库，不联网。

用法：python3 card.py card.json [-o card.html]
退出码：0 已出卡（可能降档）；2 字段有错，没有出卡。
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.parse

from view import after_text, door_html, door_text, doors, esc, figure, hero, linkify, noisy, peaked, series, shell, versus, yoy, yoy_text

VERDICTS = ("值得测", "先看着", "别碰")
KINDS = ("投放款", "货架款", "说不准", "两头都有")
SOLID = ("看到的", "你给的")
SOURCES = SOLID + ("搜到的",)
AD_STATUS = ("查到", "没有相关广告", "没查成")
PASTE = "广告库这页我打不开，麻烦你贴一下，大约 1 分钟：用无痕窗口打开 {} ，全选复制整页文字，连同今天日期发我。"
SCOPE = ("同款", "同类")
PART = "配件"  # 胶、充电器、滤芯：有人买配件，说明不了有人买主货
MONEY = {"price": "售价", "cost": "货成本", "shipping": "每单运费", "fee_rate": "平台和支付费率", "refund_rate": "退款率"}
TREND = ("真在涨", "季节货", "冲过了", "平稳", "说不准")
WINDOWS = ("近 1 天", "近 7 天", "近 30 天", "此刻榜位", "累计")
RECENT = 30  # 购买证据超过 30 天就算旧的
TYPES = {"sales": "购买", "rank": "购买", "search": "搜索", "content": "内容"}
HYPE = ("必爆", "稳赚", "包爆", "躺赚", "闭眼冲", "百分百")
STOP_X = 3  # 每条素材的止损倍数：若真实 CPA 刚好保本，花到 3 倍还没出单的概率约 5%（按出单随机独立估算）
AD_DAYS_MIN = 14  # 经验线：最久的一条满 14 天，或有 2 个以上广告主，才算有效投放证据


def day(v):
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError:
        return None


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf")


def size(s):
    """中文算 1 个字，英文和数字算半个。"""
    return sum(1 if ord(ch) > 0x2e80 else 0.5 for ch in str(s))


def check(c, base="."):
    e = []
    if not isinstance(c, dict):
        return ["整份 card.json 必须是一个对象"]
    for k in ("product", "market", "headline", "flip"):
        if not isinstance(c.get(k), str) or not c[k].strip():
            e.append(f"{k} 必填")
    today = day(c.get("checked_on"))
    if not today:
        e.append("checked_on 要写成 YYYY-MM-DD")
    if c.get("verdict") not in VERDICTS:
        e.append(f"verdict 只能是 {VERDICTS}")
    if c.get("kind") not in KINDS:
        e.append(f"kind 只能是 {KINDS}")

    def src(x, where, need_url=True):
        if not isinstance(x, dict):
            e.append(f"{where} 必须是对象")
            return False
        if x.get("source") not in SOURCES:
            e.append(f"{where}.source 只能是 {SOURCES}")
        u = x.get("url")
        if need_url and not (isinstance(u, str) and u.startswith(("https://", "http://"))):
            e.append(f"{where}.url 要有可点开的链接")
        return True

    def past(v, where):
        d = day(v)
        if not d:
            e.append(f"{where} 要写成 YYYY-MM-DD")
        elif today and d > today:
            e.append(f"{where} 晚于查询日")

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9'&. -]{2,40}", str(c.get("term") or "")):
        e.append("term 必填：买家会搜的英文品名，2 到 4 个词，例如 seat gap filler，脚本靠它生成看视频、看广告的入口")
    for i, x in enumerate(c.get("links") or []):
        if not isinstance(x, dict) or not x.get("text") or not str(x.get("url", "")).startswith("http"):
            e.append(f"links[{i}] 要有 text 和完整网址 url")
    for x in c.get("series") or []:
        try:
            line = series(x, base, today)
            y = yoy(line["points"])
            if (c.get("trend") or {}).get("call") == "冲过了" and "trends.google." in line["url"] and not peaked(line["points"], line["now"]):
                e.append(f"「{x['title']}」去掉出错的时段后，近一年没有明显的高峰，trend.call 不能写「冲过了」")
            if y and y[0] <= y[1] and (c.get("trend") or {}).get("call") == "真在涨":
                e.append(f"「{x['title']}」{yoy_text(line['points'])}，没比去年高，trend.call 不能写「真在涨」")
        except ValueError as v:
            e.append(str(v))
    t = c.get("trend")
    if c.get("series") or t is not None:
        if not isinstance(t, dict) or t.get("call") not in TREND or not t.get("why"):
            e.append(f"放了曲线就要写 trend：call 只能是 {TREND}，why 一句话说凭什么。每年同月都冲高是季节货，不能写真在涨")
        elif size(t["why"]) > 70:
            e.append("trend.why 太长，压到 70 字内")
    if len(c.get("series") or []) > 3:
        e.append("series 最多 3 条")
    ads = c.get("ads")
    if not isinstance(ads, dict) or ads.get("status") not in AD_STATUS:
        e.append(f"ads.status 只能是 {AD_STATUS}")
    else:
        items = ads.get("items", [])
        if not isinstance(items, list):
            e.append("ads.items 必须是列表")
            items = []
        if ads.get("unsure") is not None and (isinstance(ads["unsure"], bool) or not isinstance(ads["unsure"], int) or ads["unsure"] < 0):
            e.append("ads.unsure 写拿不准的家数，是个整数")
        if items and ads.get("scope") not in SCOPE:
            e.append("ads.scope 要写「同款」或「同类」：在投的和下面有销量的，是不是同一件货")
        if ads["status"] == "查到" and not items:
            e.append("ads.status 写了「查到」，但 ads.items 是空的")
        if ads["status"] != "查到" and items:
            e.append("ads.items 有内容时，ads.status 必须是「查到」")
        if ads["status"] == "没查成" and not ads.get("tried"):
            e.append("ads.status 写「没查成」，要在 ads.tried 写明用哪个浏览器开的、卡在哪。网页搜索工具和普通抓取不算开过；Codex 桌面版先用自带浏览器开一次：cua_repl 里写 await cua.createBrowserTab(\"iab\", 网址, { visible: true })")
        if size(ads.get("tried") or "") > 70:
            e.append("ads.tried 太长，压到 70 字内，会原样写在卡上")
        if ads["status"] == "没有相关广告" and not (ads.get("keywords") and str(ads.get("url", "")).startswith("http")):
            e.append("说「没有相关广告」，要写清搜过的 keywords 和搜索页 url")
        for i, a in enumerate(items):
            if src(a, f"ads.items[{i}]"):
                past(a.get("started_on"), f"ads.items[{i}].started_on")
                if not a.get("advertiser"):
                    e.append(f"ads.items[{i}].advertiser 必填")
                if a.get("landing") and not str(a["landing"]).startswith("http"):
                    e.append(f"ads.items[{i}].landing 要写完整网址")
    for key in ("demand", "against", "blockers", "why", "risks", "next"):
        if not isinstance(c.get(key, []), list):
            e.append(f"{key} 必须是列表")
            c[key] = []
    for i, s in enumerate(c.get("demand", [])):
        if src(s, f"demand[{i}]"):
            past(s.get("date"), f"demand[{i}].date")
            if s.get("type") not in TYPES:
                e.append(f"demand[{i}].type 只能是 {tuple(TYPES)}")
            if s.get("type") in ("sales", "rank"):
                if s.get("window") not in WINDOWS:
                    e.append(f"demand[{i}].window 只能是 {WINDOWS}：这个数是哪一段的。累计销量、累计评分都写「累计」")
                if s.get("scope") not in SCOPE + (PART,):
                    e.append(f"demand[{i}].scope 要写「同款」「同类」或「配件」：和这张卡的品是不是同一件货")
            for k in ("metric", "object", "value", "market"):
                if not s.get(k):
                    e.append(f"demand[{i}].{k} 必填")
            if "number" in s and not num(s["number"]):
                e.append(f"demand[{i}].number 必须是数字")
            if s.get("type") == "search" and day(s.get("date")) and noisy(day(s["date"]), s.get("url", "")):
                e.append(f"demand[{i}] 用的是 Google Trends 出错那段的数（{s['date']}），换成别的日期")
    for i, s in enumerate(c.get("against", [])):
        if src(s, f"against[{i}]") and not s.get("text"):
            e.append(f"against[{i}].text 必填")
    for i, s in enumerate(c.get("blockers", [])):
        if src(s, f"blockers[{i}]") and not s.get("text"):
            e.append(f"blockers[{i}].text 必填")
    for key, most in (("why", 2), ("blockers", 3), ("against", 3), ("risks", 3)):
        if len(c.get(key, [])) > most:
            e.append(f"{key} 最多 {most} 条，留最要紧的")
    for key, most in (("headline", 60), ("flip", 80)):
        if size(c.get(key, "")) > most:
            e.append(f"{key} 太长，压到 {most} 字内")
    for key in ("why", "blockers", "against", "risks", "next"):
        for i, x in enumerate(c.get(key, [])):
            if size(x.get("text", "") if isinstance(x, dict) else x) > 70:
                e.append(f"{key}[{i}] 太长，压到 70 字内，一条只说一件事")
    if not 1 <= len(c.get("next", [])) <= 3:
        e.append("next 要有 1–3 条")
    m = c.get("money")
    if m is not None:
        if not isinstance(m, dict):
            e.append("money 必须是对象或 null")
        else:
            for k in ("price", "cost", "shipping", "fee_rate", "refund_rate", "target_profit", "max_loss"):
                if m.get(k) is not None and (not num(m[k]) or m[k] < 0):
                    e.append(f"money.{k} 必须是非负数字，不知道就写 null")
            for k in ("fee_rate", "refund_rate"):
                if num(m.get(k)) and m[k] >= 1:
                    e.append(f"money.{k} 写小数，例如 0.05")
            if num(m.get("price")) and m["price"] == 0:
                e.append("money.price 不能为 0")
            guess, others = m.get("assumed", []), m.get("prices", [])
            if not isinstance(guess, list) or any(k not in MONEY for k in guess):
                e.append(f"money.assumed 写哪几个数是你假设的，只能从这里挑：{tuple(MONEY)}")
            if not isinstance(others, list) or len(others) > 4 or any(not num(x) or x <= 0 for x in others):
                e.append("money.prices 写想比的其他售价，最多 4 个数")
    blob = json.dumps(c, ensure_ascii=False)
    e += [f"不要写「{w}」" for w in HYPE if w in blob]
    return e


HABITS = {"shipping": "运费", "fee_rate": "费率", "refund_rate": "退款率", "target_profit": "每单想留的利润", "max_loss": "最多亏多少"}


def habits(c, base="."):
    """用户存过的常用数（profile.json，放在当前目录或 card.json 旁边）。只补卡里没写的，币种不同就不用。"""
    path = next((x for x in (os.path.join(base, "profile.json"), "profile.json") if os.path.exists(x)), None)
    if not path or not isinstance(c.get("money") or {}, dict):
        return []
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    m = dict(c.get("money") or {})
    if not isinstance(p, dict) or p.get("currency", "USD") != m.get("currency", p.get("currency", "USD")):
        return []
    used = [k for k in HABITS if m.get(k) is None and p.get(k) is not None]
    c["money"] = dict(m, currency=p.get("currency", "USD"), **{k: p[k] for k in used}) if used else c.get("money")
    return [HABITS[k] for k in used]


def economics(c):
    """保本线按不赚不亏算；用户说了每单想留多少利润，止损线就按留完利润之后的数算。"""
    m = c.get("money") or {}
    miss = [n for k, n in MONEY.items() if m.get(k) is None]
    if miss:
        return {"missing": miss}
    after = lambda price: price * (1 - m["fee_rate"] - m["refund_rate"]) - m["cost"] - m["shipping"]
    left = after(m["price"])
    keep, most = m.get("target_profit"), m.get("max_loss")
    r = {"left": left, "cur": m.get("currency", "USD"), "keep": keep, "most": most, "aim": left - (keep or 0),
         "guess": [MONEY[k] for k in MONEY if k in (m.get("assumed") or [])], "others": [(x, after(x)) for x in sorted(m.get("prices") or []) if x != m["price"]]}
    if left > 0:
        r.update(cpa=left, roas=m["price"] / left)
    if left > 0 and r["aim"] > 0:
        stop = r["aim"] * STOP_X
        n = 3 if most is None else min(3, int(most // stop))
        r.update(stop=stop, tests=n, budget=stop * n)
    return r


def trends(c):
    groups = {}
    for s in c.get("demand", []):
        if num(s.get("number")) and s["source"] in SOLID:
            groups.setdefault((s["metric"], s["object"], s["market"]), []).append(s)
    out = []
    for (metric, obj, _), rows in groups.items():
        rows.sort(key=lambda s: s["date"])
        a, b = rows[0], rows[-1]
        if a["date"] == b["date"]:
            continue
        diff = b["number"] - a["number"]
        better = -diff if b.get("lower_is_better") else diff
        word = "升了" if better > 0 else "降了" if better < 0 else "没变"
        out.append(f"{obj} {metric}：{a['date']} 为 {a['value']}，{b['date']} 为 {b['value']}，{word}")
    return out


def judge(c):
    today = day(c["checked_on"])
    ads = []
    for a in c["ads"].get("items", []):
        ads.append(dict(a, days=(today - day(a["started_on"])).days))
    ads.sort(key=lambda a: -a["days"])
    good = [a for a in ads if a["source"] in SOLID and not a.get("low_impression")]
    # 文案或素材相同的不同主页，用同一个 operator 名归并，只算一家
    sellers = {str(a.get("operator") or a["advertiser"]).strip().lower() for a in good}
    here = [s for s in c.get("demand", []) if s["source"] in SOLID and s["market"] == c["market"]]
    # 购买证据要同时满足：同一件货、目标市场、最近的。累计评分和同类的销量说明不了现在有人买它
    bought = [s for s in here if TYPES[s["type"]] == "购买" and s["window"] != "累计" and s["scope"] == "同款" and (s.get("number") or 0) > 0 and (today - day(s["date"])).days <= RECENT]
    kinds = {TYPES[s["type"]] for s in here if TYPES[s["type"]] != "购买"} | ({"购买"} if bought else set())
    if good and (good[0]["days"] >= AD_DAYS_MIN or len(sellers) >= 2):
        kinds.add("投放")
    eco = economics(c)
    verdict, why = c["verdict"], []
    if verdict == "值得测":
        if not bought:
            why.append("没看到这件货最近在目标市场有人买，累计评分和同类的销量不算")
        if len(kinds) < 2:
            why.append("看到的独立证据不足两类")
        if (c.get("trend") or {}).get("call") == "冲过了":
            why.append("搜索已经冲过了")
        if c["ads"]["status"] == "没查成":
            why.append("广告库没查成，不知道有没有人在投")
        if not [x for x in c.get("against", []) if x["source"] in SOLID]:
            why.append("还没找到有出处的反例")
        if c.get("blockers"):
            why.append("有硬风险没过关")
        if "missing" in eco:
            why.append("保本线缺：" + "、".join(eco["missing"]))
        elif {"售价", "货成本", "每单运费"} & set(eco["guess"]):
            why.append("保本线用的" + "、".join(eco["guess"]) + "是假设的，不是报价")
        elif eco["left"] > 0 >= eco["aim"]:
            why.append(f"广告前每单只剩 {eco['left']:.2f}，留不出你要的 {eco['keep']:g}")
        elif eco.get("tests") == 0:
            why.append(f"你最多能亏 {eco['most']:g}，不够测完 1 条素材（要 {eco['stop']:.0f}）")
        if why:
            verdict = "先看着"
    if "left" in eco and eco["left"] <= 0:
        if verdict != "别碰":
            why.append("按你给的数，不算广告费就已经亏了")
        verdict = "别碰"
    return dict(ads=ads, good=good, sellers=len(sellers), kinds=sorted(kinds), eco=eco,
                verdict=verdict, down=why, trends=trends(c),
                fresh=sum(a["days"] <= 7 for a in good))


def latest(c):
    """同一对象、同一指标只留最新一条，旧的留给「在变热吗」。"""
    seen = {}
    for s in sorted(c.get("demand", []), key=lambda s: s["date"]):
        seen[(s["metric"], s["object"], s["market"])] = s
    return list(seen.values())


def ad_line(c, j):
    st = c["ads"]["status"]
    if st == "没查成":
        return "广告库没查成，不代表没人投" + (f"。卡在：{c['ads']['tried'].rstrip('。')}" if c["ads"].get("tried") else "")
    if st == "没有相关广告":
        return "搜了 " + "、".join(c["ads"]["keywords"]) + "，没看到在投这个品的广告"
    if not j["good"]:
        return "只有低展示或未核实的广告，不算有效投放"
    return f"看到 {j['sellers']} 家在投，最久的一条已 {j['good'][0]['days']} 天，其中近 7 天新起 {j['fresh']} 条" + (f"，另有 {c['ads']['unsure']} 家拿不准" if c["ads"].get("unsure") else "") + ("。这些是同类货，不是有销量的那条链接" if c["ads"].get("scope") == "同类" else "")


def rows(j):
    """每家只留投得最久的一条，不让一家占满整张图。"""
    seen = {}
    for a in j["ads"]:
        seen.setdefault(str(a.get("operator") or a["advertiser"]).strip().lower(), []).append(a)
    return [dict(v[0], count=len(v)) for v in seen.values()]


def heat(c, j, base):
    """「在变热吗」：先给判断，再给和去年同期比，最后才是两个日期的升降。"""
    t = c.get("trend") or {}
    o = [f"{t['call']}：{t['why']}"] if t else []
    o += [f"{s['title']}：{yoy_text(s['points'])}" for s in (series(x, base) for x in c.get("series") or []) if yoy_text(s["points"])]
    o += [t for t in (after_text(series(x, base)["points"]) for x in c.get("series") or []) if t]
    return o + j["trends"] or ["没有两个日期可比，不知道"]


def span(s):
    """写在数字后面：这个数是哪一段的、是不是同一件货。"""
    w = s.get("window") or ""
    t = [x for x in (w if w not in s["metric"] else "", {"同类": "同类货", PART: "配件，不算有人买主货"}.get(s.get("scope"), "")) if x]
    return "，" + "，".join(t) if t else ""


def entries(c, j):
    """「自己点开看」：先放投得最久那家的落地页。"""
    land = next((a["landing"] for a in j["good"] + j["ads"] if a.get("landing")), "")
    return doors(c["term"], land, c["market"], c.get("links") or [])


def searched(s):
    """这条搜索曲线查的是哪个词，从 Google Trends 网址里读。"""
    q = urllib.parse.parse_qs(urllib.parse.urlparse(s["url"]).query).get("q", [""])[0] if "trends.google." in s["url"] else ""
    return q.strip().strip('"')


def lead(c, cs):
    """首屏的搜索涨跌用哪条：先用查 term 的那条。只有别的词，就用别的词，标签上会写明是哪个词。"""
    ok = [x for x in cs if "trends.google." in x["url"] and (yoy(x["points"]) or (0, 0))[1]]
    return next((x for x in ok if searched(x).lower() == c["term"].lower()), ok[0] if ok else None)


def money_lines(j):
    """第一条是线，后面是说明。"""
    k = j["eco"]
    if "missing" in k:
        return ["算不了，缺：" + "、".join(k["missing"])]
    cur, o = k["cur"], []
    note = ["、".join(k["guess"]) + "是假设的数，拿到真报价再信这条线"] if k["guess"] else []
    if k["others"]:
        note.append("换个售价，广告前每单剩：" + "，".join(f"卖 {p:g} 剩 {v:.2f}" if v > 0 else f"卖 {p:g} 先亏 {-v:.2f}" for p, v in k["others"]) + f" {cur}")
    if k["left"] <= 0:
        return [f"每单广告前先亏 {-k['left']:.2f} {cur}"] + note
    top = ("按假设的数算，" if k["guess"] else "") + f"保本 CPA {k['cpa']:.2f} {cur}，保本 ROAS {k['roas']:.2f}。"
    if k["aim"] <= 0:
        return [top + f"留不出你要的每单 {k['keep']:g} {cur} 利润，先谈成本或提价"] + note
    if k["keep"]:
        top += f"想每单留 {k['keep']:g} {cur}，出一单的广告费要压到 {k['aim']:.2f} {cur} 以内。"
    top += f"每条素材花到 {k['stop']:.0f} {cur} 还没出单就停"
    top += f"，测 {k['tests']} 条最多花 {k['budget']:.0f} {cur}" if k["tests"] else f"。你最多能亏 {k['most']:g} {cur}，1 条都测不完，先别开"
    o += [top] + note
    if k["most"] is not None and 0 < k["tests"] < 3:
        o.append(f"按你最多能亏 {k['most']:g} {cur} 算，先测 {k['tests']} 条")
    ask = [t for v, t in ((k["keep"], "每单想留多少利润"), (k["most"], "这次最多亏多少")) if v is None]
    if ask:
        o.append("保本是不赚不亏，不是建议你花这么多。告诉我" + "、".join(ask) + "，我把线收紧")
    if j.get("habits"):
        o.append("、".join(j["habits"]) + "用的是你存的常用数")
    return o


def request(c):
    """要用户补的那句话。广告库没查成又没写，就用默认的。"""
    link = c["ads"].get("url")
    return c.get("paste_request") or (PASTE.format(link) if link and c["ads"]["status"] == "没查成" else "")


def text(c, j, base="."):
    o = [f"**{c['product']}｜{j['verdict']}**（{c['market']}，{c['checked_on']}）", "", c["headline"]]
    if j["down"]:
        o.append("原结论「" + c["verdict"] + "」被脚本改为「" + j["verdict"] + "」：" + "；".join(j["down"]) + "。")
    link = c["ads"].get("url")
    o += ["", f"- **谁在投**：{ad_line(c, j)}" + (f"（[广告库]({link})）" if link else "") + f"。判断：{c['kind']}"]
    if c.get("demand"):
        o.append("- **有人要吗**：" + "；".join(f"{s['object']} {s['metric']} {s['value']}{span(s)}（[{s['source']}]({s['url']})，{s['date']}）" for s in latest(c)))
    else:
        o.append("- **有人要吗**：还没有证据")
    o.append("- **在变热吗**：" + "；".join(heat(c, j, base)))
    o.append("- **自己点开看**：" + door_text(entries(c, j)))
    if c.get("why"):
        o.append("- **可能的原因**：" + "；".join(c["why"]))
    o.append("- **最强反例**：" + ("；".join(f"{x['text']}（[{x['source']}]({x['url']})）" for x in c.get("against", [])) or "还没找到"))
    if c.get("blockers"):
        o.append("- **先过这关**：" + "；".join(f"{x['text']}（[{x['source']}]({x['url']})）" for x in c["blockers"]))
    if c.get("risks"):
        o.append("- **要人核实**：" + "；".join(c["risks"]))
    o += [f"- **投得起吗**：{'。'.join(money_lines(j))}", f"- **看到什么就翻案**：{c['flip']}", "", "**明天就做**"]
    o += [f"{i}. {x}" for i, x in enumerate(c["next"], 1)]
    if request(c):
        o += ["", request(c)]
    return "\n".join(o)


CSS = """.ads{display:grid;gap:18px;margin-top:18px}.ads .hd{display:flex;justify-content:space-between;gap:12px;align-items:baseline;font-weight:650}.ads .hd span{color:var(--mute);font-size:13px;font-weight:400}.ads .hd b{font-size:19px;letter-spacing:-.01em;font-variant-numeric:tabular-nums}.ads .br{height:9px;border-radius:9px;background:var(--soft);margin:5px 0 6px}.ads .br i{display:block;height:9px;border-radius:9px;background:linear-gradient(90deg,#2563eb,#6ba6ff);min-width:4px}.ads .low .br i{background:#c3ccda}.ads .go2{margin-top:8px}.ads .go2 a{font-size:12.5px;padding:4px 11px 4px 9px}
.stop{background:#fff5f4;box-shadow:inset 0 0 0 1.5px #f3b6b1,0 10px 30px -14px rgba(15,27,51,.2)}.stop h2{color:var(--no)}.call{font-size:25px;line-height:1.3;font-weight:800;letter-spacing:-.01em;margin-bottom:6px}.fig{margin-top:18px}.facts{list-style:none;padding:0}.facts li{padding:11px 0;margin:0;border-top:1px solid var(--line)}.facts li:first-child{border:0;padding-top:0}.facts b{display:block;font-size:21px;line-height:1.3;letter-spacing:-.01em}
.money{background:var(--navy);color:#f7fbff}.money p{font-size:clamp(19px,2.4vw,25px);line-height:1.5;font-weight:650;letter-spacing:-.01em}.money small{display:block;font-size:15px;line-height:1.6;color:#b9c9e2;margin-top:8px}.down{border-radius:14px;background:#fdf0dc;color:var(--wait);padding:12px 18px;margin:20px 0}"""


def page(c, j, base="."):
    h = esc
    a = lambda x: f'<a href="{h(x["url"])}" rel="noopener noreferrer">{h(x["source"])}</a>'
    cls = {"值得测": "go", "先看着": "wait", "别碰": "no"}[j["verdict"]]
    sec = lambda t, b, k="": f'<section{f" class={k}" if k else ""}><h2>{t}</h2>{b}</section>'
    duo = lambda *x: "".join(x) if len([y for y in x if y]) < 2 else f'<div class="duo">{"".join(x)}</div>'
    ul = lambda xs, tag="ul", k="": f'<{tag}{f" class={k}" if k else ""}>' + "".join(f"<li>{x}</li>" for x in xs) + f"</{tag}>"
    top = max([x["days"] for x in j["ads"]] or [1]) or 1
    bars = "".join(
        f'<div{" class=low" if x.get("low_impression") or x["source"] not in SOLID else ""}><div class="hd"><div>{h(x["advertiser"])}'
        f'<span>{"，多版本" if x.get("multi_version") else ""}{"，低展示" if x.get("low_impression") else ""}{"，共 %d 条" % x["count"] if x["count"] > 1 else ""}</span></div>'
        f'<div><b>{x["days"]} 天</b> <span>{a(x)}</span></div></div><div class="br"><i class="grow" style="width:{max(1, round(x["days"] / top * 100))}%"></i></div>'
        f'<span class="src">{h(x.get("angle", ""))}</span>{door_html([(t, u) for t, u in doors("", x.get("landing", ""), c["market"])])}</div>' for x in rows(j)[:8])
    lib = f' <a href="{h(c["ads"]["url"])}">打开广告库</a>' if str(c["ads"].get("url", "")).startswith("http") else ""
    cs = [series(x, base) for x in c.get("series") or []]
    stats = [(f"{j['good'][0]['days']} 天", "投得最久的一条广告"), (f"{j['sellers']} 家", "正在花钱投")] if j["good"] else []
    x = lead(c, cs)
    if x:
        y = yoy(x["points"])
        stats.append((f"{(y[0] / y[1] - 1) * 100:+.0f}%", f"{searched(x) or x['title']} 的搜索，和去年同期比"))
    if j["eco"].get("cpa") and j["eco"].get("left", 0) > 0:
        stats.append((f"{j['eco']['cpa']:.2f} {j['eco']['cur']}", "保本 CPA" + ("，按假设的数" if j["eco"]["guess"] else "")))
    head = hero("爆款卡", f'{c["market"]}，{c["checked_on"]}，{c["kind"]}', c["product"], c["headline"], stats, [[v for _, v in x["points"]] for x in cs], badge=(j["verdict"], cls))
    b = []
    if c.get("blockers"):
        b.append(sec("先过这关", ul([f'{h(x["text"])} <span class="src">{a(x)}</span>' for x in c["blockers"]]), "stop"))
    b.append(sec("自己点开看", door_html(entries(c, j))))
    b[0] = b[0].replace('<section class=stop>', '<section class="stop lift">', 1).replace("<section>", "<section class=lift>", 1)
    if j["down"]:
        b.append(f'<p class="down">脚本把「{h(c["verdict"])}」改为「{j["verdict"]}」：{h("；".join(j["down"]))}</p>')
    t = c.get("trend")
    b.append(duo(sec("谁在花钱投", f'<p>{h(ad_line(c, j))}{lib}</p>{f"""<div class="ads">{bars}</div>""" if bars else ""}'),
                 sec("在变热吗", (f'<p class="call">{h(t["call"])}</p><p>{h(t["why"])}</p>' if t else "") + (ul(map(h, j["trends"])) if j["trends"] else "" if t else "<p>没有两个日期可比，不知道</p>") + "".join(versus(x, 370) + figure(x, 370) for x in cs))))
    ms = money_lines(j)
    b.append(sec("投得起吗", f"<p>{h(ms[0])}</p>" + "".join(f"<small>{h(x)}</small>" for x in ms[1:]), "money"))
    b.append(duo(sec("有人要吗", ul([f'<b>{h(s["value"])}</b>{h(s["object"])}，{h(s["metric"])}{h(span(s))} <span class="src">{h(s["date"])} {a(s)}</span>' for s in latest(c)], k="facts") if c.get("demand") else "<p>还没有证据</p>"),
                 sec("最强反例", ul([f'{h(x["text"])} <span class="src">{a(x)}</span>' for x in c.get("against", [])]) if c.get("against") else "<p>还没找到</p>")))
    b.append(duo(sec("可能的原因", ul(map(h, c["why"]))) if c.get("why") else "", sec("要人核实", ul(map(h, c["risks"]))) if c.get("risks") else ""))
    b.append(sec("明天就做", ul(map(h, c["next"]), "ol", "todo")))
    b.append(sec("看到什么就翻案", f'<p>{h(c["flip"])}</p>'))
    if request(c):
        b.append(sec("请你补一下", f"<pre>{linkify(request(c))}</pre>"))
    return shell(f'{c["product"]}爆款卡', head, "".join(b), CSS)


def main():
    p = argparse.ArgumentParser(description="校验并生成爆款卡")
    p.add_argument("card")
    p.add_argument("-o", "--output")
    o = p.parse_args()
    try:
        with open(o.card, encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError) as x:
        print(f"读不了 card.json：{x}", file=sys.stderr)
        return 2
    base = os.path.dirname(os.path.abspath(o.card))
    try:
        used = habits(c, base)
    except (OSError, ValueError, TypeError) as x:
        print(f"读不了 profile.json：{x}", file=sys.stderr)
        return 2
    errs = check(c, base)
    if errs:
        print("没有出卡，先改这些：\n- " + "\n- ".join(errs), file=sys.stderr)
        return 2
    j = dict(judge(c), habits=used)
    if o.output:
        with open(o.output, "w", encoding="utf-8") as f:
            f.write(page(c, j, base))
    print(text(c, j, base))
    return 0


if __name__ == "__main__":
    sys.exit(main())
