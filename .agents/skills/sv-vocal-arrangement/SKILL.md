---
name: sv-vocal-arrangement
description: Use for SynthV voicebank auditions, Japanese vocal casting and register choices, line distribution, call and response, doubles, and chord-aware vocal harmony plans.
---

# 人声选角与分唱

输入为已对齐的乐句、起始速度和变速点。编和声时另备局部调式与和弦。输出为 `sv-project-build` 可读的计划 JSON、逐句分工和试唱证据。

1. 用 `sv-cover-prep` 核对时间轴。按语义、气口和换人位置切句，重复段单独编号，保留弱起、休止和变速。
2. 按[日语试唱与核验](references/review.md)比较实际音区。示例默认试 Lead 的 Mai 和 Reply 的 Kasane Teto，两轨均使用 `japanese`（1.11.0b1 仅支持使用声库原生语言渲染）。按本曲试唱结果分配角色。
3. 复制[示例](references/example.json)，按[格式与运行命令](references/plan.md)分配主句，再排回答、同唱和和声。生成计划，逐窗复听非和弦音。
4. 将计划交给 `sv-project-build`，核对声库、语言、速度和实际引用。分轨复核用 `sv-render-review`，听辨用 `sv-phrase-critique`。

速度或拍位不明、声库不可用、分唱校验失败时停在建轨前，列出缺项。未听到的表现标待听，和弦依据不足时暂留主线。
