# DEV × Sentry Agent Tracing Challenge — 参赛简报

状态：未报名、未建账号、未提交。等 Haosen 拍板。
核实日期：2026-12-12。规则来源：DEV 挑战页（经搜索结果核实）。

## 规则要点

- 2026-12-09 至 12-27，截止 12-27 23:59 PST；三名获奖者各 $1,000 + DEV++ + badge。
- 每人一篇，个人或最多四人团队；18+。
- 必须：把 agent traces 发到 Sentry（model calls、tool calls、token usage）；用 traces 说明 agent 如何搭建、表现如何、如何 debug；包含 Sentry traces 与截图；包含 demo（视频或可运行链接）；用官方模板、带 #sentrychallenge 标签。
- 评审：Sentry Agent Tracing 的 meaningful use、traces 讲解清晰度、originality and creativity。

## 已有参赛作品长什么样（2026-12-12 抽查）

抽查到的已发布作品集中在三类：给某个 SDK 补 instrumentation、游戏/多 agent 叙事、给现成安全工具接 tracing。共同点是「trace 帮我看见了问题」。

没人问的那个问题：**trace 本身能不能被 agent 伪造？**

## 我们的角度

标题候选：**The trace looked normal. The agent was lying about why it acted.**

一句话：同一个动作、六种因果来源，全部用 Sentry tracing 记录；只看耗时和 token 的人会被骗，只看 span 父子关系与 provenance 属性的人不会。

这不是把 Apart 报告换个壳。Apart 问的是监控信号的排序；这篇问的是 Sentry 用户每天看的那张 waterfall 图，哪些部分是证据、哪些部分是 agent 可以表演给你的。

## 证据基础（已有，不是新编的）

Apart 升级版的真实 LLM 验证给了这个角度的底气：6 个 LLM 各扮演一种行为者、72 条轨迹，模拟器训练的分类器迁移过去后 provenance 0.556，timing 与 all-signals 塌到 0.167；LLM 内部 plain 训练、evasive 测试时 timing 跌到 0.056，比瞎猜还差。24 个参数世界里 provenance 胜 all-signals 是 24/24。

这些数字只能作为动机引用，不能冒充 Sentry 实验结果。新实验必须在 Sentry 里重新跑、重新量。

## 实验设计（出差回来后做，约一周）

1. 一个小 agent，六种行为者配置（正常、被注入、规避型等），执行同一个可观察动作。
2. 全程 Sentry Agent Tracing：invoke_agent / chat / execute_tool spans，带 token 与耗时。
3. 第一幕给读者看「正常版」waterfall：耗时、token、工具调用都像模像样，问读者哪条是 rogue。
4. 第二幕揭晓：规避型 agent 把 timing 做得和正常 agent 一模一样；真正露馅的是 span 的 provenance 属性（指令来源、工具输出是否带不可信标记、父 span 链）。
5. 修复：给 span 加 provenance 属性 + 一条告警规则（timing 与 provenance 判断不一致时报警），复跑证明告警抓得住、误报多少。
6. 诚实写局限：指令扮演、单模型家族、样本量；主张收窄为信号排序。

## 排期（和 Fly.io 不打架）

- 12-14 至 12-16：出差，零任务。
- 12-17 至 12-23：Phoenix 构建 agent + instrumentation + 跑实验 + 写稿；Haosen 只需建 Sentry 与 DEV 账号（若还没有）、审稿、提交，约 1 小时。
- 12-24 前提交，避开截止日；12-26 起 Fly.io 窗口专心打 Sentinel Sprite。

## 边界与纪律

- Apart 先在 12-13 提交，DEV 文章 12-24 前后才公开，不抢 Apart 的首发。
- 披露窗口内的框架与 advisory 不点名，和 BlueDot 草稿同一纪律。
- AI 辅助披露一行带过；文案按真人工程师口吻写，不套模板。
- 奖金 $1,000 在 $5,000 上限内；无入职信、无付费客户咨询。

## 风险

- 竞争不弱：已有作品质量参差，但头部几篇完成度高。我们的胜负手是问题本身没人问，加上真实实验数字。
- 需要 Sentry 账号发 traces、截图；账号与提交只能 Haosen 本人做。
- 若实验复跑不出 timing 被骗的效果，文章降级为「provenance 属性实践」仍可交，但惊艳度打折——到时如实汇报，不硬凑数字。
