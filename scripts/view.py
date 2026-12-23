"""图和跳转链接：折线、环形、横条，以及「自己点开看」的入口。只用标准库，输出内联 SVG，不联网。"""
import datetime as dt
import html
import math
import os
import re
from urllib.parse import quote, urlsplit

COLORS = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")
REST = "#b9b1a4"
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
COUNTRY = {"美国": "US", "英国": "GB", "加拿大": "CA", "澳大利亚": "AU", "墨西哥": "MX", "巴西": "BR", "印尼": "ID", "泰国": "TH", "越南": "VN", "菲律宾": "PH", "马来西亚": "MY"}
MALLS = ("amazon.", "tiktok.", "walmart.", "etsy.", "ebay.", "temu.", "facebook.", "instagram.", "aliexpress.", "target.", "shein.", "amzn.", "bit.ly", "shorturl.", "linktr.ee")

STYLE = """.fig{margin:14px 0 0}.fig figcaption{font-size:14px;font-weight:600}.fig svg{display:block;width:100%;max-width:400px;height:auto;margin:6px 0 2px}.fig text{font:12px -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;fill:var(--mute)}.fig text.k{fill:var(--ink);font-weight:600}
details{font-size:13px;color:var(--mute);margin-top:4px}summary{cursor:pointer}.nums{max-height:220px;overflow:auto;columns:2;font-variant-numeric:tabular-nums}.nums div{break-inside:avoid}
.donut{display:flex;flex-wrap:wrap;gap:8px 24px;align-items:center}.donut svg{width:150px;margin:6px 0}.donut ul{list-style:none;padding:0;font-size:14px;flex:1;min-width:210px}.donut li{display:flex;gap:8px;align-items:center;margin:0}.donut li b{margin-left:auto}.donut li i{width:10px;height:10px;border-radius:2px;flex:none}
.rows{font-size:14px;margin-top:8px}.rows div{display:grid;grid-template-columns:5.6em 1fr 3.6em;gap:10px;align-items:center;padding:2px 0}.rows span:last-child{text-align:right;font-variant-numeric:tabular-nums}.rows u{display:block;height:10px;background:linear-gradient(var(--line),var(--line)) 50% 0/1.5px 100% no-repeat;text-decoration:none}.rows u i{display:block;height:10px;border-radius:0 4px 4px 0;background:#b9b1a4;min-width:2px}.rows .hot i{background:#257de0}.rows .hot span:first-child{font-weight:600}
.go2{margin-top:6px;font-size:13px;display:flex;flex-wrap:wrap;gap:4px 14px}"""


def esc(s):
    return html.escape(str(s), quote=True)


def read_table(raw):
    """Google Trends 页面里的数字表：「Dec 19, 2021 → 12」或「2021年12月19日 → 12」。"""
    raw = re.sub("[\u200b-\u200f\u202a-\u202e\u2066-\u2069]", "", raw)
    out = {}
    for m in re.finditer(r"([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})[\s|,]+(<\s?1|\d+)", raw):
        if m[1] in MONTHS:
            out[dt.date(int(m[3]), MONTHS[m[1]], int(m[2]))] = 0 if m[4][0] == "<" else int(m[4])
    for m in re.finditer(r"(\d{4})年(\d{1,2})月(\d{1,2})日[\s|,]+(<\s?1|\d+)", raw):
        out[dt.date(int(m[1]), int(m[2]), int(m[3]))] = 0 if m[4][0] == "<" else int(m[4])
    return sorted(out.items())


def series(s, base=".", today=None):
    """一条曲线。数字三选一：file（页面数字表存成的 txt）、from + values（每天一个，没有的写 null）、points（[[日期, 数], …]）。有错抛 ValueError。"""
    if not isinstance(s, dict):
        raise ValueError("曲线要写成对象")
    for k in ("title", "unit"):
        if not s.get(k):
            raise ValueError(f"曲线缺 {k}")
    if not str(s.get("url", "")).startswith("http"):
        raise ValueError(f"曲线「{s['title']}」要有能点开的 url")
    try:
        if s.get("file"):
            with open(os.path.join(base, s["file"]), encoding="utf-8") as f:
                pts = read_table(f.read())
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
    if sum(v is not None for _, v in pts) < 5:
        raise ValueError(f"曲线「{s['title']}」不到 5 个数，画不成趋势，直接写成文字")
    return dict(title=s["title"], unit=s["unit"], url=s["url"], approx=bool(s.get("approx")), note=str(s.get("note") or ""), points=pts)


def yoy(pts):
    """最近 4 周平均和去年同期 4 周平均，不满一年返回 None。季节货看这个，不看环比。"""
    v = [(d, x) for d, x in pts if x is not None]
    if not v:
        return None
    end, m = v[-1][0], dt.timedelta(days=28)
    old = end - dt.timedelta(days=364)
    now, was = [x for d, x in v if d > end - m], [x for d, x in v if old - m < d <= old]
    return (round(sum(now) / len(now)), round(sum(was) / len(was))) if len(now) >= 3 and len(was) >= 3 else None


def yoy_text(pts):
    y = yoy(pts)
    return f"最近 4 周平均 {y[0]}，去年同期 {y[1]}" if y else ""


def nice(v):
    p = 10 ** math.floor(math.log10(v)) if v > 0 else 1
    return next(m * p for m in (1, 2, 2.5, 5, 10) if m * p >= v) if v > 0 else 1


def short(v):
    return f"{v / 10000:g} 万" if v >= 10000 else f"{v:,.0f}" if v == int(v) else f"{v:g}"


def line(s):
    """单条折线。只标最高点和最近一点，其余看悬停或「看数字」。"""
    pts = s["points"]
    real = [(d, v) for d, v in pts if v is not None]
    W, H, L, R, T, B = 360, 160, 46, 46, 22, 24
    top, a, b = nice(max(v for _, v in real)), pts[0][0].toordinal(), pts[-1][0].toordinal()
    x = lambda d: L + (d.toordinal() - a) / max(1, b - a) * (W - L - R)
    y = lambda v: H - B - v / top * (H - T - B)
    o = [f'<line x1="{L}" x2="{W - R}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#e2dbcf"/><text x="{L - 6}" y="{y(t) + 4:.1f}" text-anchor="end">{short(t)}</text>' for t in (0, top / 2, top)]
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
        o.append(f'<polygon points="{r[0][0]:.1f},{y(0):.1f} {p} {r[-1][0]:.1f},{y(0):.1f}" fill="{COLORS[0]}" opacity=".1"/><polyline points="{p}" fill="none" stroke="{COLORS[0]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    peak, last = max(real, key=lambda t: t[1]), real[-1]
    for d, v in dict.fromkeys([peak, last]):  # 最近一点的数写在右边，不压线
        at = f'x="{x(d) + 8:.1f}" y="{y(v) + 4:.1f}"' if d == last[0] else f'x="{x(d):.1f}" y="{y(v) - 9:.1f}" text-anchor="middle"'
        o.append(f'<circle cx="{x(d):.1f}" cy="{y(v):.1f}" r="4" fill="{COLORS[0]}" stroke="#fffdf8" stroke-width="2"/><text class="k" {at}>{short(v)}</text>')
    f = "%Y-%m" if b - a > 400 else "%m-%d"
    o.append(f'<text x="{L}" y="{H - 6}">{pts[0][0].strftime(f)}</text><text x="{W - R}" y="{H - 6}" text-anchor="end">{pts[-1][0].strftime(f)}</text>')
    if L + 60 < x(peak[0]) < W - R - 60:
        o.append(f'<text x="{x(peak[0]):.1f}" y="{H - 6}" text-anchor="middle">{peak[0].strftime(f)}</text>')
    w = max(3.0, (W - L - R) / len(pts))
    o += [f'<rect x="{x(d) - w / 2:.1f}" y="{T}" width="{w:.1f}" height="{H - T - B}" fill="transparent"><title>{d}：{short(v)}{esc(s["unit"])}</title></rect>' for d, v in real]
    say = f'{s["title"]}：最高 {peak[0]} {short(peak[1])}{s["unit"]}，最近 {last[0]} {short(last[1])}{s["unit"]}'
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(say)}">{"".join(o)}</svg>'


def figure(s):
    nums = "".join(f"<div>{d}　{'没采到' if v is None else short(v)}</div>" for d, v in s["points"])
    how = "，看图估读，只看走势" if s["approx"] else ""
    say = "；".join(x for x in (yoy_text(s["points"]), s["note"]) if x)
    say = f'<p class="src">{esc(say)}</p>' if say else ""
    return (f'<figure class="fig"><figcaption>{esc(s["title"])}（{esc(s["unit"])}）</figcaption>{line(s)}{say}<p class="src">来源：<a href="{esc(s["url"])}" rel="noopener noreferrer">原图</a>{how}</p>'
            f'<details><summary>看数字</summary><div class="nums">{nums}</div></details></figure>')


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
        arcs.append(f'<circle cx="80" cy="80" r="{r}" fill="none" stroke="{col}" stroke-width="26" stroke-dasharray="{max(1, seg - 2):.2f} {c:.2f}" stroke-dashoffset="{-at:.2f}" transform="rotate(-90 80 80)"><title>{esc(n)} {v}%</title></circle>')
        keys.append(f'<li><i style="background:{col}"></i>{esc(n)}<b>{v}%</b></li>')
        at += seg
    say = "，".join(f"{n} {v}%" for n, v in parts)
    return f'<div class="fig donut"><svg viewBox="0 0 160 160" role="img" aria-label="{esc(say)}">{"".join(arcs)}</svg><ul>{"".join(keys)}</ul></div>'


def halves(rows):
    """rows：[(名字, 在涨的个数, 总数)]。中间竖线是一半，过半的才上色。"""
    return '<div class="rows">' + "".join(
        f'<div{" class=hot" if up * 2 >= n else ""} title="{esc(k)}：{n} 个里 {up} 个在涨"><span>{esc(k)}</span><u><i style="width:{up / n * 100:.0f}%"></i></u><span>{up}/{n}</span></div>' for k, up, n in rows) + "</div>"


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
              ("搜索热度", f"https://trends.google.com/trends/explore?date=today%205-y{'&geo=' + c if c else ''}&q={q}")]
    return list({u: (t, u) for t, u in o}.values())


def door_html(ds):
    return '<div class="go2">' + "".join(f'<a href="{esc(u)}" rel="noopener noreferrer">{esc(t)}</a>' for t, u in ds) + "</div>" if ds else ""


def door_text(ds):
    return "｜".join(f"[{t}]({u})" for t, u in ds)
