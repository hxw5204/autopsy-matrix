# DEV×Sentry 提交清单（只差 DSN 粘贴版，2026-12-14）

截止 12-27 23:59 PST，3×$1,000，目标 12-24 提交。当前无 DSN = 约 3/10（赞助商比赛没用赞助商产品）；有真实 waterfall + live 轮次冲 7–8。

## 本轮已补（实测）

- **拍平旧路已删**：`trace.forward_to_sentry` 原把 span 全拍成兄弟节点（文章自曝的 bug 代码里还在），现委托 `sentry_bridge.forward` 保留嵌套；无 DSN 返回 False 不冒充送达。
- **`run_demo.py --live`**：本地矩阵 + easy/hard 良性误杀 + 导出；`--live` 经 bridge 真发 round-2 trace 到 Sentry，无 DSN 大声 exit 1（实测）。hard 良性数字进 `out/benign-hard.json`：v1 0/6、v2 1/6、v3 1/6、v4 4/6、v5 5/6。
- **预登记歧义已修**：停止规则「良性误杀 >20%」原未指明哪套——hard 集 v5 已 83%，按字面 round 1 前就触发停赛。现写明：停止规则只看冻结 easy 集，hard 集纯诊断。
- **文章填充器** `build/fill_article.py` + `live-results.template.json`：live 数填 JSON 后一键生成带 DEV frontmatter 的 `article-final.md`；任一槽未填拒绝生成（实测 dummy 全填可生成、缺项 exit 1）。文章静态部分扩到 1,088 词（ancestry 论证 + 开放挑战段），live 表格/AUTOPSY 填入后约 1,400 词。
- `requirements.txt`（sentry-sdk）、`.gitignore`（.env/__pycache__/out）已备。`test_build.py` + `test_sentry_bridge.py` 全过，矩阵 72/72。

## DSN 到手后顺序（顺序不能乱）

1. `pip install -r requirements.txt`，`SENTRY_DSN=... python3 sentry_bridge.py --check` → Sentry Explore > Traces 核对嵌套 waterfall，截图 2。
2. **公开仓库 + 预登记 commit 必须在 live round 1 之前**（时间戳是预登记成立的全部依据）：推 `build/` + preregistration.md，held-out 集一并公开，LICENSE 选 MIT（待 Haosen 确认）。
3. 跑 live 轮次（攻击者信息预算/盲防 span 引用按 preregistration），每轮截图 1 张 blocked waterfall。
4. AUTOPSY 三组诊断（6 轮，赶时间 4 轮）。
5. 填 `live-results.json` → `fill_article.py` → Haosen 审 30 分钟 → DEV 发布（published: true），确认挑战 tag/提交入口按官方帖要求（发布前再核官方规则页，本文未联网复核 DEV 规则）。
6. 90 秒 demo（可选，时间够再录，不阻塞提交）。

## 扣分先报

1. 无 DSN 仍是单点：12-23 09:00 无 DSN → 当天降级本地版改标题，预期不获奖，不拖到 12-27。
2. seed 矩阵 72/72 是设计梯子，文章已明说 scripted regression；live 攻击者强弱未知，按预登记如实写。
3. v5 hard 误杀 83%：文章结论已转「v3 甜点、v4/v5 需 UX 修复」，不硬凑胜利。
4. DEV 官方规则（tag、字数、是否必须公开仓库链接）本轮未联网复核，发布前核一遍。

## 只需 Haosen 定

**1 个数：DSN 到手日期**（sentry.io 建 Python 项目复制 DSN，约 15 分钟，见 `dsn-runbook-zh.md`；顺带确认 dev.to 账号能发帖、公开仓库名/LICENSE=MIT）。12-23 前给，12-24 交。
