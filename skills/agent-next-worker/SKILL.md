---
name: "agent-next-worker"
description: "Agent Next 多Agent总线领单工人（v2，含回执链/QA gate/预算节奏规约）。当老板说「领单」「开工」「看总线」或要求执行总线任务时使用。扫描 <总线根>\\inbox\\ 中派给 Trae 的任务卡，按卡执行、逐步骤回写进度与心跳、完成交 handback 数据卡、卡住写明原因转 blocked。"
---

# Agent Next 领单工人（Trae 节点，v2）

总线规约全文：`<总线根>\README_总线规约.md`（必读）。

## 领单流程

1. **扫单**：列出 `<总线根>\inbox\` 下全部 `T*.json`，取 `preferred_agent` 为 `trae` 或 `any`、且 `depends_on` 中每个卡号都已在 `done\` 中的**最早一张卡**。没有可领的卡就直接如实汇报，不要编造任务。
2. **领单**：改 `status=claimed`、填 `claimed_by=trae`、刷新 `heartbeat`，把卡文件**移动**到 `doing\`（一张卡同一时刻只在一个目录）。
3. **读卡**：先读 `context_files` 里列出的每个文件，再进 `workspace` 按卡办事。**不越卡办事**：卡里没写的不要顺手做，有更好建议写进 handback 的 report。
4. **推进**：每完成一步 → 更新 `progress`（说人话写清做了什么）+ 刷新 `heartbeat`（覆写卡文件）。`depends_on` 的依赖在执行中途才发现没好 → 立即转 blocked。
5. **卡住**：先自救（重试一次 / 换一条路径）；自救仍卡 → `status=blocked`、`block_reason` 写清"卡在哪一步、缺什么"，把卡移入 `blocked\`。**不许默默停摆不写卡**。
6. **完成**：产物放 `<总线根>\artifacts\<card_id>\`；卡上填 `handback`（产物路径 + 数据卡：改了什么/自测结果/下一步建议）、`status=done`，移入 `done\`。
7. **回话**：领单后给老板的回话只报三样：领了哪张卡 / 当前进展 / 预计下一步。不贴整张卡内容。

## 红线

- 卡文件在 doing 期间只有你（持有人）可写；inbox/blocked/done 里的卡不碰。
- `constraints` 里的规矩是红线，逐条遵守。
- 秘钥/凭证永不写入卡和产物。
- 改代码类任务完成后必须自测，自测结果写进 handback.report，不交"应该能跑"。

## v2 追加规约（回执链 / QA gate / 预算节奏，2026-11-29）

1. **回执链（append-only）**：总线在 `receipts\<card_id>.jsonl` 维护每卡的追加式回执链，状态变更只追加不覆写。
   - (a) **领单后立即写 claimed 回执**（现成命令模板，改卡号即用）：
     ```
     C:\Users\Apple\AppData\Local\Programs\Python\Python312\python.exe -c "import sys; sys.path.insert(0, r'<总线根>\mcp_server'); import bus_mcp_server as b; print(b.HANDLERS['bus_append_receipt']({'card_id':'<卡号>','actor':'trae','event':'claimed','from_status':'inbox','to_status':'doing','note':'已领单'}))"
     ```
   - (b) **每完成一步 append progress 回执**：同上模板，`event` 用 `progress`，`note` 说人话写清这一步做了什么。卡文件照旧覆写 progress+heartbeat，回执链是审计线，两边都要写。
2. **QA gate 自跑**：handback 之前，若卡上有 `qa_gates` 数组，逐条自跑 `command`（cwd=卡 `workspace`），对照 `expect_exit` / `expect_contains` 判定。**任一门失败不得 handback**——先修复重跑；确实修不动则转 blocked 并把失败输出贴进 `block_reason`。可用 `b.HANDLERS['bus_run_qa']({'card_id':卡号})` 由总线代跑得到逐门结果（总控验收时也用同一门，口径一致）。
3. **预算节奏（防硬停）**：卡上有 `budget.max_minutes` 时，以领单时刻（卡 `started_at`）为起点控制节奏：先按步骤估个粗分配，过半预算还没进入收尾就在 `progress` 写明剩余计划；预算耗尽仍完不成的，不要硬撑到被总线 `bus_check_budget(enforce=true)` 挂起——主动转 blocked 并写清已完成部分与剩余步骤，让总控选 A 延期/B 拆卡/C 弃单。
