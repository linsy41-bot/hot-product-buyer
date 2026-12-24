[简体中文](README.md) · **English**　 /　 [Install](#install-with-one-sentence) · [How it answers](#how-it-answers) · [Samples](#samples) · [What to ask](#what-to-ask) · [Sources](#sources) · [FAQ](#faq) · [MIT](LICENSE)

![Hot Product Buyer. See what sells. Check if you can afford to run it.](assets/cover.en.svg)

**Ask "can I sell press-on nails?" and you get a launch room: the most you can lose, the day to stop, and what to film.** Change the price and the verdict changes with it. [Try it](https://linsy41-bot.github.io/hot-product-buyer/examples/real_press-on-nails_2026-12-23/room.html)

<a href="https://linsy41-bot.github.io/hot-product-buyer/examples/real_press-on-nails_2026-12-23/room.html"><picture><source srcset="assets/room-phone.gif" media="(max-width: 640px)"><img src="assets/room.gif" alt="The money desk of a launch room. Dragging the price from 29.99 to 18 dollars turns 5.45 dollars of profit per order into a 2.82 dollar loss, and the verdict from green to red"></picture></a>

> Factory price, duty, freight and postage in the sample are assumptions, and no real money has tested it yet. Put in your own quotes before you trust the verdict

**Hot Product Buyer** is an agent skill for people who pick products and run their own ads. It reads public pages only and tells you what is selling, who keeps paying to advertise it and whether you can afford to sell it. Works in Codex and Claude Code. Reports are written in Chinese.

## Install with one sentence

You need one of these. **A plain chat website cannot install it**

- **Codex**, OpenAI's desktop assistant. Any ChatGPT account works, including Free. [Download](https://learn.chatgpt.com/codex/app)
- **Claude Code**, inside the Claude desktop app. Needs a paid plan. [Download](https://claude.com/download)

Open it and send this. On a phone, [copy it from the web page](https://linsy41-bot.github.io/hot-product-buyer/#install)

```text
Open https://github.com/linsy41-bot/hot-product-buyer
and install this skill for me
```

Allow network access and writing to the skills folder when it asks. Then open a new session and ask `用爆款买手，穿戴甲能不能做？` with your own product in place of 穿戴甲 (press-on nails).

<details>
<summary>Steps for the agent, or for a manual install</summary>

1. Put the whole repository in the skills folder. The folder name must be `hot-product-buyer`

   ```sh
   # Codex
   git clone https://github.com/linsy41-bot/hot-product-buyer.git ~/.agents/skills/hot-product-buyer
   # Claude Code
   git clone https://github.com/linsy41-bot/hot-product-buyer.git ~/.claude/skills/hot-product-buyer
   ```

2. Without git, download the [ZIP](https://github.com/linsy41-bot/hot-product-buyer/archive/refs/heads/main.zip) and rename `hot-product-buyer-main` to `hot-product-buyer`
3. If it is already installed, run `git pull` in that folder. If it was not installed with git, move the old folder away first
4. If you cannot write there, ask the user for permission. Do not install it somewhere else
5. Check that `SKILL.md` sits directly inside `hot-product-buyer`, then run `python3 -m unittest` in `scripts/`
6. Tell the user to open a new session

</details>

> Python 3 standard library only, no API key, and the skill itself is free


---

## How it answers

Real questions, asked on 2026-12-23 with V0.8. Answers are trimmed, numbers are unchanged. Asking "can I run ads for this?" now opens a launch room instead. The pictures are in Chinese because the skill replies in Chinese

<p align="center">
  <a href="assets/chat-3.png"><img src="assets/chat-3.png" width="400" alt="Can I run ads for a foot massager at 59.99 dollars? Not now, look again after the holidays. Search fell from 91 to 36 two weeks after last Christmas, Walmart sells a similar one at the same price, and break-even ad cost is 23.79 dollars per order"></a>
  <a href="assets/chat-5.png"><img src="assets/chat-5.png" width="400" alt="Break down this ad and give me 3 scripts I can shoot. Copy how they test, not their line. 27 of 29 ads keep the same text and only change the video. Three faceless scripts follow"></a>
</p>

- **First picture**: a foot massager at $59.99. Verdict: not now. Search fell from 91 to 36 two weeks after last Christmas, and Walmart sells a similar one at the same price
- **Second picture**: an ad teardown. 27 of 29 ads keep the same text and only change the video. It adds 3 scripts you can shoot with a phone

<details>
<summary>Three more: this week, this month, growing or seasonal</summary>

<p align="center">
  <a href="assets/chat-1.png"><img src="assets/chat-1.png" width="400" alt="What is hot in the US this week? Beauty and shapewear sell the most, gift products are already falling"></a>
  <a href="assets/chat-2.png"><img src="assets/chat-2.png" width="400" alt="Show me this month's report and how sellers advertise. Christmas inflated the chart. Of the top 50, 21 still sell and 10 lost more than half"></a>
  <a href="assets/chat-4.png"><img src="assets/chat-4.png" width="400" alt="Is the knee massager growing or seasonal? Seasonal. Do not stock up"></a>
</p>

</details>


---

## Samples

[![Real screenshots of a weekly report, a product card and a 7-day Top 10](assets/preview.png)](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)

- [**Launch room, press-on nails, 2026-12-23**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_press-on-nails_2026-12-23/room.html): spend $1,657 to find out, do not expect this batch to pay. Skip the $80 kit for now
- [**Weekly report, 2026-12-23**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)
- [**Monthly report, Nov 19 to Dec 18**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_monthly_2026-12-18/report.html): gift products fell before Christmas. Five products opened up to show how sellers advertise
- [**Product card, car seat gap filler**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_seat-gap-filler/card.html): one seller has run ads for 903 days, but patents are in the way and search is no higher than last year, so the verdict is watch
- The lines on each cover are that issue's real search curves. No search data, no lines


---

## What you get

| Say this | You get |
|---|---|
| `Can I sell press-on nails? How would you do it?` | **Launch room**: the most you can lose, when to stop, when the goods land. Change a price and it recalculates. Comes with a supplier RFQ, creator message, shot lists and a calendar (in Chinese, with English copy) |
| `Which countries want heating pad belts? How are the ads doing?` | **Market brief**: which country first, what buyers complain about, rival prices, what to film. One markdown file you can forward (in Chinese) |
| `出一份本周爆品周报` | **Weekly report** with Top 10, picks, category moves and this year against last |
| `出一份这个月的爆品月报` | **Monthly report** on what still sells, what faded and how sellers advertise |
| `seat gap filler 为什么火？` | **Product card** with test, watch or skip, plus evidence and break-even |
| `拆一下这条广告，给我 3 条脚本` | **Ad scripts** based on rival ads, with a 3-day test plan |


---

## How it works

<p align="center"><img src="assets/flow.en.svg" width="560" alt="A real case. Is a seat gap filler worth ad money? Ads, purchases, search and risk are checked, scripts review them, and the verdict is watch"></p>

**This is how one product card is made.** A launch room adds the money, the calendar and the files on top:

- **Money before buzz**　Months of continuous ad spend say more than one viral video
- **No buyers, no "test" verdict**　It needs sales of this exact product within 30 days. Total ratings and similar products do not count
- **Scripts fill the numbers**　If the model edits or invents a unit count, the report will not render
- **Unquoted costs are marked as assumed**　Until you have real quotes, the verdict stops at a small test
- **Trends compare with last year**　A holiday spike does not count as growth
- **One seller counts once**　Several pages run by the same seller are merged

<details>
<summary>All steps</summary>

![You ask, it checks four things, scripts gate the result, you get a report](assets/flow-full.en.svg)

</details>


---

## What to ask

| Question | What the answer covers |
|---|---|
| **Can I sell this** | Which offer works, the most you can lose, the day to stop, 3 shot lists, a supplier RFQ and a creator message. Launch room |
| **Where is it hot** | Rising or fading in each market, price range, common complaints, 3 scripts, the number that tells you to stop. Market brief |
| **What sells for a holiday** | Which weeks peaked in past years, the last day to order, named products and their risks. Research note |
| **Which ad do I stop** | Paste your ad numbers. Stop, keep, hold or add money, ad by ad. After 10 orders it uses your own cost per order |
| **What is hot now** | Units, average and list price, can you follow it. Top 10 bars with links to videos and ads |
| **How was this month** | How much heat the top 50 have left, plus hooks, prices and days running for 5 products. Squares, bars and lines |
| **Which category has room** | Risers in 21 categories, where revenue concentrates. Bars and a donut |
| **Is this niche still alive** | Products on the charts, 7 and 30 day moves, search demand. Text with links |
| **Growing or seasonal** | Five years of search, this year against last, daily units. One call plus line charts |
| **Why is it hot** | Advertisers, days running, buyers, patents, recalls, break-even and stop-loss. Product card |
| **How do rivals sell it** | Hook, angle, proof, landing page. Plus 3 scripts |
| **What changed since** | The same signals, checked again. Changes only |

- The default market is the United States
- For the money check, give price, unit cost, shipping, fee rate and refund rate. Add the profit you want per order and the most you can lose, and the stop-loss fits you better


---

## Sources

| Public source | Shows, and does not show |
|---|---|
| Meta Ad Library | Advertisers, start dates, copy, videos, landing pages<br>Not shown: spend, sales, profit |
| Google Ads Transparency Center | How many ads a site runs on Google<br>Not shown: which ad is for this product |
| AdMapix public charts | US TikTok Shop Top 50 for one day and 7 days, daily units<br>Not shown: actual sales, units are estimates |
| HashIQ product pages | US units per product, plus videos selling it with plays, dates and opening lines<br>Not shown: videos it has not found, which one made the sale |
| Hubfluence subcategory pages | 30-day totals and top products in small categories, such as nails<br>Not shown: the latest week, figures are its estimates |
| TokConnect public downloads | 21 US categories, 30-day charts for 16 more countries in Latin America, Southeast Asia, Europe and Japan<br>Not shown: daily change, units are estimates |
| Deviantly public downloads | US 30-day Top 20, used as a fallback<br>Not shown: the latest week |
| Google Trends | Five years of search interest, one value per month<br>Not shown: sales |
| TikTok videos | Links for you to open. If HashIQ does not list a video, you copy its plays and likes<br>Not shown: which video sold it |
| Duty, postage, cost per order | US customs rulings, USPS price list, Triple Whale industry medians<br>Not shown: your real quotes, you have to ask for those |
| Patent, court and recall sites | Google Patents, courts, ITC, CPSC. Patent numbers, lawsuits, recalls<br>Not shown: whether your version infringes |

> Data belongs to each source. Cite the source and follow its terms
>
> Figures in the samples and pictures come from AdMapix (to 2026-12-21) and TokConnect (to 2026-12-18). Raw charts are not included in this repository. The launch room lists a source for its facts at the end of the page
>
> Meta does not allow automated data collection without permission, logged in or not. This skill ships no collection code. It opens the ad library in a browser for the one product you ask about and reads the first screen. The terms do not say whether an AI agent opening a page counts as automated, so if that matters to you, open the page yourself and paste the text
>
> Google does not allow automated access to pages it closes to crawlers, and the Trends query page is one of them. By default this skill has the AI open that page in a browser, only for the terms you ask about. If that matters to you, say "I will check it myself". It gives you the link, you download the table and hand it over. You can also skip search interest
>
> TikTok does not allow data to be extracted with any automated tool and names AI crawlers as blocked. So this skill gives you the video links and does not read plays or likes for you
>
> AdMapix, Hubfluence and HashIQ forbid scraping, so their pages are read one at a time or pasted by you
>
> TokConnect allows use in your own research and reports, and forbids page scraping and bulk resale. The script downloads only its public CSV files. The terms do not say whether scripted downloads are allowed, so ask them first if that matters to you


---

## FAQ

<details>
<summary>It will not install</summary>

- No write permission: reply "you may write to the skills folder, try again"
- No Python: reply "install Python 3 for me, then continue"
- Installed but nothing happens: open a new session and name the skill, `用爆款买手，出一份本周爆品周报`

</details>

<details>
<summary>It cannot open the ad library or the charts</summary>

- Use Codex desktop and turn on Browser and Computer Use under Plugins, then reply "open it with the built-in browser"
- The command line version has no browser. It gives you the links and you paste the page text
- Anything it could not check is named on the card, and the verdict stays at watch

</details>

<details>
<summary>Does it cost anything</summary>

- The skill is free and needs no paid data. It uses your own Codex or Claude quota

</details>


---

## Status and limits

| Part | Tested so far, and what is missing |
|---|---|
| Launch room | V1.0 ran on 3 products (hair curler, seamless bra, straw covers) in both Codex CLI and Claude Code. For the bra and the straw covers, both said not to buy Meta ads at the asked price. They can disagree on whether a whole batch makes money, because the costs are assumed<br>Missing: real quotes, real ad spend, a real ad account export, Codex desktop |
| Market brief | V1.1 answered "which countries want heating belts" in Claude Code desktop. Key figures were checked against the source pages and a few were fixed<br>Codex CLI answered the same question for magnetic phone mounts in under 5 minutes<br>Missing: Codex CLI has no browser, so you paste search curves and ads |
| Holiday picks | V1.1 answered "what sells in the US around Valentine's Day" in Claude Code desktop<br>Missing: not run in Codex |
| Weekly report | V0.7 ran from scratch in Codex CLI with pasted charts<br>Missing: Codex desktop opened the charts and ad library by itself with V0.4, not retested since |
| Monthly report | V0.8 made the first issue in Claude Code desktop, then answered the same question in a new session<br>Missing: not run in Codex. The public chart covers 30 days, so no quarterly comparison |
| Product card | V0.7 ran from scratch in Codex CLI for a foot massager. The ad library would not open, and the card says so<br>Missing: a full run with a browser, last done with V0.5 |
| Scripts | [184 unit tests](scripts/) pass<br>They check numbers and rules, not judgement |

- No access to real sales, ad spend or profit
- No legal opinion on infringement
- It never logs in, solves captchas, places orders or launches ads


---

## Project

- Built and maintained by [linsy41-bot](https://github.com/linsy41-bot)
- Code, rules and documents are under the [MIT License](LICENSE). Third-party data in the samples and pictures is not
- Also by the same author: [Agent Ops Kit](https://github.com/linsy41-bot/agent-ops-kit)
