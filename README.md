# Agent Next — 纯文件系统的多 AI Agent 任务总线

> **One file bus to rule your AI workers.** 把 Trae、WorkBuddy、豆包等多个 AI Agent 变成一台可调度、可审计、可无人值守的"工人池"——不需要任何服务器，只需要一个文件夹。

> **更名说明（2026-12-08）**：本项目原名 **AgentBus**。因行业内同名、近名产品较多（客服领域的 Agent Copilot / Agent 类产品已被广泛占用，"Bus" 语义也易与消息队列中间件混淆），为了让这个由本人独立开发、独立维护的项目拥有更强的**个人印记与 IP 辨识度**，即日起正式更名为 **Agent Next**——"Next" 同时暗含本项目对多 Agent 协作"下一代工作方式"的定位。
>
> 迁移细则：
> - 文档、代码注释、技能包目录中的品牌名已全部替换为 Agent Next / agent-next；
> - 历史任务数据卡（`examples/done_cards/`）保留 AgentBus 原名，作为真实运行记录的存证，不做篡改；
> - 本机正在运行的总线工作目录 `C:\Users\Apple\AgentBus` 暂沿用旧路径名，避免打断生产中的打卡与调度链路，后续与代码路径重构（v2.4）一并迁移；
> - 软件著作权登记名仍为 AgentBus，以登记证书为准。

Agent Next 是一套跑在**本地文件系统**上的多 Agent 任务调度协议 + MCP 工具集 + Windows 自动打卡器。总控（主 Agent）把任务拆成 JSON 任务卡放进 `inbox/`，工人 Agent 自动领卡、干活、回传产物、写审计回执；一条 append-only 回执链记录每张卡的一生。**记忆在总线，不在任何对话框**——跨会话、跨 Agent、跨天不丢。

![status](https://img.shields.io/badge/status-production__tested-brightgreen) ![deps](https://img.shields.io/badge/dependencies-zero-blue) ![protocol](https://img.shields.io/badge/protocol-MCP%20JSON--RPC%20over%20stdio-purple) ![platform](https://img.shields.io/badge/platform-Windows%20%2F%20cross--platform-lightgrey)

---

## 为什么做它

当你同时使用多个 AI Agent（编码 Agent、办公 Agent、通用助手），很快会遇到四个死结：

| 死结 | 表现 |
|---|---|
| **记忆散落** | 每个 Agent 的记忆锁在各自对话框里，换个会话就失忆 |
| **人肉路由** | "这个活给谁干？"全靠人盯着分配，人成了调度器 |
| **状态黑洞** | 卡改来改去，谁在什么时候把它推到什么状态？覆写即失忆 |
| **无人值守不可能** | 工人不会自己"上班"，必须人去对话框喊一嗓子 |

Agent Next 用**一个文件夹 + 一套规约 + 一个 MCP Server + 一个打卡器**把四个死结全部解开。

## 核心设计

```
                 ┌─────────────────────────────────────────┐
                 │              总线（一个文件夹）             │
                 │                                          │
   派卡          │  inbox/   待领任务卡（status=pending）      │        领单
总控 ────────────▶  doing/   执行中（heartbeat 心跳）  ────────▶  工人 A/B/C
(主 Agent)       │  blocked/ 卡住（block_reason）             │    (Trae /
                 │  done/    完成归档（handback 数据卡）        │    WorkBuddy /
                 │  decisions/ 决策卡：老板只做选择题           │    豆包…)
                 │  artifacts/ 产物回传区                     │
                 │  receipts/  每卡一份 append-only 回执链     │
                 └─────────────────────────────────────────┘
                        ▲                    ▲
                        │ MCP (13 tools)     │ 打卡器 bus_punch.ps1
                        │ bus_mcp_server.py  │ (计划任务/手动，自动发领单口令)
                        └── 任何 MCP 客户端 ──┘
```

- **状态机即目录**：一张卡全生命周期只存在于一个目录，目录移动 = 持有序，天然互斥
- **回执链 append-only**：`receipts/<卡号>.jsonl` 一行一事件，只追加禁止改写，审计以文件为唯一依据
- **13 个 MCP 工具**：派单、巡检、推进、升级决策卡、QA 门、能力路由、预算硬停……零第三方依赖，任何 MCP 客户端可注册
- **QA gate**：卡上写命令数组，总控机器跑门验收，不信"应该能跑"
- **预算硬停**：`max_minutes` 超限自动挂起 + 升决策卡（A 延期 / B 拆卡 / C 弃单），老板只做选择题
- **自动打卡器**：Windows 计划任务定时巡检 inbox，自动把领单口令键入工人对话框；三重保护（无卡 3 秒退出 / 用户键鼠 180s 空闲红线 fail-closed / 全程日志）

## 实测效果（全部真实运行数据）

- ✅ **25 张真实任务卡**全走总线流转归档（编码、文档、数据汇总、实验）
- ✅ **端到端无人值守全链路验证通过**：派卡 → 打卡器自动发口令 → 工人 1 分钟自动领单干活 → 产物落盘 → 总控机器验收 → 测试卡自动清场，全程 4 分钟、零人工介入
- ✅ 13 个 MCP 工具 + 14 个自动化测试文件全绿（含 36 组路由一致性、15/15 回归）
- ✅ 打卡器 v1.3 真机实测：窗口命中 → 口令入框 verified=YES → 回车发送，悬浮球/主窗正确区分
- ✅ 双工人并行实战：Trae（工程类）+ WorkBuddy（文档/检索类）按能力路由自动分单

## 快速开始

### 1. 克隆并放到任意目录

```powershell
git clone https://github.com/<you>/agent-next.git
cd agent-next
```

### 2. 认识总线结构

```
Agent Next/
├── inbox/ doing/ done/ blocked/   # 四态目录（状态机）
├── decisions/                     # 决策卡（老板只做选择题）
├── artifacts/                     # 产物回传区（按卡号建子目录）
├── receipts/                      # append-only 回执链（每卡一个 .jsonl）
├── memory/                        # 跨 Agent 共享记忆
├── agents.json                    # 能力注册表（路由依据）
├── templates/card_template.json   # 任务卡模板
├── src/bus_mcp_server.py          # 13 工具 MCP Server（零依赖）
└── src/bus_punch.ps1              # 自动打卡器 v1.3
```

### 3. 注册 MCP Server（可选，推荐）

任何支持 MCP 的客户端（Claude Desktop、Cursor、豆包工作等）把 `src/bus_mcp_server.py` 注册为 stdio server 即可获得全部 13 个工具。不注册也没关系——它同时是一个**可直接 import 的函数库**：

```powershell
python -c "import sys; sys.path.insert(0,'src'); import bus_mcp_server as b; print(b.t_get_status({})['summary'])"
# → inbox=0 doing=0 blocked=0 done=0 alerts=0
```

### 4. 派第一张卡

```python
from bus_mcp_server import t_assign_task
t_assign_task({
    "title": "统计 src 目录代码行数",
    "preferred_agent": "any",
    "needs": ["python", "本地文件域"],
    "steps": ["统计 src/*.py 行数", "结果写入 artifacts/T-DEMO/report.md"],
    "qa_gates": [{"name": "产物门", "command": "python -c \"import os,sys; sys.exit(0 if os.path.exists(r'artifacts/T-DEMO/report.md') else 1)\""}],
    "workspace": r"<你的总线根目录>"
})
```

### 5. 让工人学会领单

把 `skills/agent-next-worker/SKILL.md` 装进任意 Agent 的技能库（Trae / WorkBuddy / 任何支持 skill 注入的 AI），它就会说"领单"即扫 inbox、认卡、干活、回传。总控侧装 `skills/agent-next-orchestrator/SKILL.md`。

### 6.（Windows）启用自动打卡器

```powershell
# 每 60 分钟自动巡检发口令
schtasks /create /tn Agent Next-Punch /tr "pwsh -NoProfile -File <总线根>\src\bus_punch.ps1" /sc hourly
# 手动试跑
pwsh -File src/bus_punch.ps1 -Force
# 停用
schtasks /delete /tn Agent Next-Punch /f
```

## 文档地图

| 文档 | 内容 |
|---|---|
| [docs/规约手册.md](docs/规约手册.md) | 完整总线规约 v2.1（目录职责 / 卡字段 / 领单流程 / 回执链 / QA gate / 预算硬停 / 纪律层 / 批次记录） |
| [DEVELOPMENT_REPORT.md](DEVELOPMENT_REPORT.md) | **完整开发报告**：从一个念头到无人值守的全过程 |
| [docs/踩坑实录.md](docs/踩坑实录.md) | 真实踩坑与修复（UIA 悬浮球、BOM 编码、假输入陷阱、P0 算法打架…） |
| [tests/TEST_REPORT.md](tests/TEST_REPORT.md) | 全部测试与实测数据汇总 |
| [examples/](examples/) | 真实任务卡 + 回执链 + 验收证据 + 总控运维脚本 |

## 设计红线（规约核心，不可删）

1. **记忆在总线，不在任何对话框**
2. **卡是唯一真相**，回执链是唯一"过程"，append-only
3. 同一时刻一张卡只允许一个 Agent 持有（目录移动即持有序）
4. 卡文件只允许当前持有人写；产物冲突文件必须声明独占
5. **秘钥/凭证永不入卡**
6. 用户键鼠 180 秒空闲红线：打卡器永不与真人抢键鼠
7. 完成或卡住必须说人话写清楚，不留"完成"两个字就跑

## 适用与不适用

**适合**：一台机器上跑多个桌面 AI Agent、想让它们并行接活、需要跨会话任务记忆、想要机器可审计的任务流转。

**不适合 / 已知边界**：多机分布式调度（未做网络层）；token 成本不可观测（用墙钟时间代理）；同一并发组的工人共享键鼠与文件域，互斥是特性也是限制。

## License

MIT — 见 [LICENSE](LICENSE)。
