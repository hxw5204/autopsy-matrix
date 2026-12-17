# DEV × Sentry — 可开工包（2026-12-15 备齐，Haosen 已拍板参打）

状态：**可开工**。唯一外部依赖 = DSN（Haosen 约 15 分钟）。代码与本地实验已实测全过，缺的只是 live 轮次与成文填数。
截止：**2026-12-27 23:59 PST**，3 名获奖者各 $1,000 + DEV++ + 徽章；获奖公布 2027-01-07。目标提交 **12/24**，不碰 12/26 Fly.io 窗口。

---

## 1. 官方硬性要求（2026-12-15 逐页核过：挑战页 + Contest Rules + MLH 通用规则）

| # | 要求 | 出处 | 我们的落点 |
|---|---|---|---|
| 1 | DEV 发帖，必须用官方提交模板 + 标签 `devchallenge, sentrychallenge` | 模板 frontmatter 实测 | fill_article.py 已按模板生成 frontmatter |
| 2 | Agent 必须真实向 Sentry 发送 traces：**model calls + tool calls + token usage** 三者齐全；只提名/贴 logo 不算 | Contest Rules Required Elements | sentry_bridge.py 已实现嵌套 span + provenance 属性；**live 验证时必须确认三类 span 都在**（见 §4 验收点） |
| 3 | 正文用 traces 讲清：agent 怎么搭、性能（延迟/token/成本）、出了什么错、怎么修的 | Required Elements | article-draft.md 结构与模板四节一一对应 |
| 4 | 必须含 Sentry 的 traces 与截图 | Required Elements | 每轮 ≥1 张 blocked waterfall（span 父子关系可见） |
| 5 | 必须含 demo：视频或可用链接 | Required Elements | 90 秒录屏（一条命令跑一轮）+ 公开仓库一键复现；仓库链接本身即 working link |
| 6 | 需登录才能测的项目须给评委测试凭据/说明 | 挑战页 | 仓库 `--live` 用读者自己的 DSN，README 写明，无需我们的凭据 |
| 7 | 一人只能一个 entry（团队 ≤4 人须列 DEV handle） | Contest Rules | Haosen 单人参赛 |
| 8 | **必须英文**（非英文只有完成徽章、无奖金资格） | 挑战页 FAQ | 文章全英文，已定稿口径 |
| 9 | 18+、非排除法域居民（美国不在排除名单）、DEV 账号 active | MLH 通用规则 Eligibility | Haosen 满足 |
| 10 | 作品开发须在参赛期内开始（2026-12-09 起） | MLH 通用规则 Entry Requirements (iv) | build/ 文件时间戳 12/12–12/15，在窗口内；Apart 是独立项目不混用 |
| 11 | 不得违反雇主政策，否则取消资格 | MLH 通用规则 Entry Requirements (b) | 个人项目、个人账号、个人时间，不用 Epic 资源——Haosen 侧已在既有批准护栏内（见 §6 待确认项） |
| 12 | 获奖后 7 个工作日内交 affidavit + 税务信息（W-9/SSN） | 挑战页 FAQ | 仅获奖才触发，列入 §6 |
| 13 | 平局时以帖子正向 reactions 数定胜负 | Contest Rules | 12/24 提前提交留出积累 reactions 的时间，是硬优势 |
| 14 | AI 辅助允许 | 挑战页 FAQ | 文章末尾一行披露（草稿已有） |

**评审三标准**（原文）：Meaningful use of Sentry Agent Tracing / How clearly the traces are explained / Originality and creativity。Bonus 栏：Conversations、broken tool calls、wasted tokens——模板明确点名，填了加分。

---

## 2. 角度裁决：红皇后 × AUTOPSY 合体（冲刺融合版），不二选一

**结论：用 sprint-plan 的融合版——红皇后做骨架（12 轮活攻防 + 盲防 + 回放矩阵），AUTOPSY 做定量收尾（三组对照），攻击者经济学记账，未修复 bypass 做开放结尾。**

证据（不凭感觉）：

1. **竞品田野已扫（2026-12-15 实查 #sentrychallenge 标签页 + 搜索）**：已发参赛帖 ≥24 篇且还在长。主流是「我给某个 agent 装上 Sentry，trace 抓到一个 bug / 省了 token」的单 agent 调试故事；另有至少 5 篇近乎同题的「读竞赛规则的 agent」（Rulecheck / RuleScout ×2 / Rules Scout / Prize Scout）已互相撞车。**没有任何一篇是对抗性/攻防题材。** 在 Originality 这一项上，红皇后是目前全场唯一品类。
2. **纯 AUTOPSY 单独成篇会输**：三组对照是分析型实验、无对手无悬念，且「trace 值多少钱」的结论若不显著，赞助商评委读到的是一篇说自家产品可有可无的文章——三方审查当年判它「撑不起长文」成立。它做收尾数字（给 Meaningful Use 一个定量锚）价值最高，做主线最差。
3. **纯红皇后 40 轮版会输在执行**：窗口只剩 12 天且 Codegeist 占 12/17–22，40 轮跑不完；12 轮 + 预登记停止规则的诚实度不降反升（规则先于结果 commit，评委可查）。
4. **三方审查的三个致命伤，融合版逐个有解**：「Sentry 是被动记录仪」→ 盲防让 trace 成为防御者唯一的眼睛，补丁规则强制引用 span ID，Sentry 从账本变武器；「作者左右互搏」→ 预登记 + 盲防 + 回放矩阵（攻击×gate 版本全交叉，硬编码补丁当场现形）；「AUTOPSY 无付费/诊断证据」→ 三组对照给诊断准确率与修复成功率的实测数字。
5. **评审标准映射**：Meaningful Use = 盲防机制本身就是对 tracing 的深度使用（不是事后看图）；Clarity = 回放热力图 + 进化曲线让非专业评委一眼读懂；Originality = 全场唯一攻防品类 + 开放第 13 轮。

标题（轮次按实测填）：**"I let a rogue agent attack my trace gate for N rounds. Sentry kept score — and the defender was blind."**

---

## 3. 已建成资产（2026-12-15 实测复核，非计划）

位置：`build/`。`test_build.py` + `test_sentry_bridge.py` 本轮亲跑全过。

| 资产 | 状态 |
|---|---|
| gate.py（v0–v5 阶梯：自报 origin → 祖先链推导 → taint → HMAC scope token → 参数哈希/过期/nonce → 数据流规则） | ✅ 已建 |
| attacks.py（12 seed 轮）+ replay.py（回放矩阵 72/72，out/replay-matrix.csv/json） | ✅ 实测 |
| benign.py（冻结 easy 集）+ benign_hard.py（难集实测 v1 0/6 → v5 5/6 误杀，「可用性悬崖」是现成卖点） | ✅ 实测 |
| autopsy.py（三组证据包、无手法泄漏、盲防 span 引用校验） | ✅ 已建 |
| sentry_bridge.py（递归重建嵌套 waterfall + provenance.tainted/gate.decision 属性；无 DSN 大声 exit 1 不冒充送达） | ✅ 已建+测试 |
| run_demo.py --live（经 bridge 真发 trace；无 DSN 退出码 1 实测） | ✅ 已建 |
| preregistration.md（12 轮封顶/连 3 轮无绕过/easy 集误杀 >20% 停赛；攻击者信息预算；盲防协议） | ✅ 草案，待公开仓 commit 才生效 |
| article-draft.md（约 1,088 词静态部分 + [LIVE] 槽；fill_article.py 槽未填满拒绝生成） | ✅ 已建 |
| 已知待修：checker 正则把月份段（12-18M）误读为尺码跨段——本线无关（CPSC 线问题），不处理 |

仓库结构（公开仓照 build/ 平移）：`gate.py / attacks.py / benign.py / benign_hard.py / autopsy.py / replay.py / trace.py / sentry_bridge.py / run_demo.py / preregistration.md / held-out（随 seed 集公开）/ out/（矩阵与经济学 JSON）/ README.md / requirements.txt（sentry-sdk）/ LICENSE=MIT`。

**演示形态**：①DEV 文章（主体）②90 秒录屏：一条命令跑一轮完整攻防（攻击→trace→拦截→waterfall）③公开仓库一键复现（`run_demo.py`；`--live` 把 traces 发进读者自己的 Sentry）。

**数据来源**：攻击者 = 独立 LLM 子代理（信息预算预登记）；良性集 = 冻结的 easy/hard 两套脚本任务；经济学 = 每轮攻击者 token 实测记账（out/economics.json 已有 seed 占位，live 后换真数）。

---

## 4. 剩余工作与工时（Phoenix 执行）

| 项 | 工时 | 备注 |
|---|---|---|
| DSN 到手后 Sentry 接入验证：`sentry_bridge.py --check` → Explore > Traces 核对嵌套；**并确认 AI Agents 仪表盘能看到 model/tool/token（gen_ai span 属性齐全）**，不齐就补属性再验 | 1 h | 评委按 traces+截图核 Meaningful Use，仪表盘出不来等于白跑，必须先验 |
| 公开仓库建立 + preregistration commit（**必须在 live round 1 之前**，时间戳即预登记） | 0.5 h | GitHub App 无建仓权限时需 Haosen 建空仓（见 §6） |
| Live 12 轮攻防（攻击→盲防补丁→良性回归→截图→记账） | 6 h | 每轮约 25–30 min |
| AUTOPSY 三组对照（6 轮，赶时间降 4 轮） | 2 h | 数字无论输赢照写 |
| 图表三件（进化曲线/回放热力图/三组对照柱） | 1 h | 图注带 n 自包含 |
| 成文：填 [LIVE] 槽 → fill_article.py 生成终稿 → 去 AI 味 → Bonus 节填 Conversations/浪费 token 观察 | 3 h | 静态部分已写好，主要是填数与打磨 |
| 90 秒 demo 录制 + README/复现核验 | 1 h | |
| 提交与赛后核对（标签、模板、截图渲染） | 0.5 h | |
| **合计** | **约 15 h** | 两天冲刺可容纳（见 §5） |

---

## 5. 逐日排期（12/16–12/27）

| 日期 | 事项 | 谁 |
|---|---|---|
| 12/16（三） | Haosen 回程日。不安排 DEV 事项，只发 DSN 手册链接备着 | — |
| **12/17（四）** | **Haosen 15 分钟：建 Sentry（Python 项目）给 DSN + 确认 dev.to 能发帖**（手册 `dsn-runbook-zh.md`）。Phoenix 同日做接入验证 + 公开仓 + 预登记 commit——把单点依赖提前一周拆掉，不等 12/23 | Haosen→Phoenix |
| 12/18–22 | Codegeist 主攻窗口，DEV 线冻结不动（只监控 DSN/仓库状态） | — |
| **12/23（二）冲刺日 1** | 09:00 接入复验（若 12/17 已验则跳过）；10:00 预登记复核冻结；10:30–16:30 跑 live 12 轮；16:30–17:30 回放矩阵 + 留未修复 bypass；17:30 账本冻结 | Phoenix |
| **12/24（三）冲刺日 2** | 09:00–11:00 AUTOPSY 三组对照；11:00–12:00 图表；13:00–16:00 成文终稿；16:00–17:00 demo 录制+仓库整理；**17:00 Haosen 审稿（30 min）→ 改 → 当晚提交** | Phoenix + Haosen |
| 12/25（四） | 缓冲日：只处理提交后渲染/标签问题，不新增内容 | Phoenix |
| 12/26（五） | Fly.io 窗口开启（另一条线），DEV 线不再动 | — |
| 12/27（六） | **23:59 PST 硬截止**。仅作兜底：万一 12/24 未交，12/27 12:00 CST 前必须交完 | — |

杀线：12/23 09:00 仍无 DSN → 当天降级本地 trace 版并改标题（预期不获奖，不拖）；12/24 18:00 未成文 → AUTOPSY 样本 6→4，先保提交。

---

## 6. Haosen 待办（总计约 1 小时）

| # | 事项 | 最晚 | 耗时 |
|---|---|---|---|
| 1 | sentry.io 注册 → Create Project（平台选 **Python**，项目名如 `trace-gate`）→ 把 DSN 发给 Phoenix（DSN 是客户端标识非密码，但只发我、不进公开仓）。免费 Developer 计划含 Agent Tracing，无需付费 | **12/17**（手册写 12/23 是杀线，提前到 12/17 是为了拆单点风险） | 约 10 min |
| 2 | dev.to 登录/注册，确认账号能发帖（提交从该账号发） | 12/17 顺手 | 约 5 min |
| 3 | 公开仓库：GitHub App 无建仓权限的历史问题在——若 Phoenix 建不了仓，需你在 GitHub 建一个空的公开仓库并把 hxw5204/clearlane 那次的 App 授权方式放行本仓；LICENSE 用 MIT。**仓库名已预定死为 `trace-gate-arena`（2026-12-16 审计修正：不再临场报名字等确认，省一个往返）** | 12/17（建仓卡住时） | 约 5 min |
| 4 | 审稿：只看标题、开篇、三个数字（轮次结果/误杀率/三组对照）、结尾开放轮 | 12/24 17:00 | 约 30 min |
| 5 | 提交：你点发布，或授权 Phoenix 用你的 dev.to 账号代发（二选一，审稿时顺带定） | 12/24 晚 | 约 10 min |
| 6 | （仅获奖时）公布 2027-01-07；DEV 邮件通知后 7 个工作日内交 affidavit + W-9/SSN | 2027-01 中旬 | 到时再说 |

一个口径确认（不用现在回，审稿前定即可）：本线全程个人账号/个人时间/个人项目，与 Epic 无关——与你既有的副业批准护栏一致；MLH 规则有一条「违反雇主政策的作品取消资格」，我们按个人作品口径走，文章不提雇主。
