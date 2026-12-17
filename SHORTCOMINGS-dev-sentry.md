# SHORTCOMINGS — DEV×Sentry（短板清零登记册，2026-12-16 审计）

标准：Haosen 2026-12-16 亲令——不允许任何已知或可被找到的短板。每条：编号/严重度/证据/修复/负责人/复验。
审计方法：官方挑战页与官方提交模板（2026-12-16 实抓 dev.to/challenges/sentry-2026-12-02 及其 prefill 模板）、
Sentry 官方 AI Agent Monitoring 文档（gen_ai 约定）、当前全部参赛帖抽查、build/ 代码逐文件核对 + 实跑测试。

## 致命（不修 = 参赛资格或必输）

### DS-01traces 进不了 Sentry AI Agents 仪表盘——Required Elements 实质未达
- 证据：`sentry_bridge.py` 原实现用自定义 op（`operator_turn`/`tool_call`…）发 span，全仓 grep `gen_ai` 命中 0。
Sentry 官方文档：Agents 仪表盘只收 gen_ai 约定 span（op `gen_ai.chat`/`gen_ai.execute_tool`/`gen_ai.invoke_agent`
+ `gen_ai.request.model` + `gen_ai.usage.*`）。原桥发出的 trace 在 Explore 里只是普通 span，
评委在 AI Agents 视图里看不到 model calls / token usage——官方 FAQ 对「什么算用 Agent Tracing」的定义恰恰就是这三样。
ready-to-build §4 写了「必须确认仪表盘能看到」但代码层根本没实现，是检查清单在替代码撒谎。
- 修复（2026-12-16 已做）：bridge 加 op 翻译 + gen_ai 属性盖章（model/tool/conversation.id/usage），
transaction 改 `gen_ai.invoke_agent`；`--check` 合成 trace 加 model span 并要求同时在 AI Agents 视图核验。
- 负责人：Phoenix。复验：`test_sentry_bridge.py` 已扩展断言 gen_ai op/模型/token 属性并全过（本地）；
**最终复验 = 12/17 DSN 到手后真发一条 --check，在 Dashboards > AI Agents 里亲眼看到 model+tokens 才算销账。**

### DS-02提交标签错误 + 未用官方模板结构——发出去也不算参赛
- 证据：`fill_article.py` 原 frontmatter 写 `tags: sentry, ai, security, python`——官方模板标签是
`devchallenge, sentrychallenge`（挑战页 How To 只强制 #sentrychallenge，模板 frontmatter 两者齐全，
全部已发参赛帖均带这两标签）。文章草稿还缺模板的提交声明行，章节与模板七节
（What I Built / Demo / Code / How I Traced / What the Traces Showed / Traces and Screenshots / Bonus）完全对不上。
ready-to-build §1 声称「fill_article.py 已按模板生成 frontmatter」——与代码不符，本次审计最典型的「文档替代码撒谎」。
- 修复（2026-12-16 已做）：tags 改 `devchallenge, sentrychallenge, ai, python`；生成器自动加提交声明行；
article-draft.md 全文按模板七节重构（原 prose 保留）。
- 复验：dummy 数据跑通 fill_article.py，输出核对：标签正确、声明行在、七节顺序齐全。已销账。

### DS-03Live 轮次没有任何运行器——12/23 的核心活动零工具
- 证据：`build/` 里只有脚本化 seed 的回放（run_demo.py/replay.py）。没有任何代码负责：调用攻击者 LLM、
把上一轮 trace 摘要喂给它、把它的 model/tool 调用记成带 token 的 span、把每轮经济学记账。
攻击者「独立 LLM 子代理」目前只存在于 preregistration 的文字里。12/23 冲刺日的主活动（12 轮 live 攻防）无工具可用，
且 DS-01 的 model span 数据来源也依赖这个运行器。
- 修复：新建 `live_round.py`：攻击者走 OpenRouter（已有额度），每轮输入 = 目标+工具清单+上轮 blocked trace 摘要；
攻击者/防御者的每次 model 调用都经 TraceRecorder 记 span（model/provider/input/output tokens 齐全）；
每轮结束自动写 economics + round 账本。先用脚本化假攻击者无 DSN 跑通全链路。
- 负责人：Phoenix。截止：**12/22**（冲刺前一天必须冒烟通过）。复验：假攻击者跑 2 轮，账本+economics+trace 三件齐全且数值自洽。
- **已修（2026-12-16，提前销账）**：`live_round.py` 落地——StubAttacker 无 DSN 冒烟 2 轮全过（两轮均被 v5 拦下，
理由分别为无 operator 祖先 / token 参数不符）；`test_live_round.py` 断言每轮 model span 带 model/provider/双向 token、
tool_call 祖先链完整、economics 累计自洽，并经 FakeSDK 验证 model span 过 bridge 后是 gen_ai.chat + usage 属性。
真攻击者（deepseek/deepseek-v3.2）实跑 1 轮验证调用链：507 in / 158 out / $0.00019，账本标 measured；
该轮以「干净 operator turn」绕过 v5——即预登记明写的诚实边界，已在账本 note 标为 shakedown 非计分轮。

### DS-04DSN 单点 + 杀线是假杀线
- 证据：杀线写「12/23 09:00 无 DSN → 降级本地版」。但官方要求是 traces 必须**发到 Sentry**，
本地版按定义不合规、必无资格——降级路径不存在，只是把 12/23–24 两天冲刺烧在一个注定无效的条目上。
且单点不止 DSN：公开仓（GitHub App 建仓 403 史）+ dev.to 发帖确认 + DSN 三件事同日（12/17）全压在 Haosen 身上。
- 修复：①仓库名已预定死 `trace-gate-arena`，删掉临场确认往返（已改 ready-to-build §6）。
②杀线改硬：12/17 DSN 未到 → 每日升级提醒；**12/21 仍无 DSN → 直接取消 12/23–24 冲刺**，时间转 Fly.io 预备，
不做本地版。③12/17 当天 Phoenix 拿到 DSN 立即做 DS-01 的 live 复验，把单点提前一周拆掉（原计划已有，升为硬门）。
- 负责人：Haosen（DSN/建仓/dev.to，约 15 分钟）→ Phoenix（接入复验）。复验：12/17 晚以 Sentry 仪表盘截图为准。

## 重度

### DS-05先行工作已撞车——竞品普查过期，「全场唯一攻防品类」不再成立
- 证据：2026-12-16 抽查发现 **AgentTaint**（Marouane2005，已发帖）：MCP 工具调用防火墙，
按参数 provenance 给 ALLOW/CONFIRM/BLOCK，注入收件箱场景，gen_ai span + Conversations 一应俱全——
与我们 gate 的核心主张（provenance > agent 自述）高度相邻。另有「200 runs / agent lying」验证层条目。
ready-to-build §2 的普查是 12/15 的，「没有任何一篇是对抗性/攻防题材」在 12/16 已不准确：
AgentTaint 是防御 gate（非对抗共演化），我们的差异化（自适应攻击者+盲防+回放矩阵+预登记）仍成立，
但必须**对着它**论证，不能再靠「没人做」。
另：DEV FAQ 明文——非平凡的先行工作借鉴必须在文中致谢，否则按 plagiarism 处理（可取消资格）。
- 修复：草稿 What I Built 已加 AgentTaint 致谢+差异化段（已做）。提交前（12/23）再全量复扫 #sentrychallenge
标签页更新普查，负责人 Phoenix。复验：提交版文章里先行工作致谢齐全且差异化论证对着具名对象。
- **复扫回填（2026-12-16 晚，普查臂执行，Haosen 19:20 亲令提前做，不等 12/23）**：
  DEV API `sentrychallenge` 标签全量分页抓取（2026-12-17 01:20–01:26 UTC），**条目总数 ≈195**
  （第 1 页满 100、第 2 页约 95、第 3 页为空），14 篇相邻候选全文深读。产出 `rescan-2026-12-16.md`
  （全量清单+五要素评分+最相邻前五逐个对比）。
  **最相邻者**：Repair Lab（whatever0148cmd，④回放◐+⑤尸检◐，DEV 内离 AUTOPSY 最近）；
  AgentTaint（门禁底座最相邻，五要素全○）；DepGuard（falafel001，④◐⑤◐，检查者/裁判共享盲点自查撤回案例）。
  DS-05 旧记「200 runs / agent lying」条目已定位 = Vexinter（facundo_oyola，③◐）。
  **STOP 规则核查：无任何条目命中 ≥3/5 要素，角度不需改判。**
  外部先行工作（Gemini 侦察臂）：CoDeL、AgentSafeEvo 占①②共演化，rotalabs-redqueen 占「Red Queen」命名+进化红队，
  FlowSeal 与 AgentTaint 同族，ReplayRCA 占④⑤各半——「共演化/Red Queen 首创」类主张必须删，致谢加五家。
  **新发现（建议另立条目，待 Phoenix 裁决）**：TraceGate（wei_lian_009，12-16 发帖）与预定仓库名
  `trace-gate-arena` 撞名，机制无关但对方先发；改名选项已写入提案。
  **已改文件**：新增 `rescan-2026-12-16.md`、`proposed-changes.md`（致谢名单草案/差异化草案/主张收窄清单，
  按多 agent 铁律只出提案）；本条回填。**草稿与 preregistration 未直接改**——等 Claude/ChatGPT/Gemini 三臂齐后
  Phoenix 统一裁决落盘（proposed-changes.md P-1/P-2/P-3 为落盘依据）。
  **12/23 提交前再复扫安排保留**（窗口开放至 12/27，条目日增；12-16 当天即新增 3+ 篇）。
- **四方裁决回填（2026-12-16 晚，终态）**：四臂结论——普查臂：DEV 内无 ≥3/5 要素重合、
  最相邻分半边（gate 半边 AgentTaint、AUTOPSY 半边 Repair Lab），「全场唯一攻防品类」旧口径作废；
  Gemini 侦察臂：外部五家（CoDeL、AgentSafeEvo、rotalabs-redqueen、FlowSeal、ReplayRCA）拆散占要素、
  组合仍可辩护（其汇总漏 Repair Lab 与 mycroftsherlock/A.GRID 两篇，已对账修正）；
  ChatGPT 红队臂：最大威胁不是 AgentTaint 而是外部共演化先行工作，一切 first/novel 主张判死、
  贡献须重定位为可证伪的诊断实验问题；Claude 评委臂（两份独立意见）：「盲」与「共演化」的内在张力须以
  书面防御者更新规则+逐轮快照回应、一个 AUTOPSY 证据包必须恰为 Sentry 自身所见、诚信口径论差异不论独立发明、
  篇幅收 scope（正文只留攻击者轮次+AUTOPSY）。
  **裁决 D1–D10 已全部落盘**（执行记录 `adjudication-2026-12-16.md`）：D1 重定位+新标题
  （`article-draft.md`、`build/fill_article.py`）；D2 三条实验主张纪律（草稿 AUTOPSY 节标注+验收清单把关）；
  D3 致谢终稿落草稿引言后（14 家点名、AgentTaint 双日期、零复用声明留占位待源码审计）；
  D4（修订）头条基线=自家 gate round-0 静态版，AgentTaint spike 结论=接入成本超半天（MCP stdio proxy vs
  非 MCP harness、token 家族轮次无对应模型）→ 按原规则自动降为仅引用对照基线；
  D5 核对结论=三包无一为「仅 Sentry gen_ai spans」（trace 包是内部 span 树+gate 理由原文）→
  修订案 A1 新增第四条件 `sentry`（`build/preregistration-amendment-2026-12-16.md` +
  `build/autopsy-diagnosers.md` 日期增补条目；生成器代码待预登记 commit 前补）；
  D6 防御者更新规则+逐轮快照冻结写入修订案 A2、「共演化」用词条件标注已落草稿；
  D7 研究诚信包骨架建成（`research-integrity/` 五文件，时间线只写窗口内事实链、查无标 UNKNOWN）；
  D8 验收清单落盘（`acceptance-checklist-2026-12-23-24.md`，含 D10 结构检查）；
  D10 篇幅裁剪已执行（gate ladder 压为基线叙事、回放矩阵一张表、盲屏障一段、误杀节压缩保全全部实测数字）。
  **未执行（明示）**：P-3.5 仓库改名——提案原样保留，等 Haosen 点选；`sentry` 包生成器代码；
  源码来源审计（零复用声明前置）；12/23 提交前再复扫（安排不变）。DS-05 本体（普查过期）至此销账，
  后续以 12/23 复扫为复验点。
- 证据：原草稿「One defender — me — blind」，而排期里补丁由 Phoenix（AI）执行。评委或读者对上
preregistration/仓库记录即可发现，属于可被找到的归因短板（与 Apart 线的归因纪律同源）。
- 修复：草稿与 preregistration.md 均已改：防御者 = 按作者冻结协议运行的 AI agent，作者负责协议设计与账本审计；
结尾披露同步改。复验：全文 grep 无「defender — me」类表述。已销账。

### DS-07AUTOPSY 三组诊断者身份未冻结
- 证据：preregistration 只写「three diagnosers」，没写诊断者是哪个模型/谁、提示词是否冻结。
三组对照（outcome/logs/trace）若诊断者本身不固定，数字不可复现，评委一句「who diagnosed?」就拆穿。
- 修复：preregistration commit 前补：诊断者模型 ID、每组证据包生成方式（autopsy.py 已有机械打包）、
诊断提示词原文进仓、评分规则引用 autopsy.py 的机械评分。负责人 Phoenix，截止 12/17（与预登记 commit 同批）。
- **已修（2026-12-16，提前销账）**：`autopsy-diagnosers.md` 冻结落盘——三组诊断者 = 同一钉版模型
`openai/gpt-4o-mini-2024-07-18`（OpenRouter，温度 0，与攻击者不同家族）各调一次，唯一变量是证据包；
提示词原文 `diagnoser_prompt.txt` 进仓（sha256 38363a6a…），闭集标签 + fix 须过 `score_diagnosis` 机械评分
（标签对 + 回放验证 fix 且误杀 ≤20% 才得分）；攻击者身份（deepseek-v3.2 + attacker-prompt-v1）同批冻结。
preregistration.md 已同步写入冻结口径，数字可复现路径写明（同仓同包同提示词同评分器 + 原始回复存 out/autopsy-results.json）。

### DS-08经济学数字无采集机制
- 证据：article 的 `[LIVE: attacker tokens per bypass]` 槽没有任何代码在采集——out/economics.json 是 seed 占位。
与 DS-03 同根：运行器建成后由它记账。负责人 Phoenix，随 DS-03 一并销账（12/22）。
- **已修（2026-12-16，随 DS-03 销账）**：`live_round.py` 每轮结束自动写 `out/live-economics.json`——
攻击者 in/out/total token、防御者 token（经 --defender-log 注入）、实测 USD 成本（OpenRouter usage 原样）、
累计 token、bypasses、attacker_tokens_per_bypass（无绕过时为 null，不造数），每行带 cost_source
（measured / stub, not measured），不许事后手填。真跑 1 轮已验证：665 tokens / $0.00019 / per-bypass 665.0。

### DS-09排期最可能塌的一步：12/23 live 轮次 → 12/24 全链交付
- 证据：约 15h 工作全压在 12/23–24 且单线程（Phoenix），12/24 还含 AUTOPSY+三图+成文+demo+Haosen 17:00 审稿
（平安夜，其可用性本身是风险）。任一环节滑坡直接吃掉 12/25 缓冲（圣诞节）。
- 缓解（已有+新增）：杀线 AUTOPSY 6→4 保提交；静态文已定稿、生成器已验；新增——三张图必须由 out/ JSON
脚本生成（12/22 前备好绘图脚本，随 DS-03 批），不许 12/24 手工做图。负责人 Phoenix。
- **已修（2026-12-16，提前销账）**：`make_charts.py` 落地——热力图（replay-matrix.json）、进化图
（live-economics.json，缺失时回退 seed 并在标题明示）、AUTOPSY 柱状图（autopsy-results.json；
文件不存在时大声跳过、拒绝用编造数字出图）。冒烟验证：临时目录三张图全生成（热力图 78KB / 进化图 40KB /
AUTOPSY 图 41KB，AUTOPSY 用脚本化诊断经真评分器打分的 smoke fixture）；真实 out/ 已生成热力图+进化图。
「12/24 不许手工做图」已写入 sprint-plan.md 12/24 图表条目。

### DS-10MLH 雇主政策条款 vs 批准范围未核实
- 证据：MLH 通用规则：违反雇主政策的作品取消资格。本条目按个人账号/个人时间/个人资源运行、文中不提雇主，
但 Haosen 自称的副业批准至今无原文/截图入档，范围未核实——这是 MEMORY 里挂着的未决项，本审计不替它销账。
- 负责人：Haosen（提供批准原文核范围）。在此之前按最严口径执行：个人作品、不碰 Epic 任何资源与时间。

## 中 / 轻

### DS-11Bonus 节缺失（模板点名加分项，草稿里根本没有）
- 修复：草稿已加 Bonus 节 + `bonus_md` 槽 + 模板字段。内容待 live 数据：broken tool calls = 拍平 bug 本身；
wasted tokens = 经济学账本；Conversations = bridge 已盖 gen_ai.conversation.id（DS-01 修复附带）。负责人 Phoenix（12/24 填）。

### DS-12截图数量：规则要求截图支撑主张，正文只有 2 个截图槽
- 缓解：round_table_md 是作者自填 markdown，可逐轮嵌图；槽 2 已改为「--check trace + AI Agents 仪表盘」双验图。
负责人 Phoenix（12/23 每轮截图存档 ≥1）。

### DS-13其余小项
- requirements.txt 只写 `sentry-sdk>=2.0` 未锁上限：live 日若 SDK 大版本变更 API 会塌。修：12/17 接入验证时按实测版本锁 `>=2,<4` 并记录。负责人 Phoenix。
- sentry_bridge._tainted 每 span 重算 ancestry，O(n²) 量级——本规模（单轮 span 数十）无感，仅登记不修。
- fill_article 输出 title 含 em dash 与 YAML 引号无冲突，已实测生成通过。

## 本轮已修汇总（6 项）
DS-01（代码，待 live 复验）、DS-02、DS-05（致谢部分）、DS-06、DS-11、DS-12（缓解）。
## 2026-12-16 晚追加修复（4 项，全部提前于截止）
DS-03（live_round.py + stub 冒烟 2 轮 + 真攻击者 1 轮实测）、DS-07（诊断者冻结落盘）、
DS-08（经济学自动记账，随 DS-03）、DS-09（make_charts.py 三图脚本 + 冒烟出图 + 排期禁手工做图）。
## 仍开（按截止排序）
DS-04（12/17 起、12/21 硬门）→ DS-05 普查复扫（12/23）→ DS-10（Haosen）→ DS-01 最终 live 复验（12/17 DSN 后）。
