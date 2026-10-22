# 原生桥接业务验收：275项

当前补测状态见[两客户端实机状态](CLIENT_HOST_ACCEPTANCE.md)：后续运行发生宿主退出，TS逐项补测与Mock全量对齐尚未完成；本页保留此前批次的有限结论。

2026-10-21：275/275项选定业务场景通过，返回值已逐项与保存的预期值对照；写入场景还检查实际效果。
TypeScript和Python客户端已实机运行；7,131条真实响应经所交付的TypeScript编解码器往返，并由Python逐树精确对照，包含signed64整数。

最终[离线证据汇总](../captures/revalidation-20261021/native-business-contracts/business-evidence-v4/report.json)共38,985项检查、0失败；SHA256 `beb232e7e48b5dcb7454dcc51527bf17a8de1191fbb85caed2f20773c23bd138`。
它核验原始帧、断言归属、源码及输入哈希，并对下述指定场景另行计算预期；不构成全部275方法的独立模拟器。

## 客户端与使用

- [TypeScript客户端](../sdk/clients/typescript/README.md)：Node.js 20+，生成全部275项签名。超出安全整数范围的signed64值使用`bigint`；使用提供的JSON编解码器保持精度。
- [Python客户端](../sdk/clients/python/README.md)：Python 3.11+，标准库运行时，整数保持signed64精度。
- 两者均一次调用原生方法，再读取缓存分页；分别管理模型和结果游标，释放作用域内owner。超时或未知完成后阻止自动重试及后续清理。
- [业务场景定义](BRIDGE_BUSINESS_CASES.md)和[机器可读签名](../sdk/contracts/native_methods.json)描述合同；其中设计状态不是实机完成状态，本页及冻结报告提供完成证据。

## 验证记录与适用范围

- [完整帧复验](../captures/revalidation-20261021/native-business-contracts/typescript-frames-replay-v2/report.json)：7,131/7,131条响应通过，无额外宿主请求。
- [TypeScript实机](../captures/revalidation-20261021/native-business-contracts/typescript-live-v4/report.json)：308次RPC、89条业务断言；这是一组客户端集成场景，275项逐方法业务证据来自下表。
- [最终离线检查](../captures/revalidation-20261021/native-business-contracts/final-offline-v1/report.json)：Python 14项、TypeScript 28项测试，签名／场景生成检查和public/core边界检查全部通过。
- [最终原生状态](../captures/revalidation-20261021/native-business-contracts/native-final-v2/report.json)：同一PID 56664／FILETIME 134370513462293157，四域恢复至本轮基线，session inactive、commits 43，无pending／遗留probe，源工程和测试副本字节不变。产品未重新编译、部署或重启。

额外独立核对覆盖完整208点Curve及float32投影、非空computed缓存和C采样、console实际UTF16文本／游标、finish即时环境与提交状态、loop原生区间、HostInfo来源及递归metadata成员变化。
具体范围和证据保存在汇总报告的`secondary_semantic_oracles`。未穷举全部参数、错误、撤销、并发与对象寿命。UI／剪贴板扩展、调用者Lua函数体／yield及声库可用性复验不在本轮范围。

首轮完整报告中的失败原样保留：客户端重复finish拒绝已修复，并完成独立恢复及新实机回归；旧Note断言有11条预期值快照被后续对象修改污染，已用冻结预期的新运行替代。
汇总报告明确列出这些历史失配，下表只引用汇总认可且actual／expected精确相符的断言，不把首轮失败报告整体标为成功。

## 逐项证据

每行选择一个已验证报告，列出该方法在该报告中认可的断言数量。返回类型来自签名合同；断言的实际值、预期值和oracle见报告的`business_assertions`。
行号及更完整的跨报告归属见汇总报告的`assertion_integrity_attribution`。

| 方法 | 返回类型 | 业务证据 |
| --- | --- | --- |
| `Automation.add` | `boolean` | [python-full-v1：8条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.clone` | `Automation` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.get` | `number\|array:number` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getAllPoints` | `array:json` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getDefinition` | `json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getIndexInParent` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getInterpolationMethod` | `string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getLinear` | `number\|array:number` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getPoints` | `array:json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.getType` | `string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.remove` | `boolean` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.removeAll` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Automation.simplify` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NestedObject.getIndexInParent` | `int64` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `NestedObject.getParent` | `NestedObject\|null` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `NestedObject.isMemoryManaged` | `boolean` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.clearScriptData` | `void` | [python-note-frozen-expectations-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.clone` | `Note` | [python-note-frozen-expectations-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getAttributes` | `json` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getDetune` | `int64` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getDuration` | `int64` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getEnd` | `int64` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getIndexInParent` | `int64` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getLanguageOverride` | `string` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getLyrics` | `string` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getMusicalType` | `string` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getOnset` | `int64` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getParent` | `NestedObject\|null` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getPhonemes` | `string` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getPitch` | `int64` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getPitchAutoMode` | `boolean` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getRapAccent` | `string` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getRetakes` | `RetakeList` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.getScriptData` | `json` | [python-client-finish-v2：1条](../captures/revalidation-20261021/native-business-contracts/python-client-finish-v2/report.json) |
| `Note.getScriptDataKeys` | `array:string` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.hasScriptData` | `boolean` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.isMemoryManaged` | `boolean` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.removeScriptData` | `void` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setAttributes` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setDetune` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setDuration` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setLanguageOverride` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setLyrics` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setMusicalType` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setOnset` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setPhonemes` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setPitch` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setRapAccent` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `Note.setScriptData` | `void` | [python-client-finish-v2：2条](../captures/revalidation-20261021/native-business-contracts/python-client-finish-v2/report.json) |
| `Note.setTimeRange` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `NoteGroup.addNote` | `int64` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.addPitchControl` | `int64` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.clone` | `NoteGroup` | [python-identities-finish-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-identities-finish-v1/report.json) |
| `NoteGroup.getIndexInParent` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getName` | `string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getNote` | `Note` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getNumNotes` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getNumPitchControls` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getParameter` | `Automation` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getPitchControl` | `PitchControl` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getScale` | `json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.getUUID` | `string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.removeNote` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.removePitchControl` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.setName` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.setScale` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroup.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.clone` | `NoteGroupReference` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getDuration` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getEnd` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getIndexInParent` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getOnset` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getPitchOffset` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getTarget` | `NoteGroup\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getTimeOffset` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.getVoice` | `json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.isInstrumental` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.isMain` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.isMuted` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.setMuted` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.setPitchOffset` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.setTarget` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.setTimeOffset` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.setTimeRange` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `NoteGroupReference.setVoice` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.clone` | `PitchControlCurve` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.getIndexInParent` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.getPitch` | `number` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.getPoints` | `array:json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.getPosition` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.getValueAt` | `number` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.setPitch` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.setPoints` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.setPosition` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlCurve.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.clone` | `PitchControlPoint` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.getIndexInParent` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.getPitch` | `number` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.getPosition` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.isTemporary` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.setPitch` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.setPosition` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PitchControlPoint.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.getPlayhead` | `number` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.getStatus` | `string` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.loop` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.pause` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.play` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.seek` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `PlaybackControl.stop` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.addNoteGroup` | `int64` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.addTrack` | `int64` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getDuration` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getFileName` | `string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getNoteGroup` | `NoteGroup\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getNumNoteGroupsInLibrary` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getNumTracks` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getTimeAxis` | `TimeAxis` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.getTrack` | `Track` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.newUndoRecord` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.removeNoteGroup` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.removeTrack` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Project.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `RetakeList.clearScriptData` | `void` | [python-note-frozen-expectations-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.deleteTake` | `void` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.generateTake` | `int64` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.getIndexInParent` | `int64` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.getNumTakes` | `int64` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.getParent` | `NestedObject` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.getScriptData` | `json` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.getScriptDataKeys` | `array:string` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.hasScriptData` | `boolean` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.isMemoryManaged` | `boolean` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.removeScriptData` | `void` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.setActiveTake` | `void` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `RetakeList.setScriptData` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `SV.blackKey` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.blick2Quarter` | `number` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.blick2Seconds` | `number` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.blickRoundDiv` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.blickRoundTo` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.create` | `NativeHandle` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.finish` | `void` | [python-client-finish-v2：2条](../captures/revalidation-20261021/native-business-contracts/python-client-finish-v2/report.json) |
| `SV.freq2Pitch` | `number` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.getComputedAttributesForGroup` | `array:json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.getComputedPitchForGroup` | `array:(number\|null)` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.getHostInfo` | `json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.getPhonemesForGroup` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.getPlayback` | `PlaybackControl` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.getProject` | `Project` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.pitch2Freq` | `number` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.print` | `void` | [python-print-v3：6条](../captures/revalidation-20261021/native-business-contracts/python-print-v3/report.json) |
| `SV.quarter2Blick` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.scaleNotes` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.scaleTypes` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.seconds2Blick` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `SV.setTimeout` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `ScriptableNestedObject.clearScriptData` | `void` | [python-note-frozen-expectations-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `ScriptableNestedObject.getIndexInParent` | `int64` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `ScriptableNestedObject.getParent` | `NestedObject\|null` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `ScriptableNestedObject.getScriptData` | `json` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `ScriptableNestedObject.getScriptDataKeys` | `array:string` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `ScriptableNestedObject.hasScriptData` | `boolean` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `ScriptableNestedObject.isMemoryManaged` | `boolean` | [python-note-frozen-expectations-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `ScriptableNestedObject.removeScriptData` | `void` | [python-note-frozen-expectations-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `ScriptableNestedObject.setScriptData` | `void` | [python-note-frozen-expectations-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-note-frozen-expectations-v1/report.json) |
| `TimeAxis.addMeasureMark` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.addTempoMark` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.clone` | `TimeAxis` | [python-identities-finish-v1：5条](../captures/revalidation-20261021/native-business-contracts/python-identities-finish-v1/report.json) |
| `TimeAxis.getAllMeasureMarks` | `array:json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getAllTempoMarks` | `array:json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getBlickFromSeconds` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getMeasureAt` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getMeasureMarkAt` | `json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getMeasureMarkAtBlick` | `json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getSecondsFromBlick` | `number` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.getTempoMarkAt` | `json` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.removeMeasureMark` | `boolean` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.removeTempoMark` | `boolean` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TimeAxis.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.addGroupReference` | `int64` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.clone` | `Track` | [python-identities-finish-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-identities-finish-v1/report.json) |
| `Track.getDisplayColor` | `string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getDisplayOrder` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getDuration` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getGroupReference` | `NoteGroupReference` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getIndexInParent` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getMixer` | `TrackMixer` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getName` | `string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getNumGroups` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getParent` | `NestedObject\|null` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.isBounced` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.removeGroupReference` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.setBounced` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.setDisplayColor` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.setName` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `Track.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.clearScriptData` | `void` | [python-full-v1：4条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.getFxParams` | `json` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.getGainDecibel` | `number` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.getIndexInParent` | `int64` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.getPan` | `number` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.getParent` | `NestedObject\|null` | [python-identities-finish-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-identities-finish-v1/report.json) |
| `TrackMixer.getScriptData` | `json` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.getScriptDataKeys` | `array:string` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.hasScriptData` | `boolean` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.isMemoryManaged` | `boolean` | [python-full-v1：1条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.isMuted` | `boolean` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.isSolo` | `boolean` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.removeScriptData` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.setFxParams` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.setGainDecibel` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.setMuted` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.setPan` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.setScriptData` | `void` | [python-full-v1：3条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |
| `TrackMixer.setSolo` | `void` | [python-full-v1：2条](../captures/revalidation-20261021/native-business-contracts/python-full-v1/report.json) |

由`tools/render_bridge_business_acceptance.py`从冻结证据生成；`--check`仅检查本页，无宿主调用。
