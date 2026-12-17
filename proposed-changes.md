# 修改提案 — DEV×Sentry 草稿/预登记（普查臂提案，待四方裁决后落盘）

状态：**提案，未落盘**。按 Haosen 2026-12-16 多 agent 铁律，本臂只出提案；
Claude 评委臂、ChatGPT 红队臂、Gemini 侦察臂到齐后由 Phoenix 汇总裁决，统一改 article-draft.md / preregistration.md。
数据依据：rescan-2026-12-16.md（DEV 全量 ≈195 条，14 篇全文深读）+ Gemini 侦察臂外部五家（本臂未独立复核，已逐项标注）。

## P-1 致谢名单草案（替换草稿现「Related work, credited」段的名单部分）

DEV FAQ 口径：非平凡先行工作必须致谢。建议分两层：正文点名（机制相邻）+ 一句集体致谢（主题相邻）。

**正文点名（6 家，各一句机制级说明，现草稿只有 AgentTaint 1 家）：**
1. **AgentTaint**（Marouane2005，本挑战）——保留现有致谢。MCP 工具调用按参数 provenance 给 ALLOW/CONFIRM/BLOCK。
2. **Repair Lab**（whatever0148cmd，本挑战）——第二个 agent 只凭 trace 诊断预埋 bug 并打补丁、回放验证；
   是本场唯一另一篇「让 agent 读 trace 做修复决定」的作品。
3. **DepGuard**（falafel001，本挑战）——引用 ID 的 provenance 校验 + 五版回归评分；其 guardrail 与评分 oracle
   共用抽取代码导致共享盲点、作者自查后撤回「归零」主张——建议在方法论处正面引用（见 P-2）。
4. **Vexinter**（facundo_oyola，本挑战）——独立验证层从不看 agent 自述、只查记录系统，三态裁决含 inconclusive。
5. **ForecastOps**（pickle-scout，本挑战）——工具契约携带 provenance + 第二个 agent 验证证据身份 + 输出数字 grounding 门禁。
6. **CoDeL / AgentSafeEvo / rotalabs-redqueen**（外部，见 P-2 第 4 条）——攻防共演化与进化红队的先行工作，「Red Queen」命名来源之一。

**一句集体致谢（主题相邻，各给链接即可）：**
mycroftsherlock 的注入探针 harness（评估器假通过）、Cutoff（samarth_kumble，检查者成绩单）、
kantor-ai-scout（maman_rusmana，模型推翻自家门禁）、A.GRID（nohosa，确定性前置安全门）、
FlowSeal 与 ReplayRCA（外部，Gemini 臂）、QuoteGate（hongpengtan0max，确定性 guard 拥有裁决）。
TraceGate（wei_lian_009）不进致谢名单——机制无关，仅名字相近，处置见 P-3 第 5 条。

## P-2 差异化论证草案（对最相邻前三 + 外部共演化，写机制不写形容词）

现草稿差异化段只对 AgentTaint 一家。建议扩为四段：

**vs AgentTaint**（保留现稿骨架，补一句）：「AgentTaint 的门禁测的是两个固定收件箱、guard 开/关各一次运行；
我们的门禁测的是 12 轮里逐轮变招的攻击者——攻击者每轮拿到上一轮被拦 trace 的摘要再改手法——
以及一个看不到攻击者提示、看不到门禁源码的防御者，它的每条补丁规则必须引用 trace 里的 span ID，
且每个补丁都要对全部历史攻击重跑回放矩阵才算数。」

**vs Repair Lab**（新增）：「Repair Lab 的第二个 agent 诊断的是预埋的代码 bug，且它能读源码；
我们的 AUTOPSY 把诊断本身做成受控实验：同一批失败轮次、同一个钉版诊断模型，唯一变量是证据包
（只有结果 / 常规日志 / 完整 Sentry trace），诊断结论用机械评分判定（标签对上 + 提出的修复经回放验证
且误杀 ≤20%）。它测的是一个修复者的迭代（v1 修 1/8 → v2 修 5/8，变量是事实预抽取）；
我们测的是证据类型本身对诊断质量的因果效应。」

**vs DepGuard**（新增）：「DepGuard 证明了 provenance 校验能抓引用造假，也证明了检查者与裁判共用
同一段抽取代码时两边会瞎在同一处——他的『归零』主张因此被自己撤回。我们按这条教训设计：
回放矩阵的判定、AUTOPSY 的评分都不与 gate 共用实现，评分器只读账本与 trace 导出。
另：他的版本迭代由人驱动、场景固定；我们的 gate 版本是盲防 agent 在攻防轮次中产出的，
每个版本都要过攻击×版本全矩阵。」

**vs 外部共演化（CoDeL / AgentSafeEvo / rotalabs-redqueen）**（新增，防评委拿外部工作拆「首创」）：
「攻防共演化不是我们发明的：CoDeL 用 MCTS 让攻击者与防御者共演化抗间接注入，AgentSafeEvo 做攻击-防御共演化，
rotalabs 的 Red Queen 用 MAP-Elites 进化红队并带确定性回放。我们没做的他们做了的事如实列在这里；
我们多做的是三件他们没组合在一起的事：①防御者盲——只见 Sentry trace 与门禁裁决、补丁须引 span ID；
②每个补丁过攻击×门禁版本全回放矩阵、结果预登记后才跑 live 轮次；③收官的 AUTOPSY 受控诊断实验。
主张只落在组合与这三件上，不落『共演化』或『Red Queen』概念本身。」

## P-3 主张收窄清单（逐条：现表述 → 问题 → 建议新表述）

1. **ready-to-build §2「没有任何一篇是对抗性/攻防题材」** → 已被复扫证伪（AgentTaint 防御门禁、A.GRID 安全门、
   mycroftsherlock 注入 harness 均为安全/攻防题材）。
   → 改为：「截至 2026-12-16 复扫（≈195 条），安全/门禁/验证主题约 10 篇，但无一篇集齐自适应攻击者+盲防+
   回放矩阵+受控尸检；最相邻为 Repair Lab（④◐⑤◐）与 AgentTaint（门禁底座）。」
2. **任何「首创共演化 / 首个 Red Queen 红队」类表述**（含内部文档与口头口径）→ CoDeL、AgentSafeEvo、
   rotalabs-redqueen 在先（Gemini 臂）。
   → 一律删「首创/首个」；「Red Queen」只作描述性标签使用并在致谢中注明 rotalabs-redqueen 在先。
3. **草稿现差异化句「not a fixed injected inbox, but an adaptive attacker and a blind defender evolving
   against each other」** → 对 AgentTaint 成立，但单独读像在声称共演化本身新颖。
   → 按 P-2 第 4 段加外部对照后保留；或收窄为「…evolving against each other *in this arena, under
   pre-registered rules*」并紧跟外部致谢句。二选一由裁决定。
4. **「provenance gate」底座主张** → AgentTaint（DEV 内）+ FlowSeal（外部）同族在先。
   → 草稿口径保持「makes the same bet」式承认（现稿已有，好），确保任何场合不说「我们提出 provenance 门禁」；
   新颖性只落在 span 祖先链实现 + 攻防/AUTOPSY 组合。
5. **仓库名 trace-gate-arena vs TraceGate（wei_lian_009，12-16 已发帖）** → 机制无关但名字先发；
   评委同场检索会先撞到对方。本臂建议（裁决项）：**趁仓库未公开、预登记 commit 未做，改名**，
   候选方向 = 避开 TraceGate/Trace*Gate 构词（如 arena 本名另起：`red-queen-arena` 又与 rotalabs 命名相近，
   需一并避；具体名由裁决定）。若裁决保留原名，则草稿与 README 各加一句显式区分声明。
   注意：改名涉及 ready-to-build §6 与 DS-04 已「预定死」的口径，须 Phoenix 裁决后统一改，不在本臂权限内先动。
6. **preregistration.md** → 经查无先行工作/新颖性主张（纯协议），**无需改**；仅建议在仓库 README 的
   related-work 段落同步 P-1/P-2 的最终版（README 尚未建，属 12/17 建仓批，一并裁决）。

## P-4 与 Gemini 侦察臂对账（出入单列）

**一致**：①DEV 内无 ≥3 要素重合、角度可辩护；②外部五家拆散占要素、组合仍成立；
③致谢必须扩名单、共演化与 Red Queen 命名不得称首创。

**出入/补充（本臂普查对 Gemini 口径的三点修正）**：
1. Gemini 说「DEV 条目内未发现比 AgentTaint 更近的」——按五要素标尺需分半句：**gate/攻击半边**成立
   （AgentTaint 仍是最相邻）；**AUTOPSY 半边不成立**——Repair Lab（④◐⑤◐）比 AgentTaint（⑤○）更近，
   且 Gemini 汇总未提 Repair Lab。建议四方口径统一为「分半边」表述。
2. Gemini 汇总未列 mycroftsherlock（注入 harness+评估器假通过）与 A.GRID（确定性安全门）两篇安全题材 DEV 条目；
   本臂已全文核实并入第二梯队。它们不改变结论，但致谢集体名单应含 mycroftsherlock 与 A.GRID。
3. TraceGate 名字撞车是本臂新发现（12-16 12:21 UTC 发帖，可能晚于 Gemini 侦察时点），Gemini 侧无此项；
   已单列 P-3 第 5 条待裁决。

## P-5 留给裁决的开放点

1. TraceGate 改名与否（P-3.5）——影响 DS-04/ready-to-build §6 已锁口径，须 Haosen 或 Phoenix 裁决。
2. P-2 第 3 条的 DepGuard 段是否把「按他的教训设计」写进正文——姿态收益（方法论同盟）vs 篇幅，裁决定。
3. 外部五家（CoDeL 等）本臂未独立复核原文，仅据 Gemini 臂回报落提案；裁决落盘前建议任一臂抽核
   CoDeL 与 rotalabs-redqueen 原文各一篇再定稿（防二手转述误差）。
4. DS-05 回填已由本臂执行（见登记册）；「12/23 提交前再复扫」安排保留不变。
