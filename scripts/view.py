"""图和跳转链接：折线、环形、横条，以及「自己点开看」的入口。只用标准库，输出内联 SVG，不联网。"""
import datetime as dt
import html
import math
import os
import re
from urllib.parse import quote, urlsplit

COLORS = ("#2563eb", "#f47230", "#00a88a", "#e89c00", "#e86aa0")
REST = "#b6c0d0"
WAVES = ("#8bafff", "#68e6da", "#ffae6d", "#ff93a8")
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
COUNTRY = {"美国": "US", "英国": "GB", "加拿大": "CA", "澳大利亚": "AU", "墨西哥": "MX", "巴西": "BR", "印尼": "ID", "泰国": "TH", "越南": "VN", "菲律宾": "PH", "马来西亚": "MY"}
# Google Trends 自己出过问题的时段：2026-12-23 用「door hinge」「paper towels」这类不会突然火的词对照，全都一起冲高，门合页翻了一倍。这段不画、不比。
NOISE = [(dt.date(2026, 3, 22), dt.date(2026, 7, 4))]
MALLS = ("amazon.", "tiktok.", "walmart.", "etsy.", "ebay.", "temu.", "facebook.", "instagram.", "aliexpress.", "target.", "shein.", "amzn.", "bit.ly", "shorturl.", "linktr.ee", "apple.", "bestbuy.", "amzlink.", "reurl.", "fb.me", "doordash.")

STYLE = """:root{color-scheme:light;--ink:#0f1b33;--mute:#5a6a85;--line:#e2e8f2;--bg:#eef2f8;--card:#fff;--soft:#f4f7fc;--blue:#2563eb;--navy:#0a1327;--sky:#91d9ff;--go:#0a7352;--wait:#99570a;--no:#bd2f2a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 -apple-system,"SF Pro Text","PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--blue);text-decoration:none;overflow-wrap:anywhere}a:hover{text-decoration:underline}a:focus-visible,summary:focus-visible{outline:3px solid var(--sky);outline-offset:2px;border-radius:6px}
p,ul,ol{margin:0}ul,ol{padding-left:1.2em}li+li{margin-top:8px}pre{white-space:pre-wrap;font:inherit;margin:0}.meta,.src{color:var(--mute);font-size:13px}.go{color:var(--go)}.wait{color:var(--wait)}.no{color:var(--no)}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}main.wrap{padding-bottom:56px}
.hero{background:var(--navy);color:#f7fbff;position:relative;overflow:hidden;background-image:linear-gradient(rgba(60,90,130,.16) 1px,transparent 1px),linear-gradient(90deg,rgba(60,90,130,.16) 1px,transparent 1px);background-size:28px 28px}
.hero .art{position:absolute;inset:0 0 0 auto;width:52%;height:100%;-webkit-mask:linear-gradient(90deg,transparent 22%,#000 62%);mask:linear-gradient(90deg,transparent 22%,#000 62%)}
.hero .wrap{position:relative;padding-top:30px;padding-bottom:104px}.brand{display:flex;align-items:center;gap:12px;font-size:14px;font-weight:700;letter-spacing:.06em}.brand svg{width:34px;height:20px;flex:none}.brand b{white-space:nowrap}.brand span{color:#b9c9e2;font-weight:500;letter-spacing:.02em;border-left:1px solid #45597a;padding-left:12px}
.hero h1{font-size:clamp(34px,6.4vw,68px);line-height:1.12;letter-spacing:-.03em;font-weight:800;margin:54px 0 16px;max-width:13em;text-wrap:balance;word-break:keep-all;overflow-wrap:anywhere}.hero h1 small{display:block;font-size:.36em;letter-spacing:.02em;font-weight:600;color:var(--sky);margin-bottom:10px}
.badge{display:inline-block;margin-top:44px;font-size:19px;font-weight:750;border-radius:99px;padding:6px 20px;color:var(--navy);background:#8fe3bf}.badge.wait{background:#ffc36b}.badge.no{background:#ff9c96}.hero .badge+h1{margin-top:18px}
.lead{font-size:clamp(17px,1.9vw,20px);line-height:1.7;max-width:33em;color:#d3deef}
.stats{display:flex;flex-wrap:wrap;gap:14px 44px;margin-top:34px}.stats div{min-width:120px}.stats b{display:block;font-size:clamp(28px,3.6vw,40px);line-height:1.1;letter-spacing:-.02em;font-weight:750;font-variant-numeric:tabular-nums}.stats span{font-size:13.5px;color:#b9c9e2}
section{background:var(--card);border-radius:20px;padding:26px 28px;margin:20px 0;box-shadow:0 1px 2px rgba(15,27,51,.04),0 10px 30px -14px rgba(15,27,51,.16)}h2{font-size:22px;line-height:1.3;letter-spacing:-.01em;margin:0 0 14px}h2+.say{margin:-8px 0 16px;color:var(--mute);font-size:15px}
.duo{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:20px 0}.duo>section{margin:0;min-width:0}.lift{margin-top:-68px;position:relative}
.todo{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:0;counter-reset:n}.todo li{counter-increment:n;padding:2px 24px;margin:0;border-left:1px solid var(--line);font-weight:550;line-height:1.6}.todo li:first-child{border:0;padding-left:0}.todo li::before{content:counter(n);display:block;font-size:30px;line-height:1.2;font-weight:800;color:var(--blue);letter-spacing:-.02em}
.pill{display:inline-block;border-radius:99px;font-size:13px;font-weight:650;padding:3px 12px;background:#eef2f8;color:var(--mute);white-space:nowrap}.pill.go{background:#e0f4ec;color:var(--go)}.pill.wait{background:#fdf0dc;color:var(--wait)}.pill.no{background:#fde7e5;color:var(--no)}
.fig{margin:0}.fig .src{margin-top:2px}.fig figcaption{font-size:14px;font-weight:650}.fig svg{display:block;width:100%;height:auto;margin:8px 0 4px}.fig text{font:12px -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;fill:var(--mute)}.fig text.k{fill:var(--ink);font-weight:700}
.vs{display:flex;gap:16px;font-size:13px;color:var(--mute);margin-top:4px}.vs span{display:inline-flex;gap:6px;align-items:center}.vs i{width:16px;height:3px;border-radius:3px}.fig svg.slim{display:none}@media(max-width:560px){.fig svg.wide{display:none}.fig svg.slim{display:block}}
details{font-size:13px;color:var(--mute);margin-top:4px}summary{cursor:pointer}.nums{max-height:220px;overflow:auto;columns:2;font-variant-numeric:tabular-nums}.nums div{break-inside:avoid}
.donut{display:flex;flex-wrap:wrap;gap:14px 30px;align-items:center}.donut svg{width:196px;margin:0 auto}.donut ul{list-style:none;padding:0;font-size:15px;flex:1;min-width:190px}.donut li{display:flex;gap:10px;align-items:center;margin:0;padding:6px 0;border-top:1px solid var(--line)}.donut li:first-child{border:0}.donut li b{margin-left:auto;font-variant-numeric:tabular-nums}.donut li i{width:10px;height:10px;border-radius:3px;flex:none}.donut text.k{font-size:25px;font-weight:800;letter-spacing:-.02em}
.rows{font-size:14px}.rows div{display:grid;grid-template-columns:5.2em 1fr 3.4em;gap:12px;align-items:center;padding:3px 0}.rows span:last-child{text-align:right;font-variant-numeric:tabular-nums;color:var(--mute)}.rows u{display:block;height:12px;border-radius:0 6px 6px 0;background:linear-gradient(#8fa0ba,#8fa0ba) 50% 0/1.5px 100% no-repeat,var(--soft);text-decoration:none}.rows u i{display:block;height:12px;border-radius:0 6px 6px 0;background:#c3ccda;min-width:2px}.rows .hot i{background:linear-gradient(90deg,#2563eb,#5b9bff)}.rows .hot span{font-weight:700;color:var(--ink)}.rows+details{margin-top:8px}
.go2{margin-top:12px;display:flex;flex-wrap:wrap;gap:8px}.go2 a{display:inline-flex;align-items:center;gap:6px;border-radius:99px;background:#eaf0fd;color:#1d4fc4;font-size:13.5px;font-weight:600;padding:6px 13px 6px 10px;line-height:1.35;text-decoration:none}.go2 a:hover{background:var(--blue);color:#fff}.go2 svg{width:15px;height:15px;flex:none}
footer{font-size:13px;color:var(--mute);padding:8px 4px}
@media(max-width:1180px){.hero .art{width:42%}}
@media(max-width:820px){.duo{grid-template-columns:1fr}.wrap{padding:0 14px}section{padding:20px 18px;border-radius:16px}.hero .wrap{padding-top:22px;padding-bottom:92px}.hero h1{margin-top:38px}.badge{margin-top:32px}.hero .badge+h1{margin-top:14px}.hero .art{width:100%;opacity:.26;-webkit-mask:none;mask:none}.todo li,.todo li:first-child{border-left:0;padding:12px 0 12px 42px;border-top:1px solid var(--line);position:relative}.todo li:first-child{border-top:0}.todo li::before{position:absolute;left:4px;top:9px;font-size:24px}.stats{gap:18px 24px}.stats div{flex:1 1 40%;min-width:0}}
@media print{.hero{-webkit-print-color-adjust:exact;print-color-adjust:exact}section{box-shadow:none;border:1px solid var(--line);break-inside:avoid}}
@media(prefers-reduced-motion:no-preference){.grow,.rows u i{animation:g .9s cubic-bezier(.2,.8,.2,1) both;transform-origin:0 50%}@keyframes g{from{transform:scaleX(0)}}}"""

ICON = {"play": "M5 3.2v9.6l8-4.8z", "ad": "M2.5 6.5v3h2.4l5.6 3V3.5l-5.6 3zM13 6.3v3.4", "find": "M7 2.8a4.2 4.2 0 1 0 .01 0M10.2 10.2l3.3 3.3", "page": "M2.5 3h11v10h-11zM2.5 6h11", "out": "M6 3H3v10h10v-3M9 3h4v4M13 3L7.5 8.5"}


def icon(text):
    k = "play" if "视频" in text else "ad" if "广告" in text else "find" if "搜索" in text else "page" if "落地页" in text else "out"
    return f'<svg viewBox="0 0 16 16" aria-hidden="true"><path d="{ICON[k]}" fill="{"currentColor" if k == "play" else "none"}" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def esc(s):
    return html.escape(str(s), quote=True)


def linkify(s):
    """先转义，再把网址变成能点的链接。"""
    return re.sub(r"https?://[^\s<>，。；（）「」]+", lambda m: f'<a href="{m[0]}" rel="noopener noreferrer">{m[0]}</a>', esc(s))


def read_table(raw):
    """Google Trends 的数字，几种写法都认：旧页数字表「Dec 19, 2021 → 12」「2021年12月19日 → 12」，
    新页曲线上的「Dec 2021, 词: 19」「Dec 28, 2025 - Jan 4, 2026, 词: 58」，自己存的「2021-12-19 12」「2021-12,19」。
    新页标着 partial data 的那一段还没过完，不算进来。"""
    raw = re.sub("[\u200b-\u200f\u202a-\u202e\u2066-\u2069]", "", raw)
    out = {}
    for m in re.finditer(r"([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})[\s|,]+(<\s?1|\d+)", raw):
        if m[1] in MONTHS:
            out[dt.date(int(m[3]), MONTHS[m[1]], int(m[2]))] = 0 if m[4][0] == "<" else int(m[4])
    for m in re.finditer(r"(\d{4})年(\d{1,2})月(\d{1,2})日[\s|,]+(<\s?1|\d+)", raw):
        out[dt.date(int(m[1]), int(m[2]), int(m[3]))] = 0 if m[4][0] == "<" else int(m[4])
    for m in re.finditer(r"(\d{4})-(\d\d)-(\d\d)[\s|,]+(<\s?1|\d+)", raw):
        out[dt.date(int(m[1]), int(m[2]), int(m[3]))] = 0 if m[4][0] == "<" else int(m[4])
    for m in re.finditer(r"^\W*(\d{4})-(\d\d)[\"\s|,]+(<\s?1|\d+)\W*$", raw, re.M):
        out[dt.date(int(m[1]), int(m[2]), 1)] = 0 if m[3][0] == "<" else int(m[3])
    new = [x for x in labels(raw) if not x[3]]
    if len({x[1] for x in new}) > 1:
        raise ValueError("里面混了几个词，一个词存一个文件")
    out.update({d: v for d, _, v, _ in new})
    return sorted(out.items())


def labels(raw):
    """新页曲线上每个点的文字，拆成（开始日期，词，数，是不是没过完）。"""
    raw = re.sub("[\u200b-\u200f\u202a-\u202e\u2066-\u2069]", "", raw)
    mon, val, out = r"([A-Z][a-z]{2})[a-z]*", r"(?:, ([^:|\n]*?))?: (<\s?1|\d+)(, Values for this point have partial)?", []
    for m in re.finditer(mon + r" (\d{4})" + val, raw):
        if m[1] in MONTHS:
            out.append((dt.date(int(m[2]), MONTHS[m[1]], 1), m[3] or "", m[4], m[5]))
    for m in re.finditer(mon + r" (\d{1,2})(?:, (\d{4}))? [-–] " + mon + r" \d{1,2}, (\d{4})" + val, raw):
        if m[1] in MONTHS:
            out.append((dt.date(int(m[3] or m[5]), MONTHS[m[1]], int(m[2])), m[6] or "", m[7], m[8]))
    return [(d, w, 0 if v[0] == "<" else int(v), bool(p)) for d, w, v, p in out]


def monthly(pts):
    """是不是每月一个数。新版 Google Trends 看五年只给到月，看 12 个月才给到周。"""
    g = sorted((b[0] - a[0]).days for a, b in zip(pts, pts[1:]))
    return bool(g) and g[len(g) // 2] >= 28


def noisy(d, url="https://trends.google.com/", month=False):
    last = d + dt.timedelta(days=27 if month else 0)
    return "trends.google." in str(url) and any(a <= last and d <= b for a, b in NOISE)


def noise_text(pts):
    hit = [(a, b) for a, b in NOISE if any(a <= d <= b for d, _ in pts)]
    if monthly(pts):
        return "；".join(f"{a.year} 年 {a.month} 月到 {b.month} 月没画：那几个月连门合页的搜索都翻倍，是数据本身出错" for a, b in hit)
    return "；".join(f"{a.year} 年 {a.month} 月 {a.day} 日到 {b.month} 月 {b.day} 日没画：那段连门合页的搜索都翻倍，是数据本身出错" for a, b in hit)


def peaked(pts, now=None):
    """近一年最高的一周，是不是比最近 4 周平均高出一半以上；每月一个数的，拿最高的月比最近一个整月；这个月没过完就已经回到高处（now），也不算冲过。不到，就谈不上「冲过了」。"""
    v = [(d, x) for d, x in pts if x is not None]
    if len(v) < 8:
        return False
    late = [max(v[-1][1], now or 0)] if monthly(v) else [x for _, x in v[-4:]]
    return max(x for d, x in v if (v[-1][0] - d).days <= 364) >= 1.5 * max(1, sum(late) / len(late))


def series(s, base=".", today=None):
    """一条曲线。数字三选一：file（页面数字表存成的 txt）、from + values（每天一个，没有的写 null）、points（[[日期, 数], …]）。有错抛 ValueError。"""
    if not isinstance(s, dict):
        raise ValueError("曲线要写成对象")
    if "trends.google." in str(s.get("url")) and not s.get("unit"):
        s = dict(s, unit="最高点为 100")
    for k in ("title", "unit"):
        if not s.get(k):
            raise ValueError(f"曲线缺 {k}")
    if not str(s.get("url", "")).startswith("http"):
        raise ValueError(f"曲线「{s['title']}」要有能点开的 url")
    todo = []
    try:
        if s.get("file"):
            with open(os.path.join(base, s["file"]), encoding="utf-8") as f:
                raw = f.read()
            pts, todo = read_table(raw), [x for x in labels(raw) if x[3]]
        elif s.get("values"):
            d0 = dt.date.fromisoformat(s["from"])
            pts = [(d0 + dt.timedelta(days=i * int(s.get("step", 1))), v) for i, v in enumerate(s["values"])]
        else:
            pts = [(dt.date.fromisoformat(d), v) for d, v in s.get("points", [])]
    except (OSError, KeyError, TypeError, ValueError) as x:
        raise ValueError(f"曲线「{s['title']}」读不出来：{x}") from None
    if any(v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0) for _, v in pts):
        raise ValueError(f"曲线「{s['title']}」的数要是非负数字，没有的写 null")
    if [d for d, _ in pts] != sorted({d for d, _ in pts}):
        raise ValueError(f"曲线「{s['title']}」的日期要从早到晚、不重复")
    if today and pts and pts[-1][0] > today:
        raise ValueError(f"曲线「{s['title']}」有晚于今天的日期")
    note = str(s.get("note") or "")
    by_month = monthly(pts)
    if todo:
        d, _, v, _ = todo[-1]
        note = "；".join(t for t in (note, f"{d.month} 月还没过完，目前 {v}，没算进去" if by_month else f"{d.month} 月 {d.day} 日起这一周还没过完，目前 {v}，没算进去") if t)
    if any(noisy(d, s["url"], by_month) for d, _ in pts) and not s.get("approx"):
        note = "；".join(t for t in (note, noise_text(pts)) if t)
        pts = [(d, None if noisy(d, s["url"], by_month) else v) for d, v in pts]
    if sum(v is not None for _, v in pts) < 5:
        raise ValueError(f"曲线「{s['title']}」不到 5 个数，画不成趋势，直接写成文字")
    return dict(title=s["title"], unit=s["unit"], url=s["url"], approx=bool(s.get("approx")), note=note, points=pts, now=todo[-1][2] if todo and by_month else None)


def back(d, n):
    """往前 n 个月的 1 号；n 是负数就往后。"""
    k = d.year * 12 + d.month - 1 - n
    return dt.date(k // 12, k % 12 + 1, 1)


def yoy(pts):
    """最近 4 周平均和去年同期 4 周平均；每月一个数的，比最近一个整月和去年同月。不满一年返回 None。季节货看这个，不看环比。"""
    v = [(d, x) for d, x in pts if x is not None]
    if not v:
        return None
    if monthly(v):
        was = dict(v).get(back(v[-1][0], 12))
        return None if was is None else (v[-1][1], was)
    end, m = v[-1][0], dt.timedelta(days=28)
    old = end - dt.timedelta(days=364)
    now, was = [x for d, x in v if d > end - m], [x for d, x in v if old - m < d <= old]
    return (round(sum(now) / len(now)), round(sum(was) / len(was))) if len(now) >= 3 and len(was) >= 3 else None


def yoy_text(pts):
    y = yoy(pts)
    if y and monthly(pts):
        return f"{[d for d, x in pts if x is not None][-1].month} 月整月 {y[0]}，去年同月 {y[1]}"
    return f"最近 4 周平均 {y[0]}，去年同期 {y[1]}" if y else ""


def after_text(pts):
    """去年从这时往后怎么走：季节货最该看的一句。"""
    v = [(d, x) for d, x in pts if x is not None]
    y = yoy(pts)
    if not y:
        return ""
    if monthly(v):
        nxt = [(back(v[-1][0], k), dict(v).get(back(v[-1][0], k))) for k in (11, 10)]
        return "" if any(x is None for _, x in nxt) else f"去年接下来 {nxt[0][0].month} 月 {nxt[0][1]}，{nxt[1][0].month} 月 {nxt[1][1]}"
    old = v[-1][0] - dt.timedelta(days=364)
    late = [x for d, x in v if old + dt.timedelta(days=28) < d <= old + dt.timedelta(days=56)]
    if len(late) < 3:
        return ""
    m = round(sum(late) / len(late))
    return f"去年从这时往后，第 5 到 8 周平均 {m}（当时是 {y[1]}）"


def nice(v):
    p = 10 ** math.floor(math.log10(v)) if v > 0 else 1
    return next(m * p for m in (1, 2, 2.5, 5, 10) if m * p >= v) if v > 0 else 1


def short(v):
    return f"{v / 10000:g} 万" if v >= 10000 else f"{v:,.0f}" if v == int(v) else f"{v:g}"


def line(s, W=300):
    """单条折线。只标最高点和最近一点，其余看悬停或「看数字」。"""
    pts = s["points"]
    real = [(d, v) for d, v in pts if v is not None]
    H, L, R, T, B = 170, 38, 40, 24, 22
    top, a, b = nice(max(v for _, v in real)), pts[0][0].toordinal(), pts[-1][0].toordinal()
    x = lambda d: L + (d.toordinal() - a) / max(1, b - a) * (W - L - R)
    y = lambda v: H - B - v / top * (H - T - B)
    o = [f'<line x1="{L}" x2="{W - R}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#e2e8f2"/><text x="{L - 6}" y="{y(t) + 4:.1f}" text-anchor="end">{short(t)}</text>' for t in (0, top / 2, top)]
    runs, cur = [], []
    for d, v in pts:
        if v is None:
            if cur:
                runs.append(cur)
            cur = []
        else:
            cur.append((x(d), y(v)))
    if cur:
        runs.append(cur)
    for r in runs:
        p = " ".join(f"{i:.1f},{j:.1f}" for i, j in r)
        o.append(f'<polygon points="{r[0][0]:.1f},{y(0):.1f} {p} {r[-1][0]:.1f},{y(0):.1f}" fill="url(#wash)"/><polyline points="{p}" fill="none" stroke="{COLORS[0]}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>')
    peak, last = max(real, key=lambda t: t[1]), real[-1]
    for d, v in dict.fromkeys([peak, last]):  # 最近一点的数写在右边，不压线
        at = f'x="{x(d) + 8:.1f}" y="{y(v) + 4:.1f}"' if d == last[0] else f'x="{x(d):.1f}" y="{y(v) - 9:.1f}" text-anchor="middle"'
        o.append(f'<circle cx="{x(d):.1f}" cy="{y(v):.1f}" r="5" fill="{COLORS[0]}" stroke="#fff" stroke-width="2.5"/><text class="k" {at}>{short(v)}</text>')
    f = "%Y-%m" if b - a > 400 else "%m-%d"
    o.append(f'<text x="{L}" y="{H - 6}">{pts[0][0].strftime(f)}</text><text x="{W - R}" y="{H - 6}" text-anchor="end">{pts[-1][0].strftime(f)}</text>')
    if L + 75 < x(peak[0]) < W - R - 75:
        o.append(f'<text x="{x(peak[0]):.1f}" y="{H - 6}" text-anchor="middle">{peak[0].strftime(f)}</text>')
    w = max(3.0, (W - L - R) / len(pts))
    o += [f'<rect x="{x(d) - w / 2:.1f}" y="{T}" width="{w:.1f}" height="{H - T - B}" fill="transparent"><title>{d}：{short(v)}{esc(s["unit"])}</title></rect>' for d, v in real]
    say = f'{s["title"]}：最高 {peak[0]} {short(peak[1])}{s["unit"]}，最近 {last[0]} {short(last[1])}{s["unit"]}'
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(say)}"><defs><linearGradient id="wash" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{COLORS[0]}" stop-opacity=".26"/><stop offset="1" stop-color="{COLORS[0]}" stop-opacity=".02"/></linearGradient></defs>{"".join(o)}</svg>'


def figure(s, W=300):
    """W 是图的画布宽，接近它在页面上的真实宽度，字才不会忽大忽小。"""
    word = lambda d, v: short(v) if v is not None else "数据出错，不用" if noisy(d, s["url"], monthly(s["points"])) else "没采到"
    nums = "".join(f"<div>{d}　{word(d, v)}</div>" for d, v in s["points"])
    how = "，看图估读，只看走势" if s["approx"] else ""
    say = "；".join(x for x in (yoy_text(s["points"]), s["note"]) if x)
    say = f'<p class="src">{esc(say)}</p>' if say else ""
    return (f'<figure class="fig"><figcaption>{esc(s["title"])}（{esc(s["unit"])}）</figcaption>{line(s, W)}{say}<p class="src">来源：<a href="{esc(s["url"])}" rel="noopener noreferrer">原图</a>{how}</p>'
            f'<details><summary>看数字</summary><div class="nums">{nums}</div></details></figure>')


def versus(s, W=300, phone=0):
    """今年和去年叠在一起：近 40 周，加上去年往后的 12 周。数据不满两年就不画。phone 是窄屏另画一张的宽度，字才不会缩得太小。"""
    v = [(d, x) for d, x in s["points"] if x is not None]
    end = v[-1][0]
    mine = [((d - end).days, x) for d, x in v if (end - d).days <= 280]
    last = [((d - end).days + 364, x) for d, x in v if -280 <= (d - end).days + 364 <= 84]
    m = monthly(s["points"])
    if s["approx"] or len(mine) < (4 if m else 20) or len(last) < (8 if m else 26) or not yoy(s["points"]):
        return ""
    say = "；".join(t for t in (yoy_text(s["points"]), after_text(s["points"])) if t)
    gap = 45 if m else 14
    pics = overlay(mine, last, end, W, say, "wide" if phone else "", gap) + (overlay(mine, last, end, phone, say, "slim", gap) if phone else "")
    key = f'<p class="vs"><span><i style="background:{COLORS[0]}"></i>今年</span><span><i style="background:#8492ab"></i>去年</span></p>'
    return f'<figure class="fig vsfig"><figcaption>今年对去年（{esc(s["title"].split("，")[0])}）</figcaption>{key}{pics}<p class="src">{esc(say)}</p></figure>'


def overlay(mine, last, end, W, say, cls="", gap=14):
    H, L, R, T, B = 190, 38, 14, 30, 22
    top = nice(max(x for _, x in mine + last))
    x = lambda n: L + (n + 280) / 364 * (W - L - R)
    y = lambda n: H - B - n / top * (H - T - B)

    def path(q, css):
        runs = [[q[0]]]  # 中间缺了一段就断开，不拿直线糊过去
        for a, b in zip(q, q[1:]):
            runs.append([b]) if b[0] - a[0] > gap else runs[-1].append(b)
        return "".join(f'<polyline points="{" ".join(f"{x(a):.1f},{y(b):.1f}" for a, b in (r if len(r) > 1 else r * 2))}" fill="none" {css} stroke-linejoin="round" stroke-linecap="round"/>' for r in runs)

    o = [f'<line x1="{L}" x2="{W - R}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#e2e8f2"/><text x="{L - 6}" y="{y(t) + 4:.1f}" text-anchor="end">{short(t)}</text>' for t in (0, top / 2, top)]
    o.append(f'<rect x="{x(0):.1f}" y="{T}" width="{x(84) - x(0):.1f}" height="{H - T - B}" fill="#fdf0dc" opacity=".7"/><line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="{T}" y2="{H - B}" stroke="#99570a" stroke-dasharray="3 3"/>')
    o.append(path(last, 'stroke="#8492ab" stroke-width="1.8"') + path(mine, f'stroke="{COLORS[0]}" stroke-width="2.6"'))
    o.append(f'<circle cx="{x(0):.1f}" cy="{y(mine[-1][1]):.1f}" r="5" fill="{COLORS[0]}" stroke="#fff" stroke-width="2.5"/>')
    o += [f'<text x="{x(n):.1f}" y="{H - 6}" text-anchor="{a}">{f"{(end + dt.timedelta(days=n)).year % 100} 年 " if n == -280 else ""}{(end + dt.timedelta(days=n)).month} 月</text>' for n, a in ((-280, "start"), (-140, "middle"), (0, "middle"), (84, "end"))]
    o.append(f'<text x="{x(0) + 6:.1f}" y="{T - 8}">去年这时往后</text>')
    return f'<svg{f" class={cls}" if cls else ""} viewBox="0 0 {W} {H}" role="img" aria-label="{esc(say)}">{"".join(o)}</svg>'


def donut(parts):
    """parts：[(名字, 百分数)]，最多 5 块，剩下的算「其他」。数字都写在图例里。"""
    parts = [(n, v) for n, v in parts[:5] if v > 0]
    rest = 100 - sum(v for _, v in parts)
    if rest >= 1:
        parts.append(("其他", rest))
    r, c, at, arcs, keys = 58, 2 * math.pi * 58, 0, [], []
    for i, (n, v) in enumerate(parts):
        col = REST if n == "其他" else COLORS[i]
        seg = v / 100 * c
        arcs.append(f'<circle cx="80" cy="80" r="{r}" fill="none" stroke="{col}" stroke-width="22" stroke-dasharray="{max(1, seg - 2):.2f} {c:.2f}" stroke-dashoffset="{-at:.2f}" transform="rotate(-90 80 80)"><title>{esc(n)} {v}%</title></circle>')
        keys.append(f'<li><i style="background:{col}"></i>{esc(n)}<b>{v}%</b></li>')
        at += seg
    say, big = "，".join(f"{n} {v}%" for n, v in parts), max(parts, key=lambda t: t[1])
    return f'<div class="fig donut"><svg viewBox="0 0 160 160" role="img" aria-label="{esc(say)}">{"".join(arcs)}<text class="k" x="80" y="84" text-anchor="middle">{big[1]}%</text><text x="80" y="102" text-anchor="middle">{esc(big[0])}</text></svg><ul>{"".join(keys)}</ul></div>'


def halves(rows, show=9):
    """rows：[(名字, 在涨的个数, 总数)]。中间竖线是一半，过半的才上色。后面的收起来。"""
    o = [
        f'<div{" class=hot" if up * 2 >= n else ""} title="{esc(k)}：{n} 个里 {up} 个在涨"><span>{esc(k)}</span><u><i style="width:{up / n * 100:.0f}%"></i></u><span>{up}/{n}</span></div>' for k, up, n in rows]
    rest = f'<details><summary>看其余 {len(o) - show} 类</summary><div class="rows">{"".join(o[show:])}</div></details>' if len(o) > show + 2 else ""
    return f'<div class="rows">{"".join(o[:show] if rest else o)}</div>{rest}'


def iso(market):
    m = str(market or "").strip()
    return m if re.fullmatch(r"[A-Z]{2}", m) else COUNTRY.get(m, "")


def host(url):
    h = (urlsplit(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def doors(term="", landing="", market="US", extra=()):
    """「自己点开看」的入口：[(文字, 网址)]。term 是 2 到 4 个词的英文品名。"""
    c, o = iso(market), [(x["text"], x["url"]) for x in extra if str(x.get("url", "")).startswith("http")]
    if landing:
        o.append(("落地页", landing))
        if not any(host(landing).startswith(m) or "." + m in host(landing) for m in MALLS):
            o.append(("Google 广告", f"https://adstransparency.google.com/?region={c or 'anywhere'}&domain={host(landing)}"))
    if term:
        q = quote(term)
        o += [("TikTok 视频", "https://www.tiktok.com/tag/" + re.sub(r"[^a-z0-9]", "", term.lower())),
              ("Meta 广告", f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country={c or 'ALL'}&media_type=all&search_type=keyword_exact_phrase&q=%22{q}%22"),
              ("搜索热度", f"https://trends.google.com/explore?date=today%205-y{'&geo=' + c if c else ''}&q={q}")]
    return list({u: (t, u) for t, u in o}.values())


def door_html(ds):
    return '<div class="go2">' + "".join(f'<a href="{esc(u)}" rel="noopener noreferrer">{icon(t)}{esc(t)}</a>' for t, u in ds) + "</div>" if ds else ""


def door_icons(ds):
    """只有图标的入口，给榜单用。鼠标停住和读屏都有文字。"""
    return '<div class="ic">' + "".join(f'<a href="{esc(u)}" title="{esc(t)}" aria-label="{esc(t)}" rel="noopener noreferrer">{icon(t)}</a>' for t, u in ds) + "</div>"


def door_text(ds):
    return "｜".join(f"[{t}]({u})" for t, u in ds)


def bend(v, n=48):
    """把一串数压成 n 个点、0 到 1，抹平毛刺，当封面线条用。"""
    v = [x for x in v if x is not None]
    top = max(v) or 1
    k = [i * (len(v) - 1) / (n - 1) for i in range(n)]
    v = [(v[int(i)] * (1 - i % 1) + v[min(int(i) + 1, len(v) - 1)] * (i % 1)) / top for i in k]
    for _ in range(2):
        v = [(v[max(0, i - 1)] + 2 * v[i] + v[min(n - 1, i + 1)]) / 4 for i in range(n)]
    return v


def art(curves):
    """封面右侧的线条。每一束是一条真实曲线，从平到满叠 16 层，只作装饰，不带刻度。"""
    o, c = [], [bend(x) for x in curves if sum(v is not None for v in x) > 4][:4]
    tall = 330 / max(1, len(c)) + 20
    for j, v in enumerate(c):
        base = 400 - (len(c) - 1 - j) * 330 / max(1, len(c))
        for k in range(16):
            q = [(i * 720 / (len(v) - 1), base - k * 1.6 - y * tall * k / 15) for i, y in enumerate(v)]
            d = f"M{q[0][0]:.0f} {q[0][1]:.0f}" + "".join(f"Q{a[0]:.0f} {a[1]:.0f} {(a[0] + b[0]) / 2:.0f} {(a[1] + b[1]) / 2:.0f}" for a, b in zip(q[1:], q[2:])) + f"L{q[-1][0]:.0f} {q[-1][1]:.0f}"
            o.append(f'<path d="{d}" stroke="{WAVES[j]}" stroke-width="{2.2 if k == 15 else 1}" opacity="{.14 + .055 * k:.2f}"/>')
    return f'<svg class="art" viewBox="0 0 720 420" preserveAspectRatio="none" aria-hidden="true" fill="none">{"".join(o)}</svg>' if o else ""


def hero(kind, meta, title, lead="", stats=(), curves=(), over="", badge=None):
    """深色封面：先给结论，再给两三个数。stats：[(数, 说明)]，数由脚本算。"""
    top = f'<span class="badge {badge[1]}">{esc(badge[0])}</span>' if badge else ""
    s = "".join(f"<div><b>{esc(a)}</b><span>{esc(b)}</span></div>" for a, b in stats)
    return (f'<header class="hero">{art(curves)}<div class="wrap"><div class="brand"><svg viewBox="0 0 44 28" fill="#91d9ff" aria-hidden="true"><path d="M0 28L12 2h8L8 28zM12 28L24 2h8L20 28zM24 28L36 2h8L32 28z"/></svg><b>{esc(kind)}</b><span>{esc(meta)}</span></div>'
            f'{top}<h1>{f"<small>{esc(over)}</small>" if over else ""}{esc(title)}</h1>{f"""<p class="lead">{esc(lead)}</p>""" if lead else ""}{f"""<div class="stats">{s}</div>""" if s else ""}</div></header>')


def shell(title, head, body, css=""):
    return f'<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><style>{STYLE}{css}</style></head><body>{head}<main class="wrap">{body}</main></body></html>'
