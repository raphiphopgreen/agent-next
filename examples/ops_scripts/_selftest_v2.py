#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Agent Next v2.0 全链自测（测试卡组，跑完清场）"""
import sys, os, json, glob, shutil
from datetime import datetime, timedelta
sys.path.insert(0, r"C:\Users\Apple\AgentBus\mcp_server")
import bus_mcp_server as b

PASS, FAIL = [], []
def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("[PASS] " if cond else "[FAIL] ") + name + (" | " + str(detail) if detail and not cond else ""))

# ---------- 1. QA gate 测试卡 ----------
r = b.HANDLERS["bus_assign_task"]({
    "title": "TEST-QA 冒烟卡",
    "goal": "自测：qa_gates 跑门",
    "preferred_agent": "doubao",
    "qa_gates": [{"name": "冒烟门", "command": "python -c \"print('QA_OK')\"",
                  "expect_exit": 0, "expect_contains": "QA_OK"}],
    "budget": {"max_minutes": 90}
})
qa_id = r["card_id"]
check("1a 派卡带 qa_gates", r["ok"] and r["routed_by"] == "explicit", r)
b.HANDLERS["bus_advance_card"]({"card_id": qa_id, "new_status": "claimed", "claimed_by": "doubao"})
q = b.HANDLERS["bus_run_qa"]({"card_id": qa_id})
check("1b QA 跑门通过", q["ok"] and q["all_pass"] and q["results"][0]["passed"], q)
# v2.1 适配（T20261129-011）：并发组互斥上线后，qa 卡不得一直占住 doubao 组的 doing，
# 否则 3 号预算卡的 claimed 会因同组冲突被拒 —— QA 通过即收口 done（顺带覆盖 handback 流）
b.HANDLERS["bus_advance_card"]({"card_id": qa_id, "new_status": "done",
                                "progress": "QA 通过，收口",
                                "handback": {"artifacts": [], "report": "自测 QA 冒烟通过"}})

# ---------- 2. 依赖解锁测试（blocked 分支）----------
r = b.HANDLERS["bus_assign_task"]({"title": "TEST-上游卡", "goal": "自测：done 后解锁下游", "preferred_agent": "doubao"})
up_id = r["card_id"]
r = b.HANDLERS["bus_assign_task"]({"title": "TEST-下游卡", "goal": "自测：被依赖阻塞后自动解冻",
                                   "preferred_agent": "doubao", "depends_on": [up_id]})
down_id = r["card_id"]
inbox_rows = b.HANDLERS["bus_get_status"]({})["inbox"]
down_row = next((r for r in inbox_rows if r["id"] == down_id), {})
check("2a 下游卡入 inbox ready=no", down_row.get("ready", "").startswith("blocked_by"), inbox_rows)
# 模拟工人发现依赖没好 → 挂起 blocked
b.HANDLERS["bus_advance_card"]({"card_id": down_id, "new_status": "blocked",
                                "claimed_by": "doubao", "block_reason": "等待依赖 %s" % up_id,
                                "progress": "依赖未满足，挂起"})
# 上游 done → 应回执 + 解冻回 inbox
adv = b.HANDLERS["bus_advance_card"]({"card_id": up_id, "new_status": "done",
                                      "progress": "完成", "handback": {"artifacts": [], "report": "自测产物"}})
check("2b done 返回 released_dependents", adv["released_dependents"] == [down_id], adv)
folders = [os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(b.BUS, "*", down_id + ".json"))]
check("2c 下游卡已从 blocked 移回 inbox", folders == ["inbox"], folders)
rc = b.HANDLERS["bus_read_receipts"]({"card_id": down_id})
check("2d 下游卡回执链含 released 事件", any(x["event"] == "released" for x in rc["receipts"]), rc)

# ---------- 3. 预算硬停测试 ----------
r = b.HANDLERS["bus_assign_task"]({"title": "TEST-预算卡", "goal": "自测：超时硬停升决策卡",
                                   "preferred_agent": "doubao", "budget": {"max_minutes": 1}})
bud_id = r["card_id"]
b.HANDLERS["bus_advance_card"]({"card_id": bud_id, "new_status": "claimed", "claimed_by": "doubao"})
# 手动把 started_at 拨到 3 分钟前，模拟超时
folder, p, card = b._find_card(bud_id)
card["started_at"] = (datetime.now() - timedelta(minutes=3)).isoformat(timespec="seconds")
b._save_card(card, folder)
rep = b.HANDLERS["bus_check_budget"]({"card_id": bud_id, "enforce": True})
row = rep["results"][0] if rep["results"] else {}
check("3a 超限检出", row.get("exceeded") is True, rep)
check("3b 强制挂起", row.get("enforced") is True, rep)
folders = [os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(b.BUS, "*", bud_id + ".json"))]
check("3c 超限卡已转 blocked", folders == ["blocked"], folders)
dec_files = glob.glob(os.path.join(b.DIRS["decisions"], "DEC-*.json"))
new_dec = [f for f in dec_files if datetime.fromtimestamp(os.path.getmtime(f)) > datetime.now() - timedelta(minutes=2)]
check("3d 自动生成决策卡", len(new_dec) >= 1, dec_files)
rep2 = b.HANDLERS["bus_check_budget"]({"card_id": qa_id})  # 无 budget 超限的正常卡
check("3e 正常卡不受影响", all(not x.get("exceeded") for x in rep2["results"]), rep2)

# ---------- 4. 回执链完整性 ----------
rc = b.HANDLERS["bus_read_receipts"]({"card_id": qa_id})
events = [x["event"] for x in rc["receipts"]]
check("4a 回执链 assigned→advanced→qa-run 全记录",
      "assigned" in events and "advanced" in events and "qa-run" in events, events)
rc2 = b.HANDLERS["bus_read_receipts"]({"card_id": up_id})
check("4b 上游卡 done 回执在案", any(x["to"] == "done" for x in rc2["receipts"]), rc2)

# ---------- 5. 能力路由实测 ----------
r = b.HANDLERS["bus_assign_task"]({"title": "TEST-路由卡", "goal": "自测：needs 自动路由",
                                   "needs": ["python", "tdx数据"]})
check("5a needs 路由到 trae", r["preferred_agent"] == "trae" and r["routed_by"].startswith("needs-routing"), r)
r2 = b.HANDLERS["bus_assign_task"]({"title": "TEST-路由卡2", "goal": "自测：生僻能力回退 any",
                                    "needs": ["量子炼丹"]})
check("5b 未匹配能力回退 any", r2["preferred_agent"] == "any", r2)

# ---------- 6. 清场 ----------
test_ids = [qa_id, up_id, down_id, bud_id, r["card_id"], r2["card_id"]]
removed = 0
for cid in test_ids:
    for folder in list(b.DIRS.keys()):
        p = os.path.join(b.DIRS[folder], cid + ".json")
        if os.path.exists(p):
            os.remove(p); removed += 1
    rp = os.path.join(b.RECEIPTS, cid + ".jsonl")
    if os.path.exists(rp):
        os.remove(rp)
    # v2.1 适配（T20261129-012）：共享记忆层上线后 done 卡会蒸馏 memory 文件，一并清场
    mp = os.path.join(b.MEMORY_DIR, cid + ".md")
    if os.path.exists(mp):
        os.remove(mp); removed += 1
for f in new_dec:
    os.remove(f); removed += 1
    rp = os.path.join(b.RECEIPTS, os.path.basename(f).replace(".json", ".jsonl"))
    if os.path.exists(rp):
        os.remove(rp)
print("\n清场：删除测试文件 %d 个" % removed)
s = b.HANDLERS["bus_get_status"]({})
print("总线复位:", s["summary"])
print("\n===== 自测结果: %d PASS / %d FAIL =====" % (len(PASS), len(FAIL)))
if FAIL:
    print("失败项:", FAIL)
    sys.exit(1)
