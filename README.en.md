[简体中文](README.md) · **English**　 /　 [Install](#install-with-one-sentence) · [Samples](#samples) · [What to ask](#what-to-ask) · [Sources](#sources) · [FAQ](#faq) · [MIT](LICENSE)

![Hot Product Buyer. See what sells. Check if you can afford to run it.](assets/cover.en.svg)

**Someone has run ads for a car seat gap filler for 903 days. Why does the verdict still say "watch"?** [Open the card](https://linsy41-bot.github.io/hot-product-buyer/examples/real_seat-gap-filler/card.html)

**Hot Product Buyer** is an agent skill for people who pick products and run their own ads. It reads public pages only and tells you what is selling, who keeps paying to advertise it and whether you can afford to run it. Works in Codex and Claude Code. Reports are written in Chinese.

## Install with one sentence

You need one of these. **A plain chat website cannot install it**

- **Codex**, OpenAI's desktop assistant. Any ChatGPT account works, including Free. [Download](https://learn.chatgpt.com/codex/app)
- **Claude Code**, inside the Claude desktop app. Needs a paid plan. [Download](https://claude.com/download)

Open it and send this. On a phone, [copy it from the web page](https://linsy41-bot.github.io/hot-product-buyer/#install)

```text
Open https://github.com/linsy41-bot/hot-product-buyer
and install this skill for me
```

Allow network access and writing to the skills folder when it asks. Then open a new session and say `出一份本周爆品周报` for this week's report.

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

## Samples

[![Real screenshots of a weekly report, a product card and a 7-day Top 10](assets/preview.png)](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)

- [**Weekly report, 2026-12-23**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)
- [**Product card, car seat gap filler**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_seat-gap-filler/card.html): one seller has run ads for 903 days, but patents are in the way and search has peaked, so the verdict is watch
- The lines on each cover are that issue's real search curves. No search data, no lines


---

## What you get

| Say this | You get |
|---|---|
| `出一份本周爆品周报` | **Weekly report** with Top 10, picks, category moves and this year against last |
| `seat gap filler 能不能投？` | **Product card** with test, watch or skip, plus evidence and break-even |
| `拆一下这条广告，给我 3 条脚本` | **Ad scripts** based on rival ads, with a 3-day test plan |


---

## How it works

<p align="center"><img src="assets/flow.en.svg" width="560" alt="A real case. Is a seat gap filler worth ad money? Ads, purchases, search and risk are checked, scripts review them, and the verdict is watch"></p>

- **Money before buzz**　Months of continuous ad spend say more than one viral video
- **No buyers, no "test" verdict**　It needs sales of this exact product within 30 days. Total ratings and similar products do not count
- **Scripts fill the numbers**　If the model edits or invents a unit count, the report will not render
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
| **What is hot now** | Units, average and list price, can you follow it. Top 10 bars with links to videos and ads |
| **Which category has room** | Risers in 21 categories, where revenue concentrates. Bars and a donut |
| **Is this niche still alive** | Products on the charts, 7 and 30 day moves, search demand. Text with links |
| **Growing or seasonal** | Five years of search, this year against last, daily units. One call plus line charts |
| **Is it worth ad money** | Advertisers, days running, buyers, patents, recalls, break-even and stop-loss. Product card |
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
| TokConnect public downloads | 21 US categories, 30-day charts for Mexico, Brazil and Southeast Asia<br>Not shown: daily change, units are estimates |
| Deviantly public downloads | US 30-day Top 20, used as a fallback<br>Not shown: the latest week |
| Google Trends | Five years of search interest<br>Not shown: sales |
| TikTok hashtag pages | How others film the product<br>Not shown: which video sold it |
| Patent, court and recall sites | Google Patents, courts, ITC, CPSC. Patent numbers, lawsuits, recalls<br>Not shown: whether your version infringes |

> Data belongs to each source. Cite the source and follow its terms
>
> Sample figures come from AdMapix (to 2026-12-21) and TokConnect (to 2026-12-18). Raw charts are not included in this repository
>
> AdMapix forbids scraping, so its pages are only read in a browser or pasted by you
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
| Weekly report | V0.7 ran from scratch in Codex CLI with pasted charts<br>Missing: Codex desktop opened the charts and ad library by itself with V0.4, not retested since |
| Product card | V0.7 ran from scratch in Codex CLI for a foot massager. The ad library would not open, and the card says so<br>Missing: a full run with a browser, last done with V0.5 |
| Scripts | [66 unit tests](scripts/) pass<br>They check numbers and rules, not judgement |

- No access to real sales, ad spend or profit
- No legal opinion on infringement
- It never logs in, solves captchas, places orders or launches ads


---

## Project

- Built and maintained by [linsy41-bot](https://github.com/linsy41-bot)
- Code, rules and documents are under the [MIT License](LICENSE). Third-party data in the samples is not
- Also by the same author: [Agent Ops Kit](https://github.com/linsy41-bot/agent-ops-kit)
