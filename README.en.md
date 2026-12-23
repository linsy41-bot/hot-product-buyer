[简体中文](README.md) · **English**　 /　 [Install](#install-with-one-sentence) · [Samples](#samples) · [What to ask](#what-to-ask) · [Sources](#sources) · [MIT](LICENSE)

![Hot Product Buyer. See what sells. Check if you can afford to run it.](assets/cover.en.svg)

**Hot Product Buyer** is an agent skill for people who pick products and run their own ads. It reads public pages only and tells you what is selling, who keeps paying to advertise it and whether you can afford to run it. Works in Codex and Claude Code. Reports are written in Chinese.

## Install with one sentence

- Open Codex desktop or Claude Code and send this

```text
Open https://github.com/linsy41-bot/hot-product-buyer
and install this skill for me
```

- Allow network access and writing to the skills folder when it asks
- Open a new session and say `出一份本周爆品周报` for this week's report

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

> Python 3 standard library only, no API key
>
> In Codex, use the desktop app and turn on Browser and Computer Use under Plugins. The command line version has no browser and will ask you to paste page text


---

## Samples

[![Real screenshots of a weekly report, a product card and a 7-day Top 10](assets/preview.png)](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)

- [**Weekly report, 2026-12-23**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)
- [**Product card, car seat gap filler**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_seat-gap-filler/card.html): one seller has run ads for 903 days, but a patent is in the way, so the verdict is wait
- The lines on each cover are that issue's real search curves


---

## What you get

| You want to know | You get | Say this |
|---|---|---|
| What is hot now | **Weekly report** with Top 10, picks, category moves and trend charts | `出一份本周爆品周报` |
| Can I run this product | **Product card** with test, wait or skip, plus evidence and break-even | `seat gap filler 能不能投？` |
| How to shoot the ad | **Ad scripts** based on rival ads, with a 3-day test plan | `拆一下这条广告，给我 3 条脚本` |


---

## How it works

![You ask, it runs four checks, scripts gate the result, you get a report](assets/flow.en.svg)

- **Money before buzz**　Months of continuous ad spend say more than one viral video
- **Scripts fill the numbers**　If the model edits a chart number or rank, the report will not render
- **Trends compare with last year**　A holiday spike does not count as growth
- **One seller counts once**　Several pages run by the same seller are merged
- **Thin evidence is downgraded**　Fewer than two kinds of evidence cannot earn a test verdict


---

## What to ask

| Question | Dimensions | Form |
|---|---|---|
| What is hot now | Units, price, can you follow it, did it just spike | Top 10 bars with links to videos and ads |
| Which category has room | Risers in 21 categories, where revenue concentrates | Category bars, revenue donut |
| Is this niche still alive | Products on the charts, 7 and 30 day moves, search demand | Chat text with links |
| Is one product growing or seasonal | Five years of search, same weeks last year, daily units | One call plus line charts |
| Can I run it | Advertisers, days running, patents, recalls, break-even CPA | Product card |
| How do rivals sell it | Hook, angle, proof, landing page | Links to ads and pages, plus scripts |
| What changed since | The same signals, checked again | Changes only |

- The default market is the United States


---

## Sources

| Public source | Shows | Does not show |
|---|---|---|
| Meta Ad Library | Advertisers, start dates, copy, videos, landing pages | Spend, sales, profit |
| Google Ads Transparency Center | How many ads a site runs on Google | Which ad is for this product |
| AdMapix public charts | US TikTok Shop Top 50 for one day and 7 days, daily units | Actual sales, units are estimates |
| TokConnect public downloads | 21 US categories, 30-day charts for Mexico, Brazil and Southeast Asia | Daily change, units are estimates |
| Deviantly public downloads | US 30-day Top 20, used as a fallback | The latest week |
| Google Trends | Five years of search interest | Sales |
| TikTok hashtag pages | How others film the product | Which video sold it |
| Google Patents, courts, ITC, CPSC | Patent numbers, lawsuits, recalls | Whether your version infringes |

> Data belongs to each source. Cite the source and follow its terms
>
> Sample figures come from AdMapix (to 2026-12-21) and TokConnect (to 2026-12-18). Raw charts are not included in this repository
>
> AdMapix forbids scraping, so its pages are only read in a browser or pasted by you
>
> TokConnect allows use in your own research and reports, and forbids page scraping and bulk resale. The script downloads only its public CSV files. The terms do not say whether scripted downloads are allowed, so ask them first if that matters to you


---

## Status and limits

| Part | Tested so far | Limit |
|---|---|---|
| Weekly report | Completed in Codex CLI with pasted charts. Codex desktop opened the charts and the ad library by itself with V0.4 | Not yet retested on desktop with the current version |
| Product card | Completed in Claude Code with a browser, for a foot massager | Not rerun end to end since the latest fixes |
| Scripts | [56 unit tests](scripts/) pass | They check numbers and rules, not judgement |

- No access to real sales, ad spend or profit
- No legal opinion on infringement
- It never logs in, solves captchas, places orders or launches ads


---

## Project

- Built and maintained by [linsy41-bot](https://github.com/linsy41-bot)
- Code, rules and documents are under the [MIT License](LICENSE). Third-party data in the samples is not
- Also by the same author: [Agent Ops Kit](https://github.com/linsy41-bot/agent-ops-kit)
