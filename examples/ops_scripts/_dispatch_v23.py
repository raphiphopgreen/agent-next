# -*- coding: utf-8 -*-
"""v2.3 派单：5 卡（Trae 串行 005→006→007→008 + WorkBuddy 并行 009）"""
import json, io, os, glob, datetime

AB = r"C:\Users\Apple\AgentBus"
NOW = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

prefix = "T20261130-"
existing = []
for d in ("inbox", "doing", "done", "blocked"):
    existing += [os.path.basename(p) for p in glob.glob(os.path.join(AB, d, prefix + "*.json"))]
nxt = 1 + max([int(x.replace(prefix, "").replace(".json", "")) for x in existing], default=0)
def cid():
    global nxt
    s = prefix + f"{nxt:03d}"; nxt += 1; return s

PY = r"C:\Users\Apple\AppData\Local\Programs\Python\Python312\python.exe"
SERVER = AB + r"\mcp_server\bus_mcp_server.py"
CARDS = []

# 005 bus_timeline 接打卡日志
c5 = cid()
CARDS.append({
  "card_id": c5, "title": "v2.3①bus_timeline接入punch-log统一审计视图",
  "created": NOW, "created_by": "doubao-main", "preferred_agent": "trae",
  "needs": ["python", "本地文件域"], "claimed_by": "", "status": "pending",
  "depends_on": [], "workspace": AB,
  "context_files": [SERVER],
  "constraints": [
    "只改 bus_mcp_server.py 与新增测试；既有工具名与签名零改动（新增参数不破坏）",
    "领单 skill v2 流程；PASS 一律标工人自测，review 留总控",
    "测试卡 TEST 前缀，测完清场（卡+回执+DEC+memory 零残留）"
  ],
  "steps": [
    "1. bus_timeline 新增 include_punch bool 参数（缺省 False 兼容）：True 时解析 punch-log\\punch-*.log 行（[HH:mm:ss] msg 格式，日期取文件名），与 receipts 合并按 ts 排序回放，条目带 source=receipts|punch 字段区分",
    "2. punch 日志缺失/损坏行跳过不炸（fail-soft）",
    "3. test_timeline_punch.py：合并排序/来源标记/损坏行跳过/缺省兼容 四组断言",
    "4. 回归 _selftest_v2.py 0 FAIL"
  ],
  "qa_gates": [
    {"name": "全量回归门", "command": PY + " " + AB + r"\mcp_server\_selftest_v2.py", "expect_exit": 0, "expect_contains": "0 FAIL", "timeout_sec": 120}
  ],
  "budget": {"max_minutes": 60},
  "progress": "", "acceptance": ["新测试全 PASS 留档 artifacts\\%s\\" % c5, "回归 0 FAIL", "既有 14 工具签名零改动"], "block_reason": "", "handback": {}, "cost_note": ""
})

# 006 alerts 主动推送
c6 = cid()
CARDS.append({
  "card_id": c6, "title": "v2.3②bus_get_status加alerts主动推送",
  "created": NOW, "created_by": "doubao-main", "preferred_agent": "trae",
  "needs": ["python", "本地文件域"], "claimed_by": "", "status": "pending",
  "depends_on": [c5], "workspace": AB,
  "context_files": [SERVER],
  "constraints": ["同 005：只改 server+新增测试；返回结构只加键不改既有键（向后兼容）；领单 skill v2 流程"],
  "steps": [
    "1. bus_get_status 返回新增 alerts 数组（既有键全保留）：①blocked 卡无心跳超 15 分钟 ②decisions 有 decision 为空的未决卡 ③inbox 卡停留超 30 分钟无人领 ④同 concurrency_group 有卡 doing 时同组其他 pending 卡提示互斥风险；阈值写成模块常量可调",
    "2. 8.5『等待必须被喊出来』从纪律升级为机制：总控巡检只需读 alerts 即可",
    "3. test_alerts.py：四类告警各至少 1 正例 1 反例 + 既有返回键零变化断言",
    "4. 回归 0 FAIL"
  ],
  "qa_gates": [
    {"name": "全量回归门", "command": PY + " " + AB + r"\mcp_server\_selftest_v2.py", "expect_exit": 0, "expect_contains": "0 FAIL", "timeout_sec": 120}
  ],
  "budget": {"max_minutes": 60},
  "progress": "", "acceptance": ["新测试全 PASS 留档 artifacts\\%s\\" % c6, "回归 0 FAIL", "alerts 四类告警实测触发"], "block_reason": "", "handback": {}, "cost_note": ""
})

# 007 memory 按 run_id
c7 = cid()
CARDS.append({
  "card_id": c7, "title": "v2.3③memory注入按run_id关联(换人不断档)",
  "created": NOW, "created_by": "doubao-main", "preferred_agent": "trae",
  "needs": ["python", "本地文件域"], "claimed_by": "", "status": "pending",
  "depends_on": [c6], "workspace": AB,
  "context_files": [SERVER],
  "constraints": ["同前：只改 server+新增测试；签名零改动；卡结构新增字段不破坏既有读卡方（容错读）"],
  "steps": [
    "1. 领单 claimed 成功时生成 run_id（8 位短码）写入卡文件并返回；done 蒸馏的 memory\\<cid>.md 增加 run_id 行",
    "2. 注入 recent 匹配升级：优先同 run_id 链（卡 context_id/reference_task_ids 串起的链），无 run_id 的历史 memory 按 agent_id 兜底——同卡换人执行记忆不断档",
    "3. test_memory_runid.py：run_id 生成与回写/链式匹配/agent_id 兜底/旧卡无 run_id 不炸 四组断言",
    "4. 回归 0 FAIL"
  ],
  "qa_gates": [
    {"name": "全量回归门", "command": PY + " " + AB + r"\mcp_server\_selftest_v2.py", "expect_exit": 0, "expect_contains": "0 FAIL", "timeout_sec": 120}
  ],
  "budget": {"max_minutes": 60},
  "progress": "", "acceptance": ["新测试全 PASS 留档 artifacts\\%s\\" % c7, "回归 0 FAIL", "换人场景注入实测（测试内构造）"], "block_reason": "", "handback": {}, "cost_note": ""
})

# 008 Trae 环境收尾
c8 = cid()
CARDS.append({
  "card_id": c8, "title": "v2.3④Trae环境收尾：快捷方式固化+重启验证清单",
  "created": NOW, "created_by": "doubao-main", "preferred_agent": "trae",
  "needs": ["python", "本地文件域"], "claimed_by": "", "status": "pending",
  "depends_on": [c5, c6, c7], "workspace": AB,
  "context_files": [AB + r"\mcp_server\bus_mcp_server.py"],
  "constraints": [
    "本卡不重启 Trae 自身（自杀问题）：只产出固化脚本与验证清单，实际重启由总控验收后执行",
    "不碰 WorkBuddy（归 002 卡）"
  ],
  "steps": [
    "1. 生成 Trae 带参启动快捷方式：桌面『Trae CN (Agent Next).lnk』目标加 --force-renderer-accessibility，原快捷方式不动",
    "2. 产出重启验证清单 artifacts\\%s\\restart_checklist.md：重启后应满足——MCP 连接成功/bus_get_status 可调且返回含 alerts 键/bus_timeline 可调含 include_punch/工具总数=14" % c8,
    "3. 快捷方式存在性+参数正确性脚本自检（工人自测）",
    "4. handback 后总控挑空闲执行重启并按清单验证"
  ],
  "qa_gates": [
    {"name": "产物存在门", "command": PY + " -c \"import os,sys,io; lnk=r'C:\\Users\\Apple\\Desktop\\Trae CN (Agent Next).lnk'; md=r'%s'; sys.exit(0 if (os.path.isfile(lnk) and os.path.isfile(md) and os.path.getsize(md)>200) else 1)\"" % (AB + r"\artifacts" + "\\" + c8 + r"\restart_checklist.md"), "expect_exit": 0}
  ],
  "budget": {"max_minutes": 30},
  "progress": "", "acceptance": ["快捷方式落盘带参", "验证清单齐", "不自杀不重启"], "block_reason": "", "handback": {}, "cost_note": ""
})

# 009 WorkBuddy README 8.8 + DEC 归档规矩
c9 = cid()
CARDS.append({
  "card_id": c9, "title": "v2.3⑤README追加8.8：v2.2v2.3记录+DEC归档规矩",
  "created": NOW, "created_by": "doubao-main", "preferred_agent": "workbuddy",
  "needs": ["文档写作"], "claimed_by": "", "status": "pending",
  "depends_on": [], "workspace": AB,
  "context_files": [AB + r"\README_总线规约.md", AB + r"\decisions", AB + r"\done"],
  "constraints": [
    "只追加 README 8.8 节，不改写 8.1~8.7 与历史；数据从卡/回执/存档现读不凭记忆",
    "PASS 标工人自测，review 留总控"
  ],
  "steps": [
    "1. 读 done\\T20261130-001/003/004（含 review）、blocked\\T20261130-002、decisions\\DEC-20261130-001/002 现状",
    "2. README 追加 8.8 节：①v2.2/v2.3 批次记录（001/004 验收结果、003 harness 证伪结论与 active=false、002 blocked 现状与解锁条件）②DEC 归档规矩成文：测试卡清场必须连 DEC 一起清/孤儿 DEC(related_card 不存在)总控标 archived 不物理删/正式 DEC 必须回填 decision 字段后归档",
    "3. 全部为文档改动，不碰 server/agents.json/卡文件"
  ],
  "qa_gates": [
    {"name": "README关键词门", "command": PY + " -c \"import io,sys; t=io.open(r'%s',encoding='utf-8').read(); sys.exit(0 if ('8.8' in t and 'harness' in t and 'archived' in t) else 1)\"" % (AB + r"\README_总线规约.md"), "expect_exit": 0}
  ],
  "budget": {"max_minutes": 30},
  "progress": "", "acceptance": ["8.8 内容与卡/回执一致", "只追加不改写", "DEC 归档规矩三条齐"], "block_reason": "", "handback": {}, "cost_note": ""
})

for c in CARDS:
    with io.open(os.path.join(AB, "inbox", c["card_id"] + ".json"), "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    with io.open(os.path.join(AB, "receipts", c["card_id"] + ".jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": NOW, "card_id": c["card_id"], "actor": "doubao-main",
                            "event": "assigned", "from": "", "to": "inbox",
                            "note": "派单 agent=%s 路由方式=explicit" % c["preferred_agent"]}, ensure_ascii=False) + "\n")
    print("派卡:", c["card_id"], "->", c["preferred_agent"], "|", c["title"])
print("v2.3 派单完成: 5 卡入 inbox")
