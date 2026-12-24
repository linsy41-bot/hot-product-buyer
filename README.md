**简体中文** · [English](README.en.md)　 /　 [一句话安装](#一句话安装) · [它怎么答](#它怎么答) · [看样例](#看样例) · [能问什么](#能问什么) · [信息来源](#信息从哪来) · [常见问题](#常见问题) · [MIT](LICENSE)

![爆款买手，Hot Product Buyer：看什么在火，查能不能投](assets/cover.svg)

**问一句「穿戴甲能不能做」，它交出一间开投作战室：最多亏多少、哪天该停、样片怎么拍。** 改个价，结论当场变。[点开玩一下](https://linsy41-bot.github.io/hot-product-buyer/examples/real_press-on-nails_2026-12-23/room.html)

<a href="https://linsy41-bot.github.io/hot-product-buyer/examples/real_press-on-nails_2026-12-23/room.html"><picture><source srcset="assets/room-phone.gif" media="(max-width: 640px)"><img src="assets/room.gif" alt="作战室的算账台：售价从 29.99 美元拖到 18 美元，每单从落袋 5.45 美元变成亏 2.82 美元，结论从绿变红"></picture></a>

> 样品里的出厂价、关税、头程、运费是假设，还没拿真钱验证过。换成你的真报价，结论才算数

**爆款买手**是给自己选品、自己投广告的人用的 AI Skill。它只看公开页面，告诉你现在什么在卖、谁在持续花钱投、这个品你做不做得起。装进 Codex 或 Claude Code 就能用。

## 一句话安装

先要有下面任意一个，**普通聊天网页装不了**：

- **Codex**：OpenAI 的桌面助手，有 ChatGPT 账号就能用，免费账号也能试。[下载](https://learn.chatgpt.com/codex/app)
- **Claude Code**：在 Claude 桌面版里，要付费账号。[下载](https://claude.com/download)

打开它，把这句话发过去。手机上看不全，就去[网页版点一下复制](https://linsy41-bot.github.io/hot-product-buyer/#install)：

```text
打开 https://github.com/linsy41-bot/hot-product-buyer ，
帮我把这个 Skill 装好
```

它问能不能联网、能不能写入 skills 文件夹，点允许。装好后新开一个会话，说「用爆款买手，穿戴甲能不能做？」，换成你想卖的货。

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
6. 告诉用户新开一个会话，说「用爆款买手，XX 能不能做？」

</details>

> 只需要 Python 3，不用装别的库，不用 API key，这个 Skill 本身不收费


---

## 它怎么答

2026-12-23 用 V0.8 真问过的问题。回答删减过，数字没改。现在再问「能不能投」，拿到的是作战室。看不清就点开看大图

<p align="center">
  <a href="assets/chat-3.png"><img src="assets/chat-3.png" width="400" alt="问：足部按摩器我打算卖 59.99 美元，能投吗？答：先别投，过完节再看。去年圣诞周搜索热度 91，两周后剩 36；沃尔玛同类也卖 59.99 美元；出一单的广告费到 23.79 美元刚好不赚不亏"></a>
  <a href="assets/chat-5.png"><img src="assets/chat-5.png" width="400" alt="问：拆一下这条广告，给我 3 条能拍的脚本。答：值得学的是投法，不是那句文案。29 条广告里 27 条文案一字不改只换视频，附 3 条不露脸的脚本"></a>
</p>

<details>
<summary>再看 3 个：这周什么最火，这个月的爆品报告，真涨还是季节货</summary>

<p align="center">
  <a href="assets/chat-1.png"><img src="assets/chat-1.png" width="400" alt="问：这一周美国什么最火？有什么趋势？答：量最大的是美妆和塑身，礼物货已经在掉，别追"></a>
  <a href="assets/chat-2.png"><img src="assets/chat-2.png" width="400" alt="问：给我看看这个月的爆品报告，海外卖家都是怎么投的？答：别跟着榜单冲，圣诞把数字抬高了。收入前 50 名里 21 件还卖得动，10 件已经掉了一半以上"></a>
  <a href="assets/chat-4.png"><img src="assets/chat-4.png" width="400" alt="问：膝部按摩器是真涨，还是季节货？答：先别备大货，它是圣诞季节货，不是真涨"></a>
</p>

</details>


---

## 看样例

[![爆品周报、爆款卡和近 7 天 Top 10 的真实截图](assets/preview.png)](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)

- [**穿戴甲作战室，2026-12-23**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_press-on-nails_2026-12-23/room.html)：可以花 1,657 美元试一次，别指望这批赚钱。80 美元的套装先不投
- [**爆品周报，2026-12-23**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_weekly_2026-12-23/report.html)：量最大的是美妆和塑身，最值得先查的是半头假发
- [**爆品月报，11-19 到 12-18**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_monthly_2026-12-18/report.html)：圣诞还没到，礼物货先掉了。拆开 5 件货，看海外卖家怎么投
- [**座椅缝隙收纳条爆款卡**](https://linsy41-bot.github.io/hot-product-buyer/examples/real_seat-gap-filler/card.html)：有人连投 903 天，但有专利，搜索也没高过去年，先看着

每份报告是一个网页文件，手机也能看，直接转发就行。封面上的线条是当期的真实搜索曲线，没查到搜索数据就不画。


---

## 你能拿到什么

| 你这样说 | 你拿到 |
|---|---|
| `穿戴甲能不能做？换你怎么卖？` | **开投作战室**：最多亏多少、哪天停、货哪天到，改价当场重算。附询价单、达人邀约、分镜、日历 |
| `发热腰带在哪些国家火？素材怎样？` | **市场简报**：先去哪个国家、买家骂什么、同行卖多少、素材怎么拍。一份 markdown，直接转发 |
| `出一份本周爆品周报` | **爆品周报**：Top 10、潜力品、品类涨跌，今年对去年的走势 |
| `出一份这个月的爆品月报` | **爆品月报**：哪些还站得住、哪些是一阵风，海外卖家怎么投 |
| `seat gap filler 为什么火？` | **爆款卡**：值得测、先看着、别碰三选一，附证据和保本线 |
| `拆一下这条广告，给我 3 条脚本` | **素材脚本**：对手怎么说，3 条脚本，3 天测试方案 |


---

## 它怎么干活

<p align="center"><img src="assets/flow.svg" width="560" alt="一个真实例子：座椅缝隙收纳条能投吗？查广告、购买、搜索、风险四类证据，脚本复核，结论是先看着"></p>

**一张爆款卡是这样查出来的**，作战室在这上面再算账、排日程、写文件：

- **先看钱，再看热度**　有人连续投了几个月，比一条视频爆了更说明问题
- **没人买，就不给「值得测」**　要看到这件货最近 30 天真有人买，累计评分和同类销量不算
- **数字由脚本填**　榜单、潜力品里的件数，AI 改过或编过，报告就出不来
- **没报价的数标「假设」**　货价、运费还没落实，结论最高只到「小步试」
- **趋势和去年同期比**　过节冲高的，不当成在涨
- **换马甲算一家**　同一个卖家开几个主页，不会数成几家

<details>
<summary>看全部步骤</summary>

![你问一句，查四件事，脚本把关，拿到结果](assets/flow-full.svg)

</details>


---

## 能问什么

| 你想知道 | 这样说，它答什么 |
|---|---|
| **这个品能不能做** | 「穿戴甲能不能做？换你怎么卖？」<br>哪种卖法划算、最多亏多少、哪天没卖满就停、3 条样片、询价单和达人邀约。作战室 |
| **哪个国家在火** | 「发热腰带在哪些国家火？素材怎样？」<br>每个市场在涨还是在退、竞品价格带、差评集中在哪、三条脚本、哪天看到什么数就停。市场简报 |
| **赶哪个节** | 「情人节前后美国能卖什么？」<br>往年哪几周旺、最晚哪天下单、具体是哪件货、有什么疑点。研究稿 |
| **投了几天，停哪条** | 贴上广告后台的数，「帮我看看停哪条」<br>逐条说停、继续、留着、加钱；满 10 单后改用你自己的出单价 |
| **现在什么火** | 「出一份本周爆品周报」<br>件数、均价和标价、能不能跟。Top 10 横条图，点开看视频和广告 |
| **这个月怎么样** | 「出一份这个月的爆品月报」<br>收入前 50 名还剩几成热度，5 件货的卖家怎么开口、卖多少钱、投了多久。方格图、横条图、折线图 |
| **哪类货有机会** | 「12 月以来有什么趋势」<br>21 个品类各有几个在涨、收入集中在哪。横条图、环形图 |
| **这类货还行吗** | 「假发和美甲还火吗」<br>上榜几个、近 7 天和近 30 天涨跌、有没有人搜。文字加链接 |
| **这个品是真涨吗** | 「knee massager 是在涨还是季节货」<br>近五年搜索、今年对去年、每天件数。一句判断加折线图 |
| **这个品为什么火** | 「seat gap filler 为什么火？」<br>几家在投、投了多久、谁在买、专利和召回、保本线和止损线。爆款卡 |
| **对手怎么投的** | 「拆一下这条广告，给我 3 条脚本」<br>第一句话、卖点、凭什么信、落地页接不接得住。附 3 条脚本 |
| **过几天再看** | 「复看这张卡」<br>同样的信号重查一遍，只说变了什么 |

- 没说市场，默认美国
- 想算账就把数一起给它，例如「卖 24.99 美元，货成本 3.5，运费 5，费率 5%，退款率 6%，每单想留 4 美元，最多亏 100」。后两个不给也能算，给了止损线更贴你
- 运费和费率每次都一样，说一句「以后都按这个算」，下次不用重填


---

## 信息从哪来

| 公开来源 | 能看出什么，看不出什么 |
|---|---|
| Meta 广告库 | 谁在投、哪天开始、文案、视频、落地页<br>看不出：花费、成交、利润 |
| Google 广告透明度中心 | 一个网站在 Google 投了多少条<br>看不出：哪条是这个品的、花费 |
| AdMapix 公开榜 | 美国 TikTok Shop 最近一天和近 7 天前 50、单品日销图<br>看不出：真实成交，件数是估算 |
| HashIQ 单品页 | 美国单品的累计和每天件数，带货视频的播放、日期、第一句话<br>看不出：它没找到的视频，哪条带来成交 |
| Hubfluence 子类目页 | 小类目近 30 天的总额和前几名，比如美甲<br>看不出：最近一周，数是它估的 |
| TokConnect 公开下载 | 美国 21 个品类涨跌，另有 16 国近 30 天榜：拉美、东南亚、英国、日本、欧盟<br>看不出：单日变化，件数是估算 |
| Deviantly 公开下载 | 美国近 30 天前 20，近 7 天榜读不到时顶上<br>看不出：最近一周 |
| Google Trends | 近五年搜索热度、季节性，每月一个数<br>看不出：销量 |
| TikTok 视频 | 给你链接自己点开，看别人怎么拍。HashIQ 没收录的，播放和点赞由你抄给它<br>看不出：哪条带来了成交 |
| 关税、邮费、同行出单价 | 海关归类裁定、USPS 官网价、Triple Whale 行业中位数<br>看不出：你的真报价，要你自己问来填 |
| 专利、诉讼、召回官网 | Google Patents、法院、ITC、CPSC：专利号、谁告谁、召回记录<br>看不出：你的款式侵不侵权 |

> 数据归各来源所有，引用请带上来源链接，并遵守各网站条款
>
> 样例周报、月报和对话图里的榜单数字来自 AdMapix（到 2026-12-21）和 TokConnect（到 2026-12-18），都附了来源链接。完整的原始榜单不在仓库里。作战室样品里查到的事实，页面末尾都附了出处
>
> Meta 条款不许未经许可用自动化工具采集数据，没登录也一样。这个 Skill 不带采集代码，只在浏览器里打开你要查的那个品，看首屏。让 AI 替你开网页算不算自动化，条款没写明，介意就自己打开，把文字粘给它
>
> Google 条款不许用自动化方式访问它禁止爬虫的页面，Trends 的查询页在名单里。这个 Skill 默认让 AI 在浏览器里替你打开看，只看你要查的词。介意就说「我自己查」，它会给你链接，你点下载，把表格给它；也可以让它不查搜索热度
>
> TikTok 条款不许用任何自动化工具提取数据，也点名不让 AI 抓取。所以它只给你视频链接，不替你读播放和点赞
>
> AdMapix、Hubfluence 和 HashIQ 禁止脚本抓取，这里只一页一页看，或由你粘贴
>
> TokConnect 允许把数据用在自己的研究和报告里，禁止抓取网页和批量转卖。脚本只下载它公开的 CSV，条款没有写明能不能用脚本下载，介意的话先问它


---

## 常见问题

<details>
<summary>装不上怎么办</summary>

- 它说没有写入权限：回「允许写入 skills 文件夹，再试一次」
- 它说没有 Python：回「帮我装 Python 3，再继续」
- 装好了却没反应：新开一个会话，说「用爆款买手，出一份本周爆品周报」
- 还不行，把报错贴到 [issue](https://github.com/linsy41-bot/hot-product-buyer/issues)

</details>

<details>
<summary>它说广告库或榜单打不开</summary>

- Codex 请用桌面版，在 Plugins 里打开 Browser 和 Computer Use，再回一句「用自带浏览器打开」
- Codex 命令行版没有浏览器，它会给你链接，你把页面文字全选复制过去就行
- 没查成的地方，卡上会写明卡在哪，结论最高只给「先看着」

</details>

<details>
<summary>要花钱吗</summary>

- 这个 Skill 免费，也不用另买数据或 API key
- 花的是你自己的 Codex 或 Claude 额度

</details>

<details>
<summary>报告怎么发到手机、发给别人</summary>

- 报告是一个 `.html` 文件，用微信、飞书或 AirDrop 直接发，对方用浏览器打开

</details>


---

## 当前能力与边界

| 部分 | 实测到哪一步，还差什么 |
|---|---|
| 开投作战室 | V1.0 用卷发棒、无痕内衣、吸管盖 3 个品，在 Codex 命令行版和 Claude Code 各跑通一遍。内衣和吸管盖按问的价别投 Meta，两边说法一致；整批赚还是亏会相反，因为成本是假设<br>还差：真报价、真投放、真的广告后台导出表、Codex 桌面版 |
| 市场简报 | V1.1 用发热腰带问「哪些国家火」，Claude Code 桌面版给出能转发的简报，关键数字回原页核过，改了几处<br>换成磁吸手机支架问 Codex 命令行版，4 分半交稿<br>还差：命令行版没有浏览器，看不了搜索曲线和广告库，这两样要你贴 |
| 节日选品 | V1.1 问「情人节前后美国能卖什么」，Claude Code 桌面版给出首选、最晚下单日和不进的理由<br>还差：没在 Codex 里跑过 |
| 爆品周报 | V0.7 在 Codex 命令行版从头跑通，榜单由人粘贴<br>还差：桌面版用 V0.4 自己打开过榜单和广告库，之后没重测 |
| 爆品月报 | V0.8 在 Claude Code 桌面版做出第一期，又开新会话问过一遍<br>还差：没在 Codex 里跑过。公开榜只有 30 天，做不了季度对比 |
| 爆款卡 | V0.7 在 Codex 命令行版从头查过足部按摩器，广告库打不开，卡上照实写了<br>还差：带浏览器的完整一遍，上次是 V0.5 |
| 脚本 | [184 项单元测试](scripts/)通过<br>只核对数字和规则，不保证判断正确 |

- 看不到真实成交、花费和利润，件数都是第三方估算，只适合比大小
- 不能判断侵权，只告诉你该拿哪个专利号去问律师
- 美国以外只有近 30 天的榜，每国前 50 名
- 不登录、不过验证码、不下单、不投放


---

## 关于项目

- 由 [linsy41-bot](https://github.com/linsy41-bot) 开发和维护，写给选品和投放都自己来的人
- 想改规则，看 `SKILL.md` 和 `references/`；改了脚本，在 `scripts/` 里跑 `python3 -m unittest`
- 发现数据或判断有错，[提一个 issue](https://github.com/linsy41-bot/hot-product-buyer/issues)，带上商品名和来源网址
- 代码、规则和文档采用 [MIT 许可](LICENSE)；样例、对话图和预览图里的第三方数据不在 MIT 范围内
- 同一作者的另一个项目：[Agent Ops Kit](https://github.com/linsy41-bot/agent-ops-kit)，多 Agent 协作中的审批、评审与交接
