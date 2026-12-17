# DEV×Sentry：DSN 卡点解除手册（Haosen 约 15 分钟，12-23 前）

截止 **12-27 23:59 PST**，3×$1,000。目标 12-24 提交。唯一前置依赖就是这个 DSN——没有它，Sentry 只是本地 JSON，敌对评委（Gemini 系）原话：赞助商比赛里跑 local fallback 等于没用赞助商产品，直接扣 4 分。

## 你做（15 分钟）

1. sentry.io 注册/登录 → Create Project → 平台选 **Python** → 项目名随意（如 `trace-gate`）。
2. 复制 DSN（形如 `https://<key>@o<org>.ingest.sentry.io/<project>`），发给 Phoenix。DSN 是可公开的客户端标识，不是密码，但仍只发给我、不进公开仓库。
3. dev.to 注册/登录账号（提交用），确认能发帖。
4. 完。其余 Phoenix：`pip install sentry-sdk`、跑 `SENTRY_DSN=... python3 sentry_bridge.py --check`、在 Sentry Explore > Traces 核对 waterfall 嵌套、截图、跑 live 轮次、填 article-draft.md 的 [LIVE] 槽、12-24 给你审稿（30 分钟）。

## 已做完、不等 DSN 的（2026-12-14 实测）

- gate v0–v5 + 12 seed 轮 + 回放矩阵 72/72 + AUTOPSY 三组证据包 + 盲防 span 引用校验：`test_build.py` 全过。
- **新** `build/sentry_bridge.py`：修掉旧转发把 span 拍平的致命伤——递归重建父子嵌套、打 `provenance.tainted/gate.decision` 属性、flush 后才返回；无 DSN 时**大声失败**（exit 1），不许假装已送达。`test_sentry_bridge.py` 用 fake SDK 验过嵌套与属性。
- **新** `build/benign_hard.py`：难良性集实测 v1 0/6 → v5 **5/6 false-kill**。旧 0% 全版本是过拟合信号；新数字进文章当卖点（严格 gate 的可用性悬崖），比藏着强。
- `article-draft.md`：Sentry waterfall 开篇、5 分钟复现、[LIVE] 槽位齐全，live 轮次跑完填数即可。

## 扣分先报

1. **无 DSN = 当前 3/10**（Gemini 评委）；有真实 waterfall 截图 + live 轮次 → 冲 7–8。DSN 是单点，12-23 前不到就降级本地版并改标题，预期不获奖。
2. seed 矩阵是设计好的梯子，文章里已明说 scripted regression，不冒充 live 证据；live 攻击者太弱/太强都按预登记如实写。
3. v5 误杀 83%（难集）若 live 良性也这么高，文章结论转「v3 是甜点、v4/v5 需 UX 修复」——已写进草稿，不硬凑胜利。
4. 公开仓库 + held-out 集 + 90 秒 demo 尚未做（12-24 计划内）；预登记须 live 轮次前 commit 到公开仓才算数。

## 杀线

12-23 09:00 无 DSN → 当天降级决策，不拖到 12-27；12-24 18:00 未提交 → 砍 AUTOPSY 样本 6→4 保提交，盲防+回放矩阵不砍。
