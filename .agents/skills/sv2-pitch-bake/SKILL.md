---
name: sv2-pitch-bake
description: Use when explicitly preparing a separate SynthV pitch-transfer copy for conversion to another editor, or previewing baked AI pitch points.
---

# 转档专用音高副本

只在需要给其他编辑器准备 AI 音高时使用。交付预览或单独的转档副本，列出组、有效采样数与跳过的范围。一般修音和滑音走[局部音高](../sv2-pitch-editing/SKILL.md)。在 SynthV 里重播转档副本会把生成层和固化偏差叠加，不能当试听成品。

1. 记录已保存源工程的绝对路径与 SHA-256。若只要预览，在该工程只读取样。获准转换时用 `sv_save_project` **先另存**为不存在的新路径，核实 `savedAs=true` 且 `sv_project_overview.fileName` 与返回路径一致。只在这个副本预览和应用。用 `sv_render` 的 `waitSynthesis` 等待就绪。
2. 用 [bake.lua](scripts/bake.lua) 原文作 `sv_eval.source`。`args` 示例为 `{"targets":[{"track":"Lead","group":"Window"},{"track":"Reply","group":"Answer"}]}`。一次取完需要固化的组，查看每音有声帧、旧点和拟写入点。对于日语的无声化、独立闭塞或吸气，若整音没有有效 F0，重新选择可转的组。空表、共享组、重复选择、裁剪、重叠、固定失谐或超范围会停止整批。
3. 脚本默认保护已有 `pitchDelta`。确认要替换时从预览开始就显式给 `replaceExisting=true`。要分窗口处理大工程时选择互不共享的独立目标，在每次写入后重新等待合成并取样。结果大于 `sv_eval.args` 限制时缩小选择。
4. 对每一批，在同一参数上增加 `apply=true`、`expected=完整预览对象`、`sourcePath=原路径`、`copyPath=当前副本路径` 和 `confirmTransferOnly=true`。核对两者实际指向不同文件，勿用别名绕开检查。脚本重新读取整个选择，确认未变才开一步撤销。若回读失败，停止保存该候选，按[失败恢复](../sv2-project-edit/SKILL.md)处理。
5. 成功后只保存此副本。重开它，按目标读取 `getParameter("pitchDelta"):getAllPoints()`，逐点核对位置和音分，复核源文件哈希。仅在实际完成下游导入并对照音符起止、转调、无声段和音高时，才能报告另一编辑器的转换成功。

`chichiretro-bake-ai-pitch` 的本地实现以工程零点为网格，按每四分音符 160 帧采样，按音符覆盖的半开区间匹配键位。音分为 `100 × (实际 MIDI − 组内 MIDI − 引用移调)`，写点横坐标要减回引用时间偏移。缺测位置不补零，曲线在已有点之间仍可能插值。参考实现与许可见[来源](references/sources.md)。
