---
name: "agent-next-orchestrator"
description: "Agent Next 多 Agent 总线总控台。当老板说「巡检总线」「派任务给 Trae/WorkBuddy」「决策卡选 X」或要求调度其他 AI 办公 Agent、查看多 Agent 任务进度、合并多 Agent 产物时使用。通过总线文件系统派单/巡检/推进/升级决策/机器验收。"
---

# Agent Next 总控台（Orchestrator 节点）

总线根目录：`<总线根>`（即本仓库根，规约全文见 `docs/规约手册.md`）。
工具函数库：`src/bus_mcp_server.py`（零依赖，函数即接口，亦可注册为标准 MCP Server）。

## 调用方式

统一用 python 单行调用（或注册 MCP 后走 tools/call），函数名即能力：

```powershell
# 巡检（只读）
python -c "import sys; sys.path.insert(0,'src'); import bus_mcp_server as b; print(b.t_get_status({})['summary'])"

# 派卡（能力路由自动选工人）
python -c "import sys; sys.path.insert(0,'src'); import bus_mcp_server as b; print(b.t_assign_task({'title':'...','needs':['python','本地文件域'],'steps':['...'],'workspace':'<总线根>'}))"

# 路由预演（不落卡）
python -c "import sys; sys.path.insert(0,'src'); import bus_mcp_server as b; b.t_route_preview({'needs':['文档写作']})"

# QA 门机器验收
python -c "import sys; sys.path.insert(0,'src'); import bus_mcp_server as b; b.t_run_qa({'card_id':'T20261130-001'})"
```

## 总控职责（规约第四节）

1. **拆单派单**：大任务拆成自包含卡；`preferred_agent` / `depends_on` / `workspace` 显式写明；`needs` 能力路由兜底
2. **巡检**：`bus_get_status` 看四类告警（心跳超时/预算超限/依赖就绪/孤儿卡）
3. **决策卡**：工人升级 blocked 卡后，组装决策卡（现象/原因/选项 A·B·C 各带代价与后果/总控倾向）——**老板只做选择题**
4. **机器验收**：`bus_run_qa` 复跑工人自跑的同款门命令，结果自动写 `qa-run` 回执；对照 `acceptance` 逐条验收后回填 `review` 字段
5. **合并**：跨 Agent 产物冲突的合并由总控执行（禁同文件双写红线）

## 总控纪律（v2.1 第八节）

- `review` 字段只由总控回填；工人不自报完成
- 卡文件只允许当前持有人写；总控对执行中的卡只读不覆写
- 秘钥/凭证永不入卡、永不入任何总线文件
- 常规问题走总线流转；救火时刻经老板授权可直修，修完必须补一致性测试并记录进规约

## 常用巡检组合

```powershell
# 一行看全局：四目录计数 + 告警
python -c "import sys; sys.path.insert(0,'src'); import bus_mcp_server as b; s=b.t_get_status({}); print(s['summary']); [print('-',a) for a in s['alerts']]"

# 某卡的一生（审计）
python -c "import sys; sys.path.insert(0,'src'); import bus_mcp_server as b; b.t_read_receipts({'card_id':'T20261130-001'})"

# 统一审计时间线（含打卡日志）
python -c "import sys; sys.path.insert(0,'src'); import bus_mcp_server as b; b.t_bus_timeline({'include_punch':True})"
```
