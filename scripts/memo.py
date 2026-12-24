#!/usr/bin/env python3
"""交稿前检查一份 markdown 能不能原样转发给别人。只用标准库，不联网。

  python3 memo.py 简报.md               # 「XX 在哪些区域火、素材怎样」的市场简报
  python3 memo.py 研究.md --kind 研究    # 爆品研究、趋势稿
  python3 memo.py --money 29.99 --cost 4.5 --duty 0.402 --inbound 1.8 --ship 6 --fee 0.06 --commission 0.12 --refund 0.1,0.2   # 每单剩多少

退出码：0 可以发；2 有要改的。它只查格式、出处和对内的话，数字真不真要你自己点开看过。
"""
import argparse
import datetime as dt
import re
import sys

from card import HYPE, size

LINK = r"\[([^\]]+)\]\((https?://[^)\s]+)\)"
GOODS = r"https?://[^)\s]*/(?:view/product|tiktok-shop/product|products?|dp|ip|itm|p)/[^)\s]*|https?://[^)\s]*/ads/library/\?id=\d+"
PRICE = r"(?:US\$|\$|€|£|¥)\s?\d|\d(?:\.\d+)?\s*(?:美元|欧元|英镑|比索|日元|泰铢|雷亚尔|人民币)"
SPAN = r"近\s*\d+\s*天|近一?周|日销|每天"
# 对内的话：思考过程、来源标签、工具名、没查成的说明
INSIDE = (("我", r"我(?!们|国)"), ("对话里的话", r"换你|问你|告诉你|你给的|你可以"), ("可能错在哪", r"可能错|也许错|不一定对"), ("查的过程", r"没查成|没读到|读不到|打不开|验证码|重试|试了|搜到的|看到的」|自带的"),
          ("改稿的过程", r"上一版|更正|改成了|原来写|第一版|待确认|待补|TODO"), ("工具名", r"跑脚本|脚本(?:算|说|打|给|退|会)|工单|(?<![A-Za-z])(?:Skill|Agent|Claude|Codex|Gemini|ChatGPT)(?![A-Za-z])"))
STAGE = "上升|高位|回升|回落|退潮|看不清|关注度"
BLOCKS = (("核心结论", "核心结论|结论"), ("哪些市场在火", "市场"), ("谁在买、在意什么", "谁在买|买家|用户"), ("竞品卖多少钱", "竞品|价格"), ("什么素材跑得好", "素材"), ("建议怎么做", "怎么做|打法|建议"), ("风险", "风险"))


def plain(s):
    """去掉链接网址和强调符号，只留读者看到的字。"""
    return re.sub(r"</?u>|[*`]", "", re.sub(LINK, r"\1", s))


def cut(md, level=2):
    """按标题切成 [(标题, 正文)]，标题前面的算 ("", 正文)。只认正好这一级的，更高一级的也会断开。"""
    out, name, body = [], "", []
    for x in md.splitlines():
        m = re.match(r"(#{1,6})\s+(.*)", x)
        if m and len(m[1]) <= level:
            out.append((name, "\n".join(body)))
            name, body = (m[2].strip(), []) if len(m[1]) == level else ("", [])
        else:
            body.append(x)
    return out + [(name, "\n".join(body))]


def table(body):
    """正文里第一张表：（表头，每行的格子）。"""
    ls = [x.strip() for x in body.splitlines()]
    for i, x in enumerate(ls[:-1]):
        if x.startswith("|") and re.fullmatch(r"\|[\s:|-]+\|?", ls[i + 1]):
            cells = lambda y: [c.strip() for c in y.strip("|").split("|")]
            rows = []
            for y in ls[i + 2:]:
                if not y.startswith("|"):
                    break
                rows.append(cells(y))
            return cells(x), rows
    return [], []


def concrete(md):
    """研究稿写的是不是具体的货。只写「长袍」「半头套」这种类别的，退回去。"""
    parts = [(h, b) for h, b in cut(md) if re.search("机会|潜力|推荐|主推|先查|值得", h)]
    if not parts:
        if re.search("没找到|没有值得", md):
            return []
        parts = [("全文", md)]
    e = []
    for h, b in parts:
        items = [(n, t) for n, t in cut(b, 3) if n] or [(h, b)]
        for n, t in items:
            miss = [zh for zh, ok in (("具体商品的链接（单品页、落地页或广告）", re.search(GOODS, t)), ("价格", re.search(PRICE, t)), ("最近卖多少或搜索曲线", re.search(SPAN + r"|trends\.google\.|!\[[^\]]*\]\([^)]*\.txt", t))) if not ok]
            if miss:
                e.append(f"「{plain(n)[:24]}」缺：{'、'.join(miss)}。只写一类货，读的人没法去查，也没法下单")
    return e


def clean(md):
    """对内的话、喊口号的词、没清干净的占位，发给别人之前都要去掉。"""
    e, text = [], plain(re.sub(r"^\|.*\|$", lambda m: m[0], md, flags=re.M))
    for zh, pat in INSIDE:
        hit = [m for m in re.finditer(pat, text)]
        if hit:
            a = hit[0].start()
            e.append(f"有对内的话（{zh}）{len(hit)} 处，例如「{text[max(0, a - 8):a + 12].strip()}」。没查到的收进结尾的「数据范围」，其余删掉".replace("\n", " "))
    e += [f"不要写「{w}」" for w in HYPE if w in text]
    if re.search(r"[{}【】]|/Users/|file://", text):
        e.append("有没填的占位符，或本机的文件路径")
    if re.search(r"<(?!/?u>)[a-zA-Z/][^>]*>", md):
        e.append("有 HTML 标签，换个地方打开就乱，只用标题、列表、表格、引用、粗体和链接")
    bare = [u for u in re.findall(r"(?<!\()https?://[^\s)>|，。]+", re.sub(LINK, "", md))]
    if bare:
        e.append(f"有 {len(bare)} 个光秃秃的网址，写成 [说明](网址)")
    return e


def brief(md, today=None):
    """市场简报的六块、出处和阶段。"""
    e, today = clean(md), today or dt.date.today()
    lines = [x for x in md.splitlines() if x.strip()]
    m = re.fullmatch(r"#\s+.+｜(\d{4}-\d\d-\d\d)", lines[0]) if lines else None
    if not m:
        e.append("第一行写成「# 品名海外市场简报｜YYYY-MM-DD」")
    elif not 0 <= (today - dt.date.fromisoformat(m[1])).days <= 31:
        e.append(f"标题的日期 {m[1]} 不是最近一个月的，重查再发")
    head = md.split("\n## ")[0]
    if not re.search(r"^>.*数据截至", head, re.M):
        e.append("开头要有一段引用块，写数据截至哪天、币种、销量是第三方估算")
    if re.search("搜索指数|搜索热度", md) and not re.search("不做跨市场比较|不能跨市场|只看本市场", head):
        e.append("用了搜索热度，开头要写明：各市场以自己的最高点为 100，不做跨市场比较")
    if not lines or not lines[-1].startswith(">") or not re.search("数据范围|未覆盖", lines[-1]):
        e.append("最后一段用引用块写「数据范围」：哪些平台、市场没覆盖")

    secs, at = cut(md)[1:], -1
    got = {}
    for zh, pat in BLOCKS:
        i = next((i for i, (h, _) in enumerate(secs) if i > at and re.search(pat, h)), None)
        if i is None:
            e.append(f"缺「{zh}」这一块，或顺序不对。固定顺序：{'、'.join(b[0] for b in BLOCKS)}")
            continue
        at, got[zh] = i, secs[i][1]

    n = [x for x in got.get("核心结论", "").splitlines() if re.match(r"[-*]\s", x)]
    if "核心结论" in got and not 3 <= len(n) <= 5:
        e.append(f"核心结论写 3 到 5 条，现在 {len(n)} 条")
    e += [f"核心结论太长，一条 70 字内：{plain(x)[:20]}…" for x in n if size(plain(x)) > 72]

    for zh, least, need in (("哪些市场在火", 3, "阶段"), ("竞品卖多少钱", 3, "价格"), ("什么素材跑得好", 3, "")):
        if zh not in got:
            continue
        h, rows = table(got[zh])
        if len(rows) < least:
            e.append(f"「{zh}」要有一张表，至少 {least} 行")
        if need and rows and not any(need in c for c in h):
            e.append(f"「{zh}」的表缺「{need}」这一列")
        e += [f"「{zh}」第 {i} 行（{plain(r[0])[:14]}）没有能点开的链接" for i, r in enumerate(rows, 1) if not re.search(LINK, " ".join(r))]
        if zh == "哪些市场在火" and any("阶段" in c for c in h):
            k = next(i for i, c in enumerate(h) if "阶段" in c)
            e += [f"「{plain(r[0])[:14]}」的阶段只能用：{STAGE.replace('|', '、')}" for r in rows if len(r) > k and not re.search(STAGE, r[k])]
        if zh == "竞品卖多少钱" and any("价格" in c for c in h):
            k = next(i for i, c in enumerate(h) if "价格" in c)
            e += [f"「{plain(r[min(1, len(r) - 1)])[:20]}」没写价格" for r in rows if len(r) > k and not re.search(r"\d", r[k])]
        if zh == "什么素材跑得好" and any("播放" in c for c in h):
            if not any(re.search("发布|日期", c) for c in h):
                e.append("写了播放量，就要有发布日期那一列，不然看不出是不是最近的")
            if not re.search("不代表成交|不等于销量|不代表销量", md):
                e.append("写了播放量，要注明播放不代表成交")

    for zh in ("哪些市场在火", "谁在买、在意什么"):
        for x in got.get(zh, "").splitlines():
            if re.match(r"\s*[-*]\s", x) and re.search(r"\d[\d,.]*\s*(?:%|万|亿|倍|件|条)", plain(x)) and not re.search(LINK, x):
                e.append(f"这个数没有出处：{plain(x).strip()[:30]}…")
    do = got.get("建议怎么做", "")
    if do:
        if re.search(r"每单|利润|毛利", do) and "假设" not in do:
            e.append("写了利润，就要写明成本是假设的、按什么假设")
        if not re.search("低于|暂停|停止|不及格|通过标准|未达", do):
            e.append("建议里要有一条停手线：哪天看到什么数就不做了")
        e += [f"安全线不能自己定：「{plain(x).strip()[:36]}…」。温度、电流、承重这类数，附上标准或检测报告的链接；没有就写「要工厂给第三方检测报告」" for x in do.splitlines()
              if re.search(r"\d\s*(?:°\s*[CF]|℃|℉|摄氏度|华氏度|毫安|mA\b|公斤力|伏)", plain(x)) and re.search("不超过|不高于|不低于|以内|以下|上限|达标|合格|通过", plain(x)) and not re.search(LINK, x)]
        thin = [float(x) for x in re.findall(r"花[到满]\s*(?:US)?\$\s*(\d+(?:\.\d+)?)", plain(do))]
        if thin and min(thin) < 10:
            e.append(f"停手线写花到 ${min(thin):g}，这点钱买不到能看的数。每单剩得这么少，就写「不投付费」，先改卖法")
        if not re.search(r"\d+\s*月\s*\d+\s*日", do):
            e.append("建议里要有日期，不要只写「节后」「尽快」")
    if size(plain(md)) > 5200:
        e.append(f"太长（约 {size(plain(md)):.0f} 字），压到 5,200 字内，对方要能一次看完")
    return e


def account(o):
    """每单剩多少，几档退款率一起算。退掉的单按货和运费都收不回来算。"""
    try:
        back = [float(x) for x in o.refund.split(",")]
    except ValueError:
        back = [-1]
    if o.money <= 0 or o.cost is None or o.ship is None or any(not 0 <= x < 1 for x in back + [o.fee, o.commission]) or not 0 <= o.duty < 3 or min(o.cost, o.inbound, o.ship) < 0:
        print("要有 --money 售价、--cost 出厂价、--ship 寄给买家；--duty、--fee、--commission、--refund 写小数，例如 0.25", file=sys.stderr)
        return 2
    landed = o.cost * (1 + o.duty) + o.inbound
    left = [o.money * (1 - o.fee - o.commission - x) - landed - o.ship for x in back]
    print("| 售价 | " + " | ".join(f"退款 {x:.0%}" for x in back) + " |\n|---:|" + "---:|" * len(back) + f"\n| {o.money:g} | " + " | ".join(f"{x:.2f}" for x in left) + " |")
    print(f"\n> 每单剩余金额，没算广告费。按假设成本测算：出厂价 {o.cost:g}，关税按出厂价 {o.duty:.1%}，头程 {o.inbound:g}，寄给买家 {o.ship:g}，平台和支付费率 {o.fee:.0%}" + (f"，达人佣金 {o.commission:.0%}" if o.commission else ""))
    low = min(left)
    if low <= 0:
        print(f"\n注意：退款 {back[left.index(low)]:.0%} 时每单亏 {-low:.2f}，还没算广告费。这个卖法站不住：稿子里写「不投付费」，再给出换套装、提价或换供货方式后的新算法。")
    else:
        print(f"\n一条素材的停手线是保本价的 3 倍：花到 {3 * low:.2f} 一单没出就停。只花到一单的钱就停，看不出好坏。")
    return 0


def main():
    p = argparse.ArgumentParser(description="检查一份 markdown 能不能原样转发")
    p.add_argument("file", nargs="?")
    p.add_argument("--money", type=float, help="售价。给了它就只算账，不检查稿子")
    p.add_argument("--refund", default="0.1", help="退款率，几档用逗号隔开")
    for k, v in (("cost", None), ("duty", 0), ("inbound", 0), ("ship", None), ("fee", .06), ("commission", 0)):
        p.add_argument("--" + k, type=float, default=v)
    p.add_argument("--kind", choices=("区域", "研究"), default="区域")
    o = p.parse_args()
    if o.money is not None:
        return account(o)
    if not o.file:
        p.error("要给一份 markdown，或者用 --money 算账")
    try:
        with open(o.file, encoding="utf-8") as f:
            md = f.read()
    except OSError as x:
        print(f"读不了：{x}", file=sys.stderr)
        return 2
    e = brief(md) if o.kind == "区域" else clean(md) + concrete(md)
    if e:
        print("还不能发，先改这些：\n- " + "\n- ".join(e), file=sys.stderr)
        return 2
    print(f"可以发：{o.file}（约 {size(plain(md)):.0f} 字，{len(re.findall(LINK, md))} 个链接）。聊天里只给文件和一两句话，不要把正文再贴一遍。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
