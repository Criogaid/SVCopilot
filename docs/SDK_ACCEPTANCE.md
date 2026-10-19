# SDK 验收总表

由 `python -X utf8 tools/generate_sdk_acceptance.py` 从全部维护中的公开 C 头文件、
`sv_layout.h`、生成目录输入及实际源码消费者提取；`--check` 检测范围和接线漂移。
各类别独立计数，不相加为函数总数。消费者列列出实际引用文件（含测试）；
无引用的 layout 定义仍保留。词法提取不等于完整 C 调用图。

状态：待核证＝尚无适用性签核；待复用＝找到旧证据入口，先核对源码／宿主／构建后采用；
缺口＝已知不满足合同；静态通过＝仅明确的静态结论。引用源码、旧报告或旁注本身不证明通过。
读取采用样例文件独立预期；共用 ABI 验证一次，消费者核对接线；写路径验收包含读回、
官方支持的 history、通知完成、所有权释放和恢复。已有材料入口为 PROGRESS.md 和 C_ABI_REVALIDATION.md。

| 范围 | 项数 |
| --- | ---: |
| Field / size / slot / constant | 341 |
| Generated closure catalogue | 372 |
| Private address | 182 |
| Private aggregate layout | 19 |
| Private function signature | 60 |
| Public C | 138 |

以下每项只保存消费者、证据来源、状态、具体缺口和完成条件。

## Automation

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_AUTO_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_automation_setters.py | sdk/backend/live/sv_layout.h:2352 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_DEFINITION_BYTES`；adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2310 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_DEFINITION_COUNT`；adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2311 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_DEFINITION_DEFAULT`；adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2312 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_BASE_COUNT`；adapter/tests/probe_automation_interpolation.h, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2318 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_BASE_TREE`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2313 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_INTERPOLATION`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2308 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_OVERLAY_COUNT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2332 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_OVERLAY_TREE`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2331 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_POINTS_BEGIN`；无外部引用 | sdk/backend/live/sv_layout.h:2433 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_POINTS_END`；无外部引用 | sdk/backend/live/sv_layout.h:2434 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_SELECTED_ORIGINAL_COUNT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2334 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2333 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_TYPE_ID`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2292 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_TYPE_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:2432 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_TYPE_SUFFIX`；tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2293 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_WORKING_COUNT`；adapter/tests/probe_automation_interpolation.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2344 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_WORKING_TREE`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2343 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_BLICK`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2393 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_LEFT`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2389 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_NIL`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2392 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_PARENT`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2390 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_RIGHT`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2391 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_VALUE`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2394 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_POINT_BYTES`；无外部引用 | sdk/backend/live/sv_layout.h:2435 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CURVE_FIELD_COUNT`；adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:920 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CURVE_FIELD_TREE`；adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:919 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_AUTOMATION`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_sdk_curve_evidence.py | sdk/backend/live/sv_layout.h:1039 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PITCH_CONTROL_CURVE`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, sdk/backend/live/bridge.c, sdk/tests/test_bridge_json.c | sdk/backend/live/sv_layout.h:894 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_DIVISION_AUTOMATIC`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1434 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `Automation.add`；adapter/tests/probe_automation_clone_crud.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/extract_automation_setters_ida.py, tools/verify_automation_clone_crud_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.clone`；adapter/tests/probe_automation_clone.h, tools/annotate_automation_clone_ida.py, tools/extract_automation_clone_ida.py, tools/verify_automation_clone_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.get`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, sdk/backend/live/sv_automation.c, tools/annotate_automation_overlay_ida.py, tools/extract_automation_interpolation_ida.py, tools/extract_automation_setters_ida.py, tools/verify_automation_ranges_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getAllPoints`；adapter/tests/probe_automation_clone.h, sdk/backend/live/sv_automation.c, tools/annotate_automation_overlay_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getDefinition`；sdk/backend/live/sv_automation.c, tools/extract_automation_setters_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getInterpolationMethod`；adapter/tests/probe_automation_interpolation.h, tools/extract_automation_interpolation_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getLinear`；adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_vectors.h, tools/extract_automation_interpolation_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getPoints`；adapter/tests/probe_automation_ranges.h, tools/verify_automation_ranges_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.getType`；sdk/backend/live/sv_automation.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.remove`；adapter/tests/probe_automation_clone_crud.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_bridge_json.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_note_numeric_setters.c, tools/extract_automation_setters_ida.py, tools/extract_structured_bindings_ida.py, tools/verify_automation_clone_crud_static.py | captures/thunk-tables.json；captures/revalidation-20261019/automation-remove/static/index.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json | 静态通过；限定实机通过 | 目录已修1～2参，空／非空克隆CRUD通过；产品门禁待部署 | 部署后验证 bridge／legacy 的双参数门禁和 C 单点删除 |
| `Automation.removeAll`；adapter/tests/probe_automation_clone_crud.h, tools/extract_automation_setters_ida.py, tools/verify_automation_clone_crud_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Automation.simplify`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getPitchAutoMode`；tools/extract_note_read_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.clone`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.getPitch`；tools/annotate_pitch_control_reads_ida.py, tools/extract_control_pending_ida.py, tools/extract_pitch_control_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.getPoints`；adapter/tests/probe_pitch_control_setters.h, tools/annotate_pitch_control_reads_ida.py, tools/extract_control_pending_ida.py, tools/extract_pitch_control_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.getPosition`；tools/annotate_pitch_control_reads_ida.py, tools/extract_control_pending_ida.py, tools/extract_pitch_control_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.getValueAt`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.setPitch`；tools/extract_pitch_control_mutations_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.setPoints`；tools/extract_pitch_control_mutations_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.setPosition`；tools/extract_pitch_control_mutations_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlCurve.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_AUTO_ADD`；无外部引用 | sdk/backend/live/sv_layout.h:357 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_ADD_NATIVE`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:724 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_CLEAR_NATIVE`；tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2416 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_CLONE`；无外部引用 | sdk/backend/live/sv_layout.h:449 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_COMMIT_SELECTED`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2365 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_DEFINITION_TABLE`；adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2309 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET`；无外部引用 | sdk/backend/live/sv_layout.h:399；docs/AUTOMATION_INTERPOLATION_REVALIDATION.md:3 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET_INTERPOLATION`；无外部引用 | sdk/backend/live/sv_layout.h:429 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET_LINEAR`；无外部引用 | sdk/backend/live/sv_layout.h:411 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET_POINTS`；无外部引用 | sdk/backend/live/sv_layout.h:345；docs/AUTOMATION_RANGES_REVALIDATION.md:3 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET_TYPE`；无外部引用 | sdk/backend/live/sv_layout.h:450 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_REMOVE`；无外部引用 | sdk/backend/live/sv_layout.h:370；captures/revalidation-20261019/automation-remove/static/index.json；captures/revalidation-20261018/automation-clone-crud-v1/first-replay-v1/report.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json | 静态通过；detached CRUD通过 | 产品目录范围门禁改变待部署；attached历史复用待核适用性 | 新产品真实C删除／history，bridge双参数范围 |
| `SV_VA_AUTO_SHIFT_SELECTED`；adapter/tests/probe_automation_transient.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2364 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_STAGE_SELECTED`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2363 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PITCH_CURVE_GET_POINTS_TABLE`；adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:1016 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PITCH_CURVE_TRANSFORM`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1001 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIME_GRID_AUTOMATIC`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1441 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostAutomationTree`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h | sdk/backend/live/sv_layout.h:2380 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostAutomationAddFn`；tools/annotate_automation_setters_ida.py, tools/verify_automation_setters_static.py | sdk/backend/live/sv_layout.h:725 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostAutomationCommitFn`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:2383 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostAutomationShiftFn`；adapter/tests/probe_automation_transient.h | sdk/backend/live/sv_layout.h:2382 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostAutomationStageFn`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:2381 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostTimeGridAutomaticFn`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1442 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_automation_add_point`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_automation_contract.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c | sdk/include/sv_sdk.h:391 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_automation_get_point`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_contract.c, sdk/tests/test_automation_reads.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, tools/revalidate_sdk_curves.py, tools/verify_sdk_curve_evidence.py | sdk/include/sv_sdk.h:386；captures/revalidation-20261018/automation-clone-crud-v1/first-replay-v1/report.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json | 限定通过 | 空／非空源及detached克隆正常读取已闭环；其它历史域按原证据范围复用 | 本轮文件点集／类型与实际C结果一致；实现未改，无需重复正常读取 |
| `sv_automation_get_points_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_automation.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_contract.c, sdk/tests/test_automation_reads.c, sdk/tests/test_mock.c, tools/revalidate_sdk_curves.py, tools/verify_sdk_curve_evidence.py | sdk/include/sv_sdk.h:382；captures/revalidation-20261018/automation-clone-crud-v1/first-replay-v1/report.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json | 限定通过 | 空／非空源及detached克隆正常读取已闭环；其它历史域按原证据范围复用 | 本轮文件点集／类型与实际C结果一致；实现未改，无需重复正常读取 |
| `sv_automation_get_type`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_automation.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_reads.c, tools/revalidate_sdk_curves.py, tools/verify_sdk_curve_evidence.py | sdk/include/sv_sdk.h:378；captures/revalidation-20261018/automation-clone-crud-v1/first-replay-v1/report.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json；docs/AUTOMATION_RANGES_REVALIDATION.md:15；docs/SESSION_STATE.md:1107 | 限定通过 | 空／非空源及detached克隆正常读取已闭环；其它历史域按原证据范围复用 | 本轮文件点集／类型与实际C结果一致；实现未改，无需重复正常读取 |
| `sv_automation_remove_point`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_automation_contract.c, sdk/tests/test_note_numeric_setters.c | sdk/include/sv_sdk.h:395 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_automation`；sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_contract.c, sdk/tests/test_mock.c | sdk/include/sv_mock.h:39 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_pitch_auto_mode`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, tools/probe_note_read_boundaries.py | sdk/include/sv_sdk.h:307 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_pitch_auto_mode`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c | sdk/include/sv_sdk.h:308 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## FX / mixer

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_DIAG_FX_SETTER_CLOSURE_TABLE`；adapter/tests/probe_fx_write.h, tools/checkpoint_fx_setters.py | sdk/backend/live/sv_layout.h:642 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_ACCESS_BYTES`；adapter/tests/probe_fx_write.h, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:1078 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_GAIN`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1099 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_MUTED`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1097 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_PAN`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1100 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_SOLO`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1098 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_UNDO_STATE`；adapter/tests/probe_fx_write.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_mixer_setters_static.py | sdk/backend/live/sv_layout.h:1116；docs/C_ABI_REVALIDATION.md:283；docs/SESSION_STATE.md:351 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_MIXER`；adapter/tests/probe_fx_write.h, sdk/backend/live/sv_access.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_fx_reads.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:1020 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_MIXER`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_scalar_boundaries.py | sdk/backend/live/sv_layout.h:1091 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `Track.getMixer`；tools/extract_navigation_reads_ida.py, tools/extract_scalar_boundaries_ida.py, tools/probe_fx_setters.py, tools/verify_fx_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.getFxParams`；sdk/backend/live/sv_fx.c, sdk/tests/test_bridge_json.c, tools/checkpoint_structured_reads.py, tools/probe_fx_setters.py, tools/verify_fx_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.getGainDecibel`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.getPan`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.isMuted`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.isSolo`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setGainDecibel`；sdk/backend/live/sv_live.c, sdk/tests/test_note_numeric_setters.c, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setMuted`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setPan`；sdk/backend/live/sv_live.c, sdk/tests/test_note_numeric_setters.c, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setSolo`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_MIXER_GET_FX_PARAMS`；无外部引用 | sdk/backend/live/sv_layout.h:576 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_GET_GAIN_DB`；无外部引用 | sdk/backend/live/sv_layout.h:519 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_GET_PAN`；无外部引用 | sdk/backend/live/sv_layout.h:531 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_SET_FX_PARAMS`；无外部引用 | sdk/backend/live/sv_layout.h:633 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_SET_GAIN_DB`；无外部引用 | sdk/backend/live/sv_layout.h:530 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_SET_PAN`；无外部引用 | sdk/backend/live/sv_layout.h:539 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_fx_params_init_defaults`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c | sdk/include/sv_sdk.h:488 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_get_fx_params`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:486；docs/BRIDGE_JSON.md:64；docs/C_ABI_REVALIDATION.md:1095 | 缺口 | 公开合同／真实宿主路径未完成，UNSUPPORTED 不算通过 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_get_fx_params_v2`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_fx.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_fx_reads.c, sdk/tests/test_mock.c, tools/probe_fx_sdk_reads.py, tools/verify_fx_sdk_evidence.py | sdk/include/sv_sdk.h:498；docs/BRIDGE_JSON.md:66；docs/C_ABI_REVALIDATION.md:763 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_get_gain_db`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:480 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_get_pan`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:483 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_set_fx_params`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py, tools/annotate_fx_setter_ida.py | sdk/include/sv_sdk.h:487 | 缺口 | 公开合同／真实宿主路径未完成，UNSUPPORTED 不算通过 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_set_gain_db`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:482 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_set_pan`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:484 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_mixer`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py, tools/probe_parent_navigation.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:373 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Group

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_EDITOR_FIELD_CURRENT_GROUP`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2504 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_ACCESS_BYTES`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:1076 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_CHILD_SNAPSHOTS`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_setters.h, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1162 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_CHILD_SNAPSHOT_ACTIVE`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_setters.h | sdk/backend/live/sv_layout.h:963 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_DEFERRED_CONTROL_CAPACITY`；无外部引用 | sdk/backend/live/sv_layout.h:1008 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_DEFERRED_CONTROL_COUNT`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1009 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_DEFERRED_CONTROL_DATA`；无外部引用 | sdk/backend/live/sv_layout.h:1007 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_NAME`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_model_text_reads.py | sdk/backend/live/sv_layout.h:2083 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_SCALE_ROOT`；adapter/tests/probe_track_removal_native.c, tools/checkpoint_group_scale.py | sdk/backend/live/sv_layout.h:2102 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_SCALE_TYPE`；adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, tools/checkpoint_group_scale.py | sdk/backend/live/sv_layout.h:2101 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_UNFINISHED_EDITS`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1146 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_UUID`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_track.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, tools/probe_model_text_reads.py | sdk/backend/live/sv_layout.h:2084 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_INIT_PADDING_FRAMES`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2718 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_NOTE_GROUP`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, tools/probe_model_text_reads.py, tools/probe_navigation_scalars.py, tools/probe_note_collection_reads.py, tools/verify_name_implementation.py | sdk/backend/live/sv_layout.h:886 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_TO_STRING_OFFSET`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:3031 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `MainEditorView.getCurrentGroup`；tools/extract_root_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `MainEditorView.setCurrentGroup`；sdk/backend/live/sv_live.c, tools/verify_editor_selection.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.clone`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getName`；tools/extract_model_text_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getParameter`；adapter/tests/probe_track_removal_native.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getScale`；adapter/tests/probe_scale_setters.h, tools/checkpoint_group_scale.py, tools/verify_group_scale_build.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getUUID`；tools/extract_model_text_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.setName`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/extract_model_text_reads_ida.py, tools/extract_name_setters_ida.py, tools/verify_name_implementation.py, tools/verify_name_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.addNoteGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getNoteGroup`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getNumNoteGroupsInLibrary`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.removeNoteGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getPhonemesForGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_BINDING_UNWRAP`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2925 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DB_ROAMING_FOLDER_SLOT`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2209 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EDITOR_FOCUS_GROUP`；无外部引用 | sdk/backend/live/sv_layout.h:517 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EDITOR_GET_CURRENT_GROUP`；无外部引用 | sdk/backend/live/sv_layout.h:516 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EDITOR_SET_CURRENT_GROUP`；无外部引用 | sdk/backend/live/sv_layout.h:514 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EMPTY_STRING_SINGLETON`；tools/probe_note_text_setters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:2139 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_GET_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:222 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_GET_SCALE`；无外部引用 | sdk/backend/live/sv_layout.h:306 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_SET_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:233 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_SET_SCALE`；无外部引用 | sdk/backend/live/sv_layout.h:264 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_SET_SCALE_TABLE`；adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:281；docs/GROUP_SCALE_REVALIDATION.md:57 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_JUCE_STRING_CTOR`；无外部引用 | sdk/backend/live/sv_layout.h:1686 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_JUCE_STRING_FROM_UTF8`；adapter/tests/probe_attribute_input.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_strings.c | sdk/backend/live/sv_layout.h:1687 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_JUCE_STRING_RELEASE`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_voice.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_voice_arguments.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:1688 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NG_SET_NAME_CORE`；sdk/tests/test_note_numeric_setters.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1782 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostNoteGroupAddFn`；tools/verify_note_collection_setters_static.py | sdk/backend/live/sv_layout.h:2067 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteGroupRemoveFn`；tools/verify_note_collection_setters_static.py | sdk/backend/live/sv_layout.h:691 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_editor_get_current_group`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:477 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_editor_set_current_group`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_editor_selection.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_selected_points_controller.py | sdk/include/sv_sdk.h:473；docs/C_ABI_REVALIDATION.md:733 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_group`；sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c | sdk/include/sv_mock.h:36 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_note_text_reads.c, sdk/tests/verify_parity.py, tools/probe_model_text_reads.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:311 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_uuid`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_note_text_reads.c, tools/probe_editor_selection.py, tools/probe_model_text_reads.py, tools/probe_object_factory.py, tools/verify_model_text_evidence.py | sdk/include/sv_sdk.h:277；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_set_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:312 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Note

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_EDITOR_FIELD_SELECTION`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1216 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_NOTE_ARRAY`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, tools/probe_note_read_boundaries.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1189 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_NOTE_COLLECTION`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_collection_evidence.py | sdk/backend/live/sv_layout.h:1178；docs/C_ABI_REVALIDATION.md:877 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_NOTE_COUNT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_note_read_boundaries.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1198 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c | sdk/backend/live/sv_layout.h:1073 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_ATTRIBUTES`；adapter/tests/probe_attribute_state.h | sdk/backend/live/sv_layout.h:2021 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_DETUNE`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_structured_boundaries.py | sdk/backend/live/sv_layout.h:1979 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_DURATION`；adapter/tests/probe_note_selection_transient.h, sdk/tests/test_layout_semantics.c, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1920 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_LANGUAGE`；adapter/tests/probe_attribute_state.h, sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_note_text_reads.py, tools/probe_structured_boundaries.py | sdk/backend/live/sv_layout.h:2004 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_LYRICS`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_note_text_reads.py | sdk/backend/live/sv_layout.h:1135 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_ONSET`；adapter/tests/probe_note_selection_transient.h, sdk/tests/test_layout_semantics.c, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1919 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_PHONEMES`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_note_text_reads.py | sdk/backend/live/sv_layout.h:1136 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_PITCH`；adapter/tests/probe_note_selection_transient.h, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1893 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_PITCH_SNAPSHOT`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h, sdk/tests/test_layout_semantics.c, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/verify_note_read_boundaries.py | sdk/backend/live/sv_layout.h:1916 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_SNAPSHOT_DURATION`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, sdk/tests/test_layout_semantics.c, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1973 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_SNAPSHOT_ONSET`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, sdk/tests/test_layout_semantics.c, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1972 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_TIME_INTERFACE`；sdk/backend/live/sv_access.c, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1937 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h, sdk/tests/test_layout_semantics.c, tools/probe_note_numeric_setters.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1971 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_UNDO_STATE`；sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:2031 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_ADJACENT_MIN_BLICK`；adapter/tests/probe_note_resize_write.h | sdk/backend/live/sv_layout.h:1411 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_ADJACENT_LEFT`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1334 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_ADJACENT_RIGHT`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1335 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_COUNT`；adapter/tests/probe_selection_reads.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py | sdk/backend/live/sv_layout.h:1279 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_DATA`；adapter/tests/probe_selection_reads.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py | sdk/backend/live/sv_layout.h:1278 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_ORIGINALS`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1331 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_ORIGINAL_COUNT`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1332 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_ORIGINAL_BYTES`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1333 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SIZE`；无外部引用 | sdk/backend/live/sv_layout.h:1048 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_TIME_SLOT_DURATION`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1940 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_TIME_SLOT_END`；无外部引用 | sdk/backend/live/sv_layout.h:1946 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_TIME_SLOT_ONSET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1939 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_SELECTION_FIELD_NOTES`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py | sdk/backend/live/sv_layout.h:1277 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_SELECTION_FIELD_POINT_SETS`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1264 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_SELECTION_FIELD_REF_HANDLE`；adapter/tests/probe_selection_reads.h, tools/probe_note_selection_counters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1250 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_SELECTION_FIELD_SET_COUNT`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1265 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_NOTE`；adapter/tests/probe_attribute_state.h, adapter/tests/probe_note_selection_transient.h, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, tools/probe_note_collection_reads.py, tools/probe_note_read_boundaries.py, tools/probe_note_text_reads.py | sdk/backend/live/sv_layout.h:885 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_TRACK_SELECTION`；tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1217 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VT_TRACK_SELECTION`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1229 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `ArrangementSelectionState.clearAll`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.clearGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.getSelectedGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.hasSelectedContent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.hasSelectedGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.hasUnfinishedEdits`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.registerClearCallback`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.registerSelectionCallback`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.selectGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementSelectionState.unselectGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementView.getSelection`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `GroupSelection.clearGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `GroupSelection.getSelectedGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `GroupSelection.hasSelectedGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `GroupSelection.selectGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `GroupSelection.unselectGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `MainEditorView.getSelection`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_selection_reads.h, tools/extract_note_selection_transient_ida.py, tools/extract_selection_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.clone`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getAttributes`；adapter/tests/attribute_result_bits.h | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getDetune`；tools/extract_note_read_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getDuration`；adapter/tests/probe_note_selection_transient.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/verify_note_move_boundaries_live.py, tools/verify_note_numeric_setters.py, tools/verify_note_prepare_clear_live.py, tools/verify_note_resize_live.py, tools/verify_note_resize_reference_live.py, tools/verify_note_selection_counters.py, tools/verify_note_selection_transient_live.py, tools/verify_note_text_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getEnd`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getLanguageOverride`；tools/extract_note_read_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getLyrics`；tools/extract_note_read_boundaries_ida.py, tools/probe_note_text_setters.py, tools/verify_note_text_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getMusicalType`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getOnset`；adapter/tests/probe_note_selection_transient.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/verify_note_move_boundaries_live.py, tools/verify_note_numeric_setters.py, tools/verify_note_prepare_clear_live.py, tools/verify_note_resize_live.py, tools/verify_note_resize_reference_live.py, tools/verify_note_selection_counters.py, tools/verify_note_selection_transient_live.py, tools/verify_note_text_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getPhonemes`；tools/extract_note_read_boundaries_ida.py, tools/probe_note_text_setters.py, tools/verify_note_text_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getPitch`；adapter/tests/probe_note_selection_transient.h, sdk/tests/test_bridge_json.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_mock_server.py, tools/extract_note_read_boundaries_ida.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/verify_note_move_boundaries_live.py, tools/verify_note_numeric_setters.py, tools/verify_note_prepare_clear_live.py, tools/verify_note_resize_live.py, tools/verify_note_resize_reference_live.py, tools/verify_note_selection_counters.py, tools/verify_note_selection_transient_live.py, tools/verify_note_text_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getRapAccent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getRetakes`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setAttributes`；adapter/tests/probe_attribute_detached.h, adapter/tests/probe_attribute_write.h, tools/annotate_attribute_rejections_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setDetune`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setDuration`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setLanguageOverride`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setLyrics`；sdk/backend/live/sv_access.c, sdk/tests/test_bridge_live.py, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setMusicalType`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setOnset`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c, tools/probe_notification_chain.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setPhonemes`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setPitch`；sdk/backend/live/sv_access.c, sdk/tests/test_bridge_live.py, sdk/tests/test_note_numeric_setters.c, tools/capture_callctx.py, tools/ui_thread_call.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setRapAccent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Note.setTimeRange`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.addNote`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/annotate_note_collection_setters_ida.py, tools/extract_note_collection_setters_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getNote`；tools/extract_navigation_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getNumNotes`；tools/extract_navigation_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.removeNote`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/extract_note_collection_setters_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SelectionStateBase.clearAll`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SelectionStateBase.hasSelectedContent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SelectionStateBase.hasUnfinishedEdits`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SelectionStateBase.registerClearCallback`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SelectionStateBase.registerSelectionCallback`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.clearAll`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.clearGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.clearNotes`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.getSelectedGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.getSelectedNotes`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.getSelectedPoints`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.hasSelectedContent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.hasSelectedGroups`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.hasSelectedNotes`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.hasUnfinishedEdits`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.registerClearCallback`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.registerSelectionCallback`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.selectGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.selectNote`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.selectPoints`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.unselectGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.unselectNote`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.unselectPoints`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_GROUP_ADD_NOTE`；无外部引用 | sdk/backend/live/sv_layout.h:236 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_GET_NOTE`；无外部引用 | sdk/backend/live/sv_layout.h:235 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_GET_NUM_NOTES`；无外部引用 | sdk/backend/live/sv_layout.h:234 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_REMOVE_NOTE`；无外部引用 | sdk/backend/live/sv_layout.h:237 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NG_ADD_NOTE_NATIVE`；tools/audit_c_abi_ida.py, tools/verify_note_collection_implementation.py | sdk/backend/live/sv_layout.h:2066 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NG_REMOVE_NOTE_NATIVE`；tools/audit_c_abi_ida.py, tools/verify_note_collection_implementation.py | sdk/backend/live/sv_layout.h:690 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_COLLECTION_GET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_collection_evidence.py | sdk/backend/live/sv_layout.h:1177；docs/C_ABI_REVALIDATION.md:877 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_CTOR`；tools/audit_c_abi_ida.py, tools/verify_note_collection_implementation.py | sdk/backend/live/sv_layout.h:2048 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_ATTRIBUTES`；无外部引用 | sdk/backend/live/sv_layout.h:133 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_DURATION`；无外部引用 | sdk/backend/live/sv_layout.h:69 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_LYRICS`；无外部引用 | sdk/backend/live/sv_layout.h:76 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_ONSET`；无外部引用 | sdk/backend/live/sv_layout.h:59 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_PHONEMES`；无外部引用 | sdk/backend/live/sv_layout.h:90 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_PITCH`；无外部引用 | sdk/backend/live/sv_layout.h:44；docs/C_ABI_REVALIDATION.md:1231 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_MARK_DIRTY`；tools/audit_c_abi_ida.py, tools/verify_voice_setters_static.py | sdk/backend/live/sv_layout.h:1583 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_PITCH_NATIVE`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_read_boundaries.py | sdk/backend/live/sv_layout.h:1917 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SELECTION_COMMIT`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1296 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SELECTION_MOVE`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1346 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SELECTION_PREPARE`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1295 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SELECTION_RESIZE`；adapter/tests/probe_note_resize_write.h | sdk/backend/live/sv_layout.h:1406 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_ATTRIBUTES`；无外部引用 | sdk/backend/live/sv_layout.h:220 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_DURATION`；无外部引用 | sdk/backend/live/sv_layout.h:75 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_LYRICS`；无外部引用 | sdk/backend/live/sv_layout.h:89 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_ONSET`；无外部引用 | sdk/backend/live/sv_layout.h:67 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_PHONEMES`；无外部引用 | sdk/backend/live/sv_layout.h:97 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_PITCH`；无外部引用 | sdk/backend/live/sv_layout.h:54 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_TIME_DURATION`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1949 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_TIME_END`；无外部引用 | sdk/backend/live/sv_layout.h:1947 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_TIME_ONSET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1948 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_TIME_VTABLE`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1938 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_UNDO_COMMIT`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1593 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_UNDO_PREPARE`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1587 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_SELECTION_COMMIT_POINTS`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1497 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_SELECTION_HAS_UNFINISHED`；tools/probe_note_selection_counters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1241 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_SELECTION_SELECT_POINTS`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1516 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_SELECTION_STAGE_POINTS`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1496 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostNoteAttributes`；adapter/tests/probe_attribute_state.h | sdk/backend/live/sv_layout.h:2029；docs/NOTE_ATTRIBUTES_REVALIDATION.md:59 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNotePhoneme`；adapter/tests/probe_attribute_state.h | sdk/backend/live/sv_layout.h:2030；docs/NOTE_ATTRIBUTES_REVALIDATION.md:59 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostNoteCollectionAtFn`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1179；docs/C_ABI_REVALIDATION.md:877 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteCtorFn`；tools/verify_note_collection_setters_static.py | sdk/backend/live/sv_layout.h:2049 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNotePitchFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:1918 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteSelectionCommitFn`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1314 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteSelectionMoveFn`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1372 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteSelectionPrepareFn`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1313 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteSelectionResizeFn`；adapter/tests/probe_note_resize_write.h | sdk/backend/live/sv_layout.h:1416 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteTimeFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:1974 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteUndoCommitFn`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:1602 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteUndoPrepareFn`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:1601；docs/SESSION_STATE.md:83 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_mock_create_note`；sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c | sdk/include/sv_mock.h:38 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_create`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/annotate_note_collection_implementation_ida.py, tools/annotate_note_collection_setters_ida.py | sdk/include/sv_sdk.h:256；docs/NOTE_ATTRIBUTES_REVALIDATION.md:158；docs/PITCH_CONTROL_REVALIDATION.md:72 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_detune`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock_note_contract.c, tools/probe_note_read_boundaries.py, tools/probe_structured_boundaries.py, tools/probe_track_removal.py, tools/verify_structured_boundary_evidence.py | sdk/include/sv_sdk.h:267；docs/REVALIDATION.md:670；docs/SESSION_STATE.md:1047 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_duration`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:300 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_language_override`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_text_reads.c, tools/probe_structured_boundaries.py, tools/probe_track_removal.py, tools/verify_structured_boundary_evidence.py | sdk/include/sv_sdk.h:276；docs/REVALIDATION.md:670；docs/SESSION_STATE.md:1047 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_lyrics`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_text_reads.c, sdk/tests/verify_parity.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:302 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_onset`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:298 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_phonemes`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_text_reads.c, sdk/tests/verify_parity.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:304 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_pitch`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:259 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_add_note`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py, tools/annotate_note_collection_implementation_ida.py | sdk/include/sv_sdk.h:329 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_note`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_note_collection_reads.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:320；docs/C_ABI_REVALIDATION.md:875 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_note_direct`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/verify_parity.py, tools/probe_note_collection_reads.py | sdk/include/sv_sdk.h:644 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_num_notes`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py, tools/probe_note_numeric_setters.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:313 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_num_notes_direct`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py | sdk/include/sv_sdk.h:643 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_remove_note`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:330 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_is_detached`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock_note_contract.c, tools/probe_note_read_boundaries.py | sdk/include/sv_sdk.h:306 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_duration`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:301 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_duration_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py | sdk/include/sv_sdk.h:284 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_lyrics`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:303 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_lyrics_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py, tools/verify_note_text_setters.py | sdk/include/sv_sdk.h:290；docs/SESSION_STATE.md:659 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_onset`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:299 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_onset_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py | sdk/include/sv_sdk.h:283 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_phonemes`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:305 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_phonemes_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py, tools/verify_note_text_setters.py | sdk/include/sv_sdk.h:291；docs/SESSION_STATE.md:659 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_pitch`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:266 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_pitch_direct`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:645 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_pitch_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py | sdk/include/sv_sdk.h:282 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Pitch control / computed pitch

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_GROUP_FIELD_PITCH_CONTROL_CAPACITY`；adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:908 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_PITCH_CONTROL_COUNT`；adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h | sdk/backend/live/sv_layout.h:909 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_PITCH_CONTROL_DATA`；adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h | sdk/backend/live/sv_layout.h:907 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_ID`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_setters.h | sdk/backend/live/sv_layout.h:958 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_PITCH`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:918 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_POSITION`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:917 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_TRANSIENT`；adapter/tests/probe_pitch_control_mutations.h | sdk/backend/live/sv_layout.h:957 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_UNDO_CLONE`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:959 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_NESTED_OFFSET`；adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:910 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_TRANSFORM_SLOT_OFFSET`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1002 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PITCH_CONTROL_POINT`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, sdk/backend/live/bridge.c, sdk/tests/test_bridge_json.c | sdk/backend/live/sv_layout.h:893 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TBL_SV_GET_COMPUTED_PITCH`；无外部引用 | sdk/backend/live/sv_layout.h:1836 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `NoteGroup.addPitchControl`；adapter/tests/probe_pitch_control_mutations.h, tools/extract_pitch_control_mutations_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getNumPitchControls`；tools/annotate_pitch_control_reads_ida.py, tools/extract_pitch_control_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.getPitchControl`；adapter/tests/probe_pitch_control_setters.h, tools/annotate_pitch_control_reads_ida.py, tools/checkpoint_pitch_control_reads.py, tools/extract_control_pending_ida.py, tools/extract_pitch_control_reads_ida.py, tools/generate_pitch_control_catalogue.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroup.removePitchControl`；adapter/tests/probe_pitch_control_mutations.h, tools/extract_pitch_control_mutations_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.clone`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.getPitch`；tools/annotate_pitch_control_reads_ida.py, tools/extract_control_pending_ida.py, tools/extract_pitch_control_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.getPosition`；tools/annotate_pitch_control_reads_ida.py, tools/extract_control_pending_ida.py, tools/extract_pitch_control_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.setPitch`；tools/extract_pitch_control_mutations_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.setPosition`；tools/extract_pitch_control_mutations_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PitchControlPoint.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getComputedAttributesForGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getComputedPitchForGroup`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.clearPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.getSelectedPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.hasSelectedPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.selectPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.unselectPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostPitchControlTransformFn`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1003 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_acoustics_sample_f0`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:512；docs/PITCH_CONTROL_REVALIDATION.md:29；docs/SESSION_STATE.md:13 | 缺口 | 公开合同／真实宿主路径未完成，UNSUPPORTED 不算通过 | 文件预期／真实 C 结果；写路径按域验收 |

## Playback

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_DOC_FIELD_PLAYBACK`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:1200 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:2517 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_INIT_ALIGNMENT_FRAMES`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2719 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_ALLOCATION_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2702 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_FIELD_CHANNELS`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2710 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_FIELD_RATIO`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2709 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_FIELD_SOURCE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2703 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_SLOT_DESTROY`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2717 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2716 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_CONTROL_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2622 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_AUDIO_WRAPPER`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2626 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_HEAD_OVERRIDE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2529 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_LOOP_ENABLED`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2623 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_LOOP_START`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2625 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_OUTPUT_BLOCK_SIZE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2627 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_OUTPUT_CHANNELS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2629 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_OUTPUT_RATE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2628 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_OVERRIDE_HEAD`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2535 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_PAUSED_HEAD`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2536 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2624 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_SAMPLE_INTERFACE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2538 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_START_HEAD`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2534 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_STATUS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:2516 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_STREAM`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2537 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_HEAD_ACCESS_BYTES`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2528 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_INIT_CONTEXT_FIELD_SOURCE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2669 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_POSITION_RESET_FIELD_POSITION`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2591 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SAMPLE_FIELD_POSITION`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2568 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SAMPLE_FIELD_SOURCE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2567 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SAMPLE_SLOT_GET_POSITION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2555 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SAMPLE_SLOT_SET_POSITION`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2569 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SOURCE_RESET_FIELD_INIT_RATE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2715 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SOURCE_RESET_FIELD_POSITION`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2590 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STATE_LOOPING`；sdk/backend/live/sv_live.c | sdk/backend/live/sv_layout.h:2519 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STATE_NATIVE_PAUSED`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_read_implementation.py | sdk/backend/live/sv_layout.h:2539 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STATE_PLAYING`；sdk/backend/live/sv_live.c | sdk/backend/live/sv_layout.h:2518 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_read_implementation.py | sdk/backend/live/sv_layout.h:2541 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_BLOCK_SIZE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2581 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_CONTROL_MODE`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2654 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_INIT_CONTEXT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2668 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_POSITION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2582 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_POSITION_RESET`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2584 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2540 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2583 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_PREPARE_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2652 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SEEK_ACCESS_BYTES`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2602 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SLOT_PREPARE_CONTROL`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2686 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SLOT_RESUME_CONTROL`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2688 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SLOT_SET_POSITION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2570 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SLOT_STOP_CONTROL`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2687 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_STOP_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2653 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PLAYBACK`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:1040 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_DISPLAY_FIELD_PLAYBACK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2786 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `PlaybackControl.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.getPlayhead`；tools/probe_playback_control.py, tools/probe_playback_reads.py, tools/probe_playback_seek.py, tools/verify_playback_read_evidence.py, tools/verify_playback_seek_evidence.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.getStatus`；tools/probe_playback_control.py, tools/probe_playback_reads.py, tools/probe_playback_seek.py, tools/probe_root_reads.py, tools/verify_playback_read_evidence.py, tools/verify_playback_seek_evidence.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.loop`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.pause`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.play`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.seek`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `PlaybackControl.stop`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getPlayback`；sdk/backend/live/bridge.c, tools/extract_root_reads_ida.py, tools/probe_playback_control.py, tools/probe_playback_reads.py, tools/probe_playback_seek.py, tools/verify_playback_read_evidence.py, tools/verify_playback_seek_evidence.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2701 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_GET_PLAYHEAD`；无外部引用 | sdk/backend/live/sv_layout.h:672 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_GET_STATUS`；无外部引用 | sdk/backend/live/sv_layout.h:671 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_HEAD_NATIVE`；sdk/backend/live/sv_live.c, sdk/tests/test_playback_reads.c, tools/audit_c_abi_ida.py, tools/verify_playback_read_implementation.py, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:1559 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_PAUSE`；无外部引用 | sdk/backend/live/sv_layout.h:645 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_PAUSE_NATIVE`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1571 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_PLAY`；adapter/src/main.c, sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:644 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_PLAY_NATIVE`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/audit_c_abi_ida.py, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:1538 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_SAMPLE_AUDIO_INIT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2666 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_SAMPLE_GET_POSITION`；sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c | sdk/backend/live/sv_layout.h:2556 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_SAMPLE_SET_POSITION`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2598 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_SEEK`；无外部引用 | sdk/backend/live/sv_layout.h:670 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_AUDIO_INIT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2667 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_PREPARE_CONTROL`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2649 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_RESUME_CONTROL`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2651 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_SET_POSITION`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2599 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_STOP_CONTROL`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2650 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostPlaybackAudioCtorFn`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2720 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackAudioInitFn`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2722 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackAudioRatioFn`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2721 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackHeadFn`；sdk/backend/live/sv_live.c, tools/verify_playback_read_implementation.py | sdk/backend/live/sv_layout.h:1560 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackPauseFn`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:1574 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackPlayFn`；sdk/backend/live/sv_scalar_setters.cpp, tools/annotate_playback_ida.py, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:1541 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_get_playback_control`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:244 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_playback_tick`；sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c | sdk/include/sv_mock.h:45 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_get_playhead`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_playback_reads.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:502 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_get_status`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_playback_reads.c, sdk/tests/verify_parity.py, tools/verify_playback_static.py | sdk/include/sv_sdk.h:501 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_pause`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_live_rpc.py, sdk/tests/test_mock.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_client.py, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:504 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_play`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_live_rpc.py, sdk/tests/test_mock.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_client.py, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:503 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_seek`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_live_rpc.py, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_rpc_client.py, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:509 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Project / editor

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_AUDIO_LAYOUT_PROJECT_CHANNELS`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2638 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X2_A`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2639 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X2_B`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2640 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X4`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2641 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_PROJECT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:1199 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_EDITOR_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/tests/test_editor_selection.c, tools/verify_root_reads.py | sdk/backend/live/sv_layout.h:2505 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_EDITOR_FIELD_TIME_GRID`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1428 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_FIELD_DOCUMENT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_fx_reads.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, tools/probe_note_numeric_setters.py, tools/probe_note_text_setters.py, tools/probe_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:1882 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c | sdk/backend/live/sv_layout.h:1077 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_FIELD_FILE_NAME`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2138 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_FIELD_UNDO_MANAGER`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, tools/probe_note_numeric_setters.py, tools/probe_note_text_setters.py, tools/probe_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:1624 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_SLOT_NEW_UNDO_RECORD`；sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c | sdk/backend/live/sv_layout.h:1049 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_DOCUMENT_ROOT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2678 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_MAIN_EDITOR`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, tools/verify_root_reads.py | sdk/backend/live/sv_layout.h:1026 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PROJECT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_track.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, tools/probe_navigation_scalars.py, tools/probe_root_reads.py, tools/probe_scalar_boundaries.py, tools/probe_timeaxis_reads.py, tools/verify_scalar_boundary_evidence.py | sdk/backend/live/sv_layout.h:879 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TBL_SV_GET_PROJECT`；无外部引用 | sdk/backend/live/sv_layout.h:1829 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VT_TIME_GRID_EDITOR`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1433 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_WIN_FIELD_MAIN_EDITOR`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:1201 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `MainEditorView.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `MainEditorView.getNavigation`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `MainEditorView.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `MainEditorView.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getDuration`；tools/extract_root_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getFileName`；tools/extract_root_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.newUndoRecord`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getMainEditor`；sdk/backend/live/bridge.c, tools/extract_root_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getProject`；sdk/backend/live/bridge.c, tools/extract_root_reads_ida.py, tools/probe_fx_setters.py, tools/verify_fx_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_GET_ACTIVE_WINDOW`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1202 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_HOST_OPEN_PROJECT_PATH`；sdk/backend/live/sv_live.c, tools/probe_project_open_json.py | sdk/backend/live/sv_layout.h:1675 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MAIN_EDITOR_SET_TG`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1663；docs/C_ABI_REVALIDATION.md:1242 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_DURATION_NATIVE`；sdk/backend/live/sv_access.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2114 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_GET_DURATION`；无外部引用 | sdk/backend/live/sv_layout.h:453 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_GET_FILE_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:452 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_NEW_UNDO_NATIVE`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1614 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_NEW_UNDO_RECORD`；无外部引用 | sdk/backend/live/sv_layout.h:485 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostActiveWindowFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:1524 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostProjectDurationFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:2121 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostProjectOpenFn`；sdk/backend/live/sv_live.c, tools/verify_inline_signature_static.py | sdk/backend/live/sv_layout.h:1685 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostProjectUndoBoundaryFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:1655 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_get_current_project`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_project.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_automation_overlay.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_project_chain.py, tools/probe_root_reads.py, tools/probe_timeaxis_mutations.py, tools/verify_playback_seek_implementation.py | sdk/include/sv_sdk.h:242；docs/NOTE_ATTRIBUTES_REVALIDATION.md:166 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_get_main_editor`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_root_reads.py, tools/probe_selected_points_controller.py | sdk/include/sv_sdk.h:243 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_project`；sdk/backend/mock/sv_mock.c | sdk/include/sv_mock.h:34 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_open_project`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_rpc_project.c, tools/probe_project_open_json.py | sdk/include/sv_sdk.h:459 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_get_duration`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/verify_parity.py, tools/probe_notification_chain.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:421 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_get_file_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_rpc_project.c, sdk/tests/verify_parity.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:418 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_new_undo_record`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_automation_overlay.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/verify_playback_read_implementation.py, tools/verify_playback_seek_implementation.py | sdk/include/sv_sdk.h:451 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_redo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_automation_overlay.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:453 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_undo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_automation_overlay.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:452 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_document`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_session_lifecycle.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py | sdk/include/sv_sdk.h:628 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Shared boundary / lifecycle

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_APP_FIELD_CATALOGUE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2272 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_APP_FIELD_PRODUCTS`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2271 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_APP_FIELD_REGISTRY_PHASE`；adapter/tests/probe_track_removal_native.c, tools/verify_voice_registry_publish.py | sdk/backend/live/sv_layout.h:2246 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_APP_FIELD_TIMER_GATE`；adapter/tests/probe_track_removal_native.c, tools/verify_voice_registry_publish.py | sdk/backend/live/sv_layout.h:2247 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ARRAY_ACCESS_BYTES`；adapter/tests/attribute_input_tree.h, adapter/tests/probe_pitch_control_reads.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c | sdk/backend/live/sv_layout.h:3004 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ARRAY_FIELD_COUNT`；adapter/tests/attribute_input_tree.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_rpc_legacy.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:2989 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ARRAY_FIELD_ELEMENTS`；adapter/tests/attribute_input_tree.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_rpc_legacy.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:2988 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_FOUR_CHANNELS`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2645 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_ONE_CHANNEL`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2642 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_TWO_CHANNELS_A`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2643 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_TWO_CHANNELS_B`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2644 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_ACCESS_BYTES`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2260 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_DOWNLOAD`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2258 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_FALLBACK`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2256 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_KEY`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2252 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_NAME`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2250 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_PATH`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2254 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_PREFERRED`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2255 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_PRODUCT_ID`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2253 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_TRIALABLE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2257 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_VENDOR`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2251 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_VERSIONS`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2259 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_FIELDS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:1750 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_MANAGER_FIELD_ENTRIES`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2248 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_MANAGER_FIELD_LOCK`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2249 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_COMMON_BYTES`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2268 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_DNNI_A`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2269 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_DNNI_B`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2270 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_INITIALIZED`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2266 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_LOAD_FAILED`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2267 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_NAME`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2264 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_PATH`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2263 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_VERSION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2265 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DIAG_PTR_CEILING`；sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:43 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DIAG_PTR_FLOOR`；sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:42 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_AUDIO_LAYOUT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2679 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_LAST_SEEK_BLICK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2777 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_SAVED_TRANSACTION_STAMP`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1654 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_UNDO_STORAGE`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1642 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_NODE_VALUE_OFF`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2801 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_TREE_FIELD_NODE`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2802 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_FIELD_OBSERVER`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:2808 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_FIELD_SV_WRAPPER`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:1883 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_SLOT_FINISH`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2830 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_SLOT_RELEASE`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2831 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_SLOT_RUN_SOURCE`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2823 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_CODE_BEGIN`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:32 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_CODE_LIMIT`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:33 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_IMAGE_BASE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:30 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_STACK_HIGH_BEGIN`；adapter/src/main.c | sdk/backend/live/sv_layout.h:39 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_STACK_HIGH_LIMIT`；adapter/src/main.c | sdk/backend/live/sv_layout.h:40 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_STACK_LOW_BEGIN`；adapter/src/main.c | sdk/backend/live/sv_layout.h:37 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_STACK_LOW_LIMIT`；adapter/src/main.c | sdk/backend/live/sv_layout.h:38 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_TABLE_BEGIN`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:34 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_TABLE_LIMIT`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:35 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_IAT_POOL_LOCK`；sdk/backend/live/sv_thunk.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_voice_arguments.c, tools/probe_note_collection_reads.py | sdk/backend/live/sv_layout.h:2959 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_IAT_POOL_UNLOCK`；sdk/backend/live/sv_thunk.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_voice_arguments.c, tools/probe_note_collection_reads.py | sdk/backend/live/sv_layout.h:2960 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_INDEX_PROVIDER_SLOT_INDEX`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_navigation_scalars.py | sdk/backend/live/sv_layout.h:1070 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_LUA_ENV_SIZE`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c | sdk/backend/live/sv_layout.h:2807 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NESTED_FIELD_INDEX_PROVIDER`；adapter/tests/probe_attribute_detached.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_track_creation.c, tools/probe_navigation_scalars.py, tools/probe_object_factory.py | sdk/backend/live/sv_layout.h:1993 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NESTED_SLOT_GET_PARENT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:1060 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTIFY_LISTENER_SLOT_CALLBACK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2762 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTIFY_UI_FIELD_TIME_DISPLAY`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2785 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_OBSERVER_STORAGE_WORDS`；无外部引用 | sdk/backend/live/sv_layout.h:2840 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_OBSERVER_VTABLE_SLOTS`；sdk/tests/test_session_lifecycle.c, tools/verify_session_abi_evidence.py | sdk/backend/live/sv_layout.h:2839 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POINT_SET_FIELD_KEYS`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1483 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POINT_SET_FIELD_KEY_COUNT`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1484 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POINT_SET_FIELD_SUFFIX`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1482 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POINT_SET_FIELD_TYPE`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1481 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POOL_FIELD_LOCK`；sdk/backend/live/sv_thunk.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2970 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PRODUCT_FIELD_STATE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2274 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PRODUCT_FIELD_TRIAL_EXPIRED`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2275 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PRODUCT_RECORD_BYTES`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2273 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TAG_DB_VERSION_LEGACY`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2262 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TAG_DB_VERSION_NATIVE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2261 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TAG_PRODUCT_REGISTRY`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2210 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TA_FIELD_START_SECONDS`；tools/probe_scalar_boundaries.py, tools/verify_scalar_boundary_evidence.py | sdk/backend/live/sv_layout.h:2457 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_JEFUHNTJ`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_scale_setters.h, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2918 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_MIDUYS`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_scale_setters.h, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2919 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_NESTED_OBJECT`；adapter/tests/probe_attribute_state.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_bridge_json.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_reads.c, tools/probe_model_text_reads.py, tools/probe_navigation_scalars.py, tools/probe_note_collection_reads.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_note_text_reads.py, tools/probe_root_reads.py, tools/probe_scalar_boundaries.py, tools/probe_selected_points_controller.py, tools/probe_timeaxis_reads.py, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:868 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PARENT_OBJECT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, tools/probe_navigation_scalars.py | sdk/backend/live/sv_layout.h:873 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_VAR_ARRAY`；无外部引用 | sdk/backend/live/sv_layout.h:3029 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_ENTRY_FIELD_TAG`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:2999 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_ENTRY_FIELD_VALUE`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3000 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_ENTRY_VALUE_INDEX`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3001 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_HANDLE_FIELD_CELL`；adapter/tests/probe_selection_reads.h, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:2994 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_HANDLE_FIELD_TOKEN`；adapter/tests/probe_selection_reads.h, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:2995 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_HANDLE_FIELD_WORD8`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:2996 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_METHOD_INVOKE_OFFSET`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:2984 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TABLE_BYTES`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:2983 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_ARRAY`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/scale_coercion_input.h, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_values.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1855 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_BOOL`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/fx_input_tree.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_selection_reads.h, adapter/tests/scale_coercion_input.h, adapter/tests/test_fx_input_tree.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c | sdk/backend/live/sv_layout.h:1846 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_DOUBLE`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/fx_input_tree.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_values.c, sdk/tests/test_voice_arguments.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1851 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_INT64`；adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/scale_coercion_input.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1847 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_NUMBER`；adapter/tests/attribute_input_tree.h, adapter/tests/fx_input_tree.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/test_fx_input_tree.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:1845 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_OBJECT`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/fx_input_tree.h, adapter/tests/probe_attribute_detached.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/probe_track_removal_native.c, adapter/tests/scale_coercion_input.h, adapter/tests/test_attribute_input_tree.c, adapter/tests/test_fx_input_tree.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:1852 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_STRING`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_selection_reads.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c | sdk/backend/live/sv_layout.h:1854 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_VOID`；adapter/tests/attribute_input_tree.h, adapter/tests/probe_attribute_detached.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/scale_coercion_input.h, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:1853 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TOKEN_FIELD_ALIVE`；adapter/tests/probe_selection_reads.h, sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:2997 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TOKEN_WORDS`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:2998 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_VAR_BYTES`；sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:3003 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_VAR_FIELD_VALUE`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3002 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_DISPLAY_CACHE_BYTES`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2788 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_DISPLAY_FIELD_CACHE`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2787 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_FIELD_DIVISION`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1430 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_FIELD_SCALE`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1429 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_FIELD_SNAP_ENABLED`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1431 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_RESIZE_FALLBACK_DIVISION`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1435 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_FIELD_CURSOR`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1645 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_FIELD_NEXT_TRANSACTION`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:1652 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_FIELD_TRANSACTIONS`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1643 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_FIELD_TRANSACTION_COUNT`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1644 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_MANAGER_ACCESS_BYTES`；sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, tools/verify_notification_chain.py | sdk/backend/live/sv_layout.h:1631 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_TRANSACTION_FIELD_STAMP`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1653 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_CLEANUP_OFFSET`；sdk/backend/live/sv_thunk.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_values.c, tools/verify_var_ownership_evidence.py | sdk/backend/live/sv_layout.h:1867 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_COPY_OFFSET`；sdk/backend/live/sv_thunk.c, sdk/tests/test_thunk_values.c, tools/verify_var_ownership_evidence.py | sdk/backend/live/sv_layout.h:1868 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_METADATA_0A_OFFSET`；adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:3036 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_TO_ARRAY_OFFSET`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:3044 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_TO_BOOL_OFFSET`；adapter/tests/probe_attribute_input.h | sdk/backend/live/sv_layout.h:3040 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_TO_DOUBLE_OFFSET`；adapter/tests/probe_attribute_input.h | sdk/backend/live/sv_layout.h:3030 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VT_TIME_GRID_BASE`；无外部引用 | sdk/backend/live/sv_layout.h:1432 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_WRAPPER_ACCESS_BYTES`；sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:3005 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_WRAPPER_FIELD_COUNT`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:2992 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_WRAPPER_FIELD_ENTRIES`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:2991 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `ArrangementView.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementView.getNavigation`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementView.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ArrangementView.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.getTimePxPerUnit`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.getTimeViewRange`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.getValuePxPerUnit`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.getValueViewRange`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.setTimeLeft`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.setTimeRight`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.setTimeScale`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.setValueCenter`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.snap`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.t2x`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.v2y`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.x2t`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `CoordinateSystem.y2v`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NestedObject.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NestedObject.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NestedObject.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.deleteTake`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.generateTake`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.getNumTakes`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.setActiveTake`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `RetakeList.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.blackKey`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.blick2Quarter`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.blick2Seconds`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.blickRoundDiv`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.blickRoundTo`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.create`；adapter/tests/probe_pitch_control_mutations.h, sdk/backend/live/sv_track.c, sdk/tests/test_bridge_json.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_track_creation.c, tools/annotate_factory_arities_ida.py, tools/annotate_note_collection_implementation_ida.py, tools/annotate_object_creation_ida.py, tools/annotate_pitch_control_mutations_ida.py, tools/annotate_track_creation_c_ida.py, tools/checkpoint_factory_arities.py, tools/checkpoint_pitch_control_collections.py, tools/extract_pitch_control_mutations_ida.py, tools/migrate_thunk_arities.py, tools/probe_factory_arities.py, tools/probe_pitch_factory_arity.py, tools/verify_factory_arities.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.finish`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.freq2Pitch`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getArrangement`；sdk/backend/live/bridge.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getHostClipboard`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.getHostInfo`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.pitch2freq`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.print`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.quarter2Blick`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.refreshSidePanel`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.seconds2Blick`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.setHostClipboard`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.setTimeout`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showCustomDialog`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showCustomDialogAsync`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showInputBox`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showInputBoxAsync`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showMessageBox`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showMessageBoxAsync`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showOkCancelBox`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showOkCancelBoxAsync`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showYesNoCancelBox`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `SV.showYesNoCancelBoxAsync`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `ScriptableNestedObject.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `WidgetValue.getEnabled`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `WidgetValue.getValue`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `WidgetValue.setEnabled`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `WidgetValue.setValue`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `WidgetValue.setValueChangeCallback`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_APPLICATION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2147 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_BLICK_ARRAY_SET_CAPACITY`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1517 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_CONTROL_UNDO_COMMIT`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:982 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_CONTROL_UNDO_PREPARE`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:981 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DB_LOCK_ENTER_SLOT`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2207 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DB_LOCK_INIT_SLOT`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2206 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DB_LOCK_LEAVE_SLOT`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2208 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DESC_RELEASE_ALL`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1749 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DOC_TREE_ROOT`；sdk/backend/live/sv_cores.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2800 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DYNAMIC_CAST`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_attribute_state.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_history_boundary.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c, sdk/tests/test_voice_reads.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:860 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_HANDLE_VTABLE`；sdk/backend/live/bridge.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_bridge_json.c, sdk/tests/test_thunk_object_setter.c | sdk/backend/live/sv_layout.h:2982 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_HOST_FREE`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1518 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_HOST_OPERATOR_NEW`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2855 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_LUA_ENV_CTOR`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2805 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_LUA_ENV_VTABLE`；sdk/backend/live/sv_cores.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2806 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NESTED_ROOT_LOOKUP`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2680 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_LIST_EARLY`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2759 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_LIST_LATE`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2761 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_LIST_NORMAL`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2760 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_MAIN_CALLBACK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2769 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_MAIN_LISTENER_TABLE`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2767 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_UI_CALLBACK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2770 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_UI_LISTENER_TABLE`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2768 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PITCH_POINT_TRANSFORM`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1000 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PITCH_TO_FREQ`；无外部引用 | sdk/backend/live/sv_layout.h:674 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_POOL_ENTER`；sdk/backend/live/sv_thunk.c, sdk/tests/test_voice_arguments.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2945 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_POOL_GET`；sdk/backend/live/sv_thunk.c, sdk/tests/test_voice_arguments.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2938 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_POOL_INTERN`；sdk/backend/live/sv_thunk.c, sdk/tests/test_voice_arguments.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2953 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREFERENCES_BOOL`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1469 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREFERENCES_GET`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1468 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREFERENCES_INSTANCE_SLOT`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1467 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PRODUCT_REGISTRY_TIMER`；tools/verify_voice_registry_source.py | sdk/backend/live/sv_layout.h:2230 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PRODUCT_SESSION_DATE`；tools/verify_voice_registry_source.py | sdk/backend/live/sv_layout.h:2223 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PRODUCT_SESSION_RESTORE`；tools/verify_voice_registry_source.py | sdk/backend/live/sv_layout.h:2218 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIME_GRID_SNAP`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1453 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_UNDO_MANAGER_REDO`；sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1623 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_UNDO_MANAGER_UNDO`；sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1622 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VAR_ARRAY_VTABLE`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/test_attribute_input_tree.c | sdk/backend/live/sv_layout.h:3028 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_WRAPPER_VT`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/fx_input_tree.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2917 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostBlickKeyArray`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:2379 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostRttiLocator`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2797 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostScriptObserverVtable`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2852 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkBorrowedArray`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:3094；docs/AUTOMATION_VECTORS_REVALIDATION.md:11 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkClosure`；sdk/backend/live/sv_thunk.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c, tools/annotate_fx_setter_ida.py, tools/checkpoint_fx_contract_gap.py | sdk/backend/live/sv_layout.h:3129 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkContext`；sdk/backend/live/sv_thunk.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c, tools/annotate_fx_setter_ida.py, tools/checkpoint_fx_contract_gap.py | sdk/backend/live/sv_layout.h:3128 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkEntry`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/fx_input_tree.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_scale_setters.h, adapter/tests/test_fx_input_tree.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:3098 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkHandle`；sdk/backend/live/sv_thunk.c, sdk/tests/test_bridge_json.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c | sdk/backend/live/sv_layout.h:3121 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkRawWrapper`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/fx_input_tree.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:3107 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkVar`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/fx_input_tree.h, adapter/tests/probe_attribute_detached.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/probe_track_removal_native.c, adapter/tests/scale_coercion_input.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_memory.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c, tools/annotate_fx_setter_ida.py, tools/checkpoint_fx_contract_gap.py | sdk/backend/live/sv_layout.h:3082 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostAllocateFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2841 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostBindingUnwrapFn`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, tools/verify_inline_signature_static.py | sdk/backend/live/sv_layout.h:2937 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostBlickFromSecondsFn`；无外部引用 | sdk/backend/live/sv_layout.h:2468 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostClosureInvokeFn`；sdk/backend/live/sv_thunk.c, tools/annotate_fx_setter_ida.py, tools/checkpoint_fx_contract_gap.py | sdk/backend/live/sv_layout.h:3139；docs/C_ABI_REVALIDATION.md:81；docs/REVALIDATION.md:81 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostControlUndoCommitFn`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:984 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostControlUndoPrepareFn`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:983 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostDynamicCastFn`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_attribute_state.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, tools/verify_database_setters_static.py | sdk/backend/live/sv_layout.h:865 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostEnvFinishFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2843 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostEnvReleaseFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2844 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostIdentifierInternFn`；sdk/backend/live/sv_thunk.c, tools/annotate_voice_setters_live_ida.py | sdk/backend/live/sv_layout.h:2978；docs/C_ABI_REVALIDATION.md:379 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostIndexProviderFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:1071；docs/C_ABI_REVALIDATION.md:911 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostLuaEnvCtorFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2842 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostLuaSourceFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2845 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNestedRootLookupFn`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2681 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostParentQueryFn`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_note_numeric_setters.py | sdk/backend/live/sv_layout.h:1061 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPoolEntryFn`；sdk/backend/live/sv_thunk.c, tools/annotate_inline_signature_live_ida.py, tools/verify_inline_signature_static.py | sdk/backend/live/sv_layout.h:2952 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPoolGetFn`；sdk/backend/live/sv_thunk.c, tools/annotate_inline_signature_live_ida.py, tools/verify_inline_signature_static.py | sdk/backend/live/sv_layout.h:2944 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPreferencesBoolFn`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1476 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPreferencesGetFn`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1475 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostSecondsFromBlickFn`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2467 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostStringReleaseFn`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_voice.c | sdk/backend/live/sv_layout.h:1701 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostTimeGridSnapFn`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1454 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostUndoManagerStepFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:1656 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostUtf8StringCtorFn`；adapter/tests/probe_attribute_input.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, tools/verify_note_text_setters.py | sdk/backend/live/sv_layout.h:1700 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarArrayAccessFn`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:3045 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarBoolFn`；adapter/tests/probe_attribute_input.h | sdk/backend/live/sv_layout.h:3066 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarCleanupFn`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:1871 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarCopyFn`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:1872 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarDoubleFn`；adapter/tests/probe_attribute_input.h | sdk/backend/live/sv_layout.h:3065 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarStringFn`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:3067 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_blick_round_div`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c | sdk/include/sv_sdk.h:530 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_blick_to_quarter`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:529 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_blick_to_seconds`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:527 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_freq_to_pitch`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:525 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_init`；adapter/src/main.c, sdk/backend/live/sv_cores.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:231 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_is_ready`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:234 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_reset`；sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_voice.c | sdk/include/sv_mock.h:31 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_pitch_to_freq`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:524 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_quarter_to_blick`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:528 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_rpc_dispatch`；adapter/src/main.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c | sdk/include/sv_rpc_dispatcher.h:30 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_run_on_main_thread`；adapter/src/main.c, adapter/tests/probe_dispatch_completion.c, adapter/tests/probe_track_removal_native.c, adapter/tests/test_dispatch_completion.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/core/sv_rpc_singers.c, sdk/gen_mock_def.py, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c, sdk/tests/test_rpc_singers.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_reads.c, sdk/tests/verify_parity.py, tools/audit_sdk_surface.py, tools/probe_automation_overlay.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_object_factory.py, tools/probe_session_lifecycle.py, tools/probe_timeaxis_mutations.py, tools/revalidate_workspace.py, tools/ui_thread_call.py, tools/verify_playback_static.py, tools/verify_structured_boundary_evidence.py | sdk/include/sv_sdk.h:650；docs/C_ABI_REVALIDATION.md:617；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_seconds_to_blick`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:526 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_begin`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_fx_sdk_reads.py, tools/probe_note_numeric_setters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_session_lifecycle.py, tools/probe_timeaxis_mutations.py, tools/verify_fx_sdk_evidence.py, tools/verify_playback_read_implementation.py, tools/verify_playback_seek_implementation.py | sdk/include/sv_sdk.h:620 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_commit_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_notification_chain.py, tools/verify_fx_setters.py | sdk/include/sv_sdk.h:624 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_end`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_fx_sdk_reads.py, tools/probe_note_numeric_setters.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:622 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_env`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, tools/probe_note_numeric_setters.py, tools/probe_object_factory.py, tools/probe_session_lifecycle.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:627 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_eval`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_session_lifecycle.c, sdk/tests/verify_parity.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:638；docs/AUTOMATION_VECTORS_REVALIDATION.md:17；docs/C_ABI_REVALIDATION.md:633 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_finish`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_fx_sdk_reads.py, tools/probe_note_numeric_setters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py, tools/verify_fx_sdk_evidence.py, tools/verify_playback_read_implementation.py | sdk/include/sv_sdk.h:621 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_is_active`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:623 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_wire`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_fx_sdk_reads.py, tools/verify_fx_sdk_evidence.py | sdk/include/sv_sdk.h:629 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Time axis

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_PROJECT_FIELD_TIMEAXIS`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, tools/probe_scalar_boundaries.py | sdk/backend/live/sv_layout.h:2113 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TA_FIELD_METER_ARRAY`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_scalar_boundaries.py | sdk/backend/live/sv_layout.h:2452 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TA_FIELD_METER_COUNT`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:2453 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TA_FIELD_TEMPO_ARRAY`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, tools/probe_scalar_boundaries.py | sdk/backend/live/sv_layout.h:2450 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TA_FIELD_TEMPO_COUNT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:2451 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_TIMEAXIS`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_scalar_boundaries.py, tools/probe_timeaxis_reads.py | sdk/backend/live/sv_layout.h:1021 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIMEAXIS_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2443 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIMEAXIS_MUTATION_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:2449 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `Project.getTimeAxis`；tools/extract_navigation_reads_ida.py, tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.addMeasureMark`；sdk/backend/live/sv_live.c, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.addTempoMark`；sdk/backend/live/sv_live.c, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.clone`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getAllMeasureMarks`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getAllTempoMarks`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getBlickFromSeconds`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getMeasureAt`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getMeasureMarkAt`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getMeasureMarkAtBlick`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getSecondsFromBlick`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getTempoMarkAt`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.removeMeasureMark`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.removeTempoMark`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_PROJECT_GET_TIME_AXIS`；无外部引用 | sdk/backend/live/sv_layout.h:454 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIMEAXIS_ADD_METER`；tools/verify_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:748 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIMEAXIS_ADD_TEMPO`；无外部引用 | sdk/backend/live/sv_layout.h:738 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIMEAXIS_BLICK_FROM_SECONDS_NATIVE`；tools/verify_scalar_boundary_evidence.py | sdk/backend/live/sv_layout.h:2466 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIMEAXIS_REMOVE_METER`；tools/verify_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:749 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIMEAXIS_REMOVE_TEMPO`；无外部引用 | sdk/backend/live/sv_layout.h:739 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIMEAXIS_SECONDS_FROM_BLICK_NATIVE`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/verify_scalar_boundary_evidence.py | sdk/backend/live/sv_layout.h:2465 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostMeterMark`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:2500 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostTempoMark`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:2484 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_project_get_time_axis`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py, tools/probe_parent_navigation.py, tools/probe_scalar_boundaries.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:404 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_timeaxis_add_meter_mark`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, tools/probe_timeaxis_mutations.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:411 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_timeaxis_add_tempo_mark`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, tools/probe_timeaxis_mutations.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:407 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_timeaxis_get_meter`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, tools/probe_scalar_boundaries.py, tools/revalidate_sample_reads.py, tools/verify_automation_restoration.py | sdk/include/sv_sdk.h:410 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_timeaxis_get_meter_count`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:409 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_timeaxis_get_tempo`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, tools/probe_scalar_boundaries.py, tools/revalidate_sample_reads.py, tools/verify_automation_restoration.py | sdk/include/sv_sdk.h:406 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_timeaxis_get_tempo_count`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:405 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_timeaxis_remove_meter_mark`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_timeaxis_mutations.py, tools/verify_model_text_evidence.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:412；docs/C_ABI_REVALIDATION.md:943；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_timeaxis_remove_tempo_mark`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_timeaxis_mutations.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:408 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Track / references

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_EDITOR_FIELD_CURRENT_TRACK`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2503 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NGR_SIZE`；无外部引用 | sdk/backend/live/sv_layout.h:2903 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_FIELD_TRACK_ARRAY`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2129 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_FIELD_TRACK_COUNT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2133 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_editor_selection.c, tools/verify_database_setters_static.py | sdk/backend/live/sv_layout.h:1074 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_GROUP`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, tools/probe_object_factory.py | sdk/backend/live/sv_layout.h:836 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_PITCH_OFFSET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:854 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_TARGET_UUID`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c, tools/verify_track_creation_c.py | sdk/backend/live/sv_layout.h:844；docs/C_ABI_REVALIDATION.md:609 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_TIME_OFFSET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:853 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_GROUP_REF`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_reads.c, tools/probe_scalar_boundaries.py, tools/verify_database_setters_static.py | sdk/backend/live/sv_layout.h:872 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_TRACK`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_reads.c, tools/probe_model_text_reads.py, tools/probe_navigation_scalars.py, tools/probe_scalar_boundaries.py, tools/verify_database_setters_static.py, tools/verify_name_implementation.py | sdk/backend/live/sv_layout.h:874 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TBL_PROJECT_GET_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:1830 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TBL_TRACK_GET_GROUP_REFERENCE`；无外部引用 | sdk/backend/live/sv_layout.h:1835 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_editor_selection.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:1075 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_BOUNCED`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1092 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_INDEX`；sdk/tests/test_layout_semantics.c, tools/probe_navigation_scalars.py | sdk/backend/live/sv_layout.h:2107 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_MAIN_REF`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_voice.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_voice_reads.c, tools/probe_root_reads.py, tools/verify_voice_setters_static.py | sdk/backend/live/sv_layout.h:767 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_NAME`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_model_text_reads.py | sdk/backend/live/sv_layout.h:2103 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_REF_ARRAY`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_track_creation.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:758 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_REF_COUNT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_track_creation.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:763 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_UNFINISHED_EDITS`；adapter/tests/probe_note_selection_transient.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_note_numeric_setters.c, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:859 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `MainEditorView.getCurrentTrack`；tools/extract_root_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `MainEditorView.setCurrentTrack`；sdk/backend/live/sv_live.c, tools/annotate_editor_selection_ida.py, tools/verify_editor_selection.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.clone`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getDuration`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getEnd`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getIndexInParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getOnset`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getPitchOffset`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getTarget`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c, tools/extract_navigation_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.getTimeOffset`；adapter/tests/probe_note_resize_write.h, tools/extract_note_resize_reference_ida.py, tools/extract_scalar_boundaries_ida.py, tools/verify_note_move_boundaries_live.py, tools/verify_note_prepare_clear_live.py, tools/verify_note_resize_reference_live.py, tools/verify_note_resize_reference_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.isInstrumental`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.isMain`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.isMuted`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.setMuted`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.setPitchOffset`；sdk/backend/live/sv_scalar_setters.cpp | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.setTarget`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.setTimeOffset`；sdk/backend/live/sv_scalar_setters.cpp | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.setTimeRange`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.addTrack`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c, tools/annotate_track_creation_c_ida.py, tools/probe_object_factory.py, tools/probe_track_creation_cases.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getNumTracks`；sdk/tests/test_mock_bridge.c, tools/extract_navigation_reads_ida.py, tools/probe_bridge_handle_identity.py, tools/verify_bridge_handle_identity.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.getTrack`；tools/extract_navigation_reads_ida.py, tools/probe_fx_setters.py, tools/verify_fx_setters.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Project.removeTrack`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c, tools/annotate_track_removal_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.addGroupReference`；sdk/backend/live/sv_track.c, tools/annotate_object_creation_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.clone`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getDisplayColor`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getDisplayOrder`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getDuration`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getGroupReference`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c, tools/annotate_track_creation_c_ida.py, tools/extract_navigation_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getIndexInParent`；tools/extract_navigation_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getName`；tools/extract_model_text_reads_ida.py, tools/probe_bridge_handle_identity.py, tools/verify_bridge_handle_identity.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getNumGroups`；tools/extract_navigation_reads_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getParent`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.getScriptDataKeys`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.hasScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.isBounced`；tools/extract_model_scalars_ida.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.isMemoryManaged`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.removeGroupReference`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.setBounced`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/annotate_mixer_setters_live_ida.py, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.setDisplayColor`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.setName`；sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_track_creation.c, tools/extract_model_text_reads_ida.py, tools/extract_name_setters_ida.py, tools/verify_name_implementation.py, tools/verify_name_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `Track.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_EDITOR_GET_CURRENT_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:515 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EDITOR_SET_CURRENT_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:513 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NGR_CTOR`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2868 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREF_OVERLAPLESS_PLACEMENT`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1470 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREF_OVERLAPLESS_RESIZING`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1474 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_ADD_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:463 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_GET_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:455 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_REMOVE_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:484 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_SET_CURRENT_TRACK`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:502；docs/C_ABI_REVALIDATION.md:1241 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJ_REMOVE_TRACK_NATIVE`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:710 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_READER_NORMALIZE_TRACK`；tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2403 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_EFFECTIVE_END`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2902 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_INSERTION_SEARCH`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2892 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_RANGE_BEGIN`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2900 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_RANGE_DURATION`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2901 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_SORTED_INSERT`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2891 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_TIME_COMPARE`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2893 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_ADD_REF`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2884 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_COMMIT_REF_UNDO`；tools/audit_c_abi_ida.py, tools/verify_voice_setters.py, tools/verify_voice_setters_static.py | sdk/backend/live/sv_layout.h:773 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_GET_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:308 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_GET_NUM_GROUPS`；无外部引用 | sdk/backend/live/sv_layout.h:317 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_IS_BOUNCED`；无外部引用 | sdk/backend/live/sv_layout.h:318 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_PREPARE_REF_UNDO`；tools/audit_c_abi_ida.py, tools/verify_voice_setters.py, tools/verify_voice_setters_static.py | sdk/backend/live/sv_layout.h:772 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_SET_BOUNCED`；无外部引用 | sdk/backend/live/sv_layout.h:328 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_SET_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:316 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_SET_NAME_CORE`；sdk/tests/test_note_numeric_setters.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1773 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_editor_get_current_track`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:476 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_editor_set_current_track`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_editor_selection.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py | sdk/include/sv_sdk.h:472；docs/C_ABI_REVALIDATION.md:733；docs/REVALIDATION.md:429 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_get_pitch_offset`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_rpc_ref.c, tools/probe_model_scalars.py, tools/probe_object_factory.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:343 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_get_target`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_object_factory.py, tools/probe_parent_navigation.py | sdk/include/sv_sdk.h:338 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_get_time_offset`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_rpc_ref.c, tools/probe_editor_selection.py, tools/probe_model_scalars.py, tools/probe_object_factory.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:339 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_pitch_offset`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_native_offsets.c, sdk/tests/test_rpc_ref.c | sdk/include/sv_sdk.h:345 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_time_offset`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_native_offsets.c | sdk/include/sv_sdk.h:342 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_group_ref`；sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c | sdk/include/sv_mock.h:37 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_track`；sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c, sdk/tests/test_mock.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_voice.c | sdk/include/sv_mock.h:35 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_add_track`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/annotate_object_creation_ida.py, tools/annotate_track_creation_c_ida.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:435；docs/BRIDGE_JSON.md:82；docs/C_ABI_REVALIDATION.md:609 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_get_track`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_project_singers.h, sdk/core/sv_rpc_scalar.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_project_singers.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/check_re_free.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_parent_navigation.py, tools/probe_selected_points_controller.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:429 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_get_track_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_project_singers.h, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_project_singers.c, sdk/tests/test_rpc_project.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:422 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_remove_track`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:443；docs/BRIDGE_JSON.md:86；docs/C_ABI_REVALIDATION.md:579 | 缺口 | 唯一轨删除失败未闭环 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_add_main_group_ref`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c, sdk/tests/test_mock.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_track_creation.c, tools/probe_object_factory.py, tools/verify_model_text_evidence.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:297；docs/C_ABI_REVALIDATION.md:609；docs/C_ABI_REVALIDATION.md:629 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_create`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_track_creation.c, tools/probe_object_factory.py, tools/verify_model_text_evidence.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:355；docs/BRIDGE_JSON.md:82；docs/C_ABI_REVALIDATION.md:609 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_group_ref`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_project_singers.h, sdk/core/sv_rpc_scalar.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_project_singers.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_object_factory.py, tools/probe_parent_navigation.py, tools/probe_selected_points_controller.py | sdk/include/sv_sdk.h:642 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_index`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_rpc_track_add.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:364；docs/C_ABI_REVALIDATION.md:909 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_main_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_parent_navigation.py | sdk/include/sv_sdk.h:331 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_note_text_reads.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_model_text_reads.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:356 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_num_group_refs`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py | sdk/include/sv_sdk.h:641 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_num_groups`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_project_singers.h, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_project_singers.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:365 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_is_bounced`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py | sdk/include/sv_sdk.h:366 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_is_muted`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:369 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_is_solo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:371 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_bounced`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:368 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_muted`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:370 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:357 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_solo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:372 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Voice / database

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_APP_FIELD_NUM_USED_VOICES`；无外部引用 | sdk/backend/live/sv_layout.h:2148；docs/C_ABI_REVALIDATION.md:477 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_DATABASE`；adapter/tests/probe_track_removal_native.c, tools/verify_database_setters.py | sdk/backend/live/sv_layout.h:1727；docs/C_ABI_REVALIDATION.md:347；docs/SESSION_STATE.md:411 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_BREATHINESS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:806 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_CONSONANT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:809 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_GENDER`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:807 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_INHERITED`；adapter/tests/probe_track_removal_native.c, tools/verify_voice_state.py | sdk/backend/live/sv_layout.h:823；docs/C_ABI_REVALIDATION.md:509 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_LOUDNESS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:804 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_PRESET`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c, tools/verify_voice_state.py | sdk/backend/live/sv_layout.h:824；docs/C_ABI_REVALIDATION.md:509 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_SINGERS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:810 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_SPACING`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:811 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_TENSION`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:805 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_TONE_SHIFT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:808 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TAG_VOICE_DB_MANAGER`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2205 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `NoteGroupReference.getVoice`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.setVoice`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_DATABASE_MANAGER`；无外部引用 | sdk/backend/live/sv_layout.h:750 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_RESOLVE_DB_DESC`；sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1721 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_SET_DB_DESC`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1742 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_LOOKUP_DESC`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2171 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_LOOKUP_VERSION`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2167 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_MANAGER_GET`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2165 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_MANAGER_REFRESH`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2178 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_MANAGER_SLOT`；adapter/tests/probe_track_removal_native.c, tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2166 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_MERGED_RECORDS`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2187 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_REFRESH_NOTIFY`；tools/verify_voice_registry_source.py | sdk/backend/live/sv_layout.h:2186 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_SELECTED_REFS`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2157 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvVoiceArrayHeader`；adapter/tests/probe_track_removal_native.c, adapter/tests/test_voice_inventory_snapshot.c, tools/verify_voice_inventory.py | sdk/backend/live/sv_layout.h:2276 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvVoiceSharedPair`；adapter/tests/probe_track_removal_native.c, adapter/tests/test_voice_inventory_snapshot.c, tools/verify_voice_inventory.py | sdk/backend/live/sv_layout.h:2277 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvVoiceVersionKey`；adapter/tests/probe_track_removal_native.c, adapter/tests/test_voice_inventory_snapshot.c, tools/verify_voice_inventory.py | sdk/backend/live/sv_layout.h:2279 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvVoiceVersionVector`；adapter/tests/probe_track_removal_native.c, adapter/tests/test_voice_inventory_snapshot.c, tools/verify_voice_inventory.py | sdk/backend/live/sv_layout.h:2278 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostDatabaseSetterFn`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:1748；docs/C_ABI_REVALIDATION.md:347 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostResolveDatabaseFn`；sdk/backend/live/sv_voice.c | sdk/backend/live/sv_layout.h:1760 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_group_ref_get_database`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_project_singers.h, sdk/tests/test_database_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_project_singers.c, sdk/tests/test_voice_reads.c, tools/probe_voice_state.py, tools/verify_voice_state.py | sdk/include/sv_sdk.h:597；docs/C_ABI_REVALIDATION.md:521 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_get_voice`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_voice_reads.c, sdk/tests/verify_parity.py, tools/probe_voice_state.py, tools/verify_voice_state.py | sdk/include/sv_sdk.h:586；docs/C_ABI_REVALIDATION.md:521；docs/C_ABI_REVALIDATION.md:539 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_database`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_database_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_database_setters_static.py | sdk/include/sv_sdk.h:609；docs/BRIDGE_JSON.md:46 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_voice`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:587 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_voice_fields`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_rpc_voice.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:589；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_is_voice_valid`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:554；docs/BRIDGE_JSON.md:80；docs/REVALIDATION.md:672 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_singers_get_project_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_singers.c, sdk/tests/test_rpc_singers.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:552；docs/REVALIDATION.md:672；docs/SESSION_STATE.md:473 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_singers_scan_project`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_singers.c, sdk/tests/test_rpc_singers.c | sdk/include/sv_sdk.h:553；docs/REVALIDATION.md:671 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_database`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_database_contract.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_voice_reads.c, tools/probe_voice_state.py, tools/verify_voice_state.py | sdk/include/sv_sdk.h:610 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_voice`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_mock.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_voice_reads.c, sdk/tests/verify_parity.py, tools/probe_voice_state.py, tools/verify_voice_state.py | sdk/include/sv_sdk.h:590 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_database`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_database_contract.c, sdk/tests/test_note_numeric_setters.c | sdk/include/sv_sdk.h:611；docs/BRIDGE_JSON.md:46 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_voice`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:591 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_voice_fields`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:592；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
