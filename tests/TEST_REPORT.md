# 测试与实测数据汇总

> 全部数据来自真实运行。测试代码在 `tests/`，运行输出存档在 `examples/evidence/`。

## 一、自动化测试套件（14 个文件，全绿）

| 测试文件 | 覆盖点 | 结果 |
|---|---|---|
| test_route_preview.py | 路由一致性：6 组固定用例 + 30 组随机种子用例（seed=20261130），验证 route_preview 与 assign_task 同源 | **36/36 PASS** |
| test_v21_states_concurrency.py | v2.1 终态语义 + 并发组互斥 | PASS |
| test_capability_routing.py | 能力路由：needs ⊆ capabilities 匹配、preferred_agent 优先、track_record 排序 | PASS |
| test_mcp_protocol.py | MCP JSON-RPC 握手 / tools 列表 / 工具调用全链 | PASS |
| test_qa_gates.py | QA 门双跑（工人自跑 + 总控复核）、expect_exit / expect_contains / 超时 | PASS |
| test_qa_actor.py | QA 回执 actor 语义 | PASS |
| test_budget_hardstop.py | 预算硬停：超限挂起 + 自动升决策卡（A/B/C 三选项） | PASS |
| test_release_dependents.py | 依赖自动解锁：done 触发 blocked/inbox 下游放行 | PASS |
| test_receipts_audit.py | 回执链 append-only 审计：一张 TEST- 前缀卡跑全状态链，逐行校验 | PASS |
| test_memory_layer.py | 记忆层 shared.md 读写 | PASS |
| test_memory_runid.py | run_id 换人不断档 | **15/15 PASS** |
| test_timeline_punch.py | bus_timeline 统一审计视图（include_punch） | **12/12 PASS** |
| test_alerts.py | bus_get_status 四类告警（心跳超时/预算超限/依赖就绪/孤儿卡） | **13/13 PASS** |
| test_route_upgrade.py | 路由升级回归 | PASS（回归 **15/15**） |

回归纪律：每批次收官跑全量回归，v2.3 收官回归 15/15 全绿（`examples/evidence/T20261130-006-selftest-regression.txt`）。

## 二、真机实测（Windows 桌面自动化）

| 实验 | 结果 | 证据 |
|---|---|---|
| 打卡器 v1.0 首次自动领单（WorkBuddy） | 22:27 打卡 → 22:28:56 自动完成，全链无人 | 规约第六节记录 |
| 打卡器 v1.3 窗口选择 | 悬浮球（11025 px²）正确排除；主窗（1140360 px²）正确选中；口令入框 verified=YES；回车发送 | `tests/test_v13_trae.ps1` 运行日志 |
| Trae accessibility 重启 | `--force-renderer-accessibility` 带参后 AX 树 274 元素生效 | 规约 8.8 重启验证清单 |
| WorkBuddy UIA 外部通道 | 二次实证死路（AX 树空壳），GCU 通道替代可用 | 规约 8.8 / 踩坑实录 #4 |
| 180s 键鼠空闲红线 | 用户活跃时 fail-closed 退出（exit 3），零误触 | 全部 punch-log |

## 三、端到端无人值守验证（TEST-V13E2E，最终考试）

```
02:30:27  总控派测试卡（总线计数+回执链自检+写验证报告，预算 10 分钟）
02:30:43  打卡器 v1.3 自动巡检触发：命中 Trae 主窗，口令入框 verified=YES，回车发送
02:33:00  Trae 无人介入自动领单干活，约 1 分钟完成
02:33+    产物 report.md 落盘；总控机器跑产物门 exit=0
02:34     测试卡按 TEST 规矩自动清场（卡+回执零残留）
```

- 全链 **4 分钟，零人工介入**
- 结论：派卡 → 打卡器 → 工人领单 → 干活 → 产物落盘 → 机器验收 → 清场，闭环成立
- 详见 `examples/evidence/TEST-V13E2E_report.md`

## 四、生产运行数据

| 指标 | 数值 |
|---|---|
| 真实任务卡流转 | 25 张（v2.0~v2.3 全部归档 done，零丢失） |
| 收官总线终态 | inbox=0 / doing=0 / blocked=0 / done=25 |
| 工人执行 | Trae（工程类）+ WorkBuddy（文档/检索类）按能力路由分单 |
| 验收 | 全部经 QA gate 机器复核 + 总控 acceptance 逐条验收（`review` 回填 APPROVED） |

## 五、复跑指南

```powershell
# 单元测试（在仓库根目录）
python tests/test_route_preview.py
python tests/test_receipts_audit.py
# ……逐个或全部

# 真机打卡实测（需 Windows + 目标应用在运行，注意 180s 空闲红线）
pwsh -File tests/test_v13_trae.ps1
```

> 测试卡统一用 `TEST-` 前缀，测完按规矩清场零残留——总线只留真实业务卡。
