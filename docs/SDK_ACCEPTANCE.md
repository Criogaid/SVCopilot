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
| Field / size / slot / constant | 348 |
| Generated closure catalogue | 373 |
| Private address | 182 |
| Private aggregate layout | 19 |
| Private function signature | 60 |
| Public C | 139 |

以下每项只保存消费者、证据来源、状态、具体缺口和完成条件。

## Automation

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_AUTO_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_automation_setters.py | sdk/backend/live/sv_layout.h:2404 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_DEFINITION_BYTES`；adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2362 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_DEFINITION_COUNT`；adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2363 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_DEFINITION_DEFAULT`；adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2364 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_BASE_COUNT`；adapter/tests/probe_automation_interpolation.h, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2370 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_BASE_TREE`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2365 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_INTERPOLATION`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2360 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_OVERLAY_COUNT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2384 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_OVERLAY_TREE`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2383 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_POINTS_BEGIN`；无外部引用 | sdk/backend/live/sv_layout.h:2485 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_POINTS_END`；无外部引用 | sdk/backend/live/sv_layout.h:2486 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_SELECTED_ORIGINAL_COUNT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2386 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2385 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_TYPE_ID`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2344 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_TYPE_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:2484 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_TYPE_SUFFIX`；tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2345 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_WORKING_COUNT`；adapter/tests/probe_automation_interpolation.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2396 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_FIELD_WORKING_TREE`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2395 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_BLICK`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2445 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_LEFT`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2441 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_NIL`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2444 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_PARENT`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2442 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_RIGHT`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2443 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_NODE_VALUE`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_pitch_control_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2446 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUTO_POINT_BYTES`；无外部引用 | sdk/backend/live/sv_layout.h:2487 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CURVE_FIELD_COUNT`；adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:947 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CURVE_FIELD_TREE`；adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:946 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_AUTOMATION`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_sdk_curve_evidence.py | sdk/backend/live/sv_layout.h:1066 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PITCH_CONTROL_CURVE`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, sdk/backend/live/bridge.c, sdk/tests/test_bridge_json.c | sdk/backend/live/sv_layout.h:921 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_DIVISION_AUTOMATIC`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1461 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `Automation.remove`；adapter/tests/probe_automation_clone_crud.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_bridge_json.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_note_numeric_setters.c, tools/extract_automation_setters_ida.py, tools/extract_structured_bindings_ida.py, tools/probe_sdk_product.py, tools/verify_automation_clone_crud_static.py | captures/thunk-tables.json；captures/revalidation-20261019/automation-remove/static/index.json；captures/revalidation-20261019/automation-remove/product-live/report.json | 限定通过 | 本轮范围已闭环：部署后C索引删除/history、bridge/legacy半开区间及0/3参拒绝 | 代表性产品删除和既有空／非空clone CRUD完成；不重复同机制矩阵 |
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
| `SV_VA_AUTO_ADD_NATIVE`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:751 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_CLEAR_NATIVE`；tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2468 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_CLONE`；无外部引用 | sdk/backend/live/sv_layout.h:451 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_COMMIT_SELECTED`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2417 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_DEFINITION_TABLE`；adapter/tests/probe_automation_interpolation.h | sdk/backend/live/sv_layout.h:2361 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET`；无外部引用 | sdk/backend/live/sv_layout.h:401；docs/AUTOMATION_INTERPOLATION_REVALIDATION.md:3 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET_INTERPOLATION`；无外部引用 | sdk/backend/live/sv_layout.h:431 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET_LINEAR`；无外部引用 | sdk/backend/live/sv_layout.h:413 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET_POINTS`；无外部引用 | sdk/backend/live/sv_layout.h:345；docs/AUTOMATION_RANGES_REVALIDATION.md:3 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_GET_TYPE`；无外部引用 | sdk/backend/live/sv_layout.h:452 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_REMOVE`；无外部引用 | sdk/backend/live/sv_layout.h:372；captures/revalidation-20261019/automation-remove/static/index.json；captures/revalidation-20261019/automation-remove/product-live/report.json | 限定通过 | 本轮要求无剩余：BODY字节、范围、attached/detached删除、释放和恢复已核 | 目录1～2参与C/bridge/legacy接线完成；异常／OOM不扩称通用保证 |
| `SV_VA_AUTO_SHIFT_SELECTED`；adapter/tests/probe_automation_transient.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2416 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_AUTO_STAGE_SELECTED`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py, tools/verify_automation_overlay.py | sdk/backend/live/sv_layout.h:2415 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PITCH_CURVE_GET_POINTS_TABLE`；adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:1043 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PITCH_CURVE_TRANSFORM`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1028 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIME_GRID_AUTOMATIC`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1468 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostAutomationTree`；adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_transient.h | sdk/backend/live/sv_layout.h:2432 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostAutomationAddFn`；tools/annotate_automation_setters_ida.py, tools/verify_automation_setters_static.py | sdk/backend/live/sv_layout.h:752 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostAutomationCommitFn`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:2435 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostAutomationShiftFn`；adapter/tests/probe_automation_transient.h | sdk/backend/live/sv_layout.h:2434 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostAutomationStageFn`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:2433 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostTimeGridAutomaticFn`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1469 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_automation_add_point`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_automation_contract.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c | sdk/include/sv_sdk.h:392 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_automation_get_point`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_contract.c, sdk/tests/test_automation_reads.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, tools/revalidate_sdk_curves.py, tools/verify_sdk_curve_evidence.py | sdk/include/sv_sdk.h:387；captures/revalidation-20261018/automation-clone-crud-v1/first-replay-v1/report.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json | 限定通过 | 空／非空源及detached克隆正常读取已闭环；其它历史域按原证据范围复用 | 本轮文件点集／类型与实际C结果一致；实现未改，无需重复正常读取 |
| `sv_automation_get_points_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_automation.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_contract.c, sdk/tests/test_automation_reads.c, sdk/tests/test_mock.c, tools/revalidate_sdk_curves.py, tools/verify_sdk_curve_evidence.py | sdk/include/sv_sdk.h:383；captures/revalidation-20261018/automation-clone-crud-v1/first-replay-v1/report.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json | 限定通过 | 空／非空源及detached克隆正常读取已闭环；其它历史域按原证据范围复用 | 本轮文件点集／类型与实际C结果一致；实现未改，无需重复正常读取 |
| `sv_automation_get_type`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_automation.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_reads.c, tools/revalidate_sdk_curves.py, tools/verify_sdk_curve_evidence.py | sdk/include/sv_sdk.h:379；captures/revalidation-20261018/automation-clone-crud-v1/first-replay-v1/report.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json；docs/AUTOMATION_RANGES_REVALIDATION.md:15；docs/SESSION_STATE.md:1177 | 限定通过 | 空／非空源及detached克隆正常读取已闭环；其它历史域按原证据范围复用 | 本轮文件点集／类型与实际C结果一致；实现未改，无需重复正常读取 |
| `sv_automation_remove_point`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_automation_contract.c, sdk/tests/test_note_numeric_setters.c | sdk/include/sv_sdk.h:396；captures/revalidation-20261019/automation-remove/product-live/report.json | 限定通过 | 新产品C单点删除、undo/redo/undo、隐式finish及完整恢复通过 | 本轮门禁改变完成实际C回归；其它旧边界按原有效证据复用 |
| `sv_mock_create_automation`；sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_contract.c, sdk/tests/test_mock.c | sdk/include/sv_mock.h:39 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_pitch_auto_mode`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, tools/probe_note_read_boundaries.py | sdk/include/sv_sdk.h:308 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_pitch_auto_mode`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c | sdk/include/sv_sdk.h:309 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## FX / mixer

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_DIAG_FX_SETTER_CLOSURE_TABLE`；adapter/tests/probe_fx_write.h, tools/checkpoint_fx_setters.py | sdk/backend/live/sv_layout.h:669 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_ACCESS_BYTES`；adapter/tests/probe_fx_write.h, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:1105 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_GAIN`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1126 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_MUTED`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1124 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_PAN`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1127 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_SOLO`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1125 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_MIXER_FIELD_UNDO_STATE`；adapter/tests/probe_fx_write.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/verify_mixer_setters_static.py | sdk/backend/live/sv_layout.h:1143；docs/C_ABI_REVALIDATION.md:306；docs/SESSION_STATE.md:421 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_MIXER`；adapter/tests/probe_fx_write.h, sdk/backend/live/sv_access.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_fx_reads.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:1047 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_MIXER`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_scalar_boundaries.py | sdk/backend/live/sv_layout.h:1118 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `TrackMixer.setFxParams`；sdk/backend/live/sv_fx.c, sdk/backend/live/sv_internal.h, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, tools/probe_fx_setters.py, tools/verify_fx_contract_gap.py, tools/verify_fx_setter_static.py, tools/verify_structured_binding_arity.py | captures/thunk-tables.json；captures/revalidation-20261019/fx-public/static/index.json；captures/revalidation-20261019/fx-public/live/report.json | 限定通过 | 完整公开C写入、stored端点/equal回写、官方/C读回、history/session与拒绝恢复已闭环；不扩称音频DSP证明 | 完整v2写入替代不兼容legacy；flat RPC无嵌套输入合同而明确拒绝 |
| `TrackMixer.setGainDecibel`；sdk/backend/live/sv_live.c, sdk/tests/test_note_numeric_setters.c, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setMuted`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setPan`；sdk/backend/live/sv_live.c, sdk/tests/test_note_numeric_setters.c, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackMixer.setSolo`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c, tools/extract_mixer_setters_ida.py, tools/verify_mixer_setters_static.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_MIXER_GET_FX_PARAMS`；无外部引用 | sdk/backend/live/sv_layout.h:588 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_GET_GAIN_DB`；无外部引用 | sdk/backend/live/sv_layout.h:531 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_GET_PAN`；无外部引用 | sdk/backend/live/sv_layout.h:543 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_SET_FX_PARAMS`；无外部引用 | sdk/backend/live/sv_layout.h:660；captures/revalidation-20261019/fx-public/static/index.json；captures/revalidation-20261019/fx-public/live/report.json | 限定通过 | 完整公开C写入、stored端点/equal回写、官方/C读回、history/session与拒绝恢复已闭环；不扩称音频DSP证明 | 完整v2写入替代不兼容legacy；flat RPC无嵌套输入合同而明确拒绝 |
| `SV_VA_MIXER_SET_GAIN_DB`；无外部引用 | sdk/backend/live/sv_layout.h:542 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MIXER_SET_PAN`；无外部引用 | sdk/backend/live/sv_layout.h:551 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_fx_params_init_defaults`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c | sdk/include/sv_sdk.h:497 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_get_fx_params`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:495；sdk/include/sv_sdk.h；captures/revalidation-20261019/fx-public/static/index.json；captures/revalidation-20261019/fx-public/live/report.json；docs/BRIDGE_JSON.md:64；docs/C_ABI_REVALIDATION.md:1118 | 旧合同不兼容；完整v2已接入 | 旧单EQ/缺失或合成字段无法无损表示宿主；保留mock兼容，live明确拒绝 | 使用完整v2 get/set；不虚构旧字段映射或改变旧结构ABI |
| `sv_mixer_get_fx_params_v2`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_fx.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_fx_reads.c, sdk/tests/test_mock.c, tools/probe_fx_sdk_reads.py, tools/verify_fx_sdk_evidence.py | sdk/include/sv_sdk.h:507；docs/BRIDGE_JSON.md:66；docs/C_ABI_REVALIDATION.md:786 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_get_gain_db`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:489 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_get_pan`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:492 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_set_fx_params`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py, tools/annotate_fx_setter_ida.py | sdk/include/sv_sdk.h:496；sdk/include/sv_sdk.h；captures/revalidation-20261019/fx-public/static/index.json；captures/revalidation-20261019/fx-public/live/report.json | 旧合同不兼容；完整v2已接入 | 旧单EQ/缺失或合成字段无法无损表示宿主；保留mock兼容，live明确拒绝 | 使用完整v2 get/set；不虚构旧字段映射或改变旧结构ABI |
| `sv_mixer_set_fx_params_v2`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_fx.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_fx_reads.c | sdk/include/sv_sdk.h:523；captures/revalidation-20261019/fx-public/static/index.json；captures/revalidation-20261019/fx-public/live/report.json；docs/BRIDGE_JSON.md:68；docs/C_ABI_REVALIDATION.md:23 | 限定通过 | 完整公开C写入、stored端点/equal回写、官方/C读回、history/session与拒绝恢复已闭环；不扩称音频DSP证明 | 完整v2写入替代不兼容legacy；flat RPC无嵌套输入合同而明确拒绝 |
| `sv_mixer_set_gain_db`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:491 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mixer_set_pan`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:493 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_mixer`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py, tools/probe_parent_navigation.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:374 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Group

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_EDITOR_FIELD_CURRENT_GROUP`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2564 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_ACCESS_BYTES`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:1103 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_CHILD_SNAPSHOTS`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_setters.h, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1189 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_CHILD_SNAPSHOT_ACTIVE`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_setters.h | sdk/backend/live/sv_layout.h:990 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_DEFERRED_CONTROL_CAPACITY`；无外部引用 | sdk/backend/live/sv_layout.h:1035 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_DEFERRED_CONTROL_COUNT`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1036 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_DEFERRED_CONTROL_DATA`；无外部引用 | sdk/backend/live/sv_layout.h:1034 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_NAME`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_model_text_reads.py | sdk/backend/live/sv_layout.h:2135 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_SCALE_ROOT`；adapter/tests/probe_track_removal_native.c, tools/checkpoint_group_scale.py | sdk/backend/live/sv_layout.h:2154 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_SCALE_TYPE`；adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, tools/checkpoint_group_scale.py | sdk/backend/live/sv_layout.h:2153 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_UNFINISHED_EDITS`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1173 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_UUID`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_track.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, tools/probe_model_text_reads.py | sdk/backend/live/sv_layout.h:2136 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_INIT_PADDING_FRAMES`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2778 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_NOTE_GROUP`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, tools/probe_model_text_reads.py, tools/probe_navigation_scalars.py, tools/probe_note_collection_reads.py, tools/verify_name_implementation.py | sdk/backend/live/sv_layout.h:913 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_TO_STRING_OFFSET`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:3091 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `SV_VA_BINDING_UNWRAP`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2985 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DB_ROAMING_FOLDER_SLOT`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2261 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EDITOR_FOCUS_GROUP`；无外部引用 | sdk/backend/live/sv_layout.h:529 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EDITOR_GET_CURRENT_GROUP`；无外部引用 | sdk/backend/live/sv_layout.h:528 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EDITOR_SET_CURRENT_GROUP`；无外部引用 | sdk/backend/live/sv_layout.h:526 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EMPTY_STRING_SINGLETON`；tools/probe_note_text_setters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:2191 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_GET_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:222 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_GET_SCALE`；无外部引用 | sdk/backend/live/sv_layout.h:306 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_SET_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:233 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_SET_SCALE`；无外部引用 | sdk/backend/live/sv_layout.h:264 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_GROUP_SET_SCALE_TABLE`；adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:281；docs/GROUP_SCALE_REVALIDATION.md:57 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_JUCE_STRING_CTOR`；无外部引用 | sdk/backend/live/sv_layout.h:1713 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_JUCE_STRING_FROM_UTF8`；adapter/tests/probe_attribute_input.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_strings.c | sdk/backend/live/sv_layout.h:1714 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_JUCE_STRING_RELEASE`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_voice.c, sdk/tests/test_fx_reads.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_voice_arguments.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:1715 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NG_SET_NAME_CORE`；sdk/tests/test_note_numeric_setters.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1809 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostNoteGroupAddFn`；tools/verify_note_collection_setters_static.py | sdk/backend/live/sv_layout.h:2119 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteGroupRemoveFn`；tools/verify_note_collection_setters_static.py | sdk/backend/live/sv_layout.h:718 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_editor_get_current_group`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:486 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_editor_set_current_group`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_editor_selection.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_selected_points_controller.py | sdk/include/sv_sdk.h:482；docs/C_ABI_REVALIDATION.md:756 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_group`；sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c | sdk/include/sv_mock.h:36 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_note_text_reads.c, sdk/tests/verify_parity.py, tools/probe_model_text_reads.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:312 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_uuid`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_note_text_reads.c, tools/probe_editor_selection.py, tools/probe_model_text_reads.py, tools/probe_object_factory.py, tools/verify_model_text_evidence.py | sdk/include/sv_sdk.h:278；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_set_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:313 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Note

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_EDITOR_FIELD_SELECTION`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1243 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_NOTE_ARRAY`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, tools/probe_note_read_boundaries.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1216 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_NOTE_COLLECTION`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_collection_evidence.py | sdk/backend/live/sv_layout.h:1205；docs/C_ABI_REVALIDATION.md:900 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_NOTE_COUNT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_note_read_boundaries.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1225 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c | sdk/backend/live/sv_layout.h:1100 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_ATTRIBUTES`；adapter/tests/probe_attribute_state.h | sdk/backend/live/sv_layout.h:2073 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_DETUNE`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_structured_boundaries.py | sdk/backend/live/sv_layout.h:2031 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_DURATION`；adapter/tests/probe_note_selection_transient.h, sdk/tests/test_layout_semantics.c, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1972 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_LANGUAGE`；adapter/tests/probe_attribute_state.h, sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_note_text_reads.py, tools/probe_structured_boundaries.py | sdk/backend/live/sv_layout.h:2056 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_LYRICS`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_note_text_reads.py | sdk/backend/live/sv_layout.h:1162 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_ONSET`；adapter/tests/probe_note_selection_transient.h, sdk/tests/test_layout_semantics.c, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:1971 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_PHONEMES`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_note_text_reads.py | sdk/backend/live/sv_layout.h:1163 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_PITCH`；adapter/tests/probe_note_selection_transient.h, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1945 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_PITCH_SNAPSHOT`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h, sdk/tests/test_layout_semantics.c, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/verify_note_read_boundaries.py | sdk/backend/live/sv_layout.h:1968 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_SNAPSHOT_DURATION`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, sdk/tests/test_layout_semantics.c, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:2025 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_SNAPSHOT_ONSET`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, sdk/tests/test_layout_semantics.c, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:2024 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_TIME_INTERFACE`；sdk/backend/live/sv_access.c, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1989 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h, sdk/tests/test_layout_semantics.c, tools/probe_note_numeric_setters.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:2023 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_FIELD_UNDO_STATE`；sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:2083 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_ADJACENT_MIN_BLICK`；adapter/tests/probe_note_resize_write.h | sdk/backend/live/sv_layout.h:1438 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_ADJACENT_LEFT`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1361 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_ADJACENT_RIGHT`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1362 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_COUNT`；adapter/tests/probe_selection_reads.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py | sdk/backend/live/sv_layout.h:1306 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_DATA`；adapter/tests/probe_selection_reads.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py | sdk/backend/live/sv_layout.h:1305 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_ORIGINALS`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1358 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_FIELD_ORIGINAL_COUNT`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1359 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SELECTION_ORIGINAL_BYTES`；adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1360 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_SIZE`；无外部引用 | sdk/backend/live/sv_layout.h:1075 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_TIME_SLOT_DURATION`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1992 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_TIME_SLOT_END`；无外部引用 | sdk/backend/live/sv_layout.h:1998 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTE_TIME_SLOT_ONSET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1991 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_SELECTION_FIELD_NOTES`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py | sdk/backend/live/sv_layout.h:1304 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_SELECTION_FIELD_POINT_SETS`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1291 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_SELECTION_FIELD_REF_HANDLE`；adapter/tests/probe_selection_reads.h, tools/probe_note_selection_counters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1277 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_SELECTION_FIELD_SET_COUNT`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1292 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_NOTE`；adapter/tests/probe_attribute_state.h, adapter/tests/probe_note_selection_transient.h, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, tools/probe_note_collection_reads.py, tools/probe_note_read_boundaries.py, tools/probe_note_text_reads.py | sdk/backend/live/sv_layout.h:912 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_TRACK_SELECTION`；tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_note_text_setters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1244 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VT_TRACK_SELECTION`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1256 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `SV_VA_NG_ADD_NOTE_NATIVE`；tools/audit_c_abi_ida.py, tools/verify_note_collection_implementation.py | sdk/backend/live/sv_layout.h:2118 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NG_REMOVE_NOTE_NATIVE`；tools/audit_c_abi_ida.py, tools/verify_note_collection_implementation.py | sdk/backend/live/sv_layout.h:717 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_COLLECTION_GET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_collection_evidence.py | sdk/backend/live/sv_layout.h:1204；docs/C_ABI_REVALIDATION.md:900 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_CTOR`；tools/audit_c_abi_ida.py, tools/verify_note_collection_implementation.py | sdk/backend/live/sv_layout.h:2100 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_ATTRIBUTES`；无外部引用 | sdk/backend/live/sv_layout.h:133 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_DURATION`；无外部引用 | sdk/backend/live/sv_layout.h:69 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_LYRICS`；无外部引用 | sdk/backend/live/sv_layout.h:76 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_ONSET`；无外部引用 | sdk/backend/live/sv_layout.h:59 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_PHONEMES`；无外部引用 | sdk/backend/live/sv_layout.h:90 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_GET_PITCH`；无外部引用 | sdk/backend/live/sv_layout.h:44；docs/C_ABI_REVALIDATION.md:1254 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_MARK_DIRTY`；tools/audit_c_abi_ida.py, tools/verify_voice_setters_static.py | sdk/backend/live/sv_layout.h:1610 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_PITCH_NATIVE`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_read_boundaries.py | sdk/backend/live/sv_layout.h:1969 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SELECTION_COMMIT`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1323 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SELECTION_MOVE`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1373 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SELECTION_PREPARE`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:1322 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SELECTION_RESIZE`；adapter/tests/probe_note_resize_write.h | sdk/backend/live/sv_layout.h:1433 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_ATTRIBUTES`；无外部引用 | sdk/backend/live/sv_layout.h:220 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_DURATION`；无外部引用 | sdk/backend/live/sv_layout.h:75 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_LYRICS`；无外部引用 | sdk/backend/live/sv_layout.h:89 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_ONSET`；无外部引用 | sdk/backend/live/sv_layout.h:67 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_PHONEMES`；无外部引用 | sdk/backend/live/sv_layout.h:97 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_SET_PITCH`；无外部引用 | sdk/backend/live/sv_layout.h:54 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_TIME_DURATION`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:2001 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_TIME_END`；无外部引用 | sdk/backend/live/sv_layout.h:1999 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_TIME_ONSET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:2000 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_TIME_VTABLE`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_note_time_snapshots.py, tools/verify_note_time_evidence.py | sdk/backend/live/sv_layout.h:1990 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_UNDO_COMMIT`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1620 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTE_UNDO_PREPARE`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1614 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_SELECTION_COMMIT_POINTS`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1524 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_SELECTION_HAS_UNFINISHED`；tools/probe_note_selection_counters.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1268 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_SELECTION_SELECT_POINTS`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1543 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_SELECTION_STAGE_POINTS`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1523 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostNoteAttributes`；adapter/tests/probe_attribute_state.h | sdk/backend/live/sv_layout.h:2081；docs/NOTE_ATTRIBUTES_REVALIDATION.md:59 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNotePhoneme`；adapter/tests/probe_attribute_state.h | sdk/backend/live/sv_layout.h:2082；docs/NOTE_ATTRIBUTES_REVALIDATION.md:59 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostNoteCollectionAtFn`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1206；docs/C_ABI_REVALIDATION.md:900 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteCtorFn`；tools/verify_note_collection_setters_static.py | sdk/backend/live/sv_layout.h:2101 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNotePitchFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:1970 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteSelectionCommitFn`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1341 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteSelectionMoveFn`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1399 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteSelectionPrepareFn`；adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h | sdk/backend/live/sv_layout.h:1340 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteSelectionResizeFn`；adapter/tests/probe_note_resize_write.h | sdk/backend/live/sv_layout.h:1443 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteTimeFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:2026 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteUndoCommitFn`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:1629 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNoteUndoPrepareFn`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:1628；docs/SESSION_STATE.md:153 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_mock_create_note`；sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c | sdk/include/sv_mock.h:38 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_create`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/annotate_note_collection_implementation_ida.py, tools/annotate_note_collection_setters_ida.py | sdk/include/sv_sdk.h:257；docs/NOTE_ATTRIBUTES_REVALIDATION.md:158；docs/PITCH_CONTROL_REVALIDATION.md:72 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_detune`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock_note_contract.c, tools/probe_note_read_boundaries.py, tools/probe_structured_boundaries.py, tools/probe_track_removal.py, tools/verify_structured_boundary_evidence.py | sdk/include/sv_sdk.h:268；docs/REVALIDATION.md:670；docs/SESSION_STATE.md:1117 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_duration`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:301 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_language_override`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_text_reads.c, tools/probe_structured_boundaries.py, tools/probe_track_removal.py, tools/verify_structured_boundary_evidence.py | sdk/include/sv_sdk.h:277；docs/REVALIDATION.md:670；docs/SESSION_STATE.md:1117 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_lyrics`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_text_reads.c, sdk/tests/verify_parity.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:303 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_onset`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_note_time_snapshots.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:299 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_phonemes`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_text_reads.c, sdk/tests/verify_parity.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:305 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_get_pitch`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:260 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_add_note`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py, tools/annotate_note_collection_implementation_ida.py | sdk/include/sv_sdk.h:330 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_note`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_note_collection_reads.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_track_removal.py | sdk/include/sv_sdk.h:321；docs/C_ABI_REVALIDATION.md:898 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_note_direct`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/verify_parity.py, tools/probe_note_collection_reads.py | sdk/include/sv_sdk.h:679 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_num_notes`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py, tools/probe_note_numeric_setters.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:314 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_get_num_notes_direct`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py | sdk/include/sv_sdk.h:678 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_group_remove_note`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:331 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_is_detached`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock_note_contract.c, tools/probe_note_read_boundaries.py | sdk/include/sv_sdk.h:307 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_duration`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:302 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_duration_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py | sdk/include/sv_sdk.h:285 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_lyrics`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:304 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_lyrics_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py, tools/verify_note_text_setters.py | sdk/include/sv_sdk.h:291；docs/SESSION_STATE.md:729 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_onset`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:300 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_onset_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py | sdk/include/sv_sdk.h:284 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_phonemes`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:306 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_phonemes_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py, tools/verify_note_text_setters.py | sdk/include/sv_sdk.h:292；docs/SESSION_STATE.md:729 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_pitch`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:267 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_pitch_direct`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:680 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_note_set_pitch_in_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_model_text_evidence.py | sdk/include/sv_sdk.h:283 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Pitch control / computed pitch

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_COMPUTED_ARRAY_FIELD_COUNT`；adapter/tests/probe_computed_pitch.h | sdk/backend/live/sv_layout.h:1876；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json | 静态通过；限定只读实机 | 全样例缓存A8=2/AC=0，当前manager无注册条目；不证明计算完成、公共触发接口、installed/activated或每次state2的原因 | 仅定位当前官方空数组分支，诊断不调用计算/状态setter；真实音高数据另验收 |
| `SV_COMPUTED_ARRAY_FIELD_DATA`；adapter/tests/probe_computed_pitch.h | sdk/backend/live/sv_layout.h:1875；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json | 静态通过；限定只读实机 | 全样例缓存A8=2/AC=0，当前manager无注册条目；不证明计算完成、公共触发接口、installed/activated或每次state2的原因 | 仅定位当前官方空数组分支，诊断不调用计算/状态setter；真实音高数据另验收 |
| `SV_COMPUTED_PHRASE_FIELD_PREREQUISITE`；adapter/tests/probe_computed_pitch.h | sdk/backend/live/sv_layout.h:1888；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json | 静态通过；限定只读实机 | 全样例缓存A8=2/AC=0，当前manager无注册条目；不证明计算完成、公共触发接口、installed/activated或每次state2的原因 | 仅定位当前官方空数组分支，诊断不调用计算/状态setter；真实音高数据另验收 |
| `SV_COMPUTED_PHRASE_FIELD_STATE`；adapter/tests/probe_computed_pitch.h | sdk/backend/live/sv_layout.h:1879；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json | 静态通过；限定只读实机 | 全样例缓存A8=2/AC=0，当前manager无注册条目；不证明计算完成、公共触发接口、installed/activated或每次state2的原因 | 仅定位当前官方空数组分支，诊断不调用计算/状态setter；真实音高数据另验收 |
| `SV_COMPUTED_REF_FIELD_PHRASES`；adapter/tests/probe_computed_pitch.h | sdk/backend/live/sv_layout.h:1877；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json | 静态通过；限定只读实机 | 全样例缓存A8=2/AC=0，当前manager无注册条目；不证明计算完成、公共触发接口、installed/activated或每次state2的原因 | 仅定位当前官方空数组分支，诊断不调用计算/状态setter；真实音高数据另验收 |
| `SV_COMPUTED_REF_FIELD_PHRASE_COUNT`；adapter/tests/probe_computed_pitch.h | sdk/backend/live/sv_layout.h:1878；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json | 静态通过；限定只读实机 | 全样例缓存A8=2/AC=0，当前manager无注册条目；不证明计算完成、公共触发接口、installed/activated或每次state2的原因 | 仅定位当前官方空数组分支，诊断不调用计算/状态setter；真实音高数据另验收 |
| `SV_DOC_FIELD_COMPUTED_PITCH_CACHE`；adapter/tests/probe_computed_pitch.h | sdk/backend/live/sv_layout.h:1874；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json | 静态通过；限定只读实机 | 全样例缓存A8=2/AC=0，当前manager无注册条目；不证明计算完成、公共触发接口、installed/activated或每次state2的原因 | 仅定位当前官方空数组分支，诊断不调用计算/状态setter；真实音高数据另验收 |
| `SV_GROUP_FIELD_PITCH_CONTROL_CAPACITY`；adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:935 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_PITCH_CONTROL_COUNT`；adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h | sdk/backend/live/sv_layout.h:936 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_GROUP_FIELD_PITCH_CONTROL_DATA`；adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h | sdk/backend/live/sv_layout.h:934 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_ID`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_setters.h | sdk/backend/live/sv_layout.h:985 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_PITCH`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:945 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_POSITION`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:944 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_TRANSIENT`；adapter/tests/probe_pitch_control_mutations.h | sdk/backend/live/sv_layout.h:984 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_FIELD_UNDO_CLONE`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:986 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_NESTED_OFFSET`；adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h | sdk/backend/live/sv_layout.h:937 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PITCH_CONTROL_TRANSFORM_SLOT_OFFSET`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1029 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PITCH_CONTROL_POINT`；adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, sdk/backend/live/bridge.c, sdk/tests/test_bridge_json.c | sdk/backend/live/sv_layout.h:920 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TBL_SV_GET_COMPUTED_PITCH`；无外部引用 | sdk/backend/live/sv_layout.h:1863 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `SV.getComputedPitchForGroup`；sdk/backend/live/sv_live.c, sdk/tests/test_computed_pitch.c | captures/thunk-tables.json；captures/revalidation-20261019/computed-pitch/static/index.json；captures/revalidation-20261019/computed-pitch/live-v3/report.json；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json | 已实现；静态/离线及未就绪实机通过 | 当前全部Ref缓存存在，前置A8=2/采样AC=0；持锁manager无注册条目，当前无法解析声库描述符；真实DOUBLE/VOID仍阻塞，不等于installed/activated结论 | 取得宿主已完成计算的参考，验证真实C样本值/坐标/容量与owner释放，保留完整恢复 |
| `TrackInnerSelectionState.clearPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.getSelectedPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.hasSelectedPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.selectPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TrackInnerSelectionState.unselectPitchControls`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostPitchControlTransformFn`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1030 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_acoustics_sample_f0`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:547；captures/revalidation-20261019/computed-pitch/static/index.json；captures/revalidation-20261019/computed-pitch/live-v3/report.json；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json；docs/PITCH_CONTROL_REVALIDATION.md:29；docs/PROGRESS.md:87 | 已实现；静态/离线及未就绪实机通过 | 当前全部Ref缓存存在，前置A8=2/采样AC=0；持锁manager无注册条目，当前无法解析声库描述符；真实DOUBLE/VOID仍阻塞，不等于installed/activated结论 | 取得宿主已完成计算的参考，验证真实C样本值/坐标/容量与owner释放，保留完整恢复 |

## Playback

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_DOC_FIELD_PLAYBACK`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:1227 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:2577 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_INIT_ALIGNMENT_FRAMES`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2779 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_ALLOCATION_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2762 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_FIELD_CHANNELS`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2770 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_FIELD_RATIO`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2769 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_FIELD_SOURCE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2763 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_SLOT_DESTROY`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2777 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2776 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_CONTROL_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2682 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_AUDIO_WRAPPER`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2686 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_HEAD_OVERRIDE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2589 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_LOOP_ENABLED`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2683 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_LOOP_START`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2685 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_OUTPUT_BLOCK_SIZE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2687 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_OUTPUT_CHANNELS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2689 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_OUTPUT_RATE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2688 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_OVERRIDE_HEAD`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2595 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_PAUSED_HEAD`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2596 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2684 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_SAMPLE_INTERFACE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2598 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_START_HEAD`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2594 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_STATUS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:2576 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_FIELD_STREAM`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2597 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_HEAD_ACCESS_BYTES`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2588 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_INIT_CONTEXT_FIELD_SOURCE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2729 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_POSITION_RESET_FIELD_POSITION`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2651 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SAMPLE_FIELD_POSITION`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2628 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SAMPLE_FIELD_SOURCE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2627 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SAMPLE_SLOT_GET_POSITION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2615 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SAMPLE_SLOT_SET_POSITION`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2629 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SOURCE_RESET_FIELD_INIT_RATE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2775 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_SOURCE_RESET_FIELD_POSITION`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2650 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STATE_LOOPING`；sdk/backend/live/sv_live.c | sdk/backend/live/sv_layout.h:2579 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STATE_NATIVE_PAUSED`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_read_implementation.py | sdk/backend/live/sv_layout.h:2599 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STATE_PLAYING`；sdk/backend/live/sv_live.c | sdk/backend/live/sv_layout.h:2578 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_read_implementation.py | sdk/backend/live/sv_layout.h:2601 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_BLOCK_SIZE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2641 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_CONTROL_MODE`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2714 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_INIT_CONTEXT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2728 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_POSITION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2642 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_POSITION_RESET`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2644 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2600 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2643 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_PREPARE_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2712 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SEEK_ACCESS_BYTES`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2662 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SLOT_PREPARE_CONTROL`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2746 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SLOT_RESUME_CONTROL`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2748 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SLOT_SET_POSITION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2630 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_SLOT_STOP_CONTROL`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2747 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PLAYBACK_STREAM_STOP_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2713 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PLAYBACK`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:1067 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_DISPLAY_FIELD_PLAYBACK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2846 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2761 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_GET_PLAYHEAD`；无外部引用 | sdk/backend/live/sv_layout.h:699 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_GET_STATUS`；无外部引用 | sdk/backend/live/sv_layout.h:698 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_HEAD_NATIVE`；sdk/backend/live/sv_live.c, sdk/tests/test_playback_reads.c, tools/audit_c_abi_ida.py, tools/verify_playback_read_implementation.py, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:1586 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_PAUSE`；无外部引用 | sdk/backend/live/sv_layout.h:672 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_PAUSE_NATIVE`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1598 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_PLAY`；adapter/src/main.c, sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:671 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_PLAY_NATIVE`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/audit_c_abi_ida.py, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:1565 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_SAMPLE_AUDIO_INIT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2726 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_SAMPLE_GET_POSITION`；sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c | sdk/backend/live/sv_layout.h:2616 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_SAMPLE_SET_POSITION`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2658 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_SEEK`；无外部引用 | sdk/backend/live/sv_layout.h:697 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_AUDIO_INIT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2727 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_PREPARE_CONTROL`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2709 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_RESUME_CONTROL`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2711 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_SET_POSITION`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2659 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PLAYBACK_STREAM_STOP_CONTROL`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c | sdk/backend/live/sv_layout.h:2710 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostPlaybackAudioCtorFn`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2780 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackAudioInitFn`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2782 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackAudioRatioFn`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2781 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackHeadFn`；sdk/backend/live/sv_live.c, tools/verify_playback_read_implementation.py | sdk/backend/live/sv_layout.h:1587 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackPauseFn`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:1601 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPlaybackPlayFn`；sdk/backend/live/sv_scalar_setters.cpp, tools/annotate_playback_ida.py, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:1568 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_get_playback_control`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:245 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_playback_tick`；sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c | sdk/include/sv_mock.h:45 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_get_playhead`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_playback_reads.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:527 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_get_status`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_playback_reads.c, sdk/tests/verify_parity.py, tools/verify_playback_static.py | sdk/include/sv_sdk.h:526 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_pause`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_live_rpc.py, sdk/tests/test_mock.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_client.py, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:529 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_play`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_live_rpc.py, sdk/tests/test_mock.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_client.py, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:528 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_playback_seek`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_live_rpc.py, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_rpc_client.py, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:534 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Project / editor

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_AUDIO_LAYOUT_PROJECT_CHANNELS`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2698 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X2_A`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2699 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X2_B`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2700 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X4`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2701 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_PROJECT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:1226 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_EDITOR_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/tests/test_editor_selection.c, tools/verify_root_reads.py | sdk/backend/live/sv_layout.h:2565 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_EDITOR_FIELD_TIME_GRID`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1455 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_FIELD_DOCUMENT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_fx_reads.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, tools/probe_note_numeric_setters.py, tools/probe_note_text_setters.py, tools/probe_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:1934 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c | sdk/backend/live/sv_layout.h:1104 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_FIELD_FILE_NAME`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2190 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_FIELD_UNDO_MANAGER`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, tools/probe_note_numeric_setters.py, tools/probe_note_text_setters.py, tools/probe_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:1651 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_SLOT_NEW_UNDO_RECORD`；sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c | sdk/backend/live/sv_layout.h:1076 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_DOCUMENT_ROOT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2738 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_MAIN_EDITOR`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, tools/verify_root_reads.py | sdk/backend/live/sv_layout.h:1053 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PROJECT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_track.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, tools/probe_navigation_scalars.py, tools/probe_root_reads.py, tools/probe_scalar_boundaries.py, tools/probe_timeaxis_reads.py, tools/verify_scalar_boundary_evidence.py | sdk/backend/live/sv_layout.h:906 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TBL_SV_GET_PROJECT`；无外部引用 | sdk/backend/live/sv_layout.h:1856 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VT_TIME_GRID_EDITOR`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1460 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_WIN_FIELD_MAIN_EDITOR`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:1228 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `SV_VA_GET_ACTIVE_WINDOW`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1229 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_HOST_OPEN_PROJECT_PATH`；sdk/backend/live/sv_live.c, tools/probe_project_open_json.py | sdk/backend/live/sv_layout.h:1702 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_MAIN_EDITOR_SET_TG`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1690；docs/C_ABI_REVALIDATION.md:1265 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_DURATION_NATIVE`；sdk/backend/live/sv_access.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2166 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_GET_DURATION`；无外部引用 | sdk/backend/live/sv_layout.h:455 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_GET_FILE_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:454 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_NEW_UNDO_NATIVE`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1641 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_NEW_UNDO_RECORD`；无外部引用 | sdk/backend/live/sv_layout.h:497 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostActiveWindowFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:1551 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostProjectDurationFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:2173 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostProjectOpenFn`；sdk/backend/live/sv_live.c, tools/verify_inline_signature_static.py | sdk/backend/live/sv_layout.h:1712 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostProjectUndoBoundaryFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:1682 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_get_current_project`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_project.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_automation_overlay.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_project_chain.py, tools/probe_root_reads.py, tools/probe_timeaxis_mutations.py, tools/verify_playback_seek_implementation.py | sdk/include/sv_sdk.h:243；docs/NOTE_ATTRIBUTES_REVALIDATION.md:166 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_get_main_editor`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_root_reads.py, tools/probe_selected_points_controller.py | sdk/include/sv_sdk.h:244 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_project`；sdk/backend/mock/sv_mock.c | sdk/include/sv_mock.h:34 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_open_project`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_rpc_project.c, tools/probe_project_open_json.py | sdk/include/sv_sdk.h:468 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_get_duration`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/verify_parity.py, tools/probe_notification_chain.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:427 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_get_file_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_rpc_project.c, sdk/tests/verify_parity.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:424 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_new_undo_record`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_automation_overlay.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/verify_playback_read_implementation.py, tools/verify_playback_seek_implementation.py | sdk/include/sv_sdk.h:460 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_redo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_automation_overlay.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:462 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_undo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_mock_note_contract.c, sdk/tests/verify_parity.py, tools/probe_automation_overlay.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:461 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_document`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_session_lifecycle.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py | sdk/include/sv_sdk.h:663 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Shared boundary / lifecycle

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_APP_FIELD_CATALOGUE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2324 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_APP_FIELD_PRODUCTS`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2323 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_APP_FIELD_REGISTRY_PHASE`；adapter/tests/probe_track_removal_native.c, tools/verify_voice_registry_publish.py | sdk/backend/live/sv_layout.h:2298 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_APP_FIELD_TIMER_GATE`；adapter/tests/probe_track_removal_native.c, tools/verify_voice_registry_publish.py | sdk/backend/live/sv_layout.h:2299 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ARRAY_ACCESS_BYTES`；adapter/tests/attribute_input_tree.h, adapter/tests/probe_pitch_control_reads.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_internal.h | sdk/backend/live/sv_layout.h:3064 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ARRAY_FIELD_COUNT`；adapter/tests/attribute_input_tree.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_rpc_legacy.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:3049 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ARRAY_FIELD_ELEMENTS`；adapter/tests/attribute_input_tree.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_rpc_legacy.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:3048 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_FOUR_CHANNELS`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2705 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_ONE_CHANNEL`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2702 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_TWO_CHANNELS_A`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2703 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_AUDIO_LAYOUT_TWO_CHANNELS_B`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2704 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_ACCESS_BYTES`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2312 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_DOWNLOAD`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2310 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_FALLBACK`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2308 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_KEY`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2304 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_NAME`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2302 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_PATH`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2306 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_PREFERRED`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2307 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_PRODUCT_ID`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2305 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_TRIALABLE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2309 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_VENDOR`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2303 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_ENTRY_FIELD_VERSIONS`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2311 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_FIELDS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:1777 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_MANAGER_FIELD_ENTRIES`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2300 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_MANAGER_FIELD_LOCK`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2301 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_COMMON_BYTES`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2320 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_DNNI_A`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2321 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_DNNI_B`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2322 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_INITIALIZED`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2318 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_LOAD_FAILED`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2319 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_NAME`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2316 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_PATH`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2315 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DB_VERSION_FIELD_VERSION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2317 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DIAG_PTR_CEILING`；sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:43 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DIAG_PTR_FLOOR`；sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:42 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_AUDIO_LAYOUT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2739 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_LAST_SEEK_BLICK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2837 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_SAVED_TRANSACTION_STAMP`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1681 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_FIELD_UNDO_STORAGE`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1669 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_NODE_VALUE_OFF`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2861 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_DOC_TREE_FIELD_NODE`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2862 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_FIELD_OBSERVER`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c, tools/probe_note_time_snapshots.py | sdk/backend/live/sv_layout.h:2868 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_FIELD_SV_WRAPPER`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:1935 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_SLOT_FINISH`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2890 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_SLOT_RELEASE`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2891 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_ENV_SLOT_RUN_SOURCE`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2883 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_CODE_BEGIN`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:32 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_CODE_LIMIT`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:33 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_IMAGE_BASE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:30 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_STACK_HIGH_BEGIN`；adapter/src/main.c | sdk/backend/live/sv_layout.h:39 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_STACK_HIGH_LIMIT`；adapter/src/main.c | sdk/backend/live/sv_layout.h:40 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_STACK_LOW_BEGIN`；adapter/src/main.c | sdk/backend/live/sv_layout.h:37 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_STACK_LOW_LIMIT`；adapter/src/main.c | sdk/backend/live/sv_layout.h:38 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_TABLE_BEGIN`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:34 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_HOST_TABLE_LIMIT`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:35 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_IAT_POOL_LOCK`；sdk/backend/live/sv_thunk.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_voice_arguments.c, tools/probe_note_collection_reads.py | sdk/backend/live/sv_layout.h:3019 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_IAT_POOL_UNLOCK`；sdk/backend/live/sv_thunk.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_voice_arguments.c, tools/probe_note_collection_reads.py | sdk/backend/live/sv_layout.h:3020 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_INDEX_PROVIDER_SLOT_INDEX`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/verify_navigation_scalars.py | sdk/backend/live/sv_layout.h:1097 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_LUA_ENV_SIZE`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c | sdk/backend/live/sv_layout.h:2867 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NESTED_FIELD_INDEX_PROVIDER`；adapter/tests/probe_attribute_detached.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_track_creation.c, tools/probe_navigation_scalars.py, tools/probe_object_factory.py | sdk/backend/live/sv_layout.h:2045 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NESTED_SLOT_GET_PARENT`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:1087 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTIFY_LISTENER_SLOT_CALLBACK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2822 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NOTIFY_UI_FIELD_TIME_DISPLAY`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2845 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_OBSERVER_STORAGE_WORDS`；无外部引用 | sdk/backend/live/sv_layout.h:2900 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_OBSERVER_VTABLE_SLOTS`；sdk/tests/test_session_lifecycle.c, tools/verify_session_abi_evidence.py | sdk/backend/live/sv_layout.h:2899 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POINT_SET_FIELD_KEYS`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1510 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POINT_SET_FIELD_KEY_COUNT`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1511 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POINT_SET_FIELD_SUFFIX`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1509 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POINT_SET_FIELD_TYPE`；adapter/tests/probe_selection_reads.h, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1508 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_POOL_FIELD_LOCK`；sdk/backend/live/sv_thunk.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:3030 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PRODUCT_FIELD_STATE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2326 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PRODUCT_FIELD_TRIAL_EXPIRED`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2327 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PRODUCT_RECORD_BYTES`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2325 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TAG_DB_VERSION_LEGACY`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2314 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TAG_DB_VERSION_NATIVE`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2313 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TAG_PRODUCT_REGISTRY`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2262 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TA_FIELD_START_SECONDS`；tools/probe_scalar_boundaries.py, tools/verify_scalar_boundary_evidence.py | sdk/backend/live/sv_layout.h:2517 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_JEFUHNTJ`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_scale_setters.h, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2978 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_MIDUYS`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_scale_setters.h, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2979 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_NESTED_OBJECT`；adapter/tests/probe_attribute_state.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_bridge_json.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_reads.c, tools/probe_model_text_reads.py, tools/probe_navigation_scalars.py, tools/probe_note_collection_reads.py, tools/probe_note_read_boundaries.py, tools/probe_note_selection_counters.py, tools/probe_note_text_reads.py, tools/probe_root_reads.py, tools/probe_scalar_boundaries.py, tools/probe_selected_points_controller.py, tools/probe_timeaxis_reads.py, tools/verify_playback_static.py | sdk/backend/live/sv_layout.h:895 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_PARENT_OBJECT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, tools/probe_navigation_scalars.py | sdk/backend/live/sv_layout.h:900 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_VAR_ARRAY`；无外部引用 | sdk/backend/live/sv_layout.h:3089 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_ENTRY_FIELD_TAG`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3059 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_ENTRY_FIELD_VALUE`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3060 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_ENTRY_VALUE_INDEX`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3061 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_HANDLE_FIELD_CELL`；adapter/tests/probe_selection_reads.h, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3054 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_HANDLE_FIELD_TOKEN`；adapter/tests/probe_selection_reads.h, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3055 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_HANDLE_FIELD_WORD8`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3056 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_METHOD_INVOKE_OFFSET`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:3044 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TABLE_BYTES`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:3043 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_ARRAY`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/scale_coercion_input.h, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_fx_reads.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_values.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1907 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_BOOL`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_selection_reads.h, adapter/tests/scale_coercion_input.h, adapter/tests/test_fx_input_tree.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_fx_input.h, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_fx_reads.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c | sdk/backend/live/sv_layout.h:1898 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_DOUBLE`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_fx_input.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_values.c, sdk/tests/test_voice_arguments.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1903 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_INT64`；adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/scale_coercion_input.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, tools/probe_automation_overlay.py, tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1899 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_NUMBER`；adapter/tests/attribute_input_tree.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/test_fx_input_tree.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_fx_input.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:1897 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_OBJECT`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_detached.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/probe_track_removal_native.c, adapter/tests/scale_coercion_input.h, adapter/tests/test_attribute_input_tree.c, adapter/tests/test_fx_input_tree.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_fx_input.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:1904 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_STRING`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_selection_reads.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c | sdk/backend/live/sv_layout.h:1906 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TAG_VOID`；adapter/tests/attribute_input_tree.h, adapter/tests/probe_attribute_detached.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/scale_coercion_input.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:1905 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TOKEN_FIELD_ALIVE`；adapter/tests/probe_selection_reads.h, sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:3057 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TOKEN_WORDS`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:3058 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_VAR_BYTES`；sdk/backend/live/sv_rpc_legacy.c | sdk/backend/live/sv_layout.h:3063 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_VAR_FIELD_VALUE`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3062 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_DISPLAY_CACHE_BYTES`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2848 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_DISPLAY_FIELD_CACHE`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2847 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_FIELD_DIVISION`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1457 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_FIELD_SCALE`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1456 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_FIELD_SNAP_ENABLED`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1458 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TIME_GRID_RESIZE_FALLBACK_DIVISION`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1462 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_FIELD_CURSOR`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1672 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_FIELD_NEXT_TRANSACTION`；adapter/tests/probe_attribute_pending.h, adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:1679 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_FIELD_TRANSACTIONS`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1670 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_FIELD_TRANSACTION_COUNT`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1671 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_MANAGER_ACCESS_BYTES`；sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, tools/verify_notification_chain.py | sdk/backend/live/sv_layout.h:1658 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_UNDO_TRANSACTION_FIELD_STAMP`；adapter/tests/probe_track_removal_native.c, tools/verify_track_retention.py | sdk/backend/live/sv_layout.h:1680 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_CLEANUP_OFFSET`；sdk/backend/live/sv_thunk.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_values.c, tools/verify_var_ownership_evidence.py | sdk/backend/live/sv_layout.h:1919 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_COPY_OFFSET`；sdk/backend/live/sv_thunk.c, sdk/tests/test_thunk_values.c, tools/verify_var_ownership_evidence.py | sdk/backend/live/sv_layout.h:1920 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_METADATA_0A_OFFSET`；adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:3096 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_TO_ARRAY_OFFSET`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:3104 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_TO_BOOL_OFFSET`；adapter/tests/probe_attribute_input.h | sdk/backend/live/sv_layout.h:3100 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VAR_TAG_TO_DOUBLE_OFFSET`；adapter/tests/probe_attribute_input.h | sdk/backend/live/sv_layout.h:3090 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VT_TIME_GRID_BASE`；无外部引用 | sdk/backend/live/sv_layout.h:1459 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_WRAPPER_ACCESS_BYTES`；sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:3065 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_WRAPPER_FIELD_COUNT`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3052 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_WRAPPER_FIELD_ENTRIES`；sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_memory.c | sdk/backend/live/sv_layout.h:3051 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `SV_VA_APPLICATION`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2199 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_BLICK_ARRAY_SET_CAPACITY`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1544 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_CONTROL_UNDO_COMMIT`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1009 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_CONTROL_UNDO_PREPARE`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1008 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DB_LOCK_ENTER_SLOT`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2259 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DB_LOCK_INIT_SLOT`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2258 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DB_LOCK_LEAVE_SLOT`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2260 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DESC_RELEASE_ALL`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1776 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DOC_TREE_ROOT`；sdk/backend/live/sv_cores.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2860 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_DYNAMIC_CAST`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_attribute_state.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_history_boundary.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c, sdk/tests/test_voice_reads.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:887 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_HANDLE_VTABLE`；sdk/backend/live/bridge.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_bridge_json.c, sdk/tests/test_thunk_object_setter.c | sdk/backend/live/sv_layout.h:3042 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_HOST_FREE`；tools/probe_selected_points_controller.py | sdk/backend/live/sv_layout.h:1545 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_HOST_OPERATOR_NEW`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2915 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_LUA_ENV_CTOR`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2865 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_LUA_ENV_VTABLE`；sdk/backend/live/sv_cores.c, sdk/backend/live/sv_thunk.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2866 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NESTED_ROOT_LOOKUP`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2740 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_LIST_EARLY`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2819 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_LIST_LATE`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2821 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_LIST_NORMAL`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2820 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_MAIN_CALLBACK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2829 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_MAIN_LISTENER_TABLE`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2827 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_UI_CALLBACK`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2830 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NOTIFY_UI_LISTENER_TABLE`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2828 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PITCH_POINT_TRANSFORM`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1027 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PITCH_TO_FREQ`；无外部引用 | sdk/backend/live/sv_layout.h:701 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_POOL_ENTER`；sdk/backend/live/sv_thunk.c, sdk/tests/test_voice_arguments.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:3005 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_POOL_GET`；sdk/backend/live/sv_thunk.c, sdk/tests/test_voice_arguments.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2998 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_POOL_INTERN`；sdk/backend/live/sv_thunk.c, sdk/tests/test_voice_arguments.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:3013 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREFERENCES_BOOL`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1496 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREFERENCES_GET`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1495 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREFERENCES_INSTANCE_SLOT`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1494 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PRODUCT_REGISTRY_TIMER`；tools/verify_voice_registry_source.py | sdk/backend/live/sv_layout.h:2282 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PRODUCT_SESSION_DATE`；tools/verify_voice_registry_source.py | sdk/backend/live/sv_layout.h:2275 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PRODUCT_SESSION_RESTORE`；tools/verify_voice_registry_source.py | sdk/backend/live/sv_layout.h:2270 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIME_GRID_SNAP`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1480 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_UNDO_MANAGER_REDO`；sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1650 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_UNDO_MANAGER_UNDO`；sdk/backend/live/sv_cores.c, sdk/tests/test_history_boundary.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1649 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VAR_ARRAY_VTABLE`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/test_attribute_input_tree.c | sdk/backend/live/sv_layout.h:3088 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_WRAPPER_VT`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_fx_input.h, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:2977 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostBlickKeyArray`；adapter/tests/probe_automation_transient.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:2431 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostRttiLocator`；adapter/tests/probe_track_removal_native.c, tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2857 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostScriptObserverVtable`；sdk/backend/live/sv_cores.c, sdk/tests/test_session_lifecycle.c | sdk/backend/live/sv_layout.h:2912 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkBorrowedArray`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_selection_reads.h, sdk/tests/test_computed_pitch.c | sdk/backend/live/sv_layout.h:3154；docs/AUTOMATION_VECTORS_REVALIDATION.md:11 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkClosure`；sdk/backend/live/sv_thunk.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c, tools/annotate_fx_setter_ida.py, tools/checkpoint_fx_contract_gap.py | sdk/backend/live/sv_layout.h:3205 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkContext`；sdk/backend/live/sv_thunk.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c, tools/annotate_fx_setter_ida.py, tools/checkpoint_fx_contract_gap.py | sdk/backend/live/sv_layout.h:3204 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkEntry`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_input.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_scale_setters.h, adapter/tests/test_fx_input_tree.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_fx_input.h, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:3174 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkHandle`；sdk/backend/live/sv_thunk.c, sdk/tests/test_bridge_json.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c | sdk/backend/live/sv_layout.h:3197 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkRawWrapper`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_fx_input.h, sdk/backend/live/sv_thunk.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_fx_reads.c, sdk/tests/test_memory.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_voice_arguments.c | sdk/backend/live/sv_layout.h:3183 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvThunkVar`；adapter/tests/attribute_input_tree.h, adapter/tests/attribute_result_bits.h, adapter/tests/probe_attribute_detached.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_clone_crud.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_resize_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h, adapter/tests/probe_track_removal_native.c, adapter/tests/scale_coercion_input.h, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_fx_input.h, sdk/backend/live/sv_internal.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_fx_reads.c, sdk/tests/test_invoke_chain_arity.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_memory.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_thunk_object_setter.c, sdk/tests/test_thunk_strings.c, sdk/tests/test_thunk_values.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_arguments.c, tools/annotate_fx_setter_ida.py, tools/checkpoint_fx_contract_gap.py | sdk/backend/live/sv_layout.h:3142 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostAllocateFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2901 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostBindingUnwrapFn`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_thunk.c, tools/verify_inline_signature_static.py | sdk/backend/live/sv_layout.h:2997 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostBlickFromSecondsFn`；无外部引用 | sdk/backend/live/sv_layout.h:2528 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostClosureInvokeFn`；sdk/backend/live/sv_thunk.c, tools/annotate_fx_setter_ida.py, tools/checkpoint_fx_contract_gap.py | sdk/backend/live/sv_layout.h:3215；docs/C_ABI_REVALIDATION.md:104；docs/REVALIDATION.md:81 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostControlUndoCommitFn`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1011 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostControlUndoPrepareFn`；adapter/tests/probe_pitch_control_pending.h | sdk/backend/live/sv_layout.h:1010 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostDynamicCastFn`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_attribute_state.h, adapter/tests/probe_automation_clone.h, adapter/tests/probe_automation_interpolation.h, adapter/tests/probe_automation_ranges.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_note_selection_transient.h, adapter/tests/probe_pitch_control_mutations.h, adapter/tests/probe_pitch_control_pending.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, tools/verify_database_setters_static.py | sdk/backend/live/sv_layout.h:892 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostEnvFinishFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2903 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostEnvReleaseFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2904 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostIdentifierInternFn`；sdk/backend/live/sv_thunk.c, tools/annotate_voice_setters_live_ida.py | sdk/backend/live/sv_layout.h:3038；docs/C_ABI_REVALIDATION.md:402 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostIndexProviderFn`；sdk/backend/live/sv_access.c | sdk/backend/live/sv_layout.h:1098；docs/C_ABI_REVALIDATION.md:934 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostLuaEnvCtorFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2902 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostLuaSourceFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:2905 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostNestedRootLookupFn`；tools/verify_playback_seek_implementation.py | sdk/backend/live/sv_layout.h:2741 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostParentQueryFn`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_note_numeric_setters.py | sdk/backend/live/sv_layout.h:1088 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPoolEntryFn`；sdk/backend/live/sv_thunk.c, tools/annotate_inline_signature_live_ida.py, tools/verify_inline_signature_static.py | sdk/backend/live/sv_layout.h:3012 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPoolGetFn`；sdk/backend/live/sv_thunk.c, tools/annotate_inline_signature_live_ida.py, tools/verify_inline_signature_static.py | sdk/backend/live/sv_layout.h:3004 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPreferencesBoolFn`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1503 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostPreferencesGetFn`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1502 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostSecondsFromBlickFn`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:2527 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostStringReleaseFn`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_attribute_write.h, adapter/tests/probe_fx_write.h, adapter/tests/probe_pitch_control_reads.h, adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_thunk.c, sdk/backend/live/sv_voice.c | sdk/backend/live/sv_layout.h:1728 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostTimeGridSnapFn`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1481 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostUndoManagerStepFn`；sdk/backend/live/sv_cores.c | sdk/backend/live/sv_layout.h:1683 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostUtf8StringCtorFn`；adapter/tests/probe_attribute_input.h, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_thunk.c, tools/verify_note_text_setters.py | sdk/backend/live/sv_layout.h:1727 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarArrayAccessFn`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_automation_vectors.h, adapter/tests/probe_pitch_control_setters.h, adapter/tests/probe_scale_setters.h, adapter/tests/probe_selection_reads.h | sdk/backend/live/sv_layout.h:3105 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarBoolFn`；adapter/tests/probe_attribute_input.h | sdk/backend/live/sv_layout.h:3126 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarCleanupFn`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:1923 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarCopyFn`；sdk/backend/live/sv_thunk.c | sdk/backend/live/sv_layout.h:1924 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarDoubleFn`；adapter/tests/probe_attribute_input.h | sdk/backend/live/sv_layout.h:3125 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostVarStringFn`；adapter/tests/probe_attribute_input.h, adapter/tests/probe_scale_setters.h | sdk/backend/live/sv_layout.h:3127 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_blick_round_div`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c | sdk/include/sv_sdk.h:565 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_blick_to_quarter`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:564 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_blick_to_seconds`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:562 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_freq_to_pitch`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:560 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_init`；adapter/src/main.c, sdk/backend/live/sv_cores.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:232 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_is_ready`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:235 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_reset`；sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_mock_note_contract.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_voice.c | sdk/include/sv_mock.h:31 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_pitch_to_freq`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:559 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_quarter_to_blick`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:563 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_rpc_dispatch`；adapter/src/main.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c | sdk/include/sv_rpc_dispatcher.h:30 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_run_on_main_thread`；adapter/src/main.c, adapter/tests/probe_dispatch_completion.c, adapter/tests/probe_track_removal_native.c, adapter/tests/test_dispatch_completion.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/core/sv_rpc_singers.c, sdk/gen_mock_def.py, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_history_boundary.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_playback_reads.c, sdk/tests/test_rpc_singers.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_reads.c, sdk/tests/verify_parity.py, tools/audit_sdk_surface.py, tools/probe_automation_overlay.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_object_factory.py, tools/probe_session_lifecycle.py, tools/probe_timeaxis_mutations.py, tools/revalidate_workspace.py, tools/ui_thread_call.py, tools/verify_playback_static.py, tools/verify_structured_boundary_evidence.py | sdk/include/sv_sdk.h:685；docs/C_ABI_REVALIDATION.md:640；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_seconds_to_blick`；sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:561 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_begin`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_fx_sdk_reads.py, tools/probe_note_numeric_setters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_session_lifecycle.py, tools/probe_timeaxis_mutations.py, tools/verify_fx_sdk_evidence.py, tools/verify_playback_read_implementation.py, tools/verify_playback_seek_implementation.py | sdk/include/sv_sdk.h:655 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_commit_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_notification_chain.py, tools/verify_fx_setters.py | sdk/include/sv_sdk.h:659 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_end`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_fx_sdk_reads.py, tools/probe_note_numeric_setters.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:657 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_env`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, tools/probe_note_numeric_setters.py, tools/probe_object_factory.py, tools/probe_session_lifecycle.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:662 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_eval`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_session_lifecycle.c, sdk/tests/verify_parity.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:673；docs/AUTOMATION_VECTORS_REVALIDATION.md:17；docs/C_ABI_REVALIDATION.md:656 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_finish`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_fx_sdk_reads.py, tools/probe_note_numeric_setters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py, tools/verify_fx_sdk_evidence.py, tools/verify_playback_read_implementation.py | sdk/include/sv_sdk.h:656 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_is_active`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_history_boundary.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_note_numeric_setters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:658 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_session_wire`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/bridge.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_automation.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_fx.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_automation_reads.c, sdk/tests/test_bridge_json.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_fx_reads.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_session_lifecycle.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_fx_sdk_reads.py, tools/verify_fx_sdk_evidence.py | sdk/include/sv_sdk.h:664 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Time axis

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_PROJECT_FIELD_TIMEAXIS`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, tools/probe_scalar_boundaries.py | sdk/backend/live/sv_layout.h:2165；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_TA_FIELD_METER_ARRAY`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_scalar_boundaries.py | sdk/backend/live/sv_layout.h:2512；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_TA_FIELD_METER_COUNT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2513；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_TA_FIELD_TEMPO_ARRAY`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_scalar_boundaries.py | sdk/backend/live/sv_layout.h:2510；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_TA_FIELD_TEMPO_COUNT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2511；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_TD_TIMEAXIS`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_scalar_boundaries.py, tools/probe_timeaxis_reads.py, tools/verify_timeaxis_mutations.py, tools/verify_timeaxis_reads.py | sdk/backend/live/sv_layout.h:1048；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_TIMEAXIS_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2495；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_TIMEAXIS_MUTATION_ACCESS_BYTES`；sdk/backend/live/sv_scalar_setters.cpp, tools/verify_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:2501；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `Project.getTimeAxis`；tools/extract_navigation_reads_ida.py, tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `TimeAxis.addMeasureMark`；sdk/backend/live/sv_live.c, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `TimeAxis.addTempoMark`；sdk/backend/live/sv_live.c, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `TimeAxis.clearScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.clone`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.getAllMeasureMarks`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `TimeAxis.getAllTempoMarks`；tools/extract_scalar_boundaries_ida.py | captures/thunk-tables.json；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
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
| `TimeAxis.removeMeasureMark`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `TimeAxis.removeScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `TimeAxis.removeTempoMark`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `TimeAxis.setScriptData`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_PROJECT_GET_TIME_AXIS`；无外部引用 | sdk/backend/live/sv_layout.h:456；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_VA_TIMEAXIS_ADD_METER`；tools/verify_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:775；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_VA_TIMEAXIS_ADD_TEMPO`；无外部引用 | sdk/backend/live/sv_layout.h:765；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_VA_TIMEAXIS_BLICK_FROM_SECONDS_NATIVE`；tools/verify_scalar_boundary_evidence.py | sdk/backend/live/sv_layout.h:2526 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TIMEAXIS_REMOVE_METER`；tools/verify_timeaxis_mutations.py | sdk/backend/live/sv_layout.h:776；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_VA_TIMEAXIS_REMOVE_TEMPO`；无外部引用 | sdk/backend/live/sv_layout.h:766；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SV_VA_TIMEAXIS_SECONDS_FROM_BLICK_NATIVE`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_playback_control_admission.c, tools/verify_scalar_boundary_evidence.py | sdk/backend/live/sv_layout.h:2525 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostMeterMark`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2560；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `SvHostTempoMark`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:2544；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_project_get_time_axis`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py, tools/probe_parent_navigation.py, tools/probe_scalar_boundaries.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:405；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `sv_timeaxis_add_meter_mark`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, tools/probe_timeaxis_mutations.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:415；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `sv_timeaxis_add_tempo_mark`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_note_numeric_setters.c, tools/probe_timeaxis_mutations.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:408；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `sv_timeaxis_get_meter`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, tools/probe_scalar_boundaries.py, tools/revalidate_sample_reads.py, tools/verify_automation_restoration.py, tools/verify_timeaxis_mutations.py, tools/verify_timeaxis_reads.py | sdk/include/sv_sdk.h:414；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `sv_timeaxis_get_meter_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, tools/probe_scalar_boundaries.py, tools/verify_timeaxis_mutations.py, tools/verify_timeaxis_reads.py | sdk/include/sv_sdk.h:413；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `sv_timeaxis_get_tempo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, tools/probe_scalar_boundaries.py, tools/revalidate_sample_reads.py, tools/verify_automation_restoration.py, tools/verify_timeaxis_mutations.py, tools/verify_timeaxis_reads.py | sdk/include/sv_sdk.h:407；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `sv_timeaxis_get_tempo_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, tools/probe_scalar_boundaries.py, tools/verify_timeaxis_mutations.py, tools/verify_timeaxis_reads.py | sdk/include/sv_sdk.h:406；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `sv_timeaxis_remove_meter_mark`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_timeaxis_mutations.py, tools/verify_model_text_evidence.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:418；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json；docs/C_ABI_REVALIDATION.md:966；docs/REVALIDATION.md:670 | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |
| `sv_timeaxis_remove_tempo_mark`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_timeaxis_mutations.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:412；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json | 限定通过；最后标记保护 | 正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称 | C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空 |

## Track / references

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_EDITOR_FIELD_CURRENT_TRACK`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2563 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_NGR_SIZE`；无外部引用 | sdk/backend/live/sv_layout.h:2963 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_FIELD_TRACK_ARRAY`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2181 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_PROJECT_FIELD_TRACK_COUNT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_layout_semantics.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:2185 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_editor_selection.c, tools/verify_database_setters_static.py | sdk/backend/live/sv_layout.h:1101 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_GROUP`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, tools/probe_object_factory.py | sdk/backend/live/sv_layout.h:863 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_PITCH_OFFSET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:881 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_TARGET_UUID`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c, tools/verify_track_creation_c.py | sdk/backend/live/sv_layout.h:871；docs/C_ABI_REVALIDATION.md:632 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_TIME_OFFSET`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:880 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_GROUP_REF`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_reads.c, tools/probe_scalar_boundaries.py, tools/verify_database_setters_static.py | sdk/backend/live/sv_layout.h:899 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TD_TRACK`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_note_text_reads.c, sdk/tests/test_track_creation.c, sdk/tests/test_voice_reads.c, tools/probe_model_text_reads.py, tools/probe_navigation_scalars.py, tools/probe_scalar_boundaries.py, tools/verify_database_setters_static.py, tools/verify_name_implementation.py | sdk/backend/live/sv_layout.h:901 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TBL_PROJECT_GET_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:1857 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_THUNK_TBL_TRACK_GET_GROUP_REFERENCE`；无外部引用 | sdk/backend/live/sv_layout.h:1862 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_ACCESS_BYTES`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/backend/live/sv_voice.c, sdk/tests/test_editor_selection.c, sdk/tests/test_note_numeric_setters.c | sdk/backend/live/sv_layout.h:1102 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_BOUNCED`；sdk/backend/live/sv_access.c, sdk/tests/test_layout_semantics.c | sdk/backend/live/sv_layout.h:1119 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_INDEX`；sdk/tests/test_layout_semantics.c, tools/probe_navigation_scalars.py | sdk/backend/live/sv_layout.h:2159 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_MAIN_REF`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_voice.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_voice_reads.c, tools/probe_root_reads.py, tools/verify_voice_setters_static.py | sdk/backend/live/sv_layout.h:794 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_NAME`；sdk/backend/live/sv_access.c, sdk/tests/test_note_text_reads.c, tools/probe_model_text_reads.py | sdk/backend/live/sv_layout.h:2155 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_REF_ARRAY`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_track_creation.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:785 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_REF_COUNT`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_track_creation.c, tools/probe_root_reads.py | sdk/backend/live/sv_layout.h:790 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TRACK_FIELD_UNFINISHED_EDITS`；adapter/tests/probe_note_selection_transient.h, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_track.c, sdk/tests/test_note_numeric_setters.c, tools/probe_note_selection_counters.py | sdk/backend/live/sv_layout.h:886 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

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
| `NoteGroupReference.isInstrumental`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c, tools/verify_track_removal_native.py | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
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
| `Project.removeTrack`；sdk/backend/live/sv_track.c, sdk/tests/test_track_creation.c, tools/annotate_track_removal_ida.py, tools/verify_track_removal_native.py | captures/thunk-tables.json；captures/revalidation-20261019/track-final-contract/static/index.json；captures/revalidation-20261018/track-removal-v1/boundary-reuse-20261019-v5/report.json | 限定通过；宿主零歌声轨限制 | 官方菜单禁删最后歌声轨；Lua路径已有fatal证据，SDK的NOT_READY为已验收保护，不提供删至零歌声轨 | 普通删除/history与无vocal survivor拒绝证据复用；未修改宿主二进制，不宣称零轨成功 |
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
| `SV_VA_EDITOR_GET_CURRENT_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:527 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_EDITOR_SET_CURRENT_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:525 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_NGR_CTOR`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2928 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREF_OVERLAPLESS_PLACEMENT`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1497 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PREF_OVERLAPLESS_RESIZING`；adapter/tests/probe_note_resize.h | sdk/backend/live/sv_layout.h:1501 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_ADD_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:465 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_GET_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:457 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJECT_REMOVE_TRACK`；无外部引用 | sdk/backend/live/sv_layout.h:496；captures/revalidation-20261019/track-final-contract/static/index.json；captures/revalidation-20261018/track-removal-v1/boundary-reuse-20261019-v5/report.json | 限定通过；宿主零歌声轨限制 | 官方菜单禁删最后歌声轨；Lua路径已有fatal证据，SDK的NOT_READY为已验收保护，不提供删至零歌声轨 | 普通删除/history与无vocal survivor拒绝证据复用；未修改宿主二进制，不宣称零轨成功 |
| `SV_VA_PROJECT_SET_CURRENT_TRACK`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:514；docs/C_ABI_REVALIDATION.md:1264 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_PROJ_REMOVE_TRACK_NATIVE`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:737；captures/revalidation-20261019/track-final-contract/static/index.json；captures/revalidation-20261018/track-removal-v1/boundary-reuse-20261019-v5/report.json | 限定通过；宿主零歌声轨限制 | 官方菜单禁删最后歌声轨；Lua路径已有fatal证据，SDK的NOT_READY为已验收保护，不提供删至零歌声轨 | 普通删除/history与无vocal survivor拒绝证据复用；未修改宿主二进制，不宣称零轨成功 |
| `SV_VA_READER_NORMALIZE_TRACK`；tools/verify_curve_load_evidence.py | sdk/backend/live/sv_layout.h:2455 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_EFFECTIVE_END`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2962 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_INSERTION_SEARCH`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2952 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_RANGE_BEGIN`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2960 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_RANGE_DURATION`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2961 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_SORTED_INSERT`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2951 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_TIME_COMPARE`；tools/verify_object_factory.py | sdk/backend/live/sv_layout.h:2953 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_ADD_REF`；tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:2944 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_COMMIT_REF_UNDO`；tools/audit_c_abi_ida.py, tools/verify_voice_setters.py, tools/verify_voice_setters_static.py | sdk/backend/live/sv_layout.h:800 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_GET_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:308 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_GET_NUM_GROUPS`；无外部引用 | sdk/backend/live/sv_layout.h:317 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_IS_BOUNCED`；无外部引用 | sdk/backend/live/sv_layout.h:318 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_PREPARE_REF_UNDO`；tools/audit_c_abi_ida.py, tools/verify_voice_setters.py, tools/verify_voice_setters_static.py | sdk/backend/live/sv_layout.h:799 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_SET_BOUNCED`；无外部引用 | sdk/backend/live/sv_layout.h:328 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_SET_NAME`；无外部引用 | sdk/backend/live/sv_layout.h:316 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_TRACK_SET_NAME_CORE`；sdk/tests/test_note_numeric_setters.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1800 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_editor_get_current_track`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_root_reads.py | sdk/include/sv_sdk.h:485 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_editor_set_current_track`；sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_editor_selection.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py | sdk/include/sv_sdk.h:481；docs/C_ABI_REVALIDATION.md:756；docs/REVALIDATION.md:429 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_get_pitch_offset`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_rpc_ref.c, tools/probe_model_scalars.py, tools/probe_object_factory.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:344 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_get_target`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_note_numeric_setters.c, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_object_factory.py, tools/probe_parent_navigation.py | sdk/include/sv_sdk.h:339 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_get_time_offset`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/test_rpc_ref.c, tools/probe_editor_selection.py, tools/probe_model_scalars.py, tools/probe_object_factory.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:340 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_pitch_offset`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_native_offsets.c, sdk/tests/test_rpc_ref.c | sdk/include/sv_sdk.h:346 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_time_offset`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_native_offsets.c | sdk/include/sv_sdk.h:343 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_group_ref`；sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c | sdk/include/sv_mock.h:37 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_mock_create_track`；sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c, sdk/tests/test_mock.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_voice.c | sdk/include/sv_mock.h:35 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_add_track`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/annotate_object_creation_ida.py, tools/annotate_track_creation_c_ida.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:441；docs/BRIDGE_JSON.md:84；docs/C_ABI_REVALIDATION.md:632 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_get_track`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_project_singers.h, sdk/core/sv_rpc_scalar.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_project_singers.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/check_re_free.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_notification_chain.py, tools/probe_object_factory.py, tools/probe_parent_navigation.py, tools/probe_selected_points_controller.py, tools/probe_timeaxis_mutations.py | sdk/include/sv_sdk.h:435 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_get_track_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_project_singers.h, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_project_singers.c, sdk/tests/test_rpc_project.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:428 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_project_remove_track`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_track_removal.py, tools/verify_track_removal_native.py | sdk/include/sv_sdk.h:452；captures/revalidation-20261019/track-final-contract/static/index.json；captures/revalidation-20261018/track-removal-v1/boundary-reuse-20261019-v5/report.json；docs/BRIDGE_JSON.md:88；docs/C_ABI_REVALIDATION.md:602 | 限定通过；宿主零歌声轨限制 | 官方菜单禁删最后歌声轨；Lua路径已有fatal证据，SDK的NOT_READY为已验收保护，不提供删至零歌声轨 | 普通删除/history与无vocal survivor拒绝证据复用；未修改宿主二进制，不宣称零轨成功 |
| `sv_track_add_main_group_ref`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_database_contract.c, sdk/tests/test_mock.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_track_creation.c, tools/probe_object_factory.py, tools/verify_model_text_evidence.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:298；docs/C_ABI_REVALIDATION.md:632；docs/C_ABI_REVALIDATION.md:652 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_create`；sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_rpc_track_add.c, sdk/tests/test_track_creation.c, tools/probe_object_factory.py, tools/verify_model_text_evidence.py, tools/verify_timeaxis_mutations.py | sdk/include/sv_sdk.h:356；docs/BRIDGE_JSON.md:84；docs/C_ABI_REVALIDATION.md:632 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_group_ref`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_project_singers.h, sdk/core/sv_rpc_scalar.c, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_project_singers.c, sdk/tests/test_rpc_ref.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_note_numeric_setters.py, tools/probe_note_selection_counters.py, tools/probe_object_factory.py, tools/probe_parent_navigation.py, tools/probe_selected_points_controller.py | sdk/include/sv_sdk.h:677 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_index`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_rpc_track_add.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:365；docs/C_ABI_REVALIDATION.md:932 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_main_group`；sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/server.py, sdk/backend/mock/sv_mock.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_parent_navigation.py | sdk/include/sv_sdk.h:332 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_mock.c, sdk/tests/test_mock_bridge.c, sdk/tests/test_note_text_reads.c, sdk/tests/verify_parity.py, tools/probe_editor_selection.py, tools/probe_model_text_reads.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:357 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_num_group_refs`；sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py | sdk/include/sv_sdk.h:676 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_num_groups`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_track.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_project_singers.h, sdk/tests/test_computed_pitch.c, sdk/tests/test_editor_selection.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_project_singers.c, sdk/tests/test_track_creation.c, sdk/tests/verify_parity.py, tools/probe_navigation_scalars.py, tools/probe_object_factory.py | sdk/include/sv_sdk.h:366 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_is_bounced`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py | sdk/include/sv_sdk.h:367 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_is_muted`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:370 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_is_solo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_layout_semantics.c, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/verify_parity.py, tools/probe_model_scalars.py, tools/probe_scalar_boundaries.py | sdk/include/sv_sdk.h:372 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_bounced`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:369 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_muted`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:371 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_name`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/backend/mock/sv_mock_bridge.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock_bridge.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:358 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_solo`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_access.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/run_native_regressions.py, sdk/tests/test_mock.c, sdk/tests/test_native_offsets.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:373 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |

## Voice / database

### Field / size / slot / constant

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_APP_FIELD_NUM_USED_VOICES`；无外部引用 | sdk/backend/live/sv_layout.h:2200；docs/C_ABI_REVALIDATION.md:500 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_FIELD_DATABASE`；adapter/tests/probe_track_removal_native.c, tools/verify_database_setters.py | sdk/backend/live/sv_layout.h:1754；docs/C_ABI_REVALIDATION.md:370；docs/SESSION_STATE.md:481 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_BREATHINESS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:833 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_CONSONANT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:836 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_GENDER`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:834 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_INHERITED`；adapter/tests/probe_track_removal_native.c, tools/verify_voice_state.py | sdk/backend/live/sv_layout.h:850；docs/C_ABI_REVALIDATION.md:532 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_LOUDNESS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:831 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_PRESET`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c, tools/verify_voice_state.py | sdk/backend/live/sv_layout.h:851；docs/C_ABI_REVALIDATION.md:532 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_SINGERS`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:837 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_SPACING`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:838 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_TENSION`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:832 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_REF_VOICE_TONE_SHIFT`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c | sdk/backend/live/sv_layout.h:835 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_TAG_VOICE_DB_MANAGER`；adapter/tests/probe_track_removal_native.c | sdk/backend/live/sv_layout.h:2257 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Generated closure catalogue

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `NoteGroupReference.getVoice`；无直接引用；目录项由 bridge／legacy 动态查找 | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |
| `NoteGroupReference.setVoice`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c | captures/thunk-tables.json | 待核证 | 目录存在不证明 BODY 签名、参数或结果所有权 | 实际调用项核对注册→slot2→BODY、参数范围和结果类型 |

### Private address

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SV_VA_DATABASE_MANAGER`；无外部引用 | sdk/backend/live/sv_layout.h:777 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_RESOLVE_DB_DESC`；sdk/backend/live/sv_voice.c, sdk/tests/test_voice_reads.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1748 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_REF_SET_DB_DESC`；sdk/backend/live/sv_scalar_setters.cpp, sdk/tests/test_note_numeric_setters.c, tools/audit_c_abi_ida.py | sdk/backend/live/sv_layout.h:1769 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_LOOKUP_DESC`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2223 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_LOOKUP_VERSION`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2219 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_MANAGER_GET`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2217 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_MANAGER_REFRESH`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2230 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_MANAGER_SLOT`；adapter/tests/probe_track_removal_native.c, tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2218 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_MERGED_RECORDS`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2239 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_DB_REFRESH_NOTIFY`；tools/verify_voice_registry_source.py | sdk/backend/live/sv_layout.h:2238 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SV_VA_VOICE_SELECTED_REFS`；tools/verify_voice_inventory_static.py | sdk/backend/live/sv_layout.h:2209 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private aggregate layout

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvVoiceArrayHeader`；adapter/tests/probe_track_removal_native.c, adapter/tests/test_voice_inventory_snapshot.c, tools/verify_voice_inventory.py | sdk/backend/live/sv_layout.h:2328 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvVoiceSharedPair`；adapter/tests/probe_track_removal_native.c, adapter/tests/test_voice_inventory_snapshot.c, tools/verify_voice_inventory.py | sdk/backend/live/sv_layout.h:2329 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvVoiceVersionKey`；adapter/tests/probe_track_removal_native.c, adapter/tests/test_voice_inventory_snapshot.c, tools/verify_voice_inventory.py | sdk/backend/live/sv_layout.h:2331 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvVoiceVersionVector`；adapter/tests/probe_track_removal_native.c, adapter/tests/test_voice_inventory_snapshot.c, tools/verify_voice_inventory.py | sdk/backend/live/sv_layout.h:2330 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Private function signature

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `SvHostDatabaseSetterFn`；sdk/backend/live/sv_scalar_setters.cpp | sdk/backend/live/sv_layout.h:1775；docs/C_ABI_REVALIDATION.md:370 | 待复用 | 核对已有证据对当前实现的适用性 | 完整静态链与字节一致；仅未决机制补实机 |
| `SvHostResolveDatabaseFn`；sdk/backend/live/sv_voice.c | sdk/backend/live/sv_layout.h:1787 | 待核证 | 缺少逐项适用证据 | 完整静态链与字节一致；仅未决机制补实机 |

### Public C

| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| `sv_group_ref_get_database`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_scalar_setters.cpp, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_project_singers.h, sdk/tests/test_database_contract.c, sdk/tests/test_note_numeric_setters.c, sdk/tests/test_playback_control_admission.c, sdk/tests/test_project_singers.c, sdk/tests/test_voice_reads.c, tools/probe_voice_state.py, tools/verify_voice_state.py | sdk/include/sv_sdk.h:632；docs/C_ABI_REVALIDATION.md:544 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_get_voice`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_voice_reads.c, sdk/tests/verify_parity.py, tools/probe_voice_state.py, tools/verify_voice_state.py | sdk/include/sv_sdk.h:621；docs/C_ABI_REVALIDATION.md:544；docs/C_ABI_REVALIDATION.md:562 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_database`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_database_contract.c, sdk/tests/test_note_numeric_setters.c, tools/verify_database_setters_static.py | sdk/include/sv_sdk.h:644；docs/BRIDGE_JSON.md:46 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_voice`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:622 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_group_ref_set_voice_fields`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_rpc_voice.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:624；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_is_voice_valid`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:589；docs/BRIDGE_JSON.md:82；docs/REVALIDATION.md:672 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_singers_get_project_count`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_singers.c, sdk/tests/test_rpc_singers.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:587；docs/REVALIDATION.md:672；docs/SESSION_STATE.md:543 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_singers_scan_project`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_singers.c, sdk/tests/test_rpc_singers.c | sdk/include/sv_sdk.h:588；docs/REVALIDATION.md:671 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_database`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_database_contract.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_voice_reads.c, tools/probe_voice_state.py, tools/verify_voice_state.py | sdk/include/sv_sdk.h:645 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_get_voice`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/live/sv_voice.c, sdk/backend/mock/sv_mock.c, sdk/core/sv_rpc_scalar.c, sdk/tests/test_mock.c, sdk/tests/test_rpc_voice.c, sdk/tests/test_voice_reads.c, sdk/tests/verify_parity.py, tools/probe_voice_state.py, tools/verify_voice_state.py | sdk/include/sv_sdk.h:625 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_database`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_live.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/run_native_regressions.py, sdk/tests/test_database_contract.c, sdk/tests/test_note_numeric_setters.c | sdk/include/sv_sdk.h:646；docs/BRIDGE_JSON.md:46 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_voice`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/mock/sv_mock.c, sdk/tests/test_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:626 | 待核证 | 缺少逐项适用证据 | 文件预期／真实 C 结果；写路径按域验收 |
| `sv_track_set_voice_fields`；adapter/tests/probe_track_removal_native.c, sdk/backend/live/sv_cores.c, sdk/backend/live/sv_rpc_legacy.c, sdk/backend/mock/sv_mock.c, sdk/tests/verify_parity.py | sdk/include/sv_sdk.h:627；docs/REVALIDATION.md:670 | 待复用 | 核对已有证据对当前实现的适用性 | 文件预期／真实 C 结果；写路径按域验收 |
