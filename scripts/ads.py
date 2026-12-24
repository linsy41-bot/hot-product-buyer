#!/usr/bin/env python3
"""把从 Meta 广告库页面全选复制的文字，整理成「谁在投、投了多久」的排行。只用标准库，不联网。

用法：python3 ads.py 粘贴.txt --date 2026-12-22 [--only "lid,ladle"] [--drop 编号,编号] [--reviewed] [--json items.json --source 看到的]
支持英文和简体中文界面，也支持每条一行的简写：编号|起投日 YYYY-MM-DD|低展示 或 空|多版本 或 空|广告主|文案开头|落地页网址（可空）
--only 只留文案、话题标签或广告主名含任一关键词的广告，精确词组搜索时不要加；--drop 去掉你看过、确认无关的编号；--reviewed 表示已逐条看过。
"""
import argparse
import datetime as dt
import json
import re
import sys

from view import MALLS, host

MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
PLATFORMS = {"amazon.com", "amazon", "walmart", "temu", "tiktok shop", "target", "ebay", "etsy", "shein", "aliexpress"}
LOW = ("Low impression count", "低展示次数")
OLD = 30  # 天：满 30 天叫老跑；不满的叫新进。经验线


def is_middle(w):
    """平台和达人撮合方不是卖家，不拿来归并。"""
    return w.lower() in PLATFORMS or w.lower().endswith("creators")


def when(block):
    m = re.search(r"Started running on ([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})", block)
    if m and m[1] in MONTHS:
        return dt.date(int(m[3]), MONTHS[m[1]], int(m[2]))
    m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日开始投放", block)
    return dt.date(int(m[1]), int(m[2]), int(m[3])) if m else None


def brief(raw):
    """每条一行的简写，省得把整页两三万字再抄一遍。"""
    ads, skipped = [], 0
    for x in raw.splitlines():
        c = [y.strip() for y in x.split("|", 5)]
        if not re.fullmatch(r"\d{8,}", c[0]):
            continue
        land = re.search(r"\|\s*(https?://\S+)\s*$", c[-1])
        if land:
            c[-1] = c[-1][:land.start()].strip()
        try:
            ads.append(dict(id=c[0], landing=land[1] if land else "", start=dt.date.fromisoformat(c[1]), low=bool(c[2]), multi=bool(c[3]),
                            who=[w.strip() for w in c[4].split(" with ") if w.strip()] or ["没写"], copy=c[5]))
        except (IndexError, ValueError):
            skipped += 1
    return list({a["id"]: a for a in reversed(ads)}.values())[::-1], skipped


def alike(names):
    """去掉 hair、beauty、official 这类后缀后名字一样的，可能是同一家。只提示，不自动合并。"""
    seen = {}
    for n in names:
        k = re.sub(r"\b(hair|beauty|official|store|shop|us|usa|inc|llc|co)\b|[^a-z0-9]", "", n.lower())
        if k:
            seen.setdefault(k, []).append(n)
    return [v for v in seen.values() if len(v) > 1]


def parse(raw):
    if not re.search(r"Library ID|资料库编号", raw):
        return brief(raw)
    ads, skipped = [], 0
    parts = re.split(r"(?:Library ID|资料库编号)\s*[:：]\s*", raw)
    for n, b in enumerate(parts[1:], 1):
        num = re.match(r"\d+", b)
        start = when(b)
        # 编号前面的非空行：「Active」，或「Active」加「Low impression count」，都属于这一条
        tail = [x for x in (y.strip("\u200b \t") for y in parts[n - 1].splitlines()) if x][-2:] or [""]
        low = tail[-1] in LOW
        state = tail[0] if low and len(tail) > 1 else tail[-1]
        lines = [x.strip("\u200b \t") for x in b.splitlines()]
        lines = [x for x in lines if x]
        at = next((i for i, x in enumerate(lines) if x in ("Sponsored", "赞助内容")), None)
        if not num or not start or not at or state in ("Inactive", "已停止"):
            skipped += 1
            continue
        who = [w.strip() for w in re.split(r" with |(?<=\S)和(?=\S)", lines[at - 1]) if w.strip()]
        body = []
        for x in lines[at + 1:]:
            if x in ("Active", "Inactive", "投放中", "已停止") + LOW:
                break
            if not re.match(r"\d+:\d\d / \d+:\d\d$", x):
                body.append(x)
        ads.append(dict(id=num[0], start=start, who=who, copy=" ".join(body),
                        multi="multiple versions" in b.split("Sponsored")[0] or "多种版本" in b.split("赞助内容")[0],
                        low=low))
    seen = {}
    for a in ads:
        seen.setdefault(a["id"], a)
    return list(seen.values()), skipped


def group(ads):
    """同一品牌合作的主页、或文案开头一样的主页，归成一家。"""
    root = {}

    def find(x):
        root.setdefault(x, x)
        while root[x] != x:
            x = root[x]
        return x

    for a in ads:
        me = "主页:" + a["who"][0].lower()
        find(me)
        for w in a["who"][1:]:
            if not is_middle(w):
                root[find("主页:" + w.lower())] = find(me)
        site = host(a.get("landing") or "")
        if site and not any(site.startswith(m) or "." + m in site for m in MALLS):  # 落地页是同一个网站，就是同一家
            root[find("网站:" + site)] = find(me)
        key = re.sub(r"\W+", "", a["copy"]).lower()[:50]
        if len(key) >= 25:
            root[find("文案:" + key)] = find(me)
    out = {}
    for a in ads:
        out.setdefault(find("主页:" + a["who"][0].lower()), []).append(a)
    res = []
    for rows in out.values():
        names = []
        for a in rows:
            for w in a["who"]:
                if w not in names and not is_middle(w):
                    names.append(w)
        partner = [a["who"][-1] for a in rows if len(a["who"]) > 1 and not is_middle(a["who"][-1])]
        name = max(partner, key=partner.count) if partner else (names or rows[0]["who"])[0]
        res.append((name, names, sorted(rows, key=lambda a: a["start"])))
    return res


def main():
    p = argparse.ArgumentParser(description="整理广告库粘贴文字")
    p.add_argument("file")
    p.add_argument("--date", required=True, help="复制那天，YYYY-MM-DD")
    p.add_argument("--only", default="")
    p.add_argument("--drop", default="")
    p.add_argument("--json")
    p.add_argument("--source", choices=("看到的", "你给的"), help="自己打开页面读的写「看到的」，用户粘贴的写「你给的」")
    p.add_argument("--reviewed", action="store_true")
    o = p.parse_args()
    if o.json and not o.source:
        p.error("写 --json 时要加 --source：自己打开读的写「看到的」，用户粘贴的写「你给的」")
    try:
        today = dt.date.fromisoformat(o.date)
        raw = open(o.file, encoding="utf-8").read()
    except (OSError, ValueError) as x:
        print(f"读不了：{x}", file=sys.stderr)
        return 2
    ads, skipped = parse(raw)
    if not ads:
        print("没认出广告。请在广告库页面全选复制，文字里要有 Library ID 或「资料库编号」。", file=sys.stderr)
        return 2
    total = len(ads)
    words = [w.strip().lower() for w in o.only.split(",") if w.strip()]
    drop = {x.strip() for x in o.drop.split(",")}
    ads = [a for a in ads if a["id"] not in drop and a["start"] <= today
           and (not words or any(re.search(r"(?<![a-z])" + re.escape(w) + r"|#\w*" + re.escape(w.replace(" ", "")), (a["copy"] + " " + " ".join(a["who"])).lower()) for w in words))]
    if words and total - len(ads) > total * 0.2:
        print(f"注意：--only 去掉了 {total - len(ads)} 条。精确词组搜索不要加它，会误删没把品名写进文案的卖家。")
    live = [a for a in ads if not a["low"]]
    groups = sorted(group(live), key=lambda g: g[2][0]["start"])
    age = lambda a: (today - a["start"]).days
    old = sum(age(g[2][0]) >= OLD for g in groups)
    print(f"认出 {total} 条，跳过 {skipped} 条（已停止、被禁用或不完整），留下 {len(ads)} 条，其中低展示 {len(ads) - len(live)} 条不计。")
    if not (o.reviewed or drop - {""}):
        print("【还没逐条看过】下面的家数可能混进无关广告，不能直接引用。看完用 --drop 去掉无关的，或加 --reviewed。")
    print(f"看到 {len(groups)} 家：老跑（满 {OLD} 天）{old} 家，新进 {len(groups) - old} 家。只代表这几屏，不是全部。" + ("页面按展示量排，新广告排在后面，不能据此说「没有新人进场」。" if old == len(groups) else "") + "\n")
    print("| 投放方 | 最久（天） | 有效广告 | 近 7 天新起 | 多版本 | 主页 | 文案开头 | 最久那条 |\n|---|---:|---:|---:|---|---|---|---|")
    cell = lambda s: s.replace("|", "/").replace("\n", " ")
    for name, names, rows in groups:
        print(f"| {cell(name)} | {age(rows[0])} | {len(rows)} | {sum(age(a) <= 7 for a in rows)} | {'有' if any(a['multi'] for a in rows) else ''} | "
              f"{cell('、'.join(names[:3]))}{'…' if len(names) > 3 else ''} | {cell(rows[0]['copy'][:60])} | [打开](https://www.facebook.com/ads/library/?id={rows[0]['id']}) |")
    for v in alike([g[0] for g in groups]):
        print("可能是同一家，请核对：" + " / ".join(v))
    if len(groups) > 2:
        print("店名和文案都不同的，也可能是一个人开的几家店。报家数前把落地页各开一次，看首图、价格、页面文案是不是一样；一样的在 card.json 里填同一个 operator，只算一家。")
    if o.json:
        name_of = {a["id"]: g[0] for g in groups for a in g[2]}
        items = [dict(advertiser=a["who"][0], operator=name_of.get(a["id"], a["who"][-1]), started_on=a["start"].isoformat(),
                      url=f"https://www.facebook.com/ads/library/?id={a['id']}", source=o.source,
                      multi_version=a["multi"], low_impression=a["low"], landing=a.get("landing", ""), angle="") for a in sorted(ads, key=lambda a: a["start"])]
        with open(o.json, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        print(f"\n{len(items)} 条已写入 {o.json}，可放进 card.json 的 ads.items，再补 angle 和 landing（落地页网址）。" + ("但它们全是低展示，不能当成有人在花钱投。" if items and not live else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
