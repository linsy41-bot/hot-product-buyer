**简体中文** · [English](README.en.md)　 /　 [一句话安装](#一句话安装) · [看样例](#看样例) · [能问什么](#能问什么) · [信息来源](#信息从哪来) · [MIT](LICENSE)

![Hot Product Buyer，爆款买手：看什么在火，查能不能投](assets/cover.svg)

**爆款买手**是给自己选品、自己投广告的人用的 AI Skill。它只看公开页面，告诉你现在什么在卖、谁在持续花钱投、这个品你投不投得起。装进 Codex 或 Claude Code 就能用。

## 一句话安装

- 打开 Codex 桌面版或 Claude Code，把这句话发给它

```text
打开 https://github.com/linsy41-bot/hot-product-buyer ，
帮我把这个 Skill 装好
```

- 它问能不能联网、能不能写入 skills 文件夹，点允许
- 装好后新开一个会话，说「出一份本周爆品周报」

<details>
<summary>给 Agent 看的安装步骤，自己动手装也照这个来</summary>

1. 把整个仓库放进 skills 目录，文件夹名必须是 `hot-product-buyer`

   ```sh
   # Codex
   git clone https://github.com/linsy41-bot/hot-product-buyer.git ~/.agents/skills/hot-product-buyer
   # Claude Code
   git clone https://github.com/linsy41-bot/hot-product-buyer.git ~/.claude/skills/hot-product-buyer
   ```

2. 没有 git，就下载 [ZIP](https://github.com/linsy41-bot/hot-product-buyer/archive/refs/heads/main.zip)，解压后把 `hot-product-buyer-main` 改名为 `hot-product-buyer`，再放进去
3. 已经装过，在那个文件夹里跑 `git pull`；不是用 git 装的，先把旧文件夹移到别处，再重新装
4. 没有写入权限，向用户要一次授权，不要改放到别的目录
5. 核对：`SKILL.md` 就在 `hot-product-buyer` 下面一层，并在 `scripts/` 里跑 `python3 -m unittest`，结果是 OK
6. 告诉用户新开一个会话，说「出一份本周爆品周报」

</details>

> 只需要 Python 3，不用装别的库，不用 API key
>
> Codex 请用桌面版，在 Plugins 里打开 Browser 和 Computer Use。它说广告库打不开，回「用自带浏览器打开」。命令行版没有浏览器，会请你把页面文字复制过来


---

## 看样例

[![爆品周报、爆款卡和近 7 天 Top 10 的真实截图](assets/preview.png)](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)

| 点开就能看 | 结论 |
|---|---|
| [**爆品周报，2026-12-23**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html) | 量最大的是美妆和塑身，最值得先查的是半头假发 |
| [**座椅缝隙收纳条爆款卡**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_seat-gap-filler/card.html) | 有人连投 903 天，但有专利，先看着 |

- 封面上的线条是当期的真实搜索曲线，每一期都不一样
- 每份报告是一个网页文件，手机也能看，直接转发就行


---

## 你能拿到什么

| 你想知道 | 你拿到 | 直接这样说 |
|---|---|---|
| 现在什么火 | **爆品周报**：Top 10、潜力品、品类涨跌，带趋势图 | `出一份本周爆品周报` |
| 这个品能不能投 | **爆款卡**：值得测、先看着、别碰三选一，附证据和保本线 | `seat gap filler 能不能投？` |
| 广告怎么拍 | **素材脚本**：对手怎么说，给你 3 条脚本和 3 天测试方案 | `拆一下这条广告，给我 3 条脚本` |


---

## 它怎么干活

![流程：你问一句，查四件事，脚本把关，拿到结果](assets/flow.svg)

- **先看钱，再看热度**　有人连续投了几个月，比一条视频爆了更说明问题
- **数字由脚本填**　AI 改过榜单里的数字或名次，报告就出不来
- **趋势和去年同期比**　过节冲高的，不当成在涨
- **换马甲算一家**　同一个卖家开几个主页，不会数成几家
- **证据不够就降档**　证据不到两类，AI 想写「值得测」也写不上去


---

## 能问什么

| 问题 | 例句 | 从哪几个维度答 | 你看到的形式 |
|---|---|---|---|
| 现在什么火 | 出一份本周爆品周报 | 件数、价格、能不能跟、是不是刚冲上来 | Top 10 横条图，能点开视频和广告 |
| 哪类货有机会 | 12 月以来有什么趋势 | 21 个品类各有几个在涨、收入集中在哪 | 品类横条图、收入占比环形图 |
| 这类货还行吗 | 假发和美甲还火吗 | 上榜几个、近 7 天和近 30 天涨跌、有没有人搜 | 聊天文字，附榜单和搜索链接 |
| 某个品的趋势 | knee massager 是在涨还是季节货 | 近五年搜索、和去年同期比、每天件数 | 一句判断加折线图，能展开看数字 |
| 这个品能不能投 | seat gap filler 能不能投？卖 24.99 美元，货成本 3.5，运费 5，费率 5%，退款率 6% | 几家在投、投了多久、专利和召回、保本 CPA 和止损线 | 爆款卡 |
| 对手怎么投的 | 拆一下这条广告，给我 3 条脚本 | 第一句话、卖点、凭什么信、落地页接不接得住 | 广告、落地页、视频直接跳转，附脚本 |
| 过几天再看 | 复看这张卡 | 同样的信号重查一遍 | 只说变了什么 |

- 没说市场，默认美国
- 想算账，把售价、货成本、运费、费率、退款率一起给它


---

## 信息从哪来

| 公开来源 | 能看出什么 | 看不出什么 |
|---|---|---|
| Meta 广告库 | 谁在投、从哪天开始投、文案、视频、落地页 | 花费、成交、利润 |
| Google 广告透明度中心 | 一个网站在 Google 投了多少条、长什么样 | 哪条是这个品的、花费 |
| AdMapix 公开榜 | 美国 TikTok Shop 最近一天和近 7 天前 50、单品日销图 | 真实成交，件数是估算 |
| TokConnect 公开下载 | 美国 21 个品类涨跌，墨西哥、巴西和东南亚五国近 30 天榜 | 单日变化，件数是估算 |
| Deviantly 公开下载 | 美国近 30 天前 20，近 7 天榜读不到时顶上 | 最近一周 |
| Google Trends | 近五年搜索热度、季节性 | 销量 |
| TikTok 话题页 | 别人怎么拍这个品 | 哪条带来了成交 |
| Google Patents、法院、ITC、CPSC | 专利号、谁告谁、召回记录 | 你的款式侵不侵权 |

> 数据归各来源所有，引用请带上来源链接，并遵守各网站条款
>
> 样例周报里的榜单数字来自 AdMapix（到 2026-12-21）和 TokConnect（到 2026-12-18），都附了来源链接。完整的原始榜单不在仓库里
>
> AdMapix 禁止脚本抓取，这里只用浏览器看，或由你粘贴
>
> TokConnect 允许把数据用在自己的研究和报告里，禁止抓取网页和批量转卖。脚本只下载它公开的 CSV，条款没有写明能不能用脚本下载，介意的话先问它


---

## 当前能力与边界

| 部分 | 实测到哪一步 | 限制 |
|---|---|---|
| 爆品周报 | Codex 命令行版跑通过，榜单由人粘贴；Codex 桌面版用 V0.4 自己打开过榜单和广告库 | 桌面版还没用新版重测 |
| 爆款卡 | Claude Code 用浏览器查过足部按摩器，判断是季节货 | 按反馈改完后，还没有整套重跑 |
| 脚本 | [56 项单元测试](scripts/)通过 | 只核对数字和规则，不保证判断正确 |

- 看不到真实成交、花费和利润，件数都是第三方估算，只适合比大小
- 不能判断侵权，只告诉你该拿哪个专利号去问律师
- 东南亚和拉美只有近 30 天的榜
- 不登录、不过验证码、不下单、不投放


---

## 关于项目

- 由 [linsy41-bot](https://github.com/linsy41-bot) 开发和维护，写给选品和投放都自己来的人
- 想改规则，看 `SKILL.md` 和 `references/`；改了脚本，在 `scripts/` 里跑 `python3 -m unittest`
- 发现数据或判断有错，[提一个 issue](https://github.com/linsy41-bot/hot-product-buyer/issues)，带上商品名和来源网址
- 代码、规则和文档采用 [MIT 许可](LICENSE)；样例和预览图里的第三方数据不在 MIT 范围内
- 同一作者的另一个项目：[Agent Ops Kit](https://github.com/linsy41-bot/agent-ops-kit)，多 Agent 协作中的审批、评审与交接
