# -*- coding: utf-8 -*-
"""总控真验收 v2.3：动态跑 005-009 各卡 qa_gates + 专项门 + 回归总门。
用法: python _master_accept_v23.py [card_id ...]   缺省跑 005-009 全部
卡必须已在 done 目录（status=done）才验收；不在则跳过并提示。
"""
import subprocess, io, os, json, sys, datetime

PY = r"C:\Users\Apple\AppData\Local\Programs\Python\Python312\python.exe"
DIR = r"C:\Users\Apple\AgentBus\mcp_server"
AB = r"C:\Users\Apple\AgentBus"
NOW = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
OUT = os.path.join(AB, "artifacts", "MASTER_ACCEPT_v23.txt")

ALL_CARDS = ["T20261130-005", "T20261130-006", "T20261130-007", "T20261130-008", "T20261130-009"]

def find_card(cid):
    for sub in ("done", "doing", "inbox", "blocked"):
        p = os.path.join(AB, sub, cid + ".json")
        if os.path.exists(p):
            return p, sub
    return None, None

def run_cmd(label, args, cwd, timeout):
    try:
        if isinstance(args, str) and ('"' in args or "'" in args):
            p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout, cwd=cwd, shell=True)
        else:
            argv = args.split() if isinstance(args, str) else args
            p = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout, cwd=cwd)
        out = ((p.stdout or "") + (p.stderr or "")).strip()
        tail = out.splitlines()[-8:] if out else ["(无输出)"]
        return p.returncode, tail
    except subprocess.TimeoutExpired:
        return -999, ["TIMEOUT %ss" % timeout]

# 专项门: 每卡额外检查 (cid -> list[(desc, ok)])
def special_gates(cid):
    g = []
    ms = io.open(os.path.join(DIR, "bus_mcp_server.py"), encoding="utf-8").read()
    if cid == "T20261130-005":
        g.append(("include_punch 参数已接入 bus_timeline", "include_punch" in ms))
        g.append(("punch 日志解析 source=receipts|punch 标记", "source=receipts|punch" in ms or "'punch'" in ms))
        g.append(("test_timeline_punch.py 落码", os.path.exists(os.path.join(DIR, "test_timeline_punch.py"))))
    elif cid == "T20261130-006":
        g.append(("alerts 数组已接入 bus_get_status", "alerts" in ms))
        for kw in ("blocked", "DEC", "inbox"):
            g.append(("告警关键词含 %s" % kw, kw in ms))
    elif cid == "T20261130-007":
        g.append(("run_id 已接入领单链", "run_id" in ms))
        g.append(("memory 注入 recent 逻辑", "recent" in ms))
    elif cid == "T20261130-008":
        lnk = os.path.join(os.path.expanduser("~"), "Desktop")
        found = any((".lnk" in f.lower() and "trae" in f.lower()) for f in os.listdir(lnk)) if os.path.isdir(lnk) else False
        g.append(("桌面存在 Trae 快捷方式", found))
        hits = []
        for root_dir in (DIR, AB):
            for dp, dn, fn in os.walk(root_dir):
                for f in fn:
                    if "restart_checklist" in f.lower():
                        hits.append(os.path.join(dp, f))
        g.append(("重启验证清单落档", bool(hits)))
        g.append(("清单含 --force-renderer-accessibility", any(
            "--force-renderer-accessibility" in io.open(h, encoding="utf-8", errors="replace").read() for h in hits)))
    elif cid == "T20261130-009":
        rd = io.open(os.path.join(AB, "README_总线规约.md"), encoding="utf-8").read()
        idx = rd.find("8.8")
        sec = rd[idx:] if idx >= 0 else ""
        g.append(("README 含 8.8 节", idx >= 0))
        g.append(("8.8 含 v2.2 批次记录", "v2.2" in sec))
        g.append(("8.8 含 DEC 归档规矩", "归档" in sec))
    return g

targets = sys.argv[1:] if len(sys.argv) > 1 else ALL_CARDS
lines = ["=== 总控真验收 v2.3 ===", "时间: " + NOW, "执行者: doubao-main(总控复跑)", ""]
results = {}

for cid in targets:
    path, where = find_card(cid)
    if not path or where != "done":
        lines.append(f"--- {cid}: 不在 done 目录(现于 {where}) -> SKIP ---")
        results[cid] = None
        continue
    card = json.load(io.open(path, encoding="utf-8"))
    lines.append(f"=== {cid} (title={card.get('title','')[:30]} status={card.get('status')}) ===")
    card_ok = True
    for gate in card.get("qa_gates", []):
        cmd = gate["command"]
        rc, tail = run_cmd(gate["name"], cmd, os.path.dirname(cmd.split()[0]) or DIR, gate.get("timeout_sec", 120))
        expect_exit = gate.get("expect_exit", 0)
        expect_contains = gate.get("expect_contains", "")
        ok = (rc == expect_exit) and (expect_contains in "".join(tail) if expect_contains else True)
        card_ok = card_ok and ok
        lines.append(f"  [门]{gate['name']} exit={rc} 含'{expect_contains}' -> {'PASS' if ok else 'FAIL'}")
        lines += ["    " + t for t in tail[-4:]]
    for desc, ok in special_gates(cid):
        card_ok = card_ok and ok
        lines.append(f"  [专项]{desc} -> {'PASS' if ok else 'FAIL'}")
    lines.append("")
    results[cid] = card_ok

# 回归总门
rc, tail = run_cmd("回归总门", [PY, os.path.join(DIR, "_selftest_v2.py")], DIR, 180)
reg_ok = rc == 0
lines += [f"--- 回归总门 _selftest_v2.py exit={rc} {'PASS' if reg_ok else 'FAIL'} ---"] + tail + [""]

done_cards = [c for c in targets if results.get(c) is True]
all_ok = reg_ok and all(v is True for v in results.values() if v is not None) and len(done_cards) == len(targets)
lines.append("=== 总结论: " + ("v2.3 已完成卡全部验收通过: " + ",".join(done_cards) if all_ok
             else "已过: " + ",".join(done_cards) + " | 未完/FAIL 见上") + " ===")
with io.open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\n".join(lines))
print("SAVED:", OUT)
