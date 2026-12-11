# -*- coding: utf-8 -*-
"""总控收口三合一：005/009 review 回填 + DEC-20261130-002 补建"""
import json, io, os, datetime

AB = r"C:\Users\Apple\AgentBus"
NOW = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

# ---- 1. review 回填 ----
reviews = {
    "T20261130-005": {
        "checks": [
            "回归门复跑 _selftest_v2.py: 15/15=0 FAIL exit=0",
            "专项三检: include_punch 接入 bus_timeline / source=receipts|punch 标记 / test_timeline_punch.py 落码 全 PASS",
            "工人自测 12/12 PASS + 真 punch-log 冒烟含 punch 行（Trae 报备）",
            "QA 门自跑回执署名 trae（actor 纪律维持良好）",
        ],
        "note": "总控真验收通过。bus_timeline 统一审计视图落地，punch 日志 fail-soft 解析+排序合并+来源标记三要点齐。存档 artifacts\\MASTER_ACCEPT_v23.txt",
    },
    "T20261130-009": {
        "checks": [
            "README 关键词门复跑 exit=0",
            "8.8 结构核查: 一主七子节全在（批次记录/证伪三证/002 解锁条件/DEC 归档三条/冲突解法/静态事实/偏差上报）",
            "工人自测 28/28 PASS（exit 0）复核",
            "三偏差上报成立并总控接管: ①DEC-002 缺失→本脚本补建 ②003 done 与 canceled_by 并存→记 v2.4 字段语义修正候选 ③002 缺 block_kind→同上",
            "只追加核查: 8.1~8.7 历史章节未动",
        ],
        "note": "总控真验收通过。8.8 成文让 DEC 归档规矩与证伪结论可追溯；工人自抓三处总线字段/流程偏差，纪律一最佳实践。存档 artifacts\\MASTER_ACCEPT_v23.txt",
    },
}
for cid, rv in reviews.items():
    path = os.path.join(AB, "done", cid + ".json")
    card = json.load(io.open(path, encoding="utf-8"))
    card["review"] = {"checks": rv["checks"], "verdict": "APPROVED", "note": rv["note"],
                      "reviewed_by": "doubao-main", "reviewed_at": NOW}
    io.open(path, "w", encoding="utf-8").write(json.dumps(card, ensure_ascii=False, indent=1))
    with io.open(os.path.join(AB, "receipts", cid + ".jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": NOW, "card_id": cid, "actor": "doubao-main",
                            "event": "reviewed", "from": "", "to": "approved",
                            "note": "总控真验收复跑全绿, 回填 review"}, ensure_ascii=False) + "\n")
    print(cid, "review 回填+回执 done")

# ---- 2. DEC-20261130-002 补建 ----
dec_path = os.path.join(AB, "decisions", "DEC-20261130-002.json")
if not os.path.exists(dec_path):
    dec = {
        "card_id": "DEC-20261130-002",
        "created": "2026-11-30T00:56:59",
        "related_card": "T20261130-003",
        "title": "harness agent 证伪与 003 验活卡收口决策",
        "phenomenon": "003 harness 验活卡无人领单（派单 21 分钟无 claimed 回执）",
        "cause": "三证：①全总线历史回执 actor=harness 零痕迹（T20261129 全量+T20261130 均无）②物理无执行通道（harness 无 UI 会话无 CLI 挂载）③agents.json 最小超集路由会把无匹配能力的卡派进 harness 黑洞",
        "options": [
            {"label": "A 保留 harness 待挂载", "cost": "派单继续可能进黑洞", "consequence": "需先建真实执行通道"},
            {"label": "B active=false 禁用+卡收口", "cost": "损失一个名义 agent", "consequence": "路由回退 any 匹配真实工人"}
        ],
        "my_suggestion": "B",
        "decision": "archived",
        "archive_note": "总控 2026-11-30T00:56 已按 B 执行：003 卡 canceled 收口 done(canceled_by=doubao-main)、agents.json harness active=false（防黑洞路由）。本 DEC 文件系 009 卡工人上报偏差1（当时 ops 脚本只改了配置未落盘本文件）由总控 2026-11-30T01:35 补建，创建时间回填决策真实发生时刻。归档规矩见 README 8.8。"
    }
    io.open(dec_path, "w", encoding="utf-8").write(json.dumps(dec, ensure_ascii=False, indent=1))
    print("DEC-20261130-002 补建 done")
else:
    print("DEC-002 已存在，跳过")

# ---- 3. 009 偏差1 闭环标注 ----
c9 = json.load(io.open(os.path.join(AB, "done", "T20261130-009.json"), encoding="utf-8"))
c9.setdefault("master_followup", []).append({
    "ts": NOW, "by": "doubao-main",
    "note": "偏差1闭环：DEC-20261130-002 已补建（归档版，创建时间回填）；偏差2/3 记入 v2.4 候选（done+canceled_by 字段语义、blocked 补 block_kind）"
})
io.open(os.path.join(AB, "done", "T20261130-009.json"), "w", encoding="utf-8").write(json.dumps(c9, ensure_ascii=False, indent=1))
print("009 master_followup 闭环标注 done")
