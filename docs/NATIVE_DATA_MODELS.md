# 275 项原生方法的数据模型

**状态：275 项所用数据模型的静态提取与逐项审查已收口；适用边界和语义未定项保留。**

build131585；方法映射 275/275；当前 369 个模型、2107 个字段记录。显式待查 0 项，缺模型关联 0 项，缺证据文件 0 项，语义未定 52 项。

由 `python -X utf8 tools/generate_native_models.py` 生成。[机器可读清单](NATIVE_DATA_MODELS.json)保存逐字段证据、所有权、生命周期和待查项。[收口审查](NATIVE_DATA_MODELS_REVIEW.md)逐项说明完成依据、外部接口边界及限制。完整机器可读方法记录另有 `reviewed_native_binding`；原始提取中的候选主体标记保持原样。这份静态成果不代表产品崩溃修复或双客户端实机验收通过。

```mermaid
flowchart LR
  C[外部客户端] --> V[Var 参数与结果]
  V --> X[CallContext / MethodClosure]
  X --> N[宿主模型与集合]
  N --> U[撤销动作 / NativeObjectPath]
  X --> E[ScriptEnvironment]
  E --> T[定时器 / 回调 / 弱引用]
```

## 方法与模型

| 方法 | 输入 | 返回 | 涉及模型 | 主体与合同核查 |
| --- | --- | --- | --- | --- |
| Automation.add | position: int64, value: double via Var converter; projected to float32 native point value | boolean | Automation, AutomationTree, AutomationTreeNode, CurveDefinition, AutomationParameterId, AutomationPointArray, AutomationPointRecord, AutomationPointAction, AutomationChangeEvent, NativeObjectPath | [0x140bb7730](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.clearScriptData | 无 | void | Automation, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, ScriptDataUndoAction | [0x140bc0c40](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.clone | 无 | Automation | Automation, AutomationTree, AutomationTreeNode, ModelWrapper, ModelHandle, Var | [0x140bb9940](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.get | position: int64\|array:int64 | DOUBLE Var orARRAY<DOUBLE Var>, each scalar promoted from float32 evaluation | Automation, AutomationTree, AutomationTreeNode, CurveDefinition, AutomationParameterId | [0x140bb89a0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getAllPoints | 无 | CurvePointPairs | Automation, AutomationTree, AutomationTreeNode, CurvePointPairs | [0x140bb7c80](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getDefinition | 无 | CurveDefinitionResult | Automation, CurveDefinition, AutomationParameterId, CurveDefinitionResult | [0x140bb8f90](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getIndexInParent | 无 | INT32 Var (tag1415C0F80); native 32-bit index plus environment base index | Automation, NestedObject | [0x140bc25c0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getInterpolationMethod | 无 | string | Automation | [0x140bb8d50](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getLinear | position: int64\|array:int64 | DOUBLE Var orARRAY<DOUBLE Var>, each scalar promoted from float32 evaluation | Automation, AutomationTree, AutomationTreeNode, CurveDefinition, AutomationParameterId | [0x140bb85f0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getParent | 无 | NestedObject\|null | Automation, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getPoints | begin: int64, end: int64 | CurvePointPairs | Automation, AutomationTree, AutomationTreeNode, CurvePointPairs | [0x140bb8110](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getScriptData | key: String via native Var converter slot+28 | arbitrary native Var; absent key returns NULL1415C0ED0 | Automation, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, Var | [0x140bc1aa0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getScriptDataKeys | 无 | array:string | Automation, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, VarArray | [0x140bc0f00](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.getType | 无 | string | Automation, CurveDefinition, AutomationParameterId | [0x140bb9700](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.hasScriptData | key: String via native Var converter slot+28 | boolean | Automation, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString | [0x140bc1710](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.isMemoryManaged | 无 | boolean | Automation, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.remove | begin: int64, end: optional int64 | boolean | Automation, AutomationTree, AutomationTreeNode, AutomationPointArray, AutomationPointRecord, AutomationPointAction, AutomationChangeEvent, NativeObjectPath | [0x140bb7470](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.removeAll | 无 | void | Automation, AutomationTree, AutomationTreeNode, AutomationPointArray, AutomationPointRecord, AutomationPointAction, AutomationChangeEvent, NativeObjectPath | [0x140bb7240](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.removeScriptData | key: String via native Var converter slot+28 | void | Automation, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, ScriptDataUndoAction | [0x140bc13c0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.setScriptData | key: non-empty String via native Var converter slot+28, value: arbitrary native Var; copied directly, not restricted to JSON | void | Automation, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, Var, ScriptDataUndoAction | [0x140bc1f10](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Automation.simplify | begin: int64, end: int64, threshold: optional DOUBLE Var threshold (default0.002; native core also receives fixed0.05) | boolean | Automation, AutomationTree, AutomationTreeNode, CurveDefinition, AutomationParameterId, AutomationPointArray, AutomationPointRecord, AutomationPointAction, AutomationChangeEvent | [0x140bb79a0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| NestedObject.getIndexInParent | 无 | int32 | NestedObject, IndexProvider | [0x140bc25c0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| NestedObject.getParent | 无 | model OBJECT or NULL | NestedObject, IndexProvider, Var, ModelWrapper, ModelHandle | [0x140bc2a40](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| NestedObject.isMemoryManaged | 无 | bool | NestedObject, IndexProvider | [0x140bc2810](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| Note.clearScriptData | 无 | void | Note, NestedObject, ScriptDataStore | [0x140bc0c40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.clone | 无 | Note | Note, NoteAttributes, PhonemeAttributes, RetakeList | [0x140bbfe10](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getAttributes | 无 | native_OBJECT_dictionary_NoteAttributes_projection | Note, NoteAttributes, PhonemeAttributes | [0x140bbe350](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getDetune | 无 | int32_cents | Note | [0x140bbec20](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getDuration | 无 | int64_blick | Note | [0x140bbe590](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getEnd | 无 | int64_blick | Note | [0x140bbe7c0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getIndexInParent | 无 | int32_env_index_base_adjusted | Note, NestedObject | [0x140bc25c0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getLanguageOverride | 无 | JUCE_String | Note | [0x140bbf090](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getLyrics | 无 | JUCE_String | Note | [0x140bbfbd0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getMusicalType | 无 | JUCE_String_sing_or_rap | Note | [0x140bbf510](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getOnset | 无 | int64_blick | Note | [0x140bbe9f0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getParent | 无 | NestedObject_or_null | Note, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getPhonemes | 无 | JUCE_String | Note | [0x140bbf990](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getPitch | 无 | int32_MIDI | Note | [0x140bbee50](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getPitchAutoMode | 无 | bool_constant_true_after_Note_RTTI | Note | [0x140bbf2e0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getRapAccent | 无 | JUCE_String | Note | [0x140bbf750](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getRetakes | 无 | RetakeList | Note, RetakeList | [0x140bba170](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getScriptData | key: JUCE_String | native_Var_or_NULL_tag1415C0ED0_or_rare_VOID_tag1415C0CC0 | Note, NestedObject, ScriptDataStore | [0x140bc1aa0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.getScriptDataKeys | 无 | native_ARRAY_of_STRING | Note, NestedObject, ScriptDataStore | [0x140bc0f00](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.hasScriptData | key: JUCE_String | bool | Note, NestedObject, ScriptDataStore | [0x140bc1710](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.isMemoryManaged | 无 | bool | Note, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.removeScriptData | key: JUCE_String | void | Note, NestedObject, ScriptDataStore | [0x140bc13c0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setAttributes | attributes: native_OBJECT_dictionary_NoteAttributes_patch | void | Note, NoteAttributes, PhonemeAttributes, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NotePropertyOperation, NoteChangeFlags | [0x140bba3b0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setDetune | detune: int32_cents | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NoteDirtyOperation, NoteChangeFlags | [0x140bbbf90](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setDuration | duration: int64_blick | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NoteDirtyOperation, NoteChangeFlags | [0x140bbcad0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setLanguageOverride | languageoverride: JUCE_String | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NotePropertyOperation, NoteChangeFlags | [0x140bbd510](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setLyrics | lyrics: JUCE_String | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NotePropertyOperation, NoteChangeFlags | [0x140bbdff0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setMusicalType | musicaltype: JUCE_String_sing_or_rap | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NotePropertyOperation, NoteChangeFlags | [0x140bbd8b0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setOnset | onset: int64_blick | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NoteDirtyOperation, NoteChangeFlags | [0x140bbce80](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setPhonemes | phonemes: JUCE_String | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NotePropertyOperation, NoteChangeFlags | [0x140bbd1b0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setPitch | pitch: int32_MIDI | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NoteDirtyOperation, NoteChangeFlags | [0x140bbc310](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setRapAccent | rapaccent: JUCE_String | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NotePropertyOperation, NoteChangeFlags | [0x140bbdc90](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setScriptData | key: JUCE_String, value: native_Var | void | Note, NestedObject, ScriptDataStore | [0x140bc1f10](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| Note.setTimeRange | onset: int64_blick, duration: int64_blick | void | Note, NoteGroup, NoteEditUndoAction, NoteReorderOperation, NoteRangeOperation, NoteChangeOperation, NoteDirtyOperation, NoteChangeFlags | [0x140bbc700](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.addNote | note: detached_Note_binding | int32_env_index_base_adjusted | NoteGroup, Note, NoteCollectionUndoAction, ModelChildCollection, NoteCollectionOperation, NoteRangeOperation, ModelChildIntervalCache, ModelChildIntervalCacheNode, ModelChildIntervalCacheRecord, ModelChildIntervalCacheQueryResult | [0x140bb0ce0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.addPitchControl | control: detached_PitchControl_binding | int32_env_index_base_adjusted | NoteGroup, PitchControl, ModelChildCollection, PitchControlMembershipUndoAction, PitchControlMembershipOperation | [0x140bb0000](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.clearScriptData | 无 | void | NoteGroup, NestedObject, ScriptDataStore | [0x140bc0c40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.clone | 无 | NoteGroup | NoteGroup, Note, Automation, PitchControl, ModelChildCollection, ModelChildIntervalCache, ModelChildIntervalCacheNode, ModelChildIntervalCacheRecord, ModelChildIntervalCacheQueryResult | [0x140bb28f0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getIndexInParent | 无 | int32_env_index_base_adjusted | NoteGroup, NestedObject | [0x140bc25c0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getName | 无 | JUCE_String | NoteGroup | [0x140bb26b0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getNote | index: int32_env_index_base_adjusted | Note | NoteGroup, Note, ModelChildCollection | [0x140bb21b0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getNumNotes | 无 | int32 | NoteGroup, Note, ModelChildCollection | [0x140bb1f80](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getNumPitchControls | 无 | int32 | NoteGroup, PitchControl, ModelChildCollection | [0x140bb0550](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getParameter | parameter: JUCE_String | Automation | NoteGroup, Automation | [0x140bb1ca0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getParent | 无 | NestedObject_or_null | NoteGroup, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getPitchControl | index: int32_env_index_base_adjusted | PitchControl | NoteGroup, PitchControl, ModelChildCollection | [0x140bb0780](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getScale | 无 | native_OBJECT_dictionary_ScaleDefinition | NoteGroup, ScaleDefinition | [0x140bb1a60](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getScriptData | key: JUCE_String | native_Var_or_NULL_tag1415C0ED0_or_rare_VOID_tag1415C0CC0 | NoteGroup, NestedObject, ScriptDataStore | [0x140bc1aa0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getScriptDataKeys | 无 | native_ARRAY_of_STRING | NoteGroup, NestedObject, ScriptDataStore | [0x140bc0f00](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.getUUID | 无 | JUCE_String | NoteGroup | [0x140bb2470](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.hasScriptData | key: JUCE_String | bool | NoteGroup, NestedObject, ScriptDataStore | [0x140bc1710](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.isMemoryManaged | 无 | bool | NoteGroup, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.removeNote | index: int32_env_index_base_adjusted | void | NoteGroup, Note, NoteCollectionUndoAction, ModelChildCollection, NoteCollectionOperation, NoteRangeOperation, ModelChildIntervalCache, ModelChildIntervalCacheNode, ModelChildIntervalCacheRecord, ModelChildIntervalCacheQueryResult | [0x140bb0a40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.removePitchControl | index: int32_env_index_base_adjusted | void | NoteGroup, PitchControl, ModelChildCollection, PitchControlMembershipUndoAction, PitchControlMembershipOperation | [0x140bafd60](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.removeScriptData | key: JUCE_String | void | NoteGroup, NestedObject, ScriptDataStore | [0x140bc13c0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.setName | name: JUCE_String | void | NoteGroup, GroupNameUndoAction, GroupNameOperation | [0x140bb1230](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.setScale | scale: native_OBJECT_dictionary_ScaleDefinition | void | NoteGroup, ScaleDefinition, GroupScaleOperation | [0x140bb1460](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroup.setScriptData | key: JUCE_String, value: native_Var | void | NoteGroup, NestedObject, ScriptDataStore | [0x140bc1f10](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.clearScriptData | 无 | void | NoteGroupReference, NestedObject, ScriptDataStore | [0x140bc0c40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.clone | 无 | NoteGroupReference | NoteGroupReference, VoiceDatabaseDescriptor, RetakeList, VoiceParameters, VocalModeParameterMap, InstrumentalAudioMetadata | [0x140baf270](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getDuration | 无 | int64_blick | NoteGroupReference, NoteGroup, InstrumentalAudioMetadata, TimeAxis, Track, Project, Note | [0x140bae0d0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getEnd | 无 | int64_blick | NoteGroupReference, NoteGroup, InstrumentalAudioMetadata, TimeAxis, Track, Project, Note | [0x140bae300](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getIndexInParent | 无 | int32_env_index_base_adjusted | NoteGroupReference, NestedObject | [0x140baf020](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getOnset | 无 | int64_blick | NoteGroupReference, NoteGroup | [0x140bae530](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getParent | 无 | NestedObject_or_null | NoteGroupReference, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getPitchOffset | 无 | int32_semitones | NoteGroupReference | [0x140bae760](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getScriptData | key: JUCE_String | native_Var_or_NULL_tag1415C0ED0_or_rare_VOID_tag1415C0CC0 | NoteGroupReference, NestedObject, ScriptDataStore | [0x140bc1aa0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getScriptDataKeys | 无 | native_ARRAY_of_STRING | NoteGroupReference, NestedObject, ScriptDataStore | [0x140bc0f00](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getTarget | 无 | NoteGroup_or_native_VOID_when_no_target | NoteGroupReference, NoteGroup | [0x140bade70](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getTimeOffset | 无 | int64_blick | NoteGroupReference | [0x140bae990](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.getVoice | 无 | native_OBJECT_dictionary_VoiceParameters_projection | NoteGroupReference, VoiceParameters, VocalModeParameterNode, VocalModeParameterMap, VocalModeParameterBucket | [0x140badc30](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.hasScriptData | key: JUCE_String | bool | NoteGroupReference, NestedObject, ScriptDataStore | [0x140bc1710](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.isInstrumental | 无 | bool | NoteGroupReference | [0x140baebc0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.isMain | 无 | bool | NoteGroupReference | [0x140baedf0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.isMemoryManaged | 无 | bool | NoteGroupReference, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.isMuted | 无 | bool | NoteGroupReference | [0x140bab2e0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.removeScriptData | key: JUCE_String | void | NoteGroupReference, NestedObject, ScriptDataStore | [0x140bc13c0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.setMuted | muted: bool | void | NoteGroupReference, Track, ReferenceEditUndoAction, ReferenceReorderOperation, ReferenceTimeOperation, ReferenceVoiceOperation | [0x140baafe0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.setPitchOffset | offset: int64_Var_conversion_truncated_to_int32_semitones | void | NoteGroupReference, Track, ReferenceEditUndoAction, ReferenceReorderOperation, ReferenceTimeOperation, ReferenceVoiceOperation | [0x140bad150](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.setScriptData | key: JUCE_String, value: native_Var | void | NoteGroupReference, NestedObject, ScriptDataStore | [0x140bc1f10](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.setTarget | target: NoteGroup_binding | void | NoteGroupReference, NoteGroup, NativeObjectPath | [0x140bad750](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.setTimeOffset | offset: int64_blick | void | NoteGroupReference, Track, ReferenceEditUndoAction, ReferenceReorderOperation, ReferenceTimeOperation, ReferenceVoiceOperation | [0x140bad450](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.setTimeRange | onset: int64_blick, duration: int64_blick | void | NoteGroupReference, Track, ReferenceEditUndoAction, ReferenceReorderOperation, ReferenceTimeOperation, ReferenceVoiceOperation | [0x140bacd70](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| NoteGroupReference.setVoice | voice: native_OBJECT_dictionary_VoiceParameters_patch | void | NoteGroupReference, VoiceParameters, Track, VocalModeParameterNode, VoiceDatabaseDescriptor, VocalModeParameterMap, ReferenceEditUndoAction, ReferenceReorderOperation, ReferenceTimeOperation, ReferenceVoiceOperation, VoiceDatabaseRegistryManager, VoiceDatabaseRegistryGroup, VoiceDatabaseVersionKey, VoiceDatabaseCapability, VocalModeParameterBucket, VocalModeParameterInsertResult | [0x140bab510](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| PitchControlCurve.clearScriptData | 无 | void | PitchControlCurve, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, ScriptDataUndoAction | [0x140bc0c40](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.clone | 无 | PitchControlCurve | PitchControlCurve, PitchControl, PitchCurvePoints, AutomationTreeNode, ModelWrapper, ModelHandle, Var | [0x140bb56a0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.getIndexInParent | 无 | INT32 Var (tag1415C0F80); native 32-bit index plus environment base index | PitchControlCurve, PitchControl, NestedObject | [0x140bc25c0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.getParent | 无 | NestedObject\|null | PitchControlCurve, PitchControl, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.getPitch | 无 | DOUBLE Var from float32 semitones | PitchControlCurve, PitchControl | [0x140bb5240](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.getPoints | 无 | CurvePointPairs | PitchControlCurve, PitchControl, CurvePointPairs, PitchCurvePoints, AutomationTreeNode | [0x140bb4790](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.getPosition | 无 | INT64 Var: group-local blick | PitchControlCurve, PitchControl | [0x140bb5470](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.getScriptData | key: String via native Var converter slot+28 | arbitrary native Var; absent key returns NULL1415C0ED0 | PitchControlCurve, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, Var | [0x140bc1aa0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.getScriptDataKeys | 无 | array:string | PitchControlCurve, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, VarArray | [0x140bc0f00](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.getValueAt | position: int64 | DOUBLE Var from float32 linear interpolation; empty tree returns0, nonempty endpoint clamp adds origin pitch | PitchControlCurve, PitchControl, PitchCurvePoints, AutomationTreeNode | [0x140bb3f30](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.hasScriptData | key: String via native Var converter slot+28 | boolean | PitchControlCurve, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString | [0x140bc1710](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.isMemoryManaged | 无 | boolean | PitchControlCurve, PitchControl, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.removeScriptData | key: String via native Var converter slot+28 | void | PitchControlCurve, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, ScriptDataUndoAction | [0x140bc13c0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.setPitch | pitch: double via Var converter; stored as float32 semitones | void | PitchControlCurve, PitchControl, PitchControlEditAction, PitchControlReorderEvent, PitchControlRangeEvent, NativeObjectPath, NoteGroup | [0x140bb4bc0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.setPoints | points: Var ARRAY<ARRAY<INT64 blick,DOUBLE value>>; value converts to float32, ordered/deduplicated by blick | void | PitchControlCurve, PitchControl, CurvePointPairs, PitchCurvePoints, AutomationTreeNode, PitchControlEditAction, PitchControlReorderEvent, PitchControlRangeEvent, NativeObjectPath, NoteGroup | [0x140bb4180](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.setPosition | position: int64 | void | PitchControlCurve, PitchControl, PitchControlEditAction, PitchControlReorderEvent, PitchControlRangeEvent, NativeObjectPath, NoteGroup | [0x140bb4f00](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlCurve.setScriptData | key: non-empty String via native Var converter slot+28, value: arbitrary native Var; copied directly, not restricted to JSON | void | PitchControlCurve, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, Var, ScriptDataUndoAction | [0x140bc1f10](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.clearScriptData | 无 | void | PitchControlPoint, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, ScriptDataUndoAction | [0x140bc0c40](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.clone | 无 | PitchControlPoint | PitchControlPoint, PitchControl, ModelWrapper, ModelHandle, Var | [0x140bb6b80](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.getIndexInParent | 无 | INT32 Var (tag1415C0F80); native 32-bit index plus environment base index | PitchControlPoint, PitchControl, NestedObject | [0x140bc25c0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.getParent | 无 | NestedObject\|null | PitchControlPoint, PitchControl, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.getPitch | 无 | DOUBLE Var from float32 semitones | PitchControlPoint, PitchControl | [0x140bb6720](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.getPosition | 无 | INT64 Var: group-local blick | PitchControlPoint, PitchControl | [0x140bb6950](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.getScriptData | key: String via native Var converter slot+28 | arbitrary native Var; absent key returns NULL1415C0ED0 | PitchControlPoint, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, Var | [0x140bc1aa0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.getScriptDataKeys | 无 | array:string | PitchControlPoint, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, VarArray | [0x140bc0f00](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.hasScriptData | key: String via native Var converter slot+28 | boolean | PitchControlPoint, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString | [0x140bc1710](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.isMemoryManaged | 无 | boolean | PitchControlPoint, PitchControl, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.isTemporary | 无 | boolean | PitchControlPoint, PitchControl | [0x140bb5e70](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.removeScriptData | key: String via native Var converter slot+28 | void | PitchControlPoint, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, ScriptDataUndoAction | [0x140bc13c0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.setPitch | pitch: double via Var converter; stored as float32 semitones | void | PitchControlPoint, PitchControl, PitchControlEditAction, PitchControlReorderEvent, PitchControlRangeEvent, NativeObjectPath, NoteGroup | [0x140bb60a0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.setPosition | position: int64 | void | PitchControlPoint, PitchControl, PitchControlEditAction, PitchControlReorderEvent, PitchControlRangeEvent, NativeObjectPath, NoteGroup | [0x140bb63e0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PitchControlPoint.setScriptData | key: non-empty String via native Var converter slot+28, value: arbitrary native Var; copied directly, not restricted to JSON | void | PitchControlPoint, PitchControl, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, Var, ScriptDataUndoAction | [0x140bc1f10](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| PlaybackControl.getParent | 无 | NestedObject wrapper or NULL | PlaybackControl, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| PlaybackControl.getPlayhead | 无 | double seconds | PlaybackControl, AudioOutputStream, SamplePositionInterface, AudioOutputStream, SamplePositionInterface | [0x140b954d0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| PlaybackControl.getStatus | 无 | String: playing/looping/stopped | PlaybackControl, JuceString | [0x140b95260](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| PlaybackControl.isMemoryManaged | 无 | bool | PlaybackControl, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| PlaybackControl.loop | begin: double-convertible seconds, end: double-convertible seconds | void | PlaybackControl, TimeAxis, Document, Project, PlaybackOperation, AudioOutputStream, SamplePositionInterface | [0x140b945c0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| PlaybackControl.pause | 无 | void | PlaybackControl, PlaybackOperation, Document, AudioOutputStream, SamplePositionInterface | [0x140b94b30](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| PlaybackControl.play | 无 | void | PlaybackControl, PlaybackOperation, Document, AudioOutputStream, SamplePositionInterface, PlaybackAudioWrapper, AudioSourceReset, AudioPositionReset, NativeAudioSession | [0x140b94d60](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| PlaybackControl.seek | position: double-convertible seconds | void | PlaybackControl, PlaybackOperation, Document, TimeAxis, AudioOutputStream, SamplePositionInterface, AudioSourceReset, AudioPositionReset | [0x140b94f90](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| PlaybackControl.stop | 无 | void | PlaybackControl, PlaybackOperation, Document, AudioOutputStream, SamplePositionInterface | [0x140b94900](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.addNoteGroup | group: NoteGroup owned wrapper, index: optional int-convertible Var; default-1 | int32 environment-base-adjusted insertion index | Project, NoteGroup, ProjectLibraryArray, LibraryGroupUndoAction, ModelCollectionOperation | [0x140b9fce0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.addTrack | track: Track owned wrapper | int32 environment-base-adjusted insertion index | Project, Track, ProjectTrackArray, TrackUndoAction, TrackCollectionOperation, TrackOrderOperation | [0x140b9f300](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.clearScriptData | 无 | void | Project, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc0c40](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getDuration | 无 | int64 blick | Project, Track, NoteGroupReference | [0x140ba0850](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getFileName | 无 | String | Project, JuceString | [0x140ba0a80](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getNoteGroup | index_or_UUID: numeric Var or String-convertible Var | NoteGroup wrapper or NULL | Project, NoteGroup, ProjectLibraryArray, JuceString | [0x140ba0280](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getNumNoteGroupsInLibrary | 无 | int32 | Project, ProjectLibraryArray | [0x140ba1140](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getNumTracks | 无 | int32 | Project, ProjectTrackArray | [0x140ba0f10](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getParent | 无 | NestedObject wrapper or NULL | Project, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getScriptData | key: String-convertible Var | Var or NULL | Project, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc1aa0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getScriptDataKeys | 无 | Array<String> | Project, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc0f00](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getTimeAxis | 无 | TimeAxis wrapper | Project, TimeAxis | [0x140ba0cd0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.getTrack | index: int-convertible Var; checked against track count | Track wrapper | Project, Track, ProjectTrackArray | [0x140ba0590](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.hasScriptData | key: String-convertible Var | bool | Project, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc1710](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.isMemoryManaged | 无 | bool | Project, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.newUndoRecord | 无 | void | Project, UndoManager | [0x140ba1370](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.removeNoteGroup | index: int-convertible Var; checked against library count | void | Project, NoteGroup, ProjectLibraryArray, LibraryGroupUndoAction, ModelCollectionOperation, Track, NoteGroupReference | [0x140b9fa40](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.removeScriptData | key: String-convertible Var | void | Project, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc13c0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.removeTrack | index: int-convertible Var; checked against track count | void | Project, Track, UndoManager, ProjectTrackArray, TrackUndoAction, TrackCollectionOperation, TrackOrderOperation | [0x140b9f060](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Project.setScriptData | key: nonempty String-convertible Var, value: Var | void | Project, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc1f10](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| RetakeList.clearScriptData | 无 | void | RetakeList, NestedObject, ScriptDataStore | [0x140bc0c40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.deleteTake | take_ID: int32 | void | RetakeList, RetakeRecord, RetakeInsertDeleteUndoAction, RetakeCollectionOperation, RetakeActiveOperation, RetakeActiveUndoAction | [0x140bb34d0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.generateTake | regenerate_duration: bool, regenerate_pitch: bool, regenerate_timbre: bool | int32_take_ID | RetakeList, RetakeRecord, RetakeInsertDeleteUndoAction, RetakeCollectionOperation | [0x140bb3720](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.getIndexInParent | 无 | int32_env_index_base_adjusted | RetakeList, NestedObject | [0x140bc25c0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.getNumTakes | 无 | int32 | RetakeList, RetakeRecord | [0x140bb39b0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.getParent | 无 | NestedObject_or_null | RetakeList, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.getScriptData | key: JUCE_String | native_Var_or_NULL_tag1415C0ED0_or_rare_VOID_tag1415C0CC0 | RetakeList, NestedObject, ScriptDataStore | [0x140bc1aa0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.getScriptDataKeys | 无 | native_ARRAY_of_STRING | RetakeList, NestedObject, ScriptDataStore | [0x140bc0f00](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.hasScriptData | key: JUCE_String | bool | RetakeList, NestedObject, ScriptDataStore | [0x140bc1710](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.isMemoryManaged | 无 | bool | RetakeList, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.removeScriptData | key: JUCE_String | void | RetakeList, NestedObject, ScriptDataStore | [0x140bc13c0](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.setActiveTake | take_ID: int32 | void | RetakeList, RetakeRecord, RetakeActiveUndoAction, RetakeActiveOperation, RetakeActiveUndoAction | [0x140bb3280](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| RetakeList.setScriptData | key: JUCE_String, value: native_Var | void | RetakeList, NestedObject, ScriptDataStore | [0x140bc1f10](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) |
| SV.blackKey | pitch: int32-convertible Var | bool | Var | [0x140b894a0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.blick2Quarter | blick: int64-convertible Var | double quarters | Var | [0x140b88680](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.blick2Seconds | blick: int64-convertible Var, bpm: double-convertible Var | double seconds | Var | [0x140b889f0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.blickRoundDiv | blick: int64-convertible Var, divisor: int64-convertible Var | int64 | Var | [0x140b88d70](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.blickRoundTo | blick: int64-convertible Var, interval: int64-convertible Var | int64 blick | Var | [0x140b88f40](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.create | type: String-convertible Var; factory selector, argument: optional Var; selector-dependent | OBJECT<ModelWrapper> | DynamicObject, ScriptEnvironment, ModelWrapper, ModelHandle, Note, Automation, NoteGroup, NoteGroupReference, VoiceParameters, TrackMixer, Track, TimeAxis, Project, PitchControlPoint, PitchControlCurve | [0x140bca680](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.finish | 无 | VOID | ScriptEnvironment | [0x140b86660](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.freq2Pitch | frequency: double-convertible Var; Hz | double semitones | Var | [0x140b89110](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.getComputedAttributesForGroup | reference: NoteGroupReference | ARRAY<computed note attributes> | NoteGroupReference, DynamicObject, VarArray, ComputedReferenceCache, ComputedAttributesResult | [0x140bc7cb0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.getComputedPitchForGroup | reference: NoteGroupReference, start: int64 project blick, step: int64 blick, count: int32 | ARRAY<double semitones or VOID> | NoteGroupReference, VarArray, ComputedPitchSampler, ComputedPitchResult | [0x140bc7670](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.getHostInfo | 无 | HostInfo | HostInfo | [0x140bc92a0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.getPhonemesForGroup | reference: NoteGroupReference | ARRAY<String> | NoteGroupReference, VarArray, JuceString, ComputedReferenceCache, ComputedPhonemesResult | [0x140bc8b80](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.getPlayback | 无 | PlaybackControl | PlaybackControl, Document, ModelWrapper, ModelHandle, ScriptEnvironment, Var | [0x140b86cb0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.getProject | 无 | Project | Project, Document, ModelWrapper, ModelHandle, ScriptEnvironment, Var | [0x140b867e0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.pitch2Freq | pitch: double-convertible Var; semitones | double Hz | Var | [0x140b892d0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.print | values: variadic Var[] | VOID | Var, JuceString, JuceArrayHeader, NativeOutputStream | [0x140b897b0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.quarter2Blick | quarters: Var; DOUBLE tag uses toDouble, other tags use toInt32 | int64 blick | Var | [0x140b88820](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.scaleNotes | 无 | ARRAY<String> | VarArray, JuceString, ScaleNameVector | [0x140bc3610](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.scaleTypes | 无 | ARRAY<String> | VarArray, JuceString, ScaleNameVector | [0x140bc3910](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.seconds2Blick | seconds: double-convertible Var, bpm: double-convertible Var | int64 blick | Var | [0x140b88bb0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| SV.setTimeout | delay: int32-convertible milliseconds, callback: native callable Var | VOID | TimerCallback, Var, ScriptEnvironment, SVNamespace | [0x140bc9e10](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.clearScriptData | 无 | VOID | ScriptableNestedObject, ScriptDataStore, Var | [0x140bc0c40](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.getIndexInParent | 无 | int32 | NestedObject, IndexProvider | [0x140bc25c0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.getParent | 无 | model OBJECT or NULL | NestedObject, IndexProvider, Var, ModelWrapper, ModelHandle | [0x140bc2a40](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.getScriptData | key: String-convertible Var | owned Var; absent key normally NULL1415C0ED0 | ScriptableNestedObject, ScriptDataStore, Var | [0x140bc1aa0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.getScriptDataKeys | 无 | ARRAY<String> | ScriptableNestedObject, ScriptDataStore, Var | [0x140bc0f00](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.hasScriptData | key: String-convertible Var | bool | ScriptableNestedObject, ScriptDataStore, Var | [0x140bc1710](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.isMemoryManaged | 无 | bool | NestedObject, IndexProvider | [0x140bc2810](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.removeScriptData | key: String-convertible Var | VOID | ScriptableNestedObject, ScriptDataStore, Var | [0x140bc13c0](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| ScriptableNestedObject.setScriptData | key: nonempty String-convertible Var, value: Var | VOID | ScriptableNestedObject, ScriptDataStore, Var | [0x140bc1f10](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) |
| TimeAxis.addMeasureMark | measure: int32 via native Var converter slot+10 (client int64-compatible input projection), numerator: int32 via native Var converter slot+10 (client int64-compatible input projection), denominator: int32 via native Var converter slot+10 (client int64-compatible input projection) | void | TimeAxis, MeasureMark, MeasureMarkSpliceAction, MeasureMarkChangeEvent, NativeObjectPath, MeasureMarkUpdateAction | [0x140ba1dc0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.addTempoMark | blick: int64, bpm: number | void | TimeAxis, TempoMark, TempoMarkSpliceAction, TempoMarkChangeEvent, NativeObjectPath, TempoMarkUpdateAction | [0x140ba22d0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.clearScriptData | 无 | void | TimeAxis, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, ScriptDataUndoAction | [0x140bc0c40](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.clone | 无 | TimeAxis | TimeAxis, TempoMark, MeasureMark, ModelWrapper, ModelHandle, Var | [0x140ba3a00](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getAllMeasureMarks | 无 | ARRAY<MeasureMark projection> | TimeAxis, MeasureMark | [0x140ba28a0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getAllTempoMarks | 无 | ARRAY<TempoMark projection> | TimeAxis, TempoMark | [0x140ba2560](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getBlickFromSeconds | seconds: number | int64 | TimeAxis, TempoMark | [0x140ba2be0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getMeasureAt | blick: int64 | int32 (native tag1415C0F80; client int64-compatible projection) | TimeAxis, MeasureMark | [0x140ba37b0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getMeasureMarkAt | measure: int32 via native Var converter slot+10 (client int64-compatible input projection) | MeasureMark projection | TimeAxis, MeasureMark | [0x140ba3550](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getMeasureMarkAtBlick | blick: int64 | MeasureMark projection | TimeAxis, MeasureMark | [0x140ba32e0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getParent | 无 | NestedObject\|null | TimeAxis, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getScriptData | key: String via native Var converter slot+28 | arbitrary native Var; absent key returns NULL1415C0ED0 | TimeAxis, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, Var | [0x140bc1aa0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getScriptDataKeys | 无 | array:string | TimeAxis, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, VarArray | [0x140bc0f00](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getSecondsFromBlick | blick: int64 | number | TimeAxis, TempoMark | [0x140ba2e30](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.getTempoMarkAt | blick: int64 | TempoMark projection | TimeAxis, TempoMark | [0x140ba3080](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.hasScriptData | key: String via native Var converter slot+28 | boolean | TimeAxis, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString | [0x140bc1710](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.isMemoryManaged | 无 | boolean | TimeAxis, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.removeMeasureMark | measure: int32 via native Var converter slot+10 (client int64-compatible input projection) | boolean | TimeAxis, MeasureMark, MeasureMarkSpliceAction, MeasureMarkChangeEvent, NativeObjectPath | [0x140ba1b70](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.removeScriptData | key: String via native Var converter slot+28 | void | TimeAxis, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, ScriptDataUndoAction | [0x140bc13c0](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.removeTempoMark | blick: int64 | boolean | TimeAxis, TempoMark, TempoMarkSpliceAction, TempoMarkChangeEvent, NativeObjectPath | [0x140ba2080](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| TimeAxis.setScriptData | key: non-empty String via native Var converter slot+28, value: arbitrary native Var; copied directly, not restricted to JSON | void | TimeAxis, ScriptableNestedObject, ScriptDataOwner, ScriptDataStore, ScriptDataNode, JuceString, Var, ScriptDataUndoAction | [0x140bc1f10](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) |
| Track.addGroupReference | reference: NoteGroupReference owned wrapper | int32 environment-base-adjusted insertion index | Track, NoteGroupReference, TrackReferenceArray, TrackReferenceUndoAction, ModelCollectionOperation | [0x140ba88d0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.clearScriptData | 无 | void | Track, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc0c40](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.clone | 无 | Track wrapper owning detached1568-byte copy | Track, NoteGroup, NoteGroupReference, TrackMixer | [0x140baa6d0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getDisplayColor | 无 | String hexadecimal packed color | Track, JuceString | [0x140baa1f0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getDisplayOrder | 无 | int32 environment-base-adjusted order | Track | [0x140ba9fb0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getDuration | 无 | int64 blick | Track, NoteGroupReference | [0x140ba9920](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getGroupReference | index: int-convertible Var; main index0 internally, extras1..N | NoteGroupReference wrapper | Track, NoteGroupReference, TrackReferenceArray | [0x140ba8f30](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getIndexInParent | 无 | int32 environment-base-adjusted index | Track, NestedObject, IndexProvider | [0x140bc25c0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getMixer | 无 | TrackMixer wrapper | Track, TrackMixer | [0x140ba83f0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getName | 无 | String | Track, JuceString | [0x140baa490](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getNumGroups | 无 | int32; extra count+1 | Track, TrackReferenceArray | [0x140ba9b50](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getParent | 无 | NestedObject wrapper or NULL | Track, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getScriptData | key: String-convertible Var | Var or NULL | Track, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc1aa0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.getScriptDataKeys | 无 | Array<String> | Track, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc0f00](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.hasScriptData | key: String-convertible Var | bool | Track, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc1710](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.isBounced | 无 | bool | Track | [0x140ba9d80](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.isMemoryManaged | 无 | bool | Track, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.removeGroupReference | index: int-convertible Var; main index refused | void | Track, NoteGroupReference, TrackReferenceArray, TrackReferenceUndoAction, ModelCollectionOperation | [0x140ba8630](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.removeScriptData | key: String-convertible Var | void | Track, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc13c0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.setBounced | bounced: bool-convertible Var | void | Track, TrackAppearanceOperation | [0x140ba9210](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.setDisplayColor | color: String-convertible Var parsed as hexadecimal | void | Track, JuceString, TrackNameColorUndoAction, TrackAppearanceOperation | [0x140ba9480](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.setName | name: String-convertible Var | void | Track, JuceString, UndoManager, TrackNameColorUndoAction, TrackAppearanceOperation | [0x140ba96f0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| Track.setScriptData | key: nonempty String-convertible Var, value: Var | void | Track, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc1f10](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.clearScriptData | 无 | void | TrackMixer, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc0c40](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.getFxParams | 无 | owned DynamicObject tree: room/postRoomEq/compressor/reverb; filters Array | TrackMixer, FxParameters, FxFilter, DynamicObject, VarArray | [0x140ba7750](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.getGainDecibel | 无 | double dB | TrackMixer | [0x140ba7bb0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.getIndexInParent | 无 | int32 environment-base-adjusted index | TrackMixer, NestedObject, IndexProvider | [0x140bc25c0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.getPan | 无 | double | TrackMixer | [0x140ba7980](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.getParent | 无 | NestedObject wrapper or NULL | TrackMixer, NestedObject | [0x140bc2a40](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.getScriptData | key: String-convertible Var | Var or NULL | TrackMixer, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc1aa0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.getScriptDataKeys | 无 | Array<String> | TrackMixer, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc0f00](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.hasScriptData | key: String-convertible Var | bool | TrackMixer, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode | [0x140bc1710](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.isMemoryManaged | 无 | bool | TrackMixer, NestedObject | [0x140bc2810](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.isMuted | 无 | bool | TrackMixer | [0x140ba7520](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.isSolo | 无 | bool | TrackMixer | [0x140ba72f0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.removeScriptData | key: String-convertible Var | void | TrackMixer, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc13c0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.setFxParams | parameters: sparse DynamicObject tree; eq.filters uses DynamicObject numeric-string keys, reverb.type int, dryWet key | void | TrackMixer, FxParameters, FxFilter, DynamicObject, MixerUndoAction, UndoManager, MixerGainFxOperation, MixerMuteSoloOperation, MixerPresetOperation | [0x140ba42a0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.setGainDecibel | value: double-convertible Var; native comparison/fmin bounds[-24,24] | void | TrackMixer, MixerUndoAction, UndoManager, MixerGainFxOperation, MixerMuteSoloOperation, MixerPresetOperation | [0x140ba7080](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.setMuted | value: bool-convertible Var | void | TrackMixer, MixerUndoAction, UndoManager, MixerGainFxOperation, MixerMuteSoloOperation, MixerPresetOperation | [0x140ba6bc0](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.setPan | value: double-convertible Var; native comparison/fmin bounds[-1,1] | void | TrackMixer, MixerUndoAction, UndoManager, MixerGainFxOperation, MixerMuteSoloOperation, MixerPresetOperation | [0x140ba6e10](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.setScriptData | key: nonempty String-convertible Var, value: Var | void | TrackMixer, ScriptDataStore, ScriptableNestedObject, Var, JuceString, ScriptDataOwner, ScriptDataNode, ScriptDataUndoAction | [0x140bc1f10](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |
| TrackMixer.setSolo | value: bool-convertible Var | void | TrackMixer, MixerUndoAction, UndoManager, MixerGainFxOperation, MixerMuteSoloOperation, MixerPresetOperation | [0x140ba6970](../captures/model-inventory-20261023/project-positive-completion-matrix.json) |

## AsyncModelNotification

native88B queued path/event descriptor；{'allocation_bytes': 88, 'primary_vtable': '0x1415B5918', 'undelivered_payload_policy': 'Only live-recipient7A4120 delivery transfers payload into synchronous D99CE0 for destruction. F50920 rejected enqueue,813800 queue clear without callback, or F50CB0 NULL-recipient skip release wrapper path/link but do not release payload+50. This is the verified native ownership omission, not invented RAII/cancellation cleanup.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | ModelChangeEvent prefix | owns recipient link; payload event is separate | captures/model-inventory-20261023/functions/0x140d99ce0.json; captures/model-inventory-20261023/functions/0x1407a41b0.json |
| path | 0x18 | NativeObjectPath | owns two moved vector buffers and path flags | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| payload | 0x50 | ModelChangeEvent* or concrete derived descriptor | transferred into wrapper for delivery; wrapper destructor does not delete payload | captures/model-inventory-20261023/functions/0x140d99ce0.json; captures/model-inventory-20261023/functions/0x1407a41b0.json |

**生命周期：** {'construct': 'D99CE0 async branch allocates88B, table1415B5918; deep-copies incoming path then moves its vectors into+18/+30, flags+48/+49; installs descriptor+50 and passes wrapper to F501E0', 'retain': 'queue recipient link attached by F501E0; original path consumed independently after dispatch branch', 'release': '7A41B0 destroys path selectors then indices, releases recipient link, frees wrapper if flags1; never destroys payload+50', 'invalidation': '7A4120 copies wrapper path and calls D99CE0 async0, which deletes payload after listeners; queued wrapper destructor leaves now-consumed pointer untouched', 'evidence': ['captures/model-inventory-20261023/functions/0x140d99ce0.json', 'captures/model-inventory-20261023/functions/0x1407a41b0.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json']}

- ModelChangeEvent：message prefix; callback slot F50CB0
- NativeObjectPath：owned inline path at18
- NotificationTargetLink：owned recipient link at10
- AsyncNotificationReceiver：recipient forwards payload to synchronous native dispatch

## AsyncNotificationReceiver

native16B asynchronous model-dispatch recipient；{'allocation_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | table1415B5870: dtor7A4240,callback7A4120 | static | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| master_link | 0x8 | NotificationTargetLink* or NULL | owns one link reference | captures/model-inventory-20261023/functions/0x140f501e0.json |

**生命周期：** {'construct': 'D99CE0 lazily allocates16B receiver,sets masterNULL, stores global14192F3C8', 'retain': 'global owns receiver allocation; queued messages own its weak-target link rather than receiver', 'release': '7A4240 sets link.targetNULL, releases masterlink, frees receiver if flags1', 'invalidation': 'F50CB0 first preserves message intoRDX then follows message+10.link+10.target; live receiver virtualslot1 receives(receiver,message);7A4120 RTTI-checks wrapper then copies path and transfers payload into synchronous D99CE0', 'evidence': ['captures/model-inventory-20261023/functions/0x140d99ce0.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json', 'captures/model-inventory-20261023/functions/0x1407a4120.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json']}

- NotificationTargetLink：owned master with borrowed backpointer
- AsyncModelNotification：RTTI-checked queued message input

## AudioBeatEvent

container_element；24-byte beat-event record;8-slot ownedvector; B44F30 populates quarter-note timing entries

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| blick | 0x0 | int64 blick | quarter-note grid705600000;B44F30 advances and records | captures/model-inventory-20261023/functions/0x140b44f30.json |
| sample_position | 0x8 | int64 samples | TimeAxis seconds(blick)*source.init_rate truncated | captures/model-inventory-20261023/functions/0x140b44f30.json |
| bar_boundary | 0x10 | uint8 boolean | TimeAxis measure-onset comparison for generated beat | captures/model-inventory-20261023/functions/0x140b44f30.json |

**生命周期：** {'construct': 'B456B0 zeros8elements', 'retain': 'ownedbyvector', 'release': '70F4D0 frees outer24-byte-stride PODvector backing only; no per-event owner/destructor', 'invalidation': 'position reset/disposal', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json']}


## AudioFormatRegistry

borrowed_registry_layout_view；{'minimum_access_bytes': 16, 'applicability': 'EC5E10 borrowed registry accesscontract; concrete registryallocation/registration state notasserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| formats | 0x0 | NativeAudioFormatInterface** | borrowed array ofborrowedformat receivers duringselection; no format orbacking owner transfer | captures/model-inventory-20261023/functions/0x140ec5e10.json |
| format_count | 0xc | int32 | selection snapshots end=begin+8*count | captures/model-inventory-20261023/functions/0x140ec5e10.json |

**生命周期：** {'construct': 'Externally provided registry; selectedmethod reads existingarray/count only', 'retain': 'EC5E10 reads registered formats without visible retain', 'release': 'No registry/format release in selectedconsumer; factory consumes relinquished inputstream withownershipflag1 and returnsreader', 'invalidation': 'registry rebuild/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140ec5e10.json']}

- NativeAudioFormatInterface：iterates count12 andselectedvirtualslots2/10
- NativeAudioFormatReaderReadView：returns selectedformat factory ownedreaderpointer

**范围与限制：**

- Concrete codec classes and registryconstruction/registration are external to selectedborrowed layout. No fullcodec/allocation ownership reconstruction asserted.

## AudioMetadataArrayElement

container_element；{'size_bytes': 16, 'element_stride_bytes': 4, 'applicability': 'JuceArrayHeader<4B POD> inside outer metadata array'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| data | 0x0 | 32-bit POD* | owns4B-stride trivial-element backing | captures/model-inventory-20261023/functions/0x14071d730.json |
| count | 0xc | int32 | cleared before freeing data; element semantics unresolved | captures/model-inventory-20261023/functions/0x14071d730.json |
| capacity | 0x8 | int32 | 70F110 grows backing when count+append exceeds capacity | captures/model-inventory-20261023/functions/0x14070f110.json |

**生命周期：** {'construct': '71BB90 zero-initializes16Bheader;70F110 appends sourcecount4B elements and incrementscount12, using capacity8', 'retain': 'owned by AudioRenderMetadata array8; entry stride16', 'release': '71D730 clears count then frees data; enclosing718CE0 frees outer array', 'invalidation': 'metadata disposal/move', 'evidence': ['captures/model-inventory-20261023/functions/0x14071d730.json', 'captures/model-inventory-20261023/functions/0x140718ce0.json']}


**语义未定：**

- 4B POD numerical interpretation; no payload object ownership implied.

## AudioOutputStream

native_class；{'size_bytes': 951680, 'vtable': '0x141595D00', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b5e640.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| source_rate | 0x14 | int32 sample rate; MOVD then CVTDQ2PD | scalar | captures/revalidation-20261018/playback-v1/static-v1/PLAYBACK_HEAD_NATIVE.json |
| position | 0x58 | int64 samples | scalar | sdk/backend/live/sv_layout.h:3024 |
| render_seek_lock | 0x78 | atomic int32 spinlock | B52770/B52DD0 CAS0->1,exchange0;distinct producerlock116 | sdk/backend/live/sv_layout.h:3024 |
| init_context | 0x8 | NativeAudioSession* | borrowed; transitive owner unresolved | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52c20.json |
| block_size | 0x10 | int32 | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52dd0.json |
| exclude_selected_track | 0x18 | uint8 | B53360 reads onlybyte24; whennonzero skips track matching borrowedpointer32 | sdk/backend/live/sv_layout.h:3108 |
| audio_layout | 0x28 | int32 selector | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140746770.json |
| prepared | 0x2c | uint8 flag | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140746770.json |
| direct_processing | 0x2d | uint8 boolean | B52770 nonzero selectsdirectpoolprocessing instead ofreadyqueue | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140746700.json |
| active | 0x50 | uint8 flag | scalar; temporarily cleared while seeking | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52dd0.json |
| block_index | 0x60 | int32 quotient(position/blocksize) | scalar; interlocked exchange | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52dd0.json |
| source_reset | 0x74190 | AudioSourceReset | embedded | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52dd0.json |
| position_reset | 0xe8490 | AudioPositionReset | embedded | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52dd0.json |
| queue_drain_lock | 0x74 | int32 atomic spin lock | embedded synchronization scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json |
| drained_block_index | 0x64 | int32 | interlocked copy of block_index+60 after drain | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json |
| render_slots_A | 0x130 | AudioRenderSlot[128]; stride3200 | embedded fixed array; destructor ehvec_dtor(base,3200,128,7498F0) | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json |
| render_slots_B | 0x74418 | AudioRenderSlot[128]; stride3200 | embedded fixed array; destructor ehvec_dtor(base,3200,128,7498F0) | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json |
| worker_client | 0x30 | NativeTimeSliceClient | secondary16B client;deadline56, borrowedregistration | captures/model-inventory-20261023/functions/0x140b53080.json |
| flag70 | 0x70 | uint8 | scalar; ctor1 | captures/model-inventory-20261023/functions/0x140b53080.json |
| lookahead_blocks | 0x120 | int32 | ctor4 thenmax(preference,2) | captures/model-inventory-20261023/functions/0x140b53080.json |
| async_update | 0x40 | NativeAsyncUpdateState | embedded; derivedcallbackvt141595CD0 | captures/model-inventory-20261023/functions/0x140b53080.json |
| queue_A | 0x80 | AudioQueueState | embedded80-byte queue root | captures/model-inventory-20261023/functions/0x140b53080.json |
| queue_B | 0xd0 | AudioQueueState | embedded80-byte queue root | captures/model-inventory-20261023/functions/0x140b53080.json |
| excluded_track | 0x20 | Track* | borrowed filterkey; consulted onlywhen byte24!=0 | captures/model-inventory-20261023/functions/0x140b53360.json |
| state104 | 0x68 | int32 | render/seek clear0;logical meaning beyondselected resets unspecified | captures/model-inventory-20261023/functions/0x140b52770.json |
| underrun_frames | 0x6c | int32 frames | accumulates missingframes; optionalcatchup advancesposition andconsumes skippedblocks | captures/model-inventory-20261023/functions/0x140b52770.json |

**生命周期：** {'construct': 'B53080(this,config) stores borrowed config+8, blocksize fromconfig+1A4, sample rate from+1A8; constructs bothcyclicqueues via746B00, mainrenderpoolB62A00, embeddedsourceB3F740 andpositionB456B0; registers listener+30', 'retain': 'borrowed dependency;B52290 captures generation100, createspacket before producerlock116, publishes toreadyqueue128 only if samegeneration andactive80; successful enqueue clears localowner/incrementsgeneration. Stale/stopped/failed enqueue destroys localpacket. Retiredqueue208 drained underlock', 'release': '746920 invokesB52EA0 then optionally frees. B52EA0 deregisters listener+30, clearsactive, drainsqueues, destroys embedded objects/buffers, frees cyclic queue buffers, cancels async message pendingflag and releases message reference at+40/+48', 'invalidation': 'audio reinitialization/document disposal', 'evidence': ['captures/revalidation-20261018/playback-v1/static-v1/PLAYBACK_HEAD_NATIVE.json', 'sdk/backend/live/sv_layout.h:3020', 'captures/model-inventory-20261023/functions/0x140746920.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52c20.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52dd0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140746770.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140746700.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json', 'captures/model-inventory-20261023/functions/0x140b53080.json']}

- SamplePositionInterface：source field points to stream
- AudioRenderSlot：two embedded128-element arrays
- AudioQueueNode：owns two cyclic packet queues
- NativeAsyncUpdateState：embedded at+40; stream callbacktable141595CD0
- NativeAudioWorker：borrows global14191D0F0 worker; registers secondarylistener+30
- AudioQueueState：two embedded queue roots+80/+D0
- NativeTimeSliceClient：secondaryclient48 withdeadline56

**范围与限制：**

- B53360 readiness retry has no generation/cancel/deadline check; publication gate runs only after packet creation returns. No bounded cancellation/completion claim.
- B52770 ignores retiredqueue enqueue failure; 746D60 does not consume its input on failure, so that branch has no visible payload cleanup. Underrunskip directly advances queue readindices without popping/destroying skipped packets. These are observed cleanup limitations, not inferred ownership guarantees.

## AudioPositionReset

native_class；stream+0xE8490 embedded audio interface; vtable141595A48

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| position | 0x8 | int64 samples | scalar; seek interlocked exchange | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b455b0.json |
| beat_count | 0xa0 | int32 | atomic populated-event count;B44F30 increments per generated timingevent | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b455b0.json |
| enabled10 | 0x10 | uint8 | ctor1; enclosing stream B52C20/B53EB0 overwrite from external setting predicate; B53EB0 returns priorbyte | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json |
| project | 0x18 | Project* | borrowed | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json |
| time_axis_copy | 0x20 | TimeAxis | embedded ownedcopy fromProject+48 | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json |
| beat_events_begin | 0x88 | AudioBeatEvent* | ownedvectorstorage; elementstride24; ctorensures8elements | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json |
| beat_events_end | 0x90 | AudioBeatEvent* | onepastused | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json |
| beat_events_capacity | 0x98 | AudioBeatEvent* | onepastcapacity | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json |
| init_rate | 0xa8 | double | constructorinput; native sourceinit inputs not certifiedas publicABI | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json |
| event_spinlock | 0x14 | atomic int32 | CAS0->1 around beat generation; release exchange0 | captures/model-inventory-20261023/functions/0x140b45140.json |
| target_frequency | 0xb0 | double | beat frequency selected by bar-boundary flag | captures/model-inventory-20261023/functions/0x140b45140.json |
| smoothed_frequency | 0xb8 | double | starts target*2.5; one-pole interpolation towards target | captures/model-inventory-20261023/functions/0x140b45140.json |
| attack_state | 0xc0 | double | beat resets0; recurrence coefficient*state+1-coefficient | captures/model-inventory-20261023/functions/0x140b45140.json |
| decay_state | 0xc8 | double | beat resets enabled?1.0:0.0; multiplied by decay coefficient per sample | captures/model-inventory-20261023/functions/0x140b45140.json |
| phase | 0xd0 | double | beat resets0; accumulates2*pi*frequency/sample_rate and wraps2*pi | captures/model-inventory-20261023/functions/0x140b45140.json |
| attack_coefficient | 0xd8 | double | per-sample attack recurrence multiplier | captures/model-inventory-20261023/functions/0x140b45140.json |
| decay_coefficient | 0xe0 | double | per-sample amplitude decay multiplier | captures/model-inventory-20261023/functions/0x140b45140.json |
| frequency_coefficient | 0xe8 | double | per-sample frequency interpolation multiplier | captures/model-inventory-20261023/functions/0x140b45140.json |

**生命周期：** {'construct': 'B456B0 initializesposition/flags, borrowsProject, copiesembeddedTimeAxis, creates8zero24-byte beat-event elements, initializeshistory/coefficient fields thenB44F30', 'retain': 'borrowed embedded interface', 'release': 'streamB52EA0 frees beatvector backing through70F4D0 then destroys copiedTimeAxis through70AA70; borrowed Project not released;744860 independently confirms beat-vector/TimeAxis cleanup and optional delete(flags1)', 'invalidation': 'stream disposal', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b455b0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b45500.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b456b0.json']}

- AudioBeatEvent：owns8-slot POD event vector; renderer consumes front by24-byte compaction
- AudioSourceChannelInfo：borrows output descriptor and adds metronome signal to at most2channels

## AudioProcessorBulkStateB

embedded_value；319124B inline state consumed by selected processing

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | table14122C3B8* | static | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| owns_allocation | 0x8 | uint8 | embedded0; containing handle cleanup tests thisflag | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| parameters | 0x10 | float32[6] | scalarconfiguration inputs consumed byfloat/double arithmetic; no friendlyalgorithm names | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| current_parameters | 0x28 | float32[3] | per-block floatinterpolation state; firstfloat sentinel | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| coefficient_dirty | 0x34 | uint8 | setupbranch1 rebuilds8coefficient records thenclearsflag | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| parameters_dirty | 0x35 | uint8 | setupbranch1 rebuilds currentparameters thenclearsflag | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| stereo_ring_state | 0x38 | AudioProcessorStereoRingState | inline38440B, ownsnoallocation; helper1EDA70 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| coefficient_records | 0x123dc | float32[8][6] | 8inline24Brecords: first2floatshistory, remaining4floatcoefficients; no ownedpointers | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_cursor_0 | 0x9660 | uint32 | increments/wraps at977 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_samples_0 | 0x9664 | float32[977] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_cursor_1 | 0xa5a8 | uint32 | increments/wraps at1172 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_samples_1 | 0xa5ac | float32[1172] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_cursor_2 | 0xb7fc | uint32 | increments/wraps at1517 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_samples_2 | 0xb800 | float32[1517] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_cursor_3 | 0xcfb4 | uint32 | increments/wraps at1312 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_samples_3 | 0xcfb8 | float32[1312] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_cursor_4 | 0xe438 | uint32 | increments/wraps at1099 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_samples_4 | 0xe43c | float32[1099] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_cursor_5 | 0xf568 | uint32 | increments/wraps at1406 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_samples_5 | 0xf56c | float32[1406] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_cursor_6 | 0x10b64 | uint32 | increments/wraps at646 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_samples_6 | 0x10b68 | float32[646] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_cursor_7 | 0x11580 | uint32 | increments/wraps at918 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| small_samples_7 | 0x11584 | float32[918] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_cursor_0 | 0x1249c | uint32 | increments/wraps at6373 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_samples_0 | 0x124a0 | float32[6373] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_cursor_1 | 0x18834 | uint32 | increments/wraps at8927 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_samples_1 | 0x18838 | float32[8927] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_cursor_2 | 0x213b4 | uint32 | increments/wraps at4619 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_samples_2 | 0x213b8 | float32[4619] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_cursor_3 | 0x25be4 | uint32 | increments/wraps at11019 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_samples_3 | 0x25be8 | float32[11019] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_cursor_4 | 0x30814 | uint32 | increments/wraps at7287 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_samples_4 | 0x30818 | float32[7287] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_cursor_5 | 0x379f4 | uint32 | increments/wraps at7825 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_samples_5 | 0x379f8 | float32[7825] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_cursor_6 | 0x3f43c | uint32 | increments/wraps at5354 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_samples_6 | 0x3f440 | float32[5354] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_cursor_7 | 0x447e8 | uint32 | increments/wraps at9642 | captures/model-inventory-20261023/functions/0x1401ebc70.json |
| large_samples_7 | 0x447ec | float32[9642] | inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary | captures/model-inventory-20261023/functions/0x1401ebc70.json |

**生命周期：** {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in evidence', 'retain': 'Allstate/ringsinline; no nestedheap allocation/free inselectedconstructor/reset/processing.', 'release': 'containing processor disposal; no nested allocation owner in this inline state', 'invalidation': 'containing processor disposal or reset', 'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json', 'captures/model-inventory-20261023/functions/0x1401e8bc0.json', 'captures/model-inventory-20261023/functions/0x1401e85d0.json']}

- AudioProcessorStereoRingState：embedded at56

**范围与限制：**

- Bytes9..15 and54..55 have no selected member access.
- End319124 mapsprocessor473876; nextvectorstarts473880, leaving4B parentgap.

## AudioProcessorCoefficientState

embedded_value；Observed216B coefficient storage/access extent beginning StageA+0x24; normalized_0/1/2 offsets120/136/152 are relative to coefficient receiver, not StageA or containing processor.

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| input_coefficients | 0x0 | float32[15] | three5-float input sets read by1D9180 | captures/model-inventory-20261023/functions/0x1401d9180.json |
| normalized_0 | 0x78 | float32[4] | 1D9180 computes double-precision rational normalization then converts/stores packedfloat32; output clears when denominator<=1e-5 | captures/model-inventory-20261023/functions/0x1401d9180.json |
| normalized_1 | 0x88 | float32[4] | 1D9180 computes double-precision rational normalization then converts/stores packedfloat32; output clears when denominator<=1e-5 | captures/model-inventory-20261023/functions/0x1401d9180.json |
| normalized_2 | 0x98 | float32[4] | 1D9180 computes double-precision rational normalization then converts/stores packedfloat32; output clears when denominator<=1e-5 | captures/model-inventory-20261023/functions/0x1401d9180.json |
| processing_coefficients | 0x3c | float32[15] | second15-coefficient set consumed by scalar/SIMD float operations | captures/model-inventory-20261023/functions/0x1401dc720.json |
| initialization_coefficients_0 | 0xa8 | float32[4] | remaining12 initialization coefficients consumed by1DC720; constructorzeroes storage | captures/model-inventory-20261023/functions/0x1401dc720.json; captures/model-inventory-20261023/functions/0x1401d8ed0.json |
| initialization_coefficients_1 | 0xb8 | float32[4] | remaining12 initialization coefficients consumed by1DC720; constructorzeroes storage | captures/model-inventory-20261023/functions/0x1401dc720.json; captures/model-inventory-20261023/functions/0x1401d8ed0.json |
| initialization_coefficients_2 | 0xc8 | float32[4] | remaining12 initialization coefficients consumed by1DC720; constructorzeroes storage | captures/model-inventory-20261023/functions/0x1401dc720.json; captures/model-inventory-20261023/functions/0x1401d8ed0.json |

**生命周期：** {'construct': 'StageA ctor fills constants at+36 and invokes1D9180(this+36)', 'retain': 'embedded scalar state; no allocations', 'release': 'no owner release in1D9180', 'invalidation': 'containing stage disposal/reinitialization', 'evidence': ['captures/model-inventory-20261023/functions/0x1401d9180.json', 'captures/model-inventory-20261023/functions/0x1401d8ed0.json']}


**语义未定：**

- Coefficient algorithm/friendly parameter names.

## AudioProcessorFilterState

embedded_value；node136 embedded+28; coefficient/process body1E7AF0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| type | 0x0 | uint8 | selects coefficient formula branch0..3 | captures/model-inventory-20261023/functions/0x1401e7af0.json |
| mode | 0x1 | uint8 | selects formula normalization branch1/2/3; not a boolean enable flag | captures/model-inventory-20261023/functions/0x1401e7af0.json |
| normalized_input | 0x4 | float32 | parameter consumed by coefficient calculation | captures/model-inventory-20261023/functions/0x1401e7af0.json |
| second_parameter | 0x8 | float32 | scalar input; formula compares with-60 | captures/model-inventory-20261023/functions/0x1401e7af0.json |
| third_parameter | 0xc | float32 | scalar input; formula clamps0.01..100 | captures/model-inventory-20261023/functions/0x1401e7af0.json |
| dirty | 0x10 | uint8 boolean | coefficient calculation whennonzero then clears0 | captures/model-inventory-20261023/functions/0x1401e7af0.json |
| coefficient_pairs | 0x14 | float32[12] | six interleaved computed/previous scalar pairs; ramps old->new whenframecountnonzero | captures/model-inventory-20261023/functions/0x1401e7af0.json |
| delay_state | 0x44 | float32[8] | two4-float state blocks used for four-lane sample processing | captures/model-inventory-20261023/functions/0x1401e7af0.json |
| state100 | 0x64 | uint8 | 1E6DF0 checks1 before parameter change; initializer0 | captures/model-inventory-20261023/functions/0x1401e6df0.json |

**生命周期：** {'construct': '1E82B0 initializes embedded filterstate;1E6490 sets supplied parameters', 'retain': 'embedded scalar-only state; no independent allocation/refcount', 'release': 'node nativefree; processing1E7AF0 performs no allocation/release', 'invalidation': 'hashnode removal/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401e7af0.json', 'captures/model-inventory-20261023/functions/0x1401e82b0.json', 'captures/model-inventory-20261023/functions/0x1401e6490.json']}


**语义未定：**

- Friendly parameter names remain unspecified; scalar widths and selected processing are established.

**范围与限制：**

- No observed members in alignment gaps2..3/17..19 or node allocation tail129..135.

## AudioProcessorFlatStateA

embedded_value；153720B inline state consumed by selected processing

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| owns_allocation | 0x0 | uint8 | embedded0; containing handle cleanup testsflag | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| sample_rate | 0x4 | uint32 | 48000constructor; used inactualpow/timeconstant calculation | captures/model-inventory-20261023/functions/0x1401ddf80.json |
| four_lane_ring_state | 0x10 | AudioProcessorFourLaneRingState | inline153648B; helper1DE320 | captures/model-inventory-20261023/functions/0x1401ddf80.json |
| time_parameter | 0x25840 | float64 | actualMULSD with samplerate before reciprocal/exponent computation; omittedbypseudocode | captures/model-inventory-20261023/functions/0x1401ddf80.json |
| decay | 0x25848 | float64 | lazycomputedboundeddecay; sentinel-6666666.5 | captures/model-inventory-20261023/functions/0x1401ddf80.json |
| energy_state | 0x25850 | float64 | double recurrence from maximum squaredfourlane input | captures/model-inventory-20261023/functions/0x1401ddf80.json |
| target_level | 0x25858 | float32 | computed targetfloat level | captures/model-inventory-20261023/functions/0x1401ddf80.json |
| current_level | 0x2585c | float32 | smoothedlevel, scalarfloatgain appliedtooutput | captures/model-inventory-20261023/functions/0x1401ddf80.json |
| shape_parameters | 0x25860 | float32[3] | SUBSS/DIVSS andpiecewise float arithmetic; pseudocodeomitsarguments | captures/model-inventory-20261023/functions/0x1401ddf80.json |
| time_parameters | 0x2586c | float32[2] | SETNB produces0/1 index; actualMOVSS indexedfieldread | captures/model-inventory-20261023/functions/0x1401ddf80.json |

**生命周期：** {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in evidence', 'retain': 'Allstateinline; no nestedheap owner inselectedpaths.', 'release': 'containing processor disposal; no nested allocation owner in this inline state', 'invalidation': 'containing processor disposal or reset', 'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json', 'captures/model-inventory-20261023/functions/0x1401e85d0.json', 'captures/model-inventory-20261023/functions/0x1401e8bc0.json']}

- AudioProcessorFourLaneRingState：embedded at16

**范围与限制：**

- Bytes8..15 and153716..153719 have no selectedmember access.

## AudioProcessorFourLaneRingState

embedded_value；153648B inline state consumed by selected processing

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| cursor | 0x0 | uint32 | increments/wraps at9601 | captures/model-inventory-20261023/functions/0x1401de320.json |
| target | 0x8 | float64 | desired ringposition | captures/model-inventory-20261023/functions/0x1401de320.json |
| current | 0x10 | float64 | interpolated position; sentinel-6.66e68 | captures/model-inventory-20261023/functions/0x1401de320.json |
| step | 0x18 | float64 | maximum-position interpolation step | captures/model-inventory-20261023/functions/0x1401de320.json |
| samples | 0x20 | float32[9601][4] | inlinefixedcapacity ring; typedfloat read/write/interpolation | captures/model-inventory-20261023/functions/0x1401de320.json |

**生命周期：** {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in evidence', 'retain': 'Inline ring storage only; no heap owner.', 'release': 'containing processor disposal; no nested allocation owner in this inline state', 'invalidation': 'containing processor disposal or reset', 'evidence': ['captures/model-inventory-20261023/functions/0x1401de320.json']}


**范围与限制：**

- Bytes4..7 unaccessed inselected constructor/reset/processing; no padding meaning inferred.

## AudioProcessorIndex

container；64-byte native hash-index header family; ctor1ECD70 sentinel80B, 1DD460 sentinel32B,1E7820 sentinel136B; payload type varies by specialization

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| max_load_factor | 0x0 | float32 | constructor bits1065353216=1.0 | captures/model-inventory-20261023/functions/0x1401ecd70.json |
| sentinel | 0x8 | native doubly-linked sentinel node* | owned specialization-specific allocation:80B(primaryprocessor), 32B(stageA),136B(stageC); next/prev self; payload not initialized | captures/model-inventory-20261023/functions/0x1401ecd70.json |
| size | 0x10 | uint64 | constructor0 | captures/model-inventory-20261023/functions/0x1401ecd70.json |
| bucket_begin | 0x18 | native node pointer array* | owned128-byte allocation;16 pointers initiallysentinel | captures/model-inventory-20261023/functions/0x1401ecd70.json |
| bucket_end | 0x20 | native node pointer array* | onepast16pointers | captures/model-inventory-20261023/functions/0x1401ecd70.json |
| bucket_capacity | 0x28 | native node pointer array* | onepastallocated16pointers | captures/model-inventory-20261023/functions/0x1401ecd70.json |
| mask | 0x30 | uint64 | constructor7 | captures/model-inventory-20261023/functions/0x1401ecd70.json |
| bucket_count | 0x38 | uint64 | constructor8;2pointer slots perbucket | captures/model-inventory-20261023/functions/0x1401ecd70.json |

**生命周期：** {'construct': '1ECD70 allocates linked sentinel and initial bucket vector', 'retain': 'owned by containing processor', 'release': 'Specialized containing destructors freebucket vector, break linkedlist at sentinel.previous.next, freeeachnode then sentinel;32Bvariant also frees node+24 payload,80B/136Bvariants have no nestedpayload cleanup', 'invalidation': 'rehash/mutation/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401ecd70.json', 'captures/model-inventory-20261023/functions/0x1401dd460.json', 'captures/model-inventory-20261023/functions/0x1401e7820.json', 'captures/model-inventory-20261023/functions/0x1401dd260.json', 'captures/model-inventory-20261023/functions/0x1401e79e0.json', 'captures/model-inventory-20261023/functions/0x1401ed120.json']}

- AudioProcessorIndexNode32：owns 32B-node specialization
- AudioProcessorIndexNode80：owns 80B-node specialization
- AudioProcessorIndexNode136：owns 136B-node specialization

**范围与限制：**

- 32/80/136B specializations established for selected constructor/setup/processing/erase/destructor paths; sentinel payload is not initialized as a real node.

## AudioProcessorIndexNode136

container_element；136-byte linked hash-index node; specialization ctor1E7820

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next | 0x0 | same-specialization node* | linked nonowning edge; header owns nodes | captures/model-inventory-20261023/functions/0x1401e79e0.json |
| previous | 0x8 | same-specialization node* | linked nonowning edge; sentinel initializes self | captures/model-inventory-20261023/functions/0x1401e7820.json |
| key | 0x10 | uint32 handle | 1E6490 returns key;1E6DF0 hashes/searches same4bytes | captures/model-inventory-20261023/functions/0x1401e6df0.json |
| input_value | 0x18 | float32 | 1E6490 stores supplied firstscalar | captures/model-inventory-20261023/functions/0x1401e6490.json |
| type | 0x1c | uint8 | 1E6490 stores supplied mode byte | captures/model-inventory-20261023/functions/0x1401e6490.json |
| mode | 0x1d | uint8 | 1E6DF0 stores supplied state and marks dirty on change | captures/model-inventory-20261023/functions/0x1401e6df0.json |
| normalized_input | 0x20 | float32 | clamped firstscalar/(0.5*stage.sample_rate), bounds0.001..0.999 | captures/model-inventory-20261023/functions/0x1401e6490.json |
| second_parameter | 0x24 | float32 | 1E6490 stores supplied secondscalar | captures/model-inventory-20261023/functions/0x1401e6490.json |
| third_parameter | 0x28 | float32 | 1E6490 stores max(supplied thirdscalar,0.01) | captures/model-inventory-20261023/functions/0x1401e6490.json |
| dirty | 0x2c | uint8 boolean | OR of changed mode/scalars/enabled | captures/model-inventory-20261023/functions/0x1401e6490.json |
| state128 | 0x80 | uint8 | 1E6DF0 rejects state1 before update; semantic role unresolved | captures/model-inventory-20261023/functions/0x1401e6df0.json |
| identifier_copy | 0x14 | uint32 | insertion copies supplied uint32 candidateidentifier | captures/model-inventory-20261023/functions/0x1401e82b0.json |
| filter_state | 0x1c | AudioProcessorFilterState | embedded scalar-only coefficients/delaystate | captures/model-inventory-20261023/functions/0x1401e82b0.json |

**生命周期：** {'construct': '1E82B0 allocates136B node, initializes uint32key/identifier andfilterstate, inserts inbucket/linkedlist; returns node+inserted flag via callerresult', 'retain': 'index owns sentinel and linked value nodes', 'release': 'specialized containing destructor frees linked nodes then sentinel', 'invalidation': 'hash erasure/rehash/index disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401e7820.json', 'captures/model-inventory-20261023/functions/0x1401e79e0.json', 'captures/model-inventory-20261023/functions/0x1401e6490.json', 'captures/model-inventory-20261023/functions/0x1401e6df0.json', 'captures/model-inventory-20261023/functions/0x1401e82b0.json', 'captures/model-inventory-20261023/functions/0x1401e7af0.json']}

- AudioProcessorFilterState：embedded at+1C

**语义未定：**

- Friendly filter parameter names beyond observed arithmetic and mode are unspecified.

**范围与限制：**

- No observed members in natural alignment gaps30..31/45..47 or allocation tail129..135; no padding semantics inferred.

## AudioProcessorIndexNode32

container_element；32-byte linked hash-index node; specialization ctor1DD460

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next | 0x0 | same-specialization node* | linked nonowning edge; header owns nodes | captures/model-inventory-20261023/functions/0x1401dd260.json |
| previous | 0x8 | same-specialization node* | linked nonowning edge; sentinel initializes self | captures/model-inventory-20261023/functions/0x1401dd460.json |
| payload | 0x18 | AudioProcessorNode32Payload* or NULL | exclusive866224B allocation; initializedNULL at insertion; setup allocates/replaces; erase/destruction frees | captures/model-inventory-20261023/functions/0x1401dd260.json; captures/model-inventory-20261023/functions/0x1401dd5d0.json; captures/model-inventory-20261023/functions/0x1401d93f0.json; captures/model-inventory-20261023/functions/0x1401d9970.json |
| key | 0x10 | uint32 | four-byte key copied/hashed/compared; not a pointer | captures/model-inventory-20261023/functions/0x1401dd5d0.json; captures/model-inventory-20261023/functions/0x1401d98c0.json |

**生命周期：** {'construct': '1DD5D0 finds uint32key or allocates32B, initializeskey16/payload24=NULL, links node and updatesbucket endpoints/count; returns {node*,insertedbyte} throughcallerresult', 'retain': 'index owns node; node owns payload24; sentinel has uninitialized payload and is freed separately', 'release': '1D9970 removes matchingnode, frees payload24 ifnonNULL then node;1DD260/1D9AC0 clear all real nodes before sentinel', 'invalidation': 'erase/clear/disposal; rehash relinks but does not itself invalidate allocation', 'evidence': ['captures/model-inventory-20261023/functions/0x1401dd5d0.json', 'captures/model-inventory-20261023/functions/0x1401d9970.json', 'captures/model-inventory-20261023/functions/0x1401dd260.json', 'captures/model-inventory-20261023/functions/0x1401d9ac0.json']}

- AudioProcessorNode32Payload：exclusive payload24; real nodes only

## AudioProcessorIndexNode80

container_element；80-byte linked hash-index node; specialization ctor1ECD70

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next | 0x0 | same-specialization node* | linked nonowning edge; header owns nodes | captures/model-inventory-20261023/functions/0x1401ed120.json |
| previous | 0x8 | same-specialization node* | linked nonowning edge; sentinel initializes self | captures/model-inventory-20261023/functions/0x1401ecd70.json |
| key | 0x10 | uint32 | four-byte FNV-key input; copied and compared | captures/model-inventory-20261023/functions/0x1401ed380.json; captures/model-inventory-20261023/functions/0x1401e90f0.json |
| parameters | 0x18 | float32[3] | three scalar coordinates consumed by scalar/SIMD float subtraction | captures/model-inventory-20261023/functions/0x1401e8fb0.json; captures/model-inventory-20261023/functions/0x1401e98b0.json; captures/model-inventory-20261023/functions/0x1401eb570.json |
| dirty | 0x24 | uint8 | insertion initializes1 afterzeroingDWORD36 | captures/model-inventory-20261023/functions/0x1401ed380.json |
| linear_level | 0x44 | float32 | insertion1.0; setup converts supplied level; getter threshold/log conversion | captures/model-inventory-20261023/functions/0x1401ed380.json; captures/model-inventory-20261023/functions/0x1401e9a70.json; captures/model-inventory-20261023/functions/0x1401e9c80.json |
| direction | 0x28 | float32[3] | computed normalized parameter difference; first two stored by64-bit SIMD move | captures/model-inventory-20261023/functions/0x1401eb570.json |
| smoothed_direction | 0x34 | float32[3] | per-sample interpolation state; firstfloat sentinel -6666666.5 | captures/model-inventory-20261023/functions/0x1401eb570.json |
| direction_step | 0x40 | float32 | maximum-component interpolation step | captures/model-inventory-20261023/functions/0x1401eb570.json |
| smoothed_level | 0x48 | float32 | per-sample interpolation state; sentinel -6666666.5 | captures/model-inventory-20261023/functions/0x1401eb570.json |
| level_step | 0x4c | float32 | level interpolation step | captures/model-inventory-20261023/functions/0x1401eb570.json |

**生命周期：** {'construct': '1ED380 finds uint32key or allocates80B, initializeskey16 and20..79 inline state, inserts list/buckets and returns {node*,insertedbyte}', 'retain': 'index owns node; selected80B construction/destruction contains no nested owning pointer', 'release': '1ECF30 frees erased node range and repairs endpoints/size;1ED120 frees remainingnodes andsentinel', 'invalidation': 'erase/clear/disposal; rehash relinks existing nodes', 'evidence': ['captures/model-inventory-20261023/functions/0x1401ed380.json', 'captures/model-inventory-20261023/functions/0x1401ecf30.json', 'captures/model-inventory-20261023/functions/0x1401ed120.json']}


**范围与限制：**

- Bytes20..23 and37..39 initializedzero but not read as members in verified selected insertion/setup/processing/destruction; do not invent padding semantics.

## AudioProcessorInlineBlock

embedded_value；23400B inline processor state; no separate allocation

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| ring_cursor | 0x0 | uint32 | uint32 writecursor; increments and wraps1455slots | captures/model-inventory-20261023/functions/0x1401da620.json; captures/model-inventory-20261023/functions/0x1401ddd40.json |
| target_position | 0x8 | float64 | double interpolation target; configurationclamps to1454 | captures/model-inventory-20261023/functions/0x1401da620.json; captures/model-inventory-20261023/functions/0x1401ddd40.json |
| ring | 0x20 | float32[1455][4] | inline23280B ring; fourlane write/read andlinear interpolation; noheapowner | captures/model-inventory-20261023/functions/0x1401da620.json; captures/model-inventory-20261023/functions/0x1401ddd40.json |
| distance | 0x5b10 | float32 | length of three-coordinate difference | captures/model-inventory-20261023/functions/0x1401da620.json |
| parameters | 0x5b14 | float32[4] | computed vector parameter values | captures/model-inventory-20261023/functions/0x1401da620.json |
| direction | 0x5b24 | float32[3] | normalized coordinate difference | captures/model-inventory-20261023/functions/0x1401da620.json |
| randomized_parameters | 0x5b40 | float32[4] | four computed scalar/SIMD float components; no semantic algorithm name | captures/model-inventory-20261023/functions/0x1401da620.json |
| flag | 0x5b64 | uint8 | copied fromStageA28 | captures/model-inventory-20261023/functions/0x1401da620.json |
| mode_flag | 0x5b65 | uint8 | controls random-value sign policy | captures/model-inventory-20261023/functions/0x1401da620.json |
| smoothed_direction | 0x5b30 | float32[3] | componentwise interpolation state; firstfloat sentinel | captures/model-inventory-20261023/functions/0x1401dcd70.json |
| direction_step | 0x5b3c | float32 | maximum-component interpolation step | captures/model-inventory-20261023/functions/0x1401dcd70.json |
| smoothed_randomized_parameters | 0x5b50 | float32[4] | four-component interpolation state | captures/model-inventory-20261023/functions/0x1401dcd70.json |
| parameter_step | 0x5b60 | float32 | maximum-component interpolation step | captures/model-inventory-20261023/functions/0x1401dcd70.json |
| smoothed_position | 0x10 | float64 | per-frame interpolation state; sentinel-6.66e68 | captures/model-inventory-20261023/functions/0x1401ddd40.json |
| position_step | 0x18 | float64 | maximum interpolation step | captures/model-inventory-20261023/functions/0x1401ddd40.json |

**生命周期：** {'construct': '1DA620 initializes selected inline blocks;1DDB10 configures;1DCD70/1DDD40 process', 'retain': 'containing payload owns storage; scalar/ring state only', 'release': 'containing payload free; no independent owner cleanup', 'invalidation': 'containing node erase/clear/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json', 'captures/model-inventory-20261023/functions/0x1401ddd40.json', 'captures/model-inventory-20261023/functions/0x1401dcd70.json']}


**范围与限制：**

- Bytes4..7 and23398..23399 have no selected member access; no padding meaning inferred.
- Field names describe arithmetic/storage roles, not a friendly DSP algorithm.

## AudioProcessorNode32Payload

native_class；866224B allocation made/zeroed by1D93F0; no invented DSP algorithm identity

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| key | 0x0 | uint32 | copy of indexkey | captures/model-inventory-20261023/functions/0x1401d93f0.json |
| parameters | 0x4 | float32[3] | three scalar/SIMD float parameters compared againstStageA264..275 | captures/model-inventory-20261023/functions/0x1401d93f0.json; captures/model-inventory-20261023/functions/0x1401d9c40.json; captures/model-inventory-20261023/functions/0x1401da620.json |
| level_input | 0x20 | float32 | supplied scalar level copied by1E9A70 | captures/model-inventory-20261023/functions/0x1401e9a70.json |
| parameters_dirty | 0x24 | uint8 | constructor1; setup1 | captures/model-inventory-20261023/functions/0x1401d93f0.json; captures/model-inventory-20261023/functions/0x1401d9c40.json |
| parameter_offsets | 0x10 | float32[4] | inline vector added to supplied level and per-block terms | captures/model-inventory-20261023/functions/0x1401da620.json |
| filter_state | 0x28 | float32[24] | inline filter state; firstfloat sentinel -6666666.5;1DC720 initializes/updatesall24floats | captures/model-inventory-20261023/functions/0x1401da620.json; captures/model-inventory-20261023/functions/0x1401dc720.json |
| primary_block | 0x88 | AudioProcessorInlineBlock | inline23400B; always processed for each active node | captures/model-inventory-20261023/functions/0x1401da620.json |
| optional_blocks | 0x5bf0 | AudioProcessorOptionalBlock[36] | inline36*23408B; first6 then30 loop-selected entries; activeflag controls consumption | captures/model-inventory-20261023/functions/0x1401da620.json |

**生命周期：** {'construct': '1D93F0 allocates/zeroes866224B then initializesinline state; replaces node24 after freeing oldpayload', 'retain': 'exclusive owner at32Bnode24', 'release': 'hostfree only in selectederase/clear/destructor; no nested owner cleanup', 'invalidation': 'node erase/clear/indexdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401d93f0.json', 'captures/model-inventory-20261023/functions/0x1401d9970.json', 'captures/model-inventory-20261023/functions/0x1401dd260.json']}

- AudioProcessorInlineBlock：primary inline block136
- AudioProcessorOptionalBlock：36 inline blocks at23536

**范围与限制：**

- Selected constructor/setup/processing/erase/destructor graph only; prefix37..39, block4..7/23398..23399 and optionalwrapper23401..23407 have no observed members.
- Entire866224B inline graph has no nested heap owner in selectedpaths; no whole-program stale/reentrant safety claim.

## AudioProcessorOptionalBlock

embedded_value；23408B inline processor state; no separate allocation

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| state | 0x0 | AudioProcessorInlineBlock | inline23400B; initialized lazily beforeactive flag1 | captures/model-inventory-20261023/functions/0x1401da620.json |
| active | 0x5b68 | uint8 | checked beforeprocessing; lazy initializer sets1; setup clears excluded entries | captures/model-inventory-20261023/functions/0x1401da620.json |

**生命周期：** {'construct': '1DA620 initializes selected inline blocks;1DDB10 configures;1DCD70/1DDD40 process', 'retain': 'containing payload owns storage; scalar/ring state only', 'release': 'containing payload free; no independent owner cleanup', 'invalidation': 'containing node erase/clear/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']}

- AudioProcessorInlineBlock：inline at0

**范围与限制：**

- Bytes23401..23407 have no selected member access.

## AudioProcessorOutputState

embedded_value；76B inline state consumed by selected processing

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| owns_allocation | 0x0 | uint8 | embedded0; handlecleanup testsflag | captures/model-inventory-20261023/functions/0x1401de530.json |
| target_coefficients | 0x8 | float32[8] | two4-lane outputtargetcoefficient vectors | captures/model-inventory-20261023/functions/0x1401de530.json |
| current_coefficients | 0x28 | float32[8] | incremented floatcoefficients; sentinelfirstfloat | captures/model-inventory-20261023/functions/0x1401de530.json |
| dirty | 0x48 | uint8 | rebuild/initialize transition thenclear | captures/model-inventory-20261023/functions/0x1401de530.json |

**生命周期：** {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in evidence', 'retain': 'Inline two-output projection state; no heap owner.', 'release': 'containing processor disposal; no nested allocation owner in this inline state', 'invalidation': 'containing processor disposal or reset', 'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json', 'captures/model-inventory-20261023/functions/0x1401e85d0.json']}


**范围与限制：**

- Selectedprocessing uses0/8..71/72; constructorinitializesDWORD4 but no selectedread; bytes73..75 unaccessed.

## AudioProcessorParameterTriple

input_value；12-byte StageA setup argument copied by1D93C0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| values | 0x0 | float32[3] | borrowed caller input; twelve bytes copied into stage+264 | captures/model-inventory-20261023/functions/0x1401d93c0.json |

**生命周期：** {'construct': 'B60450 builds stack12-byte argument; initial values -1,0,2', 'retain': 'callee borrows for synchronous copy; no reference retained', 'release': 'caller stack scope ends after helper call', 'invalidation': 'helper return', 'evidence': ['captures/model-inventory-20261023/functions/0x140b60450.json', 'captures/model-inventory-20261023/functions/0x1401d93c0.json']}


## AudioProcessorStageA

native_class；Embedded at AudioRenderProcessor+0x88 (136 decimal); observed initialized stage extent504B, ctor1D8ED0, vtable14122B708. All StageA field offsets are relative to this StageA receiver.

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| owns_allocation | 0x10 | uint8 | ctor0 when embedded | captures/model-inventory-20261023/functions/0x1401d8ed0.json |
| index | 0x178 | AudioProcessorIndex | embedded64-byte header;1DD460 allocates32B sentinel/128B buckets | captures/model-inventory-20261023/functions/0x1401d8ed0.json |
| owned_vector_456 | 0x1c8 | native24B vector<borrowed pointer> header | owns backing only; elements point into corresponding live node payload+40 | captures/model-inventory-20261023/functions/0x1401dd260.json; captures/model-inventory-20261023/functions/0x1401da620.json |
| owned_vector_480 | 0x1e0 | native24B vector<float32> header | owns scratch backing; logical size=nodecount*4*processingcount; passed to1DC720 then per-node block processor | captures/model-inventory-20261023/functions/0x1401dd260.json; captures/model-inventory-20261023/functions/0x1401da620.json |
| coefficient_state | 0x24 | AudioProcessorCoefficientState | embedded; ctor passes adjustedreceiver+36 | captures/model-inventory-20261023/functions/0x1401d8ed0.json |
| mode | 0x18 | uint32 | 1D9850 stores min(input,2) | captures/model-inventory-20261023/functions/0x1401d9850.json |
| parameters_dirty | 0x1d | uint8 boolean | 1D9850/1D93C0 set1 | captures/model-inventory-20261023/functions/0x1401d93c0.json |
| parameters | 0x108 | float32[3] | 1D93C0 copies12 bytes from supplied parameter triple | captures/model-inventory-20261023/functions/0x1401d93c0.json |
| processing_flag | 0x1c | uint8 | copied into each inline block flag23396; constructor1 | captures/model-inventory-20261023/functions/0x1401d8ed0.json; captures/model-inventory-20261023/functions/0x1401da620.json |
| setup_parameters | 0xfc | float32[3] | scalar float inputs to recovered switch cases; independent from parameters264 | captures/model-inventory-20261023/functions/0x1401da620.json; captures/model-inventory-20261023/functions/0x1401d8ed0.json |
| parameter_table | 0x114 | float32[6][4] | six inline16B constant records; selected processing loads/adds indexedvectors | captures/model-inventory-20261023/functions/0x1401d8ed0.json; captures/model-inventory-20261023/functions/0x1401da620.json |
| output_scale | 0x1b8 | float32[3] | target/current/maximum-step interpolation controls; current resets sentinel | captures/model-inventory-20261023/functions/0x1401da620.json; captures/model-inventory-20261023/functions/0x1401d9de0.json |
| vptr | 0x0 | table14122B708* | static operation table | captures/model-inventory-20261023/functions/0x1401d8ed0.json |
| tag | 0x8 | int32 | constructor -268435456; semantic role unassigned | captures/model-inventory-20261023/functions/0x1401d8ed0.json |
| raw_state32 | 0x20 | uint32 | constructor1; no selected read observed | captures/model-inventory-20261023/functions/0x1401d8ed0.json |

**生命周期：** {'construct': '1D8ED0 initializes constants/state and index; calls1D9180', 'retain': 'embedded, nonowning allocation flag0', 'release': '1DD260 frees vector480 then456, hashbucket vector400, each linked32B indexnode and its ownedpointer+24, then sentinel384; embedded instance not deallocated', 'invalidation': 'processor disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401d8ed0.json', 'captures/model-inventory-20261023/functions/0x1401dd460.json', 'captures/model-inventory-20261023/functions/0x1401dd260.json', 'captures/model-inventory-20261023/functions/0x1401d9180.json', 'captures/model-inventory-20261023/functions/0x1401d9850.json', 'captures/model-inventory-20261023/functions/0x1401d93c0.json']}

- AudioProcessorIndex：embedded at StageA+0x178 (376 decimal); 32B node specialization
- AudioProcessorCoefficientState：embedded at StageA+0x24 (36 decimal)
- AudioProcessorParameterTriple：copies synchronous12-byte setup argument

**语义未定：**

- Tag/raw_state32 domain meaning and friendly coefficient/algorithm names.

**范围与限制：**

- Selected field access and ownership only; raw_state32 has constructor write1 but no selected read. Unaccessed bytes do not acquire invented semantics.

## AudioProcessorStageB

native_class；120-byte embedded stage; ctor1E8A60; no vtable observed

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| flag | 0x0 | uint8 | ctor0 | captures/model-inventory-20261023/functions/0x1401e8a60.json |
| mode | 0x1 | uint8 | ctor2 | captures/model-inventory-20261023/functions/0x1401e8a60.json |
| requested_size | 0x4 | uint32 | ctor64 | captures/model-inventory-20261023/functions/0x1401e8a60.json |
| storage | 0x10 | float32* | owned 4*requested_size*mode_multiplier bytes;1EA250 copies knownfloat32 vector data into thisring,1EDD50 copies it out | captures/model-inventory-20261023/functions/0x1401e8a60.json; captures/model-inventory-20261023/functions/0x1401ea250.json; captures/model-inventory-20261023/functions/0x1401edd50.json |
| owned_vector_32 | 0x20 | native24-byte POD vector header | owned backing storage;1ED950 frees/clearsheader | captures/model-inventory-20261023/functions/0x1401ed950.json |
| owned_vector_56 | 0x38 | native vector<4-byte POD> header | 73E890 reserves nextpowerof2(requested_size) elements, preserves existing data/size;1ED950 frees allocation | captures/model-inventory-20261023/functions/0x1401ed950.json |
| owned_vector_80 | 0x50 | native24-byte POD vector header | owned backing storage;1ED950 frees/clearsheader | captures/model-inventory-20261023/functions/0x1401ed950.json |
| ring_position | 0x8 | uint32 | constructor0;1EDD50 starts ringcopy here and wraps byrequested_size | captures/model-inventory-20261023/functions/0x1401e8a60.json; captures/model-inventory-20261023/functions/0x1401edd50.json |

**生命周期：** {'construct': '1E8A60 allocates storage and builds auxiliary self-relative state', 'retain': 'embedded; owns storage', 'release': '1ED950 frees vector80/56/32 then storage16; embedded instance not deallocated', 'invalidation': 'processor disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401e8a60.json', 'captures/model-inventory-20261023/functions/0x1401ed950.json', 'captures/model-inventory-20261023/functions/0x14073e890.json']}


**语义未定：**

- Friendly mode multiplier/algorithm meaning; vector56 has no populated element consumer in selected paths.

## AudioProcessorStageC

native_class；120-byte embedded stage; ctor1DEE70; vt14122BE68

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| flag | 0x8 | uint8 | ctor0 when embedded | captures/model-inventory-20261023/functions/0x1401dee70.json |
| sample_rate | 0x10 | int32 | ctor48000 in processor | captures/model-inventory-20261023/functions/0x1401dee70.json |
| flag14 | 0x14 | uint8 | ctor1 | captures/model-inventory-20261023/functions/0x1401dee70.json |
| value18 | 0x18 | int32 | ctor1 | captures/model-inventory-20261023/functions/0x1401dee70.json |
| index | 0x20 | AudioProcessorIndex | embedded64-byte header;1E7820 allocates136B sentinel/128B buckets | captures/model-inventory-20261023/functions/0x1401dee70.json |
| node_worklist | 0x60 | native24B vector<AudioProcessorIndexNode136*> header | ownsbacking only; entriesborrow corresponding live136Bnodes; processing passes node+8 to1E7AF0 andclearsvectorwhen removingmarkednode | captures/model-inventory-20261023/functions/0x1401dee70.json; captures/model-inventory-20261023/functions/0x1401e7140.json |
| vptr | 0x0 | table14122BE68* | static operation table | captures/model-inventory-20261023/functions/0x1401dee70.json |

**生命周期：** {'construct': '1DEE70 initializes index/vector and fixed sample rate', 'retain': 'embedded; owns index/vector', 'release': '1E79E0 frees/clears vector96 thenhashbucketvector56, iterates/free136B indexnodes without nestedpayload cleanup, frees sentinel40', 'invalidation': 'processor disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401dee70.json', 'captures/model-inventory-20261023/functions/0x1401e7820.json', 'captures/model-inventory-20261023/functions/0x1401e79e0.json', 'captures/model-inventory-20261023/functions/0x14002ac50.json', 'captures/model-inventory-20261023/functions/0x1401e6490.json', 'captures/model-inventory-20261023/functions/0x1401e6df0.json']}

- AudioProcessorIndex：embedded at+0x20 (32 decimal);136B-node specialization
- AudioProcessorIndexNode136：borrowed worklist96 entries; index owns nodes

**语义未定：**

- Friendly sample-rate-stage algorithm name.

## AudioProcessorStereoRingState

embedded_value；38440B inline state consumed by selected processing

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| cursor | 0x0 | uint32 | increments/wraps at4801 | captures/model-inventory-20261023/functions/0x1401eda70.json |
| target | 0x8 | float64 | desired ringposition | captures/model-inventory-20261023/functions/0x1401eda70.json |
| current | 0x10 | float64 | interpolated position; sentinel-6.66e68 | captures/model-inventory-20261023/functions/0x1401eda70.json |
| step | 0x18 | float64 | maximum-position interpolation step | captures/model-inventory-20261023/functions/0x1401eda70.json |
| samples | 0x20 | float32[4801][2] | inlinefixedcapacity ring; typedfloat read/write/interpolation | captures/model-inventory-20261023/functions/0x1401eda70.json |

**生命周期：** {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in evidence', 'retain': 'Inline ring storage only; no heap owner.', 'release': 'containing processor disposal; no nested allocation owner in this inline state', 'invalidation': 'containing processor disposal or reset', 'evidence': ['captures/model-inventory-20261023/functions/0x1401eda70.json']}


**范围与限制：**

- Bytes4..7 unaccessed inselected constructor/reset/processing; no padding meaning inferred.

## AudioQueueNode

container；160-byte accessed node header pluscapacity pointer slots in same rawallocation; 746F20 allocates8*capacity+174 bytes, aligns node/items to8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| read_index | 0x0 | uint64 | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json |
| cached_write_index | 0x8 | uint64 | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json |
| published_write_index | 0x40 | uint64 | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json |
| next | 0x80 | AudioQueueNode* | cyclic non-owning link inside queue-owned ring | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json |
| items | 0x88 | AudioRenderPacket** | points inside same rawallocation atalign8(node+160); capacity=mask+1 slots; slots uninitialized until published | captures/model-inventory-20261023/functions/0x140746f20.json |
| mask | 0x90 | uint64 | scalar; wraps read_index via AND | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json |
| allocation | 0x98 | void* | owns rawallocation containing node header and item slots; B52EA0 frees allocation once per ringnode | captures/model-inventory-20261023/functions/0x140746f20.json; captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json |
| cached_read_index | 0x48 | uint64 | producer cache of consumer.read0; refreshed on collision | captures/model-inventory-20261023/functions/0x140746f20.json |

**生命周期：** {'construct': '746F20 mallocs8*capacity+174 bytes; aligns node to8, zeros indices0/8/40/48 and next80; items=align8(node+A0),mask=capacity-1, allocation98=originalmallocpointer;746B00 closes initial next=self ring', 'retain': 'AudioQueueState owns entire cyclic ring; header/items share per-node rawallocation', 'release': 'B51F90 drains queued packets;B52EA0 traverses next pointers and frees eachoriginalallocation98, thereby freeing bothnode/items', 'invalidation': 'queue drain/rebuild/stream disposal', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json', 'captures/model-inventory-20261023/functions/0x140746f20.json']}

- AudioRenderPacket：owns queued packet until popped

**范围与限制：**

- Unused header intervals16..63/80..127 are not interpreted as members; selected indices and single-owner allocation release are established.

## AudioQueueState

container；80-byte stream queue root; ctor746B00

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| head | 0x0 | AudioQueueNode* | owns cyclic node ring; ctor one16-slot node, nextself | captures/model-inventory-20261023/functions/0x140746b00.json |
| tail | 0x40 | AudioQueueNode* | borrowed node in owned ring; ctor=head | captures/model-inventory-20261023/functions/0x140746b00.json |
| next_node_capacity | 0x48 | uint64 | constructor16; generic fallbackbranch caps512 wheninitialrequested>1024 | captures/model-inventory-20261023/functions/0x140746b00.json |

**生命周期：** {'construct': '746B00 initializes head/tail/capacity and allocates node through746F20', 'retain': '746D60 copies raw packet pointer into current tail slot then publishes next write index; input holder is unchanged. Full tail reuses tail.next when it differs from head, otherwise allocates and links a new node. Capacity doubles until512 then remains512; failed allocation returnsfalse without publication', 'release': 'stream drains packets viaB51F90, traverses ring/freeallocations inB52EA0', 'invalidation': 'stream disposal/reinitialization', 'evidence': ['captures/model-inventory-20261023/functions/0x140746b00.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json', 'captures/model-inventory-20261023/functions/0x140746f20.json']}

- AudioQueueNode：owns node ring and allocations

**范围与限制：**

- Rootbytes8..63 have no selected accesses; no independent members or C++ padding semantics asserted. Producer caller success/failure owner handling remains on stream.

## AudioReaderWrapper

native_class；40-byte polymorphic readerwrapper; vt1415B9798

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| reader | 0x8 | NativeAudioFormatReaderReadView* | owned iff own_reader+10 !=0;7CA5A0 clears pointer then invokes reader virtual deleting destructor | captures/model-inventory-20261023/functions/0x140b3e630.json |
| own_reader | 0x10 | uint8 flag | constructor1; controls ownership of reader+8 | captures/model-inventory-20261023/functions/0x140b3e630.json |
| position | 0x18 | int64 samples | EC47D0 stores;EC47A0 reads/modulos lengthwhenlooping;EC4600 advances | captures/model-inventory-20261023/functions/0x140b3e630.json |
| looping | 0x20 | uint8 boolean | constructor0;7CA450 returnsbyte;render/getposition modulo reader.length whennonzero | captures/model-inventory-20261023/functions/0x140b3e630.json |

**生命周期：** {'construct': 'B3E630 allocates40/nativeinline initialization afteraudioassetlookupEC5E10', 'retain': 'owned bySourceTrackRecord+28', 'release': '7CA5A0 deletes reader+8 iff flag+10, clears pointer, optionally frees wrapper; nonowning mode only clears pointer', 'invalidation': 'sourcefile/track change orstreamdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b3e630.json', 'captures/model-inventory-20261023/functions/0x140741f90.json', 'captures/model-inventory-20261023/functions/0x1407ca5a0.json', 'captures/model-inventory-20261023/functions/0x140ec5e10.json']}

- AudioFormatRegistry：EC5E10 selects format and creates polymorphic reader
- NativeFileInputStream：dynamic format factory consumes stream withownershipflag1
- NativeAudioFormatReaderReadView：owned/borrowedreader8 accordingtoflag16
- AudioSourceChannelInfo：render borrows16B descriptor andfillsrequestedfloat samples

**范围与限制：**

- Concrete codec reader depends on dynamic recognized format; selected wrapper owns/borrows reader byflag16 and dispatches native virtual interface. EC5E10 transfers NativeFileInputStream toformat slot10 withownershipflag1.

## AudioRenderEntry

container_element；400-byte element in AudioRenderPacket vector

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| samples | 0x8 | AudioSampleBuffer | embedded; takes planardata ownership from generatedbuffer | captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json |
| track_index | 0x0 | uint32 | packed selectedresult.track_index; source temporary+16 | captures/model-inventory-20261023/functions/0x140b53360.json |
| reference_index | 0x4 | uint32 | packed selectedresult.reference_index; source temporary+20 | captures/model-inventory-20261023/functions/0x140b53360.json |
| events | 0x130 | AudioRenderEventState | embedded40B owning eventvector/cache | captures/model-inventory-20261023/functions/0x140b53360.json |
| metadata | 0x158 | AudioRenderMetadata | embedded56B owned metadata | captures/model-inventory-20261023/functions/0x140b53360.json |

**生命周期：** {'construct': 'B53360 creates400-byte stackvalue;7473E0 moveconstructs entry:747520 moves AudioSampleBuffer, consumes vector+130, metadataString+158 and bothnativearray headers, clears all sourceowners', 'retain': 'owned by packetvector; elementmove transfers reference owners, does not retain/copy sourcebuffers', 'release': '747320(begin,end) iteratesstride400:718CE0(entry+158) destroys metadata,707770(entry+130) frees16-byteelement vectorstorage, nativefree(entry.samples.storage+20)', 'invalidation': 'packet drain/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140746cc0.json', 'captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json', 'captures/revalidation-20261020/audio-acquisition/static-v1/streamMixQueuedBlock.json', 'captures/model-inventory-20261023/functions/0x1407473e0.json', 'captures/model-inventory-20261023/functions/0x140747320.json', 'captures/model-inventory-20261023/functions/0x140718ce0.json', 'captures/model-inventory-20261023/functions/0x140707770.json', 'captures/model-inventory-20261023/functions/0x140747520.json']}

- AudioSampleBuffer：embeds planarbuffer at+8
- AudioRenderMetadata：embeds metadata at+158
- AudioRenderEventState：embedded40B at304
- NativeAudioSelectedResult：copies selectedtrack/reference indices to entry0/4
- NativeAudioRenderedResult：moves samples andcopies events/metadata fromowned368B temporary

**语义未定：**

- Event-coordinate and metadata POD numerical meaning; concrete widths and owners are established.

## AudioRenderEvent

native_class；{'size_bytes': 16, 'minimum_access_bytes': 12}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| coordinate | 0x0 | double | copied from source event throughXMM1; sorted lexicographically with value | captures/model-inventory-20261023/functions/0x140b53360.json |
| value | 0x8 | float32 | copied throughXMM2; secondary ordering key | captures/model-inventory-20261023/functions/0x140d984e0.json |

**生命周期：** {'construct': 'B53360 inserts source pairs throughD984E0', 'retain': 'inline POD vector element', 'release': '707770 frees vectorbacking; no elementrelease', 'invalidation': 'vector resize/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b53360.json', 'captures/model-inventory-20261023/functions/0x140d984e0.json', 'captures/model-inventory-20261023/functions/0x140707770.json']}


**语义未定：**

- Coordinate units and rendering meaning of floatvalue; storage and ordering are established.

**范围与限制：**

- Last4B are not assigned or consumed as a logical member; no padding-value guarantee.

## AudioRenderEventState

native_class；{'size_bytes': 40, 'applicability': 'entry304..343; metadata follows344'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| events | 0x0 | native24B vector<AudioRenderEvent> header | owned16B-stride storage; D984E0 sortedinsert/growth76AD80 | captures/model-inventory-20261023/functions/0x140d984e0.json |
| cache24 | 0x18 | int32 | insertion resets0 | captures/model-inventory-20261023/functions/0x140d984e0.json |
| cache32 | 0x20 | uint64 bits | insertion resets0; no owned pointer inferred | captures/model-inventory-20261023/functions/0x140d984e0.json |

**生命周期：** {'construct': 'B53360 initializes emptyvector/cache values', 'retain': 'owned inline in400Bentry', 'release': '707770 frees alignedbacking only', 'invalidation': 'entry disposal/move', 'evidence': ['captures/model-inventory-20261023/functions/0x140b53360.json', 'captures/model-inventory-20261023/functions/0x140d984e0.json', 'captures/model-inventory-20261023/functions/0x140707770.json']}

- AudioRenderEvent：owns POD eventvector

**语义未定：**

- Cache24/cache32 logical names beyond invalidation tozero.

## AudioRenderMetadata

embedded_value；56-byte metadata aggregate atAudioRenderEntry+158; destructor718CE0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| text | 0x0 | JuceString | owned retainedtext; move replaces sourcewithempty | captures/model-inventory-20261023/functions/0x1407473e0.json |
| array8_data | 0x8 | AudioMetadataArrayElement* | owns outer16B-header array, deep-copied by71BB90 | captures/model-inventory-20261023/functions/0x140718ce0.json |
| array8_capacity | 0x10 | int32 | scalar; moved | captures/model-inventory-20261023/functions/0x1407473e0.json |
| array8_count | 0x14 | int32 | scalar; moved | captures/model-inventory-20261023/functions/0x1407473e0.json |
| value18 | 0x18 | uint32 bits | default1060320051; arithmetic/semantics unresolved | captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json |
| value1C | 0x1c | int32 | used aschannelcount whenpositive | captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json |
| value20 | 0x20 | int32 | scalar; semantics unresolved | captures/model-inventory-20261023/functions/0x1407473e0.json |
| array28_data | 0x28 | 32-bit POD* | owns4B-stride trivial elements, copied by70F110 | captures/model-inventory-20261023/functions/0x140718ce0.json |
| array28_capacity | 0x30 | int32 | scalar | captures/model-inventory-20261023/functions/0x1407473e0.json |
| array28_count | 0x34 | int32 | scalar; determines2*channels whenvalue1C<=0 | captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json |

**生命周期：** {'construct': 'B53360 retainsString, deep-copies outer16B arrayheaders through71BB90 (each inner4B POD through70F110), copies scalar24/28/32, copies second4B PODarray through70F110;71FA40 reserves rounded16B outerheaders, moves each innerowner byzeroing oldheader, then freesoldouterbacking', 'retain': 'owned asentryvalue', 'release': '718CE0 freesarray28, destroysarray8elements71D730/freesstorage, releasesString;71D730 iterates16-byte elements, clears element count+12 and nativefrees element pointer+0, then clears outercount', 'invalidation': 'entry destruction/move', 'evidence': ['captures/model-inventory-20261023/functions/0x140718ce0.json', 'captures/model-inventory-20261023/functions/0x1407473e0.json', 'captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json', 'captures/model-inventory-20261023/functions/0x14071d730.json']}

- AudioMetadataArrayElement：owns array8 of16-byte headers

**语义未定：**

- Numerical interpretation of4B POD elements; friendly names/units for scalar24/32. Width/count/ownership are established.

## AudioRenderPacket

native_class；32-byte native owned audio block; constructor B53360; vector elementstride400

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| entries_begin | 0x0 | AudioRenderEntry* | owned vector storage; element stride400 | captures/model-inventory-20261023/functions/0x140746cc0.json |
| entries_end | 0x8 | AudioRenderEntry* | one-past used element | captures/model-inventory-20261023/functions/0x140746cc0.json |
| entries_capacity | 0x10 | AudioRenderEntry* | one-past capacity; deallocation computes400*((cap-begin)/400) | captures/model-inventory-20261023/functions/0x140746cc0.json |
| block_index | 0x18 | int32 | scalar; constructor incomingblockindex | captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json |
| field1C | 0x1c | int32 initialized0 | scalar; semantic use not reconstructed | captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json |

**生命周期：** {'construct': 'B53360 allocates32-byte header, initializesvectorNULL, index+18 frominput,+1C0, builds400-byte entries from render sources', 'retain': 'B52290 produces and transfers block pointer to activequeueA via746D60; failed/stale production or discardedqueueB blocks are destroyed/free; synchronous pull owns cachepointer', 'release': '746CC0 destroys entries through747320(begin,end), frees vector storage and zeroes all3vectorpointers; callerB51F90 separately frees outerpacket', 'invalidation': 'queue drain', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b51f90.json', 'captures/model-inventory-20261023/functions/0x140746cc0.json', 'captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json', 'captures/revalidation-20261020/audio-acquisition/static-v2/streamProducePublish.json', 'captures/revalidation-20261020/audio-acquisition/static-v1/streamMixQueuedBlock.json']}

- AudioRenderEntry：owns400-byte vector elements

**语义未定：**

- Meaning/use of field1C afterinitial0 unresolved; complete400-byte element ownership follows AudioRenderEntry.

## AudioRenderPool

native_class；embedded renderpool; ctorB62A00;128inline3200-byte records

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| records | 0x8 | AudioRenderSlot[128]; stride3200 | embeddedfixedarray | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json |
| mode0 | 0x0 | uint8 | constructorarg2 | captures/model-inventory-20261023/functions/0x140b62a00.json |
| value64008 | 0x64008 | uint64 bits | ctor0; semantics unresolved | captures/model-inventory-20261023/functions/0x140b62a00.json |
| aligned64K_begin | 0x64028 | pointer to32-byte-aligned64KB storage | ownednativevectorallocation; storesoriginalallocation atpointer-8 | captures/model-inventory-20261023/functions/0x140b62a00.json |
| aligned64K_end | 0x64030 | pointer | begin+65536 afterzero-initialization | captures/model-inventory-20261023/functions/0x140b62a00.json |
| aligned64K_capacity | 0x64038 | pointer | begin+65536 | captures/model-inventory-20261023/functions/0x140b62a00.json |
| aligned32K_begin | 0x64040 | pointer to32-byte-aligned32KB storage | ownednativevectorallocation; storesoriginalallocation atpointer-8 | captures/model-inventory-20261023/functions/0x140b62a00.json |
| aligned32K_end | 0x64048 | pointer | begin+32768 afterzero-initialization | captures/model-inventory-20261023/functions/0x140b62a00.json |
| aligned32K_capacity | 0x64050 | pointer | begin+32768 | captures/model-inventory-20261023/functions/0x140b62a00.json |
| flag74060 | 0x74060 | uint8 | ctor0; semantics unresolved | captures/model-inventory-20261023/functions/0x140b62a00.json |
| mixer_address_key | 0x64010 | TrackMixer address bits | nonowning address comparison key inB62510; producer notyetcaptured | captures/model-inventory-20261023/functions/0x140b62510.json |
| ring_capacity | 0x64018 | int32 | F2F990 consumes firstDWORD of12-byte ringstate | captures/model-inventory-20261023/functions/0x140b60ff0.json |
| ring_read_index | 0x6401c | atomic int32 | int32 reader position; F2F990 reads for free-space calculation | captures/model-inventory-20261023/functions/0x140b60ff0.json |
| ring_write_index | 0x64020 | atomic int32 | atomic int32 producer position; B60FF0 publishes after writing reserved regions | captures/model-inventory-20261023/functions/0x140b60ff0.json |
| level_bits | 0x64058 | atomic uint32 carryingfloat32 | B60FF0 computes floating metric then exchangebits | captures/model-inventory-20261023/functions/0x140b60ff0.json |
| consumed_frames | 0x6405c | atomic int32 | InterlockedAdd(framecount) when ringdata available | captures/model-inventory-20261023/functions/0x140b60ff0.json |
| processor_snapshot | 0x64060 | 32-bit POD[16384] | embedded64KB capacity;1EDD50 writes size*modecount4-byte entries in ringorder | captures/model-inventory-20261023/functions/0x1401edd50.json |
| snapshot_state | 0x74061 | uint8 | written from1EDCA0 when snapshot initialized | captures/model-inventory-20261023/functions/0x140b60ff0.json |

**生命周期：** {'construct': 'B62A00(this,mode,slotflag) calls ehvec_ctor(records+8,size3200,count128,B60990,7498F0), allocateszeroed64KB/32KB alignedvectors, assigns eachslot byte+9=slotflag and DWORD+50=ordinal0..127', 'retain': 'ownedembeddedpool', 'release': 'containingStream/Source destructor invokes128-record ehvector destructor7498F0', 'invalidation': 'stream/source disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b53080.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f740.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json', 'captures/model-inventory-20261023/functions/0x140b62a00.json']}

- AudioRenderSlot：embeds128
- AudioProcessorStageB：processor virtualslot20 returns handle474304 ->StageB704;1EDD50 snapshots thatringbuffer

**语义未定：**

- Friendly names of selected numeric metrics and DSP snapshot contents.
- Processor snapshot4-byte POD numerical interpretation; copy count uses table14122C560 mode0/1/2=>1/2/4 times source size.

## AudioRenderProcessor

native_class；474360-byte concrete processor; ctor1E85D0; primaryvt14122C088

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| tag | 0x8 | int32 bits | ctor-268435456; semantics unresolved | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| owns_allocation | 0x10 | uint8 | ctor1 for slot-created processor; handle cleanup tests this before virtual deletion | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| embedded_interface | 0x18 | polymorphic interface; vt14122C2C8 | embedded standalone COLoffset0; not inherited secondary receiver | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| index | 0x28 | AudioProcessorIndex | embedded64-byte owning hash index; ctor1ECD70 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| stage_A | 0x88 | AudioProcessorStageA | embedded; ctor1D8ED0(flag0) | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| stage_B1 | 0x2c0 | AudioProcessorStageB | embedded120-byte stage; ctor1E8A60(flag0,mode2,size64) | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| stage_C1 | 0x338 | AudioProcessorStageC | embedded120-byte stage; ctor1DEE70(flag0,rate48000) | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| stage_B2 | 0x73b40 | AudioProcessorStageB | embedded120-byte stage | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| stage_C2 | 0x73bb8 | AudioProcessorStageC | embedded120-byte stage | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| interface_handle_0 | 0x73cb8 | pointer to embedded processor stage | borrowed self-relative handle; ctor stores processor+136 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| interface_handle_1 | 0x73cc0 | pointer to embedded processor stage | borrowed self-relative handle; ctor stores processor+704 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| interface_handle_2 | 0x73cc8 | pointer to embedded processor stage | borrowed self-relative handle; ctor stores processor+824 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| interface_handle_3 | 0x73cd0 | pointer to embedded processor stage | borrowed self-relative handle; ctor stores processor+984 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| interface_handle_4 | 0x73cd8 | pointer to embedded processor stage | borrowed self-relative handle; ctor stores processor+154752 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| interface_handle_5 | 0x73ce0 | pointer to embedded processor stage | borrowed self-relative handle; ctor stores processor+473920 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| interface_handle_6 | 0x73ce8 | pointer to embedded processor stage | borrowed self-relative handle; ctor stores processor+474040 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| interface_handle_7 | 0x73cf0 | pointer to embedded processor stage | borrowed self-relative handle; ctor stores processor+474196 | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| owned_vector_0x280 | 0x280 | native24B vector<float32> header | owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers in1EA250;1ED680 frees | captures/model-inventory-20261023/functions/0x1401ed680.json; captures/model-inventory-20261023/functions/0x1401ea250.json |
| owned_vector_0x298 | 0x298 | native24B vector<float32> header | owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers in1EA250;1ED680 frees | captures/model-inventory-20261023/functions/0x1401ed680.json; captures/model-inventory-20261023/functions/0x1401ea250.json |
| owned_vector_0x3b0 | 0x3b0 | native24B vector<float32> header | owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers in1EA250;1ED680 frees | captures/model-inventory-20261023/functions/0x1401ed680.json; captures/model-inventory-20261023/functions/0x1401ea250.json |
| owned_vector_0x25c50 | 0x25c50 | native24B vector<float32> header | owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers in1EA250;1ED680 frees | captures/model-inventory-20261023/functions/0x1401ed680.json; captures/model-inventory-20261023/functions/0x1401ea250.json |
| owned_vector_0x73b18 | 0x73b18 | native24B vector<float32> header | owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers in1EA250;1ED680 frees | captures/model-inventory-20261023/functions/0x1401ed680.json; captures/model-inventory-20261023/functions/0x1401ea250.json |
| owned_vector_0x73c30 | 0x73c30 | native24B vector<float32> header | owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers in1EA250;1ED680 frees | captures/model-inventory-20261023/functions/0x1401ed680.json; captures/model-inventory-20261023/functions/0x1401ea250.json |
| input_scale | 0x68 | float32[3] | target/current/step;1EB570 receiverprocessor+24 accessesrelative80/84/88 | captures/model-inventory-20261023/functions/0x1401eb570.json; captures/model-inventory-20261023/functions/0x1401e8bc0.json |
| input_parameters | 0x74 | float32[3] | three-coordinate difference inputs;1EB570 receiver+24 accessesrelative92/96/100 | captures/model-inventory-20261023/functions/0x1401eb570.json; captures/model-inventory-20261023/functions/0x1401e8ec0.json |
| input_parameters_dirty | 0x80 | uint8 | 1EB570 tests/clears relative104; constructor/setup sets1 | captures/model-inventory-20261023/functions/0x1401eb570.json; captures/model-inventory-20261023/functions/0x1401e8ec0.json |
| blend_688 | 0x2b0 | float32[3] | target/current/maximum-step controls read/written by scalar interpolation; current sentinel reset onclear | captures/model-inventory-20261023/functions/0x1401ea250.json; captures/model-inventory-20261023/functions/0x1401e8bc0.json |
| blend_968 | 0x3c8 | float32[3] | target/current/maximum-step controls read/written by scalar interpolation; current sentinel reset onclear | captures/model-inventory-20261023/functions/0x1401ea250.json; captures/model-inventory-20261023/functions/0x1401e8bc0.json |
| blend_473904 | 0x73b30 | float32[3] | target/current/maximum-step controls read/written by scalar interpolation; current sentinel reset onclear | captures/model-inventory-20261023/functions/0x1401ea250.json; captures/model-inventory-20261023/functions/0x1401e8bc0.json |
| blend_474184 | 0x73c48 | float32[3] | target/current/maximum-step controls read/written by scalar interpolation; current sentinel reset onclear | captures/model-inventory-20261023/functions/0x1401ea250.json; captures/model-inventory-20261023/functions/0x1401e8bc0.json |
| blend_input_0 | 0x25c68 | float32 | multiplied by blendinput1 to produce blend154736target | captures/model-inventory-20261023/functions/0x1401ea250.json |
| blend_input_1 | 0x25c6c | float32 | multiplied by blendinput0; no algorithm-friendly name inferred | captures/model-inventory-20261023/functions/0x1401ea250.json |
| blend_154736 | 0x25c70 | float32[3] | derived target/current/maximum-step controls;154736=154728*154732 | captures/model-inventory-20261023/functions/0x1401ea250.json |
| output_control_0 | 0x73ca0 | float32[3] | target/current/maximum-step output controls; scalarfloat arithmetic | captures/model-inventory-20261023/functions/0x1401ea250.json; captures/model-inventory-20261023/functions/0x1401ea190.json; captures/model-inventory-20261023/functions/0x1401ea1f0.json |
| output_control_1 | 0x73cac | float32[3] | secondtarget/current/maximum-step output controls | captures/model-inventory-20261023/functions/0x1401ea250.json; captures/model-inventory-20261023/functions/0x1401ea190.json; captures/model-inventory-20261023/functions/0x1401ea1f0.json |
| vptr | 0x0 | table14122C088* | static primary operation table | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| secondary_tag | 0x20 | int32 | constructor -268435456; secondaryinterface24 tag | captures/model-inventory-20261023/functions/0x1401e85d0.json |
| flat_state_A | 0x3d8 | AudioProcessorFlatStateA | embedded; no independent allocation | captures/model-inventory-20261023/functions/0x1401ddf80.json; captures/model-inventory-20261023/functions/0x1401e85d0.json; captures/model-inventory-20261023/functions/0x1401e8bc0.json |
| bulk_state_B | 0x25c80 | AudioProcessorBulkStateB | embedded; no independent allocation | captures/model-inventory-20261023/functions/0x1401ebc70.json; captures/model-inventory-20261023/functions/0x1401e8bc0.json; captures/model-inventory-20261023/functions/0x1401e85d0.json |
| output_state | 0x73c54 | AudioProcessorOutputState | embedded; no independent allocation | captures/model-inventory-20261023/functions/0x1401de530.json; captures/model-inventory-20261023/functions/0x1401e85d0.json |

**生命周期：** {'construct': '1ECAD0 allocates474360;1E85D0 initializes embedded graph and self-relative handles', 'retain': 'owning8-byte AudioRenderProcessorHandle; internal handles borrow contained stages', 'release': '1ECD10 invokes1ED680 then optionally deallocates474360B.1ED680 cleans eight self-relative handle wrappers, frees6owned vector allocations, destroys stageC via1E79E0 and stageB via1ED950 in reverse order, stageA via1DD260 and primaryembeddedinterface+18 via1ED120.;handle cleanup is conditional: stageA flag+10, stagesB flag+0, polymorphic stageC/interface flag+8, flatstates flag+0. All embedded children initialize flags0, so these borrowed handles do not destroy children; subsequent explicit containing destructors own disposal.', 'invalidation': 'slot processor replacement/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1401ecad0.json', 'captures/model-inventory-20261023/functions/0x1401e85d0.json', 'captures/model-inventory-20261023/functions/0x1401ecd10.json', 'captures/model-inventory-20261023/functions/0x1401e9f90.json', 'captures/model-inventory-20261023/functions/0x1401e9fa0.json', 'captures/model-inventory-20261023/functions/0x1401e9ff0.json', 'captures/model-inventory-20261023/functions/0x1401ed680.json', 'captures/model-inventory-20261023/functions/0x1401ed120.json', 'captures/model-inventory-20261023/functions/0x1401de4e0.json', 'captures/model-inventory-20261023/functions/0x1401de920.json', 'captures/model-inventory-20261023/functions/0x1401edc70.json', 'captures/model-inventory-20261023/functions/0x1401ddf00.json', 'captures/model-inventory-20261023/functions/0x1401de940.json', 'captures/model-inventory-20261023/functions/0x1401de9c0.json', 'captures/model-inventory-20261023/functions/0x1401dd220.json', 'captures/model-inventory-20261023/functions/0x1401dd200.json']}

- AudioProcessorIndex：embedded at+0x28 (40 decimal)
- AudioProcessorStageA：embedded at+0x88 (136 decimal)
- AudioProcessorStageB：two embedded stages
- AudioProcessorStageC：two embedded stages
- AudioProcessorFlatStateA：inline at984
- AudioProcessorBulkStateB：inline at154752
- AudioProcessorOutputState：inline at474196

**语义未定：**

- Friendly DSP-stage/constant parameter names and numerical meanings.

**范围与限制：**

- Selected constructor/setup/processing/reset/disposal fields are recorded; unaccessed gaps are not inferred as members. Concrete DSP algorithms are not reimplemented or validated by this static inventory.

## AudioRenderProcessorHandle

native_class；8-byte handle allocated inB60450; initialized1ECAD0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| processor | 0x0 | polymorphic processor* | conditional owned;1DD1D0 deletes inner iff processor+10 byte nonzero | captures/model-inventory-20261023/functions/0x1401dd1d0.json |

**生命周期：** {'construct': '1ECAD0 allocates474360-byte processor, calls1E85D0(processor,flag1), stores pointer in separately allocated8-byte handle', 'retain': 'owned separately at AudioRenderSlot+40/+48', 'release': '1DD1D0 conditionally virtual-deletes inner with flag1; caller frees handle', 'invalidation': 'slot initialization/replacement/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b60450.json', 'captures/model-inventory-20261023/functions/0x1401dd1d0.json', 'captures/model-inventory-20261023/functions/0x140749fa0.json', 'captures/model-inventory-20261023/functions/0x1401ecad0.json', 'captures/model-inventory-20261023/functions/0x1401ecbf0.json', 'captures/model-inventory-20261023/functions/0x1401ecc00.json', 'captures/model-inventory-20261023/functions/0x1401ecc20.json']}

- AudioRenderProcessor：owns processor allocated1ECAD0; allocationflag1

**范围与限制：**

- Handle indirection and conditionaldeletion established; selected transitive processor state/ownership is modeled on AudioRenderProcessor.

## AudioRenderSlot

container_element；3200-byte native record; stream embeds128 per streamside; destructor7498F0; ctorB60990, vt141596058

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| object40 | 0x40 | AudioRenderProcessorHandle* | owned8-byte handle; B60450 replaces;1DD1D0 conditionally deletes inner processor then caller frees handle | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x1401dd1d0.json |
| object48 | 0x48 | AudioRenderProcessorHandle* | owned8-byte handle; B60450 replaces;1DD1D0 conditionally deletes inner processor then caller frees handle | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x1401dd1d0.json |
| vector920 | 0x920 | native vector<int32 handle> header | owned backing allocation;B60450 appends3 processor-generated handles using4-byte stride | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x1407498f0.json |
| vector938 | 0x938 | native vector<int32 handle> header | owned backing allocation;B60450 appends3 processor-generated handles using4-byte stride | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x1407498f0.json |
| vector958 | 0x958 | native vector<32-bit POD> header | owned backing storage;742310 resizes with4-byte stride, preserves prefix and zeros growth. B60450 sets elementcounts 1048576 | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x140742310.json |
| vector970 | 0x970 | native vector<32-bit POD> header | owned backing storage;742310 resizes with4-byte stride, preserves prefix and zeros growth. B60450 sets elementcounts 1048576 | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x140742310.json |
| vector988 | 0x988 | native vector<32-bit POD> header | owned backing storage;742310 resizes with4-byte stride, preserves prefix and zeros growth. B60450 sets elementcounts 8192 | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x140742310.json |
| vector9a0 | 0x9a0 | native vector<32-bit POD> header | owned backing storage;742310 resizes with4-byte stride, preserves prefix and zeros growth. B60450 sets elementcounts 8192 | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x140742310.json |
| vector9b8 | 0x9b8 | native vector<32-bit POD> header | owned backing storage;742310 resizes with4-byte stride, preserves prefix and zeros growth. B60450 sets elementcounts 16384 | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x140742310.json |
| vector9d0 | 0x9d0 | native vector<32-bit POD> header | owned backing storage;742310 resizes with4-byte stride, preserves prefix and zeros growth. B60450 sets elementcounts 16384 | captures/model-inventory-20261023/functions/0x140b60450.json; captures/model-inventory-20261023/functions/0x140742310.json |
| shared_control | 0x9f8 | shared control-block pointer | owned strong reference; strong+8/weak+12 decremented on destruction | captures/model-inventory-20261023/functions/0x1407498f0.json |
| slot_flag | 0x9 | uint8 | set from pool constructor slotflag argument | captures/model-inventory-20261023/functions/0x140b62a00.json |
| ordinal | 0x50 | int32 | assigned 0..127 by pool constructor | captures/model-inventory-20261023/functions/0x140b62a00.json |
| initialization_bytes_0x14 | 0x14 | uint8[8]; initialization store span, not a uint64 member | B60990 writes unaligned8-byte zero span; later DWORD stores update subranges. Logical member boundaries unresolved. | captures/model-inventory-20261023/functions/0x140b60990.json |
| initialization_bytes_0x1c | 0x1c | uint8[8]; initialization store span, not a uint64 member | B60990 writes unaligned8-byte zero span; later DWORD stores update subranges. Logical member boundaries unresolved. | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x24 | 0x24 | uint32 bits | constructor bits 8192; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x28 | 0x28 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x2c | 0x2c | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x30 | 0x30 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x38 | 0x38 | uint32 bits | constructor bits 8192; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x3c | 0x3c | uint16 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x54 | 0x54 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x458 | 0x458 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x4e0 | 0x4e0 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x4e4 | 0x4e4 | int32 | constructor bits -1; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x4e8 | 0x4e8 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x4f0 | 0x4f0 | uint64 bits | constructor bits 9223372036854775808; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x578 | 0x578 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x57c | 0x57c | int32 | constructor bits -1; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x580 | 0x580 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x588 | 0x588 | uint64 bits | constructor bits 9223372036854775808; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x610 | 0x610 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x614 | 0x614 | int32 | constructor bits -1; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x618 | 0x618 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x620 | 0x620 | uint64 bits | constructor bits 9223372036854775808; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x6a8 | 0x6a8 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x6ac | 0x6ac | int32 | constructor bits -1; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x6b0 | 0x6b0 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x6b8 | 0x6b8 | uint64 bits | constructor bits 9223372036854775808; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x740 | 0x740 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x744 | 0x744 | int32 | constructor bits -1; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x748 | 0x748 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x750 | 0x750 | uint64 bits | constructor bits 9223372036854775808; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x7d8 | 0x7d8 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x7dc | 0x7dc | int32 | constructor bits -1; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x7e0 | 0x7e0 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x7e8 | 0x7e8 | uint64 bits | constructor bits 9223372036854775808; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x870 | 0x870 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x874 | 0x874 | int32 | constructor bits -1; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x878 | 0x878 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x880 | 0x880 | uint64 bits | constructor bits 9223372036854775808; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x908 | 0x908 | uint32 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x90c | 0x90c | int32 | constructor bits -1; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x910 | 0x910 | uint64 bits | constructor bits 0; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| raw_0x918 | 0x918 | uint64 bits | constructor bits 9223372036854775808; semantic type unresolved | captures/model-inventory-20261023/functions/0x140b60990.json |
| shared_mixer | 0x9f0 | TrackMixer* | shared owner; points inside224-byte controlblock containing208-byte Mixer at+10 | captures/model-inventory-20261023/functions/0x140b60990.json |
| reference_spacing_bits | 0xa00 | atomic uint32[128] carryingfloat32 values | embedded;B62510 loads effective VoiceParameters.spacing+CC and exchanges itsfloat32bits | captures/model-inventory-20261023/functions/0x140b62510.json |
| reference_muted | 0xc00 | uint8[128] | embedded;B62510 copies NoteGroupReference.muted+78 byreferenceindex | captures/model-inventory-20261023/functions/0x140b62510.json |
| pan_bits | 0xc | atomic uint32 carryingfloat32 | B62510 narrows Mixer.pan double andexchangesbits | captures/model-inventory-20261023/functions/0x140b62510.json |
| gain_bits | 0x10 | atomic uint32 carryingfloat32 | B62510 narrows Mixer.gain double; muted path usesfloat32-120 | captures/model-inventory-20261023/functions/0x140b62510.json |
| mix_flag_A | 0xa | uint8 | B62510 assigns sixthinputflag | captures/model-inventory-20261023/functions/0x140b62510.json |
| mix_flag_B | 0xb | uint8 | B62510 compares currentMixeraddress with pool409616 key | captures/model-inventory-20261023/functions/0x140b62510.json |
| mix_flag_0 | 0x8 | uint8 | B62510 clears0 after replacing shared Mixer snapshot; constructor0 | captures/model-inventory-20261023/functions/0x140b62510.json |

**生命周期：** {'construct': 'B60990 initializes3200-byte record and allocates224-byte shared controlblock vt1415960B8, strong/weak1 and embedded TrackMixer+10; pool then sets slotflag/ordinal;B60450 later replaces both processor handles, configures processor interfaces, creates3 int32 handles per side, sizes six4-byte POD vectors and sets initialized byte+3C=1', 'retain': 'owned inline record; native sharedcontrolblock for lastfield;B62510 constructs fresh224B MixerSharedControlBlock from currentTrackMixer copyC0E9E0, swaps shared pair under native synchronization and releases oldcontrol', 'release': '7498F0 releases strong/weak controlblock, vectorstorage and bothownedobjects; shared controlblock slot0=74A060 destroys embedded Mixer+10 via its virtual slot0 with deleteflag0; final weak release dispatches controlblock slot1=70F180 which forwards to slot2=74A080 with deleteflag1.;70F180 confirms final-weak slot1 forwards to deleting-destructor slot2=74A080 with deleteflag1, freeing controlblock', 'invalidation': 'stream disposal/reinitialization', 'evidence': ['captures/model-inventory-20261023/functions/0x1407498f0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json', 'captures/model-inventory-20261023/functions/0x140b62a00.json', 'captures/model-inventory-20261023/functions/0x140b60990.json', 'captures/model-inventory-20261023/functions/0x14074a060.json', 'captures/model-inventory-20261023/functions/0x14074a080.json', 'captures/model-inventory-20261023/functions/0x14070f180.json', 'captures/model-inventory-20261023/functions/0x140b60450.json', 'captures/model-inventory-20261023/functions/0x140b5efd0.json', 'captures/model-inventory-20261023/functions/0x140b5ef90.json', 'captures/model-inventory-20261023/functions/0x140b5ef70.json', 'captures/model-inventory-20261023/functions/0x140742310.json']}

- TrackMixer：shared owner of Mixer inside controlblock
- AudioRenderProcessorHandle：owns handles+40/+48
- NativeSharedPtr：shared Mixer owner pair at+9F0
- MixerSharedControlBlock：owns sharedcontrol+9F8 with borrowedpayloadpointer+9F0
- VoiceParameters：borrows effective208B snapshot viaC10B30, copiesfloat32spacingbits into128slotarray
- NoteGroupReference：copies muted flags and effective acoustic spacing perreference

**语义未定：**

- Processor/4-byte POD-vector algorithm names and remaining scalar meanings.

**范围与限制：**

- Initializer/destructor, eight vectorheaders/elementwidths and ownedprocessorhandles are traced; selected transitive processor statefields are modeled on AudioRenderProcessor, without claiming DSP algorithm equivalence.

## AudioSampleBuffer

buffer；{'storage_extent_bytes': 296, 'minimum_access_bytes': 289, 'source_comparison': 'JUCE7.0.12 AudioBuffer<float> declaration andmove match; linkedversion not established', 'applicability': 'selected embedded source/wrapper buffers; standalone allocation/constructor ABI not asserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| channels | 0x0 | int32 | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| frames | 0x4 | int32 | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| allocation_bytes | 0x8 | uint64 | scalar; pointertable aligned16 plus planar float32 storage | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| channel_pointers | 0x10 | float** | points toinlinecache orowned pointertable; resize/build writes terminalNULL, inline move747520 copiesonlyactivechannels | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| storage | 0x18 | native heap/inline storage pointer | owned native heap allocation;741170 frees then reallocates using calloc when clear flag input true, otherwise malloc; zero size yieldsNULL | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| is_clear | 0x120 | uint8 boolean | scalar; fullclear sets1, partialclear sets0;flag1 skipszeroing | captures/revalidation-20261020/audio-acquisition/static-v1/audioBufferClearRange.json |
| inline_channel_pointers | 0x20 | float*[32] | self-relative inlinecache chosen whenchannels<32; otherwise usesheap pointertable | captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json |

**生命周期：** {'construct': 'Selected owners inline ctor: channels/frames/allocationbytes0, planes=self+20,storageNULL,is_clear0; no hidden allocation before prepare', 'retain': '747520 move transfers allocation+18 and dimensions/allocationbytes/clearflag; >=32 channels transfers plane pointer, <32 rebuilds destination inline plane pointers; source dimensions/bytes/storage cleared;7409A0 copy assignment handles self assignment, resizes when dimensions differ, then clears destination if source is_clear, otherwise copies frames*4 bytes per channel and clears destination is_clear flag', 'release': 'stream dtorB52EA0 frees recorded storage; precise standalone destructor unresolved', 'invalidation': 'source buffer reallocation or stream disposal;740C40 resizing may replace allocation and all channel pointers. 741170 frees old allocation before malloc/calloc replacement and throws on nonzero-size allocation failure; no retained alias survives replacement', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b52ea0.json', 'captures/revalidation-20261020/audio-acquisition/static-v1/audioBufferClearRange.json', 'captures/revalidation-20261020/audio-acquisition/static-v2/buildOwnedAudioBlock.json', 'captures/model-inventory-20261023/functions/0x140747520.json', 'captures/model-inventory-20261023/functions/0x1407409a0.json', 'captures/model-inventory-20261023/functions/0x140740c40.json', 'captures/model-inventory-20261023/functions/0x140741170.json']}


**范围与限制：**

- Standalone default/copy constructor entry ABI is notcertified; selected graph uses proveninline ctor/move/copyassignment/resize paths.

## AudioSourceChannelInfo

input_value；16-byte render descriptor passed to audio-source virtualslot3

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| buffer | 0x0 | AudioSampleBuffer* | borrowed mutable output buffer; no refretain | captures/model-inventory-20261023/functions/0x140e5e4b0.json |
| start_frame | 0x8 | int32 | frame offset into each destination plane | captures/model-inventory-20261023/functions/0x140e5e4b0.json |
| frame_count | 0xc | int32 | requested render frames | captures/model-inventory-20261023/functions/0x140e5e4b0.json |

**生命周期：** {'construct': 'source wrapper builds stack16-byte descriptor for downstream slot3', 'retain': 'render call borrows descriptor/buffer; owns neither', 'release': 'no cleanup beyond caller stack scope', 'invalidation': 'render return; buffer reallocation invalidates plane aliases', 'evidence': ['captures/model-inventory-20261023/functions/0x140e5e4b0.json']}

- AudioSampleBuffer：borrows object/planes for synchronous rendering

## AudioSourceReset

native_class；stream+0x74190 embedded audio interface; vtable141595860

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| position | 0x18 | int64 samples | scalar; seek consumes RDX | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f120.json |
| init_rate | 0x20 | double | scalar; init consumes XMM2 | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| project | 0x8 | Project* | borrowed; init reads project track_count | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| audio_layout | 0x10 | int32 selector | scalar; written by stream prepare | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140746770.json |
| flag29 | 0x29 | uint8 | scalar; init clears0; meaning unresolved | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| track_buffer | 0x30 | AudioSampleBuffer | embedded; channels=2*trackcount, frames=2*inputframes | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| stereo_buffer | 0x158 | AudioSampleBuffer | embedded; channels2, frames=2*inputframes | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| track_sources | 0x742e8 | AudioSourceTrackRecord** | owns pointer array and56B records;741F90 destroys transport/reader thenfreesrecords | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f740.json |
| track_source_count | 0x742f4 | int32 | scalar | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json |
| mode28 | 0x28 | uint8 | constructor fourtharg; meaning unresolved | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f740.json |
| render_pool | 0x280 | AudioRenderPool | embedded; constructorB62A00(mode1) | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f740.json |
| flag742F8 | 0x742f8 | int32 | constructor0; meaning unresolved | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f740.json |

**生命周期：** {'construct': 'B3F740 storesProject+8,mode/position/rate, initializesbothAudioSampleBuffers andrenderpoolB62A00; createsone56-byte record perProjectTrack and initializesviaB3E630', 'retain': 'borrowed embedded interface', 'release': '741F20 deletes owned trackrecords through741F90, frees two poolvectorbackings, destroys128poolslots3200B, frees second bufferstorage368 thenfirst72; borrowedProject remains borrowed', 'invalidation': 'stream disposal', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f120.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f740.json']}

- Project：borrows Project at+8 for channelcount
- AudioSampleBuffer：embeds track and stereo buffers

**语义未定：**

- Remaining reset-processing scalar friendly names/units.

**范围与限制：**

- Unaccessed intervals between selected samplebuffers/pool/trackrecord members are not asserted as fields or padding; selected pool storage and producer reservation protocol are modeled on AudioRenderPool.

## AudioSourceTrackRecord

native_class；56-byte pertrackrecord allocated byB3F740

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| track | 0x0 | Track* | borrowed currentProjecttrack | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f740.json |
| time_offset_samples | 0x8 | int64 sample count | scalar; TimeAxis seconds(track.main_reference.time_offset)*source_rate, truncated | captures/model-inventory-20261023/functions/0x140b3e800.json; captures/model-inventory-20261023/functions/0x140b52180.json |
| delay_samples | 0x10 | int64 sample count | scalar; max(time_offset_samples-source.position,0); transport seeks max(source.position-time_offset_samples,0) | captures/model-inventory-20261023/functions/0x140b3e800.json; captures/model-inventory-20261023/functions/0x140b52180.json |
| range_begin_samples | 0x18 | int64 sample count | scalar; time-interface onset converted throughTimeAxis*rate | captures/model-inventory-20261023/functions/0x140b3e800.json; captures/model-inventory-20261023/functions/0x140b52180.json |
| range_end_samples | 0x20 | int64 sample count | scalar; max(time-interface onset,end) converted throughTimeAxis*rate | captures/model-inventory-20261023/functions/0x140b3e800.json; captures/model-inventory-20261023/functions/0x140b52180.json |
| reader | 0x28 | AudioReaderWrapper* | owned; replaced/deleted inB3E630 and741F90 | captures/model-inventory-20261023/functions/0x140b3e630.json; captures/model-inventory-20261023/functions/0x140741f90.json |
| transport | 0x30 | NativeAudioTransport* | owned; replaced/deleted inB3E630 and741F90 | captures/model-inventory-20261023/functions/0x140b3e630.json; captures/model-inventory-20261023/functions/0x140741f90.json |

**生命周期：** {'construct': 'B3F740 allocates56/initpointers thenB3E630(source,index)', 'retain': 'owned in SourceResettrackarray', 'release': '741F90 removes eachpointer, deletes transport+30 thenreader+28 thennativefrees56-byte record; finally freesowningarray backingallocation', 'invalidation': 'source tracklist update/stream disposal', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3f740.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140b3eee0.json', 'captures/model-inventory-20261023/functions/0x140b3e630.json', 'captures/model-inventory-20261023/functions/0x140741f90.json']}

- Track：borrowed
- AudioReaderWrapper：owned pointer+28; deleted after transport
- NativeAudioTransport：owned pointer+30; deleted first

## Automation

raw C++ model；{'rtti': '0x1418B5630', 'allocation_bytes': 144, 'allocation_evidence': 'captures/revalidation-20261018/automation-clone-v1/static-v2/functions/clone.json', 'access_span_bytes': 144, 'tree_state_roles': {'base_50': 'canonical ordinary points; during selection staging contains unselected points', 'selected_60': 'staged selected points, rebuilt from original on shift', 'original_70': 'original selected snapshot; retained across successive shifts', 'working_80': 'complete composed map; scalar evaluator prefers it when nonempty', 'enumeration_branch': 'getAll/getPoints can return empty when base count is0 despite nonempty selected/working trees', 'clone_branch': 'detached clone copies base tree only, does not copy staged working/original/selected trees'}, 'base_layout_owner': 'Shared ScriptableNestedObject/NestedObject inventory owns inherited fields. Concrete RTTI adjustments and metadata slot proved by ctor/copy/dtor paths; method/field graph audit must include shared owner facts.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* (14159CA50) | static image | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| scriptable_base | 0x0 | ScriptableNestedObject subobject | inline base | captures/revalidation-20261018/automation-clone-v1/static-v2/functions/assign.json |
| interpolation | 0x38 | int32 enum: 0 linear,1 cosine,2 cubic | inline value | captures/revalidation-20261018/automation-clone-v1/static-v2/functions/getInterpolationMethod.json |
| type_id | 0x40 | uint32 | inline value | captures/revalidation-20261018/automation-clone-v1/static-v2/functions/assign.json |
| type_suffix | 0x48 | JUCE String (8B owned refcounted pointer) | refcounted String storage | captures/revalidation-20261018/automation-clone-v1/static-v2/functions/assign.json |
| base_points | 0x50 | AutomationTree {node* head,uint64 count} | owns sentinel and all tree nodes | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| selected_points | 0x60 | AutomationTree {node* head,uint64 count} | owns sentinel and all tree nodes | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| selected_original_points | 0x70 | AutomationTree {node* head,uint64 count} | owns sentinel and all tree nodes | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| working_points | 0x80 | AutomationTree {node* head,uint64 count} | owns sentinel and all tree nodes | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |

**生命周期：** {'construct': 'clone BODY BB9940 allocates144B then BE39D0; ctor initializes four independent48B tree sentinels, BE2EA0 copies only BASE and script metadata', 'retain': 'native result wrapper owns reference; raw pointer is borrowed', 'release': 'deleting dtor769E60 calls70C5E0;70C5E0 destroys working/original/selected/base trees via70F090, releases suffix String,script metadata+30,base709990; deleting wrapper frees complete allocation iff flags&1', 'invalidation': 'borrowed pointers invalidated by host parent removal/destruction; tree node pointers additionally invalidated by add/remove/simplify/stage/shift/commit', 'evidence': ['captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json', 'captures/model-inventory-20261023/functions/0x140769e60.json', 'captures/model-inventory-20261023/functions/0x14070c5e0.json', 'captures/model-inventory-20261023/functions/0x14070f090.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json', 'captures/revalidation-20261018/automation-transient-v1/static-v1/functions/stage.json', 'captures/revalidation-20261018/automation-transient-v1/static-v1/functions/shift.json', 'captures/revalidation-20261018/automation-transient-v1/static-v1/functions/commit.json', 'captures/revalidation-20261018/automation-transient-v1/static-v1/functions/evaluateCore.json', 'captures/revalidation-20261018/automation-transient-v1/static-v1/functions/getAll.json']}

- ScriptableNestedObject：base at complete+0
- AutomationTree：owns four headers and their nodes
- CurveDefinition：type_id/type_suffix select record
- AutomationParameterId：inline16B key atcomplete+40, suffixrefcounted
- JuceString：owned native String values in identified fields

## AutomationChangeEvent

native notification object；{'allocation_bytes': 64, 'primary_vtable': '0x14159CAE0', 'callback_entry': '0x140F50CB0; concrete eventvtable slot1'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/model-inventory-20261023/functions/0x140be2fb0.json |
| references | 0x8 | int32 initialized0 | inline value | captures/model-inventory-20261023/functions/0x140be2fb0.json |
| callback_link | 0x10 | RefCountedTargetLink* | owned optional link reference; initial NULL; deleting event decrements link refs+8 and deletes onlastowner | captures/model-inventory-20261023/functions/0x140769eb0.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| changed | 0x18 | uint8 initialized1 | inline value | captures/model-inventory-20261023/functions/0x140be2fb0.json |
| changed_range | 0x20 | int64[2] | inline value | captures/model-inventory-20261023/functions/0x140be2fb0.json |
| total_range | 0x30 | int64[2] | inline value | captures/model-inventory-20261023/functions/0x140be2fb0.json |

**生命周期：** {'construct': 'mutation allocates64B and publishes affected/whole range; nativeD9B120 forwards event', 'retain': 'D9B120 takes owned descriptor, builds NativeObjectPath, transfers event and moved path vectors toD99CE0 forrooted source', 'release': 'missing-root path invokes event virtual deleting slot0(flags1); rooted path is consumed byD99CE0 (downstream final-release leaf not included here); deletingdtor 0x140769eb0 releasesoptional+10 reference byatomicoldrefs1 ->pointee virtualslot0(flags1), thenfrees eventifflags&1', 'invalidation': 'borrowed event only valid during notification unless retained by verified native owner', 'evidence': ['captures/model-inventory-20261023/functions/0x140be2fb0.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/model-inventory-20261023/functions/0x140769eb0.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：notification owns built source path until transfer/cleanup
- RefCountedTargetLink：callbackF50CB0 reads event+10 link,link+10 target,checks bothNULL theninvokes targetvirtualslot1; link ownership independentof target lifetime

## AutomationParameterId

native value key；{'size_bytes': 16, 'automation_inline_offset': 64}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| type_id | 0x0 | uint32 | inline value | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json |
| suffix | 0x8 | JUCE String | owned refcountedString when materialized as native value; inline Automation owns its reference | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json |

**生命周期：** {'construct': 'host copies typeid and retains suffix before passing owned key to706CD0; unknownid falls back tofirstdefinition; type9 changes displayname tosuffix and typeName tovocalMode_+suffix', 'retain': 'copying key retains suffixString even for non-type9', 'release': '706CD0 consumes input suffix reference; inline Automation suffix reference remains separately owned', 'invalidation': 'temporary key storage validonlythrough synchronous constructor call; String allocation retained by eachrealowner', 'evidence': ['captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json']}

- CurveDefinition：typeid lookup of11 staticrecords; type9 suffix specialization
- JuceString：owned native String values in identified fields

## AutomationPointAction

native undo action；{'allocation_bytes': 104, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140be2fb0.json', 'primary_vtable': '0x14159DEE8'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |
| target_path | 0x8 | NativeObjectPath (56B) | owns two int32 vectors | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json; captures/model-inventory-20261023/functions/0x140d9a550.json |
| first_perform | 0x40 | uint8 initially1 | inline value | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |
| new_points | 0x48 | AutomationTree | owns snapshot tree | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |
| old_points | 0x58 | AutomationTree | owns snapshot tree | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |

**生命周期：** {'construct': 'C17830 builds two tree snapshots from consumed arrays; model virtual+38 forwards action to host history', 'retain': 'host UndoManager owns accepted action', 'release': '775AD0 destroysoldtree+58/newtree+48 via70F090, releasespathvectors+20/+8 via7035C0, frees104B actionifflags&1', 'invalidation': 'first perform skips replay because mutation already applied; redoC13750 resolves current target, removes old keys thenadds new; undoC139D0 swaps old/new; deleted target resolution can fail', 'evidence': ['captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json', 'captures/model-inventory-20261023/functions/0x140775ad0.json', 'captures/revalidation-20261018/automation-setters-v1/static-v3/pointsActionRedo.json', 'captures/revalidation-20261018/automation-setters-v1/static-v3/pointsActionUndo.json']}

- AutomationTree：owns old/new independent snapshot trees
- AutomationPointArray：constructor consumes two arrays into trees
- NativeObjectPath：owned inline path at+8; resolve uses a temporary consumed copy

## AutomationPointArray

temporary owned contiguous container；{'header_bytes': 16, 'element_stride_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| data | 0x0 | AutomationPointRecord* | owns allocated backing storage | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |
| capacity | 0x8 | int32 | inline value | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |
| count | 0xc | int32 | inline value | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |

**生命周期：** {'construct': 'host array growth711380; headers initialized zero', 'retain': 'caller owns temporary; action constructor consumes old/new arrays and frees backing buffers', 'release': 'A16150 native deallocator for backing memory', 'invalidation': 'resize/destruction invalidates all elements', 'evidence': ['captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json']}

- AutomationPointRecord：contiguous elements
- JuceArrayHeader：16B header instantiated for16B nativepoint records (not Var)

## AutomationPointRecord

temporary native value record；{'size_bytes': 16, 'not': 'script16B Var or public double-valued point'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| blick | 0x0 | int64 | inline value | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |
| value | 0x8 | float32 | inline value | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |
| padding | 0xc | 4B padding | inline value | captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json |

**生命周期：** {'construct': 'getter/native mutation copies tree key/value into16B record', 'retain': 'inline array element', 'release': 'owning temporary array frees backing storage', 'invalidation': 'temporary array resize or destruction', 'evidence': ['captures/revalidation-20261018/automation-setters-v1/static-v2/pointsActionCtor.json']}


## AutomationTree

owned ordered container；{'header_bytes': 16, 'node_allocation_bytes': 48, 'not': 'contiguous point vector'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| head | 0x0 | AutomationTreeNode* sentinel | owns sentinel/root topology | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| count | 0x8 | uint64 | inline value | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |

**生命周期：** {'construct': 'host allocates48B sentinel with links self, color/nil word0101; count0', 'retain': 'header is inline; no independent retention', 'release': '70F090 recursively frees all realnodes via710820/9E598C, thenfrees48B sentinel via9E598C', 'invalidation': 'mutation invalidates borrowed nodes', 'evidence': ['captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json', 'captures/model-inventory-20261023/functions/0x14070f090.json']}

- AutomationTreeNode：owns48B sentinel and data nodes

## AutomationTreeNode

raw tree allocation；{'allocation_bytes': 48, 'layout': 'MSVC ordered tree node, float32 payload', 'padding_ranges': ['+1A..+1F', '+2C..+2F'], 'sentinel_payload': 'nil sentinel owns no valid point payload'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| left | 0x0 | node* | non-owning topology link | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| parent | 0x8 | node* | non-owning topology link | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| right | 0x10 | node* | non-owning topology link | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| color | 0x18 | uint8 | inline value | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| nil | 0x19 | uint8 | inline value | captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json |
| blick | 0x20 | int64 | inline value | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPoints.json |
| value | 0x28 | float32 | inline value | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPoints.json |

**生命周期：** {'construct': 'host constructor', 'retain': 'borrowed only while owning tree remains stable', 'release': 'owning host tree releases allocation', 'invalidation': 'parent removal, replacement, undo/redo or owner destruction can invalidate borrowed pointers', 'evidence': ['captures/revalidation-20261018/automation-setters-v1/static-v4/automationCtor.json']}


## CallContext

native method invocation frame；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| self | 0x0 | Var* | borrowed for call; callee may explicitly copy | sdk/backend/live/sv_layout.h:3741 |
| arguments | 0x8 | Var* contiguous argv | borrowed for call | sdk/backend/live/sv_layout.h:3741 |
| argc | 0x10 | int32 | inline | sdk/backend/live/sv_layout.h:3741 |

**生命周期：** {'construct': 'call-local24B with4B trailing alignment', 'retain': 'context itself never retained', 'release': 'caller owns argument cleanup', 'invalidation': 'call return; escaping values need native copy', 'evidence': ['sdk/backend/live/sv_layout.h:3741']}

- Var：self and arguments

## ComputedAttributesResult

native_Var_result_projection；ARRAY<DICT{accent:STRING,rapTone:DOUBLE\|VOID,rapIntonation:DOUBLE\|VOID,phonemes:ARRAY<DICT{symbol:STRING,language:STRING,activity:DOUBLE\|VOID,position:DOUBLE\|VOID}>}>

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |

**生命周期：** {'construct': 'Body constructsnative Var ARRAY; dictionariesareDynamicObject; no rawcachepointerescapes', 'retain': 'Result independentlyownsStrings/arrays/dictionaries; sourcecacheborrowendsatreturn', 'release': 'OrdinaryVar/array/dictionarytypedrelease; temporaryarraysdisposedaftertransfer', 'invalidation': 'Last returnedVar owner release', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc7cb0.json']}

- ComputedNoteCache：result dependency
- ComputedNoteVariant：result dependency
- ComputedPhoneme：result dependency
- DynamicObject：result dependency
- VarArray：result dependency
- Var：result dependency

## ComputedCacheController

native_cache_production_owner_prefix；496B observed controller prefix through constructorB38B00; no standaloneallocation or enclosinghostcontext size asserted

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| nested | 0x00 | NestedObject;48B | inherited_owner | captures/model-inventory-20261023/functions/0x140b38b00.json |
| job_callbacks | 0x30 | vptr1415955F8;slot1 startB33DE0/slot2 completedB33CE0 | inline_borrowed_callback_interface | captures/model-inventory-20261023/functions/0x140b38b00.json |
| application_observer | 0x38 | vptr1415956D0 | borrowed_external_registration | captures/model-inventory-20261023/functions/0x140b38990.json |
| registry_observer | 0x40 | vptr1415955C0 | borrowed_external_registration | captures/model-inventory-20261023/functions/0x140b38990.json |
| publisher_vptr | 0x48 | vptr141595618; initializedbyB44D00 | static | captures/model-inventory-20261023/functions/0x140b38b00.json |
| publisher_lifetime | 0x50 | NativeSharedPtr<NativeSharedBooleanControl>;truebyte payload | shared_control_owned | captures/model-inventory-20261023/functions/0x140b44d00.json |
| pool | 0x60 | NativeThreadPool;248B | embedded_owner | captures/model-inventory-20261023/functions/0x140b38b00.json |
| table | 0x158 | ComputedCacheTable;32B | embedded_owner | captures/model-inventory-20261023/functions/0x140b38990.json |
| gate | 0x178 | WindowsCriticalSection;40B | embedded_os_resource | captures/model-inventory-20261023/functions/0x140b38b00.json |
| project | 0x1A8 | Project* orNULL | borrowed | captures/model-inventory-20261023/functions/0x140b34c80.json |
| completed | 0x1B0 | ComputedCacheResultQueue;64B | embedded_owner | captures/model-inventory-20261023/functions/0x140b38990.json |

**生命周期：** {'construct': 'B38B00 initializes nestedprefix, constructs248B pool96, installs secondarycallbacks, constructs24B lifetimeprefix72, zeroestable344 andProject424, initializes gate376 andcompletionqueue432; registers borrowedobserveraddresses56/64', 'retain': 'Host-owned containing object; no independent controller refcount inferred.', 'release': 'B38990 locks gate376, callsB35600, removes/cancels jobs(timeout5000), unregisters observeraddresses, unlocks, destroyscompletionqueue73F920, deletesgate, destroysstore/rows, releases publisher lifetime73F3A0, disposespoolF3B4B0, then nested709990', 'invalidation': 'Host controller lifetime; selectedgetters borrow existing table views without retainingcontroller', 'evidence': ['captures/model-inventory-20261023/functions/0x140b38b00.json', 'captures/model-inventory-20261023/functions/0x140b38990.json', 'captures/model-inventory-20261023/functions/0x14073f920.json', 'captures/model-inventory-20261023/functions/0x14073f3a0.json']}

- NativeThreadPool：B38B00 constructs at96 throughF3B590;B38990 removes jobs then disposes at96 throughF3B4B0
- ComputedCacheTable：owns embedded344 table; destructor disposes persistentstore368 and rows344 through73ED10/73EE70
- ComputedCacheResultQueue：owns embedded432 completionqueue; callbackB33CE0 receives adjustedcontroller+48 and usesrelative384
- NativeSharedBooleanControl：B44D00 initializes true-lifetime owner atpublisher+8;73F3A0 releases it
- NestedObject：initial48B ownershipcells zeroed and709990 disposed
- Document：borrowed enclosing host root: getter environment.document8+28E0 iscontroller.table344; A89620 constructs controller atDocument2788 andA87A10 disposes same prefix
- NativePublisherDispatcher：B44CA0 withno727B10dispatcher immediatelyvirtual-deletes event; otherwiseB43F90 transfersowned32Benvelope intoimmediatequeue andweak-gates borrowedpublisher
- NativePublisherEventEnvelope：ordinary event transfer/drop/drain/destruction now traced throughB44CA0/B43F90/B44270/743FB0/743EA0; selected immediate mapgrowth744680 traced separately
- ComputedCachePublicationOperation：B338F0 consumes a result packet and constructs the owned publication event; D9B120 receives it

**范围与限制：**

- Unaccessed padding1A0hex..1A7hex and unrelated observer/UI implementations are not expanded. Callback secondaryobject offset48 is independently verified by originalPE COL141607CA0. Cache production support is not direct getter call reachability.
- Document is a borrowed host root for selected getters; its complete UI/process lifetime is an external boundary, while this embedded controller's actual constructor/destructor calls are proved.

## ComputedCachePublicationOperation

native_model_change_event；56B allocation B338F0; vtable141595630; common ModelChangeEvent24B prefix

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| track_index | 0x18 | int32 | value | captures/model-inventory-20261023/functions/0x140b338f0.json |
| reference_index | 0x1C | int32 | value | captures/model-inventory-20261023/functions/0x140b338f0.json |
| note_index | 0x20 | int32; initialized -1 then copied from packet8 | value | captures/model-inventory-20261023/functions/0x140b338f0.json |
| changed_indices | 0x28 | JUCE array<int32>; pointer28/capacity30/count34 | owned_array_moved_from_packet68 | captures/model-inventory-20261023/functions/0x140b338f0.json |

**生命周期：** {'construct': 'B338F0 allocates56B, zeroes fields, installs vtable, moves packet68 array and copies three indices', 'retain': 'Notification queue owns event after D9B120; no packet alias survives the move.', 'release': '73F800 clears count34, frees buffer28, releases optional attachment10 and frees56B when deleting flags&1', 'invalidation': 'Asynchronous notification consumption/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b338f0.json', 'captures/model-inventory-20261023/functions/0x14073f800.json']}

- ModelChangeEvent：embedded common24B polymorphic event prefix; optional attachment10 released by reference count8
- ComputedCacheResultPacket：moves changed-index buffer from packet68 and clears source pointer/capacity/count
- AsyncModelNotification：D9B120 transfers event to asynchronous notification with flag1

## ComputedCacheResultPacket

native_owned_worker_result；136B allocated inlineB359F0; transferred throughB33CE0, consumedB338F0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| track_index | 0x00 | int32 | value | captures/revalidation-20261019/computed-pitch/prerequisite-run-static/run.json |
| reference_index | 0x04 | int32 | value | captures/revalidation-20261019/computed-pitch/prerequisite-run-static/run.json |
| note_index | 0x08 | int32; -1 allnotes | value | captures/revalidation-20261019/computed-pitch/prerequisite-run-static/run.json |
| discarded | 0x0C | uint8 boolean | value | captures/model-inventory-20261023/functions/0x140b338f0.json |
| cache_snapshot | 0x10 | ComputedReferenceCache;88B independent snapshot | embedded_owner | captures/revalidation-20261019/computed-pitch/prerequisite-run-static/run.json |
| changed_notes | 0x68 | JUCE int32 array; data68/capacity70/count74 | owned_array | captures/model-inventory-20261023/functions/0x140b338f0.json |
| note_intervals | 0x78 | JUCE array of8B{int32 begin,end}; data78/capacity80/count84 | owned_array | captures/revalidation-20261019/computed-pitch/prerequisite-run-static/run.json |

**生命周期：** {'construct': 'B359F0 allocates136B and initializes inline88B snapshot; intervals fromB33340 transferred into78; B35ED0 fillschangednotes68', 'retain': 'Exclusive move from work item to locked result queue; no packet refcount', 'release': '73F9F0/73F920 orB338F0 freeinterval78/changed68,73F110 destroyscache10,thenfree136B; B338F0 may firsttransfer ownednotedata into persistentcache', 'invalidation': 'Worker result consumed or dropped; packet pointer cannot outlive queue consumption', 'evidence': ['captures/revalidation-20261019/computed-pitch/prerequisite-run-static/run.json', 'captures/model-inventory-20261023/functions/0x140b338f0.json', 'captures/model-inventory-20261023/functions/0x14073f9f0.json', 'captures/model-inventory-20261023/functions/0x14073f920.json']}

- ComputedReferenceCache：B321D0 clones worker's snapshot into packet10; B338F0 moves changed variant arrays into persistentcache then destroys remaining packet graph
- ComputedCacheWorkItem：item58 exclusive packet owner until B33CE0 moves pointer and clears item58

## ComputedCacheResultQueue

native_locked_packet_owner；64B controller+1B0hex prefix, selected callback+180hex; reservedlock48B then16B pointerarray

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| lock | 0x00 | WindowsCriticalSection;40B | embedded_os_resource | captures/model-inventory-20261023/functions/0x140b38b00.json |
| packets | 0x30 | ComputedCacheResultPacket** | exclusive_children_and_owned_storage | captures/model-inventory-20261023/functions/0x140b33ce0.json |
| capacity | 0x38 | int32 | value | captures/model-inventory-20261023/functions/0x140b33ce0.json |
| count | 0x3C | int32 | value | captures/model-inventory-20261023/functions/0x14073f920.json |

**生命周期：** {'construct': 'B38B00 initializes embeddedlock432 andemptyarray480/488', 'retain': 'Exclusive packet transfer; mutex protects storage operations, not external raw-pointer leases.', 'release': '73F920 destroys packets/array then deletes lock; B38990 invokes it atcontroller432', 'invalidation': 'Publication consumptionB338F0 orcontroller destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b38b00.json', 'captures/model-inventory-20261023/functions/0x140b38990.json', 'captures/model-inventory-20261023/functions/0x14073f920.json']}

- ComputedCacheResultPacket：B33CE0 moves job58 pointer and clears source before lockedappend;73F920 recursively destroys pendingpackets thenfreesarray
- WindowsCriticalSection：B38B00 initializes;73F920 deletes after owner cleanup

**范围与限制：**

- Bytes28hex..2Fhex after OS40B lock are unaccessed reservation/padding; no field inferred.

## ComputedCacheStatusMessage

native_queued_notification_envelope；24B allocation on B359F0 status3; vtable141595748

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | RefCountedNativeObject | inline_refcounted_prefix | captures/revalidation-20261019/computed-pitch/prerequisite-run-static/run.json; captures/model-inventory-20261023/functions/0x140b33750.json |
| job | 0x10 | ComputedCacheWorkItem* | borrowed_no_retain_or_release | captures/model-inventory-20261023/functions/0x140b33790.json |

**生命周期：** {'construct': 'B359F0 allocates24B, refs0, installs141595748 and rawjob16, then postsF50920', 'retain': 'Native queue owns its accepted message reference; envelope owns no job reference.', 'release': 'B33750 frees wrapper whenflags1; no cleanup/retain of job16', 'invalidation': 'Queue delivery/disposal; rawjob lifetime is not proved by wrapper ownership', 'evidence': ['captures/revalidation-20261019/computed-pitch/prerequisite-run-static/run.json', 'captures/model-inventory-20261023/functions/0x140b33750.json', 'captures/model-inventory-20261023/functions/0x140b33790.json']}

- NotificationMessageQueue：F50920 posting uses existing generic message retain/delivery/rejection contract
- ComputedCacheWorkItem：only borrowed pointer; wrapper destruction does not extend or dispose job lifetime

**范围与限制：**

- B33790 builds inline callback target141595660 with rawjob+8 and passes it toAE7280(703B10singleton,...). UI callback implementation is excluded; no safe delayed job lifetime or additional ownership is inferred.

## ComputedCacheTable

native_two_level_cache_index；32B native cache table: JUCE owned-row array0, borrowed Project10, owned persisted-cache helper18; B316A0 resets/builds it; getter reaches its base at environment-context+28E0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| track_rows | 0x00 | ComputedTrackCacheRow** | owned_children | captures/model-inventory-20261023/functions/0x140b33570.json |
| track_count | 0x0C | int32 | value | captures/model-inventory-20261023/functions/0x140b33570.json |
| track_capacity | 0x08 | int32 | value | captures/model-inventory-20261023/functions/0x140b316a0.json |
| project | 0x10 | Project* | borrowed | captures/model-inventory-20261023/functions/0x140b316a0.json |
| persistent_store | 0x18 | ComputedPersistentCacheStore* orNULL | exclusive_owner | captures/model-inventory-20261023/functions/0x140b316a0.json |

**生命周期：** {'construct': 'B316A0 replaces Project10, destroys prior helper18 via73ED10,73EE70 clears/frees24B rows, freesoldouterbufferifcapacitynonzero and resetscapacity. Allocates24B rowperProject.tracksC0/countCC throughB31DB0 and growsouterbuffer703490;allocates88B persisted-cache helper18.', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': 'B31CB0 destroys owned store18 through73ED10(table,store), recursively destroys all24B rows through73EE70, clears countC and frees rowpointer allocation0. B316A0 projectreset also performs the same recursive graph before replacement.', 'invalidation': 'B316A0 project reset/rebuild or owner destruction; Track insert/removeB35000 changesindexing and invalidatesborrowed rowviews', 'evidence': ['captures/model-inventory-20261023/functions/0x140b33570.json', 'captures/model-inventory-20261023/functions/0x140b316a0.json', 'captures/model-inventory-20261023/functions/0x140b35000.json', 'captures/model-inventory-20261023/functions/0x14073ee70.json', 'captures/model-inventory-20261023/functions/0x140b31cb0.json']}

- ComputedTrackCacheRow：table[Track.index] then row[main0 or extra+1]
- NoteGroupReference：typed borrowed lookup key; uses mainflag50/provider28/parentTrack
- Project：borrowsProject10andusesactualTrackC0/countCC
- ComputedPersistentCacheStore：exclusive88B helper18; restoresownednote/variantpayloadsbyidentity

## ComputedCacheWorkItem

native_async_cache_job；304B allocated byB34290/B34C80; ctorB37460; destructor73F500; primarytable141595648

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| indices | 0x48 | int32[3] track/reference/note | value | captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json |
| result | 0x58 | ComputedCacheResultPacket* orNULL | exclusive_owner | captures/model-inventory-20261023/functions/0x14073f500.json |
| controller | 0x60 | native cache controller* | borrowed | captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json |
| snapshot | 0x68 | ComputedReferenceCache;88B independent copy | embedded_owner | captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json |
| parameters | 0xC0 | ComputedJobParameters | embedded_owner | captures/model-inventory-20261023/functions/0x14073f500.json |
| shared_0xf8 | 0xf8 | NativeSharedPtr | shared_control_owned | captures/model-inventory-20261023/functions/0x14073f500.json |
| shared_0x108 | 0x108 | NativeSharedPtr | shared_control_owned | captures/model-inventory-20261023/functions/0x14073f500.json |
| engine_cancellation | 0x118 | NativeSharedPtr<NativeSharedAtomicInt32Control.value>; payload is4B atomic cell | shared_control_owned | captures/model-inventory-20261023/functions/0x140b37460.json; captures/model-inventory-20261023/functions/0x140b35600.json |
| flags | 0x128 | uint8[4] controls298/299 observed by worker/inference; semantics pending | value | captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json |
| job_base | 0x00 | NativeThreadPoolJob;72B | inherited_owner | captures/model-inventory-20261023/functions/0x140b37460.json |

**生命周期：** {'construct': 'B37460 constructs304B job and clones persistent88B cache throughB321D0; queues throughF3B3E0', 'retain': 'The three getters do not retain a job; its listener/shared-payload owners and copied snapshot have independent proved cleanup. Complete controller queue ownership policy is outside this selected prefix.', 'release': '73F500 releases three shared pairs,718CE0 parametersC0,73F110 snapshot68,remainingresult58 graph,locked listener state8083A0 at20,andname8. Deletingwrapper allocation disposal requires virtualslot0 owner; actualvirtualslot0=73F4C0calls73F500thenfrees304Ballocationwhenflags&1', 'invalidation': 'Queue completion/cancellation/destruction; raw model links in snapshot remain borrowed', 'evidence': ['captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json', 'captures/model-inventory-20261023/functions/0x14073f500.json']}

- ComputedReferenceCache：owns independent working snapshot68; creates/resizes176B variants and derived note intervals/pitch
- NativeSharedPtr：three pairsF8/108/118 release via strong8/weakC slots0/1
- ComputedCacheResultPacket：exclusive result58; B33CE0 moves to queue
- ComputedJobParameters：owns embedded56BstateatC0
- NativeListenerListState：B37460 initializes fourpointerwords20..38 andmodeDWORD40;73F500 disposes job+20 through locked-list destructor8083A0; shared model owns concrete array/iteration/control contracts
- NativeThreadPoolJob：72B base owns name/listeners and exposes borrowedpool plus lifecycle flags; previously flattened selected fields factored here
- NativeThreadPool：production support: submitF3B3E0 enables exclusive deletion;F07B40/removalF3B060→7486B0→73F4C0 closes conditional job disposal
- ComputedCacheStatusMessage：production support only: run status3 creates borrowed-job notification envelope
- ComputedCacheController：borrowed controller60; producer callback/lifetime support is separate fromgetterlookup
- NativeSharedAtomicInt32Control：B35600 obtains job280 payloadpointer and InterlockedExchangeDWORD1 before cancelling/notifying jobbase; only F8/108 backend schemas remain opaque
- ComputedLanguageSegment：B359F0 calls B35ED0; processing owns temporary 32B language partitions until return
- ComputedEngineNoteBatch：B359F0 calls B35820; B35820 calls B6AF00; B6AF00 constructs owned batches through B6D030 at B6AFC9/B6B35E and disposes them before return

**语义未定：**

- Selected4B choice-pool value interpretation remains unknown; job parameters+8 seating rows and+28 selected values now have traced widths and ownership.

**范围与限制：**

- Concrete backend shared pointee schemas are opaque beyond retained controls; complete controller queue implementation is outside the consumed job prefix.

## ComputedChoirProfileRow

native_owned_profile_array；16B nestedarray elementcopied71BB90anddestroyed71D730

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| values | 0x00 | int32stemindex*;AABCF0 assignsloopindex0..count-1 | owned_array | captures/model-inventory-20261023/functions/0x140aabcf0.json |
| capacity | 0x08 | int32 | value | captures/model-inventory-20261023/functions/0x14071bb90.json |
| count | 0x0C | int32 | value | captures/model-inventory-20261023/functions/0x14071bb90.json |

**生命周期：** {'construct': '71BB90allocates16Browarrayandindependentlycopieseach4BPODbufferthrough70F110', 'retain': "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied.", 'release': '71D730clearsrowcountandA16150-freesrowbuffer;718CE0thenfreesouterrowarray', 'invalidation': 'Jobprofiledestruction/replacement', 'evidence': ['captures/model-inventory-20261023/functions/0x14071bb90.json', 'captures/model-inventory-20261023/functions/0x14071d730.json']}


## ComputedChoirSeatIndex

native_seating_coordinate_value；8BtemporaryelementfromAB0260,consumedbyAABCF0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| row | 0x00 | int32;indexes16Browheaderarray | value | captures/model-inventory-20261023/functions/0x140aabcf0.json |
| column | 0x04 | int32;negativecolumnskipped;nonnegativeindexes4Bstemindexbuffer | value | captures/model-inventory-20261023/functions/0x140aabcf0.json |

**生命周期：** {'construct': 'AB0260 returnsJUCEarray<8Bcoordinate>;AABCF0 readsLOWDWORDrow/HIGHDWORDcolumn', 'retain': 'PODvaluecopyonly', 'release': 'AABCF0 clearscountandfreescoordinatebuffer;noelementdestructors', 'invalidation': 'Temporaryprofileconstructionlifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140aabcf0.json']}


## ComputedDatabaseLockWaiter

native_synchronization_array_element；16B allocation stride through712150; buffer belongs to database embeddedlock, not cached note data

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| storage | 0x00 | 16B inline record; internal field meanings unconsumed by computed paths | inline_opaque_value | captures/model-inventory-20261023/functions/0x140712150.json |

**生命周期：** {'construct': 'F36F50 initializes empty16B-stride array with capacity32 through712150', 'retain': 'No independent ownership or retain operation in consumed paths.', 'release': 'Resource73DC30/73DBB0 clears count and frees complete buffer without per-element destruction', 'invalidation': 'Synchronization owner destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140712150.json', 'captures/model-inventory-20261023/functions/0x14073dc30.json']}


**范围与限制：**

- Internal waiter field meanings; no pointer ownership inferred from16B stride.

## ComputedDatabaseRecursiveLock

native_embedded_recursive_lock；376B state constructedF36F50 atdatabase28; twoNativeWaitableEvent values

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| spin | 0x00 | atomicint32 compareexchange0/1 | synchronization_value | captures/model-inventory-20261023/functions/0x140d99730.json |
| event | 0x08 | NativeWaitableEvent;168B | embedded_value | captures/model-inventory-20261023/functions/0x140f36f50.json |
| secondary_event | 0xB0 | NativeWaitableEvent;168B | embedded_value | captures/model-inventory-20261023/functions/0x140f36f50.json |
| recursion_count | 0x158 | int32 | synchronization_value | captures/model-inventory-20261023/functions/0x140d99730.json |
| owner | 0x160 | 8B owner token;clearedonfinalunlock | synchronization_value | captures/model-inventory-20261023/functions/0x140d99730.json |
| waiters | 0x168 | JUCEarray<ComputedDatabaseLockWaiter>;16Bheader;initialcapacity32,count0 | owned_array | captures/model-inventory-20261023/functions/0x140712150.json |

**生命周期：** {'construct': 'F36F50 initializescomplete376Bstateandreserves32waiterentries', 'retain': 'Embeddedlockvalue; noindependentretain', 'release': 'Database73DC30/73DBB0 clearsrelativecount174 andfreesrelativebuffer168 beforedatabasefree; eventsinline', 'invalidation': 'Owningdatabase lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140f36f50.json', 'captures/model-inventory-20261023/functions/0x14073dc30.json']}

- NativeWaitableEvent：events8/B0 matchmanual_reset0,mutex8,condition58,triggeredA0 andsameF3AE70 signalconsumer
- ComputedDatabaseLockWaiter：owns16Bstridebuffer; noelementreleaseinfinalownerdestructor

**范围与限制：**

- Waiterfieldsemantics; genericwait/reset/STLprimitiveinternalscentralizedinNativeWaitableEvent.
- Wait/reset and its STL contracts are centralized in NativeWaitableEvent; this model references that owner instead of duplicating internals.

## ComputedEngineNote

native_engine_note_consumed_prefix；Atleast216B accessed; native factory interface slots4/6; shared control1415965A0 ownsrawpointer16

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| duration | 0x18 | float64 seconds | value | captures/model-inventory-20261023/functions/0x140b6d030.json |
| pitch | 0x20 | float32 semitones | value | captures/model-inventory-20261023/functions/0x140b6af00.json |
| kind | 0x24 | int32; transition handlingtests1 | value | captures/model-inventory-20261023/functions/0x140b6af00.json |
| text | 0x38 | NativeStdString | embedded_owned_string | captures/model-inventory-20261023/functions/0x140751050.json |
| pitch_frames | 0x90 | MSVC vector<float32>;24B header | owned_vector | captures/model-inventory-20261023/functions/0x140751050.json |
| result | 0xA8 | NativeSharedPtr<opaque engine note result> | shared_control_owned | captures/model-inventory-20261023/functions/0x140b69f50.json |
| phonemes | 0xB8 | MSVC vector<ComputedEnginePhoneme*>;24B header | owned_vector_and_pointees | captures/model-inventory-20261023/functions/0x140751050.json |
| left_dispersion | 0xD0 | float32 max(cache18or1C,0.01) | value | captures/model-inventory-20261023/functions/0x140b6af00.json |
| vibrato_dispersion | 0xD4 | float32 max(cache20,0.01) | value | captures/model-inventory-20261023/functions/0x140b6af00.json |
| pitch_edge_count | 0x00 | int32 transferredtoComputedNoteVariant28 | value | captures/model-inventory-20261023/functions/0x140b6edb0.json |
| rap_intonation | 0x58 | float32 transferredtoComputedNoteCache84 | value | captures/model-inventory-20261023/functions/0x140b6edb0.json |
| rap_tone | 0x5C | float32 transferredtoComputedNoteCache80 | value | captures/model-inventory-20261023/functions/0x140b6edb0.json |

**生命周期：** {'construct': 'Engineinterface slots4/6returnownedrawEngineNote;B6D030wraps in24B controlwithcounts8/C=1,payload16', 'retain': "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied.", 'release': '750E60strong-dispose->751050:750560destroysownedphones,B8vectorfree,releaseA8sharedresult,7035C0freefloatvector90,7012E0destroyStdString38,free rawnote', 'invalidation': 'LastNativeSharedPtr strong owner', 'evidence': ['captures/model-inventory-20261023/functions/0x140b6d030.json', 'captures/model-inventory-20261023/functions/0x140750e60.json', 'captures/model-inventory-20261023/functions/0x140751050.json']}

- NativeStdString：32BbyteString38 destroyed7012E0
- NativeSharedControlBlock：24Bconcretecontrol1415965A0slot0=750E60dereferencesownedrawnote16then751050; slot1=70F180 freescontrol
- ComputedEnginePhoneme：exclusive rawphonemepointersinvectorB8; eachdisposed750560

**范围与限制：**

- Nativeenginefactory totalallocationwidth and unconsumedfields; opaque resultA8pointee concrete schema. Engine note String/floatvector/phonemepointer/sharedcontrol disposalareclosed.

## ComputedEngineNoteBatch

native_owned_inference_note_batch；40B allocation inB6D030; owned104B rowvector plus variantcount/flags/timing

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| rows_begin | 0x00 | ComputedEngineNoteRecord* | owned_vector_and_elements | captures/model-inventory-20261023/functions/0x140b6d030.json |
| rows_end | 0x08 | one-past-used row* | vector_bound | captures/model-inventory-20261023/functions/0x140b6d030.json |
| rows_capacity_end | 0x10 | one-past-allocation row* | vector_bound | captures/model-inventory-20261023/functions/0x140b6d030.json |
| variant_count | 0x18 | int32 fromRefCache.count0 | value | captures/model-inventory-20261023/functions/0x140b6d030.json |
| flags | 0x1C | uint8[4]; leading/trailing transition flags observed1D/1E | value | captures/model-inventory-20261023/functions/0x140b6d030.json |
| leading_gap | 0x20 | float64 seconds | value | captures/model-inventory-20261023/functions/0x140b6d030.json |

**生命周期：** {'construct': 'B6D030allocates40B,initializesvector/flags/gap,andmovesbuilt104Browvectorintoobject', 'retain': "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied.", 'release': '72AA40releasesrowdoublevectors50/38andNativeSharedPtrvector0thenfreesouterrowbuffer; B6AF00frees40Bbatchallocation', 'invalidation': 'Inferencecall completion/rebuild', 'evidence': ['captures/model-inventory-20261023/functions/0x140b6d030.json', 'captures/model-inventory-20261023/functions/0x14072aa40.json', 'captures/model-inventory-20261023/functions/0x140b6af00.json']}

- ComputedEngineNoteRecord：owned104Brows; B68390flattens borrowedengine pointers into engine API arrays without retaining rawpointers

## ComputedEngineNoteRecord

native_inference_note_record；104B vector element; ctorB6A5A0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| engine_notes | 0x00 | MSVC vector<NativeSharedPtr<ComputedEngineNote>>;24B header | owned_vector_and_shared_controls | captures/model-inventory-20261023/functions/0x140b6a5a0.json |
| note_index | 0x18 | int32 primarycacheindex | value | captures/model-inventory-20261023/functions/0x140b6a5a0.json |
| other_note_index | 0x1C | int32 secondaryindex or-1 | value | captures/model-inventory-20261023/functions/0x140b6a5a0.json |
| flag20 | 0x20 | uint8; alternate resultbranch | value | captures/model-inventory-20261023/functions/0x140b69f50.json |
| flag21 | 0x21 | uint8; transition resultbranch | value | captures/model-inventory-20261023/functions/0x140b69f50.json |
| initial_duration | 0x28 | float64 copiedEngineNote.duration18 | value | captures/model-inventory-20261023/functions/0x140b6a5a0.json |
| seating_start | 0x30 | int32 fromJobParameters20 | value | captures/model-inventory-20261023/functions/0x140b6a5a0.json |
| duration_adjustments | 0x38 | MSVC vector<float64>;24B header | owned_vector | captures/model-inventory-20261023/functions/0x140b6af00.json |
| pitch_adjustments | 0x50 | MSVC vector<float64>;24B header | owned_vector | captures/model-inventory-20261023/functions/0x140b6af00.json |

**生命周期：** {'construct': 'B6A5A0constructs104BwithoneNativeSharedPtrengineNote,indices/flags,duration,seating; twoemptydoublevectors', 'retain': "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied.", 'release': '72AA40calls701120ontwodoublevectorsand722880onsharedpairvector;722880delegates723D70elementreleaseandfrees16Bpairbuffer;723D70explicitlywalks16Bpairsanddecrementsstrong8,disposespointeeat0,decrementsweakC,destroyscontrolat1; no rawenginepointer retainoutsideNativeSharedPtr', 'invalidation': 'Owningbatch replacement/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b6a5a0.json', 'captures/model-inventory-20261023/functions/0x140722880.json', 'captures/model-inventory-20261023/functions/0x14072aa40.json']}

- NativeSharedPtr：ctorretains initialengineNote control andstores16Bpairinownedvector
- ComputedEngineNote：shared rawengineNote pointees, not editableSDK Note
- ComputedNoteVariant：B6A3F0copiesadjustments tovariant98/A0orsecondaryA8; B69F50copiesNativeSharedPtrresultpairsfromengineNote/enginephoneme

**语义未定：**

- Flag20/21domain names beyond verified destination branches.

## ComputedEnginePhoneme

native_engine_phoneme_consumed_prefix；Atleast112Baccessspan viaB69F50; independentlyownedrawpointerinEngineNoteB8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| duration | 0x48 | float64 copiedtocomputedphoneme10 | value | captures/model-inventory-20261023/functions/0x140b69f50.json |
| activity | 0x50 | float64 copiedtocomputedphoneme18 | value | captures/model-inventory-20261023/functions/0x140b69f50.json |
| position | 0x58 | float64 copiedtocomputedphoneme20 | value | captures/model-inventory-20261023/functions/0x140b69f50.json |
| result | 0x60 | NativeSharedPtr<opaque engine phoneme result> | shared_control_owned | captures/model-inventory-20261023/functions/0x140b69f50.json |
| symbol | 0x00 | NativeStdString | embedded_owned_string | captures/model-inventory-20261023/functions/0x140750560.json |
| language | 0x20 | NativeStdString | embedded_owned_string | captures/model-inventory-20261023/functions/0x140750560.json |

**生命周期：** {'construct': 'Nativeenginephonemefactory not yettraced', 'retain': "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied.", 'release': '750560takespointercell; ifpointeenonNULL,releasesresult60control68throughstrong8/weakCslots0/1,destroysNativeStdString20then0through7012E0,thenfreesrawphoneme', 'invalidation': 'OwningEngineNote destruction; copiedsharedresultsurvivesaslongascacheowner', 'evidence': ['captures/model-inventory-20261023/functions/0x140751050.json', 'captures/model-inventory-20261023/functions/0x140b69f50.json', 'captures/model-inventory-20261023/functions/0x140750560.json']}

- ComputedPhoneme：B69F50transfersnumericprojectionandretainsresult60intoComputedPhoneme28
- NativeStdString：owns two32BbyteStrings0/20

**范围与限制：**

- Nativeenginefactory totalallocationwidth and unconsumedword40; opaque result60pointee concrete schema. Consumedprefix andownedString/control disposalareclosed.

## ComputedJobParameters

native_owned_processing_parameters；56B embedded workitemC0; destructor718CE0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| part_name | 0x00 | JuceString;resolvedchoirpartname,firstavailableprofilewhenrequestednameabsent | owned_string_ref | captures/model-inventory-20261023/functions/0x140aabcf0.json |
| records | 0x08 | JUCEarray<ComputedChoirProfileRow>;16Browheaderscontainingint32stemindices | owned_array_and_elements | captures/model-inventory-20261023/functions/0x140aabcf0.json |
| seating_start | 0x20 | int32;default0;validcustomseatingmax(0,min(fullSize-stemCount,centerIndex-(stemCount+1)/2)) | value | captures/model-inventory-20261023/functions/0x140aaba10.json; captures/model-inventory-20261023/functions/0x140aabcf0.json |
| selected_values | 0x28 | JUCEarray<4Bselectionvalues>;seededselectionfromcapabilityrowchoicepool,DWORDbitpreservingcopies | owned_array | captures/model-inventory-20261023/functions/0x140aabcf0.json |
| spacing | 0x18 | float32;AABA10 supplieseffectiveacousticCC;AABCF0movss provesfloatingstorage | value | captures/model-inventory-20261023/functions/0x140aabcf0.json; captures/model-inventory-20261023/functions/0x140aaba10.json |
| stem_count_override | 0x1C | int32;AABCF0 initializes0;validcustomseatingAABA10 setsacousticB0,otherwise0 | value | captures/model-inventory-20261023/functions/0x140aabcf0.json; captures/model-inventory-20261023/functions/0x140aaba10.json |

**生命周期：** {'construct': 'AABA10 invokescapabilityslot9=AA77E0 withownedpartNameB8,int32count(C4forfullcustomseatingelseB0),uint32seedC0,float32spacingCC. AA77E0 capabilitymode<2forcesconstantname/count1/seed0/spacing0;elseforwardsinputs.AABCF0 initializes56B,retainsresolvedpartname,buildsindependent16Bseatingrowheaderswithint32stemindices,andselects4Bpoolvaluesusingseed(withreplacementonlywhencount>poolsize;count1usesseed%poolsize). AABA10 custombranch deepcopiesrows/valuesandsetsstem_count_override/seating_start;73F660movesowned56BgraphintojobC0.', 'retain': 'No independentparameterrefcount;Stringheaderretainanddeepnestedarraycopies;jobownsallcontainersaftertransfer.', 'release': '718CE0clearscount34andfreesvalues28;71D730destroysrecords8elementsandfreesbuffer;releasesString0', 'invalidation': 'Workitemdestruction', 'evidence': ['captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json', 'captures/model-inventory-20261023/functions/0x140718ce0.json', 'captures/model-inventory-20261023/functions/0x140aaba10.json', 'captures/model-inventory-20261023/functions/0x14073f660.json', 'captures/model-inventory-20261023/functions/0x14071bb90.json', 'captures/model-inventory-20261023/functions/0x14071d730.json']}

- ComputedChoirProfileRow：owns16B rowarray8; eachrowownsindependent4BPODbuffer
- VoiceDatabaseCapabilityRow：AABCF0 obtainsowned24Bpartprofilesviaslot7,looks upStringnameand4Bchoicepool;destroystemporaryrowgraph71D7A0
- ComputedChoirSeatIndex：AB0260 returns8Brow/columnlocationsusedtoassignint32stemindicesintonestedrows

**语义未定：**

- Numericinterpretation/signednessofselected4Bchoicepoolvalues.56Bfields,nested16B/4Bstrides,sourceprofiletablecopy,construction,movesanddestructionaretraced.

## ComputedLanguageSegment

native_temporary_language_partition；32B vector element inB35ED0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| begin_note | 0x00 | int32 inclusive | value | captures/model-inventory-20261023/functions/0x140b35ed0.json |
| end_note | 0x04 | int32 exclusive | value | captures/model-inventory-20261023/functions/0x140b35ed0.json |
| language | 0x08 | JUCE String | owned_string_ref | captures/model-inventory-20261023/functions/0x140b35ed0.json |
| phoneset | 0x10 | JUCE String | owned_string_ref | captures/model-inventory-20261023/functions/0x140b35ed0.json |
| option18 | 0x18 | uint8 fromjob129 | value | captures/model-inventory-20261023/functions/0x140b35ed0.json |
| european_pronunciation | 0x19 | uint8 fromRefCache19 | value | captures/model-inventory-20261023/functions/0x140b35ed0.json |

**生命周期：** {'construct': 'B35ED0 builds32B partitions; retains twoStringsperrecord; vector growth73FC50 orcopy73F770', 'retain': "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied.", 'release': 'B35ED0 walksrecords+8 via70A550 then freesouter32Bvector,withlargealignedbackpointervalidation', 'invalidation': 'B35ED0 return', 'evidence': ['captures/model-inventory-20261023/functions/0x140b35ed0.json']}

- ComputedReferenceCache：partitions nonready note intervals by effective Note.language/phoneset falling back to Ref cache strings8/10
- ComputedProcessorNoteResult：B35ED0 calls B24AD0 at B36D54 and B27E10 at B36FD0, then destroys the owned processor-result array

**语义未定：**

- Option18 semantic role; language processor result layouts are separate ComputedProcessorNoteResult/ComputedProcessorSyllable models.

## ComputedLinearInterpolator

native_linear_sample_curve；40B observed byD982A0 and sampler reset

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| begin | 0x00 | ComputedSampleKnot* | owned_vector | captures/revalidation-20261019/computed-pitch/static/curveEval.json |
| end | 0x08 | one-past-used knot* | vector_bound | captures/revalidation-20261019/computed-pitch/static/curveEval.json |
| capacity_end | 0x10 | one-past-allocation knot* | vector_bound | captures/model-inventory-20261023/functions/0x140b3a5c0.json |
| last_index | 0x18 | int32 cachedlowersegmentindex | value | captures/revalidation-20261019/computed-pitch/static/curveEval.json |
| last_coordinate | 0x20 | float64 cachedquerycoordinate | value | captures/revalidation-20261019/computed-pitch/static/curveEval.json |

**生命周期：** {'construct': 'B3A5C0zero/reset;D984E0lower-boundinserts16Bknotbycoordinateascendingthenvalueascendingatduplicatecoordinate,equalpairinsertedbeforeexistingpair; duplicatesnotcoalesced. Growthvia76AD80; resetscachedindex18/query20to0aftereveryinsert. 76AD80 grows16BPODvector to max(size+1,capacity+capacity/2), subjectto maxcount0xFFFFFFFFFFFFFFF; allocatesvia702130, writesinsertedelementbeforecopyingprefix/suffix, freesoldbufferandinstallsbegin/end/capacity. Largeallocations>=4096bytes usealignedbackpointer[-8] with<=31bytevalidation. Returnsinsertedpointer.', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': 'Vector buffer freed withlargeallocationbackpointerhandling; PODelements', 'invalidation': 'Lane reset/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b3a5c0.json', 'captures/model-inventory-20261023/functions/0x140d984e0.json', 'captures/model-inventory-20261023/functions/0x14076ad80.json']}

- ComputedSampleKnot：16B POD elements; empty->0; constantoutsidebounds; linearbetweenknots

**范围与限制：**

- Unconsumedpadding1C..1F/knotC..F;duplicatecoordinatespreserved. Ownedbuffer,growth,insertionanddestructionareproved.

## ComputedNoteCache

native_computed_note_state；176B allocated inB321D0/cacheUpdate; nonpolymorphic copied snapshot B32BD0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| onset | 0x00 | int64 blick; Note.timeinterface38 virtualslot1 | value | captures/model-inventory-20261023/functions/0x140b32830.json |
| end | 0x08 | int64 blick; Note.timeinterface38 virtualslot3 | value | captures/model-inventory-20261023/functions/0x140b32830.json |
| rap | 0x10 | uint8 bool; Note.musicalType60==1 | value | captures/model-inventory-20261023/functions/0x140b32830.json |
| even_syllable_duration | 0x11 | uint8 boolean copiedfromNote+B0 atB328D4/B328DB; notNote+B1 muted | value | captures/model-inventory-20261023/functions/0x140b32830.json |
| pitch | 0x14 | float32 MIDIsemitones=pitch64+detune68/100 | value | captures/model-inventory-20261023/functions/0x140b32830.json |
| dispersion | 0x18 | float32[3] copiedNote94/98/9C; NaNclassifiedinput replaced1 | value | captures/model-inventory-20261023/functions/0x140b32830.json |
| phonemes | 0x28 | JUCE String fromNote50 | owned_string_ref | captures/model-inventory-20261023/functions/0x140b32830.json |
| lyrics | 0x30 | JUCE String fromNote48 | owned_string_ref | captures/model-inventory-20261023/functions/0x140b32830.json |
| accent | 0x38 | JUCE String fromNote58 | owned_string_ref | captures/model-inventory-20261023/functions/0x140b32830.json |
| language | 0x40 | JUCE String fromNoteB8 | owned_string_ref | captures/model-inventory-20261023/functions/0x140b32830.json |
| phoneset | 0x48 | JUCE String fromNoteC0 | owned_string_ref | captures/model-inventory-20261023/functions/0x140b32830.json |
| duration_seed | 0x50 | uint32 activetake+8 | value | captures/model-inventory-20261023/functions/0x140b32830.json |
| pitch_seed | 0x54 | uint32 activetake+C | value | captures/model-inventory-20261023/functions/0x140b32830.json |
| suppressed | 0x6C | uint8; nonzero skips phrase accumulation | value | captures/model-inventory-20261023/functions/0x140b39590.json |
| strings70 | 0x70 | JUCE String array: data70, int32 capacity78/count7C; copy71D1C0 | owned_array_and_string_refs | captures/revalidation-20261019/computed-pitch/prerequisite-copy-static/recordCopy.json; captures/model-inventory-20261023/functions/0x14073ea40.json |
| rap_tone | 0x80 | float32; NaN becomesVOID | value | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| rap_intonation | 0x84 | float32; NaN becomesVOID | value | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| variants | 0x88 | ComputedNoteVariant** | owned_children | captures/revalidation-20261019/computed-pitch/prerequisite-copy-static/recordCopy.json |
| variant_capacity | 0x90 | int32 | value | captures/revalidation-20261019/computed-pitch/prerequisite-copy-static/recordCopy.json |
| variant_count | 0x94 | int32 | value | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| source_note | 0x98 | Note*; B32AD0 storesinput,copy preservesrawpointer | borrowed | captures/model-inventory-20261023/functions/0x140b32ad0.json |
| note_identity | 0xA0 | JUCE String retainedfromNote40 | owned_string_ref | captures/model-inventory-20261023/functions/0x140b32830.json |
| phoneme_state | 0xA8 | int32; getter requires1 | value | captures/model-inventory-20261023/functions/0x140bc8b80.json |
| pitch_state | 0xAC | int32; getter requires1 | value | captures/model-inventory-20261023/functions/0x140bc7670.json |
| render_interval_seconds | 0x58 | float64[2]; start58/end60, snapped5ms inB37460 throughProject.TimeAxis; end=max(start,end) | value | captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json |
| effective_pitch | 0x68 | float32; Ref.pitchDelta60+NoteCache.pitch14+acoustic.transposeCents44/100+transposeSemitones48; NaN acoustic terms replaced0 | value | captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json |

**生命周期：** {'construct': 'B32AD0 setsallstorage/defaults,NaNrap80/84,statesA8/AC0,source98thenB32830refreshesNoteprojection. B32BD0 retainsStrings andindependentlyclonesarray70/variants88', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': '73EA40 releasesidentityA0,73EF00deletesvariants88thenfreesarray,7063E0releasesStringelements70thenfreesarray,releasesfiveStrings48..28,andfrees176B allocation', 'invalidation': "Cache invalidation or owner destruction; flagsA8/AC reset by model events; B338F0 publication destroys current variant array then moves the worker snapshot's independent pointerbuffer/count/capacity into persistent NoteCache88,zeroing the source; strings70 transferred separately via75F130.", 'evidence': ['captures/model-inventory-20261023/functions/0x140b32ad0.json', 'captures/model-inventory-20261023/functions/0x14073ea40.json', 'captures/revalidation-20261019/computed-pitch/prerequisite-copy-static/recordCopy.json', 'captures/revalidation-20261019/computed-pitch/prerequisite-publish-static/cacheUpdate.json']}

- ComputedNoteVariant：B32BD0 allocates176B per variant throughB32DE0; attributes/phonemes use firstvariant; pitch loopsselectedvariants
- Note：cacheUpdate refreshes record from current Note throughB32830

**语义未定：**

- Cache-state numeric values are proved; their domain readiness causes are not inferred.

**范围与限制：**

- Concrete retained engine result payload types beyond shared-control ownership; cache states are proved values without inferred readiness cause.

## ComputedNoteVariant

native_computed_note_variant；176B allocation copiedB32DE0; accessed viaComputedNoteCache88

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| accent | 0x08 | JUCE String | owned_string_ref | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| phonemes | 0x18 | ComputedPhoneme** | owned_children | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| phoneme_count | 0x24 | int32 | value | captures/model-inventory-20261023/functions/0x14073ff50.json |
| pitch_edge_count | 0x28 | int32; attenuation width in sample frames | value | captures/model-inventory-20261023/functions/0x140b39590.json |
| pitch_begin | 0x30 | float32* | owned_vector | captures/model-inventory-20261023/functions/0x140b39590.json |
| pitch_end | 0x38 | one-past-used float32* | vector_bound | captures/model-inventory-20261023/functions/0x140b39590.json |
| pitch_capacity_end | 0x40 | one-past-allocation float32* | vector_bound | captures/model-inventory-20261023/functions/0x140b32de0.json |
| shared_payload_0x48 | 0x48 | pair{opaque payload*, native shared control*}; control.refs+8 retained | shared_control_owned | captures/model-inventory-20261023/functions/0x140b32de0.json |
| shared_payload_0x58 | 0x58 | pair{opaque payload*, native shared control*}; control.refs+8 retained | shared_control_owned | captures/model-inventory-20261023/functions/0x140b32de0.json |
| shared_payload_0x68 | 0x68 | pair{opaque payload*, native shared control*}; control.refs+8 retained | shared_control_owned | captures/model-inventory-20261023/functions/0x140b32de0.json |
| shared_payload_0x78 | 0x78 | pair{opaque payload*, native shared control*}; control.refs+8 retained | shared_control_owned | captures/model-inventory-20261023/functions/0x140b32de0.json |
| shared_payload_0x88 | 0x88 | pair{opaque payload*, native shared control*}; control.refs+8 retained | shared_control_owned | captures/model-inventory-20261023/functions/0x140b32de0.json |
| duration_adjustment | 0x98 | float64 seconds; B6A3F0 fromEngineRecord38lanevalue | value | captures/model-inventory-20261023/functions/0x140b6a3f0.json |
| pitch_delta | 0xA0 | float64 semitones | value | captures/model-inventory-20261023/functions/0x140b39590.json |
| secondary_duration_adjustment | 0xA8 | float64 seconds | value | captures/model-inventory-20261023/functions/0x140b6a3f0.json |
| cumulative_timing_adjustment | 0x00 | float64 seconds; B6AF00 writes cumulative adjustment | value | captures/model-inventory-20261023/functions/0x140b6af00.json |
| syllable_count | 0x10 | int32; number of processor-result syllables, or1 for explicit phone override | value | captures/model-inventory-20261023/functions/0x140b27e10.json |
| phoneme_capacity | 0x20 | int32 | value | captures/model-inventory-20261023/functions/0x140b32de0.json |

**生命周期：** {'construct': "B37460 job constructor resizes each independent note snapshot's variant count to referencecount: surplusvariants destroyed, missingvariants allocate176B withallscalar/pointerstoragezero andaccentString8empty. B32DE0 independently clones vectors/phonemes but retains five shared payload owners.", 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': '73EF90 releasesfivecontrolpairsbackwards: decrementstrong+8,controlslot0destroypointeeiflast,decrementweak+C,slot1freecontroliflast;7035C0freespitchvector30;73B400deletesphonemes18thenfreespointerarray; releasesaccent8.73EF00freesvariant176Bafterthisdtor.', 'invalidation': 'Owning note cache destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc7cb0.json', 'captures/model-inventory-20261023/functions/0x140b39590.json', 'captures/revalidation-20261019/computed-pitch/prerequisite-copy-static/recordCopy.json', 'captures/model-inventory-20261023/functions/0x140b32de0.json', 'captures/model-inventory-20261023/functions/0x14073ef90.json', 'captures/model-inventory-20261023/functions/0x14073ef00.json', 'captures/revalidation-20261019/computed-pitch/prerequisite-job-static/jobCtor.json']}

- ComputedPhoneme：attributes emitsfirstvariantphonemes; phoneme getter joins symbols withsingleASCIIspace
- NativeSharedPtr：five16B pairs48/58/68/78/88 useordinarynative strong/weakcontrolcontract; concretepointeetypesunproved
- ComputedEngineNoteRecord：B69F50copiesengineA8sharedresultandperphonemeresults; branch20/21selectsvariant48/58/68/78/88destinations

**范围与限制：**

- Concrete pointee schemas for five retained engine result NativeSharedPtr pairs; numeric fields0/98/A0/A8 and original allocation/population/copy/disposal are traced.

## ComputedPersistentCacheStore

native_persisted_cache_owner；88B allocatedinlineB316A0; nonpolymorphic owner, not a model database descriptor

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| project | 0x00 | Project* | borrowed | captures/model-inventory-20261023/functions/0x140b316a0.json |
| cache_table | 0x08 | ComputedCacheTable* | borrowed | captures/model-inventory-20261023/functions/0x140b316a0.json |
| database | 0x10 | ComputedPersistentDatabase* orNULL; exclusive owner | owned_native_resource | captures/model-inventory-20261023/functions/0x140b316a0.json |
| string18 | 0x18 | JUCE String; constructorempty | owned_string_ref | captures/model-inventory-20261023/functions/0x140b316a0.json |
| project_identity_string | 0x20 | JUCE String retainedfromProject180 | owned_string_ref | captures/model-inventory-20261023/functions/0x140b316a0.json |
| lock | 0x28 | WindowsCriticalSection;40B at28 | embedded_native_resource | captures/model-inventory-20261023/functions/0x140b316a0.json |

**生命周期：** {'construct': 'B316A0allocates88B,borrowsProject/table,setsDBNULL,initializes2Stringsandcriticalsection,retainsProject180String,thenB2AD60cleansstaleon-diskcachefiles; database resource initialized lazily throughB2B0A0', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': '73ED10(ownerRCX,storeRDX) checksnonNULLstore;nonemptyidentity20triggerscacheflush/reconciliationandDBcheckpoint; closesDB10viaD99730/73DBB0,DeleteCriticalSection28,releasesStrings20/18,73DC30disposesDBowner10,andfrees88Bstore. B316A0replacementinlines equivalentcleanup.', 'invalidation': 'Table projectreset or destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b316a0.json', 'captures/model-inventory-20261023/functions/0x14073ed10.json']}

- ComputedCacheTable：B316A0mayrestorefields/readinessfrompersistednoteentrythenmovesownedvariantarraysintolivecache; rejectsentrieswithoutretainedenginepayload/pitchsamples
- ComputedPersistentDatabase：exclusive owner10; reset73DBB0 and finaldispose73DC30
- WindowsCriticalSection：B316A0 initializes embedded OSlock28;73ED10 deletes it before store disposal; no lock field writes or duplicate platform layout

**范围与限制：**

- Trailingbytes50..57semanticmeaning; databaseconfiguration andlockwaitersemanticnames documentedseparately. Store/database allocationanddisposalgraphisclosed.

## ComputedPersistentDatabase

native_exclusive_database_resource；Exact416B allocation in B2B0A0; exclusive pointer in ComputedPersistentCacheStore10

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| handle | 0x00 | opaque native database handle; cleared after close | exclusive_native_handle | captures/model-inventory-20261023/functions/0x140d99730.json |
| identity | 0x08 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x14073dc30.json |
| lock | 0x28 | ComputedDatabaseRecursiveLock;376B | embedded_owned_lock | captures/model-inventory-20261023/functions/0x140f36f50.json |
| configuration10 | 0x10 | uint64 initialized0x8000000; passed in open configuration | value | captures/model-inventory-20261023/functions/0x140b2b0a0.json |
| configuration18 | 0x18 | int32 initialized126 | value | captures/model-inventory-20261023/functions/0x140b2b0a0.json |
| configuration1C | 0x1C | uint8 initialized1 | value | captures/model-inventory-20261023/functions/0x140b2b0a0.json |
| configuration1D | 0x1D | uint8 initialized1 | value | captures/model-inventory-20261023/functions/0x140b2b0a0.json |
| flag20 | 0x20 | uint8 initialized0 | value | captures/model-inventory-20261023/functions/0x140b2b0a0.json |

**生命周期：** {'construct': 'B2B0A0 under storecriticalsection allocates416B, initializes handle0NULL/String8empty/configuration10..20, constructs embeddedlock28 throughF36F50, transfers unique pointer into store10 through73DBB0, then opens throughD997E0; failure resets/disposesresource; successfulopen retains cachepath into store18. F36F50 initializes full376B synchronization state at28 and reserves32 waiter slots through712150. D997E0 retains identity8, copies16-byte configuration10 and sets flag20=1.', 'retain': 'Exclusive ownership; no resource reference count in observed disposal.', 'release': '73DC30 closes handle throughD99730, clears count19C, frees buffer190, releases String8, and frees resource;73DBB0 first replaces owner pointer then performs equivalent old-resource disposal', 'invalidation': 'Store replacement/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x14073dc30.json', 'captures/model-inventory-20261023/functions/0x14073dbb0.json', 'captures/model-inventory-20261023/functions/0x140d99730.json', 'captures/model-inventory-20261023/functions/0x140b2b0a0.json', 'captures/model-inventory-20261023/functions/0x140f36f50.json', 'captures/model-inventory-20261023/functions/0x140d997e0.json']}

- JuceString：identity8 released through standard String header reference count
- ComputedPersistentCacheStore：exclusive resource pointer10;73DBB0 reset and73DC30 final disposal
- ComputedDatabaseRecursiveLock：embedded376Bstateat28; ownsallremainingdatabasefields28..19F

**语义未定：**

- Databaseconfigurationsemanticnames; lock/waitersemanticsdocumentedinsharedmodels. Exact416BallocationandString/handle/lock-bufferownershipareclosed.

## ComputedPhoneme

native_computed_phoneme_record；56B independentallocation inB32DE0 copiedB33090; firstvariantphonemepointerarray18

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| symbol | 0x00 | JUCE String | owned_string_ref | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| language | 0x08 | JUCE String | owned_string_ref | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| activity | 0x18 | float64; NaN becomesVOID | value | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| position | 0x20 | float64; NaN becomesVOID | value | captures/model-inventory-20261023/functions/0x140bc7cb0.json |
| duration | 0x10 | float64 seconds; fromEnginePhoneme48; NaNuncomputed | value | captures/model-inventory-20261023/functions/0x140b69f50.json |
| shared_payload | 0x28 | NativeSharedPtr; payload28/control30 | shared_control_owned | captures/model-inventory-20261023/functions/0x140b33090.json |

**生命周期：** {'construct': 'B32DE0allocates56B;B33090retainssymbol0/language8,copieswords10/18/20,andindependentlyretainscontrol30+8,copyingNativeSharedPtr28; B35ED0 directly creates fallback56B records with empty symbol/language, float64 fields10/18/20NaN, sharedpair28NULL; assigns symbol sil and engine default language for nonexcluded empty variants. B27E10 populates actual processed phonemes.; B27E10 firstdestroys oldvariantphones,thencreates56B records for every nonempty explicit-space token or processor syllable phone; owns newly converted symbol/language Strings; numeric fields10/18/20 NaN and NativeSharedPtr28 NULL.', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': '73B400walkspointerarraybackwards,73C960releasesNativeSharedPtr28via control30 strong8/weakC slots0/1,releaseslanguage8thensymbol0;73B400thenfrees56Bphonemeallocation', 'invalidation': 'Owning variant replacement/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc7cb0.json', 'captures/model-inventory-20261023/functions/0x140b33090.json', 'captures/model-inventory-20261023/functions/0x14073b400.json', 'captures/model-inventory-20261023/functions/0x14073c960.json']}

- NativeSharedPtr：B33090retainscontrol30+8; controlstrong/weakreleaseverifiedininitialdestinationreplacement
- ComputedEnginePhoneme：origin ofthreecomputedvaluesandretainedresultpair

**范围与限制：**

- Concrete sharedresult28pointee type; numeric/String/NativeSharedPtr ownership and originalpopulation aretraced.

## ComputedPhonemesResult

native_Var_result_projection；ARRAY<STRING>

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |

**生命周期：** {'construct': 'Body constructsnative Var ARRAY; dictionariesareDynamicObject; no rawcachepointerescapes', 'retain': 'Result independentlyownsStrings/arrays/dictionaries; sourcecacheborrowendsatreturn', 'release': 'OrdinaryVar/array/dictionarytypedrelease; temporaryarraysdisposedaftertransfer', 'invalidation': 'Last returnedVar owner release', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc8b80.json']}

- ComputedNoteCache：result dependency
- ComputedNoteVariant：result dependency
- ComputedPhoneme：result dependency
- VarArray：result dependency
- JuceString：result dependency

## ComputedPitchGridContext

native_stack_accumulation_context；64B stackrecord passedB39590; initializedB399E0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| cache | 0x00 | ComputedReferenceCache* | borrowed | captures/model-inventory-20261023/functions/0x140b399e0.json |
| frame_count | 0x08 | int32; (endseconds-startseconds)/0.005 truncation | value | captures/model-inventory-20261023/functions/0x140b399e0.json |
| reference_offset | 0x10 | int64 blick fromRef58 | value | captures/model-inventory-20261023/functions/0x140b399e0.json |
| reference_pitch | 0x18 | float64 convertedfromsignedint32Ref60 | value | captures/model-inventory-20261023/functions/0x140b399e0.json |
| project | 0x20 | Project*; TimeAxis+48 | borrowed | captures/model-inventory-20261023/functions/0x140b399e0.json |
| start_seconds | 0x28 | float64 snapped5ms | value | captures/model-inventory-20261023/functions/0x140b399e0.json |
| end_seconds | 0x30 | float64 maxsnappedend/start | value | captures/model-inventory-20261023/functions/0x140b399e0.json |
| step_seconds | 0x38 | float64 0.005 | value | captures/model-inventory-20261023/functions/0x140b399e0.json |

**生命周期：** {'construct': 'B399E0constructsinlinevaluesbeforeallnoteloops', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': 'Noownedallocationincontextitself', 'invalidation': 'B399E0return', 'evidence': ['captures/model-inventory-20261023/functions/0x140b399e0.json']}

- ComputedPitchGridMatrix：fourtemporaryfloatmatricesforpitchsum/weight splitbycanonicalNote118==0/!=0; B39590addsselectedvariantframes; no muted-flaginterpretation
- ComputedNoteVariant：B39590usespitchvector30,edgecount28,pitchdeltaA0; note'scanonicalpitchthroughBEAC60

## ComputedPitchGridMatrix

native_temporary_float_matrix；24B outerMSVCvector; 24B rowsareMSVCvector<float32>; fourindependentmatricesB399E0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| rows_begin | 0x00 | row{float32*begin,end,capacity_end}* | owned_rows_and_float_buffers | captures/model-inventory-20261023/functions/0x140b399e0.json |
| rows_end | 0x08 | one-past-usedrow* | vector_bound | captures/model-inventory-20261023/functions/0x140b399e0.json |
| rows_capacity_end | 0x10 | one-past-allocationrow* | vector_bound | captures/model-inventory-20261023/functions/0x140b399e0.json |

**生命周期：** {'construct': '740130zeroesoutervector,allocates24Bperlane;707A30independentlyallocates4Bperframeandmemcpycopieseachfloatrowtemplate; temporarytemplatefreedafterconstruction', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': '707EF0walks24Brows,7035C0freesrowfloatbufferwithlargealignedbackpointervalidation;thenfreesouterrowbufferandzerosallthreepointers', 'invalidation': 'B399E0return', 'evidence': ['captures/model-inventory-20261023/functions/0x140b399e0.json', 'captures/model-inventory-20261023/functions/0x140740130.json', 'captures/model-inventory-20261023/functions/0x140707a30.json', 'captures/model-inventory-20261023/functions/0x140707ef0.json', 'captures/model-inventory-20261023/functions/0x1407035c0.json']}


## ComputedPitchLane

native_sampler_lane；160B = four40B interpolators at0/28/50/78

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| pitch | 0x00 | ComputedLinearInterpolator | embedded_owner | captures/model-inventory-20261023/functions/0x140b3a5c0.json |
| voicing | 0x28 | ComputedLinearInterpolator | embedded_owner | captures/model-inventory-20261023/functions/0x140b38fd0.json |
| secondary_pitch | 0x50 | ComputedLinearInterpolator | embedded_owner | captures/model-inventory-20261023/functions/0x140b399e0.json |
| secondary_voicing | 0x78 | ComputedLinearInterpolator | embedded_owner | captures/model-inventory-20261023/functions/0x140b399e0.json |

**生命周期：** {'construct': '7406C0 zeroes all160 bytes per new lane, including four curve vector headers/cursors. B3A5C0 also resets existing lanes before population.', 'retain': "740400 grows the outer vector by max(requested,oldcapacity+oldcapacity/2), initializes new lanes via7406C0, transfers each old curve's three buffer pointers and cursor state, zeroes source buffer pointers, then destroys/frees old outer storage. This is ownership transfer, not shared retention or deep copy.", 'release': '7403A0walks160Blanes;707770on78/50/28/0freesindependentPOD16Bpointvectors,zerosbegin/end/capacity;largeallocationsvalidatealignedbackpointer', 'invalidation': 'Sampler release/rebuild', 'evidence': ['captures/model-inventory-20261023/functions/0x140b3a5c0.json', 'captures/model-inventory-20261023/functions/0x140b38fd0.json', 'captures/model-inventory-20261023/functions/0x140b390a0.json', 'captures/model-inventory-20261023/functions/0x1407403a0.json', 'captures/model-inventory-20261023/functions/0x140707770.json', 'captures/model-inventory-20261023/functions/0x1407406c0.json', 'captures/model-inventory-20261023/functions/0x140740400.json']}

- ComputedLinearInterpolator：sampler voiced testsvoicing>=1; pitch averagesonlyvoicedlanes usingfloat32

**范围与限制：**

- Exact secondary pair consumer semantics outside the three getters.

## ComputedPitchResult

native_Var_result_projection；ARRAY<DOUBLE semitones\|VOID>

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |

**生命周期：** {'construct': 'Body constructsnative Var ARRAY; dictionariesareDynamicObject; no rawcachepointerescapes', 'retain': 'Result independentlyownsStrings/arrays/dictionaries; sourcecacheborrowendsatreturn', 'release': 'OrdinaryVar/array/dictionarytypedrelease; temporaryarraysdisposedaftertransfer', 'invalidation': 'Last returnedVar owner release', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc7670.json']}

- ComputedPitchSampler：result dependency
- ComputedReferenceCache：result dependency
- VarArray：result dependency

## ComputedPitchSampler

native_stack_sampling_context；64B initialized atBC7670; buildB3A5C0/populateB399E0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| cache_table | 0x00 | ComputedCacheTable* | borrowed | captures/model-inventory-20261023/functions/0x140bc7670.json |
| reference | 0x08 | NoteGroupReference* | borrowed | captures/model-inventory-20261023/functions/0x140bc7670.json |
| storage10 | 0x10 | uint64 initialized0 | value | captures/model-inventory-20261023/functions/0x140bc7670.json |
| start | 0x18 | int64 project blick | value | captures/model-inventory-20261023/functions/0x140bc7670.json |
| end | 0x20 | int64 max(start,start+step*(count-1)) | value | captures/model-inventory-20261023/functions/0x140bc7670.json |
| lanes_begin | 0x28 | ComputedPitchLane* | owned_vector | captures/model-inventory-20261023/functions/0x140b3a5c0.json |
| lanes_end | 0x30 | one-past-used ComputedPitchLane* | vector_bound | captures/model-inventory-20261023/functions/0x140b3a5c0.json |
| lanes_capacity_end | 0x38 | one-past-allocation ComputedPitchLane* | vector_bound | captures/model-inventory-20261023/functions/0x140b3a5c0.json |

**生命周期：** {'construct': 'BC7670 initializescontext; B3A5C0 resizeslanes,clearscurves,translatesRef58 togroupinterval, thenB399E0 samples0.005-secondgrid', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': '740200 destroyslanes via7403A0 thenfreesvector; largealignedbuffer usesvalidatedbackpointer', 'invalidation': 'Getter return; no sampler pointer escapes', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc7670.json', 'captures/model-inventory-20261023/functions/0x140740200.json']}

- ComputedPitchLane：one160B laneperpositiveRefCache.variantcount or1
- TimeAxis：build resolves Project+48 and convertsprojectblick/seconds
- Automation：addsGroup-local andparentTrack pitchautomation
- ComputedPitchGridContext：B399E0constructstemporaryaccumulationrecordfromsamplerandRef
- ComputedPitchGridMatrix：owns fourtemporaryrowmatricesduringbuild; allreleasedbeforereturn
- ComputedCacheTable：borrowed lookup input at sampler0; BC7670 obtains existing88B reference cache throughB33570 before building lanes; getter does not construct or own background jobs

**语义未定：**

- Storage10 semantic role; getter only initializes it to zero.

## ComputedProcessorNoteResult

native_temporary_language_processor_result；24B element fromB24AD0; borrowed byB27E10 then destroyedB73AAC0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| text | 0x00 | JUCE String; semantic text role unproved | owned_string_ref | captures/model-inventory-20261023/functions/0x140b35ed0.json |
| syllables | 0x08 | JUCE array of ComputedProcessorSyllable; data8/capacity10/count14 | owned_array_and_elements | captures/model-inventory-20261023/functions/0x140b27e10.json |

**生命周期：** {'construct': "B24AD0fills24Bresultrecordsand32Bsyllables,thenreturnsownedJUCEarraybytransferringbuffer/capacity/count;73B770 independentlyretainstext0,allocates32Bsyllables,and71D1C0-copieseachsyllable'sStringarray10", 'retain': "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied.", 'release': '73AAC0walks24Brecords:73AC70destroysowned32Bsyllablearray8thenreleasestext0; clearscountandfreesouterarray.73AC70releasesphoneStrings10andarraybuffer,releasessyllabletext0,thenfrees32Barraybuffer.', 'invalidation': 'Temporaryper-language-segment phonemization', 'evidence': ['captures/model-inventory-20261023/functions/0x140b35ed0.json', 'captures/model-inventory-20261023/functions/0x140b27e10.json', 'captures/model-inventory-20261023/functions/0x140b24ad0.json', 'captures/model-inventory-20261023/functions/0x14073b770.json', 'captures/model-inventory-20261023/functions/0x14073ac70.json', 'captures/model-inventory-20261023/functions/0x14073aac0.json']}

- ComputedProcessorSyllable：32B contiguous syllables flattened to ownedvariant56Bphonemes; variant16receivessyllablecount

**语义未定：**

- Text0semantic role; languageprocessor internals do not change verified independentresult ownership.

## ComputedProcessorSyllable

native_language_processor_syllable；32B contiguous element; copied inlineB27E10

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| text | 0x00 | JUCE String; meaning unproved | owned_string_ref | captures/model-inventory-20261023/functions/0x140b27e10.json |
| tone | 0x08 | int32 converted to accentString byB27E10 | value | captures/model-inventory-20261023/functions/0x140b27e10.json |
| phones | 0x10 | JUCE String array; data10/capacity18/count1C | owned_array_and_string_refs | captures/model-inventory-20261023/functions/0x140b27e10.json |

**生命周期：** {'construct': 'B27E10 independentlyretainsString0 and copiesphones10 via71D1C0 into temporary32Brecord', 'retain': "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied.", 'release': '7063E0releasesphoneStringsandA16150freesarray;thenString0release', 'invalidation': 'Owningprocessorresultortemporarycopydestruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b27e10.json']}


**语义未定：**

- Text0semantic role; parsed tone integer and phonestringarray layout/ownership areproved.

## ComputedReferenceCache

native_computed_reference_state；88B access span throughB321D0; not editable Ref

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| variant_count | 0x00 | int32; sampler uses positive count or1 | value | captures/model-inventory-20261023/functions/0x140b3a5c0.json |
| notes | 0x20 | ComputedNoteCache** | owned_children | captures/revalidation-20261019/computed-pitch/prerequisite-result-static/transfer.json |
| notes_capacity | 0x28 | int32 | value | captures/revalidation-20261019/computed-pitch/prerequisite-result-static/transfer.json |
| notes_count | 0x2C | int32 | value | captures/model-inventory-20261023/functions/0x140bc7670.json |
| group | 0x30 | NoteGroup*; passed to70EB40(group+58,noteindex) | borrowed | captures/revalidation-20261019/computed-pitch/prerequisite-publish-static/cacheUpdate.json |
| effective_language | 0x08 | JUCE String; descriptor override-language else language, adjusted to database default if unsupported | owned_string_ref | captures/model-inventory-20261023/functions/0x140b31ec0.json |
| effective_phoneset | 0x10 | JUCE String; descriptor override-phoneset else phoneset, adjusted with database default language | owned_string_ref | captures/model-inventory-20261023/functions/0x140b31ec0.json |
| relaxed_pronunciation | 0x18 | uint8 bool; effective acoustic58 enum==1 | value | captures/model-inventory-20261023/functions/0x140b31ec0.json |
| european_pronunciation | 0x19 | uint8 bool; effective acoustic5C enum==1 | value | captures/model-inventory-20261023/functions/0x140b31ec0.json |
| reference | 0x38 | NoteGroupReference*; job resolvesvoicefromthispointer | borrowed | captures/revalidation-20261019/computed-pitch/prerequisite-result-static/transfer.json |
| reference_identity | 0x40 | JUCE String retained from Ref.UUID40 | owned_string_ref | captures/model-inventory-20261023/functions/0x140b323a0.json |
| restored_generation | 0x48 | uint64 raw comparison token copied from NoteGroupReference.canonical_word_1f0 on successful disk restore; no signed arithmetic or pointer interpretation asserted | value | captures/model-inventory-20261023/functions/0x140b316a0.json |
| current_generation | 0x50 | uint64 raw comparison token copied from NoteGroupReference.canonical_word_1f0 on successful disk restore; no signed arithmetic or pointer interpretation asserted | value | captures/model-inventory-20261023/functions/0x140b316a0.json |

**生命周期：** {'construct': "B323A0 initializes88B: count1, Strings8/10/40empty, flags18/19zero, notesempty, words48/50zero; borrows inputRef38 and Ref.targetGroup200 into30; retains Ref.UUID40 into cache.identity40. Iterates group's current notes, allocates176B each viaB32AD0, thenB31EC0refreshes reference-level state.", 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': '73F110 releasesString40,73EC20walksnotesbackwards/calls73EA40on176Bchildrenandfreesthepointerarray,releasesStrings10/8; embeddedcachebytesnotfreedby73F110itself', 'invalidation': 'Cache owner rebuild/destruction; copied records independent; reference removal B34C80 calls73F110 then frees88B; added reference allocates88B/B323A0 and inserts owned pointer into row', 'evidence': ['captures/revalidation-20261019/computed-pitch/prerequisite-result-static/transfer.json', 'captures/model-inventory-20261023/functions/0x14073f110.json', 'captures/model-inventory-20261023/functions/0x14073ec20.json', 'captures/model-inventory-20261023/functions/0x140b323a0.json']}

- ComputedNoteCache：B321D0 separately allocates176B and clonesB32BD0; getters borrow pointer array
- NoteGroup：cache preserves raw group pointer distinct from Ref
- NoteGroupReference：borrowedreference38; independent88B snapshot embeddedjob+68
- VoiceDatabaseDescriptor：C13070 resolves independent seven-String descriptor; B31EC0 chooses effective language/phoneset
- VoiceParameters：C10B30 resolves effective208B acoustic copy for choir count and pronunciation flags;70A790 destroys temporary
- VoiceDatabaseCapability：B31EC0 resolves shared capability through70AFD0, reads slots2/3/6/10 for defaults/languages/count policy, then releases returned control; this is distinct from seven-String descriptor and proves no availability predicate
- ComputedCacheTable：B33570 returns a borrowed reference-cache pointer owned by the table/track-row graph; selected getters read this existing host cache
- ComputedCacheResultPacket：cache production support: B338F0 can transfer independently owned note data from a worker result packet into persistent reference cache. This explains origin and ownership of getter-visible data; no direct getter-to-job scheduling call is asserted

**语义未定：**

- Generation48/50 exact update policy.

## ComputedSampleKnot

native_curve_point；16B POD stride

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| coordinate | 0x00 | float64 projectblick | value | captures/revalidation-20261019/computed-pitch/static/curveEval.json |
| value | 0x08 | float32; semitonepitch orvoicingweight dependingcurve | value | captures/revalidation-20261019/computed-pitch/static/curveEval.json |

**生命周期：** {'construct': 'D984E0sortedinsertionofcoordinatefloat64andvaluefloat32; copies16Bincludinguninterpretedtail4B', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': 'No perelementcleanup; containingvectorownsbytes', 'invalidation': 'Containingcurve replacement/destruction', 'evidence': ['captures/revalidation-20261019/computed-pitch/static/curveEval.json']}


**范围与限制：**

- Final4B padding semantics unproved.

## ComputedTrackCacheRow

native_reference_cache_pointer_array；24B object: JUCE reference-cache pointer array at0 and borrowed Track pointer10; ctorB31DB0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| references | 0x00 | ComputedReferenceCache** | owned_children | captures/model-inventory-20261023/functions/0x140b33570.json |
| reference_count | 0x0C | int32 | value | captures/model-inventory-20261023/functions/0x140b33570.json |
| reference_capacity | 0x08 | int32 | value | captures/model-inventory-20261023/functions/0x140b34c80.json |
| track | 0x10 | Track* | borrowed | captures/model-inventory-20261023/functions/0x140b31db0.json |

**生命周期：** {'construct': 'B31DB0 zeroes array0/data/cap/count,borrowsTrack10,allocates88B mainRefcache atindex0 viaB323A0(Track3F0),thenallocates88BcacheforeachTrack608extraRef;703490growsownedpointerbuffer', 'retain': 'Borrowed read-only by the three computed getters; no cache retain in these bodies.', 'release': '73EB80 removes reference pointers backwards,73F110 destroys each88B cache then9E598C frees it; clears count andA16150-frees pointer buffer. 73EE70 andB35000 free24Browallocationafter73EB80.', 'invalidation': 'Parent table rebuild', 'evidence': ['captures/model-inventory-20261023/functions/0x140b33570.json', 'captures/model-inventory-20261023/functions/0x14073eb80.json', 'captures/model-inventory-20261023/functions/0x140b34c80.json']}

- ComputedReferenceCache：row slots reference computed state per main/extra reference
- Track：owns noTrack: B31DB0 borrows sourceTrack10; builds mainRef fromTrack3F0 andextrasTrack608/count614

## CurveDefinition

native value record；{'size_bytes': 56, 'table_va': '0x14191D7F0', 'table_records': 11, 'table_storage': 'mutable native global data initialized by6F4440; String pointers refer to owned runtime heap/static allocations, not immutable PE image record bytes', 'string_20_28_initializer_examples': {'pitchDelta': ["'", "'"], 'vibratoEnv': ['x', 'x'], 'loudness': ['dB', 'dB'], 'tension': ['Tense', 'Relax'], 'breathiness': ['Breathy', 'Clean'], 'voicing': ['Voiced', 'Unvoic.'], 'gender': ['Mascul.', 'Femini.'], 'mouthOpening': ['Open', 'Closed']}, 'flag_30_true_type_ids': [0, 1, 2, 7, 9], 'extra_fields_consumer': '789860 copiesdef+20/+28/+30; falseflag returnslabelpair[upper,lower]; trueflag formatsnumbers from787CE0 effectivepanelrange andappends matchingunitlabel; explicitVoicing/Vibrato/Rap branches remain method-local, not interpolation semantics'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| type_id | 0x0 | int32 | inline value | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json |
| display_name | 0x8 | JUCE String | refcounted String | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json |
| type_name | 0x10 | JUCE String | refcounted String | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json |
| minimum | 0x18 | float32 | inline value | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json |
| maximum | 0x1c | float32 | inline value | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json |
| upper_label_or_unit | 0x20 | JUCE String: upper endpoint label, or suffix appended to numeric upper limit | refcounted String | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json; captures/model-inventory-20261023/functions/0x140789860.json |
| lower_label_or_unit | 0x28 | JUCE String: lower endpoint label, or suffix appended to numeric lower limit | refcounted String | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json; captures/model-inventory-20261023/functions/0x140789860.json |
| numeric_endpoint_labels | 0x30 | uint8 bool:1 format number+unit endpoints,0 use endpoint labels directly | inline value | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json; captures/model-inventory-20261023/functions/0x140789860.json |
| default_value | 0x34 | float32 | inline value | captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json; captures/model-inventory-20261023/functions/0x1406f4440.json |

**生命周期：** {'construct': '706CD0 scans11 records bytypeid; unknownid falls back tofirstrecord; type9 specifically setsdisplayName=suffix,typeName=vocalMode_+suffix; retainsfour outputStrings and consumes input suffixowner', 'retain': 'temporary owned String copies', 'release': '7070E0 decrements all four owned String references', 'invalidation': 'temporary definition destroyed afterresultpublishing; global11record table has process lifetime andarraycleanup1411F2640 calls7070E0 perrecord. No selectedmethod mutates globaldefinitions.', 'evidence': ['captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionCtor.json', 'captures/model-inventory-20261023/functions/0x1406f4440.json', 'captures/model-inventory-20261023/functions/0x1411f2640.json', 'captures/revalidation-20261018/automation-interpolation-v1/static-v4/functions/definitionDtor.json', 'captures/model-inventory-20261023/functions/0x140789860.json', 'captures/model-inventory-20261023/functions/0x140787ce0.json']}

- CurveDefinitionResult：getDefinition publishes selected fields
- AutomationParameterId：constructor consumes owned temporarykey value
- JuceString：owned native String values in identified fields

## CurveDefinitionResult

structured script result；{'representation': 'owned DynamicObject, allocation32B; dictionary keys are not native byte offsets'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| displayName | 结构化值键／未定偏移 | String | owned property | captures/revalidation-20261018/automation-setters-v1/static-v1/getDefinitionBody.json |
| typeName | 结构化值键／未定偏移 | String | owned property | captures/revalidation-20261018/automation-setters-v1/static-v1/getDefinitionBody.json |
| range | 结构化值键／未定偏移 | ARRAY[double minimum,double maximum] (float32 promoted) | owned array property | captures/revalidation-20261018/automation-setters-v1/static-v1/getDefinitionBody.json |
| defaultValue | 结构化值键／未定偏移 | double (float32 promoted) | owned property | captures/revalidation-20261018/automation-setters-v1/static-v1/getDefinitionBody.json |

**生命周期：** {'construct': 'BB8F90 allocates DynamicObject32B, refs+8 and NamedValueSet+10', 'retain': 'native OBJECT result reference count', 'release': 'native Var cleanup recursively releases result properties', 'invalidation': 'borrowed properties valid only until outer result cleanup', 'evidence': ['captures/revalidation-20261018/automation-setters-v1/static-v1/getDefinitionBody.json']}

- DynamicObject：32B owned result dictionary with refcount+8
- VarArray：range property is owned32B two-DOUBLE array
- Var：properties copied using16B tagged value representation
- JuceString：displayName/typeName properties own retained String values

## CurvePointPairs

structured arguments/results；{'representation': 'ARRAY of ARRAY[INT64 blick,DOUBLE value]; underlying raw values are float32'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| elements | 结构化值键／未定偏移 | array<[int64,double]> | result outer ARRAY owns nested arrays; setter synchronously borrows native outer argument | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPoints.json |

**生命周期：** {'construct': 'host getter builds nested arrays; setter converts value tofloat32; Curve.setPoints sorts/deduplicates by blick', 'retain': 'retaining outer ARRAY extends nested array lifetime', 'release': 'clean only genuine outer native owner; borrowed aliases must never be cleaned', 'invalidation': 'all borrowed nested views die with outer owner', 'evidence': ['captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPoints.json']}

- PitchCurvePoints：Curve getters serialize and setPoints populates
- AutomationTree：Automation getters serialize
- VarArray：outer andinner arrays are native32B refcounted arrays
- Var：inner pair consists of16B INT64 andDOUBLE tagged values

## Document

selected_host_owner_layout_view；{'minimum_access_bytes': 10016, 'vtable': '0x14158D628', 'applicability': 'borrowed GUI-host document selectedfields/owners; applicationallocation andunconsumed UIstate outside thisview'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| undo_storage | 0x58 | UndoManager | embedded | sdk/backend/live/sv_layout.h:1839 |
| playback | 0xe8 | PlaybackControl | embedded | captures/revalidation-20261018/root-reads-v1/static-v1/playbackRoot.json |
| project | 0x2718 | Project* | document-owned pointer; constructor/destructor chain unresolved | captures/revalidation-20261018/root-reads-v1/static-v1/projectRoot.json |
| saved_transaction_stamp | 0x2770 | int64 timestamp token | scalar | sdk/backend/live/sv_layout.h:1851 |
| last_seek_blick | 0x2778 | int64 blick | scalar | sdk/backend/live/sv_layout.h:3258 |
| audio_layout | 0x22f8 | int32 selector; distinct from derived channel count | scalar | sdk/backend/live/sv_layout.h:3126 |
| audio_session | 0x2698 | NativeAudioSession* | owned; detached from playback before replacement/destruction | captures/model-inventory-20261023/functions/0x140a85460.json |

**生命周期：** {'construct': 'A89620 constructor initializes base, embedded UndoManager+58 and inlined Playback+E8; full remaining document model not reconstructed', 'retain': 'borrowed by session environment', 'release': 'not reconstructed', 'invalidation': 'project replacement/document closure', 'evidence': ['captures/revalidation-20261018/root-reads-v1/static-v1/projectRoot.json', 'captures/revalidation-20261018/root-reads-v1/static-v1/playbackRoot.json', 'captures/model-inventory-20261023/functions/0x140a89620.json']}

- Project：owns through pointer slot
- PlaybackControl：embeds
- UndoManager：embeds; Project borrows pointer
- NativeAudioSession：owns at+9880

**范围与限制：**

- SelectedProject/UndoManager/Playback/AudioSession ownership ismodeled. FullDocument sizeof andother embeddedUI objects are notrequired orasserted bythisborrowed selectedcontract.

## DynamicObject

native refcounted dictionary; model wrappers use the same container；{'size_bytes': 32}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | native DynamicObject vtable* | static | sdk/backend/live/sv_layout.h:3668; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/dynamicObjectDelete.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/propertyInsert.json |
| refs | 0x8 | atomic int32 | native owner count | sdk/backend/live/sv_layout.h:3668; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/dynamicObjectDelete.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/propertyInsert.json |
| entries | 0x10 | JuceArrayHeader<PropertyEntry> | owns key/value array | sdk/backend/live/sv_layout.h:3668; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/dynamicObjectDelete.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/propertyInsert.json |

**生命周期：** {'construct': '32B native allocation; factory refs0 then returned Var retain', 'retain': 'OBJECT copy increments refs+8', 'release': 'OBJECT cleanup old refs1 invokes deleting destructor800480', 'invalidation': 'final owner destroys all properties; readable stale memory is invalid', 'evidence': ['sdk/backend/live/sv_layout.h:3668', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/dynamicObjectDelete.json', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/propertyInsert.json']}

- PropertyEntry：array elements
- RefCountedNativeObject：primary base

## EnvironmentLifetimeControl

native24B control owning one-byte environment lifetime marker；{'allocation_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeSharedControlBlock | strong/weak counts initialized1/1 | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| marker | 0x10 | uint8* | owned one-byte allocation; byte content not used as liveness test | captures/model-inventory-20261023/functions/0x140bd11e0.json |

**生命周期：** {'construct': 'BD11E0 allocates one-byte marker and24B control, table14159B090', 'retain': 'environment owns strong reference; timeout targets own weak references', 'release': 'slot0=72A060 frees marker; slot1=70F180 invokes control deleting slot2=7100C0 at finalweak', 'invalidation': 'last strong frees marker; timer tests strong count before using borrowed environment, without atomic strong acquisition', 'evidence': ['captures/model-inventory-20261023/functions/0x14072a060.json', 'captures/model-inventory-20261023/functions/0x14070f180.json', 'captures/model-inventory-20261023/functions/0x140bc9e10.json']}

- NativeSharedControlBlock：inline prefix

## FxFilter

embedded_value；{'size_bytes': 12, 'applicability': 'three embedded filter records; getter/setter and constructor use12-byte stride'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| freq | 0x0 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v2/fx_filter.json |
| gain | 0x4 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v2/fx_filter.json |
| q | 0x8 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v2/fx_filter.json |

**生命周期：** {'construct': 'MixerC0E8D0 sets eachgain0 andqbits1060487823; three frequency defaults bits1122723430/1143812915/1165941555; direct setters preserve absent leaves', 'retain': 'value copy', 'release': 'embedded, no independent destructor', 'invalidation': 'Mixer lifetime', 'evidence': ['captures/revalidation-20261018/fx-sdk-v1/static-v2/fx_filter.json']}


## FxParameters

embedded_value；{'storage_extent_bytes': 112, 'minimum_access_bytes': 108, 'applicability': 'Mixer embeds at88 with nextsnapshot at200; no standalone sizeof assertion'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| room.enabled | 0x0 | uint8 boolean | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| room.positionX | 0x4 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| room.positionY | 0x8 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| room.size | 0xc | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| room.reflectionGain | 0x10 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| eq.enabled | 0x14 | uint8 boolean | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| eq.lowShelf.freq | 0x18 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| eq.lowShelf.gain | 0x1c | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| compressor.enabled | 0x48 | uint8 boolean | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| compressor.attack | 0x4c | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| compressor.ratio | 0x50 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| compressor.threshold | 0x54 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| reverb.type | 0x58 | int32 enum0 clean,1 hall,2 room | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| reverb.enabled | 0x5c | uint8 boolean | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| reverb.preDelay | 0x60 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| reverb.decay | 0x64 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| reverb.dryWetRatio | 0x68 | float32 | scalar | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |
| eq.lowShelf.internal32 | 0x20 | float32 bits | scalar; constructor initializes bits1060487823 (0.7099999785423279); getter does not expose this field | captures/model-inventory-20261023/functions/0x140c0e8d0.json |
| eq.filters | 0x24 | FxFilter[3]; stride12 | embedded | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json |

**生命周期：** {'construct': 'Mixer ctor initializes; full initialization not reconstructed', 'retain': 'plain copied state; getter tree independently reference-counted', 'release': 'embedded; no per-leaf owners', 'invalidation': 'Mixer lifetime; getter result independent after copying', 'evidence': ['captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json', 'captures/revalidation-20261018/fx-sdk-v1/static-v2/fx_filter.json']}

- TrackMixer：embedded owner
- FxFilter：three embedded filters
- DynamicObject：getter creates independent tree; setter accepts differently keyed tree

**语义未定：**

- Internal low-shelf float32 at32 is initialized tobits1060487823 and copied; no public setter/getter label.

**范围与限制：**

- Parent-reserved finalbytes108..111 have no observed member; standalone aggregate sizeof not proven.

## GroupNameOperation

native_notification_operation；24-byte payloadfree descriptor vtable14159DD50

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070cc70.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/model-inventory-20261023/functions/0x140c0e440.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json']}

- NoteGroup：host-built descriptor transfers intoD9B120(Group,op,async0)
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## GroupNameUndoAction

native_undo_action；88-byte action inlineconstructed byC0E440; primarytable14159D800; deletingdtor773BB0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x08 | NativeObjectPath | owned_path | captures/model-inventory-20261023/functions/0x140c0e440.json |
| first_perform | 0x40 | uint8 initialized1 | value | captures/model-inventory-20261023/functions/0x140c0e440.json |
| old_name | 0x48 | JUCE String | independent_owned_String_ref | captures/model-inventory-20261023/functions/0x140c0e440.json |
| new_name | 0x50 | JUCE String | independent_owned_String_ref | captures/model-inventory-20261023/functions/0x140c0e440.json |

**生命周期：** {'construct': 'C0E440 retainsold/current/input Stringrefs,constructs88B action,path08 andold/newrefs48/50; transfershistory throughGroupvirtualslot7', 'retain': 'C154E0 undo/C15410 redo resolveGroup throughcopied56B path,retain old48/new50 String,callC0E440(history0),whichconsumes retainedinput; firstperformD9A530 skipsinitial replay', 'release': '773BB0 releases new_name50 thenold_name48 Stringrefs attext-10,freesbufferatref-1,destroys pathselectors20/indices08,flags&1 frees88B action', 'invalidation': 'Historyclear/branchdiscard; storednamebuffers can outlive Grouprename dueindependentStringrefs', 'evidence': ['captures/model-inventory-20261023/functions/0x140c0e440.json', 'captures/model-inventory-20261023/functions/0x140773bb0.json', 'captures/model-inventory-20261023/functions/0x140c154e0.json', 'captures/model-inventory-20261023/functions/0x140c15410.json']}

- NoteGroup：nameonlyaction,not Note prepare/commit snapshot; equal acceptedname stillrecordsaction
- NativeObjectPath：one56B ownerpath at08

## GroupScaleOperation

native_notification_operation；24-byte payload-free descriptor vtable14159DC40

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070cc70.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/model-inventory-20261023/functions/0x140bb1460.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json']}

- NoteGroup：host-built descriptor transfers intoD9B120(Group,op,async0)
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## HostInfo

native result dictionary schema；{'language_lookup': '703F20 obtains General section throughF4A950 get-or-create child, copies property/defaultVar and converts ownedString. Missing section may cause80B child creation; this path is not universally mutation-free.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| osType | 结构化值键／未定偏移 | String | owned dictionary property | captures/model-inventory-20261023/functions/0x140bc92a0.json |
| osName | 结构化值键／未定偏移 | String | owned dictionary property | captures/model-inventory-20261023/functions/0x140bc92a0.json |
| hostName | 结构化值键／未定偏移 | String | owned dictionary property | captures/model-inventory-20261023/functions/0x140bc92a0.json |
| hostVersion | 结构化值键／未定偏移 | String | owned dictionary property | captures/model-inventory-20261023/functions/0x140bc92a0.json |
| hostVersionNumber | 结构化值键／未定偏移 | int32 | owned dictionary property | captures/model-inventory-20261023/functions/0x140bc92a0.json |
| languageCode | 结构化值键／未定偏移 | String | owned dictionary property | captures/model-inventory-20261023/functions/0x140bc92a0.json |

**生命周期：** {'construct': 'BC92A0 builds native DynamicObject', 'retain': 'result owns outer container', 'release': 'release outer Var recursively', 'invalidation': 'borrowed properties expire with outer owner', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc92a0.json']}

- DynamicObject：dictionary representation
- HostPreferences：borrowed source of languageCode during construction
- SettingsStringDescriptor：General/interfaceLanguage selector

## HostPreferences

native preferences singleton consumed by language lookup；{'allocation_bytes': 696, 'static_lookup_state': {'singleton': '14191CBF8 borrowed HostPreferences*; may beNULL during initialization', 'initializing': '141930011 uint8; set1 beforeallocation, reset0 after publication onnormal path', 'lock': '14191CBC8 WindowsCriticalSection; enter before doublecheck and leave onnormal/reentrant-null branches', 'evidence': ['captures/model-inventory-20261023/functions/0x140703a40.json']}, 'scope': 'Language lookup consumes settings80 and borrows application lifetime. UI/theme interfaces at176 andother unrelated preferences fields are excluded by user scope; they are not claimed reconstructed.', 'limitations': ['Inline UI/theme member implementation is outside the selected nonUI API model scope; its own constructor/destructor calls are recorded, not expanded into UI models.']}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| root_base | 0x0 | RootNestedObject | inline64B root registration andmodel-owner base; concretevptr14158DE48 | captures/model-inventory-20261023/functions/0x140a95f10.json |
| settings_listener | 0x40 | value-tree listener vptr14158DF08 | inline8B callback interface; table isstatic | captures/model-inventory-20261023/functions/0x140a95f10.json |
| global_registration | 0x48 | NativeGlobalRegistration | inline process registration | captures/model-inventory-20261023/functions/0x140a95f10.json; captures/model-inventory-20261023/functions/0x140712a00.json |
| settings | 0x50 | NativeValueTreeHandle | owned ApplicationSettings tree | captures/model-inventory-20261023/functions/0x140a95f10.json; captures/model-inventory-20261023/functions/0x140703f20.json |
| secondary_tree | 0x80 | NativeValueTreeHandle | owned optional tree; constructorNULL | captures/model-inventory-20261023/functions/0x140a95f10.json; captures/model-inventory-20261023/functions/0x140712a00.json |

**生命周期：** {'construct': '703A40 borrows singleton14191CBF8, lazily allocates696B/A95F10 whenabsent under lock14191CBC8 and initialization guard141930011; reentry whileguardset/singletonabsent returnsNULL. Settingsroot80 contains80B ApplicationSettings node', 'retain': 'native application owns singleton; getter borrows it and acquires temporary strong childhandle', 'release': '712A00 clears singleton ifself, destroysUI/theme member, releases secondary/settings handles throughF4AE50, removes globalregistration, destroysrootbase; flags1free. Getter onlyreleases its temporary sectionhandle andString temporaries.', 'invalidation': 'application preferences teardown; noSDK ownership of this singleton', 'evidence': ['captures/model-inventory-20261023/functions/0x140703a40.json', 'captures/model-inventory-20261023/functions/0x140703f20.json']}

- NativeValueTreeHandle：owned settingsroot used by selectedlookup
- SettingsStringDescriptor：lookup argument
- RootNestedObject：shared root-model base
- NativeGlobalRegistration：inline process-registration owner
- WindowsCriticalSection：global initialization lock at14191CBC8; not an object member

**范围与限制：**

- Language lookup consumes settings80 and borrows application lifetime. UI/theme interfaces at176 andother unrelated preferences fields are excluded by user scope; they are not claimed reconstructed.
- Inline UI/theme member implementation is outside the selected nonUI API model scope; its own constructor/destructor calls are recorded, not expanded into UI models.

## IndexProvider

native parent/index polymorphic interface；{'minimum_access_bytes': 8, 'virtual_operations': {'0x20': 'int32 index(provider*,indexed_object*)', '0x28': 'int32 selector(provider*,indexed_object*)', '0x30': 'NestedObject* child(provider*,int32 index,int32 selector)'}, 'concrete_dispatch': [{'parent': 'Note', 'table': '0x14159ccd0', 'index': '0x140be93f0', 'selector': '0x140be9390', 'child': '0x140be9370', 'branches': 'RetakeList at+C8 has index0,selector64000; unmatched index/selector=-1,childNULL.', 'evidence': ['captures/model-inventory-20261023/functions/0x140be93f0.json', 'captures/model-inventory-20261023/functions/0x140be9390.json', 'captures/model-inventory-20261023/functions/0x140be9370.json']}, {'parent': 'NoteGroup', 'table': '0x14159dcc0', 'index': '0x140c09d20', 'selector': '0x140c09c30', 'child': '0x140c09b90', 'branches': 'selector0 ordinaryAutomation array+48;1 Note collection+58;2 Automation ID9 array+170;3 PitchControl collection+180. Point/Curve child resolves complete pointer+8 NestedObject view.', 'evidence': ['captures/model-inventory-20261023/functions/0x140c09d20.json', 'captures/model-inventory-20261023/functions/0x140c09c30.json', 'captures/model-inventory-20261023/functions/0x140c09b90.json']}, {'parent': 'NoteGroupReference', 'table': '0x14159cb38', 'index': '0x140c0c8d0', 'selector': '0x140c0c7e0', 'child': '0x140c0c7a0', 'branches': 'selector0 VoiceParameters+C0;1 optional instrumental metadata pointer+208;64000 RetakeList+198. Recognized child index0; unmatched index/selector=-1.', 'evidence': ['captures/model-inventory-20261023/functions/0x140c0c8d0.json', 'captures/model-inventory-20261023/functions/0x140c0c7e0.json', 'captures/model-inventory-20261023/functions/0x140c0c7a0.json']}, {'parent': 'Track', 'table': '0x14159d918', 'index': '0x140c08640', 'selector': '0x140c08560', 'child': '0x140c08500', 'branches': 'selector0 mainNoteGroup+120;1 mainReference+3F0;2 extrasarray+608;3 TrackMixer+50. Embedded children index0; extras use0-based storage index.', 'evidence': ['captures/model-inventory-20261023/functions/0x140c08640.json', 'captures/model-inventory-20261023/functions/0x140c08560.json', 'captures/model-inventory-20261023/functions/0x140c08500.json']}, {'parent': 'Project', 'table': '0x14158d768', 'index': '0x140bf0530', 'selector': '0x140bf0430', 'child': '0x140bf03b0', 'branches': 'selector0 TimeAxis+48;1 libraryarray+B0;2 tracksarray+C0;3 ProjectTextState+D0;4 ProjectAuxiliaryState+128. Embedded child index0; arrays use0-based storage index.', 'evidence': ['captures/model-inventory-20261023/functions/0x140bf0530.json', 'captures/model-inventory-20261023/functions/0x140bf0430.json', 'captures/model-inventory-20261023/functions/0x140bf03b0.json']}], 'concrete_table_evidence': ['captures/model-inventory-20261023/095-index-and-pool-references.json', 'captures/model-inventory-20261023/110-parent-tables-and-profile.json'], 'leaf_defaults': 'VoiceParameters,RetakeList,TrackMixer,TimeAxis and PitchControl NestedObject view use709A90(index/selector returns0) andD9B300(childNULL); no independent provider allocation.', 'precondition': 'Internal child resolution expects valid constructed path indices. Some array branches compare signed upper bounds only; this is not permission to pass unchecked negative public indices.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | provider virtual table* | static | captures/revalidation-20261020/nested-bindings/static-v1/functions/getIndexInParent_body.json |

**生命周期：** {'construct': 'concrete parent/container supplies provider', 'retain': 'borrowed by child', 'release': 'concrete parent owns provider lifetime', 'invalidation': 'detach/removal/reordering', 'evidence': ['captures/revalidation-20261020/nested-bindings/static-v1/functions/getIndexInParent_body.json']}

- NestedObject：provider is a parent model view; D9A550 recurses through its own parent chain

## InstrumentalAudioMetadata

native_owned_polymorphic_model；144-byte polymorphic model; primarytable14159CBE0; copy-initializing helperBE8C20->BE8850; deletingdtor76B970; RTTI TD1418B8D58 .?AVWlSrONSNhQR1C@@, COL1416162F0(signature1,offset0,self16162F0) verified in original PE

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| duration_seconds | 0x38 | double | value | captures/model-inventory-20261023/functions/0x140c0a8a0.json |
| source_location | 0x30 | JUCE String; BE89B0source/optionalbaseconstruction,backslash-to-slashnormalization | owned_string | captures/model-inventory-20261023/functions/0x140be89b0.json |
| flag60 | 0x60 | uint8 initialized1 | value | captures/model-inventory-20261023/functions/0x140be8c20.json |
| array_data | 0x40 | 4-byte trivially copied element*; signedness/numeric meaning unresolved | owned_array | captures/model-inventory-20261023/functions/0x14070f110.json |
| array_capacity | 0x48 | int32 | value | captures/model-inventory-20261023/functions/0x140be8850.json |
| array_count | 0x4C | int32 | value | captures/model-inventory-20261023/functions/0x140be8850.json |
| storage50 | 0x50 | uint64 copied verbatim | value | captures/model-inventory-20261023/functions/0x140be8850.json |
| storage58 | 0x58 | uint64 copied verbatim | value | captures/model-inventory-20261023/functions/0x140be8850.json |
| storage68 | 0x68 | uint64 copied verbatim | value | captures/model-inventory-20261023/functions/0x140be8850.json |
| subobject70 | 0x70 | JUCE array header: data+0, int32 capacity+8, int32 count+C; 8-byte trivially copied elements | embedded_owned_array | captures/model-inventory-20261023/functions/0x140766ca0.json; captures/model-inventory-20261023/functions/0x140767f50.json |
| subobject80 | 0x80 | JUCE array header: data+0, int32 capacity+8, int32 count+C; 8-byte trivially copied elements | embedded_owned_array | captures/model-inventory-20261023/functions/0x140766ca0.json; captures/model-inventory-20261023/functions/0x140767f50.json |

**生命周期：** {'construct': 'Ref copyC092B0 allocates144B andcallsBE8C20 fromsource208,thenbindsparent viaobjectvirtualslot2 BE89B0 initializesallthreearrayheaders40/70/80emptyandword68zero,flag60=1;words50/58arenotinitializedbythisconstructor;buildssource_location30fromconsumedsource/optionalbaseStringsandnormalizesbackslash→slash. EC5E10temporaryreaderprovidesduration38=int64reader18/doublereader8;readerthenvirtualdeleted. 7682B0allocates144Bandmoves/retainsStringinputsintothisconstructor.', 'retain': 'BE8850(destRCX,sourceRDX) retainsString30,replacesdestinationStringwithrelease,copiesduration38,independentlycopiesarray40/count4C via70F110 andfreesoldarray,copies50/58/68 words,766CA0-copies16Bsubobjects70/80. flag60 remainsconstructorstate.', 'release': '767F50 clears counts8C/7C/4C, A16150-frees independent buffers80/70/40, releases String30 atomically attext-10, then destroys NestedObject base709990. Deleting76B970 frees144B allocation when flags&1. POD elements have no per-element destructor.', 'invalidation': 'OwningRefdestruction/replacement', 'evidence': ['captures/model-inventory-20261023/functions/0x140c092b0.json', 'captures/model-inventory-20261023/functions/0x140767f50.json', 'captures/model-inventory-20261023/functions/0x140766ca0.json', 'captures/model-inventory-20261023/functions/0x14070f110.json', 'captures/model-inventory-20261023/functions/0x140be89b0.json', 'captures/model-inventory-20261023/functions/0x1407682b0.json']}

- NoteGroupReference：optional owned object208; instrumental effective end adds its duration seconds to time-offset converted through Project TimeAxis

**语义未定：**

- Semanticmeaningofwords50/58/68/flag60andopaque4B/8Barrayelements;directexact275consumerspreservetheseasPODwithoutnumericinterpretation. Allocation/stride/copy/destructionareclosed;EC5E10temporaryreaderusedonlyfordurationandvirtualdeletionisexplicitopaqueboundary.

## InvocationErrorResult

native error projected into Lua table fields；{}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| name | 结构化值键／未定偏移 | String InvocationError | Lua-owned table value copied from native Strings/scalars | captures/model-inventory-20261023/functions/0x140b84d30.json |
| message | 结构化值键／未定偏移 | String | Lua-owned table value copied from native Strings/scalars | captures/model-inventory-20261023/functions/0x140b84d30.json |
| lineNumber | 结构化值键／未定偏移 | int32 | Lua-owned table value copied from native Strings/scalars | captures/model-inventory-20261023/functions/0x140b84d30.json |
| methodName | 结构化值键／未定偏移 | String | Lua-owned table value copied from native Strings/scalars | captures/model-inventory-20261023/functions/0x140b84d30.json |
| originFunction | 结构化值键／未定偏移 | String | Lua-owned table value copied from native Strings/scalars | captures/model-inventory-20261023/functions/0x140b84d30.json |
| __invocation_error__ | 结构化值键／未定偏移 | bool true | Lua-owned table value copied from native Strings/scalars | captures/model-inventory-20261023/functions/0x140b84d30.json |

**生命周期：** {'construct': 'B84D30 copies NativeScriptError and latest ScriptSourceLocation into6field Lua table, installs __tostring metatable, raises Lua error', 'retain': 'Lua GC manages table/String values', 'release': 'Lua error-stack cleanup or state disposal', 'invalidation': 'Lua state lifetime; raw native error pointer is not stored', 'evidence': ['captures/model-inventory-20261023/functions/0x140b84d30.json']}

- NativeScriptError：source error
- ScriptSourceLocation：source frame
- LuaProtectedErrorFrame：native Lua exception target

## JuceArrayHeader

native contiguous array header；{'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| data | 0x0 | T* | outer array owns storage | sdk/backend/live/sv_layout.h:3685 |
| capacity | 0x8 | int32 elements | inline | sdk/backend/live/sv_layout.h:3685 |
| count | 0xc | int32 elements | inline | sdk/backend/live/sv_layout.h:3685 |

**生命周期：** {'construct': 'dataNULL/capacity0/count0 or native reserve', 'retain': 'header is not refcounted', 'release': 'element destruction plus storage release belongs to enclosing owner', 'invalidation': 'growth/erase can invalidate element addresses', 'evidence': ['sdk/backend/live/sv_layout.h:3685']}


## JuceString

native reference-counted UTF-8 string；{'size_bytes': 8}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| text | 0x0 | UTF-8 char* | owned reference or immortal empty singleton | sdk/backend/live/sv_layout.h:1882 |
| allocation.refs | -0x10 | atomic int32 relative to text pointer | stored count is owners minus one | sdk/backend/live/sv_layout.h:1882 |
| allocation.capacity | -0x8 | uint64 relative to text pointer | allocation header | sdk/backend/live/sv_layout.h:1882 |

**生命周期：** {'construct': '8059A0 copies UTF-8 into native allocation;805450 is narrow-byte constructor', 'retain': 'atomic increment at text-16 except empty singleton', 'release': '709960 decrements and frees at stored count -1; input slot unchanged', 'invalidation': 'text and views expire after final owner', 'evidence': ['sdk/backend/live/sv_layout.h:1882']}


## LibraryGroupUndoAction

native_class；808-byte library insertion/removal action; vt14159CFA8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x8 | NativeObjectPath | owned copied target path | captures/model-inventory-20261023/functions/0x14076dcb0.json |
| first_perform | 0x40 | uint8 boolean | scalar; initial1 | captures/model-inventory-20261023/functions/0x14076dcb0.json |
| index | 0x48 | int32 | scalar | captures/model-inventory-20261023/functions/0x14076dcb0.json |
| removal | 0x4c | uint8 boolean | scalar | captures/model-inventory-20261023/functions/0x14076dcb0.json |
| group_copy | 0x50 | NoteGroup snapshot | embedded copy constructed through C12F20 | captures/model-inventory-20261023/functions/0x14076dcb0.json |
| original_UUID | 0x320 | JuceString | retained source group UUID | captures/model-inventory-20261023/functions/0x14076dcb0.json |

**生命周期：** {'construct': '76DCB0(project,index,isRemoval)', 'retain': 'Project virtual slot7 transfers to history; shared undo76DBF0 calls insert(slot7) whenremoval1 else remove(slot8); redo76DC10 inverse; initial performD9A530 clearsfirstperform without mutating twice; insertC171A0 resolves current typed Project via path, allocates720-byte Group copy, restores retained UUID+320 to newGroup+40, consumes intoBF0200(savedindex,history0); removeC170F0 callsBEF590(history0)', 'release': 'releases UUID+320, destroys embedded Group+50 via76DE10, destroys NativeObjectPath vectors+20/+8, optionally frees action', 'invalidation': 'history clear/branch replacement', 'evidence': ['captures/model-inventory-20261023/functions/0x14076dcb0.json', 'captures/model-inventory-20261023/functions/0x140bf0200.json', 'captures/model-inventory-20261023/functions/0x140bef590.json', 'captures/model-inventory-20261023/functions/0x14076dd80.json', 'captures/model-inventory-20261023/functions/0x14076dbf0.json', 'captures/model-inventory-20261023/functions/0x14076dc10.json', 'captures/model-inventory-20261023/functions/0x140c171a0.json', 'captures/model-inventory-20261023/functions/0x140c170f0.json']}

- NativeObjectPath：constructed by D9A550
- NoteGroup：embedded snapshot

## LuaEnvironmentLookup

native64B global map from Lua-state pointer to borrowed environment；{'size_bytes': 64, 'rehash': '762D60 rounds requested bucket count to power-of-two,701DD0 allocates2 pointers per bucket, resets sentinel endpoints and relinks existing32B nodes; pointees remain borrowed.', 'rehash_evidence': ['captures/model-inventory-20261023/functions/0x140762d60.json']}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| max_load_factor | 0x0 | float32 | inline | captures/model-inventory-20261023/functions/0x140762a70.json |
| sentinel | 0x8 | LuaEnvironmentLookupNode* | owns circular-list sentinel | captures/model-inventory-20261023/functions/0x140762a70.json |
| size | 0x10 | uint64 | inline node count | captures/model-inventory-20261023/functions/0x140b856b0.json |
| buckets_begin | 0x18 | LuaEnvironmentLookupBucket* | owned contiguous bucket allocation | captures/model-inventory-20261023/functions/0x140762a70.json |
| buckets_end | 0x20 | LuaEnvironmentLookupBucket* | one past active bucket records | captures/model-inventory-20261023/functions/0x140762a70.json |
| buckets_capacity_end | 0x28 | LuaEnvironmentLookupBucket* | one past allocation | captures/model-inventory-20261023/functions/0x140762a70.json |
| mask | 0x30 | uint64 | hash bucket mask | captures/model-inventory-20261023/functions/0x140762a70.json |
| bucket_count | 0x38 | uint64 | inline logical bucket count | captures/model-inventory-20261023/functions/0x140762a70.json |

**生命周期：** {'construct': '6F3A30 initializes global14192F310 with maxload1.0,32B sentinel and128B array of8 endpoint pairs;762A70 allocates32B key/value nodes', 'retain': 'map owns nodes, never Lua state or environment', 'release': 'B856B0 unlinks matching state node and frees it before Lua close; exit1411F1D10 frees bucket vector through701120 then761CB0 frees remaining nodes and sentinel', 'invalidation': 'lookupB82A00 returns borrowed environment orNULL; map entry does not extend either lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x1406f3a30.json', 'captures/model-inventory-20261023/functions/0x140b856b0.json', 'captures/model-inventory-20261023/functions/0x1411f1d10.json', 'captures/model-inventory-20261023/functions/0x140761cb0.json']}

- LuaEnvironmentLookupNode：owned linked entries
- LuaEnvironmentLookupBucket：owned bucket array

## LuaEnvironmentLookupBucket

native16B pair of hash bucket endpoints；{'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| first | 0x0 | LuaEnvironmentLookupNode* | borrowed list endpoint or sentinel | captures/model-inventory-20261023/functions/0x140762a70.json |
| last | 0x8 | LuaEnvironmentLookupNode* | borrowed list endpoint or sentinel | captures/model-inventory-20261023/functions/0x140762a70.json |

**生命周期：** {'construct': 'enclosing map allocates bucket array', 'retain': 'no pointee retain', 'release': 'enclosing map frees array storage', 'invalidation': 'rehash/removal changes endpoints', 'evidence': ['captures/model-inventory-20261023/functions/0x140762a70.json']}


## LuaEnvironmentLookupNode

native32B state-to-environment list node；{'allocation_bytes': 32}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next | 0x0 | LuaEnvironmentLookupNode* | container link | captures/model-inventory-20261023/functions/0x140762a70.json |
| previous | 0x8 | LuaEnvironmentLookupNode* | container link | captures/model-inventory-20261023/functions/0x140762a70.json |
| state | 0x10 | lua_State* | borrowed pointer key | captures/model-inventory-20261023/functions/0x140762a70.json |
| environment | 0x18 | ScriptEnvironment* | borrowed map value | captures/model-inventory-20261023/functions/0x140762a70.json |

**生命周期：** {'construct': '762A70 allocates32B and copies16B key/value pair', 'retain': 'container owns node only', 'release': 'B856B0 unlinks and frees without releasing either borrowed pointer', 'invalidation': 'environment disposal removes entry before Lua close', 'evidence': ['captures/model-inventory-20261023/functions/0x140b856b0.json']}


## LuaOwnedVarUserdata

Lua userdata payload containing an owned native Var；{'payload_bytes': 16, 'applicability': {'category': 'native_lua_frontend_reference', 'selected_call_reachable': False, 'qualification': 'Reference evidence distinguishing native METHOD holders from Lua userdata; this does not add caller Lua execution to the SDK.'}, 'gc_cleanup': 'B82B00 locates userdata payload,invokes tag+58(&payload.value),returns0; userdata header/storage owned by Lua GC'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| value | 0x0 | Var | moved owner from source Var | captures/model-inventory-20261023/functions/0x140b831a0.json |

**生命周期：** {'construct': 'B831A0 calls E56B00(lua_State,16), moves Var into returned payload, marks source VOID', 'retain': 'Lua GC owns payload; native Var ownership moved, not blindly duplicated', 'release': 'metatable __gc B82B00 cleans owned Var', 'invalidation': 'Lua collection or state destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b831a0.json']}

- Var：owned16B payload
- LuaUserdataAllocation：GC allocation header before payload

## LuaProtectedErrorFrame

native16B Lua protected-call error frame；{'size_bytes': 16, 'scope': 'This frame protects exceptions; it does not create Lua CallInfo frames or by itself establish the debug precondition inB84760.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| previous | 0x0 | LuaProtectedErrorFrame* or NULL | borrowed previous stack frame | captures/model-inventory-20261023/functions/0x140e4d760.json |
| status | 0xc | int32 | initialized0; Lua throw stores status before C++ throw | captures/model-inventory-20261023/functions/0x140e4d760.json; captures/model-inventory-20261023/functions/0x140e4d820.json |

**生命周期：** {'construct': 'E4D760 creates call-local frame and installs pointer at lua_State+58; preserves previous frame and call counters', 'retain': 'no reference counting; active protected call owns stack storage', 'release': 'restores previous state+58 and call counters after callback/catch; stack allocation expires on return', 'invalidation': 'E4D820 throws pointer to active frame using native C++ exception metadata lua_longjmp*; frame must remain active through catch', 'evidence': ['captures/model-inventory-20261023/functions/0x140e4d760.json', 'captures/model-inventory-20261023/functions/0x140e4d820.json']}


**范围与限制：**

- This frame protects exceptions; it does not create Lua CallInfo frames or by itself establish the debug precondition inB84760.

## LuaUserdataAllocation

Lua GC userdata allocation used by owned native Var payload；{'allocation_bytes': 48, 'scope': 'Only zero-user-value allocation path used byB831A0; generalized Lua VM objects are separate', 'applicability': {'category': 'native_lua_frontend_reference', 'selected_call_reachable': False, 'qualification': 'Supports owned-Var userdata reference model; no native SDK execution path is inferred from this allocation evidence.'}}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next_gc_object | 0x0 | Lua GC object* | linked into state global+70 list | captures/model-inventory-20261023/functions/0x140e56b00.json |
| type | 0x8 | uint8=7 | inline Lua userdata type | captures/model-inventory-20261023/functions/0x140e56b00.json |
| gc_mark | 0x9 | uint8 | copied from global state+64 masked0x18 | captures/model-inventory-20261023/functions/0x140e56b00.json |
| user_value_count | 0xa | uint16=0 for this allocator | inline | captures/model-inventory-20261023/functions/0x140e56b00.json |
| payload_length | 0x10 | uint64 | inline requested size | captures/model-inventory-20261023/functions/0x140e56b00.json |
| metatable | 0x18 | Lua table* initiallyNULL | GC reference, installed by B831A0/E56DD0 | captures/model-inventory-20261023/functions/0x140e56b00.json; captures/model-inventory-20261023/functions/0x140b831a0.json |
| payload | 0x20 | LuaOwnedVarUserdata | inline owned native Var in selected path | captures/model-inventory-20261023/functions/0x140b831a0.json |

**生命周期：** {'construct': 'E56B00 allocates requested size+32 viaLua allocator,links GC chain,pushes tagged userdata value; selected payload16 gives total48B', 'retain': 'Lua reachable-object tracing, separate from native Var ownership inside payload', 'release': 'Lua finalizer B82B00 releases native Var; Lua allocator owns raw GC storage', 'invalidation': 'Lua GC/state close; pointer may not outlive owning Lua state', 'evidence': ['captures/model-inventory-20261023/functions/0x140e56b00.json', 'captures/model-inventory-20261023/functions/0x140b82b00.json']}

- LuaOwnedVarUserdata：inline selected payload

**范围与限制：**

- Only zero-user-value allocation path used byB831A0; generalized Lua VM objects are separate

## LuaValueRegistry

environment registry of native wrappers around Lua values；{'allocation_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| links | 0x0 | JuceArrayHeader<LuaValueWeakLink*> | owns array and one reference per link; does not own wrappers | captures/model-inventory-20261023/functions/0x140762960.json |

**生命周期：** {'construct': 'environment ctor allocates zero16B header', 'retain': '762960 retains/creates wrapper master link and appends one owned link reference', 'release': '761D80 invalidates wrapper.state+10 then destroys registry storage', 'invalidation': 'environment teardown invalidates wrappers even if other native owners survive', 'evidence': ['captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/environmentDestroy.json']}

- JuceArrayHeader：inline registry header
- LuaValueWeakLink：owned weak-target links

## LuaValueWeakLink

native24B weak-target link for Lua value wrappers；{'allocation_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | RefCountedNativeObject | owns link allocation independently of target | captures/model-inventory-20261023/functions/0x140762960.json |
| target | 0x10 | LuaValueWrapper* or NULL | borrowed; wrapper destructor clears it | captures/model-inventory-20261023/functions/0x140762760.json |

**生命周期：** {'construct': '762960 allocates24B,table141597480,refs0,target; wrapper and registry each retain one owner', 'retain': 'atomic refs+8', 'release': '711FF0 frees link only; does not delete target', 'invalidation': 'target cleared by762760; registry checks target before state invalidation and761D10 releases links', 'evidence': ['captures/model-inventory-20261023/functions/0x140762760.json', 'captures/model-inventory-20261023/functions/0x140761d10.json', 'captures/model-inventory-20261023/functions/0x140711ff0.json']}

- LuaValueWrapper：borrowed nullable target

## LuaValueWrapper

native48B owner of a Lua registry reference；{'allocation_bytes': 48}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | RefCountedNativeObject | OBJECT refcount at8 | captures/model-inventory-20261023/functions/0x140b839d0.json |
| state | 0x10 | lua_State* or NULL | borrowed; B856B0 closes Lua then immediately invalidates remaining wrapper states | captures/model-inventory-20261023/functions/0x140b856b0.json; captures/model-inventory-20261023/functions/0x140761d80.json |
| registry_reference | 0x18 | int64 storing sign-extended int32 registry ID | owns Lua registry reference while state is valid | captures/model-inventory-20261023/functions/0x140b839d0.json; captures/model-inventory-20261023/functions/0x140762760.json |
| kind | 0x20 | int32 enum {function:0,thread:1,lightuserdata:3} | inline; not Lua type IDs | captures/model-inventory-20261023/functions/0x140b839d0.json |
| master_link | 0x28 | LuaValueWeakLink* | owns one reference | captures/model-inventory-20261023/functions/0x140762960.json |

**生命周期：** {'construct': 'B839D0 allocates48B,table141597490,refs0;762960 registers link;result OBJECT increments refs', 'retain': 'OBJECT copy increments refs+8; registry owns link but no wrapper reference', 'release': '762760 clears link.target before releasing nonnegative Lua registry ID if state nonNULL; releases master link then object', 'invalidation': 'B856B0 closes Lua before761D80 sets surviving wrapper.stateNULL; wrappers deleted during close clear link.target first. No concurrent/reentrant safety follows from this sequence alone.', 'evidence': ['captures/model-inventory-20261023/functions/0x140762760.json', 'captures/model-inventory-20261023/functions/0x140761d80.json', 'captures/model-inventory-20261023/functions/0x140b856b0.json']}

- LuaValueWeakLink：owned master link
- LuaValueRegistry：borrowed Lua state lifetime invalidation
- RefCountedNativeObject：primary base

## MeasureMark

native owned descriptor；{'size_bytes': 24, 'script_projection': '{position:int32 measure,positionBlick:int64,numerator:int32,denominator:int32}', 'padding_ranges': ['+0C..+0F; no flag interpretation in selected builder/recompute/mutation paths']}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| measure | 0x0 | int32 zero-based measure | inline value | captures/revalidation-20261018/scalar-boundary-v1/static-v1/meterBuilder.json |
| numerator | 0x4 | int32 | inline value | captures/revalidation-20261018/scalar-boundary-v1/static-v1/meterBuilder.json |
| denominator | 0x8 | int32 | inline value | captures/revalidation-20261018/scalar-boundary-v1/static-v1/meterBuilder.json |
| alignment_padding | 0xc | 4B padding before aligned int64 position_blick; add BODY leaves uninitialized, bulk descriptor copies preserve bytes | inline value | captures/revalidation-20261018/timeaxis-crud-v1/static-v1/add_meter.json |
| position_blick | 0x10 | int64 cached integrated blick | inline value | captures/revalidation-20261018/scalar-boundary-v1/static-v1/meterBuilder.json |

**生命周期：** {'construct': 'addMeasureMark builds24B stack descriptor, initializes0/4/8 and+10=0; official insertion recomputes blick', 'retain': 'borrowed raw descriptor; result DynamicObject copies fields', 'release': 'TimeAxis70AA70 invokes70FCA0: eachowned24B descriptor is removedfrompointerarray andfreed directly via9E598C; thenA16150 frees arraybacking memory', 'invalidation': 'TimeAxis add/update/remove/recompute or destruction', 'evidence': ['captures/revalidation-20261018/scalar-boundary-v1/static-v1/meterBuilder.json', 'captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/meter_recompute.json', 'captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_update.json', 'captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_insert.json', 'captures/model-inventory-20261023/functions/0x14070fca0.json']}

- DynamicObject：script projection is an owned32B DynamicObject field-copy, not a borrowed descriptor
- Var：script projection property values have native tagged numeric representations

## MeasureMarkChangeEvent

native notification object；{'allocation_bytes': 40, 'primary_vtable': '0x14159D6C0', 'callback_entry': '0x140F50CB0; concrete eventvtable slot1'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_update.json |
| references | 0x8 | int32 initialized0 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_update.json |
| callback_link | 0x10 | RefCountedTargetLink* | owned optional link reference; initial NULL; deleting event decrements link refs+8 and deletes onlastowner | captures/model-inventory-20261023/functions/0x140722510.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| key | 0x18 | int32 measure | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_update.json |
| kind | 0x1c | int32:0 insert,1 update,2 remove | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_update.json |
| first_index | 0x20 | int32 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_update.json |
| last_index | 0x24 | int32 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_update.json |

**生命周期：** {'construct': 'native mutation builds keyed single-index event and callsD9B120', 'retain': 'D9B120 takes owned descriptor, builds NativeObjectPath, transfers event and moved path vectors toD99CE0 forrooted source', 'release': 'missing-root path invokes event virtual deleting slot0(flags1); rooted path is consumed byD99CE0 (downstream final-release leaf not included here); deletingdtor 0x140722510 releasesoptional+10 reference byatomicoldrefs1 ->pointee virtualslot0(flags1), thenfrees eventifflags&1', 'invalidation': 'borrowed during native notification', 'evidence': ['captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_update.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/model-inventory-20261023/functions/0x140722510.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：notification owns built source path until transfer/cleanup
- RefCountedTargetLink：callbackF50CB0 reads event+10 link,link+10 target,checks bothNULL theninvokes targetvirtualslot1; link ownership independentof target lifetime

## MeasureMarkSpliceAction

native undo action；{'allocation_bytes': 104, 'primary_vtable': '0x14159D718', 'replay_key': 'copied mark.position at+50; captured original array index+48 is not used byinsert/remove replay handlers'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/meter_undo_ctor.json |
| target_path | 0x8 | NativeObjectPath (56B) | owns two int32 vectors | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/meter_undo_ctor.json |
| first_perform | 0x40 | uint8 initially1 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/meter_undo_ctor.json |
| index | 0x48 | int32 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/meter_undo_ctor.json |
| is_remove | 0x4c | uint8:0 insert,1 remove | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/meter_undo_ctor.json |
| mark | 0x50 | MeasureMark inline24B | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/meter_undo_ctor.json |

**生命周期：** {'construct': '7731B0 tempo /773120 meter captures selected mark,index,remove direction before mutation', 'retain': 'host history owns accepted action', 'release': '770280 releasesownedpathvectors+20/+8 via7035C0 thenfreesactionifflags&1; mark24B isinline value', 'invalidation': 'undo76DBF0 usesremoveflag+4C:removeaction->slot7insert;insertaction->slot8remove;redo76DC10 inverts; actualhandlers resolve pathcopy andtyped TimeAxis beforemutation', 'evidence': ['captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/meter_undo_ctor.json', 'captures/model-inventory-20261023/functions/0x140770280.json', 'captures/model-inventory-20261023/functions/0x14076dbf0.json', 'captures/model-inventory-20261023/functions/0x14076dc10.json', 'captures/model-inventory-20261023/functions/0x140c168f0.json', 'captures/model-inventory-20261023/functions/0x140c16840.json']}

- NativeObjectPath：owned path at+8
- MeasureMark：inline copied mark descriptor

## MeasureMarkUpdateAction

native undo action；{'allocation_bytes': 120, 'primary_vtable': '0x14159D5A8'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_insert.json |
| target_path | 0x8 | NativeObjectPath (56B) | owns two int32 vectors | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_insert.json |
| first_perform | 0x40 | uint8 initially1 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_insert.json |
| old_mark | 0x48 | MeasureMark inline24B | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_insert.json |
| new_mark | 0x60 | MeasureMark inline24B | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_insert.json |

**生命周期：** {'construct': 'duplicate-key add method native update core records old/new descriptors', 'retain': 'host history owns accepted action', 'release': '773240 releasesownedpathvectors+20/+8 via7035C0 thenfreesactionifflags&1; both24B marksinline', 'invalidation': 'undo usesoldmark+48,redo usesnewmark+60; eachcopies56B targetpath, consumes copy duringD9A2E0 resolve,RTTI-castsTimeAxis; tempo replacesbpm and recomputescache/notification; meter forwardsC06EF0(record0)', 'evidence': ['captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/meter_insert.json', 'captures/model-inventory-20261023/functions/0x140773240.json', 'captures/model-inventory-20261023/functions/0x140c165f0.json', 'captures/model-inventory-20261023/functions/0x140c16520.json']}

- NativeObjectPath：owned path at+8
- MeasureMark：two inline copied descriptors

## MethodClosure

native registered method closure；{'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| table | 0x0 | MethodClosureOperations* | borrowed static48B operation-table prefix | captures/model-inventory-20261023/098-closure-table-inventory.json |
| environment | 0x8 | ScriptEnvironment* | borrowed; cloning does not acquire lifetime ownership | captures/model-inventory-20261023/independent-method-closure-review.json |

**生命周期：** {'construct': 'selected16B target; all174 tables for exact275 named methods audited against full captured operation instructions and original PE', 'retain': 'both slots0/1 copy table and environment into caller-provided RDX and return RDX; source remains unchanged; no retain', 'release': 'slot4 DL==0 no-op; nonzero tailcalls host delete(RCX,16); no payload zeroing or environment release', 'invalidation': 'borrowed environment lifetime; holder-level move separately deactivates source target56', 'evidence': ['captures/model-inventory-20261023/independent-method-closure-review.json']}

- ScriptEnvironment：borrowed environment value
- MethodClosureOperations：selected operation prefix and exact named table map

## MethodClosureOperations

selected registered-method callable operation prefix；{'prefix_extent_bytes': 48, 'selected_tables': 174, 'selected_methods': 275, 'limitations': 'No whole-vtable length assertion; other callable families, including timer targets, have different copy/move allocation ABIs'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| copy | 0x0 | native function* | RCX source,RDX destination; copies16B and returns destination; no allocation | captures/model-inventory-20261023/independent-method-closure-review.json |
| move_target | 0x8 | native function* | same16B copy ABI for these targets; source clearing belongs to holder move | captures/model-inventory-20261023/independent-method-closure-review.json |
| invoke | 0x10 | native function* | per-method invoker; return-storage/CallContext ABI retained in method evidence | captures/model-inventory-20261023/098-closure-table-inventory.json |
| type_information | 0x18 | native function* | returns static type-information address in RAX | captures/model-inventory-20261023/independent-method-closure-review.json |
| destroy | 0x20 | native function* | RCX target,DL optional-delete flag; nonzero frees16B, zero no-op | captures/model-inventory-20261023/independent-method-closure-review.json |
| target_query | 0x28 | native function* | returns borrowed address RCX+8, not the stored environment value | captures/model-inventory-20261023/independent-method-closure-review.json |

**生命周期：** {'construct': 'static PE tables;174 selected48B prefixes map exact275 fully named methods', 'retain': 'static borrowed pointers', 'release': 'none', 'invalidation': 'image lifetime', 'evidence': ['captures/model-inventory-20261023/independent-method-closure-review.json']}

- MethodClosure：16B selected target payload

**范围与限制：**

- No whole-vtable length assertion; other callable families, including timer targets, have different copy/move allocation ABIs

## MixerGainFxOperation

operation；32-byte notification descriptor; vtable0x14159DB40

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | static borrowed | captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json |
| refs | 0x8 | atomic int32 | RefCountedNativeObject native ownercount; constructors initialize0 | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| retained_link | 0x10 | RefCountedTargetLink* or NULL | owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link | captures/model-inventory-20261023/functions/0x140f501e0.json; captures/model-inventory-20261023/functions/0x1407a4240.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| changed | 0x18 | uint8 | scalar; set1 for gain/pan/FX change | captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json |

**生命周期：** {'construct': 'native inline allocation/zero initialization by setter/commit', 'retain': 'D9B120 consumes; synchronous observerdispatch viaD99CE0', 'release': '70C290 releases optional refcounted link+10 then optionally frees descriptor; dispatch consumes descriptor', 'invalidation': 'after observerdispatch', 'evidence': ['captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d9b120.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d99ce0.json', 'captures/model-inventory-20261023/functions/0x14070c290.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：D9B120 constructs receiverpath
- RefCountedNativeObject：reference-counted header prefix
- RefCountedTargetLink：optional owned recipient link+10
- AsyncModelNotification：asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly

## MixerMuteSoloOperation

operation；24-byte notification descriptor; vtable0x14159DDC0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | static borrowed | captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json |
| refs | 0x8 | atomic int32 | RefCountedNativeObject native ownercount; constructors initialize0 | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| retained_link | 0x10 | RefCountedTargetLink* or NULL | owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link | captures/model-inventory-20261023/functions/0x140f501e0.json; captures/model-inventory-20261023/functions/0x1407a4240.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'native inline allocation/zero initialization by setter/commit', 'retain': 'D9B120 consumes; synchronous observerdispatch viaD99CE0', 'release': '70CC70 releases optional refcounted link+10 then optionally frees descriptor; dispatch consumes descriptor', 'invalidation': 'after observerdispatch', 'evidence': ['captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d9b120.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d99ce0.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：D9B120 constructs receiverpath
- RefCountedNativeObject：reference-counted header prefix
- RefCountedTargetLink：optional owned recipient link+10
- AsyncModelNotification：asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly

## MixerPresetOperation

operation；24-byte notification descriptor; vtable0x14159D998

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | static borrowed | captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json |
| refs | 0x8 | atomic int32 | RefCountedNativeObject native ownercount; constructors initialize0 | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| retained_link | 0x10 | RefCountedTargetLink* or NULL | owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link | captures/model-inventory-20261023/functions/0x140f501e0.json; captures/model-inventory-20261023/functions/0x1407a4240.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'native inline allocation/zero initialization by setter/commit', 'retain': 'D9B120 consumes; synchronous observerdispatch viaD99CE0', 'release': '70CC70 releases optional refcounted link+10 then optionally frees descriptor; dispatch consumes descriptor', 'invalidation': 'after observerdispatch', 'evidence': ['captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d9b120.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d99ce0.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：D9B120 constructs receiverpath
- RefCountedNativeObject：reference-counted header prefix
- RefCountedTargetLink：optional owned recipient link+10
- AsyncModelNotification：asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly

## MixerSharedControlBlock

control_block；224-byte shared controlblock; vtable1415960B8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| control | 0x0 | NativeSharedControlBlock | embedded strong/weak prefix; constructor counts1/1 | captures/model-inventory-20261023/functions/0x140b60990.json |
| payload | 0x10 | TrackMixer | embedded owned value; slot0 disposal74A060 before control deallocation | captures/model-inventory-20261023/functions/0x14074a060.json |

**生命周期：** {'construct': 'B60990 allocates224 and initializes payload/counts', 'retain': 'NativeSharedPtr pair retains strong/weak prefix', 'release': 'laststrong slot0=74A060 disposes payload; lastweak slot1=70F180 forwards slot2=74A080(deleteflag1) tofreecontrol', 'invalidation': 'payload ends with laststrong; block ends with lastweak', 'evidence': ['captures/model-inventory-20261023/functions/0x140b60990.json', 'captures/model-inventory-20261023/functions/0x14074a060.json', 'captures/model-inventory-20261023/functions/0x14074a080.json', 'captures/model-inventory-20261023/functions/0x14070f180.json']}

- NativeSharedControlBlock：prefix at+0
- TrackMixer：owns embedded payload+10

## MixerUndoAction

native_class；488-byte history action; vtable0x14159DE38

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x8 | NativeObjectPath | owned copied target path | captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json |
| first_perform | 0x40 | uint8 boolean | initial1; first perform clears without redo | captures/revalidation-20261018/mixer-setters-v1/static-v3/actionFirstPerform.json |
| new_mixer | 0x48 | TrackMixer snapshot | embedded208-byte copy | sdk/backend/live/sv_layout.h:1361 |
| old_mixer | 0x118 | TrackMixer snapshot | embedded208-byte copy | sdk/backend/live/sv_layout.h:1361 |

**生命周期：** {'construct': 'Mixer commit C11B30 builds488-byte action', 'retain': 'UndoManager owns transferred action; actionRedo C14670 resolves NativeObjectPath/D9A2E0 to typed Mixer, snapshots current, assigns action+48; actionUndo C14760 uses action+118; both commit(history0)', 'release': 'destroys old Mixer+118 and new Mixer+48 through76DC30, destroys NativeObjectPath vectors at+20 and+8 via7035C0, optionally frees action', 'invalidation': 'history clear/branch replacement', 'evidence': ['sdk/backend/live/sv_layout.h:1361', 'captures/model-inventory-20261023/functions/0x140773da0.json', 'captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json', 'captures/revalidation-20261018/mixer-setters-v1/static-v3/actionUndo.json', 'captures/revalidation-20261018/mixer-setters-v1/static-v3/actionRedo.json']}

- TrackMixer：retains old/new copied state; target identity not reconstructed

## ModelChangeEvent

native24B generic model-change descriptor；{'allocation_bytes': 24, 'scope': 'Common24B prefix only. Concrete mutation operation records carry their own payload and producer evidence; F50CB0 forwards the complete event to recipient virtualslot1.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | table141598EF0: deleting dtor70CC70,callbackF50CB0 | static | captures/model-inventory-20261023/036-runtime-ownership.json |
| reference_count | 0x8 | int32 inherited refcount | native header | captures/model-inventory-20261023/functions/0x14070cc70.json |
| callback_link | 0x10 | RefCountedTargetLink* or NULL | owned optional link reference | captures/model-inventory-20261023/functions/0x14070cc70.json |

**生命周期：** {'construct': 'selected mutation paths construct generic24B descriptor', 'retain': 'ownership transferred to native notification dispatcher', 'release': '70CC70 releases optional link then frees descriptor when flags1', 'invalidation': 'descriptor consumed by dispatch; it is not a retained model handle', 'evidence': ['captures/model-inventory-20261023/functions/0x14070cc70.json']}

- RefCountedTargetLink：optional callback recipient link
- AsyncModelNotification：optional asynchronous envelope around owned descriptor transfer
- NotificationMessageQueue：asynchronous queued delivery

**范围与限制：**

- Common24B prefix only. Concrete mutation operation records carry their own payload and producer evidence; F50CB0 forwards the complete event to recipient virtualslot1.

## ModelChildCollection

native_locked_owning_child_collection；Group note collection+58 and pitch-control collection+180; same774A60 constructor/76DF00 destructor, offsets through114

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| native_lock | 0x00 | native critical-section lock (layout/span not invented) | embedded_OS_resource | captures/revalidation-20261020/group-clone/static-v1/childContainerDestroy.json |
| children | 0x30 | polymorphic child** | owned_children_array | captures/revalidation-20261020/group-clone/static-v1/childContainerClear.json |
| capacity | 0x38 | int32 | value | sdk/backend/live/sv_layout.h:1453 |
| count | 0x3C | int32 | value | captures/revalidation-20261020/group-clone/static-v1/childContainerClear.json |
| interval_cache | 0x100 | ModelChildIntervalCache* | owned_polymorphic_object | captures/revalidation-20261020/group-clone/static-v1/childContainerDestroy.json |
| interval_records | 0x108 | ModelChildInterval*;16-byte entries | owned_array | captures/model-inventory-20261023/functions/0x140c09e90.json |
| interval_capacity | 0x110 | int32 | value | captures/model-inventory-20261023/functions/0x140c09e90.json |
| interval_count | 0x114 | int32 | value | captures/revalidation-20261020/group-clone/static-v1/childContainerDestroy.json |
| exclusion_state | 0x48 | ModelChildCollectionLock;184B embeddedstate | embedded_value | captures/model-inventory-20261023/functions/0x1407477c0.json |

**生命周期：** {'construct': '774A60 initializescriticalsection0,ownedchildrenJUCEarray30,embedded synchronizationstate48,constructsowned32B intervalcache100 throughBEB380,zerosparallel16Bintervalarray108.', 'retain': 'Owns each attached child; cloning individually allocates model copies and rebinds providers', 'release': '76DF00 resetsinterval_count/freesinterval_array,virtual-deletes owned cache100,768DB0 deletes children backwards via virtualslot0(flags1),zeroscount/freeschildren30,destroys critical section', 'invalidation': 'Owner destruction or clear/delete invalidates child pointers; no raw-pointer retain occurs in collectionAt helper', 'evidence': ['captures/revalidation-20261020/group-clone/static-v1/childContainerDestroy.json']}

- NoteGroup：same embedded owning collection implementation atGroup58 and180
- Note：collection58 holds complete raw Note pointers
- PitchControl：collection180 holds complete control pointers; binding NestedObject adjustment+8 is separate
- ModelChildInterval：parallel cached16-byte interval values rebuilt by Group clone
- ModelChildIntervalCache：ownedpointer100constructedBEB380
- ModelChildCollectionLock：embeddedat48; spansendFFbeforecachepointer100

**范围与限制：**

- Unconsumedgap40..47 andnativecriticalsection/embeddedwaitstateinternalfields; allconsumedchild/cache/interval/lockprefix fields andallocationownership aretraced.
- Embedded wait/reset primitives are delegated to NativeWaitableEvent; its internal STL is not duplicated here.

## ModelChildCollectionLock

native_embedded_exclusion_state；184B collection48..FF;7477C0 receivespointertoembeddedstate

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| spin | 0x00 | int32 atomiccompareexchange0/1 | synchronization_value | captures/model-inventory-20261023/functions/0x1407477c0.json |
| wait_state | 0x08 | NativeWaitableEvent;168B | embedded_synchronization_storage | captures/model-inventory-20261023/functions/0x140774a60.json; captures/model-inventory-20261023/functions/0x140f3ae70.json |
| active_count | 0xB0 | int32;7477C0 incrementsafterbothcounterszero,scopeexitdecrements | synchronization_value | captures/model-inventory-20261023/functions/0x1407477c0.json |
| other_count | 0xB4 | int32; acquisitionwaitsuntilactive_count+other_count==0 | synchronization_value | captures/model-inventory-20261023/functions/0x1407477c0.json |

**生命周期：** {'construct': '774A60 initializesinline spin/waitstate/counters; no separateheapallocation inobservedconstructor', 'retain': '7477C0 returnsborrowedstatepointerinscopeguard; no heapretain', 'release': 'Inline storage; collection76DF00 hasnoindependentpointee/bufferreleaseforthis184Bstate', 'invalidation': 'Owningcollectionlifetime; lockscopeexitdecrementscounter/signalswaitstate', 'evidence': ['captures/model-inventory-20261023/functions/0x1407477c0.json']}

- NativeWaitableEvent：eventat8 exactlymatchesmanual_reset0/mutex8/condition58/triggeredA0 initialization andsameF3AE70signalconsumer; no duplicatedeventfields

**范围与限制：**

- Wait/reset/STLprimitiveinternals centralizedinsharedNativeWaitableEvent model; unconsumedpadding4..7.

## ModelChildInterval

native_array_record；16-byte parallel note-interval cache record

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| onset | 0x00 | int64 blick | value | captures/model-inventory-20261023/functions/0x140c09e90.json |
| end | 0x08 | int64 max(onset,effective end) | value | captures/model-inventory-20261023/functions/0x140c09e90.json |

**生命周期：** {'construct': 'Group copyC09E90 obtains virtual Note+38 onset/end and appends16B pair', 'retain': 'Value-copy only', 'release': 'Collection destructor frees array108', 'invalidation': 'Array replacement or collection destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140c09e90.json']}

- ModelChildCollection：owned contiguous cache records atcollection108

## ModelChildIntervalCache

native_owned_polymorphic_cache；BEB380 allocates32B wrapper withprimarytable14159CD20 andone80B zero-initialized allocation; RTTI TD1418E2718 .?AVWIMfK7PTHYQaPXsh2fCfIHGG2Isey@@, COL141616690(signature1,offset0,self1616690) verified in original PE

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x00 | native function table14159CD20* | static_borrowed | captures/model-inventory-20261023/functions/0x140beb380.json |
| sentinel | 0x08 | 80B native sentinel/node* | owned_allocation | captures/model-inventory-20261023/functions/0x140beb380.json |
| root | 0x10 | 80B native node*; initially aliases sentinel8 | owned_tree_root_unless_sentinel | captures/model-inventory-20261023/functions/0x14076ca60.json |
| record_count | 0x18 | uint64 accepted24B record count | value | captures/model-inventory-20261023/functions/0x14076c800.json; captures/model-inventory-20261023/functions/0x140beb2f0.json |

**生命周期：** {'construct': 'BEB380 allocateswrapper32Bandstructure80B; assignsoutputuniqueowner', 'retain': 'No retain observed; collectionownsrawpointer', 'release': '76CA60 ifroot10 nonNULL and!=sentinel8, destroys rootchildren10/18 via76CFF0, destroys rootpayload38 via70F4D0, freesroot; then destroys sentinelpayload38 and freessentinel; flags&1 freeswrapper.', 'invalidation': 'BEB2F0 clear recursively destroys non-sentinel root graph, restores root=sentinel and resets wrapper18=0; collection774ED0 calls this after child/interval buffers are cleared.', 'evidence': ['captures/model-inventory-20261023/functions/0x140beb380.json', 'captures/revalidation-20261020/group-clone/static-v1/childContainerDestroy.json', 'captures/model-inventory-20261023/functions/0x14076ca60.json', 'captures/model-inventory-20261023/functions/0x14076cff0.json', 'captures/model-inventory-20261023/functions/0x14070f4d0.json']}

- ModelChildCollection：collection+100 owns wrapper; constructedBEB380,destroyedbyvirtualslot0(flags1)in76DF00
- ModelChildIntervalCacheNode：owns sentinel/root andrecursivechildgraph
- ModelChildIntervalCacheQueryResult：queryreturnsindependentowned24Brecordvector

## ModelChildIntervalCacheNode

native_owned_tree_node；80-byte node/sentinel allocation fromBEB380; recursive76CFF0; no polymorphic vtable proved

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| child10 | 0x10 | ModelChildIntervalCacheNode*; sentinel-terminated | owned_child_unless_sentinel | captures/model-inventory-20261023/functions/0x14076cff0.json |
| child18 | 0x18 | ModelChildIntervalCacheNode*; sentinel-terminated | owned_child_unless_sentinel | captures/model-inventory-20261023/functions/0x14076cff0.json |
| records_begin | 0x38 | ModelChildIntervalCacheRecord*;24B stride | owned_vector_buffer | captures/model-inventory-20261023/functions/0x14070f4d0.json |
| records_end | 0x40 | one-past-used record* | nonowning_vector_bound | captures/model-inventory-20261023/functions/0x14070f4d0.json |
| records_capacity_end | 0x48 | one-past-allocation record* | nonowning_vector_bound | captures/model-inventory-20261023/functions/0x14070f4d0.json |
| color | 0x00 | uint8 balancing metadata; initialized0 | value | captures/model-inventory-20261023/functions/0x14076c800.json |
| parent | 0x08 | ModelChildIntervalCacheNode*; sentinel forroot | borrowed_parent_link | captures/model-inventory-20261023/functions/0x14076c800.json |
| maximum_record_end | 0x20 | int64; maximumend among same-start node records | value | captures/model-inventory-20261023/functions/0x14076c800.json |
| subtree_minimum_begin | 0x28 | int64 minimum recordbegin in subtree | value | captures/model-inventory-20261023/functions/0x14076cdc0.json; captures/model-inventory-20261023/functions/0x14076cd20.json |
| subtree_maximum_end | 0x30 | int64 maximum recordend in subtree | value | captures/model-inventory-20261023/functions/0x14076cdc0.json; captures/model-inventory-20261023/functions/0x14076cd20.json |

**生命周期：** {'construct': '76C800 emptytreeallocates80B root,color0,parent/children=sentinel,bounds20/28/30 initializedfromrecord,emptyvector38 then76D510 insertsfirst24Brecord; storesroot andrecordcount1. 76CDC0 allocates80B redchild(color1),parent/childreninitialsentinel,initializesboundsandownedrecordvector,linksleft/right,parent,propagatesminimum/maximumaugmentation,thenrecolors/rotatestobalance; rootblack(color0).', 'retain': 'Exclusive tree ownership; no node refcount observed; rotations76D2E0/76D3A0 moveexistingnodes,parent/childlinks andcolorwithoutallocation orownerduplication; updatewrapperrootwhentheoldparentissentinel', 'release': '76CFF0 recursively freeschild10/18,70F4D0 freesPODvector38then9E598C freesnode; sentinel freedseparately by76CA60; vectorreplacement76D680 freesoldbuffer(normalorvalidatedalignedbackpointer),theninstallsbegin/end/capacity for24Brecords', 'invalidation': 'Cache destruction or untraced mutation path', 'evidence': ['captures/model-inventory-20261023/functions/0x14076cff0.json']}

- ModelChildIntervalCache：wrapper8 owns sentinel; wrapper10 ownsroot unlessidenticaltosentinel; recursivechildren terminateatsentinel
- ModelChildIntervalCacheRecord：owns24B POD record vector38

**范围与限制：**

- Bytes1..7 padding unconsumed; no field meaning inferred.

## ModelChildIntervalCacheQueryResult

native_owned_interval_result_vector；24B MSVC vectorheader returnedin callerstorage by76BE80

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| begin | 0x00 | ModelChildIntervalCacheRecord* | owned_vector_buffer | captures/model-inventory-20261023/functions/0x14076be80.json |
| end | 0x08 | one-past-used24Brecord* | nonowning_vector_bound | captures/model-inventory-20261023/functions/0x14076be80.json |
| capacity_end | 0x10 | one-past-allocated24Brecord* | nonowning_vector_bound | captures/model-inventory-20261023/functions/0x14076be80.json |

**生命周期：** {'construct': '76BE80 zeroinitializesheader,reservesuint64-truncated(double(record_count)*0.25)through76CB00,traverses76D120,thenreallocatesshrink-to-fit orfreesemptybuffer', 'retain': 'IndependentPODrecordcopies; no node/String/pointeeretain', 'release': 'BEB1C0 freesownedbufferafterduplicateordinalscan; buffers>=4096B validate/freealignedbackpointer', 'invalidation': 'Callertemporarydestruction', 'evidence': ['captures/model-inventory-20261023/functions/0x14076be80.json']}

- ModelChildIntervalCacheRecord：76D120 copiescontained24Brecords independently; returnedbufferdoesnotborrownodevector

## ModelChildIntervalCacheRecord

native_interval_multiset_value；24B value fromBEB1C0; normalized interval plus duplicate ordinal

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| begin | 0x00 | int64; minimum of input16B interval endpoints | value | captures/model-inventory-20261023/functions/0x140beb1c0.json |
| end | 0x08 | int64; maximum of input16B interval endpoints | value | captures/model-inventory-20261023/functions/0x140beb1c0.json |
| duplicate_ordinal | 0x10 | uint64;1+maximumordinal among records with exactly matching endpoints | value | captures/model-inventory-20261023/functions/0x140beb1c0.json |

**生命周期：** {'construct': 'BEB1C0 queries76BE80, chooses duplicate ordinal, and inserts through76C800', 'retain': 'POD value copy, no independent retain', 'release': '70F4D0 frees24B-stride buffer without per-value release', 'invalidation': 'Cache clear/mutation/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140beb1c0.json']}

- ModelChildInterval：BEB1C0 normalizes16B interval into this24B cache value
- ModelChildIntervalCacheNode：owned inline in node38 vector; no record destructor

## ModelCollectionOperation

operation；40-byte collection notification; library vt14159CF88, Track refs vt14159DE08

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | static borrowed | captures/model-inventory-20261023/functions/0x140bf0200.json |
| refs | 0x8 | atomic int32 | RefCountedNativeObject native ownercount; constructors initialize0 | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| retained_link | 0x10 | RefCountedTargetLink* or NULL | owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link | captures/model-inventory-20261023/functions/0x140f501e0.json; captures/model-inventory-20261023/functions/0x1407a4240.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| index | 0x18 | int32 | scalar | captures/model-inventory-20261023/functions/0x140bf0200.json |
| removal | 0x1c | uint8 boolean | scalar | captures/model-inventory-20261023/functions/0x140bef590.json |
| removed_object | 0x20 | NestedObject* or NULL | removal core deletes after dispatch; consumer ownership unresolved | captures/model-inventory-20261023/functions/0x140bef590.json |

**生命周期：** {'construct': 'inlined native allocation40', 'retain': 'D9B120 consumes descriptor. Invalid NativeObjectPath deletes immediately; valid synchronous flag0 passes toD99CE0, which dispatches three observer lists then deletes', 'release': 'virtual destructor 140722510 decrements retained_link if nonNULL then optionally frees descriptor', 'invalidation': 'synchronous consumed descriptor deleted after observer rounds; caller must not reuse', 'evidence': ['captures/model-inventory-20261023/functions/0x140bf0200.json', 'captures/model-inventory-20261023/functions/0x140bef590.json', 'captures/model-inventory-20261023/functions/0x140c11f40.json', 'captures/model-inventory-20261023/functions/0x140722510.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d9b120.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d99ce0.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- Project：library mutation dispatches D9B120 with history0
- Track：reference mutation dispatches D9B120 with history0
- RefCountedNativeObject：reference-counted header prefix
- RefCountedTargetLink：optional owned recipient link+10
- AsyncModelNotification：asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly

## ModelHandle

native48B model binding handle；{'allocation_bytes': 48}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | table141597128 (one deleting-destructor slot) | static | captures/model-inventory-20261023/functions/0x14075f4d0.json |
| refs | 0x8 | atomic int32 | native OBJECT owner count | captures/model-inventory-20261023/functions/0x140bce860.json |
| cell | 0x10 | NativeSharedPtr<NativeModelCell> | strong cell owner | captures/model-inventory-20261023/functions/0x14075f4d0.json |
| lifetime_guard | 0x20 | NativeWeakPtr<NativeModelCell> | weak owner of second cell; pointer itself not dereferenced to resolve model | captures/model-inventory-20261023/functions/0x14075f380.json |

**生命周期：** {'construct': 'BCE860 allocates48B and invokes75F380, inserts OBJECT handle as __ptr__ property', 'retain': 'wrapper properties own OBJECT refs; handle owns strong cell pair and weak marker pair', 'release': '75F4D0 conditionally deletes raw managed model when marker strong==1 and cell strong==2, then releases weak marker and strong cell', 'invalidation': 'BC2FA0 checks marker control strong+8!=0 before dereferencing cell; wrapper survival is not raw-model survival', 'evidence': ['captures/model-inventory-20261023/functions/0x14075f4d0.json', 'captures/model-inventory-20261023/functions/0x140bc2fa0.json']}

- NativeSharedPtr：cell owner at10
- NativeWeakPtr：lifetime guard at20
- NestedObject：conditional managed-target deletion

## ModelWrapper

native DynamicObject exposing a model and its methods；{'registration_dispatch': [{'model': 'Note', 'rtti_name': 'f3eu', 'register': '0x140bc0060', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc0060.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'Automation', 'rtti_name': 'WfZGMjEDrg', 'register': '0x140bb9b90', 'evidence': ['captures/model-inventory-20261023/functions/0x140bb9b90.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'PitchControlPoint', 'rtti_name': 'cN6gwsOzz6nVfjgcz', 'register': '0x140bb6df0', 'evidence': ['captures/model-inventory-20261023/functions/0x140bb6df0.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'PitchControlCurve', 'rtti_name': 'RzICkrndyOGeRz6pQ', 'register': '0x140bb5940', 'evidence': ['captures/model-inventory-20261023/functions/0x140bb5940.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'RetakeList', 'rtti_name': 'm0wnnzNjbr', 'register': '0x140bb3bd0', 'evidence': ['captures/model-inventory-20261023/functions/0x140bb3bd0.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'NoteGroup', 'rtti_name': 'fGcHbSR5e', 'register': '0x140bb2b40', 'evidence': ['captures/model-inventory-20261023/functions/0x140bb2b40.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'NoteGroupReference', 'rtti_name': 'S5f2B0vcAhFbdbOYPg', 'register': '0x140baf4c0', 'evidence': ['captures/model-inventory-20261023/functions/0x140baf4c0.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'Track', 'rtti_name': 'owjtM', 'register': '0x140baa920', 'evidence': ['captures/model-inventory-20261023/functions/0x140baa920.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'TrackMixer', 'rtti_name': 'MMA46GeUC9', 'register': '0x140ba7dd0', 'evidence': ['captures/model-inventory-20261023/functions/0x140ba7dd0.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'TimeAxis', 'rtti_name': 'BwkHAmTg', 'register': '0x140ba3c50', 'evidence': ['captures/model-inventory-20261023/functions/0x140ba3c50.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'Project', 'rtti_name': 'PH1P4Ui', 'register': '0x140ba1590', 'evidence': ['captures/model-inventory-20261023/functions/0x140ba1590.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}, {'model': 'PlaybackControl', 'rtti_name': 'mpMrtjD49ThVl', 'register': '0x140b956f0', 'evidence': ['captures/model-inventory-20261023/functions/0x140b956f0.json', 'captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json']}], 'fallback': 'DnVgjKMbevs7 branch BC2C90(env,wrapper,1) registersgetParent/isMemoryManaged/getIndexInParent; adds ScriptData methods viaBC22C0 only if RTTI tQmD oryuUM matches. VoiceInfo creates VoiceParameters XbzneYMWZ deriving onlyDnV/r7, so receives genericNestedObject methods, no separate VoiceInfo binding class.', 'fallback_evidence': ['captures/model-inventory-20261023/functions/0x140bc2c90.json', 'captures/model-inventory-20261023/functions/0x140bc22c0.json', 'captures/model-inventory-20261023/notes-rtti-original-pe.json'], 'factory_policy': 'NULL raw input creates NativeDeletedModelError; unmatched concrete type creates NativeScriptError and deletes partial wrapper; successful wrapper owns handle and methods. UI RTTI branches are excluded from the275-method extension scope.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| __ptr__ | 结构化值键／未定偏移 | OBJECT Var<ModelHandle> | owned named dictionary property | captures/model-inventory-20261023/functions/0x140bce860.json |
| methods | 结构化值键／未定偏移 | METHOD Vars<NativeCallableHolder> | owned property values; callable targets borrow env | captures/model-inventory-20261023/functions/0x140bce860.json |

**生命周期：** {'construct': 'BCE860 allocates32B DynamicObject, creates handle, registers class-specific methods via RTTI', 'retain': 'outer OBJECT and owned property values', 'release': 'last outer owner releases methods and handle; managed raw deletion follows handle policy', 'invalidation': 'model removal can invalidate raw target before wrapper release; result type must be resolved from actual binding class', 'evidence': ['captures/model-inventory-20261023/functions/0x140bce860.json', 'captures/model-inventory-20261023/functions/0x14075f4d0.json']}

- DynamicObject：physical representation
- ModelHandle：owned __ptr__ property
- NativeCallableHolder：owned registered methods

## NativeArityError

native32B argument-count error；{'size_bytes': 32}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeScriptError | inline owned method/message | captures/model-inventory-20261023/functions/0x140bcb9e0.json |
| expected | 0x18 | int32 argument count | inline | captures/model-inventory-20261023/functions/0x140bcb9e0.json |
| actual | 0x1c | int32 argument count | inline | captures/model-inventory-20261023/functions/0x140bcb9e0.json |

**生命周期：** {'construct': 'BCB9E0 formats expected/actual message and installs table141599170', 'retain': 'base Strings own independent references', 'release': '763690 destroys base then optionally frees allocation', 'invalidation': 'invoker local cleanup after error conversion', 'evidence': ['captures/model-inventory-20261023/functions/0x140763690.json']}

- NativeScriptError：base24B

## NativeAsyncUpdateMessage

message；32-byte refcounted async message; vt1415C78A0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | RefCountedNativeObject | native strong ref prefix, initialrefs1 after state assignment | captures/model-inventory-20261023/functions/0x140f50c10.json |
| target | 0x10 | NativeAsyncUpdateState* | borrowed state pointer; callback accesses only if pending CAS1->0 succeeds | captures/model-inventory-20261023/functions/0x140810ee0.json |
| pending | 0x18 | atomic int32 | initial0; trigger CAS0->1, failed queuepost resets0, callback CAS1->0, state disposal resets0 | captures/model-inventory-20261023/functions/0x140e77380.json |

**生命周期：** {'construct': 'F50C10 allocates32, initializes vtable/refs/target/pending', 'retain': 'state and successful queue post independently retain native refs+8', 'release': '810F00 scalar deleting destructor frees allocation whenflags1; callback only consumes pending and invokes target, does not own target', 'invalidation': 'last message ref; target lifetime canceled separately by pending0', 'evidence': ['captures/model-inventory-20261023/functions/0x140f50c10.json', 'captures/model-inventory-20261023/functions/0x140e77380.json', 'captures/model-inventory-20261023/functions/0x140f50920.json', 'captures/model-inventory-20261023/functions/0x140810ee0.json', 'captures/model-inventory-20261023/functions/0x140810f00.json']}

- RefCountedNativeObject：reference-counted base
- NativeAsyncUpdateState：borrowed target; callback invokes targetvirtualslot1
- NotificationMessageQueue：F50920 posts/retains same message

## NativeAsyncUpdateState

embedded_value；16-byte async-update callback state; ctorF50C10; basevt1415C7648

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | callback/deleting-destructor table* | derived owner supplies slot1 callback | captures/model-inventory-20261023/functions/0x140f50c10.json |
| message | 0x8 | NativeAsyncUpdateMessage* | owns native reference; queue may independently retain message | captures/model-inventory-20261023/functions/0x140f50c10.json |

**生命周期：** {'construct': 'F50C10 allocates32B message, stores state backpointer, retains native refs+8', 'retain': 'state owns1 native ref;F50920 queue post adds independent message ref', 'release': '8104F0/streaminlinedcleanup atomically cancel pending flag before releasing owned message ref; lastref destroys/freesmessage', 'invalidation': 'containing object disposal cancels queued callback; target pointer is not cleared', 'evidence': ['captures/model-inventory-20261023/functions/0x140f50c10.json', 'captures/model-inventory-20261023/functions/0x1408104f0.json', 'captures/model-inventory-20261023/functions/0x140810ee0.json']}

- NativeAsyncUpdateMessage：owns message; message borrows state pointer

## NativeAudioBackendReadView

native_class；{'minimum_access_bytes': 544, 'applicability': 'borrowed dynamicbackend ABI read byB463C0; concrete allocation/derived fields notasserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native backend table* | slot4 fills caller-owned368B result | captures/model-inventory-20261023/functions/0x140b463c0.json |
| wait_interval | 0x58 | int32 milliseconds | used as eventwait timeout | captures/model-inventory-20261023/functions/0x140b463c0.json |
| lock | 0x60 | NativeCriticalSection | guards blockread-state lookup/counters | captures/model-inventory-20261023/functions/0x140b463c0.json |
| read_ready | 0xc0 | NativeWaitableEvent | wait/signal event usedwhile pendingblock flagtrue | captures/model-inventory-20261023/functions/0x140b463c0.json |
| readers_changed | 0x168 | NativeWaitableEvent | signalled when selectedblock active-readers reaches0 | captures/model-inventory-20261023/functions/0x140b463c0.json |
| blocks | 0x210 | JuceArrayHeader<NativeAudioBlockReadState*> | availabilitystate owns8B records/backing;thisviewborrowsrecordpointers underlock96;D93D40 allocates,D93F20/79E800 rawdelete | captures/model-inventory-20261023/functions/0x140b463c0.json |

**生命周期：** {'construct': 'Externally selected dynamic implementation; allocation notclaimed', 'retain': 'NativeAudioSelectedResult strongpair holds actualbackend lifetime;thisview isborrowed', 'release': 'Actualbackend release follows its sharedcontrol virtualcontract; no selected field owner transfer', 'invalidation': 'Actualbackend laststrongrelease', 'evidence': ['captures/model-inventory-20261023/functions/0x140b463c0.json']}

- NativeWaitableEvent：selected synchronization values192/360
- NativeAudioBlockReadState：borrows indexed statepointer
- NativeAudioRenderedResult：virtualslot4 fills preallocatedresult
- NativeBackendAvailabilityState：selectedstateatbackend+88;existingflatreaderfieldprojections retained

**范围与限制：**

- This is the selected borrowed access contract, not a complete concrete backend class or owner reconstruction. No dormant backend production branch expanded.

## NativeAudioBackendReservation

owned_cleanup_access_view；{'minimum_access_bytes': 72, 'applicability': 'ownedrequest296 cleanup/registrationcontract; whole allocation notasserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| backend | 0x0 | NativeSharedPtr | retainsbackend;control8 releasedlast | captures/model-inventory-20261023/functions/0x140b4a7e0.json |
| registered | 0x10 | uint8 boolean | when1 andfinished17false,cleanup clearsbackend slotunder spin560 andsignalsstate568 | captures/model-inventory-20261023/functions/0x140b4a7e0.json |
| finished | 0x11 | uint8 boolean | skipsbackend registrationclear whentrue | captures/model-inventory-20261023/functions/0x140b4a7e0.json |
| index | 0x14 | uint32 | backend slotindex passedto744C60 | captures/model-inventory-20261023/functions/0x140b4a7e0.json |
| buffer | 0x30 | NativeAudioBufferStorageOwner* | ownsbufferstorageandouterallocation | captures/model-inventory-20261023/functions/0x140b4a7e0.json |
| rendered | 0x38 | NativeAudioRenderedResult* | ownsresult;B4AEA0 nestedcleanup thenfreeouter | captures/model-inventory-20261023/functions/0x140b4a7e0.json |
| text | 0x40 | JuceString | ownedString;decrement/refree duringcleanup | captures/model-inventory-20261023/functions/0x140b4a7e0.json |

**生命周期：** {'construct': 'Populatedexternalbackendreservation assignedrequest296;selectedrequestctorNULL', 'retain': 'holdsstrongbackend;borrowedregistration slot iscleared beforechildresource release', 'release': 'B4A7E0 clearsregistrations asflagspermit,releasesString64,result56,buffer48,thenbackendcontrol8;request7480B0 freesouterreservation', 'invalidation': 'requestreplacement/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b4a7e0.json', 'captures/model-inventory-20261023/functions/0x1407480b0.json']}

- NativeAudioBufferStorageOwner：owns48
- NativeAudioRenderedResult：owns56
- NativeCachedAudioBackendView：retainedbackend supplies registrationfields544/560/568; concretefamily notasserted forallreservations

## NativeAudioBlockReadState

native_class；{'size_bytes': 8, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140d93d40.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| active_readers | 0x0 | int32 | increment/decrement underbackend.lock96; zero signalsbackend events | captures/model-inventory-20261023/functions/0x140b463c0.json |
| pending | 0x4 | uint8 boolean | reader waitswhile nonzero | captures/model-inventory-20261023/functions/0x140b463c0.json |

**生命周期：** {'construct': 'D93D40 operator_new8 andzeroQWORD;availabilitystate ownsrecord', 'retain': 'borrowed underbackendlock', 'release': '79E800/D93F20 rawfreerecord;no nestedowners', 'invalidation': 'backend managedlifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140b463c0.json', 'captures/model-inventory-20261023/functions/0x140d93d40.json', 'captures/model-inventory-20261023/functions/0x140d93f20.json', 'captures/model-inventory-20261023/functions/0x14079e800.json']}


**范围与限制：**

- Bytes5..7 zeroedbywholeQWORDinit butnotconsumed aslogicalmembers;no paddingsemanticsasserted.

## NativeAudioBufferStorageOwner

owned_cleanup_access_view；{'minimum_access_bytes': 32, 'applicability': 'selectedownedbuffer cleanupview; no fullallocation orAudioSampleBuffer296 alias asserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| storage | 0x18 | void* | ownsbufferbacking;B4A7E0 freesstorage thenouterallocation | captures/model-inventory-20261023/functions/0x140b4a7e0.json |

**生命周期：** {'construct': 'Externallypopulated reservation48;selectedctor initializesNULL', 'retain': 'ownedbyreservation48', 'release': 'B4A7E0 freesstorage24 thenouterpointer', 'invalidation': 'reservationdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b4a7e0.json']}


## NativeAudioDeferredCallback

native_class；{'size_bytes': 96, 'vtable': '0x1415958D8', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x1407428a0.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native callable operations* | copy743820 alloc96B;move709A90 returnsNULL;invoke743770;type743760;destroy743720 | captures/model-inventory-20261023/functions/0x140743820.json |
| owner_pair_address | 0x8 | NativeSharedPtr* | borrowed storedaddress of reference-owned16B pair; copiedwithoutdereference inselected operations | captures/model-inventory-20261023/functions/0x1407428a0.json |
| lifetime | 0x10 | NativeWeakPtr<bool> | ownsweakreference toNativeSharedBooleanControl payload;invokeCAS-promotes thenreleasesstrong | captures/model-inventory-20261023/functions/0x140743770.json |
| callback | 0x20 | NativeCallableHolder | owns64B copiedcallback;target88;copytarget throughslot0, destroythroughslot4 | captures/model-inventory-20261023/functions/0x140742af0.json |

**生命周期：** {'construct': '7428A0 alwaysreturnsnewsharedboolean(false) pair; onlyif727B10 dispatcher exists allocates96B/clonescallback/schedulesB44A90; alwaysdestroys incomingcallbackholdertarget before return', 'retain': '743770 CAS-promotesweak; ifpayloadnonNULL invokes nestedtarget.slot2 thennormalreturn storesbool1;743820 copy retainsweak anduses target-defined clone(slot0) forcallback', 'release': '743720->742AF0 destroyscallbacktarget first,releasesweakcontrol,optionallyfrees96B', 'invalidation': 'publishercallbackretirement orownerstronggateinvalidated', 'evidence': ['captures/model-inventory-20261023/functions/0x1407428a0.json', 'captures/model-inventory-20261023/functions/0x140743820.json', 'captures/model-inventory-20261023/functions/0x140709a90.json', 'captures/model-inventory-20261023/functions/0x140743770.json', 'captures/model-inventory-20261023/functions/0x140743760.json', 'captures/model-inventory-20261023/functions/0x140743720.json', 'captures/model-inventory-20261023/functions/0x140742af0.json']}

- NativeSharedBooleanControl：weaklifetime16 ownsweakcount only
- NativeCallableHolder：owns64B member32
- NativePublisherDispatcher：B44A90 receivesownedheapcallback via64B holder andschedules native delay

**范围与限制：**

- No dispatcher means returnedfalse booleanpair butno96Bcallback allocation/execution; no boundedexecution orcallback exception guarantee. Bool1store occurs onlyafter nestedcallback normalreturn.

## NativeAudioDeferredReleaseEnvelope

native_owned_record；{'allocation_bytes': 24, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140747bf0.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| shared_owner | 0x0 | NativeSharedPtr<NativeAudioReleaseOwnerReadView> | owned strong pair copied/retained from request704/712 through caller local; opaque concrete pointee, not established as NativeAudioReferenceCallbackState | captures/model-inventory-20261023/functions/0x140b5c7d0.json; captures/model-inventory-20261023/functions/0x140747bf0.json; captures/model-inventory-20261023/functions/0x140748580.json |
| result | 0x10 | NativeAudioOwnedResultInterface* or NULL | exclusive virtual-delete owner; moved from request720 via local slot; cleanup invokes slot0(flags1) | captures/model-inventory-20261023/functions/0x140b5c7d0.json; captures/model-inventory-20261023/functions/0x140747bf0.json; captures/model-inventory-20261023/functions/0x140748580.json |

**生命周期：** {'construct': '747BF0 allocates24B, moves and clears result inputslot, increments copied sharedcontrol strong8 and stores pointer/control0/8. On exit consumes local incoming shared owner; request original pair is released separately by B5C7D0.', 'retain': 'Publisher deque exclusively owns envelope allocation; shared pair owns only its actual unknown pointee; result is exclusively held until deletion.', 'release': '748580(slot_address) on nonNULL envelope first invokes result16 deleting slot0(flags1), then releases sharedcontrol8 strong/implicitweak, then frees24B envelope. Queue backing is separately disposed by748C50.', 'invalidation': 'Async queue clear or publisher teardown; no borrowed result delivery is proved.', 'evidence': ['captures/model-inventory-20261023/functions/0x140b5c7d0.json', 'captures/model-inventory-20261023/functions/0x140747bf0.json', 'captures/model-inventory-20261023/functions/0x140748c50.json', 'captures/model-inventory-20261023/functions/0x140748580.json']}

- NativeSharedPtr：owns one strong reference; cleanup strong8-- then dispose slot0 and implicitweak12--/slot1 on last owner
- NativeAudioReleaseOwnerReadView：retainsassociatedowner;onlyrequeststats readsString48,no payloadreadinthiscleanup
- NativeAudioOwnedResultInterface：owns16 untilvirtualdeleteflags1

**范围与限制：**

- Not the computed publisher32B envelope: no weak publisher pair or event8 fields are present here.
- No evidence of callback invocation by748580/747DD0; do not call this generic result delivery.

## NativeAudioDeferredReleasePublisher

native_class；{'allocation_bytes': 72, 'primary_vtable': '0x141595E30', 'registration_vtable': '0x141595F00', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140747e30.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| async_update | 0x0 | NativeAsyncUpdateState | inline16B base owns message8; selected primary callback747DD0 clears deferred owners | captures/model-inventory-20261023/functions/0x140747e30.json; captures/model-inventory-20261023/functions/0x140747dd0.json; captures/model-inventory-20261023/functions/0x140747f90.json |
| global_registration | 0x10 | NativeGlobalRegistration | inline8B secondary base; deleting thunk7498B0 adjusts receiver-16 | captures/model-inventory-20261023/functions/0x140747e30.json; captures/model-inventory-20261023/functions/0x1407498b0.json |
| deferred_owners | 0x18 | NativePublisherDequeHeader<NativeAudioDeferredReleaseEnvelope*> | owns proxy/map/16B blocks and8B envelope pointers; generic40B header reused | captures/model-inventory-20261023/functions/0x140747bf0.json; captures/model-inventory-20261023/functions/0x140748c50.json |
| spin_lock | 0x40 | atomic int32 | CAS0->1 spin/yield; queue push and async clear execute under lock | captures/model-inventory-20261023/functions/0x140747bf0.json; captures/model-inventory-20261023/functions/0x140747dd0.json |

**生命周期：** {'construct': '747E30 lazily allocates72B under global lock14191D610, guard141930042; publishes singleton14191D640. Constructs async-update base0/registration16, empty header24 with16B proxy, spin64=0. Reentry can returnNULL; no stronger caller-safety claim.', 'retain': 'Process-global owner; lookup does not retain publisher. Queue envelopes retain their own shared pair, independently of the request owner.', 'release': '747F90 conditionally clears global singleton, calls748C50(header24), frees16B proxy24, unregisters secondarybase16, cancels message.pending24 then releases owned message ref; flags&1 frees72B.7498B0 adjusts receiver-16 then calls747F90.', 'invalidation': 'Global teardown; pending cancellation is not an arbitrary concurrent target lifetime guarantee.', 'evidence': ['captures/model-inventory-20261023/functions/0x140747e30.json', 'captures/model-inventory-20261023/functions/0x140747f90.json', 'captures/model-inventory-20261023/functions/0x1407498b0.json', 'captures/model-inventory-20261023/functions/0x140747dd0.json', 'captures/model-inventory-20261023/functions/0x140748c50.json', 'captures/model-inventory-20261023/functions/0x140748580.json']}

- NativeAsyncUpdateState：base0; F50C10 creates independently refcounted message, cancellation resets pending before owner release
- NativeGlobalRegistration：secondary base16; F50E40/F50D50 registration owner contract reused
- NativePublisherDequeHeader：inline40B at24;8B pointer elements, two per16B block
- NativeAudioDeferredReleaseEnvelope：exclusive queued envelope owner; cleanup removes from back and deletes result before releasing retained shared pair
- NativeAudioRenderRequest：requestdtor transfers720 result andretains704 owner fordeferreddestruction ONLY

**范围与限制：**

- Allocation68..71 is zero-initialized by constructor bulk stores; no separate selected member role/read is established.
- Queued shared payload and polymorphic result concrete schemas are not inferred from unrelated callback/result families.
- Virtual result destructor may have its own side effects; this graph only proves invoking deleting slot0, not callback semantics.

## NativeAudioFormatInterface

borrowed_polymorphic_interface；{'minimum_access_bytes': 8, 'applicability': 'borrowed dynamic format receiver selected byEC5E10'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native format table* | selectedslot2 pathpredicate andslot10 readerfactory | captures/model-inventory-20261023/functions/0x140ec5e10.json |

**生命周期：** {'construct': 'Externalregistry supplies concreteformat', 'retain': 'borrowed duringformat selection', 'release': 'No format release in selectedconsumer; streamcleanup delegatedto selectedfactory aftertransfer', 'invalidation': 'Externalregistry lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140ec5e10.json']}

- NativeFileInputStream：factoryslot10 receives relinquishedstream andownershipflag1

## NativeAudioFormatReaderReadView

borrowed_native_layout_view；{'minimum_access_bytes': 37, 'applicability': 'dynamic codec reader selectedbase accesses; concrete class/sizeof notasserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native reader table* | selectedvirtualslot0 deletingdestructor usedbyowningwrapper | captures/model-inventory-20261023/functions/0x1407ca5a0.json |
| sample_rate | 0x8 | double | B3E630 passes totransport configuration | captures/model-inventory-20261023/functions/0x140b3e630.json |
| length | 0x18 | int64 samples | EC47E0 lengthgetter;EC4600 clips/modulos sourceposition | captures/model-inventory-20261023/functions/0x140ec47e0.json |
| channels | 0x20 | uint32 | EC58E0 determines whether reader exposes second channel | captures/model-inventory-20261023/functions/0x140ec58e0.json |
| floating_point_data | 0x24 | uint8 boolean | EC58E0 zero selects integer-to-float conversion; nonzero leaves float samples | captures/model-inventory-20261023/functions/0x140ec58e0.json |

**生命周期：** {'construct': 'Selectedformat factory returns reader', 'retain': 'wrapper ownswhen own_reader16!=0', 'release': '7CA5A0 dispatches virtualdeletingdestructor whenowned; concretecodec release staysdynamic', 'invalidation': 'Lastowningwrapper disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x1407ca5a0.json', 'captures/model-inventory-20261023/functions/0x140b3e630.json', 'captures/model-inventory-20261023/functions/0x140ec4600.json', 'captures/model-inventory-20261023/functions/0x140ec47e0.json', 'captures/model-inventory-20261023/functions/0x140ec58e0.json', 'captures/model-inventory-20261023/functions/0x140ec5090.json', 'captures/model-inventory-20261023/functions/0x140ec4fa0.json']}


**范围与限制：**

- Reader slot4 implementation is dynamically selected by file format. Selected common fields and read/deleting-destructor ABI are established; concrete codec payload sizes and internals are not asserted.

## NativeAudioJobSubscription

native_class；{'size_bytes': 24, 'applicability': 'embeddedrequest+64;constructorB65B00 writespair/counter/flag'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| state | 0x0 | NativeSharedPtr | ownsstrong shared24B NativeAudioSharedArrayState | captures/model-inventory-20261023/functions/0x140b65ea0.json |
| marker | 0x10 | atomic uint32 | ctor0;B65C70 clearsallmarkers when sharedactive_count reaches0 | captures/model-inventory-20261023/functions/0x140b65c70.json |
| active | 0x14 | uint8 boolean | B65C70 togglesandatomicallyincrements/decrements sharedactive_count | captures/model-inventory-20261023/functions/0x140b65c70.json |

**生命周期：** {'construct': 'B65B00 initializes24B;B65EA0 retainsincomingstate andregistersborrowedthis underspin4', 'retain': 'activeflag20 participates insharedactive_count0;markerclear understate.spin4', 'release': 'B65D50 deactivates ifneeded,removesborrowedaddress fromstate array8,releasesstrongcontrol', 'invalidation': 'requestdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b65b00.json', 'captures/model-inventory-20261023/functions/0x140b65ea0.json', 'captures/model-inventory-20261023/functions/0x140b65c70.json', 'captures/model-inventory-20261023/functions/0x140b65d50.json']}

- NativeAudioSharedArrayState：retainsstate;state.array8 borrows thissubscription address

## NativeAudioOwnedResultInterface

owned_polymorphic_access_contract；{'minimum_access_bytes': 8, 'applicability': 'selectedownedpolymorphic deletinginterface; implementationallocationnotasserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native deletinginterface* | slot0 flags1 deletesownedobject;payload notinspected byselectedrequestcleanup | captures/model-inventory-20261023/functions/0x1407480b0.json |

**生命周期：** {'construct': 'Externallypopulatedrequestownedpointers248/720;selectedctorNULL', 'retain': 'uniqueowner untildeferred-destructionqueuetransfer;retainedsharedowner ensuresassociatedpayload remainsaliveuntilcleanup', 'release': 'requestbase248 andunmoved720 callvirtualslot0(flags1);747BF0 consumes720 intodeferred-destructionenvelope, whosecleanupvirtualdeletes it', 'invalidation': 'owner disposal ordeferredqueueretirement;no callbackdispatch', 'evidence': ['captures/model-inventory-20261023/functions/0x1407480b0.json', 'captures/model-inventory-20261023/functions/0x140b5c7d0.json', 'captures/model-inventory-20261023/functions/0x140747bf0.json']}


## NativeAudioQueuedResultVectors

owned_cleanup_access_view；{'minimum_access_bytes': 96, 'applicability': 'ownedqueuedrecord cleanupview; no standalonesize/allocationassertion'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vectors | 0x0 | native vector<4B POD>[4];24B each | owns fourbackings at0/24/48/72,7035C0 releasesall | captures/model-inventory-20261023/functions/0x140748d50.json |

**生命周期：** {'construct': 'Selectedrequestctor queueempty;resultproducer maypopulate', 'retain': 'ownedpointee inrequest deque800', 'release': '748D50 destroysfourvectors thenfreesrecord;allmapblocks/backingalsofreed', 'invalidation': 'requestdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140748d50.json', 'captures/model-inventory-20261023/functions/0x1407035c0.json']}


## NativeAudioReadAhead

native_class；656-byte allocation initialized inline inE77510; primaryvt1415B81C0, secondary+8 vt1415B7FB0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| source | 0x18 | AudioReaderWrapper* | conditional owned source; E60CC0 virtual-deletes iff own_source+20!=0; current transport uses0 | captures/model-inventory-20261023/functions/0x140e77510.json |
| own_source | 0x20 | uint8 | ownership flag; constructor0 | captures/model-inventory-20261023/functions/0x140e77510.json |
| worker | 0x28 | native worker pointer | borrowed configuration argument | captures/model-inventory-20261023/functions/0x140e77510.json |
| buffer_frames | 0x30 | int32 | max(requested read-ahead,1024) | captures/model-inventory-20261023/functions/0x140e77510.json |
| lock160 | 0x160 | NativeCriticalSection | imported initialization; parent reserves48-byte slot; known Win32access40B, tail8 unexplained | captures/model-inventory-20261023/functions/0x140e77510.json |
| lock190 | 0x190 | NativeCriticalSection | imported initialization; parent reserves48-byte slot; known Win32access40B, tail8 unexplained | captures/model-inventory-20261023/functions/0x140e77510.json |
| channels | 0x34 | int32 | constructor2 output channels | captures/model-inventory-20261023/functions/0x140e77510.json |
| samples | 0x38 | AudioSampleBuffer | embedded296-byte buffer; channels0, frames0, allocationbytes0, planes=this+88, storageNULL, is_clear0 | captures/model-inventory-20261023/functions/0x140e77510.json |
| buffer_ready | 0x1c0 | NativeWaitableEvent | embedded168B manual-resetfalse event; constructor layout matches shared event ABI | captures/model-inventory-20261023/functions/0x140e77510.json |
| valid_start | 0x268 | int64 samples | protected valid-range boundary; prepare resets0 | captures/model-inventory-20261023/functions/0x140e60a00.json |
| valid_end | 0x270 | int64 samples | protected valid-range boundary; prepare resets0 | captures/model-inventory-20261023/functions/0x140e60a00.json |
| next_position | 0x278 | atomic int64 samples | seek exchange and render add; getter optionallymodulo source length | captures/model-inventory-20261023/functions/0x140e605e0.json |
| sample_rate | 0x280 | double | prepare stores supplied rate | captures/model-inventory-20261023/functions/0x140e60a00.json |
| last_looping | 0x288 | uint8 | E60360 compares to source.looping slot7; change invalidates validrange | captures/model-inventory-20261023/functions/0x140e77510.json |
| prepared | 0x289 | uint8 boolean | prepare1/release0 | captures/model-inventory-20261023/functions/0x140e608f0.json |
| prefill_on_prepare | 0x28a | uint8 boolean | constructor1; prepare waits for min(rate/4,bufferframes/2) validframes whiletrue | captures/model-inventory-20261023/functions/0x140e60a00.json |
| audio_source | 0x0 | NativeAudioSourceInterface | primary virtual interface | captures/model-inventory-20261023/functions/0x140e77510.json |
| worker_client | 0x8 | NativeTimeSliceClient | secondary16B interface; registration deadline atouter16 | captures/model-inventory-20261023/functions/0x140f43c60.json |

**生命周期：** {'construct': 'E77510 inline initialization when requested read-ahead>0;E60A00 prepares source, allocates max(2*blockframes,requested) ringbuffer, resets validrange and registers secondaryclient+8;prefill maywait', 'retain': 'owned by NativeAudioTransport+68', 'release': '7ACDE0 invokesE60CC0 then optionally frees656 bytes. E60CC0 clears byte+289, deregisters secondary receiver(this+8) from worker+28 viaF43BA0, resizes embedded samples to zero frames, calls source release-resources slot2, destroys locks+190/+160 and frees samples storage+50; deletes source only when own_source+20!=0, then clears source.', 'invalidation': 'transport reconfiguration/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140e77510.json', 'captures/model-inventory-20261023/functions/0x1407acde0.json', 'captures/model-inventory-20261023/functions/0x140e60cc0.json', 'captures/model-inventory-20261023/functions/0x140f43ba0.json', 'captures/model-inventory-20261023/functions/0x140b3e630.json', 'captures/model-inventory-20261023/functions/0x1406f3350.json']}

- AudioSampleBuffer：embedded at+38; clear flag at+158
- NativeAudioWorker：borrows distinct _SVTH25 global14191CE28 of verified same worker class; unregisters secondaryreceiver+8
- NativeCriticalSection：inline synchronization storage at(352, 400)
- NativeWaitableEvent：embedded buffer-ready event448..615
- AudioSourceChannelInfo：render borrows output descriptor, clears unavailable portions and copies valid ringsegments
- NativeTimeSliceClient：secondaryclient8; worker borrows duringregistration

**范围与限制：**

- Selected lock/order and member boundaries are established; no universal concurrency or bounded prefill-time guarantee inferred.

## NativeAudioReferenceBase

native_class；{'storage_extent_bytes': 616, 'vtable': '0x141595910', 'applicability': '720B derivedreference nextmember616; standalone sizeof notasserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| value24 | 0x18 | double | stored from incoming floating register; constructor publiccalling ABI notclaimed | captures/model-inventory-20261023/functions/0x140b43380.json |
| engine | 0x20 | native engine* | borrowed B43380 input | captures/model-inventory-20261023/functions/0x140b43380.json |
| shared_vector | 0x28 | NativeSharedPtr | owns separate24B NativeAudioSharedArrayState via24B NativeAudioSharedArrayControl | captures/model-inventory-20261023/functions/0x140b43380.json |
| ratio56 | 0x38 | double | ctor1.0 | captures/model-inventory-20261023/functions/0x140b43380.json |
| work_state | 0x50 | ComputedDatabaseRecursiveLock | embedded376B constructorF36F50 | captures/model-inventory-20261023/functions/0x140b43380.json |
| callback | 0x218 | NativeCallableHolder | embedded64B,defaultcallable then selfcapture replaced through710CB0 | captures/model-inventory-20261023/functions/0x140b43380.json |
| interval600 | 0x258 | int32 | ctor100 | captures/model-inventory-20261023/functions/0x140b43380.json |
| vtable | 0x0 | native polymorphic table* | prefixB44D00 installs141595698;B43380 overrides141595910 | captures/model-inventory-20261023/functions/0x140b44d00.json |
| lifetime | 0x8 | NativeSharedPtr | owns sharedboolean initializedtrue;73F3A0 releases strongcontrol andprefixstate | captures/model-inventory-20261023/functions/0x140b44d00.json |
| weak_jobs | 0x40 | JuceArrayHeader<NativeWeakPtr<NativeAudioRenderRequest>> | ownsweakpairs only;B41920 CAS-promotes SAMErequest pointer, filtersactive/state andoptionallykind4/6,retainsstrongpairs inoutarray;B43050 cancelsunderrequest.lock120 thenreleasesweakarray | captures/model-inventory-20261023/functions/0x140b43050.json |
| validity_words | 0x1c8 | native vector<uint32>24B | ownsbitvectorbacking;B40580/B41E00 addressword[index>>5], bit[index&31];740B10 resizes32B bitarrayview at456;7035C0 freesbacking | captures/model-inventory-20261023/functions/0x140b43050.json |
| pending_ranges | 0x208 | JuceArrayHeader<int32[2]> | owns8B begin/end records;7430D0 inserts,sorts/coalesces adjacentintervals; B41E00 clearscount/freesbacking;B43050 freesbacking | captures/model-inventory-20261023/functions/0x140b43050.json |
| owned608 | 0x260 | NativeSharedPtr<bool>* | ownsheap16B sharedbooleanpair from7428A0;742E50 releasescontrol thenfree;deferredpayload96 keepsweakgate only | captures/model-inventory-20261023/functions/0x140b43050.json |
| bit_count | 0x1e0 | uint64 | B41E00 comparesall64bits at480;B40580/B5A460 use signedlow32 tobound bit ranges | captures/model-inventory-20261023/functions/0x140b5a460.json |
| rounded_value512 | 0x200 | uint64 | B5A460 mathA2C1B0 floatingreturn converted toint32 thenzero-extendedQWORD store; numericunitnotasserted | captures/model-inventory-20261023/functions/0x140b5a460.json |
| changed_frame_range | 0x1e8 | int32[2] | B56740 stores begin/end aspackedQWORD; range isclipped to signedlow32 bit_count480 | captures/model-inventory-20261023/functions/0x140b56740.json |
| split_frame | 0x1f4 | int32 | B413B0 splitspendingpriority2 request range atthisframe; friendlyrole notasserted beyondselected arithmetic | captures/model-inventory-20261023/functions/0x140b413b0.json |

**生命周期：** {'construct': 'B43380 constructs prefix, workstate, sharedvector andselfcapturecallable', 'retain': 'Embedded by NativeAudioReferenceState; owns sharedvector/callable/workstate resources', 'release': 'B43050 promotes weakjobpairs and cancels livejobs, disposes owned608, callabletarget592, PODarray520,vector456,recursiveLock.waiterbacking440, weakjobarray64,sharedvector40,then lifetimeprefix73F3A0;742DE0 releases eachweakcontrol thenbacking;742E50 releases ownedheappair.control thenwrapper;73F3A0 releasesprefixalivepair; 74ADD0 disposes indirectsharedarraypayload and7100C0 freescontrol', 'invalidation': 'Containingreference disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b43380.json', 'captures/model-inventory-20261023/functions/0x140b5a170.json']}

- ComputedDatabaseRecursiveLock：embedded+80
- NativeCallableHolder：embedded+536
- NativeSharedBooleanControl：owns sharedlifetimepair8
- NativeWeakPtr：weakjob array64
- NativeAudioSharedArrayControl：strongpair40 owns indirectsharedarray state
- NativeSharedPtr：owns heappair608;strongrelease thenfreewrapper
- NativeAudioValidityBitset：view+456,wordvector24B thenuint64bit_count480;flatfieldprojections retained
- NativeAudioDeferredCallback：7428A0 schedules96B callbackweak-gated byowned608 pair;publisherownscallable
- NativeAudioRenderRequest：factoryB58AA0 creates856Brequest;engineowningqueue holdsstrong,ref.weak_jobs64 onlyweak
- NativeAudioJobSubscription：sharedstate40 arrayborrowsrequest.subscription64 addresses
- NativeAudioRenderRequestControl：B40DA0 calls B663C0 through borrowed engine32 to construct24B control around raw request; engine queue retains strong ownership; weak_jobs64 stores weak handles to this concrete control and increments weak12 only

**语义未定：**

- Friendly roles/units of rounded_value512 andsplit_frame500 beyondobserved numericoperations.

**范围与限制：**

- Bit_count480 is64bits with selected signedlow32 rangeconsumers; range488 andsplit500 areexplicit. Bytes496..499/504..511 have no current selected access; rounded_value512 unitnotasserted.
- Pending_ranges520 ispopulated8B int32pair storage; prior empty-only interpretation disproved byB42C70/7430D0. No allocationfailure or synchronizationbeyondselectedlocks guarantee.

## NativeAudioReferenceCallbackControl

shared_control_block；{'size_bytes': 104, 'vtable': '0x141595EA0'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| prefix | 0x0 | NativeSharedControlBlock | strong8/weak12 initialized1/1;dispose748C40/finalweak70F180->slot2 | captures/model-inventory-20261023/functions/0x140b5a460.json |
| payload | 0x10 | NativeAudioReferenceCallbackState | embedded88B payload;727C80 ctor | captures/model-inventory-20261023/functions/0x140b5a460.json |

**生命周期：** {'construct': 'B5A460 allocates104B/controlcounts1/1 and constructs payload', 'retain': 'Strong/weak ownerpairs', 'release': 'Dispose748C40 invokes728510(payload);749000 flags1 frees104Bcontrol without repeatedpayloadcleanup', 'invalidation': 'Lastweakrelease', 'evidence': ['captures/model-inventory-20261023/functions/0x140b5a460.json', 'captures/model-inventory-20261023/functions/0x140748c40.json', 'captures/model-inventory-20261023/functions/0x14070f180.json']}

- NativeSharedControlBlock：16B sharedcontrol prefix
- NativeAudioReferenceCallbackState：embedded at16

## NativeAudioReferenceCallbackState

native_class；{'size_bytes': 88, 'applicability': 'payload16 of104Bsharedcontrol'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| callback | 0x0 | NativeCallableHolder | 64B owned type-erased callable;710CB0 clones/reforwards assignment | captures/model-inventory-20261023/functions/0x140727c80.json |
| flag64 | 0x40 | uint8 boolean | ctor0; selected semantic meaning unknown | captures/model-inventory-20261023/functions/0x140727c80.json |
| alive | 0x48 | NativeSharedPtr | owns boolean initializedtrue; sharedcontrol24B | captures/model-inventory-20261023/functions/0x140727c80.json |

**生命周期：** {'construct': '727C80 installsdefaultcallable and allocates sharedboolean(true)', 'retain': 'Owned by sharedcontrol104B; callback maycapture borrowedrawrefstate withweakalivepair', 'release': '728510 releases sharedalive control80,then disposes callabletarget56 via slot4(deleteflag target!=inline), clears target56', 'invalidation': 'Laststrongrelease', 'evidence': ['captures/model-inventory-20261023/functions/0x140727c80.json', 'captures/model-inventory-20261023/functions/0x140748c40.json', 'captures/model-inventory-20261023/functions/0x140b5a460.json', 'captures/model-inventory-20261023/functions/0x140728510.json']}

- NativeCallableHolder：embedded64Bcallback holder
- NativeSharedBooleanControl：owns sharedaliveflag

## NativeAudioReferenceState

native_class；{'size_bytes': 720, 'vtable': '0x141595EC8', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b57210.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeAudioReferenceBase | embedded616B base | captures/model-inventory-20261023/functions/0x140b43380.json |
| session | 0x268 | NativeAudioSession* | borrowed | captures/model-inventory-20261023/functions/0x140b5a460.json |
| reference | 0x270 | NoteGroupReference* | borrowed | captures/model-inventory-20261023/functions/0x140b5a460.json |
| reference_uuid | 0x278 | JuceString | owned retained from reference+64 | captures/model-inventory-20261023/functions/0x140b5a460.json |
| interval | 0x298 | double | ctor0.05; numerical role not inferred | captures/model-inventory-20261023/functions/0x140b5a460.json |
| backend | 0x2a0 | NativeSharedPtr | owned factoryB46730 result; dynamic implementation selected by settings | captures/model-inventory-20261023/functions/0x140b5a460.json |
| callback_state | 0x2b0 | NativeSharedPtr | owns88B NativeAudioReferenceCallbackState within104Bcontrol | captures/model-inventory-20261023/functions/0x140b5a460.json |
| alive_flag | 0x2c0 | NativeSharedPtr | owns shared boolean; callbackcapture retainsweakowner | captures/model-inventory-20261023/functions/0x140b5a460.json |
| reference_range648 | 0x288 | int64 blick | B59B50 stores referenceoffset-derivedvalue; constructorzero | captures/model-inventory-20261023/functions/0x140b59b50.json |
| reference_range656 | 0x290 | int64 blick | B59B50 stores comparison-selected offset/duration-derivedvalue; passedtoTimeAxis C07D00 | captures/model-inventory-20261023/functions/0x140b59b50.json |

**生命周期：** {'construct': 'B5A460 constructs616-byte base, retainsUUID, allocates callbackstate/aliveflag and initializes shared backend', 'retain': 'NativeAudioTrackState owns720-byte allocation; session/reference borrowed; three sharedpairs own payloads', 'release': 'B5A170 sets callbackstate.flag64 then consumesflag/invokes callable slot2, releases alive/control+712,callback+696,backend+680,UUID632, thenbaseB43050; 748240 flags1 frees720B allocation', 'invalidation': 'Containing track-state destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b5a460.json', 'captures/model-inventory-20261023/functions/0x140b57210.json', 'captures/model-inventory-20261023/functions/0x1407486b0.json', 'captures/model-inventory-20261023/functions/0x140b43380.json', 'captures/model-inventory-20261023/functions/0x140748240.json', 'captures/model-inventory-20261023/functions/0x140b5a170.json']}

- NativeAudioTrackState：owned pointerarray entry
- NativeAudioSession：borrows parent session
- NoteGroupReference：borrows reference
- NativeSharedBooleanControl：strong pair+704; callable capturesweakpair
- NativeAudioReferenceCallbackControl：sharedpair688 owns payload16/control
- NativeAudioReferenceBase：616B prefix
- NativeCachedAudioBackendView：RTTI-narrowed cachefamily ofsharedbackend672;selectedcachemember/owneraccess

**语义未定：**

- Friendly interpretation of648/656 beyond observed offset/duration arithmetic is not asserted.

**范围与限制：**

- Dynamic backend concrete implementation is selected externally; selected state owns genericsharedpair672. Baseowner gaps live on NativeAudioReferenceBase.

## NativeAudioReleaseOwnerReadView

retained_payload_access_contract；{'minimum_access_bytes': 56, 'applicability': 'retainedsharedpayload selectedstatsread; no concreteallocation/classsizeofassertion'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| text | 0x30 | JuceString | B5C7D0 temporarilyretains/releases memberString foroptionalstatistics;otherpayloadfieldsunconsumed bydeferredreleasequeue | captures/model-inventory-20261023/functions/0x140b5c7d0.json |

**生命周期：** {'construct': 'Externallyselectedenginepayload assignedrequest704', 'retain': 'request704 anddeferredreleaseenvelope retainsharedowner;selectedstatsreadsString48 synchronously', 'release': 'sharedcontrol strongdispose/finalweak usesselectedvirtualcontrolABI;no concretepayloadlayout beyondselectedmember asserted', 'invalidation': 'laststrongowner release', 'evidence': ['captures/model-inventory-20261023/functions/0x140b5c7d0.json', 'captures/model-inventory-20261023/functions/0x140747bf0.json']}


## NativeAudioRenderRequest

native_class；{'size_bytes': 856, 'vtable': '0x141595F10', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b58aa0.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native request interface* | final141595F10;deleting748070->B5C7D0;enginecontrol710B30 callsflags1 | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| initial_value8 | 0x8 | uint64 | B65B00 initializes0;selectedcleanup doesnotownresourcehere | captures/model-inventory-20261023/functions/0x140b65b00.json |
| flag16 | 0x10 | uint8 | B65B00 initializes0 | captures/model-inventory-20261023/functions/0x140b65b00.json |
| priority_class | 0x14 | uint16 | low16 ofconstructorpriority;selectedconsumers compare1/2 | captures/model-inventory-20261023/functions/0x140b40580.json |
| priority_order | 0x16 | int16 | signedhigh16 used assecondarycomparison inB40580 | captures/model-inventory-20261023/functions/0x140b40580.json |
| initial_priority | 0x18 | uint32 | B65B00 copiesentirepriority DWORD | captures/model-inventory-20261023/functions/0x140b65b00.json |
| value28 | 0x1c | int32 | B65B00 initializes0 | captures/model-inventory-20261023/functions/0x140b65b00.json |
| cancel_state | 0x20 | NativeSharedPtr<atomic uint32> | ownscontrol141202E38;payloadinitialized0,cancellationexchanges1 | captures/model-inventory-20261023/functions/0x140b65b00.json |
| priority_state | 0x30 | NativeSharedPtr<atomic uint32> | ownssecond141202E38 control;lowpriorityclass1/2 stores1/2 | captures/model-inventory-20261023/functions/0x140b65b00.json |
| subscription | 0x40 | NativeAudioJobSubscription | embedded24B registrationretainingreferencesharedstate | captures/model-inventory-20261023/functions/0x140b40da0.json |
| reference_owner | 0x58 | NativeAudioReferenceBase* | borrowed;B43050/B41920 clearunderlock120 beforeownerdisposal | captures/model-inventory-20261023/functions/0x140b64030.json |
| flag96 | 0x60 | uint8 | B64030 initializes0 | captures/model-inventory-20261023/functions/0x140b64030.json |
| metric104 | 0x68 | double | ctor0;B5C7D0 compares>0 foroptionalstatistics;unitnotasserted | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| initial_value112 | 0x70 | uint64 | B64030 initializes0;noindependentowner | captures/model-inventory-20261023/functions/0x140b64030.json |
| owner_lock | 0x78 | NativeCriticalSection | 40B OSstate within48B parentreservation beforelock168 | captures/model-inventory-20261023/functions/0x140b64030.json |
| result_lock | 0xa8 | NativeCriticalSection | 40B OSstate within48B parentreservation beforerange216 | captures/model-inventory-20261023/functions/0x140b64030.json |
| frame_range | 0xd8 | int32[2] | constructorpackedbegin/end;activejobs split/merge/clamp;B40580/B41130 writeend220 | captures/model-inventory-20261023/functions/0x140b40580.json |
| self_weak | 0xe0 | NativeWeakPtr | B40DA0 storesweakpointer/controltoengine-ownedrequest object;released7480B0 | captures/model-inventory-20261023/functions/0x140b40da0.json |
| source_value240 | 0xf0 | uint32 | copiedfromreferenceDWORD516 byB64030;meaningnotguessed | captures/model-inventory-20261023/functions/0x140b64030.json |
| auxiliary | 0xf8 | NativeAudioOwnedResultInterface* | ownednullablepolymorphic pointer;7480B0 virtualdeleteflags1 | captures/model-inventory-20261023/functions/0x1407480b0.json |
| value256 | 0x100 | int32 | ctor0 | captures/model-inventory-20261023/functions/0x140b64030.json |
| flags260 | 0x104 | uint16[2] | ctorDWORD1;highWORD262 checked4/6 byB41920/B40580 | captures/model-inventory-20261023/functions/0x140b41920.json |
| factor264 | 0x108 | double | ctor1.0 | captures/model-inventory-20261023/functions/0x140b64030.json |
| channel_count | 0x110 | int32 | B5CC10 stores2*selecteddescriptor/acoustic-derivedcount;noavailabilityqueryexecuted | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| backend | 0x118 | NativeSharedPtr | retainedcopyofreference.backend672 | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| reservation | 0x128 | NativeAudioBackendReservation* | ownsnullable72B-min cleanupview;7480B0 disposesB4A7E0 thenfree | captures/model-inventory-20261023/functions/0x1407480b0.json |
| rendered304 | 0x130 | NativeAudioRenderedResult* | owns368B result;B4AEA0 nestedcleanup thenfree | captures/model-inventory-20261023/functions/0x1407480b0.json |
| rendered312 | 0x138 | NativeAudioRenderedResult* | owns368B result;B4AEA0 nestedcleanup thenfree | captures/model-inventory-20261023/functions/0x1407480b0.json |
| rendered320 | 0x140 | NativeAudioRenderedResult* | owns368B result;B4AEA0 nestedcleanup thenfree | captures/model-inventory-20261023/functions/0x1407480b0.json |
| rendered_array | 0x148 | JuceArrayHeader<NativeAudioRenderedResult*> | owns8Bpointerelements;748F70 destroysresults,7480B0 freesbacking | captures/model-inventory-20261023/functions/0x140748f70.json |
| flags344 | 0x158 | uint8[2] | ctorzeroWORD;individualsemanticsnotasserted | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| ranges | 0x160 | JuceArrayHeader<NativeAudioRequestRange> | owns32B PODrecords;748900 actualappendstride32 | captures/model-inventory-20261023/functions/0x140748900.json |
| threshold | 0x170 | double seconds | ctor0.5;rangebuilder usesselectedcomparison/arithmetic | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| cache_version | 0x178 | uint64 | copiedreference504;B5C7D0 comparesagainstcachedbackend752 | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| callback_state | 0x180 | NativeSharedPtr | retainsNativeAudioReferenceCallbackState fromreference688;separatefromrecipient704 | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| metric404 | 0x194 | int32 | B5C7D0 requires>0 foroptionalstatistics;noindependentowner | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| initialized_storage408 | 0x198 | uint8[23] | QWORDzerostores408/416/424;selectedcleanup doesnotinterpretthese23bytes asmembers;finalbyte431 separateflag | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| flag431 | 0x1af | uint8 | B5CC10 storesglobalpredicatebyte | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| voice_descriptor | 0x1b0 | VoiceDatabaseDescriptor | owned7String56B snapshot;709AF0 releasesall | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| voice_parameters | 0x1e8 | VoiceParameters | owned208B acoustic snapshot;70A790 exactcleanup | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| metadata | 0x2b8 | AudioRenderMetadata* | ownsnullablemetadata;718CE0 nestedcleanup thenfree | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| release_owner | 0x2c0 | NativeSharedPtr<NativeAudioReleaseOwnerReadView> | retainedsharedpayload;optionalstats borrowsString48;deferredreleaseenvelope retainscopy untilresultdestruction;NO callbackdispatch | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| result | 0x2d0 | NativeAudioOwnedResultInterface* | ownsnullablepolymorphic result;747BF0 consumes intodeferred-destructionenvelope, no delivery/invocation | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| lanes728 | 0x2d8 | JuceArrayHeader<NativeAudioRequestLane> | owns56B records/String/vector;748860 cleanup | captures/model-inventory-20261023/functions/0x140748860.json |
| lanes744 | 0x2e8 | JuceArrayHeader<NativeAudioRequestLane> | ownssecond56B recordarray | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| values760 | 0x2f8 | native vector<16B POD>24B | ownsbacking;707770 allocatorstride16B | captures/model-inventory-20261023/functions/0x140707770.json |
| value784 | 0x310 | int32 | ctor0 | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| value792 | 0x318 | uint64 | ctor0;noindependentowner | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| result_queue | 0x320 | NativePublisherDequeHeader | 40B owneddequeheader;8B pointers/16Bblocks pointtoNativeAudioQueuedResultVectors;748D50 clearsallchildren | captures/model-inventory-20261023/functions/0x140748d50.json |
| value840 | 0x348 | uint64 | ctor0;noindependentowner | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| metric848 | 0x350 | int64 | B5C7D0 compares>100 andscalesby0.005 foroptionalstatistics;numericunitnotasserted | captures/model-inventory-20261023/functions/0x140b5c7d0.json |

**生命周期：** {'construct': 'B58AA0 allocates856B;B5CC10/B64030/B65B00 constructcommonstate,retainedbackend,snapshots,emptyresults/containers;B40DA0 attaches sharedsubscription andsubmits toengine', 'retain': 'B663C0 alloc24B control141596268 owning SAME rawrequestpointer;enginequeue retainsstrongowner;reference weak_jobs64 andrequest.self_weak224 retainweak only;B41920 CAS-promotesexistingpairs withoutpointerprojection', 'release': 'Laststrongcontrol710B30 virtualdeletes856B request;748070->B5C7D0 closesderivedowners anddefersdestructionofmovedresult720;7480B0 destroysresultarray/individualresults/reservation/backendpair/auxiliary/selfweak/locks;7478E0/B65D50 removes subscription and releases twoatomicstatecontrols', 'invalidation': 'enginejobqueue retirement/laststrongowner release', 'evidence': ['captures/model-inventory-20261023/functions/0x140b58aa0.json', 'captures/model-inventory-20261023/functions/0x140b5cc10.json', 'captures/model-inventory-20261023/functions/0x140b64030.json', 'captures/model-inventory-20261023/functions/0x140b65b00.json', 'captures/model-inventory-20261023/functions/0x140b40da0.json', 'captures/model-inventory-20261023/functions/0x140b663c0.json', 'captures/model-inventory-20261023/functions/0x140b41920.json', 'captures/model-inventory-20261023/functions/0x140710b30.json', 'captures/model-inventory-20261023/functions/0x140748070.json', 'captures/model-inventory-20261023/functions/0x140b5c7d0.json', 'captures/model-inventory-20261023/functions/0x1407480b0.json', 'captures/model-inventory-20261023/functions/0x1407478e0.json', 'captures/model-inventory-20261023/functions/0x140b65d50.json']}

- NativeAudioJobSubscription：embedded64
- NativeSharedAtomicInt32Control：ownsstate32 andpriority48
- NativeAudioBackendReservation：owns296
- NativeAudioRenderedResult：owns304/312/320 andarray328elements
- NativeAudioRequestRange：owns32B rangeelements352
- VoiceDatabaseDescriptor：owned56B snapshot432
- VoiceParameters：owned208B snapshot488
- AudioRenderMetadata：owns696
- NativeAudioReferenceCallbackState：sharedowner384
- NativeAudioRequestLane：owns56B lane arrays728/744
- NativeAudioQueuedResultVectors：ownsdeque800 pointees
- NativeAudioOwnedResultInterface：owns248/720;720 transferredintodeferred-destructionqueue, not delivered
- NativeAudioReleaseOwnerReadView：retained704;stats readsString48;deferredqueue retainsowner solelythroughcleanup
- NativeAudioDeferredReleasePublisher：747BF0 consumesunique720 result andlocal704sharedpair intodeferred-destructionqueue,no callbackdelivery

**范围与限制：**

- Selectedconstructors/ordinarycallbackconsumers andownedcleanup aremodeled; rawinitializationstorage doesnotassertfriendlyalgorithmfields. Virtualbackend/result implementation algorithms andexternalstatistics subsystem are not reconstructed; theirdirectlyconsumed fields/ownershipcontracts remainexplicit. Reservation/buffer/queuedrecord types remainminimumcleanupviews, not wholeallocation sizeofclaims. No voiceavailabilityworkflow orhostcallperformed.

## NativeAudioRenderRequestControl

native_class；{'size_bytes': 24, 'vtable': '0x141596268', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b663c0.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeSharedControlBlock | strong/weak16B prefix;slot0=710B30,slot1=70F180->slot2=7100C0 | captures/model-inventory-20261023/functions/0x140b663c0.json |
| request | 0x10 | NativeAudioRenderRequest* | ownsrawrequest;strongdispose710B30 virtualdeleteflags1 | captures/model-inventory-20261023/functions/0x140710b30.json |

**生命周期：** {'construct': 'B663C0 alloc24B andsetsstrong=weak=1', 'retain': 'queue ownsstrong;reference arraysownweak;CASpromotionpreventsresurrectionafterstrong0', 'release': '710B30 releasesrequest;70F180 finalweakbridge->7100C0 freescontrol', 'invalidation': 'lastweakowner release', 'evidence': ['captures/model-inventory-20261023/functions/0x140b663c0.json', 'captures/model-inventory-20261023/functions/0x140710b30.json', 'captures/model-inventory-20261023/functions/0x14070f180.json', 'captures/model-inventory-20261023/functions/0x1407100c0.json']}

- NativeSharedControlBlock：inherits16B
- NativeAudioRenderRequest：ownsrequest16

## NativeAudioRenderTask

native_class；{'size_bytes': 951504, 'vtable': '0x141595E18', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b5e640.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| session | 0x10 | NativeAudioSession* | borrowed constructor argument | captures/model-inventory-20261023/functions/0x140b55400.json |
| source | 0x18 | NativeSynchronousAudioSource | embedded source; separate primary table141595C68 | captures/model-inventory-20261023/functions/0x140b55400.json |
| ratio | 0xe83e0 | double | ctor1.0 | captures/model-inventory-20261023/functions/0x140b55400.json |
| queue_limit | 0xe849c | int32 | ctor4096 | captures/model-inventory-20261023/functions/0x140b55400.json |
| format | 0xe84a0 | NativeWavAudioFormat* | owned32B WAV format; B54F90 replace/delete, B54D60 slot14 writerfactory | captures/model-inventory-20261023/functions/0x1407475d0.json |
| resampling_source | 0xe84a8 | NativeOfflineResamplingSource* | owned416B source; borrows embedded task.source24 | captures/model-inventory-20261023/functions/0x1407475d0.json |
| owned_objects | 0xe84b0 | JuceArrayHeader<NativeAudioWriterWriteView*> | owns polymorphic writers; callbackEC3F30 uses each, completion70FA00 virtual-deletes | captures/model-inventory-20261023/functions/0x1407475d0.json |
| pod_array | 0xe84c0 | JuceArrayHeader<int32> | owned4-byte track-selection indices; -1 means combined tracks | captures/model-inventory-20261023/functions/0x1407475d0.json |
| completion_event | 0xe83f0 | NativeWaitableEvent | 168-byte embedded event; completion signals after writercleanup | captures/model-inventory-20261023/functions/0x140b53fb0.json |
| active | 0xe8498 | uint8 boolean | callback returns10 whenfalse; completion clears0 | captures/model-inventory-20261023/functions/0x140b53fb0.json |
| waiting | 0xe8499 | uint8 boolean | waits while sessionB5DAD0>0, clears whenready | captures/model-inventory-20261023/functions/0x140b53fb0.json |
| completion_requested | 0xe849a | uint8 boolean | exhaustion sets1; NEXT callback cleansup then clears | captures/model-inventory-20261023/functions/0x140b53fb0.json |
| worker_client | 0x0 | NativeTimeSliceClient | primary16B schedulerclient;deadline8 | captures/model-inventory-20261023/functions/0x140b55400.json |
| export_option272 | 0xe83e8 | uint8 | B54F90 copies exportsettings byte289; semantic option name unspecified | captures/model-inventory-20261023/functions/0x140b55400.json |
| export_rate276 | 0xe83ec | int32 | B54F90 copies exportsettings rate284; same rate passed to416Bsource construction | captures/model-inventory-20261023/functions/0x140b55400.json |

**生命周期：** {'construct': 'B55400 initializes task and embedded source then registers borrowed task with global scheduler14191D380 throughF43C60', 'retain': 'Session owns allocation; scheduler registration does not transfer ownership', 'release': '7475D0 unregisters task throughF43BA0, frees PODarray, deletes ownedobjectarray elements/backing, deletes two ownedobjects, invokes embeddedsource cleanupB51D50, flags1 frees task;B53FB0 completion clears flags, destroyswriterarray andint32selectionbacking, calls embeddedsource.release, signals completionevent then queues24B message withborrowedtaskpointer; activefalse/event are not proof queuedcallback finished', 'invalidation': 'Session destruction/replacement', 'evidence': ['captures/model-inventory-20261023/functions/0x140b55400.json', 'captures/model-inventory-20261023/functions/0x140b5e640.json', 'captures/model-inventory-20261023/functions/0x140748350.json', 'captures/model-inventory-20261023/functions/0x1407475d0.json', 'captures/model-inventory-20261023/functions/0x140b53fb0.json']}

- NativeAudioSession：owned by session+456; borrows session at+16
- NativeSynchronousAudioSource：embedded+24
- NativeWaitableEvent：embedded completionevent+951280
- NativeAudioSourceInterface：owns source+951464, callbackborrows output descriptor
- NativeTimeSliceClient：primary schedulerclient0
- NativeWavAudioFormat：owns951456
- NativeOfflineResamplingSource：owns951464
- NativeAudioWriterWriteView：owns each951472 writer; borrowsfloatplanes onwrite

**范围与限制：**

- WriterEC3F30 return is ignored; completion does not establish successful disk output. No task/render call executed.
- Bytes951273..951275 have no observed initialization/access and are not asserted as fields or padding. Exportoption272 exact semantic name remains unspecified.
- Selected Playback.play constructs NativeAudioSession owning task+456, whose constructor leaves exportformat/source/writers NULL and task inactive. B54F90/B54D60 describe producer/ownership of existing host exportstate; no selected275-method reachability to export setup is asserted. Owned nested models cover possible disposal/callback data, not a complete encoder implementation.

## NativeAudioRenderedLabel

native_class；{'size_bytes': 16, 'applicability': 'result336 owningarray; selected cleanup readsString8 only'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| prefix_storage | 0x0 | uint8[8] | unconsumed prefix; no scalar subdivision asserted | captures/model-inventory-20261023/functions/0x140729680.json |
| text | 0x8 | JuceString | owned retainedString; cleanup releases textheaderref | captures/model-inventory-20261023/functions/0x140729680.json |

**生命周期：** {'construct': 'Dynamicbackend fills16B resultarray records', 'retain': 'owning arrayelement', 'release': '729680 iterates16B and releasesString8,clearscount;parent freesbacking', 'invalidation': 'Rendered result disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140729680.json']}

- JuceString：owned text at8

**范围与限制：**

- Prefix0..7 is not read by selected cleanup; dynamic producer payload meaning is notclaimed.

## NativeAudioRenderedResult

native_class；{'size_bytes': 368, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b463c0.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| samples | 0x0 | AudioSampleBuffer | embedded296B samplebuffer; selected caller moves storage into400B entry | captures/model-inventory-20261023/functions/0x140b463c0.json |
| values | 0x128 | native24B vector<4-byte POD> header | owns backing;7035C0 cleanup | captures/model-inventory-20261023/functions/0x140b4aea0.json |
| events | 0x140 | JuceArrayHeader<AudioRenderEvent> | owns16B eventrecords, no elementowner | captures/model-inventory-20261023/functions/0x140b53360.json |
| labels | 0x150 | JuceArrayHeader<NativeAudioRenderedLabel> | owns16B records withString at8 | captures/model-inventory-20261023/functions/0x140729680.json |
| metadata | 0x160 | AudioRenderMetadata* | optionalowned56B value;B4AEA0 destroyscontents thenallocation | captures/model-inventory-20261023/functions/0x140b4aea0.json |
| initial_storage360 | 0x168 | uint8[8] | constructorzero; no selected scalar or pointer meaning asserted | captures/model-inventory-20261023/functions/0x140b463c0.json |

**生命周期：** {'construct': 'B463C0 allocates368B and initializes every ownerempty before dynamicbackend fillsresult', 'retain': 'Returned rawpointer owner held by B53360; sample storage is moved, events/metadata copied', 'release': 'B4AEA0 destroys/freesmetadata, releaseslabelStrings andlabelbacking, freeseventbacking, valuesvectorbacking andsamplestorage;caller frees368B allocation', 'invalidation': 'Producer consumes/cleans result', 'evidence': ['captures/model-inventory-20261023/functions/0x140b463c0.json', 'captures/model-inventory-20261023/functions/0x140b4aea0.json', 'captures/model-inventory-20261023/functions/0x140b53360.json', 'captures/model-inventory-20261023/functions/0x140729680.json']}

- AudioSampleBuffer：embedded at0; storage owner moves toentry
- AudioRenderEvent：owns16B eventarray320
- NativeAudioRenderedLabel：owns16B labelarray336
- AudioRenderMetadata：owns optionalvalue352

## NativeAudioRequestLane

native_class；{'element_stride_bytes': 56, 'minimum_access_bytes': 40}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| name | 0x8 | JuceString | ownedString;748860 decrementsnativeString refcount | captures/model-inventory-20261023/functions/0x140748860.json |
| values | 0x10 | native vector<16B POD>24B | ownsbacking;707770 allocatorwidth16B;noelementdestructors | captures/model-inventory-20261023/functions/0x140748860.json |

**生命周期：** {'construct': 'Selectedrequestctor initializeslanearrays empty;externalresultproducer maypopulate', 'retain': 'PODprefix/tail notread byselectedcleanup;knownString/vectorowners preserved', 'release': '748860 destroysString8/vector16 for56Bstride thenfreesarraybacking', 'invalidation': 'requestdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140748860.json', 'captures/model-inventory-20261023/functions/0x140707770.json']}


**范围与限制：**

- Only ownedString8/vector16 areconsumed inselectedcleanup;prefix0..7 andtail40..55 arenotassignedinvented membersemantics.

## NativeAudioRequestRange

native_class；{'element_stride_bytes': 32, 'copy_bytes': 32}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| note_begin | 0x0 | int32 | B5CC10 spanbuilder storesfirstnoteindex | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| note_end | 0x4 | int32 | B5CC10 spanbuilder storeslastnoteindex | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| begin | 0x8 | double seconds | TimeAxis conversionresult | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| end | 0x10 | double seconds | TimeAxis conversionresult | captures/model-inventory-20261023/functions/0x140b5cc10.json |
| split | 0x18 | double seconds | comparison-selected subdivisionboundary | captures/model-inventory-20261023/functions/0x140b5cc10.json |

**生命周期：** {'construct': 'B5CC10 constructs32Bstackvalue;748900 copies twoOWORDs', 'retain': 'PODbyvalue inownedrequest352 array', 'release': 'arraybackingfree only;noelementresources', 'invalidation': 'requestdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b5cc10.json', 'captures/model-inventory-20261023/functions/0x140748900.json']}


## NativeAudioSelectedResult

native_class；{'size_bytes': 24, 'applicability': 'B53360 temporary readiness-selected result records'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| backend | 0x0 | NativeSharedPtr | strong-retained from720B referenceState+672 | captures/model-inventory-20261023/functions/0x140b53360.json |
| track_index | 0x10 | uint32 | selected sessiontrack index | captures/model-inventory-20261023/functions/0x140b53360.json |
| reference_index | 0x14 | uint32 | selected trackstate reference index; main0 followedextras | captures/model-inventory-20261023/functions/0x140b53360.json |

**生命周期：** {'construct': '747190 grows24B-stride array, moves existingstrongpairs byzeroing oldpairs, freesoldbacking, then appends copy withstrongretain andcopies indices16/20', 'retain': 'Temporary readinesslist owns strongreferences', 'release': '746E90 releases eachcontrolstrong/weak at24Bstride and clearscount;B53360 separately frees arraybacking', 'invalidation': 'Readiness retry or producer return', 'evidence': ['captures/model-inventory-20261023/functions/0x140b53360.json', 'captures/model-inventory-20261023/functions/0x140747190.json', 'captures/model-inventory-20261023/functions/0x140746e90.json']}

- NativeSharedPtr：owns backend strongreference while collecting/rendering
- NativeAudioBackendReadView：strongpairpayload consumed byB463C0 borrowedread ABI

## NativeAudioSession

native_class；{'size_bytes': 512, 'vtable': '0x141595E48', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140a85460.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| timer | 0x0 | NativeTimer | embedded common40-byte prefix | captures/model-inventory-20261023/functions/0x140b5e640.json |
| listener40 | 0x28 | polymorphic listener interface | borrowed registration to703B10()+200 list; vt141595E60 | captures/model-inventory-20261023/functions/0x140b5e640.json |
| listener48 | 0x30 | polymorphic listener interface | borrowed registration to7069B0()+96 list; vt141595FA8 | captures/model-inventory-20261023/functions/0x140b5e640.json |
| lock | 0x38 | NativeCriticalSection | 40B native access within48B parent-reserved storage | captures/model-inventory-20261023/functions/0x140b5e640.json |
| track_states | 0x68 | JuceArrayHeader<NativeAudioTrackState*> | owns per-track objects produced byB57210 | captures/model-inventory-20261023/functions/0x140b5e640.json |
| time_axis | 0x80 | TimeAxis | embedded snapshot copied from Project+72 | captures/model-inventory-20261023/functions/0x140b5e640.json |
| mode | 0x1a0 | int32 | copied from constructor settings; observed default0 | captures/model-inventory-20261023/functions/0x140a85460.json |
| block_size | 0x1a4 | int32 | copied from constructor settings; observed default24000 | captures/model-inventory-20261023/functions/0x140a85460.json |
| sample_rate | 0x1a8 | int32 | copied from constructor settings; observed default48000 | captures/model-inventory-20261023/functions/0x140a85460.json |
| name432 | 0x1b0 | JuceString | owned retained; replaced with Project+384 name | captures/model-inventory-20261023/functions/0x140b5e640.json |
| name440 | 0x1b8 | JuceString | owned retained settings text | captures/model-inventory-20261023/functions/0x140b5e640.json |
| output_stream | 0x1c0 | AudioOutputStream* | owns951680B B53080 object; PlaybackControl borrows this pointer | captures/model-inventory-20261023/functions/0x140b5e640.json |
| alternate_source | 0x1c8 | NativeAudioRenderTask* | owns951504B B55400 object | captures/model-inventory-20261023/functions/0x140b5e640.json |
| engine | 0x1d0 | native engine* | borrowed constructor input; Document+9888 owns engine object | captures/model-inventory-20261023/functions/0x140a85460.json |
| project | 0x1d8 | Project* | borrowed constructor input | captures/model-inventory-20261023/functions/0x140b5e640.json |
| axis_lock | 0xe8 | ModelChildCollectionLock | embedded184B state; same spin0/event8/counters176/180 protocol:70A670 readerentry andB59B50 readerexit | captures/model-inventory-20261023/functions/0x14070a670.json |
| changed_begin | 0x1e0 | int64 blick | B55F90 MOVUPS loadsrange480/488 then C07D00 converts each toseconds | captures/model-inventory-20261023/functions/0x140b55f90.json |
| changed_end | 0x1e8 | int64 blick | B55F90 converts toseconds and dispatches ordered2xdouble range | captures/model-inventory-20261023/functions/0x140b55f90.json |
| debounce_ticks | 0x1f0 | int32 | ctor-1;B55F90 whennonnegative increments;>2 dispatchespertrackupdate then resets-1 | captures/model-inventory-20261023/functions/0x140b55f90.json |

**生命周期：** {'construct': 'A85460 allocates512B;B5E640 builds snapshots/per-track states and two owned audio sources', 'retain': 'Document+9880 owns session; playback borrows session.output_stream', 'release': '748350 removes secondary listeners40/48, deletes alternate source456 then stream448, releases settings Strings, copiedTimeAxis, ownedtrackstates via 748600, destroys lock, stops/releases Timer; flags1 frees512-byte session', 'invalidation': 'Document audio-session replacement/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b5e640.json', 'captures/model-inventory-20261023/functions/0x140a85460.json', 'captures/model-inventory-20261023/functions/0x140a87a10.json', 'captures/model-inventory-20261023/functions/0x140748350.json']}

- AudioOutputStream：owns primary stream at+448
- NativeTimer：inherits40-byte prefix; starts100ms timer
- NativeAudioRenderTask：owns at+456
- NativeAudioTrackState：owns per-track holder array+104
- ModelChildCollectionLock：embedded184B+232; reuses reader/exclusive counterlayout confirmed bysame event and70A670/B59B50 consumers

**范围与限制：**

- Initialized coefficient504 constructor1.0 has no current selected consumer meaning; ordinary100ms timer/listener paths are explicitly modeled. No boundedtimer/callback completion guarantee.

## NativeAudioSharedArrayControl

shared_control_block；{'size_bytes': 24, 'vtable': '0x141596228'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| prefix | 0x0 | NativeSharedControlBlock | strong8/weak12 ctor1/1 | captures/model-inventory-20261023/functions/0x140b43380.json |
| payload | 0x10 | NativeAudioSharedArrayState* | owns separate24B allocation | captures/model-inventory-20261023/functions/0x140b43380.json |

**生命周期：** {'construct': 'B43380 allocatescontrol andpayload separately', 'retain': 'sharedstrong/weakpairs', 'release': '74ADD0 disposes payload;7100C0 flags1 frees24Bcontrol', 'invalidation': 'lastweakrelease', 'evidence': ['captures/model-inventory-20261023/functions/0x140b43380.json', 'captures/model-inventory-20261023/functions/0x14074add0.json', 'captures/model-inventory-20261023/functions/0x1407100c0.json']}

- NativeSharedControlBlock：genericcontrolprefix
- NativeAudioSharedArrayState：owns indirect24B payload

## NativeAudioSharedArrayState

native_class；{'size_bytes': 24, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b43380.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| items | 0x8 | JuceArrayHeader<NativeAudioJobSubscription*> | owns8B pointerbacking,borrowssubscriptionaddresses;B65EA0 append/B65D50 remove underspin4 | captures/model-inventory-20261023/functions/0x14074add0.json |
| active_count | 0x0 | atomic int32 | B65C70 subscriptionactive transitionadds/subtracts1;when0 clearsallsubscriptionmarkers | captures/model-inventory-20261023/functions/0x140b65c70.json |
| spin | 0x4 | atomic int32 | CAS0->1 protects borrowedsubscriptionarray;exchange0 releases | captures/model-inventory-20261023/functions/0x140b65d50.json |

**生命周期：** {'construct': 'B43380 allocates24B andzeros allfields', 'retain': 'sharedcontrol owns heapstate', 'release': '74ADD0 clearscount20,frees data8,then frees24Bstate', 'invalidation': 'laststrongrelease', 'evidence': ['captures/model-inventory-20261023/functions/0x140b43380.json', 'captures/model-inventory-20261023/functions/0x14074add0.json', 'captures/model-inventory-20261023/functions/0x140b65ea0.json', 'captures/model-inventory-20261023/functions/0x140b65c70.json', 'captures/model-inventory-20261023/functions/0x140b65d50.json']}

- NativeAudioJobSubscription：borrowsregisteredpointers inarray8;subscriptionretainsstate

**范围与限制：**

- Prior uint64/empty-only interpretation ofprefix0/array8 disproved byactualregistrationconsumers; physicalpayload remains24B, ownsbacking only, notsubscriptions.

## NativeAudioSourceInterface

native_interface；{'minimum_access_bytes': 8, 'virtual_contract': {'0': 'deleting destructor(this,flags)', '1': 'prepare(this,int32frames RDX,double rate XMM2)', '2': 'releaseResources(this)', '3': 'render(this,AudioSourceChannelInfo*)'}}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | audio-source operation table* | borrowed concrete class table; abstract prefix only | captures/model-inventory-20261023/functions/0x140e77510.json |

**生命周期：** {'construct': 'concrete source constructor installs primary virtual table', 'retain': 'source holder ownershipflag determines concrete lifetime', 'release': 'holder uses virtualslot0(flags1) only when it owns source', 'invalidation': 'concrete owner disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140e77510.json', 'captures/model-inventory-20261023/functions/0x140e5e4b0.json', 'captures/model-inventory-20261023/functions/0x140e5ee60.json', 'captures/model-inventory-20261023/functions/0x140e5ed20.json']}

- AudioSourceChannelInfo：borrowed render input descriptor

## NativeAudioTrackState

native_class；{'size_bytes': 96, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b5e640.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| lock | 0x0 | NativeCriticalSection | 40B native lock within48B parentstorage | captures/model-inventory-20261023/functions/0x140b57210.json |
| reference_states | 0x30 | JuceArrayHeader<NativeAudioReferenceState*> | owns mainreference entry then each extra;B5A460 producer | captures/model-inventory-20261023/functions/0x140b57210.json |
| session | 0x40 | NativeAudioSession* | borrowed | captures/model-inventory-20261023/functions/0x140b57210.json |
| engine | 0x48 | native engine* | borrowed constructorinput | captures/model-inventory-20261023/functions/0x140b57210.json |
| track | 0x50 | Track* | borrowed constructorinput | captures/model-inventory-20261023/functions/0x140b57210.json |
| value88 | 0x58 | uint64 bits | ctor0; no semanticrole inferred | captures/model-inventory-20261023/functions/0x140b57210.json |

**生命周期：** {'construct': 'B57210 initializes lock/header, builds720B state for embeddedmain then each extra reference underlock', 'retain': 'Session owns this96B allocation and reference-state array', 'release': '748600 removes eachtrackstate, calls7486B0(reference_states), destroys lock thenfrees96B state; frees outerpointerbacking', 'invalidation': 'Containing session replacement/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b57210.json', 'captures/model-inventory-20261023/functions/0x140748600.json', 'captures/model-inventory-20261023/functions/0x140b5e640.json', 'captures/model-inventory-20261023/functions/0x1407486b0.json']}

- NativeAudioSession：owned in session.track_states; borrows session
- Track：borrows source track
- NativeAudioReferenceState：owns reference-state array+48

## NativeAudioTransport

native_class；224-byte polymorphic transport allocatedB3E630; ctorE77870; primaryvt1415B8650, secondary+8 vt1415B8E20

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| reader | 0x58 | AudioReaderWrapper* | borrowed; separately owned by SourceTrackRecord | captures/model-inventory-20261023/functions/0x140e77510.json |
| resampler | 0x60 | PlaybackAudioWrapper* | owned optional488-byte wrapper; source ownership flag0 | captures/model-inventory-20261023/functions/0x140e77510.json |
| read_ahead | 0x68 | NativeAudioReadAhead* | owned optional656-byte object | captures/model-inventory-20261023/functions/0x140e77510.json |
| input | 0x70 | native audio interface* | alias to reader or read_ahead | captures/model-inventory-20261023/functions/0x140e77510.json |
| output | 0x78 | native audio interface* | alias to resampler or input | captures/model-inventory-20261023/functions/0x140e77510.json |
| lock | 0x80 | NativeCriticalSection | initialized by imported lock constructor; parent reserves48-byte slot; known Win32access40B, tail8 unexplained | captures/model-inventory-20261023/functions/0x140e77510.json |
| valueB0 | 0xb0 | uint32 bits | ctor1065353216; numerical type unresolved | captures/model-inventory-20261023/functions/0x140e77510.json |
| valueB4 | 0xb4 | uint32 bits | ctor1065353216; numerical type unresolved | captures/model-inventory-20261023/functions/0x140e77510.json |
| playing | 0xb8 | uint8 | E77380 underlock sets1 when outputnonNULL; triggers pending-flag async notification if observerflag80 | captures/model-inventory-20261023/functions/0x140e77510.json |
| stopped | 0xb9 | uint8 | ctor1;E77380 clears0 underlock | captures/model-inventory-20261023/functions/0x140e77510.json |
| output_rate | 0xc0 | double | ctor44100; resampler ratio source_rate/output_rate | captures/model-inventory-20261023/functions/0x140e77510.json |
| source_rate | 0xc8 | double | configuration argument | captures/model-inventory-20261023/functions/0x140e77510.json |
| block_size | 0xd0 | int32 | ctor128 | captures/model-inventory-20261023/functions/0x140e77510.json |
| read_ahead_size | 0xd4 | int32 | configuration argument | captures/model-inventory-20261023/functions/0x140e77510.json |
| prepared | 0xd8 | uint8 | ctor0; determines output init callback | captures/model-inventory-20261023/functions/0x140e77510.json |
| change_broadcaster | 0x8 | NativeChangeBroadcaster | secondary80-byte base; independent owned listener/message state | captures/model-inventory-20261023/functions/0x140e77870.json |

**生命周期：** {'construct': 'B3E630 allocates224, E77870, configuresE77510(readerwrapper,readAhead65536-or0,thread-orNULL,sourceRate)', 'retain': 'E77510 stores borrowed reader; optional read-ahead object and resampler owned separately. Reconfiguration releases old output via virtual slot2, then deletes old read-ahead and resampler; reader is not deleted here.', 'release': '7C3B00 invokesE6D3E0 then optionally frees224B. E6D3E0 disconnects throughE77510(NULL), releases output underlock+80, clears preparedflag, destroys lock, clears/disposes unlocked listenerstate+28 via813FE0, then8104F0 cancels async message pendingflag and releases its native ref. Borrowed reader is not deleted; shared listener payloads use strong/weak control counts.;813FE0 first calls813F70 then releases two shared owners at+30/+40; 8104F0 clears weak-reference block flag+18 with interlocked exchange and releases its native refcount+8, freeing on last reference;813F70 when phase+48==2 clears observer array count/storage/capacity and clears DWORD+4 of each pointer-vector entry before owners release', 'invalidation': 'track source replacement/streamdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b3e630.json', 'captures/model-inventory-20261023/functions/0x140741f90.json', 'captures/model-inventory-20261023/functions/0x140e77870.json', 'captures/model-inventory-20261023/functions/0x140e77510.json', 'captures/model-inventory-20261023/functions/0x140f50c10.json', 'captures/model-inventory-20261023/functions/0x1407c3b00.json', 'captures/model-inventory-20261023/functions/0x140e6d3e0.json', 'captures/model-inventory-20261023/functions/0x1408104f0.json', 'captures/model-inventory-20261023/functions/0x140813fe0.json', 'captures/model-inventory-20261023/functions/0x140813f70.json', 'captures/model-inventory-20261023/functions/0x140e77380.json']}

- NativeAudioReadAhead：optional owned pointer+68
- NativeChangeBroadcaster：inherits secondary80-byte base at+8
- NativeCriticalSection：inline synchronization storage at(128,)

**范围与限制：**

- Broadcaster uses generic40B NativeListenerListState ownerABI; listener-family specializedRTTI is not asserted equal to ValueTree. NativeCriticalSection retains known40Baccess/48Bparentreservation distinction.

## NativeAudioValidityBitset

native_class；{'size_bytes': 32, 'applicability': 'caller-owned value32B;nativevector<uint32>24B pluslogicalbitcount64'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| words | 0x0 | native vector<uint32>24B | owns contiguous4B bitwords;wordindex=bit>>5,mask=1<<(bit&31) | captures/model-inventory-20261023/functions/0x140b41e00.json |
| bit_count | 0x18 | uint64 | logicalbits;B41E00 comparesfullwidth,740B10 resizes insert/remove bitranges | captures/model-inventory-20261023/functions/0x140740b10.json |

**生命周期：** {'construct': 'B3B5D0 constructs/moves32B result;emptyresult allzero', 'retain': 'B41E00 copiesbits underrecursiveLock80 intoexistingbitset;resize740B10 uses fillflag, no elementowners', 'release': '7035C0 freeswordvectorbacking; scalarbitcount has no independentresource', 'invalidation': 'owningstackvalue orreferencebase disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b3b5d0.json', 'captures/model-inventory-20261023/functions/0x140b41e00.json', 'captures/model-inventory-20261023/functions/0x140740b10.json', 'captures/model-inventory-20261023/functions/0x1407035c0.json']}

- NativeAudioReferenceBase：bitset view atbase+456 combineswords456 withbit_count480

## NativeAudioWorker

native_class；native worker vt1415C3B48; two in-place instances:14191D0F0(_SVTH26) and14191CE28(_SVTH25); identical constructor/member layout

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| callback_lock | 0x218 | NativeCriticalSection | held while removing currently executing client; parent reserves48-byte slot; known Win32access40B, tail8 unexplained | captures/model-inventory-20261023/functions/0x140f43ba0.json |
| list_lock | 0x248 | NativeCriticalSection | guards client list and current client check; parent reserves48-byte slot; known Win32access40B, tail8 unexplained | captures/model-inventory-20261023/functions/0x140f43ba0.json |
| clients | 0x278 | NativeTimeSliceClient** | owns pointerbacking; eachclient borrowed | captures/model-inventory-20261023/functions/0x140f43ba0.json |
| current_client | 0x288 | NativeTimeSliceClient* | borrowed activecallback target; unregister fences callback_lock | captures/model-inventory-20261023/functions/0x140f43ba0.json |
| clients_capacity | 0x280 | int32 | native pointer-array capacity | captures/model-inventory-20261023/functions/0x1411f1b10.json |
| clients_count | 0x284 | int32 | destructor clears0 before freeing backingallocation | captures/model-inventory-20261023/functions/0x1411f1b10.json |
| thread | 0x0 | NativeThread | inherited536B thread/event/listener state | captures/model-inventory-20261023/functions/0x1406f3730.json |

**生命周期：** {'construct': '6F3730 calls F3C330(global,name=_SVTH26,flag0), installs derived vtable1415C3B48, initializes locks+218/+248 and empty client array/current pointer', 'retain': 'read-ahead borrows worker; worker list does not own client;F43C60 underlist_lock584 setsclientdeadline8, duplicate-checks, grows8B pointerarray632, appends borrowedclient, signals inheritedevent312', 'release': '11F1B10 callsF3C130(worker,2000), clears count/frees clients storage, destroys both derived locks; installs basevt1415C55A8, optionally calls F3C130(timeout-1), destroys listener state+1F0/base lock+60, releases thread_name;F3C130 under base lock+60 sets exit_requested+1ED, calls809670(listenerstate+1F0) and F3AE70(synchronizationstate+138), optionally waitsF39750; if handle remains it calls native force-termination import then clears threadhandle/id', 'invalidation': 'worker owner disposal; list removal fences active callback', 'evidence': ['captures/model-inventory-20261023/functions/0x140f43ba0.json', 'captures/model-inventory-20261023/functions/0x1406f3730.json', 'captures/model-inventory-20261023/functions/0x1411f1b10.json', 'captures/model-inventory-20261023/functions/0x140f3c330.json', 'captures/model-inventory-20261023/functions/0x140f3c130.json', 'captures/model-inventory-20261023/functions/0x1406f3350.json', 'captures/model-inventory-20261023/functions/0x1411f1730.json']}

- NativeThread：inherits536-byte base at+0
- NativeCriticalSection：inline synchronization storage at(536, 584)

## NativeAudioWriterWriteView

owned_polymorphic_access_contract；{'minimum_access_bytes': 25, 'applicability': 'owned polymorphic writer selected common writecontract; concrete formatallocation not asserted'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native writer table* | slot0 deletingdestructor; slot1 writes borrowed planar int32/float32 arrays | captures/model-inventory-20261023/functions/0x140ec3f30.json |
| floating_point_data | 0x18 | uint8 boolean | EC3F30 nonzero forwards floatplanes; zero convertsfloat32 toint32 temporary planes | captures/model-inventory-20261023/functions/0x140ec3f30.json |

**生命周期：** {'construct': 'B54D60 format.slot14 factoryreturns ownedwriter; callerdeletesoutputstream iffactoryfails, doesnotdeleteit onsuccess', 'retain': 'EC3F30 borrows inputplanes;nonpositive framecount succeeds; integerpath owns/frees temporary2048B pointerarray plus aligned16384B samples, writeschunks via slot1', 'release': '70FA00 virtual-deletes writers via slot0 then arraycaller freesbacking', 'invalidation': 'task completion/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140ec3f30.json', 'captures/model-inventory-20261023/functions/0x140b54d60.json', 'captures/model-inventory-20261023/functions/0x140b53fb0.json']}

- NativeAudioRenderTask：owns writerarray951472; completion destroyswriters

**范围与限制：**

- Selected sharedflag/slotwrite/deleting-destructor contract only; concrete format-specific encoding storage and outputstream internals are not asserted. Task ignores writefailure; caller completion is not proof successful output.

## NativeBackendAvailabilityState

native_class；{'storage_extent_bytes': 456, 'minimum_access_bytes': 456, 'applicability': 'embeddedbackend+88 selected member/ownercontract; no standaloneallocationassertion'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| timeout | 0x0 | int32 | D93D40 usesastimedwait duration;B463C0 viewreadsbackend88 | captures/model-inventory-20261023/functions/0x140d93d40.json |
| lock | 0x8 | WindowsCriticalSection | 40B OSresource;nextlock56 leavesparent-reservedbytesuninterpreted | captures/model-inventory-20261023/functions/0x140d93f20.json |
| resize_lock | 0x38 | WindowsCriticalSection | second40B OSresource;D93F20 deletesbeforelock8 | captures/model-inventory-20261023/functions/0x140d93f20.json |
| changed | 0x68 | NativeWaitableEvent | embedded168B;D93D40 signalsafterresize | captures/model-inventory-20261023/functions/0x140d93d40.json |
| quiescent | 0x110 | NativeWaitableEvent | embedded168B;resizewaitsfornonquiescentrecords withtimeout0 | captures/model-inventory-20261023/functions/0x140d93d40.json |
| records | 0x1b8 | JuceArrayHeader<NativeAudioBlockReadState*> | owns8B allocationsandpointerbacking;D93D40 grows/79E800 compacts andrawdeletesremoved suffix | captures/model-inventory-20261023/functions/0x14079e800.json |

**生命周期：** {'construct': 'D93D40 growswithseparateoperator_new8 zeroQWORDrecords;parentbackendconstructsstate', 'retain': 'Shrinkwaitsforrecord.state4==0 andcount0<=0,marksstate4=1 before79E800 compaction/removal;readerretainscountunderlock8', 'release': 'D93F20 raw-freesallremainingrecords/backing,deleteslocks56/8;79E800 raw-freesremovedrecords andtemporarypointerbuffer', 'invalidation': 'backenddisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140d93d40.json', 'captures/model-inventory-20261023/functions/0x140d93f20.json', 'captures/model-inventory-20261023/functions/0x14079e800.json', 'captures/model-inventory-20261023/functions/0x140b463c0.json']}

- NativeWaitableEvent：embedded104/272 exact168B
- NativeAudioBlockReadState：ownsarray440 records;8Ballocationproven

## NativeBackendThreadNode

native_class；{'minimum_access_bytes': 40, 'applicability': 'selectedtree-node ownerview; no standaloneallocationstrideassertion'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| left | 0x0 | NativeBackendThreadNode* | treeinternalnonowninglink | captures/model-inventory-20261023/functions/0x140710820.json |
| parent | 0x8 | NativeBackendThreadNode* | treeinternalnonowninglink | captures/model-inventory-20261023/functions/0x140d94cd0.json |
| right | 0x10 | NativeBackendThreadNode* | treeinternalnonowninglink | captures/model-inventory-20261023/functions/0x140710820.json |
| nil | 0x19 | uint8 | sentinelmarker;subtreecleanupstopswhennonzero | captures/model-inventory-20261023/functions/0x140710820.json |
| thread | 0x20 | NativeThread* | borrowedpayload;observer signalsdefault_event312/removeslistenerfrom496;neverdeletesthread | captures/model-inventory-20261023/functions/0x140d94cd0.json |

**生命周期：** {'construct': 'Externallypopulatedobserver-ownedtree', 'retain': 'nodes/sentinelownedbyobserver;NativeThread payloadborrowed', 'release': '79EA80/710820 recursivelyfreenodes/sentinel withoutpayloaddelete', 'invalidation': 'observerdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140d94cd0.json', 'captures/model-inventory-20261023/functions/0x14079ea80.json', 'captures/model-inventory-20261023/functions/0x140710820.json']}

- NativeThread：borrowsregisteredthread32

## NativeBackendThreadObserver

native_class；{'storage_extent_bytes': 72, 'minimum_access_bytes': 64, 'vtable': '0x1415B5528', 'applicability': 'parentbackend568..639 reservation;headerword64 notconsumed byselectedcleanup'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native observer table* | D94CD0 installs1415B5528 | captures/model-inventory-20261023/functions/0x140d94cd0.json |
| lock | 0x8 | WindowsCriticalSection | 40B OSstate;unaccessed48..55 nottypedmembers | captures/model-inventory-20261023/functions/0x140d94cd0.json |
| tree_head | 0x38 | NativeBackendThreadNode* | ownsnodegraph/sentinel;payloadthreadpointersborrowed | captures/model-inventory-20261023/functions/0x14079ea80.json |

**生命周期：** {'construct': 'Backendembeds72B reservation;selectedcleanuprevealsfirst64B access', 'retain': 'D94CD0 locks,signals eachthread.event312 andunregistersborrowedthis fromthread.listeners496', 'release': '79EA80/710820 rawfreenodes/sentinel only;D94CD0 deleteslock8', 'invalidation': 'backenddisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140d94cd0.json', 'captures/model-inventory-20261023/functions/0x14079ea80.json', 'captures/model-inventory-20261023/functions/0x140710820.json']}

- NativeBackendThreadNode：ownshead/nodegraph56
- NativeThread：borrowsnodepayloadthreads;usesexistingsharedNativeThreadmodel

## NativeBasicIos

native ostream virtual-base state; offsets relative to adjusted ios；{'minimum_access_bytes': 89}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | native ios operation table | static | captures/model-inventory-20261023/functions/0x140808840.json |
| registration_index | 0x8 | uint64 | nonzero indexes signed-byte shared teardown count1419160C0 | captures/model-inventory-20261023/functions/0x1409e8260.json |
| state_bits | 0x10 | int32 | inline | captures/model-inventory-20261023/functions/0x14076fd30.json; captures/model-inventory-20261023/functions/0x14074c4c0.json |
| exception_mask | 0x14 | int32 | inline | captures/model-inventory-20261023/functions/0x14076fd30.json |
| format_flags | 0x18 | int32 initialized513 | inline | captures/model-inventory-20261023/functions/0x14076fd30.json |
| precision | 0x20 | int64 initialized6 | inline | captures/model-inventory-20261023/functions/0x14076fd30.json |
| width | 0x28 | int64 initialized0 | inline; text write resets to0 | captures/model-inventory-20261023/functions/0x14076fd30.json; captures/model-inventory-20261023/functions/0x14074c4c0.json |
| extensions | 0x30 | NativeIosExtensionNode* or NULL | owned linked list | captures/model-inventory-20261023/functions/0x1409e82d8.json |
| callbacks | 0x38 | NativeIosCallbackNode* or NULL | owned linked list | captures/model-inventory-20261023/functions/0x1409e82d8.json |
| locale_owner | 0x40 | NativeLocaleHolder* | owned16B holder; retains native locale implementation | captures/model-inventory-20261023/functions/0x14076fd30.json |
| stream_buffer | 0x48 | NativeFileBuffer* | borrowed from static ostream construction | captures/model-inventory-20261023/functions/0x14076fd30.json |
| tied_stream | 0x50 | NativeOutputStream* or NULL | borrowed; flushed before writes | captures/model-inventory-20261023/functions/0x14074c4c0.json |
| fill_character | 0x58 | uint8 initially space | inline | captures/model-inventory-20261023/functions/0x14076fd30.json |

**生命周期：** {'construct': '76FD30 initializes state and allocates16B locale holder, binds buffer, sets fill', 'retain': 'enclosing static output stream owns this base', 'release': '9E8260 decrements registration count when indexed; final cleanup invokes callbacks(event0,ios,index), frees both24B lists, releases locale implementation and frees16B holder', 'invalidation': 'owner teardown; field offsets are relative to adjusted virtual base, not complete ostream', 'evidence': ['captures/model-inventory-20261023/functions/0x14076fd30.json', 'captures/model-inventory-20261023/functions/0x14074c4c0.json', 'captures/model-inventory-20261023/functions/0x1409e8260.json', 'captures/model-inventory-20261023/functions/0x1409e82d8.json']}

- NativeFileBuffer：borrowed output transport
- NativeIosExtensionNode：owned teardown dependency
- NativeIosCallbackNode：owned teardown dependency
- NativeLocaleHolder：owned teardown dependency

## NativeBinaryBlock

native16B binary Var payload with independently copied bytes；{'allocation_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| data | 0x0 | uint8* | owned allocation, NULL for zero size | captures/model-inventory-20261023/functions/0x140f3ea00.json |
| size | 0x8 | uint64 byte count | inline | captures/model-inventory-20261023/functions/0x140f3ea00.json |

**生命周期：** {'construct': 'BINARY tag1415C0D40;7FE540 allocates16B block,F3EA00 allocates/copies exact byte count', 'retain': 'tag+60 copies independent block and bytes; no reference counter', 'release': '75BFF0 frees data then block; tag+48 only borrows pointer via701470', 'invalidation': 'owning Var cleanup; cloning produces separate allocation', 'evidence': ['captures/model-inventory-20261023/functions/0x1407fe540.json', 'captures/model-inventory-20261023/functions/0x140f3ea00.json', 'captures/model-inventory-20261023/functions/0x14075bff0.json']}


## NativeCachedAudioBackendView

selected_backend_layout_view；{'minimum_access_bytes': 816, 'vtable': '0x141595780', 'rtti': 'z4Ki13nsey66pEiSMj90YXFE', 'applicability': 'selected RTTI-narrowed backend member/owner view; whole allocation and DSPimplementation not asserted', 'nominal_deleting_size_bytes': 824}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| metadata_int24 | 0x18 | int32 | B5C7D0 passesbackendDWORD24 tocachemetadatawriter | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| metadata_int28 | 0x1c | int32 | B5C7D0 passesbackendDWORD28 tocachemetadatawriter | captures/model-inventory-20261023/functions/0x140b5c7d0.json |
| text736 | 0x2e0 | JuceString | owned referencecounted member;740780 releases | captures/model-inventory-20261023/functions/0x140740780.json |
| text744 | 0x2e8 | JuceString | owned referencecounted member;740780 releases | captures/model-inventory-20261023/functions/0x140740780.json |
| cache_version | 0x2f0 | uint64 | B5A460 storesg_meta INT64-derivedvalue;B5C7D0 updatesunderlock776 whenrequestversion isnewer | captures/model-inventory-20261023/functions/0x140b5a460.json |
| database | 0x2f8 | ComputedPersistentDatabase* | owns416B lazydatabase;B3C700 alloc/replace,740780->73DC30 closes/frees | captures/model-inventory-20261023/functions/0x140b3c700.json |
| cache_path | 0x300 | JuceString | owned referencecounted cachepath;B3C700 opensdatabase;740780 releases | captures/model-inventory-20261023/functions/0x140740780.json |
| cache_lock | 0x308 | WindowsCriticalSection | 40B OS-managedstate;B3B5D0/B5C7D0 lock,740780 deletes | captures/model-inventory-20261023/functions/0x140740780.json |
| vtable | 0x0 | native backend table* | primary141595780;740780 deletingentry | captures/model-inventory-20261023/functions/0x140740780.json |
| lifetime | 0x8 | NativeWeakPtr | weakcontrol16 releasedlast byB4B340 | captures/model-inventory-20261023/functions/0x140b4b340.json |
| lock | 0x28 | WindowsCriticalSection | B4B340 enters/leavesaroundavailability shrink,then deletes | captures/model-inventory-20261023/functions/0x140b4b340.json |
| availability | 0x58 | NativeBackendAvailabilityState | embedded456B selectedstate/ownercontract | captures/model-inventory-20261023/functions/0x140d93f20.json |
| slots | 0x220 | JuceArrayHeader<uint8> | ownsBYTEbacking;744C60 writesdata[index] orappendsONE BYTE whenindex>=count;B4B340 clearscount/freesbacking,no pointees | captures/model-inventory-20261023/functions/0x140b4b340.json |
| slots_lock | 0x230 | atomic int32 | B4A7E0 CAS/exchange gates slotindexcleanup | captures/model-inventory-20261023/functions/0x140b4a7e0.json |
| thread_observer | 0x238 | NativeBackendThreadObserver | embedded72B reservation;ownsnodegraph,borrowsthreads | captures/model-inventory-20261023/functions/0x140d94cd0.json |
| observer_lock | 0x280 | WindowsCriticalSection | OSresource deletedbyB4B340 | captures/model-inventory-20261023/functions/0x140b4b340.json |
| listeners | 0x2b0 | NativeListenerListState | exact40B genericshared-ownerlist;71B880 disposal | captures/model-inventory-20261023/functions/0x14071b880.json |
| text728 | 0x2d8 | JuceString | ownedreferencecountedString;B4B340 releases | captures/model-inventory-20261023/functions/0x140b4b340.json |

**生命周期：** {'construct': 'B3C700 lazilyallocates416B database from nonemptycachepath andopens viaD997E0;openfailure replacesownerNULL/disposesresource', 'retain': 'B3B5D0 locks776 and reads validity_map throughdatabase, returns32B bitset;B4E2B0 reads g_meta intoVar tree andnumericoutputs', 'release': '740780 optionallyflushesdatabase760, B3C2F0 iteratescachekeys/usesowned32B iterator thencloses/resetsdatabase, deleteslock776,releasespath768,73DC30 databaseowner,releases744/736;B4B340 shrinksavailabilityto0,releasesString728/listeners688/lock640/observer568/slotbacking544/availability88/lock40,finallyweakcontrol16;optionalrawdelete', 'invalidation': 'referencebackend laststrong release', 'evidence': ['captures/model-inventory-20261023/functions/0x140b5a460.json', 'captures/model-inventory-20261023/functions/0x140b3c700.json', 'captures/model-inventory-20261023/functions/0x140b3b5d0.json', 'captures/model-inventory-20261023/functions/0x140b4e2b0.json', 'captures/model-inventory-20261023/functions/0x140b5c7d0.json', 'captures/model-inventory-20261023/functions/0x140740780.json', 'captures/model-inventory-20261023/functions/0x14073dc30.json', 'captures/model-inventory-20261023/functions/0x140b3c2f0.json', 'captures/model-inventory-20261023/functions/0x140b4b340.json', 'captures/model-inventory-20261023/functions/0x140d93d40.json', 'captures/model-inventory-20261023/functions/0x140d93f20.json', 'captures/model-inventory-20261023/functions/0x140d94cd0.json', 'captures/model-inventory-20261023/functions/0x14071b880.json', 'captures/model-inventory-20261023/functions/0x14079e800.json', 'captures/model-inventory-20261023/functions/0x14079ea80.json', 'captures/model-inventory-20261023/functions/0x140710820.json', 'captures/model-inventory-20261023/functions/0x140744c60.json']}

- ComputedPersistentDatabase：owns database760;exact416B existingtype
- NativeAudioValidityBitset：B3B5D0 returnsowned32B snapshot
- NativeAudioBackendReadView：RTTI-narrowed selected cachefamily supplementscommon selectedreadcontract; no wholeclass sizeof claim
- NativeBackendAvailabilityState：owns/embeds88
- NativeBackendThreadObserver：owns/embeds568
- NativeListenerListState：embeds688;71B880 genericownerdisposal
- NativeCachedDatabaseKeyIterator：B3C2F0 owns32B temporary for database key scan and disposes it before closing database; temporary key strings are separately caller-owned

**范围与限制：**

- 740780 sizeddelete argument824 isnotindependentfactoryallocationproof; selectedminimumaccess remains816. Unaccessedtail816..823 isnottyped. NativeBackendThreadObserver header64 andnode.color24 areunconsumedhere. No backendprocessingalgorithm orwholeclasssizeof claim.

## NativeCachedDatabaseKeyIterator

native_temporary；{'allocation_bytes': 32, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b3c2f0.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| database | 0x0 | ComputedPersistentDatabase* | borrowed from cached backend760; iterator does not release database | captures/model-inventory-20261023/functions/0x140b3c2f0.json |
| cursor | 0x8 | opaque native database cursor* or NULL | owned conditionally: D98E10 allocates392 or888 bytes through A16270, initializes with A527C0; D988C0 unlinks and raw-frees only when cursor+8 isNULL, then always clears this slot | captures/model-inventory-20261023/functions/0x140d988c0.json |
| transaction | 0x10 | opaque native database transaction* or NULL | owned acquisition from A5A180; D988C0 optionally calls A59DC0 when handle+8 nonNULL, then A59E00(handle,0x200022), clears slot; same failure cleanup in D98E10 | captures/model-inventory-20261023/functions/0x140d98e10.json |
| valid | 0x18 | uint8 | D98E10 first-position result and D98C50 next-position result; D98CE0 requires valid and cursor before producing copied key | captures/model-inventory-20261023/functions/0x140d98c50.json |

**生命周期：** {'construct': 'B3C2F0 allocates32B, stores borrowed database0, clears8/16 and valid24; D98E10 initializes first position and returns AL boolean', 'retain': 'Not copyable/retained by observed path; cursor and transaction are opaque internal database handles, not shared_ptr or native model wrappers', 'release': 'B3C2F0 calls D988C0 then frees32B iterator on normal success/end/failure branches; database owner is separate', 'invalidation': 'D98C50 advances with native operation8; updates valid24. D98CE0 returns AL success and copies current key, never transfers cursor/page storage', 'evidence': ['captures/model-inventory-20261023/functions/0x140b3c2f0.json', 'captures/model-inventory-20261023/functions/0x140d988c0.json', 'captures/model-inventory-20261023/functions/0x140d98e10.json', 'captures/model-inventory-20261023/functions/0x140d98ce0.json', 'captures/model-inventory-20261023/functions/0x140d98c50.json']}

- ComputedPersistentDatabase：borrows backend database during synchronous key scan; iterator is disposed before backend closes/releases database
- NativeStdString：D98CE0 writes copied current key to caller-owned32B string via701380; B3C2F0 disposes key and prefix temporaries by their heap/inline string capacity

**范围与限制：**

- Bytes25..31 are not accessed by selected scan; no asserted padding meaning. Database cursor/page/tree algorithm and all general transaction semantics are outside this handle contract; observed392/888B allocation sizes do not describe a reusable cursor struct.

## NativeCallableHolder

native METHOD Var payload; small-buffer callable holder；{'size_bytes': 64, 'move_contract': '70FF90 requires destination ownership prepared by caller: inline source invokes slot1(source,destination), destroys old inline target with flag0 then clears source56; heap target pointer transfers directly and source56=NULL; NULL source performs no destination write', 'family_scope': 'MethodClosureOperations covers exact275 registered methods; TimerFunctionTargetOperations separately covers timeout target. No universal clone-size/allocation ABI inferred.', 'correction': 'Old name LuaUserdataFactory_alloc64 is disproved: this function does not call Lua or accept lua_State.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| inline_storage | 0x0 | byte[56] | inline target when clone returns holder address | captures/model-inventory-20261023/functions/0x140f360e0.json |
| target | 0x38 | type-erased callable target* | inline or separate owned allocation | captures/model-inventory-20261023/functions/0x140f360e0.json |

**生命周期：** {'construct': 'F360E0 allocates64B, clones callable into holder, inserts METHOD Var tag1415C0DD0 into dictionary', 'retain': 'METHOD copy7FE6A0 allocates a separate64B holder and clones target; not refcounting', 'release': '7FE650 always frees nonNULL holder after slot4 target destruction and target56=NULL; 7FE790 frees holder only when its incoming flag bit0 set; target delete flag is independently target!=holder', 'invalidation': 'holder destruction; any environment borrowed by target remains separately governed', 'evidence': ['captures/model-inventory-20261023/functions/0x140f360e0.json', 'captures/model-inventory-20261023/functions/0x1407fe6a0.json', 'captures/model-inventory-20261023/functions/0x1407fe650.json', 'captures/model-inventory-20261023/functions/0x1407fe790.json', 'captures/model-inventory-20261023/functions/0x14070ff90.json']}

- MethodClosure：registered native methods use this callable target
- TimerFunctionTargetOperations：selected timeout target concrete operation table

## NativeChangeBroadcastUpdater

embedded_value；24-byte embedded callback; vtable1415C79F0; callbackF4DC30

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| async_update | 0x0 | NativeAsyncUpdateState | embedded16-byte async message owner | captures/model-inventory-20261023/functions/0x140e77870.json |
| owner | 0x10 | NativeChangeBroadcaster* | borrowed containingowner;F4DC30 supplies it as sender to unlockedlistenerdispatch | captures/model-inventory-20261023/functions/0x140f4dc30.json |

**生命周期：** {'construct': 'E77870 callsF50C10 onupdater then stores ownerbackpointer', 'retain': 'embedded owner holds message; backpointer has no independent retain', 'release': '8104F0 cancels pending flag before releasing message reference', 'invalidation': 'containing broadcaster disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140e77870.json', 'captures/model-inventory-20261023/functions/0x140f4dc30.json', 'captures/model-inventory-20261023/functions/0x1408104f0.json']}

- NativeAsyncUpdateState：base at+0
- NativeChangeBroadcaster：borrowed backpointer+10

## NativeChangeBroadcaster

native_base；80-byte transport secondarybase+8; basevt1415C7718; JUCE ChangeBroadcaster declaration/layout match

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | deleting-destructor table* | derivedtransport uses1415B8E20 | captures/model-inventory-20261023/functions/0x140e77870.json |
| updater | 0x8 | NativeChangeBroadcastUpdater | embedded24-byte callback owner | captures/model-inventory-20261023/functions/0x140e77870.json |
| listeners | 0x20 | NativeListenerListState | embedded40-byte unlocked list specialization | captures/model-inventory-20261023/functions/0x140e77870.json |
| any_listeners | 0x48 | atomic uint8 boolean | ctor0;triggerE77380 checks before pendingCAS/post | captures/model-inventory-20261023/functions/0x140e77380.json |

**生命周期：** {'construct': 'E77870 inlines broadcaster initialization; updater.owner=this,list state empty,any_listeners0', 'retain': 'owns updater message and listener-state shared payloads; registered listeners borrowed;F50F00 checks any_listeners, atomically sets message.pending0->1, posts throughF50920, and restores pending0 on failed post', 'release': 'E6D3E0 clears/disposes list via813FE0 then cancels/releases updater via8104F0', 'invalidation': 'containing native transport disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140e77870.json', 'captures/model-inventory-20261023/functions/0x140e77380.json', 'captures/model-inventory-20261023/functions/0x140e6d3e0.json', 'captures/model-inventory-20261023/functions/0x140f4dc30.json', 'captures/model-inventory-20261023/functions/0x140814150.json']}

- NativeChangeBroadcastUpdater：embedded at+8
- NativeListenerListState：embedded unlocked specialization+20

**范围与限制：**

- Uses generic unlocked NativeListenerListState owner ABI; producer/RTTI specialization table identity is listener-family dependent, not asserted equal to ValueTree.

## NativeCodecFacet

selected16B conversion facet；{'size_bytes': 16, 'table_scope': '141331B48 bounded10-slot prefix; not assertion of complete tablelength', 'selected_operations': {3: '70C550 returns byte1; 98ACA0 therefore leaves codec104 NULL for this exact facet', 4: '713A90 returns int32 1', 5: '713A90 returns int32 1', 6: '98A580 copies input/output begin pointers into next outputs and returns3', 7: '98A580 same conversion default', 8: '98A570 copies begin pointer into next output and returns3', 9: '98A550 limits requested count by input range and INT32_MAX'}, 'operation_evidence': ['captures/model-inventory-20261023/functions/0x14070c550.json', 'captures/model-inventory-20261023/functions/0x140713a90.json', 'captures/model-inventory-20261023/functions/0x14098a580.json', 'captures/model-inventory-20261023/functions/0x14098a570.json', 'captures/model-inventory-20261023/functions/0x14098a550.json']}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | table141331B48* | static virtual conversion API | captures/model-inventory-20261023/functions/0x14098b860.json |
| references | 0x8 | atomic int32 | initialized0; cache retains via virtualslot8 | captures/model-inventory-20261023/functions/0x14098b860.json; captures/model-inventory-20261023/functions/0x14098a380.json |

**生命周期：** {'construct': 'selected native construction', 'retain': 'native owner protocol; no SDK ownership', 'release': 'Global cache exit1411FAA9C releases each facet via virtualslot16, invokes deleting slot0(flags1) if returned, frees16B cache nodes; selected74E0A0 destructor only resetsvptr and optionally frees', 'invalidation': 'last owning native lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x14098b860.json', 'captures/model-inventory-20261023/functions/0x14098a380.json', 'captures/model-inventory-20261023/functions/0x14098aca0.json', 'captures/model-inventory-20261023/functions/0x14098ad20.json']}

- NativeFacetCacheNode：reverse cache-registration and lifetime support; facet does not own the node

## NativeCriticalSection

platform_storage；{'storage_extent_bytes': 48, 'minimum_access_bytes': 40, 'applicability': 'parent slots reserve48B; this is not standalone C++ sizeof proof', 'unassigned_tail': 'bytes40..47 unexplained; not asserted padding', 'source_comparison': 'JUCE7.0.12 CriticalSection uses aligned_storage<44,8>; linkedversion not established'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| native_state | 0x0 | WindowsCriticalSection | native Initialize/Enter/Leave/Delete calls own OS synchronization resources; tailbytes40..47 not decoded | sdk/backend/live/sv_layout.h:2493 |

**生命周期：** {'construct': 'native import initializes parent-provided storage; independent import identity recorded inlayout header', 'retain': 'inline parent storage; lock resource lifetime separate from native heap ownership', 'release': 'matching native delete-critical-section import during parent cleanup', 'invalidation': 'parent disposal after callback/list synchronization', 'evidence': ['sdk/backend/live/sv_layout.h:2493', 'captures/model-inventory-20261023/functions/0x140f3c330.json', 'captures/model-inventory-20261023/functions/0x140e77870.json', 'captures/model-inventory-20261023/functions/0x140e77510.json', 'captures/model-inventory-20261023/functions/0x14080af70.json']}

- WindowsCriticalSection：known40B platform state inside48B parent reservation; tail8 remains unassigned

**范围与限制：**

- Parent-reserved tailbytes40..47 have no independently proven role; no standalone wrapper allocation/sizeof evidence.

## NativeCrtFile

native88B stdio FILE state consumed by print writes；{'limitations': ['Bytes36..39 are unaccessed in selected paths; no independent field inferred.', 'Static FILE index1 snapshot is not proof of current descriptor or output delivery.'], 'correction': 'Full A1705C/A17068 instructions addRCX,48 before RtlEnter/LeaveCriticalSection import tailcall; pseudocode JUMPOUT had omitted this setup.', 'size_bytes': 88}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| current | 0x0 | uint8* | buffer cursor | captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fwriteBody.json |
| base | 0x8 | uint8* | buffer allocation freed only flags20 bit0x40 under active0x2000 | captures/model-inventory-20261023/functions/0x140a3d264.json |
| remaining | 0x10 | int32 | inline | captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fwriteBody.json |
| flags | 0x14 | uint32 | inline stream flags | captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fwriteBody.json |
| descriptor | 0x18 | int32 file descriptor | index into native descriptor table | captures/model-inventory-20261023/functions/0x140a2abf0.json |
| buffer_size | 0x20 | int32 | inline | captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fwriteBody.json |
| reset_word | 0x1c | uint32 | purpose unknown; zeroed with32 by qwordstore28 | captures/model-inventory-20261023/functions/0x140a3bbb4.json |
| owned_auxiliary | 0x28 | void* or NULL | freed on successful descriptor close; reset clears pointer | captures/model-inventory-20261023/functions/0x140a170f0.json; captures/model-inventory-20261023/functions/0x140a3bbb4.json |
| lock | 0x30 | WindowsCriticalSection | embedded OS synchronization state | captures/model-inventory-20261023/functions/0x140a1705c.json; captures/model-inventory-20261023/functions/0x140a17068.json |

**生命周期：** {'construct': 'native CRT opens/initializes FILE; static print binding still under investigation', 'retain': 'CRT owns FILE and descriptor; bridge does not retain or close it', 'release': 'A17074 locksFILE via importedA1705C, A170F0 flushes, conditionally frees buffer, closes descriptor, frees auxiliary40 on success, resetsFILE viaA3BBB4 then unlocks', 'invalidation': 'close or CRT teardown; write returns bytes/error independent of native Var owner', 'evidence': ['captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fwriteBody.json', 'captures/model-inventory-20261023/functions/0x140a2abf0.json', 'captures/model-inventory-20261023/functions/0x140a16fa4.json', 'captures/model-inventory-20261023/functions/0x140a170f0.json', 'captures/model-inventory-20261023/functions/0x140a17074.json', 'captures/model-inventory-20261023/functions/0x140a3bbb4.json', 'captures/model-inventory-20261023/functions/0x140a3d264.json', 'captures/model-inventory-20261023/functions/0x140a1b894.json']}

- NativeFileDescriptor：descriptor-indexed OS endpoint
- WindowsCriticalSection：inline lock at48

**范围与限制：**

- Bytes36..39 are unaccessed in selected paths; no independent field inferred.
- Static FILE index1 snapshot is not proof of current descriptor or output delivery.

## NativeDeletedModelError

native40B expired-model access error；{'size_bytes': 40}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeScriptError | inline | captures/model-inventory-20261023/functions/0x140bcb7e0.json |
| expected_type | 0x18 | JuceString | owned reference | captures/model-inventory-20261023/functions/0x140bcb7e0.json |
| argument_index | 0x20 | int32; -1 used for receiver | inline | captures/model-inventory-20261023/functions/0x140bcb7e0.json |

**生命周期：** {'construct': 'BCB7E0 formats deleted object/type/index message;table14159A7D8', 'retain': 'three owned Strings', 'release': '7636E0 releases expected_type,then base,then optional allocation', 'invalidation': 'invoker local cleanup; this record owns no raw model pointer', 'evidence': ['captures/model-inventory-20261023/functions/0x1407636e0.json']}

- NativeScriptError：base

## NativeFacetCacheNode

process locale-facet cleanup registration；{'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next | 0x0 | NativeFacetCacheNode* or NULL | owned global141916040 chain | captures/model-inventory-20261023/functions/0x1409e79e0.json |
| facet | 0x8 | NativeCodecFacet* | cache retains facet; node records cleanup target | captures/model-inventory-20261023/functions/0x14098a380.json; captures/model-inventory-20261023/functions/0x1409e79e0.json |

**生命周期：** {'construct': '9E79E0 malloc16B and prepends global141916040', 'retain': '98A380 retains newly cached facet through virtualslot8', 'release': '1411FAA9C pops each node, releases facet through virtualslot16/deleting slot0, frees node', 'invalidation': 'process native static cleanup; ordering against unrelated static owners not asserted', 'evidence': ['captures/model-inventory-20261023/functions/0x1409e79e0.json', 'captures/model-inventory-20261023/functions/0x1411faa9c.json']}

- NativeCodecFacet：registered cache cleanup target

## NativeFileBuffer

native byte stream-buffer selected print consumer layout；{'attachment_contract': '98ADF0 resets localcursors and conversionstate; with nonNULL FILE, A17014 returns addresses FILE+8/base, FILE+0/current, FILE+16/remaining. Both get/put alias slots use these actual FILE fields. FILE stored128; only attachmentmode1 sets close_owned124.', 'limitations': ['Bytes114..115 and125..127 unaccessed in selected construction/destruction/consumers.', 'Static initialization and frozen FILE bytes do not prove current process binding, OS handle or delivery of printed text.'], 'size_bytes': 152}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | stream-buffer operation table* | static | captures/model-inventory-20261023/functions/0x14098bc90.json |
| local_get_base | 0x8 | char* | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| local_put_base | 0x10 | char* | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| get_base_slot | 0x18 | char** | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| put_base_slot | 0x20 | char** | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| local_get_next | 0x28 | char* | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| local_put_next | 0x30 | char* | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| get_next_slot | 0x38 | char** | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| put_next_slot | 0x40 | char** | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| local_get_remaining | 0x48 | int32 | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| local_put_remaining | 0x4c | int32 | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| get_remaining_slot | 0x50 | int32* | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| put_remaining_slot | 0x58 | int32* | local cursor or alias to local/FILE storage; aliases reset on close | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14098aec0.json |
| locale_owner | 0x60 | NativeLocaleHolder* | owned16B holder; independently retained implementation | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x14076f040.json |
| codec_facet | 0x68 | NativeCodecFacet* or NULL | borrowed lookup/cache result; no per-buffer retain/release | captures/model-inventory-20261023/functions/0x14098a380.json; captures/model-inventory-20261023/functions/0x14098aca0.json |
| single_character | 0x70 | uint8 | inline one-character get area | captures/model-inventory-20261023/functions/0x140988ef0.json |
| wrote_some | 0x71 | uint8 | inline conversion finish gate | captures/model-inventory-20261023/functions/0x14098ad20.json |
| conversion_state | 0x74 | opaque8B state; alignment4 | reset from141930440; passed to codec conversion | captures/model-inventory-20261023/functions/0x14098aec0.json; captures/model-inventory-20261023/functions/0x14098ad20.json |
| close_owned | 0x7c | uint8 | nonzero destructor closesFILE; static snapshot0 is not runtime proof | captures/model-inventory-20261023/functions/0x140988ef0.json |
| file | 0x80 | NativeCrtFile* or NULL | boundFILE; close determined by124 | captures/model-inventory-20261023/functions/0x14098aec0.json |
| saved_get_begin | 0x88 | char* | saved get area restored on destruction | captures/model-inventory-20261023/functions/0x140988d10.json |
| saved_get_end | 0x90 | char* | saved get area restored on destruction | captures/model-inventory-20261023/functions/0x140988d10.json |

**生命周期：** {'construct': '7008F0 at initializer slot1411FCBB8 obtains CRT FILE index1 throughA16FA4, constructs static152B filebuf141915F60 with76FAB0, installs vptr141331AC8, attaches FILE through98ADF0(mode0), and registers1411FAA84 for exit. Adjacent later initializer7008C0 constructs ostream borrowing thisbuffer.', 'retain': 'ostream borrows buffer; buffer owns locale holder, borrows codec facet, conditionally ownsFILE close', 'release': 'Registered1411FAA84 tail-calls988EF0 on staticfilebuf. It restores saved get area, closes via98AEC0 only when124 nonzero, then76F040 releases locale holder. Static attachmentmode0 leaves close_owned124=0; generic deleting9893E0 uses152B.', 'invalidation': 'buffer mutation invalidates write cursors; FILE lifetime independent of temporary print String array', 'evidence': ['captures/model-inventory-20261023/functions/0x140988540.json', 'captures/model-inventory-20261023/functions/0x1409882d0.json', 'captures/model-inventory-20261023/functions/0x14098bc90.json', 'captures/model-inventory-20261023/functions/0x1409893e0.json', 'captures/model-inventory-20261023/functions/0x140988ef0.json', 'captures/model-inventory-20261023/functions/0x14076f040.json', 'captures/model-inventory-20261023/functions/0x14098aec0.json', 'captures/model-inventory-20261023/functions/0x14098aca0.json', 'captures/model-inventory-20261023/functions/0x14098a380.json', 'captures/model-inventory-20261023/functions/0x14098ad20.json', 'captures/model-inventory-20261023/functions/0x140988d10.json', 'captures/model-inventory-20261023/functions/0x1407008f0.json', 'captures/model-inventory-20261023/functions/0x14098adf0.json', 'captures/model-inventory-20261023/functions/0x1411faa84.json', 'captures/model-inventory-20261023/functions/0x140a17014.json', 'captures/model-inventory-20261023/functions/0x140a16fa4.json', 'captures/model-inventory-20261023/stdout-leaf-boundary.json']}

- NativeCrtFile：stdio write/flush endpoint
- NativeLocaleHolder：owned locale state
- NativeCodecFacet：borrowed conversion operations

**范围与限制：**

- Bytes114..115 and125..127 unaccessed in selected construction/destruction/consumers.
- Static initialization and frozen FILE bytes do not prove current process binding, OS handle or delivery of printed text.

## NativeFileDescriptor

native72B file descriptor table entry selected write fields；{'limitations': ['Bytes67..71 are unaccessed in selected paths; no independent field inferred. Closing/reusing one descriptor does not free its bucket or delete its lock; global CRT storage lifetime is separate.'], 'size_bytes': 72}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| lock | 0x0 | WindowsCriticalSection | embedded OS synchronization state | captures/model-inventory-20261023/functions/0x140a3f2e8.json; captures/model-inventory-20261023/functions/0x140a3f3d0.json |
| os_handle | 0x28 | Windows HANDLE | CRT-owned OS resource | captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fdWriteText.json |
| flags | 0x38 | uint8 | native text/append/terminal flags | captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fdWriteBody.json |
| text_mode | 0x39 | uint8 | native character encoding mode | captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fdWriteBody.json |
| saved_position | 0x30 | int64 | read as saved seek position byA21E78 | captures/model-inventory-20261023/functions/0x140a21e78.json |
| read_ahead_bytes | 0x3a | uint8[3] | translation lookahead initialized to three LF bytes | captures/model-inventory-20261023/functions/0x140a3f148.json; captures/model-inventory-20261023/functions/0x140a36b78.json; captures/model-inventory-20261023/functions/0x140a36fc8.json |
| encoding_flags | 0x3d | uint8 | mask0x04 marks buffered lead byte; distinct from flags56 | captures/model-inventory-20261023/functions/0x140a34cb4.json |
| pending_bytes | 0x3e | uint8[5] | pending multibyte encoding input; bounded scan/copy | captures/model-inventory-20261023/functions/0x140a34cb4.json |

**生命周期：** {'construct': 'A3F148 allocates64*72=4608B bucket throughA39500, initializes each40B lock with spin4000, HANDLE=-1, savedposition0, flags/textmode0, lookahead LF bytes, pendingbytes0. A3F240/A3F3F8 install buckets at141916F30; entry=(fd>>6 bucket)+72*(fd&63).', 'retain': 'CRT owns OS handle; write borrows it', 'release': 'A35AD8 validates range/open; A359C8 external lock/rechecksopen; A35C34 closes handle unless invalid or fd1/2 alias same live handle, always resets HANDLE40=-1 viaA3F538 and clearsflags56; external unlock follows', 'invalidation': 'file close/reuse; descriptor integers are not lifetime tokens', 'evidence': ['captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/fdWriteText.json', 'captures/model-inventory-20261023/functions/0x140a3f148.json', 'captures/model-inventory-20261023/functions/0x140a3f240.json', 'captures/model-inventory-20261023/functions/0x140a3f3f8.json']}

- WindowsCriticalSection：inline lock at0
- NativeFileDescriptorBucket：storage belongs to a64-entry process-owned bucket

**范围与限制：**

- Bytes67..71 are unaccessed in selected paths; no independent field inferred. Closing/reusing one descriptor does not free its bucket or delete its lock; global CRT storage lifetime is separate.

## NativeFileDescriptorBucket

native4608B bucket of64 CRT descriptor records；{'allocation_bytes': 4608}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| entries | 0x0 | NativeFileDescriptor[64] | inline records and their OS locks | captures/model-inventory-20261023/functions/0x140a3f148.json |

**生命周期：** {'construct': 'A3F148 requests64 elements of72B; initializes each record and lock before returning allocation', 'retain': 'global CRT table owns bucket; per-file close leaves bucket allocated', 'release': 'selected descriptor-close paths reset entry HANDLE/flags only; process-wide CRT teardown is a separate owner boundary', 'invalidation': 'descriptor records are reused afterclose; raw entry pointer does not preserve previous file identity', 'evidence': ['captures/model-inventory-20261023/functions/0x140a3f148.json', 'captures/model-inventory-20261023/functions/0x140a3f240.json', 'captures/model-inventory-20261023/functions/0x140a35c34.json']}

- NativeFileDescriptor：64 inline entries
- NativeFileDescriptorRegistry：process storage owner

## NativeFileDescriptorRegistry

static CRT table and descriptor allocation limit；{'minimum_access_bytes': 1028}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| buckets | 0x0 | NativeFileDescriptorBucket*[128] | process-owned optional bucket allocations | captures/model-inventory-20261023/functions/0x140a3f3f8.json |
| allocated_limit | 0x400 | int32 | number of descriptor slots initialized; increases64 pernewbucket | captures/model-inventory-20261023/functions/0x140a3f240.json |

**生命周期：** {'construct': 'global141916F30 plus limit141917330; lazy bucket initialization under CRT lock7; maximum128buckets/8192descriptors', 'retain': 'static process owner; readers compute bucket=fd>>6 andslot=fd&63', 'release': 'per-file close does not release registry/buckets; selected print path only borrows their state', 'invalidation': 'fd numbers can be recycled; external CRT global lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140a3f240.json', 'captures/model-inventory-20261023/functions/0x140a3f3f8.json']}

- NativeFileDescriptorBucket：owned optional buckets

## NativeFileInputStream

native_class；{'size_bytes': 40, 'vtable': '0x1415C4288', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140f34bf0.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native input-stream virtual table* | dynamic format reader receives this contract | captures/model-inventory-20261023/functions/0x140f3d650.json |
| path | 0x8 | JuceString | owned retained path text | captures/model-inventory-20261023/functions/0x140f3d650.json |
| handle | 0x10 | Win32 HANDLE | ctorNULL; successfulCreateFileW storeshandle; deletion pending | captures/model-inventory-20261023/functions/0x140f3d650.json |
| position | 0x18 | int64 | ctor0; subsequent position semantics not inferred from init alone | captures/model-inventory-20261023/functions/0x140f3d650.json |
| error | 0x20 | JuceString | owned error text; empty on success;F34BF0 rejects nonempty | captures/model-inventory-20261023/functions/0x140f3d650.json |

**生命周期：** {'construct': 'F34BF0 allocates40B;F3D650 retains path, opens file read-only/share7/openexisting and records error onfailure', 'retain': 'EC5E10 transfers opened stream to selected format virtualslot10 withownershipflag1', 'release': '7FB240 callsF3D5C0: invokes externalhandlecleanup0x7FFA49A46E80(handle16), releaseserrorString32 andpathString8; flags1 frees40-byte allocation. Cleanup calls externalroutine even whenhandleNULL; no conditional close inferred', 'invalidation': 'Failed open or codec-owned stream disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140f34bf0.json', 'captures/model-inventory-20261023/functions/0x140f3d650.json', 'captures/model-inventory-20261023/functions/0x140ec5e10.json', 'captures/model-inventory-20261023/functions/0x1407fb240.json', 'captures/model-inventory-20261023/functions/0x140f3d5c0.json']}

- JuceString：retains path and owns error text

**范围与限制：**

- External file-open/handle-cleanup ABI is identified by fixed calltarget/argument and constructor flag pattern; linked OS implementation is outside native model scope.

## NativeGlobalRegistration

native8B polymorphic base registered in process-global raw object list；{'size_bytes': 8, 'applicability': 'Registration storage and per-object unregister/deallocation are proved; these facts do not establish actual process shutdown callback execution or a global object-deletion order. Static finalizer1411F9650 frees storage only.', 'registry_storage': {'root_va': '0x141930148', 'type': 'JuceArrayHeader<NativeGlobalRegistration*>', 'spinlock_va': '0x14191DC68', 'ownership': 'raw subobject pointers; no retain; ctor/dtor register/unregister'}}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | base1415C7B58; concrete timer1415C78E8 | static | captures/model-inventory-20261023/functions/0x140f50e40.json; captures/model-inventory-20261023/functions/0x140811dd0.json |

**生命周期：** {'construct': 'F50E40 appends raw this pointer to F4F020 global array141930148 under spinlock14191DC68; timer embeds at+28; getter registers1411F9650 static finalizer', 'retain': 'registry has raw pointers without refcount increments; registration is not shared lifetime ownership', 'release': 'F50D50 removes matching pointer, compacts array and may shrink backing buffer; no delete of other registered targets. Static finalizer1411F9650 resets registry count and frees backing storage only.', 'invalidation': 'object must unregister before its allocation disappears; ctor/dtor use the same global list and lock', 'evidence': ['captures/model-inventory-20261023/functions/0x140f50e40.json', 'captures/model-inventory-20261023/functions/0x140f50d50.json', 'captures/model-inventory-20261023/functions/0x140f4f020.json', 'captures/model-inventory-20261023/functions/0x1411f9650.json']}

- TimeoutTimer：concrete selected timer contains this secondary8B base
- TimerShutdownProxy：separately allocated selected8B registered object
- JuceArrayHeader：static raw-pointer registry header141930148; backing storage only is owned

## NativeIosCallbackNode

ios callback registration node；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next | 0x0 | NativeIosCallbackNode* or NULL | owned chain | captures/model-inventory-20261023/functions/0x1409e82d8.json |
| index | 0x8 | int32 | callback third argument | captures/model-inventory-20261023/functions/0x1409e82d8.json |
| callback | 0x10 | native function* | borrowed function(event0,adjustedios,index) | captures/model-inventory-20261023/functions/0x1409e82d8.json |

**生命周期：** {'construct': 'selected native construction', 'retain': 'native owner protocol; no SDK ownership', 'release': '9E82D8 invokes then sized deletes24B', 'invalidation': 'last owning native lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x1409e82d8.json']}


## NativeIosExtensionNode

ios extension linked node；{'limitations': ['Bytes8..23 not accessed by selected teardown; no member types inferred.'], 'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next | 0x0 | NativeIosExtensionNode* or NULL | owned chain | captures/model-inventory-20261023/functions/0x1409e82d8.json |

**生命周期：** {'construct': 'selected native construction', 'retain': 'native owner protocol; no SDK ownership', 'release': '9E82D8 iterates next0 and sized deletes24B', 'invalidation': 'last owning native lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x1409e82d8.json']}


**范围与限制：**

- Bytes8..23 not accessed by selected teardown; no member types inferred.

## NativeListenerCallbackSlot

input_value；8-byte caller-stack native function-pointer slot; indirect adapter argument of814C20

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| callback | 0x0 | void(*)(native listener interface*) | borrowed code pointer; caller supplies pointer-to-slot for synchronous invocation | captures/model-inventory-20261023/functions/0x140814c20.json |

**生命周期：** {'construct': 'TimerShutdownProxy builds stackslot containing726CF8; passes slot address indirectly', 'retain': '814C20 borrows slot and each current listener; no callback object/owner retained', 'release': 'caller stack scope ends after synchronous dispatch', 'invalidation': 'dispatch return', 'evidence': ['captures/model-inventory-20261023/functions/0x140814c20.json', 'captures/model-inventory-20261023/functions/0x140726cf8.json']}


## NativeListenerIterationControl

control_block；{'size_bytes': 40, 'vtable_variants': ['0x1415C76F0', '0x1415C73D0'], 'applicability': 'ShutdownDetector locked / ValueTree unlocked listener families; same24B iteration-vector payload at16'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| control | 0x0 | NativeSharedControlBlock | embedded strong/weak prefix; constructor counts1/1 | captures/model-inventory-20261023/functions/0x140814810.json |
| payload | 0x10 | NativeListenerIterationVector | embedded owned value; slot0 disposal7206B0 before control deallocation | captures/model-inventory-20261023/functions/0x1407206b0.json |

**生命周期：** {'construct': '814810 allocates40 and initializes payload/counts;A95F10 creates same40Bcontrol/24Bpayload for unlocked ValueTree family', 'retain': 'NativeSharedPtr pair retains strong/weak prefix', 'release': '7206B0 disposes24Bvectorpayload;70F180 forwards finalweakslot2 to816710(ShutdownDetector) or8101C0(ValueTree),flags1 free40Bcontrol', 'invalidation': 'payload ends with laststrong; block ends with lastweak', 'evidence': ['captures/model-inventory-20261023/functions/0x140814810.json', 'captures/model-inventory-20261023/functions/0x1407206b0.json', 'captures/model-inventory-20261023/functions/0x140816710.json', 'captures/model-inventory-20261023/functions/0x14070f180.json']}

- NativeSharedControlBlock：prefix at+0
- NativeListenerIterationVector：owns embedded payload+10

## NativeListenerIterationCursor

stack_value；8-byte stack cursor used by native listener iteration

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| index | 0x0 | int32 | initial0; dispatch advances between callbacks | captures/model-inventory-20261023/functions/0x140809670.json |
| limit | 0x4 | int32 | snapshot listener count; clear813F70 writes0 to cancel active iteration | captures/model-inventory-20261023/functions/0x140813f70.json |

**生命周期：** {'construct': '809670 stack initialization', 'retain': 'vector borrows pointer during dispatch', 'release': 'dispatch erases pointer before stack scope ends', 'invalidation': 'dispatch return;8081B0 removal decrements limit ifremovedindex<limit and index ifremovedindex<=index', 'evidence': ['captures/model-inventory-20261023/functions/0x140809670.json', 'captures/model-inventory-20261023/functions/0x140813f70.json', 'captures/model-inventory-20261023/functions/0x1408081b0.json', 'captures/model-inventory-20261023/functions/0x140814c20.json']}


## NativeListenerIterationVector

container；24-byte vector of borrowed8-byte cursor pointers

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| begin | 0x0 | NativeListenerIterationCursor** | owned vector allocation; entries borrow stack cursors | captures/model-inventory-20261023/functions/0x140809670.json |
| end | 0x8 | NativeListenerIterationCursor** | dispatch appends cursor pointer and erases before return | captures/model-inventory-20261023/functions/0x140809670.json |
| capacity | 0x10 | NativeListenerIterationCursor** | onepast allocated pointers | captures/model-inventory-20261023/functions/0x140809670.json |

**生命周期：** {'construct': '814810 allocates40B shared block vt1415C76F0 with empty24B vector payload+16', 'retain': 'NativeListenerListState active_iterations strong owner', 'release': 'dispatch removes own cursor;813F70 clears limit on all active cursors; vector disposal pending;laststrong7206B0 frees vector backing with alignedallocation metadata handling, clears header; does not delete cursor pointers', 'invalidation': 'callback scope ends or containing list disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140809670.json', 'captures/model-inventory-20261023/functions/0x140813f70.json', 'captures/model-inventory-20261023/functions/0x1408083a0.json', 'captures/model-inventory-20261023/functions/0x140814810.json', 'captures/model-inventory-20261023/functions/0x1407206b0.json', 'captures/model-inventory-20261023/functions/0x140814c20.json']}

- NativeListenerIterationCursor：borrows during active callback iteration

## NativeListenerListState

embedded_value；40-byte listener-state family; locked Thread/unlocked audio-observer variants

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| listeners | 0x0 | NativeSharedPtr | owns array payload; actual locked/unlocked specialization differs | captures/model-inventory-20261023/functions/0x140809670.json |
| active_iterations | 0x10 | NativeSharedPtr | owns24-byte vector payload of borrowed iteration cursors | captures/model-inventory-20261023/functions/0x140809670.json |
| phase | 0x20 | int32 | zero-initialized; dispatch/clear only executes when2 | captures/model-inventory-20261023/functions/0x140809670.json |

**生命周期：** {'construct': '814810 locked variant CASphase0->1, allocates80B listener block vt1415C7998/payload+16 and40B iterator blockvt1415C76F0/payload+16 with strong/weak1, assigns both owner pairs, interlocked phase=2; concurrent initializer waits untilphase2', 'retain': 'dispatch retains both control blocks while native callbacks run', 'release': 'Unlocked813FE0/locked8083A0 clear pointer storage and active cursor limits, then release iterator-owner and listener-owner strongrefs; last strong destroys payload then drops weak token, lastweak dispatches controlslot1', 'invalidation': 'containing observer/thread disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140809670.json', 'captures/model-inventory-20261023/functions/0x140813f70.json', 'captures/model-inventory-20261023/functions/0x140813fe0.json', 'captures/model-inventory-20261023/functions/0x1408081b0.json', 'captures/model-inventory-20261023/functions/0x1408083a0.json', 'captures/model-inventory-20261023/functions/0x140814810.json', 'captures/model-inventory-20261023/functions/0x140814c20.json']}

- NativeSharedPtr：two embedded strong owner pairs
- NativeLockedListenerArray：Thread locked variant
- NativeUnlockedListenerArray：audio-observer unlocked variant
- NativeListenerIterationVector：shared active-iteration storage
- NativeLockedListenerControl：locked listener owner control
- NativeListenerIterationControl：active cursor vector owner control
- NativeListenerCallbackSlot：synchronously borrows indirect callback slot during814C20 dispatch
- NativeUnlockedListenerControl：unlocked variant lazyproducer owns32Barraycontrol and40Biterationcontrol

**范围与限制：**

- Physical list-state/owner ABI shared across listener families; template-specialized vtable/RTTI identities are kept distinct. Selected unlocked producer is ValueTree, locked producer ShutdownDetector.

## NativeLocaleHolder

native16B locale handle；{'limitations': ['Prefix0..7 unaccessed in selected construction/cleanup; no vptr inferred.'], 'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| implementation | 0x8 | NativeLocaleImplementation* | retained native implementation | captures/model-inventory-20261023/functions/0x14076fab0.json; captures/model-inventory-20261023/functions/0x1409e8260.json |

**生命周期：** {'construct': 'selected native construction', 'retain': 'native owner protocol; no SDK ownership', 'release': 'implementation virtualslot16 returns object on last owner, then deleting slot0(flags1); free16B holder', 'invalidation': 'last owning native lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x14076fab0.json', 'captures/model-inventory-20261023/functions/0x1409e8260.json', 'captures/model-inventory-20261023/functions/0x14076f040.json']}

- NativeLocaleImplementation：retained implementation

**范围与限制：**

- Prefix0..7 unaccessed in selected construction/cleanup; no vptr inferred.

## NativeLocaleImplementation

native locale implementation；{'size_bytes': 56}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | table141331BA0* | static | captures/model-inventory-20261023/functions/0x1409e7bf8.json |
| references | 0x8 | atomic int32 | virtualslot8 retain/16 release | captures/model-inventory-20261023/functions/0x14074bc00.json; captures/model-inventory-20261023/functions/0x14074bc10.json |
| facets | 0x10 | NativeCodecFacet** or NULL | owned pointer vector; polymorphic facets retained | captures/model-inventory-20261023/functions/0x1409e7ac0.json |
| facet_count | 0x18 | uint64 | vector count | captures/model-inventory-20261023/functions/0x1409e7ac0.json |
| mask | 0x20 | uint32 | locale category mask | captures/model-inventory-20261023/functions/0x1409e7a24.json |
| transparent | 0x24 | uint8 | enables fallback global locale lookup | captures/model-inventory-20261023/functions/0x14074bc70.json |
| name | 0x28 | NativeLocaleName | owned inline16B independent narrow string | captures/model-inventory-20261023/functions/0x1409e7bf8.json; captures/model-inventory-20261023/functions/0x1409a8320.json |

**生命周期：** {'construct': 'selected native construction', 'retain': 'native owner protocol; no SDK ownership', 'release': '9E7980 releases facet vector entries through virtualslot16/delete, frees vector and name, optional deleting destructor', 'invalidation': 'last owning native lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x1409e7bf8.json', 'captures/model-inventory-20261023/functions/0x1409e7ac0.json', 'captures/model-inventory-20261023/functions/0x1409e7980.json', 'captures/model-inventory-20261023/functions/0x14074bc00.json', 'captures/model-inventory-20261023/functions/0x14074bc10.json', 'captures/model-inventory-20261023/functions/0x14074bc70.json']}

- NativeLocaleName：owned name
- NativeCodecFacet：polymorphic borrowed facet lookup

## NativeLocaleName

native locale owned narrow-name storage；{'limitations': ['Remaining inline bytes unaccessed; not JUCE String or assumed std::string layout.'], 'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| allocation | 0x0 | char* or NULL | malloc/copyNUL/free; NULL fallback points to inline+8 | captures/model-inventory-20261023/functions/0x1409a8320.json; captures/model-inventory-20261023/functions/0x14098b860.json |
| inline_initial | 0x8 | uint8 | initialized0 | captures/model-inventory-20261023/functions/0x1409e7bf8.json |

**生命周期：** {'construct': 'selected native construction', 'retain': 'native owner protocol; no SDK ownership', 'release': 'A16150 frees allocation when replaced or locale destroyed', 'invalidation': 'last owning native lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x1409a8320.json', 'captures/model-inventory-20261023/functions/0x1409e7bf8.json', 'captures/model-inventory-20261023/functions/0x14098b860.json']}


**范围与限制：**

- Remaining inline bytes unaccessed; not JUCE String or assumed std::string layout.

## NativeLockedListenerArray

container；64-byte accessed locked listener-array payload in809670

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| lock | 0x0 | NativeCriticalSection | dispatch locks payload before reading listener pointers/count; parent reserves48-byte slot; known Win32access40B, tail8 unexplained | captures/model-inventory-20261023/functions/0x140809670.json |
| data | 0x30 | native listener interface** | owns pointer storage; listeners borrowed during callback | captures/model-inventory-20261023/functions/0x140809670.json |
| count | 0x3c | int32 | dispatch snapshots count under payload lock | captures/model-inventory-20261023/functions/0x140809670.json |
| capacity | 0x38 | int32 | removal8081B0 may shrink capacity via73FEA0; clear8083A0 frees when nonzero | captures/model-inventory-20261023/functions/0x1408081b0.json |

**生命周期：** {'construct': '814810 allocates80B shared block; embedded64B payload+16 zeroed then native lock initialized atpayload+0; array empty', 'retain': 'shared owner via NativeListenerListState.listeners', 'release': '8083A0 clears count under recursive native lock, frees data whencapacity nonzero, clears data/capacity; containing list releases payload sharedowner;laststrong80AF70 frees data and destroys native lock; no listener interface is deleted', 'invalidation': 'last shared owner release', 'evidence': ['captures/model-inventory-20261023/functions/0x140809670.json', 'captures/model-inventory-20261023/functions/0x1408081b0.json', 'captures/model-inventory-20261023/functions/0x1408083a0.json', 'captures/model-inventory-20261023/functions/0x140814810.json', 'captures/model-inventory-20261023/functions/0x14080af70.json']}

- NativeCriticalSection：inline synchronization storage at(0,)

## NativeLockedListenerControl

control_block；80-byte shared controlblock; vtable1415C7998

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| control | 0x0 | NativeSharedControlBlock | embedded strong/weak prefix; constructor counts1/1 | captures/model-inventory-20261023/functions/0x140814810.json |
| payload | 0x10 | NativeLockedListenerArray | embedded owned value; slot0 disposal80AF70 before control deallocation | captures/model-inventory-20261023/functions/0x14080af70.json |

**生命周期：** {'construct': '814810 allocates80 and initializes payload/counts', 'retain': 'NativeSharedPtr pair retains strong/weak prefix', 'release': 'laststrong slot0=80AF70 disposes payload; lastweak slot1=70F180 forwards slot2=8166E0(deleteflag1) tofreecontrol', 'invalidation': 'payload ends with laststrong; block ends with lastweak', 'evidence': ['captures/model-inventory-20261023/functions/0x140814810.json', 'captures/model-inventory-20261023/functions/0x14080af70.json', 'captures/model-inventory-20261023/functions/0x1408166e0.json', 'captures/model-inventory-20261023/functions/0x14070f180.json']}

- NativeSharedControlBlock：prefix at+0
- NativeLockedListenerArray：owns embedded payload+10

## NativeMessageWindowRegistration

native16B private platform message-routing descriptor；{'allocation_bytes': 16, 'unassigned_ranges': ['+2..+7 not assigned by selected constructor']}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| registration_id | 0x0 | uint16 | platform registration token; constructor writes only2B | captures/model-inventory-20261023/functions/0x1407b26f0.json; captures/model-inventory-20261023/functions/0x140f4b6d0.json |
| window_handle | 0x8 | uint64 native platform handle | owned platform message target; copied to global1419174D0 for wakeup routing | captures/model-inventory-20261023/functions/0x140f4b780.json; captures/model-inventory-20261023/functions/0x140f4b6d0.json |

**生命周期：** {'construct': 'F4B780 allocates16B then7B26F0 with literal JUCEWindow and812DA0 native message callback;7B26F0 builds80B platform class-registration input, stores returned16bit token at0 and native message-target handle at8', 'retain': 'NotificationMessageQueue owns descriptor; handle copied to global is borrowed', 'release': 'F4B6D0 calls platform release for descriptor+8 handle and+0 uint16 registration token, then frees16B', 'invalidation': 'queue teardown resets global handle and queue pointer before releasing platform resources', 'evidence': ['captures/model-inventory-20261023/functions/0x140f4b780.json', 'captures/model-inventory-20261023/functions/0x140f4b6d0.json', 'captures/model-inventory-20261023/functions/0x1407b26f0.json']}

- NotificationMessageQueue：sole owning queue
- NativeWindowClassRegistrationInput：transient platform registration input

## NativeModelCell

native model indirection cell；{'allocation_bytes': 8}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target | 0x0 | NestedObject* | raw model target; cell ownership is separate | captures/model-inventory-20261023/functions/0x140bc2fa0.json |

**生命周期：** {'construct': '75F380 allocates8B, writes adjusted model pointer, installs via75F8E0; repeats for independent lifetime cell', 'retain': 'NativeSharedPtr keeps cell allocation alive', 'release': '75FED0 frees cell allocation only; never deletes the borrowed target', 'invalidation': 'raw target is not cleared by cell deleter; BC2FA0 must reject expired second-cell strong count before first-cell dereference', 'evidence': ['captures/model-inventory-20261023/functions/0x14075f380.json', 'captures/model-inventory-20261023/functions/0x14075fed0.json', 'captures/model-inventory-20261023/functions/0x140bc2fa0.json']}

- NestedObject：borrowed adjusted raw target
- NativeModelCellControl：owns cell allocation

## NativeModelCellControl

native24B shared control for model indirection cells；{'allocation_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeSharedControlBlock | inline strong/weak counts | captures/model-inventory-20261023/functions/0x14075f8e0.json |
| cell | 0x10 | NativeModelCell* | owned8B allocation | captures/model-inventory-20261023/functions/0x14075f8e0.json |

**生命周期：** {'construct': '75F8E0 allocates24B, table141597100, strong1/weak1,cell+10', 'retain': 'strong+8 or weak+0C according to pointer kind', 'release': 'slot0=75FED0 frees cell;slot1=70F180 invokes deleting-destructor slot2(flags1) for control', 'invalidation': 'cell dies at last strong; control survives until last weak', 'evidence': ['captures/model-inventory-20261023/functions/0x14075fed0.json', 'captures/model-inventory-20261023/functions/0x14070f180.json']}

- NativeSharedControlBlock：base
- NativeModelCell：owned payload

## NativeObjectPath

native model lookup path used by notifications and undo；{'size_bytes': 56, 'resolve_contract': 'Indices are consumed fromback; finalindex is rootregistryid. D9A0E0 consumes matching index/selector pairs through modelslot6, recurses on a copied remainder only when child is nonNULL, and frees both input vectors. Empty remainder returns currentmodel; missing child returns currentancestor. Registry readgate ends before traversal; result isborrowed, without an atomic model lifetime lease.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| indices | 0x0 | StdVectorInt32 | owns storage | captures/model-inventory-20261023/functions/0x140d9a550.json |
| selectors | 0x18 | StdVectorInt32 | owns storage | captures/model-inventory-20261023/functions/0x140d9a550.json |
| root_present | 0x30 | uint8 | inline | captures/model-inventory-20261023/functions/0x140d9a550.json |
| invalid | 0x31 | uint8 | inline | captures/model-inventory-20261023/functions/0x140d9a550.json |

**生命周期：** {'construct': 'D9A550 walks parent/provider and records root/indices/selectors', 'retain': 'deep vector copy or move; no raw target retain', 'release': 'D9A2E0 consumes its by-value path storage: pops finalrootid/selector, resolves using copied remainder, then frees both original vectors; failure also frees both. Pass a nativecopy when an owning action must keep its stored path.', 'invalidation': 'D9A0E0 returns the last resolved ancestor if child slot6 returnsNULL; it does not test path.invalid. A NULL root with nonempty child indices reaches an unchecked virtual dereference. No universal invalid-path safety guarantee.', 'evidence': ['captures/model-inventory-20261023/functions/0x140d9a550.json', 'captures/model-inventory-20261023/functions/0x140d9a2e0.json', 'captures/model-inventory-20261023/functions/0x140d9a0e0.json']}

- StdVectorInt32：two owned vectors
- NativeRootRegistry：root resolution by currentregistryid

## NativeOfflineChannelState

native_class；{'size_bytes': 48, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b40020.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| interpolator_holder | 0x0 | NativeOfflineInterpolatorHolder* | owns8Bholder; prepare replaces/releases previous | captures/model-inventory-20261023/functions/0x140b3fdf0.json |
| proxy | 0x8 | NativeOfflineDequeProxy* | owns16B proxy;742190 frees after708060 deque clear | captures/model-inventory-20261023/functions/0x140742190.json |
| block_map | 0x10 | float32** | owns pointermap and16B float[4] blocks; mapgrow moves pointers without reallocating blocks | captures/model-inventory-20261023/functions/0x140742520.json |
| map_capacity | 0x18 | uint64 | poweroftwo blockpointer count;742520 min8 anddoubles | captures/model-inventory-20261023/functions/0x140742520.json |
| read_index | 0x20 | uint64 | logical floatindex; wrap via map_capacity*4-1; reset0 whenlastsamplepopped | captures/model-inventory-20261023/functions/0x140b3fc00.json |
| sample_count | 0x28 | uint64 | queuedfloat count; refill appends, render decrements | captures/model-inventory-20261023/functions/0x140b3fc00.json |

**生命周期：** {'construct': 'B40020 zeroes48B andallocates16B proxy; prepare createsinterpolatorholder', 'retain': 'B3F900 mapgrow742520 preserves existingblockpointers; allocates16B blocks lazily andappendsfloat32', 'release': '708060 clearscount/readindex, frees every mapblock and mapallocation (largeallocation header validated);742190 freesproxy/holder/state', 'invalidation': 'resampling source destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b40020.json', 'captures/model-inventory-20261023/functions/0x140b3fdf0.json', 'captures/model-inventory-20261023/functions/0x140b3fc00.json', 'captures/model-inventory-20261023/functions/0x140b3f900.json', 'captures/model-inventory-20261023/functions/0x140742190.json', 'captures/model-inventory-20261023/functions/0x140708060.json', 'captures/model-inventory-20261023/functions/0x140742520.json']}

- NativeOfflineInterpolatorHolder：owns0
- NativeOfflineDequeProxy：owns8

## NativeOfflineDequeProxy

native_class；{'size_bytes': 16, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b40020.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| container | 0x0 | native deque state* | borrowed backpointer to channelstate+8 | captures/model-inventory-20261023/functions/0x140b40020.json |
| iterator_state | 0x8 | void* | initializedNULL; no selected payload access | captures/model-inventory-20261023/functions/0x140b40020.json |

**生命周期：** {'construct': 'B40020 alloc16B/setowner/NULL', 'retain': 'owned bychannelstate.proxy8', 'release': '742190 frees after deque clear', 'invalidation': 'owner disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b40020.json', 'captures/model-inventory-20261023/functions/0x140742190.json']}


## NativeOfflineInterpolationOwner

native_class；{'size_bytes': 120, 'vtable': '0x1415E9960', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x141163590.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native interpolation table* | slot0=9834A0;slot6=983340 | captures/model-inventory-20261023/functions/0x1409834a0.json |
| stage_allocation | 0x8 | void* | owns raw stagepointerallocation; aligned array16 insideallocation; free983210 | captures/model-inventory-20261023/functions/0x140982060.json |
| stages | 0x10 | NativeOfflineInterpolationStageInterface** | 64B-aligned owned stagepointerarray | captures/model-inventory-20261023/functions/0x140982060.json |
| stage_capacity | 0x18 | int32 | grows8 pointers atatime | captures/model-inventory-20261023/functions/0x140982060.json |
| stage_count | 0x1c | int32 | numberownedstageobjects | captures/model-inventory-20261023/functions/0x140982060.json |
| input_block_size | 0x20 | int32 | constructorinput | captures/model-inventory-20261023/functions/0x140982060.json |
| scratch_allocation | 0x28 | void* | owns8*(capacities72+76)+64B rawallocation; aligneddata48 | captures/model-inventory-20261023/functions/0x1409833e0.json |
| scratch_aligned | 0x30 | float64* | borrowed64B-aligned pointer inside scratchallocation40 | captures/model-inventory-20261023/functions/0x1409833e0.json |
| scratch_planes | 0x38 | float64*[2] | borrowedregions insideallocation40; slot6 alternates betweenplanes | captures/model-inventory-20261023/functions/0x140983340.json |
| scratch_capacities | 0x48 | int32[2] | maxintermediateframecounts by alternatingstageindex | captures/model-inventory-20261023/functions/0x140982060.json |
| plane_index | 0x50 | int32 | constructoralternates via XOR1 | captures/model-inventory-20261023/functions/0x140982060.json |
| output_frame_bound | 0x54 | int32 | updated by eachstage.slot4 inputbound mapping | captures/model-inventory-20261023/functions/0x140982060.json |
| stage_metric | 0x58 | double | updated from eachstage.slot3; exactalgorithmmeaning notasserted | captures/model-inventory-20261023/functions/0x140982060.json |
| double_input | 0x60 | native vector<float64>24B | owned vector;984330 converts4Binput floats to8Bdoubles here;701120 freesbacking | captures/model-inventory-20261023/functions/0x141163590.json |

**生命周期：** {'construct': '1163590 alloc120B;982060 constructsrate-dependent stages andscratch;750300 initializes doubleinput vector96', 'retain': '984330 borrowsfloatvector, converts to doubleinput, dispatches ownslot6;983340 chainsstage.slot6 using alternating scratchplanes and returnsborrowed finaldoubleoutput, then984330 converts tofloatoutputvector', 'release': '9834A0 freesvector96 via701120,983210 virtualdeletes eachstage flags1 and frees scratch40/stageallocation8; flags1 freesowner120B', 'invalidation': 'channelholderreplacement/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x141163590.json', 'captures/model-inventory-20261023/functions/0x140982060.json', 'captures/model-inventory-20261023/functions/0x140984330.json', 'captures/model-inventory-20261023/functions/0x1409834a0.json', 'captures/model-inventory-20261023/functions/0x140983210.json', 'captures/model-inventory-20261023/functions/0x1409833e0.json', 'captures/model-inventory-20261023/functions/0x140983340.json', 'captures/model-inventory-20261023/functions/0x140701120.json']}

- NativeOfflineInterpolationStageInterface：owns stagearray members

**范围与限制：**

- Bytes36..39 have no selected observedaccess and are not asserted padding. Concrete stage internals are export-only algorithmimplementation data beyond selected275-method consumption; known allocations and common dispatch/ownership remain explicit.

## NativeOfflineInterpolationStageInterface

owned_polymorphic_access_contract；{'minimum_access_bytes': 8, 'observed_concrete_allocation_bytes': [160, 2432, 4520, 17032], 'applicability': 'export-only rate-dependent implementation objects; common owner/virtual contract only'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native interpolation-stage table* | slot0 deletingdestructor;slot3 returnsdouble metric;slot4 mapsint32framebound;slot6 processesborrowed float64planes andreturnsint32count plusborrowedoutputpointer | captures/model-inventory-20261023/functions/0x140982060.json |

**生命周期：** {'construct': '982060 buildsrate-dependent concrete stages and appendsowningpointer', 'retain': '983340 callsstage.slot6 with borrowed input/scratch pointers; outputpointer remainsborrowed', 'release': '983210 invokes eachstage.slot0(flags1)', 'invalidation': 'parent120Bownerdisposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140982060.json', 'captures/model-inventory-20261023/functions/0x140983210.json', 'captures/model-inventory-20261023/functions/0x140983340.json']}


**范围与限制：**

- Concrete stage allocations160/2432/4520/17032B are observed in982060; their full internals are not reconstructed or claimed complete. This interface is reached through existing host exportstate, not populated by selected Playback.play constructor.

## NativeOfflineInterpolatorHolder

native_class；{'size_bytes': 8, 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b3fdf0.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| value | 0x0 | NativeOfflineInterpolationOwner* | owns nullable120B polymorphicinterpolationobject | captures/model-inventory-20261023/functions/0x141163590.json |

**生命周期：** {'construct': 'B3FDF0 alloc8B;1163590 constructs120B owner', 'retain': 'replace deletesoldinner then freesold8Bholder', 'release': '742190 virtualdeletes inner flags1 then freesholder', 'invalidation': 'channel prepare replacement/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140b3fdf0.json', 'captures/model-inventory-20261023/functions/0x141163590.json', 'captures/model-inventory-20261023/functions/0x140742190.json']}

- NativeOfflineInterpolationOwner：ownsvalue0

## NativeOfflineResamplingSource

native_class；{'size_bytes': 416, 'vtable': '0x1415958B0', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b54f90.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native audio source table* | selectedslots0=7420D0/1=B3FDF0/2=B3FD80/3=B3FC00 | captures/model-inventory-20261023/functions/0x140b40020.json |
| ratio | 0x8 | double | input rate/output rate; prepare scales sourceframes | captures/model-inventory-20261023/functions/0x140b40020.json |
| input_rate | 0x10 | double | constructorinput | captures/model-inventory-20261023/functions/0x140b40020.json |
| output_rate | 0x18 | double | constructorinput from exportsettings284 | captures/model-inventory-20261023/functions/0x140b40020.json |
| samples | 0x28 | AudioSampleBuffer | embedded owned planar storage; configured channelcount constructorargument | captures/model-inventory-20261023/functions/0x140b40020.json |
| state336 | 0x150 | native vector<float32>24B | owned planar temporary samples; B3F900 copy loop accesses4B stride | captures/model-inventory-20261023/functions/0x1407420d0.json |
| state360 | 0x168 | native vector<float32>24B | owned interpolationoutput temporary; B3F900 accesses4B stride | captures/model-inventory-20261023/functions/0x1407420d0.json |
| source | 0x180 | NativeSynchronousAudioSource* | borrowed task.source24 when own392false; otherwise virtualdelete ondisposal | captures/model-inventory-20261023/functions/0x140b40020.json |
| owns_source | 0x188 | uint8 boolean | constructorargument; task passes0 | captures/model-inventory-20261023/functions/0x140b54f90.json |
| channel_states | 0x190 | JuceArrayHeader<NativeOfflineChannelState*> | owns one48B state perchannel;742190 destroys each and freesbacking | captures/model-inventory-20261023/functions/0x140b40020.json |
| channel_count | 0x20 | int32 | constructorargument; loops channelstates | captures/model-inventory-20261023/functions/0x140b40020.json |

**生命周期：** {'construct': 'B40020 constructs416B source; creates one48B channelstate/16B sentinel perchannel', 'retain': 'prepareB3FDF0 resizes buffer with64 spareframes and replaces perchannel8B interpolationholder; renderB3FC00 refills until queuedframecount sufficient then consumes4B samples', 'release': '7420D0 calls742190: eachchannel deque708060 cleared, frees16B sentinel8, owned8B holder0 virtual-deletes120B interpolationobject thenfreed, frees48Bchannelstate andarraybacking; conditionallydeletes source384, freesvectors336/360 and samples.storage64, flags1 frees416B', 'invalidation': 'task disposal/replacement', 'evidence': ['captures/model-inventory-20261023/functions/0x140b40020.json', 'captures/model-inventory-20261023/functions/0x140b54f90.json', 'captures/model-inventory-20261023/functions/0x1407420d0.json', 'captures/model-inventory-20261023/functions/0x140b3fdf0.json', 'captures/model-inventory-20261023/functions/0x140b3fd80.json', 'captures/model-inventory-20261023/functions/0x140b3fc00.json', 'captures/model-inventory-20261023/functions/0x140742190.json', 'captures/model-inventory-20261023/functions/0x140b3f900.json', 'captures/model-inventory-20261023/functions/0x141163590.json']}

- AudioSampleBuffer：embedded+40 (296B)
- NativeSynchronousAudioSource：borrows task.source24 via source384
- NativeOfflineChannelState：owns channel_states400

**范围与限制：**

- Existing host exportstate owned by session task; selected Playback.play itself does not populate this initiallyNULL taskmember. Concrete encoding implementation is outside selected data-model contract.
- 120B interpolationowner and48Bdeque physical ownership/contracts are modeled. Rate-dependent stage algorithms remain export-only implementations; no complete resampling algorithm reconstruction is claimed.

## NativeOutputStream

native static ostream used by SV.print；{'minimum_access_bytes': 105}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| virtual_base_table | 0x0 | table14159D038; signed32 displacement+4 is16 | static | captures/model-inventory-20261023/065-console-owners.json |
| virtual_base_constructor_displacement | 0xc | int32 | constructor initializes0; separate from adjusted ios | captures/model-inventory-20261023/functions/0x140808840.json |
| ios | 0x10 | NativeBasicIos | inline adjusted virtual base | captures/model-inventory-20261023/functions/0x140808840.json |

**生命周期：** {'construct': '7008C0 initializes static141915EF0 via808840 with filebuffer141915F60', 'retain': 'process static owner; SV.print borrows ostream and owns only its String temporaries', 'release': 'exit1411FAA30 destroys adjusted ios through9E8260', 'invalidation': 'process static teardown; stream write/flush state can change independently of printed Var arguments', 'evidence': ['captures/model-inventory-20261023/functions/0x1407008c0.json', 'captures/model-inventory-20261023/functions/0x1411faa30.json', 'captures/model-inventory-20261023/functions/0x140b897b0.json']}

- NativeBasicIos：adjusted base+10
- NativeFileBuffer：borrowed output buffer

## NativeProductRecord

native_owned_catalogue_value；280B contiguousproductrecord;AFBE10 filterskind20='Voice Database' andcopies/mergeslocalandcataloguesources

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| path | 0x00 | JuceString;catalogue/folderidentifierusedtoprojectgroupfolder20 | owned_string | captures/model-inventory-20261023/functions/0x140aaf210.json |
| record_key | 0x08 | JuceString;deduplicationkeyandmetadatafilenamekey | owned_string | captures/model-inventory-20261023/functions/0x140afbe10.json |
| name | 0x10 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140aaec00.json |
| vendor | 0x18 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140aaec00.json |
| kind | 0x20 | JuceString;filterliteralVoice Database | owned_string | captures/model-inventory-20261023/functions/0x140afbe10.json |
| version | 0x28 | JuceString;parsedinto12Bversionkey | owned_string | captures/model-inventory-20261023/functions/0x140aaec00.json |
| languages | 0x48 | JUCEarray<JuceString>;16Bheader | owned_array_String_elements | captures/model-inventory-20261023/functions/0x140aaec00.json |
| genres | 0x58 | JUCEarray<JuceString>;16Bheader | owned_array_String_elements | captures/model-inventory-20261023/functions/0x140aaec00.json |
| pitch_begin | 0x68 | int32 | value | captures/model-inventory-20261023/functions/0x140aaec00.json |
| pitch_end | 0x6C | int32 | value | captures/model-inventory-20261023/functions/0x140aaec00.json |
| profile_image_url | 0x70 | NativeUrl;80B | embedded_owned_value | captures/model-inventory-20261023/functions/0x140aaec00.json |
| audio_sample_url | 0xC0 | NativeUrl;80B | embedded_owned_value | captures/model-inventory-20261023/functions/0x140aaec00.json |
| is_trialable | 0x110 | uint8booleanmetadata | value | captures/model-inventory-20261023/functions/0x140aaec00.json |
| is_download_available | 0x111 | uint8booleanmetadata | value | captures/model-inventory-20261023/functions/0x140aaec00.json |
| catalogue_selection_flag | 0x112 | uint8;AFBE10 catalogue-onlyappendrequiresflag0andtrialable1 | value | captures/model-inventory-20261023/functions/0x140afbe10.json |
| storage30 | 0x30 | uint32 copiedverbatim | value | captures/model-inventory-20261023/functions/0x140717550.json |
| storage38 | 0x38 | uint64 copiedverbatim | value | captures/model-inventory-20261023/functions/0x140717550.json |
| flag40 | 0x40 | uint8 copiedverbatim | value | captures/model-inventory-20261023/functions/0x140717550.json |

**生命周期：** {'construct': 'AFBE10 createsindependentJUCEarray280Brecords;717550 retains6Stringowners,independentlycopiesbothStringarrayheaders/contentsvia71D1C0,constructs2URLvaluesvia714190,copiesDWORD30/QWORD38/byte40/pitchbounds/flags110..112. Localentriesfilteredbykind,cataloguemetadataoverlaydeduplicatesbyrecord_key8.', 'retain': 'OwnedStringretains/deepcontainercopy;membershipdoesnotproveinstallationoractivation', 'release': '71D980 walks280Brecords,7176B0 destroysURLsC0/70,Stringarrays58/48,sixStrings28..0;callerfreesouterarray', 'invalidation': 'Temporarymergedrecordarraydestruction;sourceownersindependent', 'evidence': ['captures/model-inventory-20261023/functions/0x140afbe10.json']}

- NativeUrl：owns80BURLvalues70/C0
- VoiceDatabaseRegistryGroup：AAF210/AAF620consumeownedrecordfields;AAEC00retains/independentlycopiesselectednonemptyvalues

**语义未定：**

- Storage30/38/flag40 product meanings remain unknown; their widths and value-copy ownership are proved.

**范围与限制：**

- Storage30/38/flag40semanticnames; unconsumedpadding34..37/41..47/113..117.280Bownedfieldcopy/destructionaretraced.

## NativePublisherDequeHeader

native_parameterized_deque_owner；40B MSVC-style header; immediate elements are8B envelope pointers, timed elements are16B sharedpairs

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| proxy | 0x00 | NativeOfflineDequeProxy*; same16B {container*,iteratorhead*} shape | owned_proxy_allocation | captures/model-inventory-20261023/functions/0x140727b10.json |
| map | 0x08 | void** map of owned16B blocks | owned_map_and_blocks | captures/model-inventory-20261023/functions/0x140743ea0.json |
| map_capacity | 0x10 | uint64; power-of-two indexing | value | captures/model-inventory-20261023/functions/0x140b43f90.json |
| front_index | 0x18 | uint64 | value | captures/model-inventory-20261023/functions/0x140b44270.json |
| count | 0x20 | uint64 | value | captures/model-inventory-20261023/functions/0x140744050.json |

**生命周期：** {'construct': '727B10 initializes twoemptyheaders andallocates one16B proxyeach;B43F90 allocates immediate16Bblocks asneeded', 'retain': "Map/header does not introduce additional element references beyond its specialization's owner contract.", 'release': '743EA0 immediatecleanup destroysenvelopes/allblocks/map/proxy;744050 timedcleanup releases sharedpairs/allblocks/map and743D30 frees timedproxy', 'invalidation': 'Deque growth/erase/dispatcher destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140727b10.json', 'captures/model-inventory-20261023/functions/0x140b43f90.json', 'captures/model-inventory-20261023/functions/0x140743ea0.json', 'captures/model-inventory-20261023/functions/0x140744050.json', 'captures/model-inventory-20261023/functions/0x140744170.json', 'captures/model-inventory-20261023/functions/0x140743d30.json']}

- NativeOfflineDequeProxy：physical16B genericcontainer-proxy shape reused;727B10 writes containerbackpointer/NULLiteratorhead; no RTTIalias assertion
- NativePublisherEventEnvelope：immediate specialization owns2 envelopepointer elements per16B block;743EA0 invokes743FB0 foreach thenfreesblocks/map/proxy
- NativeSharedPtr：timed specialization owns1 sharedpair per16B block;744170 moves/release pairs;744050 releases allpairs thenblocks/map;dispatcher frees itsproxy separately
- NativePublisherTimedControl：B44A90 timed16B-element specialization stores{payload=control16,control};each16Bblock ownsone strongpair

## NativePublisherDispatcher

native_deferred_event_singleton_owner；152B allocation727B10; primarytable1415959E8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| registration | 0x00 | NativeGlobalRegistration;8B polymorphic base | inherited_process_registration | captures/model-inventory-20261023/functions/0x140727b10.json |
| lock | 0x08 | WindowsCriticalSection;40B | embedded_os_resource | captures/model-inventory-20261023/functions/0x140727b10.json |
| wakeup_pending | 0x38 | uint8 | value | captures/model-inventory-20261023/functions/0x140b43f90.json |
| immediate | 0x40 | NativePublisherDequeHeader<NativePublisherEventEnvelope*>;40B | embedded_owner | captures/model-inventory-20261023/functions/0x140727b10.json |
| timed | 0x68 | NativePublisherDequeHeader<NativeSharedPtr<NativePublisherTimedState>>;40B | embedded_owner | captures/model-inventory-20261023/functions/0x140b43b50.json |
| thread_id | 0x90 | uint32 fromED8100 | value | captures/model-inventory-20261023/functions/0x140727b10.json |

**生命周期：** {'construct': '727B10 lazilyallocates152B underglobal lock14191D0B8 withguard141930031; singleton14191D0E8,reentry mayreturnNULL; constructsregistration/lock, two16Bproxies, emptydeques, threadid', 'retain': 'Globalprocess owner; perpost dispatcher lookup doesnotretain it.', 'release': '743D30 clears singletonifself,744050 disposestimeddeque/freesitsproxy,743EA0 disposesimmediatedeque, deleteslock, removesglobalregistration, frees152B whenflags1', 'invalidation': 'Processdispatcher teardown; borrowedlookup isnotwholehost lifetimelease', 'evidence': ['captures/model-inventory-20261023/functions/0x140727b10.json', 'captures/model-inventory-20261023/functions/0x140743d30.json', 'captures/model-inventory-20261023/functions/0x140743ea0.json', 'captures/model-inventory-20261023/functions/0x140744050.json']}

- NativeGlobalRegistration：constructorF50E40/destructorF50D50 processregistration reused
- NativePublisherDequeHeader：owns immediate64 andtimed104 specializations, withdistinct elementstrides
- NativePublisherEventEnvelope：B43F90 consumes newlyowned32B envelope intoimmediate64
- NativePublisherTimedState：owns timed104 sharedpairs created by B44A90, including nativeaudio7428A0 specialization; B43B50/B44270 visit due states and preserve sharedowner during callback
- NativePublisherWakeMessage：B43F90 constructs and posts a refcounted wake message only on pending 0 to 1; message does not own dispatcher

**范围与限制：**

- Lockreservation48..55,flagpadding57..63,allocationtail148..151 remain unaccessed. GUI synchronization and arbitrary callback implementations remain excluded interfaces; nativeaudio timedproducer B44A90 and its concrete payload/control disposal are now traced.
- Weakpromotion in immediate delivery guards separate publisher lifetimecontrol; no arbitrary concurrent borrowedtarget lifetime guarantee is inferred.

## NativePublisherEventEnvelope

native_deferred_owned_event；32B allocation B43F90; nonpolymorphic record

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| event | 0x00 | ModelChangeEvent* orNULL | exclusive_virtual_delete_owner | captures/model-inventory-20261023/functions/0x140b43f90.json |
| publisher | 0x08 | 24B lifetime-publisher prefix* orNULL | borrowed_weak_gated_target | captures/model-inventory-20261023/functions/0x140b44270.json |
| publisher_weak | 0x10 | NativeWeakPtr; points to publisher lifetime byte | weak_control_owned | captures/model-inventory-20261023/functions/0x140b43f90.json |

**生命周期：** {'construct': 'B43F90 allocates32B, consumes event, borrows publisher andcopies weaklifetime pair', 'retain': 'Exclusive event owner; weak publisher owner, not a strong publisher lease.', 'release': '743FB0 releases weakcontrolC, virtual-deletes event(flags1), frees32B. B44270 pop/drain inlines samecleanup even whenweakpromotionfails.', 'invalidation': 'Dispatcherdrain/drop; event/publisher pointers do not escape envelope lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140b43f90.json', 'captures/model-inventory-20261023/functions/0x140743fb0.json', 'captures/model-inventory-20261023/functions/0x140b44270.json']}

- ModelChangeEvent：B33CE0 supplies24B emptyevent; envelope owns virtualdeletion afterdelivery/drop
- NativeWeakPtr：B43F90 incrementscontrol weakC;B44270 CAS-promotes strong only forcallback

**范围与限制：**

- Strong guard belongs to the separate publisher lifetimecontrol, not directly to the borrowed target object; no arbitrary concurrent target lifetime guarantee is inferred.

## NativePublisherTimedControl

native_inplace_shared_timed_callback_owner；144B B44A90 allocation; table1415959C0 slots0=744010,1=70F180,2=744480

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | NativeSharedControlBlock;16B counts strong8/weakC initialized1/1 | inline_control_prefix | captures/model-inventory-20261023/functions/0x140b44a90.json |
| payload | 0x10 | NativePublisherTimedState;128B reservedpayload,120B consumedprefix | embedded_payload_owner | captures/model-inventory-20261023/functions/0x140b44a90.json |

**生命周期：** {'construct': 'B44A90 operator_new144,installstable1415959C0,initializescounts1/1 andpayload', 'retain': 'Queue insertion retains strong8; factoryreference released afterenqueue; sharedsnapshots/timerholders retain separately.', 'release': '744010 laststrong payloadcleanup;70F180 lastweak dispatches744480,which flags1 frees144B without secondpayloadcleanup', 'invalidation': 'Laststrong destroys payload; lastweak releasesallocation', 'evidence': ['captures/model-inventory-20261023/functions/0x140b44a90.json', 'captures/model-inventory-20261023/functions/0x140744010.json', 'captures/model-inventory-20261023/functions/0x140744480.json']}

- NativeSharedControlBlock：native strong/weak allocation lifecycle,slot0 disposespayload only,slot1 ultimatelyinvokes deleting slot2
- NativePublisherTimedState：owns inplacepayload at16; payload address is sharedpairpointer, allocation address is sharedpaircontrol

## NativePublisherTimedState

native_owned_timed_callback_payload；128B payload embedded at16 in144B NativePublisherTimedControl; selected consumers access120B

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| deadline | 0x00 | float64 | value | captures/model-inventory-20261023/functions/0x140b44270.json; captures/model-inventory-20261023/functions/0x140b44a90.json |
| cancelled | 0x08 | uint8 | value | captures/model-inventory-20261023/functions/0x140b44270.json; captures/model-inventory-20261023/functions/0x140b44a90.json |
| timer_scheduled | 0x09 | uint8 | value | captures/model-inventory-20261023/functions/0x140b43b50.json; captures/model-inventory-20261023/functions/0x140b44a90.json |
| callback | 0x10 | NativeCallableHolder;64B targetpointer atstate72 | embedded_type_erased_callable_owner | captures/model-inventory-20261023/functions/0x140b44270.json; captures/model-inventory-20261023/functions/0x140b44a90.json |
| lock | 0x50 | WindowsCriticalSection;40B access extent | embedded_os_resource | captures/model-inventory-20261023/functions/0x140b44270.json; captures/model-inventory-20261023/functions/0x140b44a90.json |

**生命周期：** {'construct': 'B44A90 allocates144B control/payload, zeroes128B payload, initializes lock80, computes deadline from native clock conversion plus integerdelay, and7331A0 target-defined-clones suppliedcallable into callback16;7428A0 supplies NativeAudioDeferredCallback specialization', 'retain': 'Dispatcher timeddeque owns NativeSharedPtr{payload,control};B44A90 increments strong8 on insertion then drops factorystrong. Consumer snapshots and timercaptures use the same native sharedcontrol contract.', 'release': '744010 onlaststrong deletes lock80, destroys callback16 target72 via target.slot4(inline/allocationflag), andclears target;744480 onlastweak conditionallyfrees144B allocation without repeatingpayloadcleanup', 'invalidation': 'Timed queue/snapshot/timer owner release; concreteproducer is now traced, not an external-only boundary', 'evidence': ['captures/model-inventory-20261023/functions/0x140b44a90.json', 'captures/model-inventory-20261023/functions/0x1407331a0.json', 'captures/model-inventory-20261023/functions/0x140744010.json', 'captures/model-inventory-20261023/functions/0x140744480.json']}

- NativeCallableHolder：B44270 invokes targetstate72 throughvtable+16 understate lock80; concretecallback implementation excluded
- NativeSharedPtr：timeddeque/snapshot/timercapture retain controlstrong8 and release throughgeneric sharedinterface
- NativePublisherTimedControl：concrete144B allocation owns this128B payload at16; no independentpayloadfree
- WindowsCriticalSection：payloadlock80 constructed atcontrol96,deleted by744010
- NativeAudioDeferredCallback：B42C70->7428A0 supplies96B target to B44A90;7331A0 clones through target.slot0, so callback ownership follows concrete nativeaudio target contract

**范围与限制：**

- Payload120..127 is zeroed byconstructor but not read byselectedconsumer/destructor; no semanticpurpose is invented. Concrete nativeaudio producer/control/callbackowner are traced; other type-erased callback implementations and GUI/OS internals remain interface boundaries. No scheduling call from the three computedgetter bodies is implied.

## NativePublisherWakeMessage

native_queued_dispatch_signal；24B allocationB43F90; primarytable141595A30; no payloadfield read bycallback

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | RefCountedNativeObject | inline_refcounted_prefix | captures/model-inventory-20261023/functions/0x140b43f90.json |

**生命周期：** {'construct': 'B43F90 onlywhenpending0 sets1 andallocates24B/refcount0/messagevt,thenpostsF50920;B44A90 timedproducer also posts same24B message when pending0 transitions1', 'retain': 'Genericqueue owns acceptedRefCountedNativeObject reference.', 'release': 'B43B10 freeswrapper whenflags1; it ownsnoevent ordeque pointers', 'invalidation': 'Queue delivery/drop; pendingflagbehavior is native anddoesnotinvent retryonfailedpost', 'evidence': ['captures/model-inventory-20261023/functions/0x140b43f90.json', 'captures/model-inventory-20261023/functions/0x140b43b10.json', 'captures/model-inventory-20261023/functions/0x140b43b50.json']}

- NotificationMessageQueue：F50920 owns acceptedmessage reference through existingqueue contract
- NativePublisherDispatcher：callbackB43B50 reads current globalsingleton, not anownedmessage targetpointer

**范围与限制：**

- Allocationbytes16..23 are not read byselectedcallback/destructor; no payloadowner is inferred from24B allocation alone.

## NativeRootRegistry

native24B global vector of borrowed root-model pointers；{'size_bytes': 24, 'synchronization': 'Rootregistration/removal usesglobal spin1418AC7E0,waitstate+8,counters1418AC890/894; no general concurrent lifetime lease is implied.', 'growth': '7A6100 allocates8B pointerelements with capacity=max(size+1,oldcapacity+oldcapacity/2), copies insertion/prefix/suffix without retainingtargets, freesoldstorage andinstalls allthree bounds.', 'growth_evidence': ['captures/model-inventory-20261023/functions/0x1407a6100.json', 'captures/model-inventory-20261023/functions/0x1411f81b0.json']}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| begin | 0x0 | RootNestedObject** | owns pointer-array storage; model pointers borrowed | captures/model-inventory-20261023/functions/0x140d9ac20.json |
| end | 0x8 | RootNestedObject** | one past activepointer range | captures/model-inventory-20261023/functions/0x140d9aaa0.json |
| capacity_end | 0x10 | RootNestedObject** | one past allocation | captures/model-inventory-20261023/functions/0x140d9ac20.json |

**生命周期：** {'construct': 'global14191DB70/DB78/DB80; D9AC20 appends borrowedroot pointer,7A6100 growsstorage', 'retain': 'no model reference increment in registry insertion', 'release': 'D9AAA0 compacts pointerarray without deletingmodels; exit1411F81B0 frees only backingstorage, validates aligned-allocation header whenlarge, thenzeros allthree vectorwords', 'invalidation': 'models remove themselves beforebase destruction; path lookup resolves current root byregistryid', 'evidence': ['captures/model-inventory-20261023/functions/0x140d9ac20.json', 'captures/model-inventory-20261023/functions/0x140d9aaa0.json', 'captures/model-inventory-20261023/functions/0x140d9a2e0.json']}

- RootNestedObject：borrowed entries
- NativeWaitableEvent：global registry gate waitstate at1418AC7E8

## NativeScriptError

native24B invocation-error base；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | table141597390; deleting destructor7613B0 | static one-slot table | captures/model-inventory-20261023/functions/0x140bce7b0.json |
| method_name | 0x8 | JuceString | owned reference | captures/model-inventory-20261023/functions/0x140bce7b0.json |
| message | 0x10 | JuceString | owned reference | captures/model-inventory-20261023/functions/0x140bce7b0.json |

**生命周期：** {'construct': 'BCE7B0 retains incoming method/message then releases consumed input String owners; call sites normally build on stack', 'retain': 'String references only; no object refcount', 'release': '761330 releases message then method;7613B0 additionally frees object only when deleting flag1', 'invalidation': 'invoker local cleanup; B84D30 constructs Lua error properties from Strings rather than keeping raw error pointer', 'evidence': ['captures/model-inventory-20261023/functions/0x140761330.json', 'captures/model-inventory-20261023/functions/0x1407613b0.json', 'captures/model-inventory-20261023/functions/0x140b84d30.json']}

- JuceString：owned method and message
- InvocationErrorResult：Lua error table projection

## NativeSharedAtomicInt32Control

native_inline_shared_control；24B control allocated B37460, vtable141202E38; payloadpointer=control+16

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | NativeSharedControlBlock;16B | inherited_control_owner | captures/model-inventory-20261023/functions/0x140b37460.json |
| value | 0x10 | atomic uint32; initialized0, cancellation exchanges1 | inline_value | captures/model-inventory-20261023/functions/0x140b35600.json |

**生命周期：** {'construct': 'B37460 allocates24B,strong/weak=1,valueDWORD16=0 andmoves sharedpair intojob280 through70E870', 'retain': 'NativeSharedPtr owns control refs; this is a DWORD cancellation cell, distinct from byte boolean controls.', 'release': '73F500 releases strong/control pair; laststrong invokes no-op payload disposer, lastweak70F180→7297D0 frees24B whenflags1', 'invalidation': 'Last native strong/weak owner', 'evidence': ['captures/model-inventory-20261023/functions/0x140b37460.json', 'captures/model-inventory-20261023/functions/0x140b35600.json', 'captures/model-inventory-20261023/functions/0x14073f500.json', 'captures/model-inventory-20261023/functions/0x14070f180.json', 'captures/model-inventory-20261023/functions/0x1407297d0.json']}

- NativeSharedControlBlock：strong/weak prefix reused; slot0 no-op7067D0,slot1 bridge70F180 delegates slot2 deleting7297D0

**范围与限制：**

- Bytes20..23 are allocation padding; no meaning assigned. OriginalPE7067D0 bytesC20000 prove payload no-op return.

## NativeSharedBooleanControl

shared_control_block；{'size_bytes': 24, 'vtable': '0x14158D488'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| prefix | 0x0 | NativeSharedControlBlock | strong8/weak12 initialized1/1;dispose7067D0 empty,weak-delete forwards70F180->710000 | captures/model-inventory-20261023/functions/0x140b5a460.json |
| value | 0x10 | uint8 boolean | constructor0 forreferencealive,1 forcallbackalive;sharedpayload pointsbyte16 | captures/model-inventory-20261023/functions/0x140b5a460.json |

**生命周期：** {'construct': 'B5A460 alloc24,counts1/1,value0', 'retain': 'strong/weak owner pairs', 'release': '710000 restores ownvtable;flags1 frees24Bcontrol, no payload release needed', 'invalidation': 'lastweakrelease', 'evidence': ['captures/model-inventory-20261023/functions/0x140b5a460.json', 'captures/model-inventory-20261023/functions/0x14070f180.json', 'captures/model-inventory-20261023/functions/0x140727c80.json', 'captures/model-inventory-20261023/functions/0x140710000.json']}

- NativeSharedControlBlock：generic16-byte refcounted controlprefix

## NativeSharedControlBlock

native shared/weak lifetime control prefix；{'minimum_access_bytes': 16, 'scope': 'Generic16B control prefix only. Concrete payload/allocation/disposers belong to NativeModelCellControl, EnvironmentLifetimeControl and the corresponding audio/notification models; non-atomic weak tests do not acquire lifetime leases.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | destroy-pointee/free-control operations | static concrete implementation | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| strong | 0x8 | atomic int32 | strong owner count | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| weak | 0xc | atomic int32 | weak owner count plus live strong-side token | captures/model-inventory-20261023/functions/0x140bd11e0.json |

**生命周期：** {'construct': 'environment uses24B block vt14159B090 with owned byte pointer+10; other instantiations may differ', 'retain': 'separate strong/weak operations', 'release': 'vt0 destroys pointee; vt1 frees control allocation', 'invalidation': 'last weak reference; not interchangeable with JUCE single-count RefCountedNativeObject', 'evidence': ['captures/model-inventory-20261023/functions/0x140bd11e0.json']}


**范围与限制：**

- Generic16B control prefix only. Concrete payload/allocation/disposers belong to NativeModelCellControl, EnvironmentLifetimeControl and the corresponding audio/notification models; non-atomic weak tests do not acquire lifetime leases.

## NativeSharedPtr

native shared owner pair；{'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| pointer | 0x0 | T* | strong owner when control nonNULL | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| control | 0x8 | NativeSharedControlBlock* | owns strong count | captures/model-inventory-20261023/functions/0x140bd11e0.json |

**生命周期：** {'construct': 'native concrete control-block factory', 'retain': 'control+8 strong count increment', 'release': 'strong reaches0: controlvt0 releases pointee, then decrement weak; last weak calls controlvt1', 'invalidation': 'raw pointee dies with last strong owner; control survives weak references', 'evidence': ['captures/model-inventory-20261023/functions/0x140bd11e0.json']}

- NativeSharedControlBlock：shared lifetime control

## NativeStdString

native32B MSVC byte string with15-byte small buffer；{'size_bytes': 32}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| storage | 0x0 | union {char inline_text[16];char* allocated_text} | inline when capacity<=15; owned heap otherwise | captures/model-inventory-20261023/functions/0x140707c10.json |
| size | 0x10 | uint64 byte length excluding terminator | inline | captures/model-inventory-20261023/functions/0x140707c10.json |
| capacity | 0x18 | uint64 byte capacity excluding terminator | selects small/heap storage | captures/model-inventory-20261023/functions/0x1407012e0.json |

**生命周期：** {'construct': '707C10 independently copies small buffer or allocates capacity+1 and copies size+1 bytes', 'retain': 'deep copy; no reference counter', 'release': '7012E0 frees heap if capacity>15, handles aligned large allocation, resets size0/capacity15/inlineNUL', 'invalidation': 'mutating/replacing/destroying owning string invalidates borrowed byte views', 'evidence': ['captures/model-inventory-20261023/functions/0x140707c10.json', 'captures/model-inventory-20261023/functions/0x1407012e0.json']}


## NativeSynchronousAudioSource

native_class；{'storage_extent_bytes': 951240, 'vtable': '0x141595C68', 'applicability': 'embeddedtask+24; next outertask field951264; no standalone sizeof assertion'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | NativeAudioSourceInterface table* | dtor746960/prepareB51BA0/releaseB51B00/renderB51810 | captures/model-inventory-20261023/functions/0x140b55400.json |
| session | 0x8 | NativeAudioSession* | borrowed | captures/model-inventory-20261023/functions/0x140b55400.json |
| block_size | 0x10 | int32 | copied from session420 | captures/model-inventory-20261023/functions/0x140b55400.json |
| sample_rate | 0x14 | int32 | copied from session424 | captures/model-inventory-20261023/functions/0x140b55400.json |
| render_pool | 0x40 | AudioRenderPool | embedded;ctorB62A00(flag0) | captures/model-inventory-20261023/functions/0x140b55400.json |
| source_reset | 0x740a8 | AudioSourceReset | embedded;B3F740 borrows session.project, uses rate | captures/model-inventory-20261023/functions/0x140b55400.json |
| packet | 0xe83b0 | AudioRenderPacket* | owned;B51D50 destroys packet entries/backing thenfreespacket | captures/model-inventory-20261023/functions/0x140b51d50.json |
| suppressed_tracks | 0xe83b8 | JuceArrayHeader<uint32 track_index> | owns4B trackindices;B50EF0 rebuilds, B516D0 compares against entry.track_index0 | captures/model-inventory-20261023/functions/0x140b51d50.json |
| exclude_selected_track | 0x18 | uint8 | B53360 skips matchingtrack whennonzero | captures/model-inventory-20261023/functions/0x140b53360.json |
| excluded_track | 0x20 | Track* | borrowed filterkey | captures/model-inventory-20261023/functions/0x140b53360.json |
| position | 0x30 | int64 samples | render advances;release clears0 | captures/model-inventory-20261023/functions/0x140b51810.json |
| block_index | 0x38 | int32 | B53360 requestindex; incremented atblockboundary;release0 | captures/model-inventory-20261023/functions/0x140b51810.json |
| flag951208 | 0xe83a8 | uint8 | prepare passes flag to poolrefresh | captures/model-inventory-20261023/functions/0x140b51ba0.json |
| flag951209 | 0xe83a9 | uint8 | prepare passes flag to poolrefresh | captures/model-inventory-20261023/functions/0x140b51ba0.json |
| flag951210 | 0xe83aa | uint8 | prepare passes flag to poolrefresh | captures/model-inventory-20261023/functions/0x140b51ba0.json |

**生命周期：** {'construct': 'B55400 inlines prefix, constructs pool and source-reset', 'retain': 'Embedded owned subobject; session borrowed;B51810 owns currentpacket951216, lazilybuilds throughB53360 and replaces/deletes atblockboundary while advancingposition48/blockindex56', 'release': 'B51D50 clears/freesPODarray951224, destroys packet951216 via746CC0 then freespacket, invokes741F20(source_reset475304), frees poolvectorbackings 409704/409728, destroys128slots3200B via7498F0;746960 flags1 freesreceiver;B51B00 release clearsposition/blockindex, destroys currentpacket, releasesembeddedsource and conditionallyposts empty24Bmessage beforeclearingPODcount', 'invalidation': 'Containing task destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140b55400.json', 'captures/model-inventory-20261023/functions/0x140746960.json']}

- NativeAudioSourceInterface：implements four-slot contract
- AudioRenderPool：embedded+64
- AudioSourceReset：embedded+475304
- AudioRenderPacket：owns packet951216

**范围与限制：**

- External descriptor predicate meaning and unconsumed sourceprefix flags remain unspecified; no backend/availability production branch expanded.

## NativeThread

native_class；536-byte native Thread base; primaryvt1415C55A8; ctorF3C330

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| thread_name | 0x8 | JuceString | owned reference-counted string; destructor releases | captures/model-inventory-20261023/functions/0x1411f1b10.json |
| thread_handle | 0x10 | native thread handle bits | B53080 lazy start checks global worker+10 forNULL | captures/model-inventory-20261023/functions/0x140b53080.json |
| thread_id | 0x18 | native thread ID bits | ctor0; stop interlocked clears | captures/model-inventory-20261023/functions/0x140f3c130.json |
| thread_lock | 0x60 | NativeCriticalSection | initialized/destroyed by native lock imports; parent reserves48-byte slot; known Win32access40B, tail8 unexplained | captures/model-inventory-20261023/functions/0x140f3c330.json |
| thread_configuration | 0x1e0 | uint64 bits | constructor thirdargument; globalworker uses0 | captures/model-inventory-20261023/functions/0x140f3c330.json |
| thread_exit_requested | 0x1ed | uint8 | F3C130 sets1 before notification/wait | captures/model-inventory-20261023/functions/0x140f3c130.json |
| thread_listeners | 0x1f0 | NativeListenerListState | constructor zeros fourpointer slots/count; stop invokes809670 | captures/model-inventory-20261023/functions/0x140f3c330.json |
| start_suspension_event | 0x90 | NativeWaitableEvent | embedded168-byte synchronization value | captures/model-inventory-20261023/functions/0x140f3c330.json |
| default_event | 0x138 | NativeWaitableEvent | embedded168-byte synchronization value; F3C130 signalsF3AE70 | captures/model-inventory-20261023/functions/0x140f3c130.json |
| affinity_mask | 0x1e8 | uint32 | constructor0 | captures/model-inventory-20261023/functions/0x140f3c330.json |
| delete_on_thread_end | 0x1ec | uint8 | constructor0; base disposal checks flag before waiting | captures/model-inventory-20261023/functions/0x1411f1b10.json |
| optional_configuration_present | 0x58 | uint8 | constructor0; payload+20..57 unspecified | captures/model-inventory-20261023/functions/0x140f3c330.json |

**生命周期：** {'construct': 'F3C330 retains name, initializes handle/id/lock/events/listeners and configuration', 'retain': 'owner supplies native thread lifetime; handle/id use interlocked state', 'release': 'F3C2B0 installs basevtable, callsF3C130(timeout-1) unless delete_on_thread_end, destroys listener state through8083A0, destroys startStopLock and releases thread_name. No explicit WaitableEvent destructor calls appear.;F39750 polls handle+16 untilNULL, returningtrue; nonnegative timeout returnsfalse after32-bit clock deadline; negative timeout waits indefinitely with2ms waits. No join-resource ownership beyond handle field inferred', 'invalidation': 'derived owner disposal; stop may force native thread termination after wait', 'evidence': ['captures/model-inventory-20261023/functions/0x140f3c330.json', 'captures/model-inventory-20261023/functions/0x140f3c130.json', 'captures/model-inventory-20261023/functions/0x1411f1b10.json', 'captures/model-inventory-20261023/functions/0x140809670.json', 'captures/model-inventory-20261023/functions/0x140f3c2b0.json', 'captures/model-inventory-20261023/functions/0x140f3ae70.json']}

- NativeWaitableEvent：embeds at+90 and+138
- NativeListenerListState：embedded locked-list variant at+1F0
- NativeCriticalSection：inline synchronization storage at(96,)

**范围与限制：**

- Optional configuration payload32..87 is not accessed by selected constructor/stop/wait/listener paths; concrete optional type not claimed.

## NativeThreadPool

native_background_job_owner；248B selected storage extent: two16B arrays,40B OSlock at20hex,168B event at50hex; no standaloneallocation asserted

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| jobs | 0x00 | JUCE array<NativeThreadPoolJob*>;data0/cap8/countC | conditional_job_owners_and_owned_storage | captures/model-inventory-20261023/functions/0x140f3b3e0.json |
| workers | 0x10 | JUCE array<NativeThreadPoolWorker*>;data10/cap18/count1C | owned_children_and_storage | captures/model-inventory-20261023/functions/0x140f3b590.json |
| lock | 0x20 | WindowsCriticalSection;40B | embedded_os_resource | captures/model-inventory-20261023/functions/0x140f3b590.json |
| completion_event | 0x50 | NativeWaitableEvent;168B | embedded_resource | captures/model-inventory-20261023/functions/0x140f3b060.json |

**生命周期：** {'construct': 'F3B590 initializes arrays/lock/event, creates max(1,options.worker_count) workers, starts them through shared NativeThread path', 'retain': 'Jobs with delete_on_removal1 are exclusive conditional owners; workers and their pointer storage are owned.', 'release': 'F3B4B0 calls remove/cancelF3B060(timeout5000), requests thread exit and notifies listeners, stops each worker throughF3C130(timeout500), deletes OSlock,808080 releases worker objects viaF3C2B0/free, then frees jobs storage. No stronger timeout-success guarantee inferred.', 'invalidation': 'Pool embedding owner teardown; job integers/pointers are not lifetime leases', 'evidence': ['captures/model-inventory-20261023/functions/0x140f3b590.json', 'captures/model-inventory-20261023/functions/0x140f3b4b0.json', 'captures/model-inventory-20261023/functions/0x140808080.json']}

- NativeThreadPoolJob：F3B3E0 accepts only job.poolNULL; sets pool/cancel0/running0/delete1, appends underlock; alreadyqueued input is left untouched
- NativeThreadPoolWorker：constructs/owns552B workers and wakes each NativeThread.default_event312 on submission
- WindowsCriticalSection：platform lock initialized/deleted by pool
- NativeWaitableEvent：wait/reset contracts delegated to shared model
- NativeThreadPoolOptions：borrowed constructor configuration, not an owned options allocation
- ComputedCacheController：selected controller owns embeddedpool96; constructor/destructorconnection B38B00/B38990 proved

**范围与限制：**

- Bytes48hex..4Fhex between OS40B lock extent and event are unaccessed reservation/padding; no field assigned. Pool runtime scheduling optimization and OS implementation are outside selected ownership proof.

## NativeThreadPoolJob

native_job_prefix；72B constructor prefix selected inB37460; no standalone72B allocation asserted

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x00 | job interface; slot0 deleting destructor,slot1 run | static | captures/model-inventory-20261023/functions/0x140f07b40.json |
| name | 0x08 | JUCE String | owned_string_ref | captures/model-inventory-20261023/functions/0x140b37460.json |
| pool | 0x10 | NativeThreadPool* orNULL | borrowed_membership_backpointer | captures/model-inventory-20261023/functions/0x140f3b3e0.json |
| cancelled | 0x18 | uint8 atomic flag | value | captures/model-inventory-20261023/functions/0x140f07b40.json |
| running | 0x19 | uint8 atomic flag | value | captures/model-inventory-20261023/functions/0x140f07b40.json |
| delete_on_removal | 0x1A | uint8; F3B3E0 sets1 | value | captures/model-inventory-20261023/functions/0x140f3b060.json |
| listeners | 0x20 | NativeListenerListState;40B locked variant | embedded_owner | captures/model-inventory-20261023/functions/0x1408083a0.json |

**生命周期：** {'construct': 'B37460 initializes name,poolNULL,threeflags0 and40B listener state', 'retain': 'Pool membership is not reference counting; ownership depends on delete_on_removal.', 'release': '73F500 derived destructor disposes listener state through8083A0 then releases name; pool invokes dynamic slot0(flags1) after removal', 'invalidation': 'Pool completion/cancellation; no job refcount', 'evidence': ['captures/model-inventory-20261023/functions/0x140b37460.json', 'captures/model-inventory-20261023/functions/0x14073f500.json', 'captures/model-inventory-20261023/functions/0x1407486b0.json']}

- NativeThreadPool：membership pointer is borrowed; selected submission enables conditional pool deletion
- NativeListenerListState：cancel dispatch/cleanup use existing locked-list contract

## NativeThreadPoolOptions

native_constructor_argument_prefix；28B consumed prefix of pool constructor options; no totalallocation width asserted

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| name | 0x00 | JUCE String | borrowed_input_retained_by_worker_thread | captures/model-inventory-20261023/functions/0x140f3b590.json |
| worker_count | 0x08 | int32; max(1,count) | value | captures/model-inventory-20261023/functions/0x140f3b590.json |
| thread_configuration | 0x10 | uint64 passed toF3C330 | borrowed_constructor_value | captures/model-inventory-20261023/functions/0x140f3b590.json |
| priority | 0x18 | uint32 passed toF084A0 | value | captures/model-inventory-20261023/functions/0x140f3b590.json |

**生命周期：** {'construct': 'External caller prepares options; F3B590 consumes selected prefix synchronously', 'retain': 'Borrowed argument; no whole-options retain.', 'release': 'No options release by pool; workers own copied String references', 'invalidation': 'Constructor return', 'evidence': ['captures/model-inventory-20261023/functions/0x140f3b590.json']}

- NativeThreadPool：borrowed constructor configuration

## NativeThreadPoolWorker

native_pool_worker_thread；552B allocation fromF3B590; primarytable1415C0B88

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| thread | 0x00 | NativeThread;536B | inherited_owner | captures/model-inventory-20261023/functions/0x140f3b590.json |
| current_job | 0x218 | NativeThreadPoolJob* orNULL; interlocked publication | borrowed | captures/model-inventory-20261023/functions/0x140f07b40.json |
| pool | 0x220 | NativeThreadPool* | borrowed | captures/model-inventory-20261023/functions/0x140f3b590.json |

**生命周期：** {'construct': 'F3B590 allocates552B, constructs threadbase, sets currentjobNULL/poolborrowed', 'retain': 'Pool owns worker allocation.', 'release': '7FD1B0 callsF3C2B0 then frees whenflags1; pool808080 performs equivalent base disposal/free', 'invalidation': 'Pool teardown after stop policy; no independent worker refcount', 'evidence': ['captures/model-inventory-20261023/functions/0x140f3b590.json', 'captures/model-inventory-20261023/functions/0x1407fd1b0.json', 'captures/model-inventory-20261023/functions/0x140808080.json']}

- NativeThread：constructionF3C330,stopF3C130,disposalF3C2B0 reused without duplicating thread/event implementation
- NativeThreadPool：run7FD140 invokesF07B40(pool,self), waiting on shared default_event312 when no work

## NativeTimeSliceClient

native_class；{'size_bytes': 16, 'applicability': 'ReadAhead secondary8..23, stream secondary48..63, render-task prefix0..15'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native callback table* | slot0 deletingdestructor,slot1 callback returning next-delay integer | captures/model-inventory-20261023/functions/0x140e60290.json |
| next_call_time | 0x8 | int64 milliseconds token | F43C60 stores seconds*1000+millisecond component under worker.list_lock | captures/model-inventory-20261023/functions/0x140f43c60.json |

**生命周期：** {'construct': 'Containing owners inlineinitialize table/deadline;F43C60 sets registrationdeadline', 'retain': 'Worker registration stores borrowed rawpointer; no ownertransfer', 'release': 'Containing owner unregisters throughF43BA0 before destruction', 'invalidation': 'containingowner destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140f43c60.json', 'captures/model-inventory-20261023/functions/0x140f43ba0.json', 'captures/model-inventory-20261023/functions/0x140e60290.json', 'captures/model-inventory-20261023/functions/0x140b52430.json']}


## NativeTimer

native_base；40-byte native Timer prefix; basevt1415C7A58; concrete timer ctor initialization inlined

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | timer callback/deleting-destructor table* | concrete timer supplies callback slot1 | captures/model-inventory-20261023/functions/0x140ab7810.json |
| scheduler_index | 0x8 | int64 | initial-1; scheduler reorder/remove updates indexed timer | captures/model-inventory-20261023/functions/0x140f504b0.json |
| interval_ms | 0x10 | int32 | initial0 for Playback timer;positive interval means registered | captures/model-inventory-20261023/functions/0x140f504b0.json |
| scheduler | 0x18 | NativeSharedPtr<TimerScheduler> | strong owner;813DF0/813C40 promotes/creates sharedscheduler | captures/model-inventory-20261023/functions/0x140813c40.json |

**生命周期：** {'construct': 'AB7810/811DD0 inline base initialization;813DF0/813C40 obtain strong scheduler pair', 'retain': 'timer owns scheduler control; scheduler borrows timer registration pointer', 'release': 'F50A90 callsF504B0 to unregister under schedulerlock, then releases strong/weak shared control counts', 'invalidation': 'concrete timer disposal unregisters before allocation disappears', 'evidence': ['captures/model-inventory-20261023/functions/0x140ab7810.json', 'captures/model-inventory-20261023/functions/0x140811dd0.json', 'captures/model-inventory-20261023/functions/0x140813df0.json', 'captures/model-inventory-20261023/functions/0x140813c40.json', 'captures/model-inventory-20261023/functions/0x140f504b0.json', 'captures/model-inventory-20261023/functions/0x140f50a90.json']}

- NativeSharedPtr：embedded scheduler strong pair+18
- TimerScheduler：shared scheduler, common to timeout/playback timers
- TimerScheduleEntry：borrowed registration in common scheduler vector

## NativeTranslationTable

native72B parsed translation dictionary with optional owned fallback；{'allocation_bytes': 72, 'scope': 'Cleanup dependency of selected environment lifecycle. Translation/UI scripting is not added to the275-method API scope; bytes57..63 are unaccessed in these paths.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| language | 0x0 | JuceString | owned text after language: prefix | captures/model-inventory-20261023/functions/0x140f0dcc0.json |
| countries | 0x8 | JuceArrayHeader<JuceString> | owned strings parsed after countries: | captures/model-inventory-20261023/functions/0x140f0dcc0.json |
| keys | 0x18 | JuceArrayHeader<JuceString> | owned key strings | captures/model-inventory-20261023/functions/0x140f0dcc0.json |
| values | 0x28 | JuceArrayHeader<JuceString> | owned translations paired with key indices | captures/model-inventory-20261023/functions/0x140f0dcc0.json |
| comparison_flag | 0x38 | uint8 | passed to key lookup; environment producer supplies1 | captures/model-inventory-20261023/functions/0x140bd0cd0.json; captures/model-inventory-20261023/functions/0x140f0dcc0.json |
| fallback | 0x40 | NativeTranslationTable* or NULL | exclusive recursive owner | captures/model-inventory-20261023/functions/0x140f3f340.json; captures/model-inventory-20261023/functions/0x1407125d0.json |

**生命周期：** {'construct': 'BD0CD0 allocates72B, initializes empty string/arrays andNULL fallback, parses getTranslations pairs throughF0DCC0; parser replaces duplicate key values', 'retain': 'environment owns cache exclusively; arrays retain their String values', 'release': '712540 destroys recursive fallback, then values/keys/countries elements and buffers, then language; caller frees72B allocation', 'invalidation': 'replacement or environment destruction; F3F340 replaces and deletes previous fallback', 'evidence': ['captures/model-inventory-20261023/functions/0x140712540.json', 'captures/model-inventory-20261023/functions/0x1407125d0.json', 'captures/model-inventory-20261023/functions/0x140f3f340.json']}

- JuceString：owned strings
- JuceArrayHeader：three owned String arrays

**范围与限制：**

- Cleanup dependency of selected environment lifecycle. Translation/UI scripting is not added to the275-method API scope; bytes57..63 are unaccessed in these paths.

## NativeTypeError

native32B wrong-type invocation error；{'size_bytes': 32}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeScriptError | inline owned method/message | captures/model-inventory-20261023/functions/0x140bcb490.json |
| expected_type | 0x18 | JuceString | owned reference | captures/model-inventory-20261023/functions/0x140bcb490.json |

**生命周期：** {'construct': 'BCB490 formats type error and installs table14159B6B8; consumes input String owners', 'retain': 'three owned String references', 'release': '763790 releases type String then base Strings and optional allocation', 'invalidation': 'call-local error lifetime; converted error table contains copied fields', 'evidence': ['captures/model-inventory-20261023/functions/0x140763790.json']}

- NativeScriptError：base24B

## NativeUndoAction

common prefix of native model undo actions；{'minimum_access_bytes': 65}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | concrete action operations | static | captures/model-inventory-20261023/functions/0x1407a5110.json |
| target | 0x8 | NativeObjectPath | owns two vectors; one path, not two path objects | captures/model-inventory-20261023/functions/0x1407a5110.json |
| first_perform | 0x40 | uint8 | inline skip-first-perform state | captures/model-inventory-20261023/functions/0x140d9a530.json |

**生命周期：** {'construct': 'concrete ctor builds target path and initializes first_perform1', 'retain': 'UndoManager owns action after transfer', 'release': 'concrete destructor clears payload plus both path vectors', 'invalidation': 'target re-resolved by path; no raw target ownership implied', 'evidence': ['captures/model-inventory-20261023/functions/0x1407a5110.json', 'captures/model-inventory-20261023/functions/0x140d9a530.json']}

- NativeObjectPath：one inline path
- NativeUndoableActionInterface：primary virtual interface; path-bearing model actions are a specialization

## NativeUndoableActionInterface

native_interface；{'minimum_access_bytes': 8, 'virtual_contract': {'0': 'deleting destructor(this,flags)', '1': 'perform(this)->bool', '2': 'undo(this)->bool', '3': 'getSizeInUnits(this)->int32', '4': 'createCoalescedAction(this,newAction*)->owned mergedAction orNULL'}}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native undo action operation table* | abstract interface prefix; selected model actions additionally use NativeUndoAction path prefix | captures/model-inventory-20261023/functions/0x140f48f30.json |

**生命周期：** {'construct': 'concrete action constructor supplies payload/table', 'retain': 'UndoManager perform consumes passed action; success transfers to transaction, failure deletes it', 'release': 'transaction/history cleanup invokes slot0(flags1); no shared reference count', 'invalidation': 'history clear/eviction/coalescing', 'evidence': ['captures/model-inventory-20261023/functions/0x140f48f30.json']}


## NativeUnlockedListenerArray

container；16-byte unlocked listener-array payload in813F70

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| data | 0x0 | native listener interface** | owns pointer storage; clear frees when capacity!=0 | captures/model-inventory-20261023/functions/0x140813f70.json |
| capacity | 0x8 | int32 | clear conditionally frees data then sets0 | captures/model-inventory-20261023/functions/0x140813f70.json |
| count | 0xc | int32 | clear sets0 before releasing storage | captures/model-inventory-20261023/functions/0x140813f70.json |

**生命周期：** {'construct': 'A95F10 initializes empty16Bpayload within32Bcontrol, rejects duplicate rawlistener, grows pointerbacking via703490 and appends8B pointer', 'retain': 'shared owner via NativeListenerListState.listeners', 'release': '813F70 clears count, frees data, zeroes pointer/capacity; shared control later releases payload;720720 laststrong clearscount and freesbacking;810190 lastweak frees containing32Bcontrol', 'invalidation': 'last shared owner release', 'evidence': ['captures/model-inventory-20261023/functions/0x140813f70.json', 'captures/model-inventory-20261023/functions/0x140813fe0.json']}

- NativeUnlockedListenerControl：embedded16B payload of32Bcontrol

## NativeUnlockedListenerControl

control_block；{'size_bytes': 32, 'vtable': '0x1415C73F8', 'applicability': 'selected ValueTree listener-family specialization; other families may use other tables'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| control | 0x0 | NativeSharedControlBlock | strong8/weak12 initialized1/1 | captures/model-inventory-20261023/functions/0x140a95f10.json |
| payload | 0x10 | NativeUnlockedListenerArray | embedded16B owning pointer-array header | captures/model-inventory-20261023/functions/0x140a95f10.json |

**生命周期：** {'construct': 'A95F10 lazy CAS0->1 builds32Bcontrol and empty16Bpayload; sibling40Biteration owner; phase publishes2', 'retain': 'NativeListenerListState sharedpair owns payload; listener raw pointers remain borrowed', 'release': '720720 clearscount28/freesdata16;70F180 forwards finalweak to810190(flags1), which frees32Bcontrol', 'invalidation': 'Lastweakrelease', 'evidence': ['captures/model-inventory-20261023/functions/0x140a95f10.json', 'captures/model-inventory-20261023/functions/0x140720720.json', 'captures/model-inventory-20261023/functions/0x140810190.json', 'captures/model-inventory-20261023/functions/0x14070f180.json']}

- NativeSharedControlBlock：16-byte prefix
- NativeUnlockedListenerArray：embedded payload16

## NativeUrl

native_owned_parsed_url；80B parsed URL value; group78 profileImageUrl/C8 audioSampleUrl; AACDB0 constructsfromownedStringthroughEF1820

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| url | 0x00 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x1407038f0.json |
| buffer | 0x08 | NativeBinaryBlock;16Binlinevalue | embedded_owned_byte_buffer | captures/model-inventory-20261023/functions/0x140f3d8b0.json; captures/model-inventory-20261023/functions/0x140f3ea00.json |
| strings18 | 0x18 | JUCEarray<JuceString>;16Bheader | owned_array_String_elements | captures/model-inventory-20261023/functions/0x1407038f0.json |
| strings28 | 0x28 | JUCEarray<JuceString>;16Bheader | owned_array_String_elements | captures/model-inventory-20261023/functions/0x1407038f0.json |
| text38 | 0x38 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x1407038f0.json |
| shared_objects | 0x40 | JUCEarray<RefCountedNativeObject*>;8Bpointerelements | owned_array_intrusive_shared_elements | captures/model-inventory-20261023/functions/0x140706340.json; captures/model-inventory-20261023/functions/0x140718ad0.json |

**生命周期：** {'construct': 'AAF210/AAF620 emptyinitialize2Stringsand4arrayheaders;subsequent metadata population is outside the selected projection;714190 copyconstructorretainsString0/38,constructsindependentMemoryBlock8 viaF3EA00,deepcopiesStringarrays18/28 via71D1C0,andcopiesintrusivepointerarray40 via7179B0', 'retain': "718AD0 independentlycopiesStrings,Stringarraysandbuffer; pointerarray40getsindependent8Bbuffer andincrementseachnonnullpointee'sint32refcount8; noNativeSharedPtrcontrolpairfortheseelements", 'release': '7038F0 disposesrecords40through706340thenbufferfree,releasesString38,clearsStringarrays28/18through7063E0andfreesbuffers,freesPODbuffer8,releasesString0', 'invalidation': 'Registrygroupdestruction', 'evidence': ['captures/model-inventory-20261023/functions/0x1407038f0.json']}

- JuceString：owns2Stringsand2Stringarrays;standardtextheaderretain/release
- RefCountedNativeObject：array40 holdsintrusiveowners;718AD0 retainsrefs8,706340 releasesrefs8 andvirtual-deletesflags1whenlast
- NativeBinaryBlock：16Bpointer/bytecountat8;inlineheader,URLdestructoronlyfreespayloadnotheader

**语义未定：**

- URL parameter/body field names remain unknown; retained intrusive objects use the proved RefCountedNativeObject prefix.

**范围与限制：**

- URLparameter/bodyfieldsemanticnames; concreteintrusivepointeesonlyretained/releasedthroughRefCountedNativeObjectprefixinthesemethodpaths.80Bcopy/assignment/destruction,widthsandownershipareclosed.

## NativeValueTreeChildAddedContext

native16B synchronous child-added callback payload；{'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| parent | 0x0 | NativeValueTreeHandle* | borrowed pointer tocall-local strong handle | captures/model-inventory-20261023/functions/0x14080cb90.json |
| child | 0x8 | NativeValueTreeHandle* | borrowed pointer tocallee-owned by-value handle | captures/model-inventory-20261023/functions/0x14080cb90.json |

**生命周期：** {'construct': '80CB90 builds parenthandle andtwo-pointer payload;80E3A0 copies16B payload for synchronousancestor dispatch', 'retain': 'payload doesnot itself retain; pointed handles own their node references', 'release': '80CB90 releases parenthandle andcallsF4AE50 onits consumedchildhandle afterdispatch', 'invalidation': 'dispatchreturn; callbacks must not retain these stackaddresses', 'evidence': ['captures/model-inventory-20261023/functions/0x14080cb90.json', 'captures/model-inventory-20261023/functions/0x14080e3a0.json']}

- NativeValueTreeListener：slot2 callback target

## NativeValueTreeHandle

native value-tree node owner plus listener state；{'storage_extent_bytes': 48, 'minimum_access_bytes': 44, 'scope': 'Pointer plus40B listener state; selected constructors write throughmodeDWORD+40, no meaning assigned to trailing4B alignment storage.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| node | 0x0 | NativeValueTreeNode* or NULL | strong native refs+8 owner | captures/model-inventory-20261023/functions/0x140f4a950.json; captures/model-inventory-20261023/functions/0x140f4ae50.json |
| listeners | 0x8 | NativeListenerListState | inline40B independent listener list state | captures/model-inventory-20261023/functions/0x140f4ae50.json; captures/model-inventory-20261023/functions/0x140a95f10.json |

**生命周期：** {'construct': 'F4A950 finds or creates named80B child, increments node refs, initializes empty listener state; result takes strong owner from temporary', 'retain': 'node strong ownership is independent of optional listener-state shared allocations', 'release': 'F4AE50 removes handle address from node registrations when listener mode2 andnonempty; destroys list through71B880; releases node, invokes80C830 andfree atlastref', 'invalidation': 'handle disposal removes borrowed registration; outernode owner keeps tree alive', 'evidence': ['captures/model-inventory-20261023/functions/0x140f4ae50.json', 'captures/model-inventory-20261023/functions/0x14080eac0.json']}

- NativeValueTreeNode：strong node owner
- NativeListenerListState：inline shared listener machinery

**范围与限制：**

- Pointer plus40B listener state; selected constructors write throughmodeDWORD+40, no meaning assigned to trailing4B alignment storage.

## NativeValueTreeListener

borrowed value-tree listener interface used by selected attach/detach paths；{'minimum_access_bytes': 8, 'virtual_operations': {'0x10': 'void child_added(listener*,NativeValueTreeHandle* parent,NativeValueTreeHandle* child)', '0x28': 'void parent_changed(listener*,NativeValueTreeHandle* item)'}, 'scope': 'Only operations reached by selected get-or-create/configuration andnodecleanup paths; other ValueTree/UI listener methods are not added to API scope.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | native listener operation table* | static implementation table | captures/model-inventory-20261023/functions/0x14080fbc0.json; captures/model-inventory-20261023/functions/0x14080f760.json |

**生命周期：** {'construct': 'external listener implementation supplies object; ValueTree handlelist stores borrowed pointers', 'retain': 'listener lists do not retain concrete listener object', 'release': 'external owner unregisters/destroys listener; selected dispatch only invokes it', 'invalidation': 'callback arguments borrowed for synchronouscall; handles keep theirnodes strongly alive duringcall', 'evidence': ['captures/model-inventory-20261023/functions/0x14080fbc0.json', 'captures/model-inventory-20261023/functions/0x14080f760.json']}

- NativeValueTreeHandle：borrowed callback arguments

**范围与限制：**

- Only operations reached by selected get-or-create/configuration andnodecleanup paths; other ValueTree/UI listener methods are not added to API scope.

## NativeValueTreeNode

native80B shared tree node with named Var properties；{'allocation_bytes': 80, 'callback_scope': '80D6E0 attaches child withstrongref/borrowedparent then80CB90 dispatches child-added upancestors through80E3A0/80FBC0 andconsumes its by-valuechildhandle.80D030 recursively visitsdescendants then80E920/80F760 dispatchesparentchanged with a temporarystrong handle.', 'callback_evidence': ['captures/model-inventory-20261023/functions/0x14080d6e0.json', 'captures/model-inventory-20261023/functions/0x14080cb90.json', 'captures/model-inventory-20261023/functions/0x14080e3a0.json', 'captures/model-inventory-20261023/functions/0x14080fbc0.json', 'captures/model-inventory-20261023/functions/0x14080d030.json', 'captures/model-inventory-20261023/functions/0x14080e920.json', 'captures/model-inventory-20261023/functions/0x14080f760.json'], 'callback_lifetime': 'For multiple registered handles the dispatchers copy addresses totemporary8B-pointer array and recheckcurrent membership before eachcall; perhandle listener list usesexisting shared iteration state. This does not establish arbitrary concurrent/reentrant lifetime safety.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | RefCountedNativeObject | vptr1415C7450 andrefs+8 | captures/model-inventory-20261023/functions/0x140f4a950.json |
| type_name | 0x10 | interned JuceString | owned node name | captures/model-inventory-20261023/functions/0x140f4a950.json |
| properties | 0x18 | JuceArrayHeader<PropertyEntry> | owns24B key/Var entries and storage | captures/model-inventory-20261023/functions/0x140f4ad20.json; captures/model-inventory-20261023/functions/0x14080a160.json |
| children | 0x28 | JuceArrayHeader<NativeValueTreeNode*> | owns one strong reference per child plus pointer storage | captures/model-inventory-20261023/functions/0x14080c830.json; captures/model-inventory-20261023/functions/0x14080ed00.json |
| registered_handles | 0x38 | JuceArrayHeader<NativeValueTreeHandle*> | owns sorted pointer storage; handles borrowed | captures/model-inventory-20261023/functions/0x14080eb90.json; captures/model-inventory-20261023/functions/0x14080eac0.json |
| parent | 0x48 | NativeValueTreeNode* or NULL | borrowed parent; parent owns childstrong reference | captures/model-inventory-20261023/functions/0x14080c830.json |

**生命周期：** {'construct': 'F4A950 allocates80B, refs0, retains interned type andemptyarrays;80D6E0 attaches to parent; returnedhandle retains separately', 'retain': 'native atomic refs+8; property gettersF4AD20 copy returnedVar, no borrowedVar escape', 'release': '80C830 clears childparent before detaching/releasing, dispatches change callbacks, frees borrowedhandle array, childstrong array, propertyVars/keys/storage, typename; caller freesnode', 'invalidation': 'laststrong owner; registered handles are notowned through registration array', 'evidence': ['captures/model-inventory-20261023/functions/0x14080c830.json', 'captures/model-inventory-20261023/functions/0x14080ed00.json', 'captures/model-inventory-20261023/functions/0x14080a160.json']}

- RefCountedNativeObject：primary base
- PropertyEntry：owned named values
- NativeValueTreeHandle：borrowed address registrations
- NativeValueTreeChildAddedContext：synchronous attachment notification
- NativeValueTreeParentChangedContext：synchronous parent-change notification

## NativeValueTreeParentChangedContext

native8B synchronous parent-change callback payload；{'size_bytes': 8}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| item | 0x0 | NativeValueTreeHandle* | borrowed pointer tocall-local stronghandle | captures/model-inventory-20261023/functions/0x14080e920.json |

**生命周期：** {'construct': '80D030 keeps node instrongtemporaryhandle;80E920 makesone-pointer context', 'retain': 'payload doesnotretain; temporaryhandle owns node', 'release': '80D030 destroys temporaryhandle aftersynchronous dispatch', 'invalidation': 'dispatchreturn', 'evidence': ['captures/model-inventory-20261023/functions/0x14080d030.json', 'captures/model-inventory-20261023/functions/0x14080f760.json']}

- NativeValueTreeListener：slot5 callback target

## NativeWaitableEvent

embedded_value；168-byte embedded event; layout matches JUCE7.0.12 WaitableEvent; linked version not established

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| manual_reset | 0x0 | uint8 boolean | F3C330 initializes0 for both Thread events | captures/model-inventory-20261023/functions/0x140f3c330.json |
| mutex | 0x8 | native mutex storage; observed80-byte span | F3AE70 locks/unlocks; overflow guard accesses event+84 | captures/model-inventory-20261023/functions/0x140f3ae70.json |
| condition | 0x58 | native condition variable storage; observed72-byte span | F3AE70 invokes notify helper9E8720 | captures/model-inventory-20261023/functions/0x140f3ae70.json |
| triggered | 0xa0 | uint8 boolean | constructor0; signal under mutex sets1 | captures/model-inventory-20261023/functions/0x140f3ae70.json |

**生命周期：** {'construct': 'F3C330 inlines both event initializations', 'retain': 'embedded; no independent owner', 'release': 'containing Thread lifetime; independent event destructor not captured', 'invalidation': 'containing Thread disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140f3c330.json', 'captures/model-inventory-20261023/functions/0x140f3ae70.json']}


**范围与限制：**

- Exact linked STL implementation of opaque mutex/condition storage and unselected standalone reset entry ABI are not asserted. Selected wait/signal member boundaries and ownership are established.

## NativeWavAudioFormat

native_class；{'size_bytes': 32, 'vtable': '0x1415B9C50', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140b54f90.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | native format table* | selectedslot0 deletingdestructor7DB1F0;slot14 factoryadapterE79740 | captures/model-inventory-20261023/functions/0x140ec5db0.json |
| name | 0x8 | JuceString | owned reference-counted UTF8 WAV file | captures/model-inventory-20261023/functions/0x140ec5db0.json |
| extensions | 0x10 | JuceArrayHeader<JuceString> | owned16B tokenarray;F37960 tokenizes .wav .bwf | captures/model-inventory-20261023/functions/0x140f37960.json |

**生命周期：** {'construct': 'EC5DB0 constructs32B object; native factory owned by task951456', 'retain': 'B54F90 replaces/deletes previous format', 'release': '7DB1F0->EC5740 sets base table,7063E0 releases each extension String, frees arraybacking16, decrements name8 nativeString refcount (free on-1), optionalflags1 frees32B', 'invalidation': 'task disposal/replacement', 'evidence': ['captures/model-inventory-20261023/functions/0x140ec5db0.json', 'captures/model-inventory-20261023/functions/0x140b54f90.json', 'captures/model-inventory-20261023/functions/0x140f37960.json', 'captures/model-inventory-20261023/functions/0x1407db1f0.json', 'captures/model-inventory-20261023/functions/0x140e79740.json', 'captures/model-inventory-20261023/functions/0x140ec5740.json']}

- JuceString：owns name andextension strings

**范围与限制：**

- Existing host exportstate owned by session task; selected Playback.play itself does not populate this initiallyNULL taskmember. Concrete encoding implementation is outside selected data-model contract.

## NativeWeakPtr

native weak owner pair；{'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| pointer | 0x0 | T* | borrowed; requires successful strong-lifetime check | captures/model-inventory-20261023/functions/0x140bc9e10.json |
| control | 0x8 | NativeSharedControlBlock* | owns weak count | captures/model-inventory-20261023/functions/0x140bc9e10.json |

**生命周期：** {'construct': 'copy pointer/control from live owner', 'retain': 'increment control+0C', 'release': 'last weak calls control virtualslot1', 'invalidation': 'pointee invalid after strong count0', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc9e10.json']}

- NativeSharedControlBlock：owns weak control reference

## NativeWindowClassRegistrationInput

native80B transient private message-window class registration record；{'size_bytes': 80}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| size_and_style | 0x0 | uint64 packed {uint32 size=80,uint32 style=0} | inline input | captures/model-inventory-20261023/functions/0x1407b26f0.json |
| message_callback | 0x8 | native function* | borrowed code pointer812DA0 | captures/model-inventory-20261023/functions/0x1407b26f0.json |
| class_extra_bytes | 0x10 | int32 initialized0 | inline input | captures/model-inventory-20261023/functions/0x1407b26f0.json |
| window_extra_bytes | 0x14 | int32 initialized4 | inline input | captures/model-inventory-20261023/functions/0x1407b26f0.json |
| module | 0x18 | uint64 native module handle | borrowed platform module | captures/model-inventory-20261023/functions/0x1407b26f0.json |
| optional_resources | 0x20 | byte[32] initialized0 | four NULL platform resource/name pointers | captures/model-inventory-20261023/functions/0x1407b26f0.json |
| class_name | 0x40 | const UTF16* | borrowed temporary generated class name | captures/model-inventory-20261023/functions/0x1407b26f0.json |
| small_icon | 0x48 | uint64 initialized0 | NULL optional platform resource | captures/model-inventory-20261023/functions/0x1407b26f0.json |

**生命周期：** {'construct': '7B26F0 fully initializes80B stack record and submits it synchronously to platform registration; resulting uint16 token then selects private native message target creation', 'retain': 'record itself is stack-only; no host ownership or refcount', 'release': 'stack record expires after registration call; temporary class-name String cleaned before return', 'invalidation': 'borrowed record and string buffers only valid through constructor; persistent platform resources are represented by16B descriptor', 'evidence': ['captures/model-inventory-20261023/functions/0x1407b26f0.json']}

- NativeMessageWindowRegistration：persistent output token/handle
- JuceString：temporary generated class-name source

## NestedObject

native polymorphic model base；{'lazy_ownership': '75F380 allocates two distinct8B cells containing the same adjusted raw model pointer, each with24B control block. Model owns both strongly; handles copy first strongly and second weakly.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | NestedObject method table* | static | captures/revalidation-20261020/nested-bindings/types-v1/report.json |
| model_cell | 0x8 | NativeSharedPtr<NativeModelCell> | strong owner of indirection cell | captures/model-inventory-20261023/functions/0x140709990.json; captures/model-inventory-20261023/functions/0x14075f4d0.json |
| lifetime_marker | 0x18 | NativeSharedPtr<NativeModelCell> | second independently allocated8B cell; sole strong owner is model | captures/model-inventory-20261023/functions/0x14075f380.json; captures/model-inventory-20261023/functions/0x140709990.json |
| index_provider | 0x28 | IndexProvider* | borrowed parent/provider | captures/revalidation-20261020/nested-bindings/static-v1/functions/getIndexInParent_body.json |

**生命周期：** {'construct': 'concrete class constructor; offsets relative to RTTI-adjusted NestedObject base', 'retain': 'a wrapper reference does not itself guarantee raw model lifetime', 'release': 'container ownership and concrete deleting destructor', 'invalidation': 'removal/reload may kill target; provider indices can change on reorder', 'evidence': ['captures/revalidation-20261020/nested-bindings/types-v1/report.json', 'captures/revalidation-20261020/nested-bindings/static-v1/functions/isMemoryManaged_body.json']}

- IndexProvider：index and parent navigation
- NativeSharedPtr：two inline strong owners released by709990
- NativeModelCell：indirection shared with native wrappers

## Note

native_cpp_model；RTTI TD 0x1418B0878; Note primary table 0x14159CCD0; secondary time table 0x14159CCA8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| index_provider | 0x28 | polymorphic ParentObject/index-provider* | borrowed | sdk/backend/live/sv_layout.h:2258 |
| time_interface | 0x38 | secondary polymorphic time subobject | embedded | sdk/backend/live/sv_layout.h:2200 |
| lyrics | 0x48 | JUCE String UTF-8 text pointer | owned_string | sdk/backend/live/sv_layout.h:1392 |
| phonemes | 0x50 | JUCE String UTF-8 text pointer | owned_string | sdk/backend/live/sv_layout.h:1393 |
| rap_accent | 0x58 | JUCE String UTF-8 text pointer | owned_string | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_getRapAccent_body.json |
| musical_type | 0x60 | int32 enum (0 projects to sing; nonzero to rap) | value | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_getMusicalType_body.json |
| pitch | 0x64 | int32 MIDI | value | sdk/backend/live/sv_layout.h:2157 |
| detune | 0x68 | int32 cents | value | sdk/backend/live/sv_layout.h:2243 |
| onset | 0x70 | int64 group-local blick | value | sdk/backend/live/sv_layout.h:2182 |
| duration | 0x78 | int64 blick | value | sdk/backend/live/sv_layout.h:2183 |
| attributes | 0x80 | NoteAttributes | embedded | sdk/backend/live/sv_layout.h:2289 |
| language | 0xB8 | JUCE String UTF-8 text pointer; aliases attributes.language | owned_string | sdk/backend/live/sv_layout.h:2272 |
| retakes | 0xC8 | RetakeList | embedded | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_getRetakes_body.json |
| time_snapshot_active | 0x118 | uint8 | value | sdk/backend/live/sv_layout.h:2235 |
| saved_onset | 0x120 | int64 blick | value | sdk/backend/live/sv_layout.h:2236 |
| saved_duration | 0x128 | int64 blick | value | sdk/backend/live/sv_layout.h:2237 |
| edit_clone | 0x130 | Note* | group_transaction_owned | sdk/backend/live/sv_layout.h:2180 |
| own_identity | 0x40 | JUCE String generated from fresh identifier | owned_string | captures/model-inventory-20261023/functions/0x140beacd0.json |

**生命周期：** {'construct': '0x138-byte allocation/ctor 0x140BEACD0; SDK uses official factory owner', 'retain': 'Raw model pointer is borrowed; a native OBJECT Var owns its separate binding wrapper.', 'release': 'Deleting76B9B0->BE99A0 deletes clone130 by virtual slot0(flags1), destroys embeddedRetakesC8 via76B570 and attrs80 via728290, releases own identity40/lyrics48/phonemes50/accent58 String refs, disposes generic metadata30 and NestedObject base709990; flags&1 then frees raw Note', 'invalidation': 'Removal, project replacement, session-discard for untransferred factory values; re-resolve after redo', 'evidence': ['sdk/backend/live/sv_layout.h:2300', 'captures/model-inventory-20261023/functions/0x14076b9b0.json', 'captures/model-inventory-20261023/functions/0x140be99a0.json', 'captures/model-inventory-20261023/functions/0x140be99a0.json', 'captures/model-inventory-20261023/functions/0x14076b570.json', 'captures/model-inventory-20261023/functions/0x140728290.json']}

- NoteGroup：attached through polymorphic index provider; not a direct typed group pointer
- Note：pending transaction clone supplies effective pitch; effective times use saved fields
- RetakeList：embedded at +0xC8, returned through independent OBJECT binding wrapper
- ScriptableNestedObject：tQmD base at0; includesDnV->r7 primarymodelchain
- ScriptDataOwner：nonpolymorphicownerbase at30, provedRTTI PMD mdisp48

**语义未定：**

- Unexposedfieldsemantics outsideprovedlayout; basehierarchy andadjustments nowprovedbyoriginalPE RTTI.

## NoteAttributes

embedded_native_structure；SvHostNoteAttributes; 72-byte diagnostic read shape, Note+0x80

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| overrides | 0x00 | float32[8] in order rTone,rIntonation,dF0VbrMod,expValueX,expValueY,cTimeDispersion,cPhraseTailDispersion,cPitchDispersion; NaN means unset override | value | sdk/backend/live/sv_layout.h:2291; captures/revalidation-20261018/note-attributes-v1/bounds-static-v1/attributeBuilder.json |
| phoneme_data | 0x20 | PhonemeAttributes* contiguous allocation | owned_array | sdk/backend/live/sv_layout.h:2293 |
| phoneme_capacity | 0x28 | int32 | value | sdk/backend/live/sv_layout.h:2294 |
| phoneme_count | 0x2C | int32 | value | sdk/backend/live/sv_layout.h:2294 |
| even_syllable_duration | 0x30 | uint8 boolean | value | sdk/backend/live/sv_layout.h:2295 |
| muted | 0x31 | uint8 boolean | value | sdk/backend/live/sv_layout.h:2295 |
| language | 0x38 | JUCE String UTF-8 text pointer | owned_string | sdk/backend/live/sv_layout.h:2297 |
| phoneset | 0x40 | JUCE String UTF-8 text pointer | owned_string | sdk/backend/live/sv_layout.h:2297 |

**生命周期：** {'construct': 'Note ctor supplies eight qNaN overrides, even=1, muted=0 and empty strings/phonemes', 'retain': 'BEA410 independently allocates/copies20-byte phoneme records with raw memcpy (including fifth word), copies float bits/booleans, atomically retains language/phoneset String buffers; no separate attrs model retain', 'release': '728290 decrements phoneset+40/language+38 String refs (free at-1), resets phoneme count+2C, frees array+20 throughA16150', 'invalidation': 'Owning Note destruction; internal array/string replacement', 'evidence': ['sdk/backend/live/sv_layout.h:2307', 'captures/model-inventory-20261023/functions/0x140bea410.json', 'captures/model-inventory-20261023/functions/0x140728290.json']}

- Note：embedded canonical values; clone may hold an independent copy
- PhonemeAttributes：owns contiguous 20-byte records

## NoteChangeFlags

native_six_boolean_change_record；BE8E10 output;6bytes embedded atNoteChangeOperation1C

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| pitch_override_or_dispersion | 0x00 | uint8 boolean; rTone/rIntonation/dF0VbrMod and3dispersionfloats | value | captures/model-inventory-20261023/functions/0x140be8e10.json |
| dispersion_or_syllable_duration | 0x01 | uint8 boolean;3dispersionfloats/evenSyllableDuration | value | captures/model-inventory-20261023/functions/0x140be8e10.json |
| phoneme_records | 0x02 | uint8 boolean; count/recordcomparisonBEA600 | value | captures/model-inventory-20261023/functions/0x140be8e10.json |
| language_or_phoneset | 0x03 | uint8 boolean; StringB8/C0 contentcomparison | value | captures/model-inventory-20261023/functions/0x140be8e10.json |
| expression_coordinates | 0x04 | uint8 boolean;expValueX/Y | value | captures/model-inventory-20261023/functions/0x140be8e10.json |
| muted | 0x05 | uint8 boolean | value | captures/model-inventory-20261023/functions/0x140be8e10.json |

**生命周期：** {'construct': 'BE8E10 initializes4B+2B zero,setsindividualbytes to1 accordingtosnapshotdifferences', 'retain': 'Valuecopied withDWORD+WORD loads/stores', 'release': 'Inlinevalue,noheaprelease', 'invalidation': 'Stack/result/owningoperation lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140be8e10.json']}

- Note：comparescanonicalNote againstownedclone130; absentclone yieldsallzero; floatingunorderedclassificationhandledviaA1A490
- NoteChangeOperation：copiedinline intooperation1C..21; notbitpackedDWORD mask

## NoteChangeOperation

native_notification_operation；40-byte descriptor vtable14159D968

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x140722510.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| index | 0x18 | int32 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| changes | 0x1C | NoteChangeFlags | inline6B_value | captures/model-inventory-20261023/functions/0x140be8e10.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x140722510.json', 'captures/model-inventory-20261023/functions/0x140722510.json']}

- NoteGroup：host-built descriptor transfers intoD9B120(Group,op,async0)
- NoteChangeFlags：sixBooleanbytescopiedat1C fromBE8E10; noencodedbitmaskinference
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## NoteCollectionOperation

native_notification_operation；40-byte descriptor vtable14159D7A8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x140722510.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| index | 0x18 | int32 | value | captures/revalidation-20261018/note-collection-setters-v1/static-v1/addCore.json |
| removal | 0x1C | uint8 boolean | value | captures/revalidation-20261018/note-collection-setters-v1/static-v1/removeCore.json |
| removed_note | 0x20 | Note* orNULL | borrowed_until_core_deletes_after_dispatch | captures/revalidation-20261018/note-collection-setters-v1/static-v1/removeCore.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/revalidation-20261018/note-collection-setters-v1/static-v1/removeCore.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x140722510.json', 'captures/model-inventory-20261023/functions/0x140722510.json']}

- Note：remove descriptor includes complete Note pointer; native core deletes after dispatch
- NoteGroup：host-built descriptor transfers intoD9B120(Group,op,async0)
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## NoteCollectionUndoAction

native_undo_action；ctor 0x140773750; vtable 0x14159DAF0; native add allocates392 bytes

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x08 | NativeObjectPath | owned_path | captures/revalidation-20261018/note-collection-setters-v1/static-v2/pointCollectionActionCtor.json |
| first_perform | 0x40 | uint8 | value | captures/revalidation-20261018/note-collection-setters-v1/static-v2/pointCollectionActionCtor.json |
| index | 0x48 | int32 | value | captures/revalidation-20261018/note-collection-setters-v1/static-v2/pointCollectionActionCtor.json |
| operation_direction | 0x4C | uint8 | value | captures/revalidation-20261018/note-collection-setters-v1/static-v2/pointCollectionActionCtor.json |
| note_snapshot | 0x50 | Note (ctor BEACD0 then payload copy BE9440) | embedded_owned_snapshot | captures/revalidation-20261018/note-collection-setters-v1/static-v2/pointCollectionActionCtor.json |
| selector_vector_alias | 0x20 | StdVectorInt32 (alias of target_path.selectors) | owned_path | captures/model-inventory-20261023/functions/0x140773810.json |

**生命周期：** {'construct': 'Ctor copies Note under collection lock; shared target resolver path', 'retain': 'UndoManager owns action; no public retain', 'release': '773810 destroys embedded Note50 viaBE99A0, then path.selectors vector20 and path.indices vector08 via7035C0; flags&1 frees action.', 'invalidation': 'Action history discard; inserted child lifetime independent of embedded snapshot', 'evidence': ['captures/revalidation-20261018/note-collection-setters-v1/static-v2/pointCollectionActionCtor.json', 'captures/model-inventory-20261023/functions/0x140773810.json']}

- Note：contains embedded payload snapshot; redo insertion allocates/copies a NEW Note
- NoteGroup：resolves target path+RTTI before applying insertion/removal with history0
- NativeObjectPath：one56B path ataction08; its indices vector isaction08,selectors vectoraction20,flagsaction38/39

## NoteDirtyOperation

native_notification_operation；24-byte payload-free descriptor vtable14159CC90; distinct fromCC60 property descriptor

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070cc70.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/model-inventory-20261023/functions/0x140bbce80.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json']}

- Note：official setOnset/setDetune inline descriptor; other numeric/time setters callNote_notifyDirty(BEAB20)
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## NoteEditUndoAction

native_undo_action；704-byte action inline constructed byC104F0; vtable0x14159DD80; distinct from392B collection action

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x08 | NativeObjectPath | owned_path | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| first_perform | 0x40 | uint8 initialized1 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| old_index | 0x48 | int32 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| new_index | 0x4C | int32 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| old_note | 0x50 | Note | embedded312B_owned_snapshot | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| new_note | 0x188 | Note | embedded312B_owned_snapshot | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |

**生命周期：** {'construct': 'C104F0 history1 allocates704B,constructs path08,constructs/copies2Notes viaBEACD0/BE9440', 'retain': 'C156B0 redo resolves Group path/currentNote atoldindex48,refusesNote118pending,prepares,copiesnewNote188 viaBE9440,notifies,commits(old48,new4C,history0). C158B0 undo resolvesnewindex4C,copiesoldNote50,commits(new4C,old48,history0). RawtargetNote is re-resolved,not persisted.', 'release': '773A70 destroys newNote188 thenoldNote50 viaBE99A0,destroys pathselectors20/indices08,flags&1 frees704B action', 'invalidation': 'UndoManager history clear/branch disposal destroys embedded snapshots; owning Note clone130 detached and deleted at commit', 'evidence': ['captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json', 'captures/model-inventory-20261023/functions/0x140773a70.json', 'captures/model-inventory-20261023/functions/0x140c156b0.json', 'captures/model-inventory-20261023/functions/0x140c158b0.json']}

- Note：Group prepare savesNote clone130; commit copies clone into old snapshot50,current Note into new188,then deletes detached clone
- NativeObjectPath：56B path resolves owning Group,not a retained raw Group pointer
- NoteGroup：C109B0/C104F0 own Note-specific prepare/commit transaction and sorted-index update

## NoteGroup

native_cpp_model；RTTI TD 0x1418AFDF0; primary table 0x14159DCC0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| name | 0x38 | JUCE String UTF-8 text pointer | owned_string | sdk/backend/live/sv_layout.h:2358 |
| uuid | 0x40 | JUCE String UTF-8 text pointer | owned_string | sdk/backend/live/sv_layout.h:2359 |
| note_collection | 0x58 | ModelChildCollection | embedded | sdk/backend/live/sv_layout.h:1439 |
| note_data | 0x88 | Note** | owned_children | sdk/backend/live/sv_layout.h:1453 |
| note_count | 0x94 | int32 | value | sdk/backend/live/sv_layout.h:1462 |
| pitch_control_data | 0x1B0 | PitchControl** | owned_children | sdk/backend/live/sv_layout.h:1115 |
| pitch_control_capacity | 0x1B8 | int32 | value | sdk/backend/live/sv_layout.h:1121 |
| pitch_control_count | 0x1BC | int32 | value | sdk/backend/live/sv_layout.h:1122 |
| scale | 0x298 | ScaleDefinition | embedded | sdk/backend/live/sv_layout.h:2376 |
| deferred_control_data | 0x2B0 | native control pointer array | transaction_owned | sdk/backend/live/sv_layout.h:1231 |
| unfinished_note_edits | 0x2C0 | int32 counter | value | sdk/backend/live/sv_layout.h:1403 |
| child_snapshot_count | 0x2C4 | int32 counter (distinct control/child snapshot path) | value | sdk/backend/live/sv_layout.h:1419 |
| child_snapshot_active | 0x2C9 | uint8 commit-internal flag | value | sdk/backend/live/sv_layout.h:1187 |
| automation_data | 0x48 | Automation** | owned_children | captures/model-inventory-20261023/functions/0x140c09e90.json |
| automation_capacity | 0x50 | int32 | value | captures/model-inventory-20261023/functions/0x140c09e90.json |
| automation_count | 0x54 | int32 | value | captures/model-inventory-20261023/functions/0x140c09e90.json |
| secondary_automation_data | 0x170 | Automation** (distinct array) | owned_children | captures/model-inventory-20261023/functions/0x140c09e90.json |
| secondary_automation_capacity | 0x178 | int32 | value | captures/model-inventory-20261023/functions/0x140c09e90.json |
| secondary_automation_count | 0x17C | int32 | value | captures/model-inventory-20261023/functions/0x140c09e90.json |
| pitch_control_collection | 0x180 | ModelChildCollection | embedded_owned_collection | captures/model-inventory-20261023/functions/0x140c12f20.json |
| pending_note_range | 0x2A0 | int64[2] union of prepared note intervals | transaction_value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/prepare.json |
| note_commit_active | 0x2C8 | uint8 commit-internal flag; distinct from child snapshot2C9 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| deferred_control_capacity | 0x2B8 | int32 | value | captures/revalidation-20261018/selection-parent-counters-v1/static-v5/group_child_snapshot_release.json; captures/model-inventory-20261023/functions/0x140c12f20.json |
| deferred_control_count | 0x2BC | int32 | value | captures/revalidation-20261018/selection-parent-counters-v1/static-v5/group_child_snapshot_release.json; captures/model-inventory-20261023/functions/0x14076de10.json |

**生命周期：** {'construct': 'Official factory/clone; project library or track inline main group owns attached models', 'retain': 'Raw model pointer is borrowed; a native OBJECT Var owns its separate binding wrapper.', 'release': 'Deleting774230->76DE10 resets deferred2BC/frees2B0; destroys locked control180 and Note58 collections through76DF00; clears owned Automation arrays170/48 via70FA00 then frees arrays; releasesUUID40/name38; disposesmetadata30; base709990; flags&1 frees rawGroup. Embedded Track mainGroup destructor uses76DE10 without freeing subobject.', 'invalidation': 'Project replacement/removal; child redo can replace instances', 'evidence': ['sdk/backend/live/sv_layout.h:2320', 'captures/model-inventory-20261023/functions/0x140774230.json', 'captures/model-inventory-20261023/functions/0x14076de10.json', 'captures/revalidation-20261020/group-clone/static-v1/childContainerDestroy.json', 'captures/revalidation-20261020/group-clone/static-v1/childContainerClear.json']}

- Note：owns sorted child collection; getter returns borrowed raw child before binding-wrapper creation
- PitchControl：owns pitch controls and deferred edit snapshots
- Automation：owns distinct primary48 and secondary170 pointer arrays; getParameter returns an independently owned binding wrapper around a borrowed Automation model; element teardown70FA00 followed by outer buffer release76DE10
- ModelChildCollection：embeds owning Note and PitchControl collection implementations58/180
- ScriptableNestedObject：tQmD base at0; includesDnV->r7 primarymodelchain
- ScriptDataOwner：nonpolymorphicownerbase at30, provedRTTI PMD mdisp48

**语义未定：**

- Unexposedautomation-arraypolicy andunconsumedfieldsemantics; basehierarchy/childcache/collectionprefix ownership aretraced.

## NoteGroupReference

native_cpp_model；RTTI TD 0x1418AE180

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| time_interface | 0x38 | secondary polymorphic time subobject (onset slot1,duration slot2,end slot3) | embedded | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_getDuration_body.json |
| target_uuid | 0x48 | JUCE String UTF-8 text pointer | owned_string | sdk/backend/live/sv_layout.h:1017 |
| main | 0x50 | uint8 boolean | value | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_isMain_body.json |
| instrumental | 0x51 | uint8 boolean | value | captures/model-inventory-20261023/functions/0x140baebc0.json |
| time_offset | 0x58 | int64 blick | value | sdk/backend/live/sv_layout.h:1032 |
| pitch_offset | 0x60 | int32 semitones | value | sdk/backend/live/sv_layout.h:1033 |
| range_begin | 0x68 | int64 blick | value | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_setTimeRange_body.json |
| range_end | 0x70 | int64 blick; setTimeRange stores onset+duration | value | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_setTimeRange_body.json |
| muted | 0x78 | uint8 boolean | value | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_isMuted_body.json |
| voice | 0xC0 | VoiceParameters | embedded | sdk/backend/live/sv_layout.h:954 |
| target | 0x200 | NoteGroup* or NULL | borrowed_resolved_target | sdk/backend/live/sv_layout.h:1003 |
| edit_snapshot | 0x210 | NoteGroupReference* orNULL;536B independentcopy | Track_Ref_transaction_owned | sdk/backend/live/sv_layout.h:917 |
| own_identity | 0x40 | JUCE String generated from fresh identifier | owned_string | captures/model-inventory-20261023/functions/0x140c0d4b0.json |
| local_database_descriptor | 0x80 | VoiceDatabaseDescriptor | embedded_owned_strings | captures/model-inventory-20261023/functions/0x140c0d4b0.json |
| retakes | 0x198 | RetakeList | embedded_owned_model | captures/model-inventory-20261023/functions/0x140c0d4b0.json |
| string_B8 | 0xB8 | JUCE String; semantics unresolved; outside seven-slot database descriptor | owned_string | captures/model-inventory-20261023/functions/0x140c0d4b0.json |
| instrumental_metadata | 0x208 | InstrumentalAudioMetadata* orNULL;144B copyviaBE8C20 | owned_child | captures/model-inventory-20261023/functions/0x140c092b0.json; captures/model-inventory-20261023/functions/0x140c0a8a0.json |
| string_190 | 0x190 | JUCE String UTF-8 text pointer; semantic label unresolved | owned_string | captures/model-inventory-20261023/functions/0x14076b3e0.json |
| edit_active | 0x1E8 | uint8 pendingflag | transaction_value | captures/model-inventory-20261023/functions/0x140c10350.json |
| canonical_word_1f0 | 0x1F0 | uint64 raw word; no pointer or signed arithmetic interpretation asserted | value | captures/model-inventory-20261023/functions/0x140c11930.json; captures/model-inventory-20261023/functions/0x140c0d4b0.json; captures/model-inventory-20261023/functions/0x140b316a0.json |
| canonical_word_1f8 | 0x1F8 | uint64 raw word; no pointer or signed arithmetic interpretation asserted | value | captures/model-inventory-20261023/functions/0x140c11930.json; captures/model-inventory-20261023/functions/0x140c0d4b0.json; captures/model-inventory-20261023/functions/0x140b316a0.json; captures/model-inventory-20261023/functions/0x140b5a460.json |

**生命周期：** {'construct': 'Ctor 0x140C11930; detached official factory owner or Track attachment; C11930 zeroes rawQWORD1F0/1F8 atC11A23/C11A2A; clone constructorC0D4B0 copies source1F8 atC0D66E/C0D675 and1F0 atC0D67C/C0D683 before content assignmentC092B0', 'retain': 'Raw model pointer is borrowed; a native OBJECT Var owns its separate binding wrapper.', 'release': 'Deleting76B530->76B3E0 virtual-deletes owned snapshot210 and instrumental metadata208; destroys embeddedRetakes198, String190, embedded acousticC0 via70A790, StringB8, seven-String descriptor80 via709AF0, UUID48/40,metadata30,base709990; flags&1 frees rawRef. Borrowed targetGroup200 is not deleted.', 'invalidation': 'Track/project destruction and undo/redo replacement', 'evidence': ['sdk/backend/live/sv_layout.h:1004', 'captures/model-inventory-20261023/functions/0x14076b530.json', 'captures/model-inventory-20261023/functions/0x14076b3e0.json', 'captures/model-inventory-20261023/functions/0x14070a790.json']}

- NoteGroup：stored UUID differs from resolved borrowed raw target
- Track：attached reference has track parent; reference transactions differ from NoteGroup note transactions
- VoiceParameters：local acoustic block at +0xC0, not installed database descriptor
- RetakeList：owns embedded reference retakes at+198, cloned records/metadata independently
- VoiceDatabaseDescriptor：embeds local seven-String descriptor at80
- InstrumentalAudioMetadata：owns optional208 audio-duration metadata; not an Automation pointer
- ScriptableNestedObject：tQmD base at0; includesDnV->r7 primarymodelchain
- ScriptDataOwner：nonpolymorphicownerbase at30, provedRTTI PMD mdisp48

**语义未定：**

- StringB8/String190 product names, InstrumentalAudioMetadata POD meanings and canonical_word_1f0/1f8 domain meanings remain unknown; the two QWORD fields have proved initialization/value-copy and no destructor pointee release. B316A0 reads1F0 atB31A6B for cache restore comparison. Base hierarchy/adjustments are proved.

## NotePropertyOperation

native_notification_operation；24-byte payload-free descriptor vtable14159CC60

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070cc70.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/revalidation-20261018/note-attributes-v1/static-v2/noteNotify.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json']}

- Note：BEA700 and setRapAccent post payload-free property operation viaD9B120(Note,op,async0)
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## NoteRangeOperation

native_notification_operation；48-byte descriptor vtable14159DD68

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070c350.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| first_index | 0x18 | int32 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| last_index | 0x1C | int32 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| range | 0x20 | int64[2] blick endpoints | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070c350.json', 'captures/model-inventory-20261023/functions/0x14070c350.json']}

- NoteGroup：host-built descriptor transfers intoD9B120(Group,op,async0)
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## NoteReorderOperation

native_notification_operation；32-byte descriptor vtable14159DDD8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070c290.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| old_index | 0x18 | int32 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |
| new_index | 0x1C | int32 | value | captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/commit.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070c290.json', 'captures/model-inventory-20261023/functions/0x14070c290.json']}

- NoteGroup：host-built descriptor transfers intoD9B120(Group,op,async0)
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## NotificationMessageQueue

native message queue selected enqueue slice；{'allocation_bytes': 72, 'entry_invariant': 'Ordinary selected producers pass nonNULL messages.8131E0 callback path unconditionally dereferences message; enqueue acceptsNULL structurally but that does not establish safe NULL queue entries.', 'lock_reserved_bytes': 48}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| platform_registration | 0x0 | NativeMessageWindowRegistration* | owns16B descriptor and its platform resources | captures/model-inventory-20261023/functions/0x140f4b780.json; captures/model-inventory-20261023/functions/0x140f4b6d0.json |
| lock | 0x8 | NativeCriticalSection | inline48B reserved slot;40B Win32 access extent, unexplained8B tail belongs to shared model | captures/model-inventory-20261023/functions/0x140f50920.json |
| pending_messages | 0x38 | JuceArrayHeader<RefCountedNativeObject*> | owns one native reference per enqueued nonNULL message and backing storage; message virtualslot1 is callback | captures/model-inventory-20261023/functions/0x140f50920.json |

**生命周期：** {'construct': 'F4B780 under global lock1419308B8 allocates72B, initialNULL platformregistration, initializes criticalsection+8 and empty16B array+38;7B26F0 alloc16B registration,callback812DA0; publishes global1419308E8', 'retain': 'F50920 appends under queue lock, atomically increments message.refs+8; first pending message triggers native wakeup1147.8131E0 detaches complete array snapshot under lock, clears live header and unlocks; each message receives two temporary refs across virtualslot1 callback, then both temps released and813800 releases snapshot queue owners/backing.', 'release': 'F4B6D0 under global lock atomically clears queue global;813800 removes every remaining message and releases each refs+8 owner before freeing array backing; then deletes criticalsection+8, releases platform resources/registration and frees72B. Unavailable enqueue branch increments then immediately releases message and returnsfalse; success transfers queue reference.', 'invalidation': 'enqueue ownership alone does not establish later callback delivery or final queue disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140f50920.json', 'captures/model-inventory-20261023/functions/0x140f4b780.json', 'captures/model-inventory-20261023/functions/0x140f4b6d0.json', 'captures/model-inventory-20261023/functions/0x140813800.json', 'captures/model-inventory-20261023/functions/0x1408131e0.json', 'captures/model-inventory-20261023/functions/0x140812ba0.json', 'captures/model-inventory-20261023/functions/0x140812da0.json']}

- JuceArrayHeader：owned message pointer array at38
- NativeMessageWindowRegistration：owned private platform message routing descriptor
- NativeCriticalSection：inline reserved slot+8..+37; no parent-invented padding interpretation
- RefCountedNativeObject：generic message refcount prefix; not every message has24B linked descriptor layout
- ModelChangeEvent：one possible linked message family
- TimerTickMessage：distinct16B message family without recipient link

## NotificationTargetLink

concrete24B weak-recipient link；{'allocation_bytes': 24, 'primary_vtable': '0x1415C7890'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | RefCountedTargetLink | owns holder allocation independently of target | captures/model-inventory-20261023/functions/0x140f501e0.json |

**生命周期：** {'construct': 'F501E0 lazily allocates24B at receiver+8; table1415C7890,refs0,target=receiver; receiver owns one link reference and message+10 owns another', 'retain': 'atomic refs+8; receiver and each queued message own independent link references', 'release': 'last owner invokes711FF0(flags1), which frees holder but never deletes borrowed target', 'invalidation': 'receiver7A4240 clears link.target+10 before releasing its master reference; queued messages can retain a link whose target isNULL', 'evidence': ['captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140711ff0.json']}

- RefCountedTargetLink：concrete implementation of shared prefix
- AsyncNotificationReceiver：borrowed nullable receiver target

## OptionalTimerSchedulerOwner

native24B optional shared owner returned on timer tick；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| scheduler | 0x0 | NativeSharedPtr<TimerScheduler> | owned strong pair only when engaged | captures/model-inventory-20261023/functions/0x140813e70.json |
| engaged | 0x10 | uint8 bool | inline validity discriminator | captures/model-inventory-20261023/functions/0x140813e70.json |

**生命周期：** {'construct': '813E70 holds singleton spinlock, CAS-increments nonzero strong count, writes scheduler/control then engaged1; failure writes engaged0 without initializing inactive pair', 'retain': 'successful optional owns one actual strong scheduler reference, distinct from TimerCallback nonlocking weak check', 'release': '811AA0 decrements strong only when engaged; last strong invokes scheduler control deletion and then weak-side token release', 'invalidation': 'stack owner valid through811760 due dispatch; failed optional payload must not be read', 'evidence': ['captures/model-inventory-20261023/functions/0x140813e70.json', 'captures/model-inventory-20261023/functions/0x140811aa0.json']}

- NativeSharedPtr：conditional inline owner pair
- TimerScheduler：strongly retained while due callbacks execute

## PhonemeAttributes

native_array_record；SvHostNotePhoneme; 20-byte stride

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| left_offset | 0x00 | float32 | value | sdk/backend/live/sv_layout.h:2298 |
| position | 0x04 | float32 | value | sdk/backend/live/sv_layout.h:2298 |
| activity | 0x08 | float32 | value | sdk/backend/live/sv_layout.h:2298 |
| strength | 0x0C | float32 | value | sdk/backend/live/sv_layout.h:2298 |
| alt | 0x10 | int32 native serialized phoneme alternative field | value | sdk/backend/live/sv_layout.h:2298; captures/model-inventory-20261023/functions/0x140c37a50.json; captures/model-inventory-20261023/functions/0x140c4d390.json |

**生命周期：** {'construct': 'BEA410 copiesentire20Brecord intoindependentcontiguousallocation,includingint32alt+10.', 'retain': 'No independent retain', 'release': 'Released with owning array', 'invalidation': 'Array replacement/Note destruction', 'evidence': ['sdk/backend/live/sv_layout.h:2273', 'captures/model-inventory-20261023/functions/0x140bea410.json']}

- NoteAttributes：contiguous owned array element

## PitchControl

raw polymorphic common base; heterogeneous Point/Curve family；{'rtti': '0x1418ADFA8', 'native_name': '.?AUVEP7N3P5Lj0uuUhP35@@', 'primary_vtable': '0x14159CE90', 'common_access_span_bytes': 96, 'allocation_bytes': None, 'pointer_roles': {'group_collection': 'complete PitchControl* at primary base+0', 'script_wrapper': 'NestedObject* at complete+8', 'typed_receiver': 'RTTI cast from NestedObject returns complete concrete Point/Curve'}, 'allocation_scope': 'Common rawbase is not a separately constructed script model; verified factories instantiate Point96B/Curve112B;96B common access span is not standalone allocation proof.', 'other_native_primary_base': {'type_descriptor': '0x1418E24E0', 'native_name': '.?AVcTlpUzwmIhgW1wPAkF@@', 'offset': 0, 'observed_fields': 'primary vptr; identity retained by obfuscated RTTI name. Selected method graph proves the common fields and destructor paths below; no invented friendly base meaning.'}, 'clone_branches': {'public_script_clone': 'BEC6B0 copies temporary byte unchanged, makes fresh id, zero provider and clone; concrete clone owns independent model/tree', 'snapshot_virtual_clone': 'Point76D8F0/CurveBEB970 useBEC610: temporary = source temporary && !clearTemporary; creates fresh id,zero provider/clone; Curve separately copiesrelative tree', 'selected_prepare': 'C0E180 passesclearTemporary0 into complete-object virtualslot11, installs ownedclone+58,releases formerclone,increments Groupchildsnapshotcounter2C4', 'canonical_getters': 'position/pitch getters readcanonicalfields+40/+48 even duringactive snapshot; transform readsownedclone+58 and writescanonical state; commit discardsclone andmayreorder'}, 'content_assignment_branch': 'Point76D7D0 copies position,pitch,metadata only. CurveBEC2F0 firstcopiescommoncontents then RTTI common->Curve andcopiesrelative tree ifmatching source. Existing target id/provider/temporary/undo-clone fields preserved; assignment is distinct from clone construction.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* (common14159CE90; concrete overrides) | static image | captures/model-inventory-20261023/functions/0x140bec6b0.json |
| nested_scriptable_base | 0x8 | ScriptableNestedObject secondary base | inline base | captures/model-inventory-20261023/functions/0x140bec6b0.json |
| script_data | 0x38 | ScriptDataStore* | owned host metadata | captures/model-inventory-20261023/functions/0x140bec6b0.json |
| position | 0x40 | int64 group-local blick | inline value | captures/model-inventory-20261023/functions/0x140bec6b0.json |
| pitch | 0x48 | float32 semitones | inline value | captures/model-inventory-20261023/functions/0x140bec6b0.json |
| temporary | 0x4c | uint8 | inline value | captures/model-inventory-20261023/functions/0x140bec6b0.json |
| identity | 0x50 | uint64 generated id | inline value | captures/model-inventory-20261023/functions/0x140bec6b0.json |
| undo_clone | 0x58 | PitchControl* complete object | owned snapshot clone | captures/model-inventory-20261023/functions/0x140bec6b0.json |

**生命周期：** {'construct': 'BEC6B0 public clone common-copy path installs commonvptr+0/Nestedvptr+8, zeros parent/metadata slots, copiesposition/pitch/temporary, createsfreshid, setscloneNULL, copiesmetadata; concrete clone overridesvptrs', 'retain': 'raw common pointer borrowed from owning group or native owned wrapper', 'release': '76D750 deletes complete clone+58,metadata+38,base+8; concrete deleting destructor frees actual allocation', 'invalidation': 'owning group remove/undo invalidates former complete child; wrapper encoding must select PointvsCurve by RTTI while native result owner remains alive', 'evidence': ['captures/model-inventory-20261023/functions/0x140bec6b0.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/pointCopyCtor.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlPrepare.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json', 'captures/revalidation-20261018/control-transient-v1/static-v1/functions/pointTransform.json', 'captures/revalidation-20261018/control-transient-v1/static-v1/functions/curveTransform.json', 'captures/revalidation-20261020/point-clone/static-v1/pointCopyContents.json', 'captures/revalidation-20261020/curve-clone/static-v1/curveCopyContents.json']}

- ScriptableNestedObject：secondary base at complete+8; RTTI1418B6E80
- NestedObject：secondary raw Nested atcomplete+8;RTTI1418AE200
- PitchControlPoint：concrete derived with same common base at+0
- PitchControlCurve：concrete derived with same common base at+0; adds tree+60

## PitchControlCurve

raw complete C++ model；{'allocation_bytes': 112, 'rtti': '0x1418AE000', 'primary_vtable': '0x14159CF00', 'nested_adjustment': 8, 'clone_branches': {'public_script_clone': 'BEC6B0 copies temporary byte unchanged, makes fresh id, zero provider and clone; concrete clone owns independent model/tree', 'snapshot_virtual_clone': 'Point76D8F0/CurveBEB970 useBEC610: temporary = source temporary && !clearTemporary; creates fresh id,zero provider/clone; Curve separately copiesrelative tree', 'selected_prepare': 'C0E180 passesclearTemporary0 into complete-object virtualslot11, installs ownedclone+58,releases formerclone,increments Groupchildsnapshotcounter2C4', 'canonical_getters': 'position/pitch getters readcanonicalfields+40/+48 even duringactive snapshot; transform readsownedclone+58 and writescanonical state; commit discardsclone andmayreorder'}, 'content_assignment_branch': 'Point76D7D0 copies position,pitch,metadata only. CurveBEC2F0 firstcopiescommoncontents then RTTI common->Curve andcopiesrelative tree ifmatching source. Existing target id/provider/temporary/undo-clone fields preserved; assignment is distinct from clone construction.', 'base_layout_owner': 'Shared ScriptableNestedObject/NestedObject inventory owns inherited fields. Concrete RTTI adjustments and metadata slot proved by ctor/copy/dtor paths; method/field graph audit must include shared owner facts.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* 0x14159CF00 | static image | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/curveCtor.json |
| scriptable_base | 0x8 | ScriptableNestedObject/NestedObject secondary subobject | inline base | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/curveCtor.json |
| script_data | 0x38 | shared metadata store; see ScriptableNestedObject | host owned | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PitchControlCurve_clone_body.json |
| position | 0x40 | int64 group-local blick | inline value | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPosition.json |
| pitch | 0x48 | float32 semitones | inline value | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPitch.json |
| transient | 0x4c | uint8 | inline value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/curveCtor.json |
| identity | 0x50 | uint64 monotonically generated id | inline value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/curveCtor.json |
| undo_clone | 0x58 | PitchControlCurve* complete object | owned while prepare/commit snapshot active | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlPrepare.json |
| points | 0x60 | PitchCurvePoints tree header {node*,uint64 count} | owns tree | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/curveCtor.json |

**生命周期：** {'construct': 'official factory creates detached model, zero position/pitch/transient/clone/provider; id generated by14192F350; script clone is a distinct owned model', 'retain': 'native result wrapper owns reference; raw pointer is borrowed', 'release': 'host deleting dtor76DA60 destroys Curve tree+60 via70F090 then invokes76D750: deletes owned clone+58 via its virtualslot0(flags1), destroys metadata+38, cleans Nested base+8; frees complete allocation iff outerflags&1', 'invalidation': 'removal/undo or parent destruction invalidates old raw child; reacquire through parent. prepare creates owned clone+58; commit deletes clone and may reorder child', 'evidence': ['captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/curveCtor.json', 'captures/model-inventory-20261023/functions/0x14076da60.json', 'captures/model-inventory-20261023/functions/0x14076d750.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/pointCopyCtor.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlPrepare.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json', 'captures/revalidation-20261018/control-transient-v1/static-v1/functions/pointTransform.json', 'captures/revalidation-20261018/control-transient-v1/static-v1/functions/curveTransform.json', 'captures/revalidation-20261020/point-clone/static-v1/pointCopyContents.json', 'captures/revalidation-20261020/curve-clone/static-v1/curveCopyContents.json']}

- ScriptableNestedObject：secondary base at complete+8
- PitchCurvePoints：owns inline tree+60
- PitchControl：common primary base atcomplete+0; concrete vssecondarypointer roles distinct

## PitchControlEditAction

native undo action；{'allocation_bytes': 96, 'primary_vtable': '0x14159DD10', 'branch': 'created by C0DE30 when recordUndo !=0', 'equality_branch': 'slot5C15160: false ifold/newindices differ; otherwise comparebefore/after bysnapshotcomplete virtualslot5'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| target_path | 0x8 | NativeObjectPath (56B) | owns path vectors | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| first_perform | 0x40 | uint8 initially1 | inline value | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| old_index | 0x48 | int32 | inline value | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| new_index | 0x4c | int32 | inline value | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| before | 0x50 | PitchControl* complete object | owned original snapshot moved from child+58 | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| after | 0x58 | PitchControl* complete object | owned fresh virtualclone of committed canonicalchild | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |

**生命周期：** {'construct': 'C0DE30 detaches child+58 snapshot, reorders canonicalchild, records96B action transferring beforeclone and constructing afterclone via completevirtualslot11(clearTemporary0)', 'retain': 'host UndoManager owns accepted action; before/after snapshots owned byaction', 'release': '773AE0 invokes complete snapshot virtual deleting slot0(flags1) forafter+58 andbefore+50, releasespathvectors+20/+8 through7035C0, then frees96B actionifflags&1', 'invalidation': 'redoC15190 resolvescurrentNoteGroup frompathcopy, getsoldindex+48, prepare0, copiesafter+58 via currentchildslot4, postsModelChangeEvent24B(vt141598EF0),commit(old,new,record0);undoC152D0 usesnewindex+4C andbefore+50 then commitsback. Reacquirecanonicalchild; replay preserves itscurrentid/provider/temporary flag.', 'evidence': ['captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json', 'captures/model-inventory-20261023/functions/0x140773ae0.json', 'captures/model-inventory-20261023/functions/0x140c15190.json', 'captures/model-inventory-20261023/functions/0x140c152d0.json', 'captures/model-inventory-20261023/functions/0x140c15160.json', 'captures/revalidation-20261020/point-clone/static-v1/pointCopyContents.json', 'captures/revalidation-20261020/curve-clone/static-v1/curveCopyContents.json']}

- PitchControl：owns polymorphic before/after snapshot clones
- NativeObjectPath：owns lookup path for NoteGroup
- NoteGroup：typed parent owns canonicalchild and history forwarding
- ModelChangeEvent：undo/redo post payload-free24B event on child Nested+8

## PitchControlMembershipOperation

native_notification_operation；56-byte descriptor vtable14159D898

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x140773660.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| index | 0x18 | int32 | value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/addCore.json |
| removal | 0x1C | uint8 boolean | value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/removeCore.json |
| control_flag | 0x1D | uint8 copied completeControl+4C | value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/addCore.json |
| remove_flag | 0x1E | uint8 from native remove argument; meaning unresolved | value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/removeCore.json |
| range | 0x20 | int64[2] from collection interval helper | value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/addCore.json |
| removed_control | 0x30 | complete PitchControl* orNULL | borrowed_until_native_core_deletes_after_dispatch | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/removeCore.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/removeCore.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x140773660.json']}

- PitchControl：remove descriptor includes raw pointer subsequently deleted by native core
- NoteGroup：host-built descriptor transfers intoD9B120(Group,op,async0)
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

**语义未定：**

- Payloadflagconsumersemanticnamesremainunproved; widths/ownershipareknown.

## PitchControlMembershipUndoAction

native_undo_action；88-byte action; ctor773960; primary table14159DC58; deletingdtor773A10; membership replayC15AB0/C15B60

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x08 | NativeObjectPath | owned_path | captures/revalidation-20261020/point-clone/static-v1/controlAddActionConstruct.json |
| first_perform | 0x40 | uint8 initialized1 | value | captures/revalidation-20261020/point-clone/static-v1/controlAddActionConstruct.json |
| index | 0x48 | int32 | value | captures/revalidation-20261020/point-clone/static-v1/controlAddActionConstruct.json |
| removal | 0x4C | uint8 boolean | value | captures/revalidation-20261020/point-clone/static-v1/controlAddActionConstruct.json |
| snapshot | 0x50 | complete PitchControl* owning clone from virtualslot11(flag0) | owned_polymorphic_model | captures/revalidation-20261020/point-clone/static-v1/controlAddActionConstruct.json |

**生命周期：** {'construct': '773960 locks Group+180,resolves typed child index,invokes primaryvirtualslot11(+58)clone(outputaction50,flag0); constructs56B path08 and first40/index48/removal4C', 'retain': 'Action owns separate polymorphic Point/Curve clone; reinsertion C15B60 clones snapshot again then transfers new control intoC124E0(history0). C15AB0 removes viaC0E240(index,history0,flag1).', 'release': '773A10 virtual-deletes snapshot50(flags1),destroys path selectors20/indices08,flags&1 frees88B action', 'invalidation': 'History clear/branch disposal', 'evidence': ['captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/addCore.json', 'captures/revalidation-20261020/point-clone/static-v1/controlAddActionConstruct.json', 'captures/revalidation-20261020/point-clone/static-v1/controlAddActionDestroy.json', 'captures/revalidation-20261020/point-clone/static-v1/controlAddActionRedo.json', 'captures/revalidation-20261020/point-clone/static-v1/controlAddActionUndo.json']}

- PitchControl：collection membership constructor receives typed complete control and index; exact embedded/owned clone member pending ctor
- NoteGroup：owning Group membership action via virtualslot7
- NativeObjectPath：one56B owningGroup path08; no raw Group retain

## PitchControlPoint

raw complete C++ model；{'allocation_bytes': 96, 'rtti': '0x1418ADFD8', 'primary_vtable': '0x14159CD30', 'nested_adjustment': 8, 'clone_branches': {'public_script_clone': 'BEC6B0 copies temporary byte unchanged, makes fresh id, zero provider and clone; concrete clone owns independent model/tree', 'snapshot_virtual_clone': 'Point76D8F0/CurveBEB970 useBEC610: temporary = source temporary && !clearTemporary; creates fresh id,zero provider/clone; Curve separately copiesrelative tree', 'selected_prepare': 'C0E180 passesclearTemporary0 into complete-object virtualslot11, installs ownedclone+58,releases formerclone,increments Groupchildsnapshotcounter2C4', 'canonical_getters': 'position/pitch getters readcanonicalfields+40/+48 even duringactive snapshot; transform readsownedclone+58 and writescanonical state; commit discardsclone andmayreorder'}, 'content_assignment_branch': 'Point76D7D0 copies position,pitch,metadata only. CurveBEC2F0 firstcopiescommoncontents then RTTI common->Curve andcopiesrelative tree ifmatching source. Existing target id/provider/temporary/undo-clone fields preserved; assignment is distinct from clone construction.', 'base_layout_owner': 'Shared ScriptableNestedObject/NestedObject inventory owns inherited fields. Concrete RTTI adjustments and metadata slot proved by ctor/copy/dtor paths; method/field graph audit must include shared owner facts.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* 0x14159CD30 | static image | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/factoryDispatch.json |
| scriptable_base | 0x8 | ScriptableNestedObject/NestedObject secondary subobject | inline base | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/factoryDispatch.json |
| script_data | 0x38 | shared metadata store; see ScriptableNestedObject | host owned | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PitchControlPoint_clone_body.json |
| position | 0x40 | int64 group-local blick | inline value | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlPoint_getPosition.json |
| pitch | 0x48 | float32 semitones | inline value | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlPoint_getPitch.json |
| temporary | 0x4c | uint8 bool returned by isTemporary | inline value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/factoryDispatch.json; captures/model-inventory-20261023/functions/0x140bb5e70.json |
| identity | 0x50 | uint64 monotonically generated id | inline value | captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/factoryDispatch.json |
| undo_clone | 0x58 | PitchControlPoint* complete object | owned while prepare/commit snapshot active | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlPrepare.json |

**生命周期：** {'construct': 'official factory creates detached model, zero position/pitch/transient/clone/provider; id generated by14192F350; script clone is a distinct owned model', 'retain': 'native result wrapper owns reference; raw pointer is borrowed', 'release': 'host deleting dtor76D830 invokes76D750: deletes owned clone+58 via its virtualslot0(flags1), destroys metadata+38, cleans Nested base+8; frees complete allocation iff outerflags&1', 'invalidation': 'removal/undo or parent destruction invalidates old raw child; reacquire through parent. prepare creates owned clone+58; commit deletes clone and may reorder child', 'evidence': ['captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/factoryDispatch.json', 'captures/model-inventory-20261023/functions/0x14076d830.json', 'captures/model-inventory-20261023/functions/0x14076d750.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/pointCopyCtor.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlPrepare.json', 'captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json', 'captures/revalidation-20261018/control-transient-v1/static-v1/functions/pointTransform.json', 'captures/revalidation-20261018/control-transient-v1/static-v1/functions/curveTransform.json', 'captures/revalidation-20261020/point-clone/static-v1/pointCopyContents.json', 'captures/revalidation-20261020/curve-clone/static-v1/curveCopyContents.json']}

- ScriptableNestedObject：secondary base at complete+8
- PitchControl：common primary base atcomplete+0; concrete vssecondarypointer roles distinct

## PitchControlRangeEvent

native notification object；{'allocation_bytes': 40, 'primary_vtable': '0x14159DC28', 'callback_entry': '0x140F50CB0; concrete eventvtable slot1'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| references | 0x8 | int32 initialized0 | inline value | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| callback_link | 0x10 | RefCountedTargetLink* | owned optional link reference; initial NULL; deleting event decrements link refs+8 and deletes onlastowner | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| affected_blick_range | 0x18 | int64[2] | inline value | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |

**生命周期：** {'construct': 'C0DE30 emits reorder event onlywhen index changes; always emits unionofbefore/after control blickextent asrangeevent', 'retain': 'D9B120 consumes owned descriptor, moves source path into D99CE0 ifrooted', 'release': 'unrooted path virtualslot0(flags1) destroys; event deleting dtor releasesoptional+10 ref and freesallocationifflags&1', 'invalidation': 'borrowed event payload validonlyduring verifiednotification owner lifetime', 'evidence': ['captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：D9B120 builds andtransfers NoteGroup source path
- RefCountedTargetLink：callbackF50CB0 reads event+10 link,link+10 target,checks bothNULL theninvokes targetvirtualslot1; link ownership independentof target lifetime

## PitchControlReorderEvent

native notification object；{'allocation_bytes': 32, 'primary_vtable': '0x14159D880', 'callback_entry': '0x140F50CB0; concrete eventvtable slot1'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| references | 0x8 | int32 initialized0 | inline value | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| callback_link | 0x10 | RefCountedTargetLink* | owned optional link reference; initial NULL; deleting event decrements link refs+8 and deletes onlastowner | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| old_index | 0x18 | int32 | inline value | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |
| new_index | 0x1c | int32 | inline value | captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json |

**生命周期：** {'construct': 'C0DE30 emits reorder event onlywhen index changes; always emits unionofbefore/after control blickextent asrangeevent', 'retain': 'D9B120 consumes owned descriptor, moves source path into D99CE0 ifrooted', 'release': 'unrooted path virtualslot0(flags1) destroys; event deleting dtor releasesoptional+10 ref and freesallocationifflags&1', 'invalidation': 'borrowed event payload validonlyduring verifiednotification owner lifetime', 'evidence': ['captures/revalidation-20261018/pending-edit-v1/static-v2/functions/controlCommit.json', 'captures/model-inventory-20261023/functions/0x14070c290.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：D9B120 builds andtransfers NoteGroup source path
- RefCountedTargetLink：callbackF50CB0 reads event+10 link,link+10 target,checks bothNULL theninvokes targetvirtualslot1; link ownership independentof target lifetime

## PitchCurvePoints

ordered point container；{'header_offset_in_curve': 96, 'header_bytes': 16, 'node_allocation_bytes': 48, 'coordinates': 'relative blick and semitone offsets; origin stored on complete Curve'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| head | 0x0 | AutomationTreeNode* | owns sentinel/nodes | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPoints.json |
| count | 0x8 | uint64 | inline value | captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPoints.json |

**生命周期：** {'construct': 'BEC860 creates empty sentinel; clone copies independent tree', 'retain': 'inline, borrowed only', 'release': '70F090 recursively frees all realnodes via710820/9E598C, thenfrees48B sentinel via9E598C', 'invalidation': 'setPoints clears before validating each pair; failure can leave partial tree; transforms rebuild relative points from undo clone', 'evidence': ['captures/revalidation-20261018/pitch-controls-v1/static-v2/functions/PitchControlCurve_getPoints.json', 'captures/model-inventory-20261023/functions/0x14070f090.json']}

- AutomationTreeNode：same node key+20/value+28 layout established by getter

## PlaybackAudioWrapper

native_class；488-byte native allocation; vt1415B7E70; ctorE6BCA0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| source | 0x8 | polymorphic audio source interface* | mode+10!=0 owns and deletes source; current Playback play constructs mode0 and borrows source | captures/model-inventory-20261023/functions/0x1407acfe0.json |
| mode | 0x10 | uint8 own-source flag | scalar; ctor R8B | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| ratio | 0x18 | double | scalar; ctor1.0, E6BC20 stores max(input,0) | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| last_ratio | 0x20 | double | E5E4B0 compares tocurrentratio, updates after recomputing coefficients | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| channels | 0x1c8 | int32 | scalar; ctor R9D | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| destination_pointers | 0x1d0 | float** | owns calloc(channels,8) pointer-array backing; entries borrow caller output planes/startframe | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| source_pointers | 0x1d8 | float** | owns calloc(channels,8) backing; entries borrow embedded samplebuffer planes | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| filter_states | 0x1e0 | ResamplerFilterState* | owns calloc(channels,32) per-channel double[4] history; prepare replaces/destructor frees | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| samples | 0x28 | AudioSampleBuffer | embedded296B buffer; planes56=self+72,storage64,is_clear328 | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| prepare_spinlock | 0x190 | atomic int32 | E5EE60/E5E4B0 acquire CAS0->1, release exchange0 | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| lock | 0x198 | NativeCriticalSection | native init/delete at+198; parent reserves48B untilchannels456 | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json |
| buffer_position | 0x150 | int32 | ring read position within embeddedbufferframes | captures/model-inventory-20261023/functions/0x140e5e4b0.json |
| buffered_frames | 0x154 | int32 | source frames buffered; downstream render adds, resampling consumption decrements | captures/model-inventory-20261023/functions/0x140e5e4b0.json |
| subsample_offset | 0x158 | double | fractional source offset accumulated by ratio, reduced modulo1 as source frames consumed | captures/model-inventory-20261023/functions/0x140e5e4b0.json |
| filter_coefficients | 0x160 | double[6] | E5E3D0 computes sixdouble coefficients;E5DFD0 uses b0/b1/b2 and feedbackterms | captures/model-inventory-20261023/functions/0x140e5e3d0.json |

**生命周期：** {'construct': 'play core allocates488 then E6BCA0(this,source,mode,channels);E5EE60 prepare resizes embedded samples, callocallocates per-channel pointer arrays/history, computes double[6] coefficients;E5EDF0 clears samples,bufferposition/bufferedframes/subsampleoffset/history underlock', 'retain': 'owned by Playback; source raw pointer is borrowed', 'release': '7ACFE0 frees heap buffers+1E0/+1D8/+1D0 and+40, destroys native lock+198, conditionally virtual-deletes source when own-source+10!=0, clears source and optionally frees488-byte wrapper', 'invalidation': 'Playback replacement/disposal', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bca0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e6bc20.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140e5ee60.json', 'captures/model-inventory-20261023/functions/0x1407acfe0.json']}

- PlaybackControl：owns wrapper pointer+A8
- SamplePositionInterface：borrows source and forwards slot1 initialization
- AudioSampleBuffer：embedded at+28
- NativeCriticalSection：lock storage at+198
- NativeAudioSourceInterface：implements audio-source primary contract; source+8 borrows/owns another source byflag
- AudioSourceChannelInfo：borrows caller descriptor and creates downstream stack descriptor
- ResamplerFilterState：owns channels-element historyarray+1E0

## PlaybackControl

native_class；RTTI .?AVmpMrtjD49ThVl@@; TD0x1418AE9E0; embedded Document+0xE8; primary vt14158F848, secondary vt14158F8C8 at+30,14158F830 at+38; ctorAB7810

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| observer_state | 0x38 | PlaybackObserverState | embedded; F50A90 destroys registration/shared control block | captures/model-inventory-20261023/functions/0x140f50a90.json |
| start_head | 0x60 | double seconds | scalar | captures/revalidation-20261018/playback-v1/static-v1/seekBody.json |
| paused_head | 0x68 | double seconds | scalar | captures/revalidation-20261018/playback-v1/static-v1/seekBody.json |
| override_head | 0x70 | double seconds | scalar | captures/revalidation-20261018/playback-v1/static-v1/PLAYBACK_HEAD_NATIVE.json |
| head_override | 0x78 | uint8 boolean | scalar | captures/revalidation-20261018/playback-v1/static-v1/PLAYBACK_HEAD_NATIVE.json |
| loop_start | 0x80 | int64 blick | scalar | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json |
| loop_end | 0x88 | int64 blick | scalar; at least loop_start+QUARTER | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json |
| status | 0x90 | int32;0 playing,3 looping,otherwise stopped | scalar | captures/revalidation-20261018/playback-v1/static-v1/getStatusBody.json |
| loop_enabled | 0x94 | uint8 boolean | scalar | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json |
| pause_behavior | 0x95 | uint8 mode | scalar | sdk/backend/live/sv_layout.h:3069 |
| stream | 0x98 | AudioOutputStream* | borrowed runtime dependency; ownership not fully reconstructed | captures/revalidation-20261018/playback-v1/static-v1/PLAYBACK_HEAD_NATIVE.json |
| sample_interface | 0xa0 | SamplePositionInterface* | owned; Playback destructor invokes virtual deleting destructor | captures/model-inventory-20261023/functions/0x140722580.json |
| audio_wrapper | 0xa8 | PlaybackAudioWrapper* | owned; Playback destructor invokes virtual deleting destructor | captures/model-inventory-20261023/functions/0x140722580.json |
| output_block_size | 0xb0 | int32 | scalar | sdk/backend/live/sv_layout.h:3072 |
| output_rate | 0xb4 | int32 sample rate; MOVD then CVTDQ2PD | scalar | captures/revalidation-20261018/playback-v1/control-implementation-static-v1/playCore.json |
| output_channels | 0xb8 | int32 | scalar | sdk/backend/live/sv_layout.h:3074 |

**生命周期：** {'construct': 'AB7810 constructor; also inlined in Document A89620 at+E8. status4,loop0,pauseBehavior1,heads0,stream/interface/wrapperNULL,block512,rate44100,channels2', 'retain': 'raw pointer borrowed with Document', 'release': '722580 deletes+A8/+A0, destroys embedded+38 throughF50A90, base709990 and optionally frees', 'invalidation': 'Document replacement, audio stream/interface replacement', 'evidence': ['captures/revalidation-20261018/root-reads-v1/static-v1/playbackRoot.json', 'captures/revalidation-20261018/playback-v1/static-v1/PLAYBACK_HEAD_NATIVE.json', 'captures/model-inventory-20261023/functions/0x140722580.json', 'captures/revalidation-20261023/model-reconstruction/project-v1/evidence.json', 'captures/model-inventory-20261023/functions/0x140ab7810.json', 'captures/model-inventory-20261023/functions/0x140a89620.json']}

- Document：embedded at+0xE8
- NestedObject：DnV.../r7... base at+0; extra RTTI bases at+0x30/+0x38
- PlaybackOperation：constructs32-byte operation objects for notification
- TimeAxis：converts loop seconds to blick through env Document Project
- PlaybackAudioWrapper：owns pointer+A8; wrapper source is sample interface
- NativeAudioSession：borrows session.output_stream; Document detaches before session disposal

## PlaybackObserverState

native_class；40-byte PlaybackControl+38 native Timer-derived subobject; finalcallbackvt14158F830; basevt1415C7A58

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| timer | 0x0 | NativeTimer | embedded40-byte common timer prefix | captures/model-inventory-20261023/functions/0x140ab7810.json |

**生命周期：** {'construct': 'AB7810 inlines observer initialization: basevt1415C7A58, index-1, state0,813DF0/813C40 initializes shared scheduler owner at observer+18/+20', 'retain': 'native shared control-block ownership', 'release': 'F50A90 invokes F504B0 registration cleanup then decrements control block strong/weak refs', 'invalidation': 'Playback disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140f50a90.json', 'captures/model-inventory-20261023/functions/0x140f504b0.json', 'captures/model-inventory-20261023/functions/0x140ab7810.json', 'captures/model-inventory-20261023/functions/0x140813df0.json', 'captures/model-inventory-20261023/functions/0x140813c40.json']}

- NativeTimer：common40-byte prefix; concrete Playback callback table

## PlaybackOperation

operation；32-byte operation descriptor; loop uses vtable0x14158F8B0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | borrowed static table | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json |
| refs | 0x8 | atomic int32 | RefCountedNativeObject native ownercount; constructors initialize0 | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| retained_link | 0x10 | RefCountedTargetLink* or NULL | owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link | captures/model-inventory-20261023/functions/0x140f501e0.json; captures/model-inventory-20261023/functions/0x1407a4240.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| opcode | 0x18 | int32; loop sends0 then2 | scalar | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json |
| flags28 | 0x1c | uint8 | scalar; initialized0 | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json |
| initialization_bytes_29 | 0x1d | uint8[2]; zero-store span, not a packed uint16 member | constructor word store zeros bytes29..30; logical flag/member boundaries unresolved | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json |
| flags31 | 0x1f | uint8 | scalar; initialized0 | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json |

**生命周期：** {'construct': 'native operator_new32 and inlined initialization', 'retain': 'D9B120 consumes descriptor. Invalid NativeObjectPath deletes immediately; valid synchronous flag0 passes toD99CE0, which dispatches three observer lists then deletes', 'release': 'virtual destructor 14070c290 decrements retained_link if nonNULL then optionally frees descriptor', 'invalidation': 'synchronous consumed descriptor deleted after observer rounds; caller must not reuse', 'evidence': ['captures/revalidation-20261020/remaining-catalogue/static-v1/functions/PlaybackControl_loop_body.json', 'captures/model-inventory-20261023/functions/0x14070c290.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d9b120.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d99ce0.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- PlaybackControl：D9B120 receives descriptor with historyflag0
- RefCountedNativeObject：reference-counted header prefix
- RefCountedTargetLink：optional owned recipient link+10
- AsyncModelNotification：asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly

## Project

native_class；RTTI .?AVPH1P4Ui@@; TD0x1418C6A80; primary vt0x14158D768; nativefactory allocation392 bytes

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| script_data | 0x40 | ScriptDataOwner | embedded8-byte optional-store owner; owns32-byte ScriptDataStore whennonNULL | captures/model-inventory-20261023/functions/0x1407a51c0.json; captures/revalidation-20261020/nested-bindings/static-v1/functions/getScriptData_body.json |
| undo_manager | 0x38 | UndoManager* | borrowed; Document owns storage | sdk/backend/live/sv_layout.h:1821 |
| time_axis | 0x48 | TimeAxis | embedded | sdk/backend/live/sv_layout.h:2388 |
| library | 0xb0 | ProjectLibraryArray | owned NoteGroup pointer array | captures/revalidation-20261018/object-creation-v1/c-getters-static-v2/libraryGroupBody.json |
| tracks | 0xc0 | ProjectTrackArray | owned Track pointer array | captures/revalidation-20261018/navigation-v1/static-v2/track.json |
| track_count | 0xcc | int32 | scalar | captures/revalidation-20261018/navigation-v1/static-v2/trackCount.json |
| aux_text_state_D0 | 0xd0 | ProjectTextState | embedded; destroyed through70AAF0 | captures/model-inventory-20261023/functions/0x14070aaf0.json |
| aux_nested_128 | 0x128 | ProjectAuxiliaryState | embedded; weak target destruction709990 | captures/model-inventory-20261023/functions/0x14070a900.json |
| aux_owned_168 | 0x168 | polymorphic object pointer | owned; virtual deleting destructor | captures/model-inventory-20261023/functions/0x14070a900.json |
| flag170 | 0x170 | uint8; default constructor1 | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0830.json |
| file_name | 0x178 | JuceString | reference-counted text | captures/revalidation-20261018/root-reads-v1/static-v1/fileName.json |
| aux_string_180 | 0x180 | JuceString | owned reference-counted text; semantic meaning unresolved | captures/model-inventory-20261023/functions/0x14070a900.json |
| registry_instance_id | 0x30 | uint32 | scalar; assigned from incrementing global14192F3D0 | captures/model-inventory-20261023/functions/0x140d9ac20.json |
| is_memory_managed | 0x34 | uint8 boolean; primary slot1 70A620 returns this value | scalar; base constructor initializes0 | captures/model-inventory-20261023/functions/0x140d9ac20.json; captures/revalidation-20261023/model-reconstruction/project-v1/evidence.json |

**生命周期：** {'construct': 'BF0830 default ctor; BF0B80 deep copy ctor; both callD9AC20 base and initialize embedded state; default creates one Track and tempo120/meter4/4; D9AC20 assigns registry id+30 and registers nonowning Project pointer in global vector14191DB70/DB78/DB80; factoryBCA890 Projectbranch allocates392, invokesBF0830, setsmanagedflag+34=1;BF0B80 shared-copies ProjectTextState pairs, retains Strings, copies auxiliary metadata/flags and rootScriptData, deep-clones720B librarygroups preserving UUIDs, clones1568B tracks, then replaces clonedextra refs with 536B copies retargeted byUUID into copiedlibrary; extras without matching librarytarget are skipped. Ownedpointer360 initializesNULL and is not copied', 'retain': 'raw Project is borrowed; wrapper retains its own owner', 'release': '70A900 destroys owned strings/pointers/metadata, Track/library collections and TimeAxis, then D9AAA0 base;70AA30 optional deallocates', 'invalidation': 'document replacement/deletion; D9AAA0 removes Project from global nonowning pointer registry then709990 invalidates weak target', 'evidence': ['captures/revalidation-20261018/root-reads-v1/static-v1/projectRoot.json', 'captures/revalidation-20261018/root-reads-v1/static-v1/durationCore.json', 'captures/model-inventory-20261023/functions/0x14070a900.json', 'captures/model-inventory-20261023/functions/0x14070aa30.json', 'captures/revalidation-20261023/model-reconstruction/project-v1/evidence.json', 'captures/model-inventory-20261023/functions/0x140bf0830.json', 'captures/model-inventory-20261023/functions/0x140bf0b80.json', 'captures/model-inventory-20261023/functions/0x140bf2360.json', 'captures/model-inventory-20261023/functions/0x140d9aaa0.json', 'captures/model-inventory-20261023/functions/0x140d9ac20.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140bca890.json']}

- Document：borrowed Project pointer at Document+0x2718
- ScriptableNestedObject：yuUM... base at+0; raw RTTI hierarchy
- TimeAxis：embeds
- Track：owns collection
- NoteGroup：owns library collection
- UndoManager：forwards perform/newUndoRecord
- ScriptDataOwner：embedded8B metadata owner at+0x40
- RootNestedObject：64-byte root nested-object prefix; existing selected projections retained

**语义未定：**

- Auxiliary scalar flags and text-setting friendly names remain unspecified.

**范围与限制：**

- Selected ctor/copy leave ownedpointer360 NULL; its external producer/concrete type is not claimed. No general allocationfailure rollback guarantee.

## ProjectAuxiliaryState

native_class；Project+0x128; primary vt14159D148; COL141616A78; RTTI .?AUEKZXhRTeZ3an@@

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| script_data | 0x30 | ScriptDataOwner | owned; contents destroyed710EE0 then allocation freed | captures/model-inventory-20261023/functions/0x14070a900.json |
| flag38 | 0x38 | uint8 | scalar; constructor1 | captures/model-inventory-20261023/functions/0x140bf0830.json |

**生命周期：** {'construct': 'inlined in Project constructor BF0830', 'retain': 'borrowed embedded subobject', 'release': 'Project70A900 releases metadata then709990', 'invalidation': 'Project disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140bf0830.json', 'captures/model-inventory-20261023/functions/0x14070a900.json']}

- NestedObject：embedded base fields initialized0; ctor parents it to Project; destructor709990
- ScriptDataOwner：embedded8-byte metadata owner+48, copied through7A48F0

**语义未定：**

- RTTI friendly purpose and flag56 meaning; selected ctor/copy/destructor storage is established.

## ProjectLibraryArray

container；{'size_bytes': 16, 'element_stride_bytes': 8, 'applicability': 'owning raw-model pointer array; count/capacity are int32'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| data | 0x0 | pointer to NoteGroup* | owns backing and each attached raw model; holder transfer is synchronous and non-refcounted | captures/revalidation-20261018/object-creation-v1/c-getters-static-v2/libraryGroupBody.json |
| capacity | 0x8 | int32 | scalar; insertion grows storage | captures/model-inventory-20261023/functions/0x140bf0200.json |
| count | 0xc | int32 | scalar | captures/revalidation-20261018/object-creation-v1/c-getters-static-v2/libraryGroupBody.json |

**生命周期：** {'construct': 'initialized empty by containing owner', 'retain': 'Insertion sets model.parent through virtualslot2 and consumes inputpointer holder; growth uses8-byte pointers, capacity rounded to multiple8 near1.5*newcount', 'release': 'BEF590 first removes every extra Track reference whose target+512 equals removedgroup, records optional snapshot, compacts library/shrinksbacking, synchronously notifies with borrowedgroup then virtual-deletes group(flags1)', 'invalidation': 'owner deletion or container reallocation', 'evidence': ['captures/revalidation-20261018/object-creation-v1/c-getters-static-v2/libraryGroupBody.json']}


**范围与限制：**

- No universal allocationfailure/exception rollback or reentrancy guarantee inferred from selected complete normal paths.

## ProjectTextState

native_class；Project+0xD0; vt14159D0A8; RTTI .?AUSrdsZE1g9SJnRzxnVA5OxuZ9OaE@@; ctor76E2B0/dtor70AAF0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| container8 | 0x8 | NativeSharedPtr | 16-byte pair;71BC30 copies payload/control, retains newstrong then releases oldstrong/weak | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| container18 | 0x18 | NativeSharedPtr | 16-byte pair;71BC30 copies payload/control, retains newstrong then releases oldstrong/weak | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| value28 | 0x28 | uint64 bits | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| text30 | 0x30 | JuceString | owned reference-counted text | captures/model-inventory-20261023/functions/0x14070aaf0.json |
| text38 | 0x38 | JuceString | owned reference-counted text | captures/model-inventory-20261023/functions/0x14070aaf0.json |
| value40 | 0x40 | int32 bits | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| value44 | 0x44 | int32 bits | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| value48 | 0x48 | int32 bits | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| value4c | 0x4c | int32 bits | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| flag50 | 0x50 | uint8 | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| flag51 | 0x51 | uint8 | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| flag52 | 0x52 | uint8 | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| flag53 | 0x53 | uint8 | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |
| flag54 | 0x54 | uint8 | scalar; meaning unresolved | captures/model-inventory-20261023/functions/0x140bf0b80.json |

**生命周期：** {'construct': '76E2B0 initializes base slots0, text30 empty, text38 untitled, QWORD40=1,DWORD48=16,DWORD4C=44100,DWORD50=1,byte54=0', 'retain': 'no independent raw-pointer ownership', 'release': '70AAF0 releases both text owners then709990', 'invalidation': 'Project disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x14070aaf0.json', 'captures/model-inventory-20261023/functions/0x14076e2b0.json']}

- NestedObject：destructor ends in709990(this), invalidating weak target
- NativeSharedPtr：owns two shared payloads at+8/+24

**语义未定：**

- Friendly names and units of scalar fields40..84; scalar widths and String ownership are established.

**范围与限制：**

- Selected ctor initializes both sharedpairsNULL; copy/cleanup only manipulate pair/control ABI and do not dereference payload. Concrete dynamic payload specializations are not claimed or needed for selected copied-value contract.

## ProjectTrackArray

container；{'size_bytes': 16, 'element_stride_bytes': 8, 'applicability': 'owning raw-model pointer array; count/capacity are int32'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| data | 0x0 | pointer to Track* | owns backing and each attached raw model; holder transfer is synchronous and non-refcounted | captures/revalidation-20261018/navigation-v1/static-v2/track.json |
| capacity | 0x8 | int32 | scalar; insertion grows storage | sdk/backend/live/sv_layout.h:2404 |
| count | 0xc | int32 | scalar | captures/revalidation-20261018/navigation-v1/static-v2/track.json |

**生命周期：** {'construct': 'initialized empty by containing owner', 'retain': 'Insertion sets model.parent through virtualslot2 and consumes inputpointer holder; growth uses8-byte pointers, capacity rounded to multiple8 near1.5*newcount', 'release': 'BEF3E0 captures optional undo snapshot, extracts indexedpointer by memmove, decrementscount, shrinks when2*count<capacity, synchronously notifies with borrowed removedpointer then virtual-deletes model(flags1)', 'invalidation': 'owner deletion or container reallocation', 'evidence': ['captures/revalidation-20261018/navigation-v1/static-v2/track.json']}


**范围与限制：**

- No universal allocationfailure/exception rollback or reentrancy guarantee inferred from selected complete normal paths.

## PropertyEntry

native dictionary entry；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| key | 0x0 | interned JuceString | retained by dictionary | sdk/backend/live/sv_layout.h:3668; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/dynamicObjectDelete.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/propertyInsert.json |
| value | 0x8 | Var | retained by dictionary | sdk/backend/live/sv_layout.h:3668; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/dynamicObjectDelete.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/propertyInsert.json |

**生命周期：** {'construct': 'F2DC40 copies key and Var', 'retain': 'native String and Var copy', 'release': 'container clears all key/value owners', 'invalidation': 'outer owner release or property mutation', 'evidence': ['sdk/backend/live/sv_layout.h:3668', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/dynamicObjectDelete.json', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/propertyInsert.json']}

- Var：inline value
- JuceString：key storage

## RefCountedNativeObject

native polymorphic reference-counted base；{'minimum_access_bytes': 12}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | concrete deleting-destructor table* | static image | captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/dynamicObjectDelete.json |
| refs | 0x8 | atomic int32 | native owner count | captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectReleaseDirect.json |

**生命周期：** {'construct': 'concrete constructor establishes actual allocation and initial count', 'retain': 'atomic increment+8', 'release': 'last owner invokes virtualslot0(flags1)', 'invalidation': 'last native owner; pointer readability is not lifetime proof', 'evidence': ['captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectReleaseDirect.json']}


## RefCountedTargetLink

native reference-counted callback/target link prefix；{'minimum_access_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | RefCountedNativeObject | reference-counted holder | captures/model-inventory-20261023/functions/0x14070cc70.json |
| target | 0x10 | polymorphic target* or NULL | target lifetime separate from link ownership | captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'selected24B notification link allocated by F501E0; concrete table1415C7890', 'retain': 'native refcount+8', 'release': 'last reference invokes concrete deleting destructor', 'invalidation': 'receiver7A4240 clears link.target before releasing master owner; F50CB0 preserves event intoRDX, checks targetNULL, then calls target virtualslot1(receiver,event)', 'evidence': ['captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- RefCountedNativeObject：primary base
- NotificationTargetLink：selected concrete notification recipient link

## ReferenceEditUndoAction

native_undo_action；1152-byte action; ctor773F80; primarytable14159DA30; deletingdtor774050; distinct from616B reference membership action

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x08 | NativeObjectPath | owned_path | captures/revalidation-20261020/ref-clone/static-v1/refOffsetActionConstruct.json |
| first_perform | 0x40 | uint8 initialized1 | value | captures/revalidation-20261020/ref-clone/static-v1/refOffsetActionConstruct.json |
| old_index | 0x48 | int32 main0/extra1..N | value | captures/revalidation-20261020/ref-clone/static-v1/refOffsetActionConstruct.json |
| new_index | 0x4C | int32 main0/extra1..N | value | captures/revalidation-20261020/ref-clone/static-v1/refOffsetActionConstruct.json |
| old_reference | 0x50 | NoteGroupReference | embedded536B_owned_snapshot | captures/revalidation-20261020/ref-clone/static-v1/refOffsetActionConstruct.json |
| new_reference | 0x268 | NoteGroupReference | embedded536B_owned_snapshot | captures/revalidation-20261020/ref-clone/static-v1/refOffsetActionConstruct.json |

**生命周期：** {'construct': 'C0F780 detaches Ref210 and passesconsumed holder to773F80; constructsoldRef50,newRef268 viaC0D4B0,transfers1152B action toTrackslot7', 'retain': 'C14BE0 undo/C14AE0 redo resolveTrack,refusealreadyactiveRef1E8,preparecorrectmain/extra,copyold/newRef viaC092B0,committoold/newindex history0', 'release': '774050 destroys newRef268 andoldRef50 via76B3E0,pathselectors20/indices08 via7035C0,flags&1 freesaction', 'invalidation': 'Historyclear/branch disposal; snapshots haveindependent children/Strings but borrow targetGroup pointers', 'evidence': ['captures/revalidation-20261020/ref-clone/static-v1/refOffsetActionConstruct.json']}

- Track：C10350/C0F780 main0 orsortedextra brackets own Ref edit transaction; path resolves Track
- NoteGroupReference：owns two536B snapshots; ctorC0D4B0 consumes/deletes transferred old temporary Ref210 aftercopy
- NativeObjectPath：56B path at08; doesnot retain raw Track

## ReferenceReorderOperation

native_notification_operation；32-byte descriptor vtable14159DDF0 postedtoTrack

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070c290.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| old_index | 0x18 | int32 | value | captures/model-inventory-20261023/functions/0x140c0f780.json |
| new_index | 0x1C | int32 | value | captures/model-inventory-20261023/functions/0x140c0f780.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/model-inventory-20261023/functions/0x140c0f780.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070c290.json', 'captures/model-inventory-20261023/functions/0x14070c290.json']}

- Track：extraRefresort emitsold/newindices
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## ReferenceTimeOperation

native_notification_operation；32-byte descriptor vtable14159DE20

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070c290.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| changed | 0x18 | uint8 initialized1 onoffset/rangechange | value | captures/model-inventory-20261023/functions/0x140c0f780.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/model-inventory-20261023/functions/0x140c0f780.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070c290.json', 'captures/model-inventory-20261023/functions/0x14070c290.json']}

- NoteGroupReference：comparesold/newsnapshot58,60,68,70 fieldsandpoststoRef
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## ReferenceVoiceOperation

native_notification_operation；32-byte descriptor vtable14159DCA8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070c290.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| flags | 0x18 | uint8[5]; flag18 general,19 modepitch,1A acousticother,1Bspacing,1Calways1; exactconsumer meaningspending | value | captures/model-inventory-20261023/functions/0x140c0f780.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/model-inventory-20261023/functions/0x140c0f780.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070c290.json', 'captures/model-inventory-20261023/functions/0x14070c290.json']}

- NoteGroupReference：comparesold/newacoustics andmodehashnodes,poststoRef
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

**语义未定：**

- Payloadflagconsumersemanticnamesremainunproved; widths/ownershipareknown.

## ResamplerFilterState

container_element；32-byte per-channel resampling history; allocationstride32 inE5EE60

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| history | 0x0 | double[4] | mutable per-channel numeric history read/written by E5E4B0 | captures/model-inventory-20261023/functions/0x140e5e4b0.json |

**生命周期：** {'construct': 'E5EE60 calloc(channels,32) creates zeroed array', 'retain': 'PlaybackAudioWrapper owns entire filterstate array', 'release': 'prepare replaces allocation;7ACFE0 frees backing once', 'invalidation': 'wrapper reprepare/disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140e5ee60.json', 'captures/model-inventory-20261023/functions/0x140e5e4b0.json', 'captures/model-inventory-20261023/functions/0x1407acfe0.json']}


## RetakeActiveOperation

native_notification_operation；40-byte descriptor vtable14159D198

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x140722510.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| active_record | 0x18 | RetakeRecord* | borrowed_from_owned_list | captures/revalidation-20261020/retake-core/static-v1/setActiveTakeCore.json |
| flags | 0x20 | uint8[6];20 active1,22changed1,23durationseedchanged,24pitchseedchanged,25timbreseedchanged;otherflags0 | value | captures/revalidation-20261020/retake-core/static-v1/setActiveTakeCore.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/revalidation-20261020/retake-core/static-v1/setActiveTakeCore.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x140722510.json', 'captures/model-inventory-20261023/functions/0x140722510.json']}

- RetakeList：activeID update posts record pointer and seed-change flags
- RetakeRecord：borrows selected record; flags compare three seed fields to former active record
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## RetakeActiveUndoAction

native_undo_action；80-byte action; vtable0x14159D218; inline ctor in BF3DC0; undoC16A80/redoC169D0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x08 | NativeObjectPath | owned_path | captures/revalidation-20261020/retake-core/static-v2/activeUndo.json |
| old_take_ID | 0x48 | int32 | value | captures/revalidation-20261020/retake-core/static-v2/activeUndo.json |
| new_take_ID | 0x4C | int32 | value | captures/revalidation-20261020/retake-core/static-v2/activeRedo.json |
| first_perform | 0x40 | uint8 initialized1 | value | captures/revalidation-20261020/retake-core/static-v1/setActiveTakeCore.json |
| selector_vector_alias | 0x20 | StdVectorInt32 (alias of target_path.selectors) | owned_path | captures/model-inventory-20261023/functions/0x140769e10.json |

**生命周期：** {'construct': 'BF3DC0 changed/validID/history1 allocates80B, constructs NativeObjectPath+8 viaD9A550, initializes first-perform40=1,oldID48,newID4C, transfers action to model vtable+38', 'retain': 'UndoManager owns action', 'release': '769E10 destroys path.selectors vector20 and path.indices vector08 via7035C0; inline old/new IDs need no heap release; flags&1 frees80B action.', 'invalidation': 'Action history disposal', 'evidence': ['captures/revalidation-20261020/retake-core/static-v2/activeUndo.json', 'captures/revalidation-20261020/retake-core/static-v1/setActiveTakeCore.json', 'captures/model-inventory-20261023/functions/0x140769e10.json']}

- RetakeList：resolves RTTI target then BF3DC0(old/new ID,history0)
- NativeObjectPath：one56B path ataction08; its indices vector isaction08,selectors vectoraction20,flagsaction38/39

## RetakeCollectionOperation

native_notification_operation；24-byte payload-free descriptor vtable14159D1B0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x00 | ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity | embedded_refcount_and_callback_link_owner | captures/model-inventory-20261023/functions/0x14070cc70.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'Native producer allocates descriptor with shown fixed fields', 'retain': 'Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself.', 'release': 'D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors. Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1. Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE.', 'invalidation': 'Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch.', 'evidence': ['captures/revalidation-20261020/retake-core/static-v2/insertTakeCore.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json']}

- RetakeList：insert/delete post collection-changed operation after native allocation/free
- NativeObjectPath：D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal
- ModelChangeEvent：common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor
- RefCountedTargetLink：base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch

## RetakeInsertDeleteUndoAction

native_undo_action；ctor0x1407701E0; vtable0x14159D258; allocation104B from native insert/delete producers

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x08 | NativeObjectPath | owned_path | captures/revalidation-20261020/retake-core/static-v2/insertDeleteActionCtor.json |
| first_perform | 0x40 | uint8 | value | captures/revalidation-20261020/retake-core/static-v2/insertDeleteActionCtor.json |
| take_ID | 0x48 | int32 | value | captures/revalidation-20261020/retake-core/static-v2/insertDeleteActionCtor.json |
| operation_direction | 0x4C | uint8 | value | captures/revalidation-20261020/retake-core/static-v2/insertDeleteActionCtor.json |
| take_snapshot | 0x50 | RetakeRecord 24-byte inline copy (all six words, including auxiliary) | embedded_value | captures/revalidation-20261020/retake-core/static-v2/insertDeleteActionCtor.json |
| selector_vector_alias | 0x20 | StdVectorInt32 (alias of target_path.selectors) | owned_path | captures/model-inventory-20261023/functions/0x140770280.json |

**生命周期：** {'construct': 'Constructed with selected take ID and direction; snapshots complete record', 'retain': 'UndoManager owns action', 'release': '770280 destroys path.selectors vector20 and path.indices vector08 via7035C0; inline24B record needs no heap release; flags&1 frees action.', 'invalidation': 'Action history disposal', 'evidence': ['captures/revalidation-20261020/retake-core/static-v2/insertDeleteActionCtor.json', 'captures/model-inventory-20261023/functions/0x140770280.json']}

- RetakeList：resolve target model through path and RTTI, then insert/delete without new history
- RetakeRecord：copies ID, liked, all three seeds and auxiliary from selected take
- NativeObjectPath：one56B path ataction08; its indices vector isaction08,selectors vectoraction20,flagsaction38/39

## RetakeList

embedded_native_cpp_model；RTTI m0wnnzNjbr; primary vtable0x14159D1C8; embedded Note+C8 or Ref+198

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| take_data | 0x38 | RetakeRecord** | owned_individually_allocated_records | sdk/backend/live/sv_layout.h:3801 |
| take_capacity | 0x40 | int32 | value | sdk/backend/live/sv_layout.h:3807 |
| take_count | 0x44 | int32 | value | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/RetakeList_getNumTakes_body.json |
| active_take | 0x48 | int32 signed ID | value | sdk/backend/live/sv_layout.h:3802 |

**生命周期：** {'construct': 'BF3B40 initializes links/provider0,collection data0/cap0/count0,activeID0; allocates24B default record ID0,liked0,seeds0,aux=-1 and inserts pointer', 'retain': '770310 allocates separate24-byte records and copies all six storage words incl liked byte/aux; generic metadata uses Var copy independently', 'release': '76B570 clears owned record collection through70FCA0, resets count44, frees pointer array38 viaA16150, disposes generic metadata30 via710EE0/free, then NestedObject base709990', 'invalidation': 'Owning Note destruction; take deletion/history replacement', 'evidence': ['captures/revalidation-20261020/retake-core/static-v2/insertTakeCore.json', 'captures/model-inventory-20261023/functions/0x140bf3b40.json', 'captures/model-inventory-20261023/functions/0x14076b570.json', 'captures/model-inventory-20261023/functions/0x140770310.json']}

- Note：embedded raw object; Note.getRetakes manufactures owned OBJECT wrapper
- RetakeRecord：pointer array, each record allocated/copied independently with 24-byte payload
- NoteGroupReference：also embedded at Ref+198; provider set to owning Ref

**语义未定：**

- Retake record+14 product semantics; native generation behavior is known but no serialized key was found.

## RetakeRecord

native_heap_record；24-byte take record; not a model handle

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| id | 0x00 | int32 | value | captures/revalidation-20261020/retake-core/static-v3/serializeTakeList.json |
| liked | 0x04 | uint8 boolean | value | captures/revalidation-20261020/retake-core/static-v3/serializeTakeList.json |
| seed_duration | 0x08 | uint32 | value | captures/revalidation-20261020/retake-core/static-v3/serializeTakeList.json |
| seed_pitch | 0x0C | uint32 | value | captures/revalidation-20261020/retake-core/static-v3/serializeTakeList.json |
| seed_timbre | 0x10 | uint32 | value | captures/revalidation-20261020/retake-core/static-v3/serializeTakeList.json |
| auxiliary | 0x14 | int32, not serialized | value | sdk/backend/live/sv_layout.h:3784 |

**生命周期：** {'construct': 'Allocated/copied by take insertion', 'retain': 'No public independent retain', 'release': 'Native list/action record cleanup', 'invalidation': 'Deletion, owner teardown, undo/redo replacement', 'evidence': ['captures/revalidation-20261020/retake-core/static-v2/insertTakeCore.json']}

- RetakeList：owned pointer-array element; action snapshots copy record

**语义未定：**

- Auxiliary+14 product semantic meaning; ctor=-1,generation=max(existing)+1,full native copy preserved,serialization omits it.

## RootNestedObject

native64B root-model base shared by Project and preferences；{'minimum_access_bytes': 64, 'scope': 'No standalone64B heap allocation asserted; concreteProject/HostPreferences contain this base. Bytes53..55 unaccessed.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| nested | 0x0 | NestedObject | inline48B model ownership/provider base | captures/model-inventory-20261023/functions/0x140d9ac20.json |
| registry_id | 0x30 | uint32 | assigned from incrementing global14192F3D0 | captures/model-inventory-20261023/functions/0x140d9ac20.json |
| is_memory_managed | 0x34 | uint8 | constructor0; native root managed flag | captures/model-inventory-20261023/functions/0x140d9ac20.json; captures/model-inventory-20261023/functions/0x140bca890.json |
| undo_manager | 0x38 | UndoManager* or NULL | borrowed; constructorNULL, not destroyed bybase | captures/model-inventory-20261023/functions/0x140d9ac20.json; captures/model-inventory-20261023/functions/0x140d9aaa0.json |

**生命周期：** {'construct': 'D9AC20 initializes64B root prefix, assigns DWORD id and registers borrowedself in globalvector undernativegate', 'retain': 'registration does not retain model; NestedObject cells retain their own allocations', 'release': 'D9AAA0 removes matchingself fromglobalvector then709990 releases NestedObject cell owners', 'invalidation': 'root removal invalidates registry lookup before nested ownership disposal', 'evidence': ['captures/model-inventory-20261023/functions/0x140d9aaa0.json', 'captures/model-inventory-20261023/functions/0x140709990.json']}

- NestedObject：primary base
- NativeRootRegistry：borrowed registration
- UndoManager：optional borrowed transaction owner

**范围与限制：**

- No standalone64B heap allocation asserted; concreteProject/HostPreferences contain this base. Bytes53..55 unaccessed.

## SVNamespace

native global namespace dictionary；{}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |

**生命周期：** {'construct': 'BCF0B0 creates DynamicObject refs0 with37 method properties plus QUARTER', 'retain': 'SDK explicit OBJECT copy retains its separate namespace', 'release': 'SDK discard before environment; timer-owned self copies released independently', 'invalidation': 'native env+88 was only construction temporary and is already dangling after ctor', 'evidence': ['captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/namespaceRegister.json', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/environmentConstruct.json']}

- DynamicObject：same physical container
- MethodClosure：each function property borrows environment

## SamplePositionInterface

native_class；{'size_bytes': 24, 'vtable': '0x14158F778', 'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140ab7720.json'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | static borrowed | sdk/backend/live/sv_layout.h:2988 |
| source | 0x8 | AudioOutputStream* | borrowed source dependency | sdk/backend/live/sv_layout.h:3007 |
| position | 0x10 | atomic int64 samples | ownedlocalcounter16; getreturnsint64, setexchanges, EOF addsframes | sdk/backend/live/sv_layout.h:3008 |

**生命周期：** {'construct': 'AB7720 allocates24B,sets table/source8/position16=0 underPlaybackcontrol spin188', 'retain': 'owned by Playback+A0; source pointer borrowed', 'release': '7100C0 flags1 freesadapter only; borrowedsource lifetimeowned byNativeAudioSession', 'invalidation': 'stream/interface replacement', 'evidence': ['sdk/backend/live/sv_layout.h:2988', 'sdk/backend/live/sv_layout.h:3000', 'captures/model-inventory-20261023/functions/0x140722580.json', 'captures/model-inventory-20261023/functions/0x1407100c0.json']}

- AudioOutputStream：source slot4 called before own counter exchange
- NativeAudioSourceInterface：borrows source8; deletingadapter doesnot delete source
- AudioSourceChannelInfo：slot3 borrows16B outputdescriptor

**范围与限制：**

- Selected fixedvirtual slots and dataowners are established; no standalone hostcall or global concurrency guarantee implied.

## ScaleDefinition

embedded_scalar_pair_and_dictionary_projection；NoteGroup+0x298 two signed int32 values

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| type | 0x00 | int32 enum 0..14 | value | sdk/backend/live/sv_layout.h:2360 |
| root | 0x04 | int32 enum 0..11 (C..B) | value | sdk/backend/live/sv_layout.h:2360 |

**生命周期：** {'construct': 'Initialized/loaded with Group', 'retain': 'Value pair, no independent retain', 'release': 'No independent release', 'invalidation': 'Group destruction', 'evidence': ['sdk/backend/live/sv_layout.h:2360']}

- NoteGroup：embedded at +0x298; getter builds native dictionary projection

## ScaleNameVector

native24B vector of32B scale catalogue strings；{'size_bytes': 24, 'getter_semantics': 'BC3610 copies root text;BC3910 uses type-vector count but C55160 maps index to canonical API names (NaturalMinor etc), not display strings with spaces'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| begin | 0x0 | NativeStdString* | owned contiguous allocation | captures/model-inventory-20261023/functions/0x1407076b0.json |
| end | 0x8 | NativeStdString* | one past last string | captures/model-inventory-20261023/functions/0x1407076b0.json |
| capacity_end | 0x10 | NativeStdString* | one past allocation | captures/model-inventory-20261023/functions/0x1407076b0.json |

**生命周期：** {'construct': '6F0120 initializes12 chromatic root strings at141930530;6EF620 initializes15 display type strings at141930560;7076B0 copies32B elements', 'retain': 'static process owners; getters build separate native VarArray/String copies', 'release': 'exit1411EE640/1411EE660 call707FC0, destroy each string then free vector storage', 'invalidation': 'process static teardown; returned String arrays hold independent owners', 'evidence': ['captures/model-inventory-20261023/functions/0x140707fc0.json', 'captures/model-inventory-20261023/functions/0x1411ee640.json', 'captures/model-inventory-20261023/functions/0x1411ee660.json']}

- NativeStdString：owned32B entries

## ScriptDataNode

native metadata bucket-chain entry；{'size_bytes': 32}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| key | 0x0 | JuceString | owned key reference | captures/model-inventory-20261023/functions/0x14077b290.json; captures/model-inventory-20261023/functions/0x140710ee0.json |
| value | 0x8 | Var | owned value | captures/model-inventory-20261023/functions/0x140710ee0.json |
| next | 0x18 | ScriptDataNode* | owned by enclosing store chain | captures/model-inventory-20261023/functions/0x14077b290.json |

**生命周期：** {'construct': 'native insertion allocates node and copies key/value', 'retain': 'String/Var native copy; next is container link, not refcount', 'release': 'cleanup Var, release key, free node; loop advances next separately', 'invalidation': 'store erase/clear or destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140710ee0.json']}

- JuceString：owned key
- Var：owned value

## ScriptDataOwner

native8B nonpolymorphic metadata-owner base；{'size_bytes': 8, 'type_descriptor': '0x1418e2620', 'concrete_offsets': 'tQmD family+30;Project yuUM family+40;PitchControl complete+38 because Scriptable base starts+8'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| store | 0x0 | ScriptDataStore* or NULL | owned optional32B store | captures/model-inventory-20261023/functions/0x1407a51c0.json |

**生命周期：** {'construct': 'concrete model initializes optional pointerNULL', 'retain': 'copy uses independent store/nodes with native key/Var copies', 'release': 'concrete model destructor710EE0 then native free', 'invalidation': 'clear frees optional store; owner subobject remains in model', 'evidence': ['captures/model-inventory-20261023/functions/0x1407a51c0.json', 'captures/model-inventory-20261023/functions/0x1407a52f0.json']}

- ScriptDataStore：owned optional store

## ScriptDataStore

native chained hash dictionary for metadata；{'unaccessed_storage': 'First8B are not accessed by selected constructor/lookup/set/remove/clear/copy/destructor paths; preserve opaque bytes, do not classify them as padding or a lock.', 'allocation_bytes': 32, 'copy_semantics': '7A48F0 builds independent store/nodes, retains keys and copies Vars by tag+60. Objects/arrays retain shared payload; this is not universal recursive cloning.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| buckets | 0x8 | JuceArrayHeader<ScriptDataNode*> | owns bucket pointer storage | captures/model-inventory-20261023/functions/0x1407329a0.json; captures/model-inventory-20261023/functions/0x14075d2e0.json |
| size | 0x18 | int32 entry count | inline | captures/model-inventory-20261023/functions/0x14077b0c0.json |

**生命周期：** {'construct': '7A42B0 lazily allocates32B and calls7329A0', 'retain': 'keys and Var entries copied by native insertion', 'release': '710EE0 destroys store contents then native delete', 'invalidation': 'owner clear/replacement/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x1407a42b0.json']}

- ScriptDataNode：owned bucket chains
- ScriptDataUndoAction：set/remove/clear mutation undo dependency

## ScriptDataUndoAction

native metadata mutation undo action；{'allocation_bytes': 112, 'replay': {'undo': '7A51C0 uses oldVar+50', 'redo': '7A52F0 uses newVar+60', 'target': 'resolve NativeObjectPath then RTTI-cast DnV base to ScriptDataOwner TD1418E2620; same action handles adjusted+30/+40 metadata families', 'mutation': 'NULL sentinel1415C0ED0 flag tag+1 erases key and frees empty store; otherwise77B0C0 copies value into lazily allocated store; VOID1415C0CC0 has flag0 and is distinct', 'evidence': ['captures/model-inventory-20261023/functions/0x1407a51c0.json', 'captures/model-inventory-20261023/functions/0x1407a52f0.json', 'captures/model-inventory-20261023/046-var-tables.json']}}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeUndoAction prefix | owns target path | captures/model-inventory-20261023/functions/0x1407a5110.json |
| key | 0x48 | JuceString | retained key | captures/model-inventory-20261023/functions/0x1407a5110.json |
| old_value | 0x50 | Var | owned native copy | captures/model-inventory-20261023/functions/0x1407a5110.json |
| new_value | 0x60 | Var | owned native copy | captures/model-inventory-20261023/functions/0x1407a5110.json |

**生命周期：** {'construct': '7A42B0 allocates112B;7A5110 initializes table1415B58D8 and retained values', 'retain': 'history owns action; key/old/new values retain their payloads independently', 'release': '7A5F30 cleans newVar,oldVar,key,selectors vector,indices vector, then allocation when flags1', 'invalidation': 'history clear; target path may become invalid while captured values stay owned', 'evidence': ['captures/model-inventory-20261023/functions/0x1407a5110.json', 'captures/model-inventory-20261023/functions/0x1407a5f30.json']}

- NativeUndoAction：base
- Var：old/new values

## ScriptEnvironment

host Lua script-environment object；{'base_teardown': 'BD03B0 unregisters matching callbacks, releases lifetime strong owner, destroys optional translation table through712540 and frees it, then cleans interrupt Var. Observer remains borrowed.', 'allocation_bytes': 184}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | vtable1415974A0 | static | captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/environmentConstruct.json |
| document | 0x8 | Document* | borrowed current document | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| interrupt_marker | 0x10 | Var containing String __interrupt__ | owned String payload | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| translations | 0x20 | NativeTranslationTable* or NULL | owns optional72B translation table; constructorNULL | captures/model-inventory-20261023/functions/0x140bd0cd0.json; captures/model-inventory-20261023/functions/0x140bd03b0.json |
| lifetime_token | 0x28 | NativeSharedPtr<byte> | owns one-byte lifetime marker | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| callback_holder | 0x38 | NativeCallableHolder | owned native callable | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| callback_holder.target | 0x70 | type-erased callable target* | alias of inline holder+38 target member+38 | captures/model-inventory-20261023/functions/0x140bd11e0.json |
| observer | 0x78 | ScriptObserver* | borrowed; destructor does not delete | sdk/backend/live/sv_layout.h:3306 |
| lua_state | 0x80 | lua_State* | owned Lua runtime state | captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/environmentConstruct.json |
| retired_namespace_pointer | 0x88 | DynamicObject* | dangling after constructor; MUST NOT use | captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/environmentConstruct.json |
| finished | 0x90 | uint8 | inline callback admission flag | sdk/backend/live/sv_layout.h:3332 |
| source_location | 0x98 | ScriptSourceLocation | inline24B with two int32 indices and two owned Strings | captures/model-inventory-20261023/functions/0x140b84d30.json; captures/model-inventory-20261023/functions/0x140761c70.json |
| value_registry | 0xb0 | LuaValueRegistry* | owned16B registry header | captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/environmentConstruct.json |

**生命周期：** {'construct': 'B85860 allocates Lua state and establishes SV global after baseBD11E0', 'retain': 'SDK owns environment; closures borrow it, timers hold weak lifetime marker', 'release': 'B856B0 removes Lua-state lookup entry, closes Lua throughE37810, THEN761D80 invalidates surviving wrappers and clears registry;761550 destroys source location, holder target is destroyed,thenBD03B0 tears down base', 'invalidation': 'finish sets90 but keeps allocation; end/error/project replacement disposes environment', 'evidence': ['captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/environmentDestroy.json', 'sdk/backend/live/sv_layout.h:3332']}

- Document：borrowed
- NativeCallableHolder：inline owned member+38
- NativeSharedPtr：owns lifetime marker
- EnvironmentLifetimeControl：concrete marker ownership
- NativeTranslationTable：owned optional translation cache
- ScriptObserver：borrowed callback interface
- LuaEnvironmentLookup：borrowed state-to-environment registration
- ScriptRegistrationStore：removes matching borrowed-environment registrations during base destruction
- ScriptSourceLocation：owned inline error frame at98
- LuaValueRegistry：owned registry

## ScriptObserver

borrowed native five-operation script observer interface；{'minimum_access_bytes': 8, 'virtual_operations': {'0': 'release(observer*,uint32 flags)', '1': 'finish(observer*,env*)', '2': 'runtime_error(observer*,env*,const JuceString*,const ScriptSourceLocation* or NULL)', '3': 'compile_error(observer*,env*,const JuceString*)', '4': 'invocation_error(observer*,env*,const NativeScriptError*,const ScriptSourceLocation*)'}, 'scope': 'Interface prefix only; SDK two-word storage is not a host concrete allocation size. Return values are unused.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | five-slot observer callback table* | owned by external observer implementation | sdk/backend/live/sv_layout.h:3394 |

**生命周期：** {'construct': 'external implementation supplies callback object; environment initializes pointerNULL', 'retain': 'environment borrows without retaining', 'release': 'environment destructor does not delete observer', 'invalidation': 'external owner must keep observer alive throughout callbacks; callback arguments are borrowed for call', 'evidence': ['captures/model-inventory-20261023/functions/0x140bd11e0.json', 'captures/model-inventory-20261023/functions/0x140bd03b0.json']}

- ScriptSourceLocation：borrowed error callback argument
- NativeScriptError：borrowed invocation-error callback argument

**范围与限制：**

- Interface prefix only; SDK two-word storage is not a host concrete allocation size. Return values are unused.

## ScriptRegistrationNode

native56B callback-registration bucket entry；{'allocation_bytes': 56}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| key | 0x0 | uint64 | inline hash key | captures/model-inventory-20261023/functions/0x140bd6710.json |
| first_callbacks | 0x8 | JuceArrayHeader<ScriptRegistrationRecord> | owns callback Vars and array allocation | captures/model-inventory-20261023/functions/0x140bd6710.json |
| second_callbacks | 0x18 | JuceArrayHeader<ScriptRegistrationRecord> | owns callback Vars and array allocation | captures/model-inventory-20261023/functions/0x140bd6710.json |
| context | 0x28 | RefCountedNativeObject* or NULL | owned optional reference | captures/model-inventory-20261023/functions/0x140bd6710.json |
| next | 0x30 | ScriptRegistrationNode* | container-owned chain link | captures/model-inventory-20261023/functions/0x140bd6710.json |

**生命周期：** {'construct': 'BD6710 fallback insertion allocates56B and copies empty callback arrays', 'retain': 'callback Vars own their native payloads; optional context has native refs+8', 'release': 'release context, destroy second/first callback arrays through766040, then native free', 'invalidation': 'node erased once both arrays empty', 'evidence': ['captures/model-inventory-20261023/functions/0x140bd6710.json']}

- ScriptRegistrationRecord：owned24B array records
- RefCountedNativeObject：optional context owner

## ScriptRegistrationRecord

native24B callback and borrowed-environment pair；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| callback | 0x0 | Var | owned native callback | captures/model-inventory-20261023/functions/0x140bd6710.json |
| environment | 0x10 | ScriptEnvironment* | borrowed identity for removal | captures/model-inventory-20261023/functions/0x140bd6710.json |

**生命周期：** {'construct': 'array record carries native Var plus borrowed env', 'retain': 'Var copy semantics', 'release': 'erase moves records by Var swap, invokes removed tail tag+58, then shrinks count/storage', 'invalidation': 'array mutation invalidates record addresses; environment match triggers removal', 'evidence': ['captures/model-inventory-20261023/functions/0x140bd6710.json']}

- Var：owned callback value

## ScriptRegistrationStore

selected cleanup view of global script callback manager；{'minimum_access_bytes': 52, 'scope': 'Only base-destructor cleanup dependency; excluded UI registration and dispatch methods are not added to API scope.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| buckets | 0x20 | JuceArrayHeader<ScriptRegistrationNode*> | owned bucket array within map at24 | captures/model-inventory-20261023/functions/0x140bd6710.json |
| entry_count | 0x30 | int32 | inline map count | captures/model-inventory-20261023/functions/0x140bd6710.json |

**生命周期：** {'construct': 'global manager14191D7E0 is optional; selected environment constructor does not allocate it', 'retain': 'manager owns nodes and their callback Vars', 'release': 'BD6710 removes24B records with matching borrowed env from both arrays; deletes nodes when both arrays empty', 'invalidation': 'base environment teardown removes its registrations after Lua close; no concurrent callback guarantee', 'evidence': ['captures/model-inventory-20261023/functions/0x140bd6710.json', 'captures/model-inventory-20261023/functions/0x140b856b0.json']}

- ScriptRegistrationNode：owned bucket-chain nodes

**范围与限制：**

- Only base-destructor cleanup dependency; excluded UI registration and dispatch methods are not added to API scope.

## ScriptSourceLocation

native24B error/source-location record；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| line_number | 0x0 | int32 | inline; read from Lua debug record | captures/model-inventory-20261023/functions/0x140b84760.json |
| secondary_index | 0x4 | int32 initialized-1 | inline; exact further role unverified | captures/model-inventory-20261023/functions/0x140b84760.json |
| origin_function | 0x8 | JuceString | owned function name | captures/model-inventory-20261023/functions/0x140b84760.json; captures/model-inventory-20261023/functions/0x140b84d30.json |
| additional_text | 0x10 | JuceString initially empty | owned; further semantic role unverified | captures/model-inventory-20261023/functions/0x140b84760.json |

**生命周期：** {'construct': 'B84760 reads previous Lua CallInfo/debug record; sets line,-1 and retained function name', 'retain': '761C70 move-assignment copies TWO int32 fields and swaps both owned Strings; first8B is not one int64 line field', 'release': '761550 releases additional_text then origin_function', 'invalidation': 'source-location replacement or environment disposal; reading debug info requires valid nested Lua frames', 'evidence': ['captures/model-inventory-20261023/functions/0x140761c70.json', 'captures/model-inventory-20261023/functions/0x140761550.json', 'captures/model-inventory-20261023/functions/0x140b84760.json']}

- JuceString：two owned String fields

## ScriptableNestedObject

native script-metadata base family；{}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| metadata | 0x30 | ScriptDataStore* in tQmD8 family | owned optional store | captures/revalidation-20261020/nested-bindings/types-v1/report.json; captures/revalidation-20261020/nested-bindings/static-v1/functions/setScriptData_body.json |
| project_metadata | 0x40 | ScriptDataStore* in yuUM family (alternative layout) | owned optional store | captures/revalidation-20261020/nested-bindings/types-v1/report.json; captures/revalidation-20261020/nested-bindings/static-v1/functions/setScriptData_body.json |

**生命周期：** {'construct': 'NULL optional metadata store; concrete RTTI determines layout', 'retain': 'store owns key/Var entries; getters copy returned Var', 'release': 'concrete destructor destroys optional store', 'invalidation': 'store replacement/clear/model destruction; result owners independent', 'evidence': ['captures/revalidation-20261020/nested-bindings/static-v1/functions/getScriptData_body.json', 'captures/revalidation-20261020/nested-bindings/static-v1/functions/clearScriptData_body.json']}

- NestedObject：base class
- ScriptDataOwner：adjusted nonpolymorphic owner base
- ScriptDataStore：owned optional metadata

## SettingsStringDescriptor

native24B configuration-string lookup descriptor；{'size_bytes': 24, 'scope': 'Only first24B read by703F20; captured32B prefix does not make adjacent8B a fourth field.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| section | 0x0 | const UTF8 char* | borrowed literal section name | captures/model-inventory-20261023/functions/0x140703f20.json |
| key | 0x8 | const UTF8 char* | borrowed literal property name | captures/model-inventory-20261023/functions/0x140703f20.json |
| fallback | 0x10 | JuceString | descriptor retains default; getter makes temporary ownedString Var copy | captures/model-inventory-20261023/functions/0x140703f20.json |

**生命周期：** {'construct': 'static descriptors1418A9788 forHostInfo and1418A9908 fortranslation lookup each select General/interfaceLanguage', 'retain': 'section/key interned into temporary owned Identifier values; default copied through nativeString refs', 'release': 'getter cleans temporaries after property Var copy and String conversion; static descriptor remains', 'invalidation': 'descriptor process lifetime; returnedString owns an independent native reference', 'evidence': ['captures/model-inventory-20261023/functions/0x140703f20.json']}

- JuceString：owned fallback and returned value
- NativeValueTreeHandle：section lookup result

**范围与限制：**

- Only first24B read by703F20; captured32B prefix does not make adjacent8B a fourth field.

## StdVectorInt32

MSVC native int32 vector；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| begin | 0x0 | int32* | owned allocation | captures/model-inventory-20261023/functions/0x140d9a550.json |
| end | 0x8 | int32* | one past last element | captures/model-inventory-20261023/functions/0x140d9a550.json |
| capacity_end | 0x10 | int32* | one past allocation capacity | captures/model-inventory-20261023/functions/0x140d9a550.json |

**生命周期：** {'construct': 'zero header then append/copy', 'retain': 'deep copy or move', 'release': 'native allocation release, including large-allocation header path', 'invalidation': 'growth, move or destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140d9a550.json']}


## TempoMark

native owned descriptor；{'size_bytes': 24, 'script_projection': '{position:int64,bpm:double,positionSeconds:double}'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| position | 0x0 | int64 blick | inline value | captures/revalidation-20261018/scalar-boundary-v1/static-v1/tempoBuilder.json |
| bpm | 0x8 | double | inline value | captures/revalidation-20261018/scalar-boundary-v1/static-v1/tempoBuilder.json |
| position_seconds | 0x10 | double cached integrated seconds | inline value | captures/revalidation-20261018/scalar-boundary-v1/static-v1/tempoBuilder.json |

**生命周期：** {'construct': 'addTempoMark builds24B descriptor and official native insertion recomputes seconds cache', 'retain': 'raw descriptor is borrowed; returned DynamicObject copies fields', 'release': 'TimeAxis70AA70 invokes70FCA0: eachowned24B descriptor is removedfrompointerarray andfreed directly via9E598C; thenA16150 frees arraybacking memory', 'invalidation': 'TimeAxis add/update/remove/recompute or destruction', 'evidence': ['captures/revalidation-20261018/scalar-boundary-v1/static-v1/tempoBuilder.json', 'captures/model-inventory-20261023/functions/0x14070fca0.json']}

- DynamicObject：script projection is an owned32B DynamicObject field-copy, not a borrowed descriptor
- Var：script projection property values have native tagged numeric representations

## TempoMarkChangeEvent

native notification object；{'allocation_bytes': 48, 'primary_vtable': '0x14159D6A8', 'callback_entry': '0x140F50CB0; concrete eventvtable slot1'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_update.json |
| references | 0x8 | int32 initialized0 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_update.json |
| callback_link | 0x10 | RefCountedTargetLink* | owned optional link reference; initial NULL; deleting event decrements link refs+8 and deletes onlastowner | captures/model-inventory-20261023/functions/0x14070c350.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| key | 0x18 | int64 blick | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_update.json |
| kind | 0x20 | int32:0 insert,1 update,2 remove | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_update.json |
| first_index | 0x24 | int32 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_update.json |
| last_index | 0x28 | int32 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_update.json |

**生命周期：** {'construct': 'native mutation builds keyed single-index event and callsD9B120', 'retain': 'D9B120 takes owned descriptor, builds NativeObjectPath, transfers event and moved path vectors toD99CE0 forrooted source', 'release': 'missing-root path invokes event virtual deleting slot0(flags1); rooted path is consumed byD99CE0 (downstream final-release leaf not included here); deletingdtor 0x14070c350 releasesoptional+10 reference byatomicoldrefs1 ->pointee virtualslot0(flags1), thenfrees eventifflags&1', 'invalidation': 'borrowed during native notification', 'evidence': ['captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_update.json', 'captures/model-inventory-20261023/functions/0x140d9b120.json', 'captures/model-inventory-20261023/functions/0x14070c350.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：notification owns built source path until transfer/cleanup
- RefCountedTargetLink：callbackF50CB0 reads event+10 link,link+10 target,checks bothNULL theninvokes targetvirtualslot1; link ownership independentof target lifetime

## TempoMarkSpliceAction

native undo action；{'allocation_bytes': 104, 'primary_vtable': '0x14159D558', 'replay_key': 'copied mark.position at+50; captured original array index+48 is not used byinsert/remove replay handlers'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/tempo_undo_ctor.json |
| target_path | 0x8 | NativeObjectPath (56B) | owns two int32 vectors | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/tempo_undo_ctor.json |
| first_perform | 0x40 | uint8 initially1 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/tempo_undo_ctor.json |
| index | 0x48 | int32 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/tempo_undo_ctor.json |
| is_remove | 0x4c | uint8:0 insert,1 remove | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/tempo_undo_ctor.json |
| mark | 0x50 | TempoMark inline24B | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/tempo_undo_ctor.json |

**生命周期：** {'construct': '7731B0 tempo /773120 meter captures selected mark,index,remove direction before mutation', 'retain': 'host history owns accepted action', 'release': '770280 releasesownedpathvectors+20/+8 via7035C0 thenfreesactionifflags&1; mark24B isinline value', 'invalidation': 'undo76DBF0 usesremoveflag+4C:removeaction->slot7insert;insertaction->slot8remove;redo76DC10 inverts; actualhandlers resolve pathcopy andtyped TimeAxis beforemutation', 'evidence': ['captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/tempo_undo_ctor.json', 'captures/model-inventory-20261023/functions/0x140770280.json', 'captures/model-inventory-20261023/functions/0x14076dbf0.json', 'captures/model-inventory-20261023/functions/0x14076dc10.json', 'captures/model-inventory-20261023/functions/0x140c16770.json', 'captures/model-inventory-20261023/functions/0x140c166c0.json']}

- NativeObjectPath：owned path at+8
- TempoMark：inline copied mark descriptor

## TempoMarkUpdateAction

native undo action；{'allocation_bytes': 120, 'primary_vtable': '0x14159D650'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_vptr | 0x0 | const vtable* | static image | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_insert.json |
| target_path | 0x8 | NativeObjectPath (56B) | owns two int32 vectors | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_insert.json |
| first_perform | 0x40 | uint8 initially1 | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_insert.json |
| old_mark | 0x48 | TempoMark inline24B | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_insert.json |
| new_mark | 0x60 | TempoMark inline24B | inline value | captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_insert.json |

**生命周期：** {'construct': 'duplicate-key add method native update core records old/new descriptors', 'retain': 'host history owns accepted action', 'release': '773240 releasesownedpathvectors+20/+8 via7035C0 thenfreesactionifflags&1; both24B marksinline', 'invalidation': 'undo usesoldmark+48,redo usesnewmark+60; eachcopies56B targetpath, consumes copy duringD9A2E0 resolve,RTTI-castsTimeAxis; tempo replacesbpm and recomputescache/notification; meter forwardsC06EF0(record0)', 'evidence': ['captures/revalidation-20261018/timeaxis-crud-v1/cores-static-v1/tempo_insert.json', 'captures/model-inventory-20261023/functions/0x140773240.json', 'captures/model-inventory-20261023/functions/0x140c163b0.json', 'captures/model-inventory-20261023/functions/0x140c16240.json']}

- NativeObjectPath：owned path at+8
- TempoMark：two inline copied descriptors

## TimeAxis

raw C++ model；{'allocation_bytes': 104, 'allocation_evidence': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/TimeAxis_clone_body.json', 'project_embedding': 'Project+0x48 inline (not pointer)', 'read_access_span_bytes': 96, 'mutation_access_span_bytes': 96, 'allocation_tail': {'offset': 96, 'bytes': 8, 'classification': 'unaccessed allocation tail in verified selected ctor/copy/destructor/lookup/conversion/CRUD consumers; no invented field or padding type', 'evidence': ['captures/model-inventory-20261023/functions/0x140c07270.json', 'captures/model-inventory-20261023/functions/0x140c07af0.json', 'captures/model-inventory-20261023/functions/0x14070aa70.json']}}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| scriptable_base | 0x0 | ScriptableNestedObject | inline base | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/TimeAxis_clone_body.json |
| measure_marks | 0x38 | MeasureMark** sorted owned pointer array | owns descriptors and pointer storage | captures/model-inventory-20261023/functions/0x140c06b20.json |
| measure_capacity | 0x40 | int32 | inline value | captures/model-inventory-20261023/functions/0x140c06b20.json |
| measure_count | 0x44 | int32 | inline value | captures/model-inventory-20261023/functions/0x140c06b20.json |
| tempo_marks | 0x48 | TempoMark** sorted owned pointer array | owns descriptors and pointer storage | captures/model-inventory-20261023/functions/0x140c07820.json |
| tempo_capacity | 0x50 | int32 | inline value | captures/model-inventory-20261023/functions/0x140c07820.json |
| tempo_count | 0x54 | int32 | inline value | captures/model-inventory-20261023/functions/0x140c07820.json |
| start_seconds | 0x58 | double | inline value | captures/revalidation-20261018/timeaxis-crud-v1/recompute-static-v1/tempo_recompute.json |

**生命周期：** {'construct': 'clone allocates104B, C07270 initializes through+58 thenC07AF0 deep-copies descriptors viaC06B20/C07820 and metadata+30; tempo copy includes origin+58 and cache recomputeC06910', 'retain': 'native result wrapper owns reference; raw pointer is borrowed', 'release': 'deleting dtor773300 calls70AA70 then9E598C if flags&1;70AA70 invokes70FCA0 ontempo/meter arrays, A16150 forboth backing buffers,710EE0 then9E598C forscript store+30,709990 forbase', 'invalidation': 'mark mutation can replace/reallocate descriptor pointers; removal/undo invalidates borrowed mark views; conversion cache recomputed by host setters', 'evidence': ['captures/revalidation-20261020/remaining-catalogue/static-v1/functions/TimeAxis_clone_body.json', 'captures/model-inventory-20261023/functions/0x140c07270.json', 'captures/model-inventory-20261023/functions/0x140c07af0.json', 'captures/model-inventory-20261023/functions/0x140c06b20.json', 'captures/model-inventory-20261023/functions/0x140c07820.json', 'captures/model-inventory-20261023/functions/0x14070aa70.json', 'captures/revalidation-20261020/nested-bindings/types-v1/report.json', 'captures/model-inventory-20261023/functions/0x14070fca0.json']}

- ScriptableNestedObject：base at complete+0
- TempoMark：owns sorted pointer array at+0x48 (72 decimal)
- MeasureMark：owns sorted pointer array at+0x38 (56 decimal)
- JuceArrayHeader：two16B owned pointer array headers at+0x38/+0x48 (56/72 decimal); pointerelements target24B descriptors

**范围与限制：**

- Allocation bytes96..103 (0x60..0x67) have no read/write/owner role in verified selected construction, deep copy, getters/conversion/CRUD and destruction. This is an explicit unaccessed storage boundary, not an unresolved consumed field or a padding assertion.

## TimeoutTimer

native112B one-shot timer owning callback storage；{'allocation_bytes': 112}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeTimer | inline40B timer base; concrete table1415C78D0 selects dtor812020/fire811F90 | captures/model-inventory-20261023/functions/0x140811dd0.json |
| global_registration | 0x28 | NativeGlobalRegistration | inline8B secondary base; table1415C78E8 | captures/model-inventory-20261023/functions/0x140811dd0.json; captures/model-inventory-20261023/functions/0x140f50e40.json |
| callback_holder | 0x30 | NativeCallableHolder | owns type-erased TimerCallback heap target; targetpointer at104 | captures/model-inventory-20261023/functions/0x140811dd0.json; captures/model-inventory-20261023/functions/0x14070ff90.json |

**生命周期：** {'construct': 'F50400 allocates112B;70FF90 moves BC9E10 holder through temporary into timer+30; heap target pointer transferred and each source target+38 zeroed;811DD0 registers timer with scheduler', 'retain': 'timer owns shared scheduler pair and callback holder; callback retains Vars plus weak environment marker independently', 'release': '811F90 invokes holder target virtual+10 then stops/unregisters timer viaF504B0, destroys target, unregisters secondary global base throughF50D50, releases shared scheduler viaF50A90, frees112B;812020 performs same cleanup without invoking', 'invalidation': 'one-shot fire self-deletes timer; callback can be skipped by expired environment while native timer still cleans target', 'evidence': ['captures/model-inventory-20261023/functions/0x140f50400.json', 'captures/model-inventory-20261023/functions/0x14070ff90.json', 'captures/model-inventory-20261023/functions/0x140811dd0.json', 'captures/model-inventory-20261023/functions/0x140811f90.json', 'captures/model-inventory-20261023/functions/0x140812020.json', 'captures/model-inventory-20261023/functions/0x140f504b0.json', 'captures/model-inventory-20261023/functions/0x140f50d50.json', 'captures/model-inventory-20261023/functions/0x140f50a90.json']}

- NativeCallableHolder：inline owned function storage+30
- NativeTimer：shared40B base owns scheduler registration/interval/strong owner
- TimerCallback：separate heap target moved without duplicate refcounts
- TimerScheduler：shared scheduler pointer/control pair+18
- NativeGlobalRegistration：registered secondary base at28, distinct from16B async receiver
- TimerScheduleEntry：registration stores raw timer+countdown

## TimerCallback

native64B std::function target for SV.setTimeout；{'size_bytes': 64, 'invocation': 'B86EC0 checks environment weak strong count without locking;copies callback Var and passes self in CallContext to envslot+20 B84900,which cleans owned callback on all normal branches including finished early return'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | function-target table141599390 | static | captures/model-inventory-20261023/functions/0x140bc9e10.json |
| environment | 0x8 | ScriptEnvironment* | borrowed; gated by weak owner | captures/model-inventory-20261023/functions/0x140bc9e10.json |
| environment_weak | 0x10 | NativeWeakPtr (pointer,control*) | owns weak count | captures/model-inventory-20261023/functions/0x140bc9e10.json |
| callback | 0x20 | Var | owned native copy | captures/model-inventory-20261023/functions/0x140bc9e10.json |
| self | 0x30 | Var | owned native copy | captures/model-inventory-20261023/functions/0x140bc9e10.json |

**生命周期：** {'construct': 'BC9E10 copies callback and self, constructs64B target, transfers to timerF50400', 'retain': 'each Var uses tag+60; weak owner increments control+0C', 'release': 'B86F60 releases self first, callback second, then weak owner', 'invalidation': 'env weak check suppresses invocation after disposal; queued target may still require destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140bc9e10.json', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/timerTargetDestroy.json']}

- Var：owned self/callback
- ScriptEnvironment：weak guarded env
- TimerFunctionTargetOperations：clone/invoke/destroy table
- TimeoutTimer：owns moved heap callback target

## TimerFunctionTargetOperations

static type-erased TimerCallback operation table；{'size_bytes': 48, 'table_va': '0x141599390'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| heap_clone | 0x0 | function B86E00 | allocates independent64B TimerCallback | captures/model-inventory-20261023/functions/0x140b86e00.json |
| inline_clone | 0x8 | function B86EB0 | returnsNULL; target cannot fit inline holder | captures/model-inventory-20261023/functions/0x140b86eb0.json |
| invoke | 0x10 | function B86EC0 | borrowed target input | captures/model-inventory-20261023/functions/0x140b86ec0.json |
| type_info | 0x18 | function B86F40 | static type descriptor return | captures/model-inventory-20261023/functions/0x140b86f40.json |
| destroy | 0x20 | function B86F60 | destroys retained values; frees target if flag is nonzero | captures/model-inventory-20261023/functions/0x140b86f60.json |
| callable_address | 0x28 | function B86F50 | returns target+8 | captures/model-inventory-20261023/functions/0x140b86f50.json |

**生命周期：** {'construct': 'static table141599390; six bounded function pointers; following RTTI data does not add a callable slot', 'retain': 'table itself is static; clone retains weak control and copies callback/self Vars through tag+60', 'release': 'table not freed; destroy releases self then callback then weak control, optional target allocation', 'invalidation': 'invoke checks environment weak control strong+8!=0 without acquiring a strong owner; copies callback and passes self in zero-argument CallContext to env virtual+20=B84900; finished env skips execution but still cleans callback copy', 'evidence': ['captures/model-inventory-20261023/functions/0x140b86e00.json', 'captures/model-inventory-20261023/functions/0x140b86ec0.json', 'captures/model-inventory-20261023/functions/0x140b86f60.json', 'captures/model-inventory-20261023/functions/0x140b84900.json']}

- TimerCallback：operation table for concrete64B target
- NativeCallableHolder：inline-clone refusal forces separate heap target
- CallContext：invocation self points to target+30, argvNULL,argc0

## TimerScheduleEntry

native16B scheduler vector record；{'size_bytes': 16, 'trailing_bytes': '+0C..+0F not assigned by selected record constructor; do not interpret as flags'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| timer | 0x0 | NativeTimer* | borrowed generic timer registration; selected concrete TimeoutTimer or PlaybackObserverState; timer unregisters before destruction | captures/model-inventory-20261023/functions/0x140811910.json |
| remaining_ms | 0x8 | int32 | inline countdown initialized from timer.interval_ms | captures/model-inventory-20261023/functions/0x140811910.json |

**生命周期：** {'construct': '811910 appends16B record then reorders using811BD0; records timer index at timer+8; timer ctor supports updating existing remaining interval', 'retain': 'vector stores raw pointer, not shared timer ownership', 'release': 'F504B0 compacts subsequent16B records, updates moved timers indices and decrements end; no owned payload in record', 'invalidation': 'vector growth/reorder/removal invalidates borrowed entry pointers', 'evidence': ['captures/model-inventory-20261023/functions/0x140811910.json', 'captures/model-inventory-20261023/functions/0x140811dd0.json', 'captures/model-inventory-20261023/functions/0x140f504b0.json']}

- NativeTimer：borrowed registration pointer to common40B timer base
- TimeoutTimer：selected one-shot callback timer subtype
- PlaybackObserverState：selected playback timer subtype sharing same scheduler/entry

## TimerScheduler

native784B shared timer scheduler; selected owner/storage slice；{'allocation_bytes': 784, 'lock_reserved_bytes': 48}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| thread_base | 0x0 | NativeThread | inline536B base initialized by F3C330 | captures/model-inventory-20261023/functions/0x140811310.json |
| secondary_callback | 0x218 | polymorphic subobject vptr1415C7980 | inline | captures/model-inventory-20261023/functions/0x140811310.json |
| timer_lock | 0x220 | NativeCriticalSection | inline48B reserved slot;40B Win32 access extent, unexplained8B tail belongs to shared model | captures/model-inventory-20261023/functions/0x140811310.json; captures/model-inventory-20261023/functions/0x140811910.json |
| timer_entries | 0x250 | StdVector<TimerScheduleEntry> | owns contiguous16B registration records | captures/model-inventory-20261023/functions/0x140811910.json |
| timer_dispatch_ack | 0x268 | NativeWaitableEvent | inline168B synchronization state ending at784 | captures/model-inventory-20261023/functions/0x140811310.json; captures/model-inventory-20261023/functions/0x140811560.json |

**生命周期：** {'construct': '813C40 acquires singleton weak marker under spinlock; existing live strong count acquired by CAS; otherwise alloc784B scheduler via811310 and24B shared control vt1415C7940', 'retain': 'each TimeoutTimer owns shared scheduler pair; singleton root141930840 owns weak pair at+8/+10, not an immortal strong owner', 'release': '815F50 last-strong control release sets thread.exit493, wakes thread and dispatch-ack event616, unregisters secondary stop listener536 via8081B0, joins thread F3C130(-1), frees vector592, destroys lock544 and NativeThread base, frees784B;811C70 does same cleanup as concrete deleting destructor', 'invalidation': 'timer entries are borrowed raw registrations; scheduler allocation and control have distinct final-release paths', 'evidence': ['captures/model-inventory-20261023/functions/0x140813c40.json', 'captures/model-inventory-20261023/functions/0x140813df0.json', 'captures/model-inventory-20261023/functions/0x140811910.json', 'captures/model-inventory-20261023/functions/0x140815f50.json', 'captures/model-inventory-20261023/functions/0x140811c70.json', 'captures/model-inventory-20261023/functions/0x140811560.json']}

- TimerScheduleEntry：owned registration vector+250
- TimerSchedulerControl：concrete24B control table1415C7940
- NativeThread：inline primary536B base
- NativeCriticalSection：inline reserved slot+220..+24F; next field vector+250
- NativeWaitableEvent：inline168B acknowledgement event at268
- NativeListenerListState：process-static locked stop-list state141930108 registers secondary pointer+218 via8110B0;8081B0 removes same pointer
- TimerTickMessage：worker owns one signal and queue retains posted instances

## TimerSchedulerControl

native24B concrete scheduler shared control；{'allocation_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeSharedControlBlock | shared strong/weak counts | captures/model-inventory-20261023/functions/0x140813c40.json |
| scheduler | 0x10 | TimerScheduler* | owned784B allocation | captures/model-inventory-20261023/functions/0x140813c40.json; captures/model-inventory-20261023/functions/0x140815f50.json |

**生命周期：** {'construct': '813C40 alloc24B,table1415C7940,strong1,weak1,payload+10; singleton takes additional weak reference', 'retain': 'timer copies/acquires strong owner; singleton retains weak owner; counts manipulated independently', 'release': 'last strong invokes815F50, which stops/joins/cleans/frees owned scheduler; control allocation survives for weak owners until virtualslot1=70F180 routes to deleting slot2', 'invalidation': 'weak singleton can remain after scheduler deletion; strong CAS must succeed before accessing scheduler', 'evidence': ['captures/model-inventory-20261023/functions/0x140813c40.json', 'captures/model-inventory-20261023/functions/0x140815f50.json', 'captures/model-inventory-20261023/functions/0x14070f180.json']}

- NativeSharedControlBlock：shared/weak control prefix
- TimerScheduler：owned scheduler payload

## TimerSchedulerWeakSingleton

native static24B spinlocked scheduler weak owner；{'size_bytes': 24}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| spinlock | 0x0 | atomic int32 | static synchronization | captures/model-inventory-20261023/functions/0x140813df0.json; captures/model-inventory-20261023/functions/0x140813c40.json |
| weak_scheduler | 0x8 | NativeWeakPtr<TimerScheduler> | owns weak control count; no strong scheduler retention | captures/model-inventory-20261023/functions/0x140813df0.json; captures/model-inventory-20261023/functions/0x140813c40.json |

**生命周期：** {'construct': '813DF0 TLS-static initialization zeros spinlock and16B weak pair, registers exit finalizer1411F97C0; rootVA141930840', 'retain': '813C40 locks singleton and CAS-acquires existing nonzero strong count; otherwise creates new scheduler/control and stores an owned weak pair', 'release': 'static finalizer1411F97C0 decrements weak+0C only, invokes control virtualslot1 iff last weak; independent of scheduler strong references', 'invalidation': 'expired weak pair may be replaced by a new scheduler; old control remains until final weak release', 'evidence': ['captures/model-inventory-20261023/functions/0x140813df0.json', 'captures/model-inventory-20261023/functions/0x140813c40.json', 'captures/model-inventory-20261023/functions/0x1411f97c0.json']}

- NativeWeakPtr：inline pair at8
- TimerScheduler：borrowed pointer promoted through control CAS

## TimerShutdownProxy

native8B registered timer stop-list dispatcher；{'allocation_bytes': 8, 'dispatch_ownership': '814C20 strongly retains locked-list payload and active-iteration vector, registers stack {index,limit} cursor, invokes borrowed raw listeners through supplied function-pointer adapter, removes cursor and releases shared owners; listeners are not retained by this traversal.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| base | 0x0 | NativeGlobalRegistration | inline8B base with concrete table1415C7678 | captures/model-inventory-20261023/functions/0x1408110b0.json; captures/model-inventory-20261023/functions/0x140811290.json |

**生命周期：** {'construct': '8110B0 under global lock141930880 allocates8B,registersF50E40,installs table1415C7678 and publishes global1419308B0; distinct from784B scheduler shared ownership', 'retain': 'global raw singleton pointer; registration list is raw and does not add refcounts', 'release': '811290 dispatches current static stop-list141930108 through814C20 using callback726CF8, which tail-calls listener virtualslot1; scheduler secondary receiver811C40 sets thread stop493 and wakes synchronization. Then proxy conditionally clears matching global, unregistersF50D50, frees8B when flags1.', 'invalidation': 'proxy deletion can stop registered schedulers, but does not itself own scheduler allocations', 'evidence': ['captures/model-inventory-20261023/functions/0x1408110b0.json', 'captures/model-inventory-20261023/functions/0x140811290.json', 'captures/model-inventory-20261023/functions/0x140814c20.json', 'captures/model-inventory-20261023/functions/0x140726cf8.json', 'captures/model-inventory-20261023/functions/0x140811c40.json']}

- NativeGlobalRegistration：registered concrete allocation
- NativeListenerListState：static locked stop-list141930108
- NativeListenerCallbackSlot：borrowed stack function-pointer slot726CF8 supplied indirectly to814C20
- TimerScheduler：registered secondary stop receiver+218

## TimerTickMessage

native16B refcounted queued timer dispatch signal；{'allocation_bytes': 16, 'due_dispatch': '811760 under lock selects countdown<=0, reloads interval and reorders records/updating timer indices, wakes worker, unlocks before timer virtualslot1 (TimeoutTimer811F90 self-delete), then relocks; checks100ms batch budget after each callback, signals acknowledgement event616'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | table1415C79D8: dtor70A460,callback811AA0 | static | captures/model-inventory-20261023/functions/0x140811560.json |
| refs | 0x8 | atomic int32 | one worker owner plus independent queued references | captures/model-inventory-20261023/functions/0x140811560.json |

**生命周期：** {'construct': '811560 worker alloc16B tick,refs0 then retains1 for worker loop; repeated posts use same signal object', 'retain': 'F50920 takes independent queue reference for each accepted post; worker releases its owner on exit', 'release': 'last reference invokes70A460 flags1 to free16B object; no embedded scheduler or callable to delete', 'invalidation': 'tick stores no raw scheduler.811AA0 reacquires current singleton strong owner through813E70 then811760 dispatches due timers; releases strong after callback. Pending tick can survive creating worker/scheduler without retaining it.', 'evidence': ['captures/model-inventory-20261023/functions/0x140811560.json', 'captures/model-inventory-20261023/functions/0x140811aa0.json', 'captures/model-inventory-20261023/functions/0x14070a460.json', 'captures/model-inventory-20261023/functions/0x140f50920.json', 'captures/model-inventory-20261023/functions/0x140813e70.json', 'captures/model-inventory-20261023/functions/0x140811760.json']}

- TimerSchedulerWeakSingleton：callback reacquires current live scheduler
- OptionalTimerSchedulerOwner：engaged owned strong scheduler pair returned by813E70
- NotificationMessageQueue：queue owns each posted reference

## Track

native_class；RTTI .?AVowjtM@@; TD0x1418AF0D8; primary vt0x14159D918; clone allocation1568 bytes

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| script_data | 0x30 | ScriptDataOwner | embedded8-byte optional-store owner; owns32-byte ScriptDataStore whennonNULL | captures/model-inventory-20261023/functions/0x1407a51c0.json; captures/revalidation-20261020/nested-bindings/static-v1/functions/getScriptData_body.json |
| name | 0x38 | JuceString | reference-counted text | captures/revalidation-20261018/object-creation-v1/constructors-static-v1/track_ctor.json |
| display_color | 0x40 | uint32 packed color | scalar | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Track_getDisplayColor_body.json |
| display_order | 0x44 | int32 (environment index-base added by getter) | scalar | captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Track_getDisplayOrder_body.json |
| bounced | 0x48 | uint8 boolean | scalar; setter officially nonundoable | captures/revalidation-20261018/mixer-setters-v1/static-v1/bouncedBody.json |
| mixer | 0x50 | TrackMixer | embedded; parent set to Track | captures/revalidation-20261018/object-creation-v1/constructors-static-v1/track_ctor.json |
| main_group | 0x120 | NoteGroup | embedded | captures/revalidation-20261018/object-creation-v1/constructors-static-v1/track_ctor.json |
| main_reference | 0x3f0 | NoteGroupReference | embedded; target main_group | captures/revalidation-20261018/object-creation-v1/constructors-static-v1/track_ctor.json |
| extra_references | 0x608 | TrackReferenceArray | owned collection | captures/revalidation-20261018/object-creation-v1/destructors-static-v1/track_dtor.json |
| extra_reference_count | 0x614 | int32 | scalar; getNumGroups adds1 | captures/revalidation-20261018/navigation-v1/static-v2/refCount.json |
| unfinished_edits | 0x618 | int32 | scalar | sdk/backend/live/sv_layout.h:1045 |
| flag61C | 0x61c | uint8 | scalar; constructor0; semantic meaning unresolved | captures/revalidation-20261018/object-creation-v1/constructors-static-v1/track_ctor.json |

**生命周期：** {'construct': 'C12050 initializes; C12250 copy constructor; clone allocates1568; copy ctor C12250 calls fresh ctor then C08820 assignment: copies name/color/order/bounced, Mixer, main Group and main Ref; clones every extra Ref into fresh536-byte allocation and parents it to destination', 'retain': 'native wrapper owner retains detached model until transfer/discard', 'release': '76E060 destroys extras/main-ref/main-group/mixer/name/metadata; scalar deleting destructor frees allocation', 'invalidation': 'removeTrack/history replacement may destroy and reconstruct Track; raw addresses not generation tokens', 'evidence': ['captures/revalidation-20261018/object-creation-v1/constructors-static-v1/track_ctor.json', 'captures/revalidation-20261018/object-creation-v1/destructors-static-v1/track_dtor.json', 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Track_clone_body.json', 'captures/revalidation-20261023/model-reconstruction/project-v1/evidence.json', 'captures/model-inventory-20261023/functions/0x140c12250.json', 'captures/model-inventory-20261023/functions/0x140c08820.json', 'captures/model-inventory-20261023/functions/0x140c0dac0.json']}

- ScriptableNestedObject：tQm... base at+0; raw RTTI hierarchy
- TrackMixer：embeds at+0x50
- NoteGroup：embeds main at+0x120
- NoteGroupReference：embeds main and owns extras
- Project：collection owner; parent virtual dispatch
- ScriptDataOwner：embedded8B metadata owner at+0x30

## TrackAppearanceOperation

operation；24-byte notification descriptor; vtable0x14159D980

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | static borrowed | captures/revalidation-20261018/name-setters-v1/static-v1/trackCore.json |
| refs | 0x8 | atomic int32 | RefCountedNativeObject native ownercount; constructors initialize0 | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| retained_link | 0x10 | RefCountedTargetLink* or NULL | owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link | captures/model-inventory-20261023/functions/0x140f501e0.json; captures/model-inventory-20261023/functions/0x1407a4240.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'native inline allocation/zero initialization by setter/commit', 'retain': 'D9B120 consumes; synchronous observerdispatch viaD99CE0', 'release': '70CC70 releases optional refcounted link+10 then optionally frees descriptor; dispatch consumes descriptor', 'invalidation': 'after observerdispatch', 'evidence': ['captures/revalidation-20261018/name-setters-v1/static-v1/trackCore.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d9b120.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d99ce0.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：D9B120 constructs receiverpath
- RefCountedNativeObject：reference-counted header prefix
- RefCountedTargetLink：optional owned recipient link+10
- AsyncModelNotification：asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly

## TrackCollectionOperation

operation；48-byte Track insert/remove notification; vt14159D010

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | static borrowed | captures/revalidation-20261018/track-removal-v1/static-v1/removeCore.json |
| refs | 0x8 | atomic int32 | RefCountedNativeObject native ownercount; constructors initialize0 | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| retained_link | 0x10 | RefCountedTargetLink* or NULL | owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link | captures/model-inventory-20261023/functions/0x140f501e0.json; captures/model-inventory-20261023/functions/0x1407a4240.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |
| index | 0x18 | int32 | scalar | captures/revalidation-20261018/track-removal-v1/static-v1/removeCore.json |
| display_order | 0x1c | int32 | scalar; removed Track+44 captured before deletion | captures/revalidation-20261018/track-removal-v1/static-v1/removeCore.json |
| removal | 0x20 | uint8 boolean | scalar | captures/revalidation-20261018/track-removal-v1/static-v1/removeCore.json |
| removed_track | 0x28 | Track* or NULL | borrowed during synchronous notification; caller deletes after dispatch | captures/revalidation-20261018/track-removal-v1/static-v1/removeCore.json |

**生命周期：** {'construct': 'nativeoperator_new48 in insertion/removal core', 'retain': 'D9B120 consumes, synchronousD99CE0 dispatches observer lists', 'release': '70C350 decrements optional retained_link+10 objectrefs+8, virtual-deletes if last, optionally frees descriptor; removed_track+28 stays borrowed', 'invalidation': 'after notification dispatch', 'evidence': ['captures/revalidation-20261018/track-removal-v1/static-v1/removeCore.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140befbd0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d9b120.json', 'captures/model-inventory-20261023/functions/0x14070c350.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- Track：borrowed removed object
- NativeObjectPath：D9B120 constructs current Project path
- RefCountedNativeObject：reference-counted header prefix
- RefCountedTargetLink：optional owned recipient link+10
- AsyncModelNotification：asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly

## TrackMixer

native_class；RTTI .?AVMMA46GeUC9@@; TD0x1418B6660; embedded Track+0x50; snapshot allocation208 bytes

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| script_data | 0x30 | ScriptDataOwner | embedded8-byte optional-store owner; owns32-byte ScriptDataStore whennonNULL | captures/model-inventory-20261023/functions/0x1407a51c0.json; captures/revalidation-20261020/nested-bindings/static-v1/functions/getScriptData_body.json |
| gain_decibel | 0x38 | double | scalar | captures/revalidation-20261018/mixer-setters-v1/static-v1/gainBody.json |
| pan | 0x40 | double | scalar | captures/revalidation-20261018/mixer-setters-v1/static-v1/panBody.json |
| muted | 0x48 | uint8 boolean | scalar | captures/revalidation-20261018/mixer-setters-v1/static-v1/muteBody.json |
| solo | 0x49 | uint8 boolean | scalar | captures/revalidation-20261018/mixer-setters-v1/static-v1/soloBody.json |
| flag4A | 0x4a | uint8; ctor initializes1; copied with state | scalar; semantic meaning unresolved | captures/model-inventory-20261023/functions/0x140c0e8d0.json |
| preset | 0x50 | JuceString | owned reference-counted text; assignment retain/exchange/release | captures/model-inventory-20261023/functions/0x140c0be50.json |
| fx | 0x58 | FxParameters | embedded | captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_body.json |
| undo_snapshot | 0xc8 | TrackMixer* | owned208-byte snapshot; prepare replaces, commit clears/deletes | sdk/backend/live/sv_layout.h:1373 |

**生命周期：** {'construct': 'C0E8D0 constructs embedded Mixer; C0BE50 copies scalar/FX state; copy ctor C0E9E0 initializes208-byte layout with snapshotNULL then C0BE50 copies metadata/name/scalars/FX, never source snapshot', 'retain': 'raw embedded pointer borrowed from Track; wrapper weak target invalidated by base destruction', 'release': '76DC30 deletes+C8 snapshot, releases preset+50/metadata+30, ends in709990 weak-target invalidation', 'invalidation': 'Track deletion/replacement; snapshot lifetime ends on commit', 'evidence': ['captures/revalidation-20261018/object-creation-v1/constructors-static-v1/track_ctor.json', 'captures/model-inventory-20261023/functions/0x140c0e8d0.json', 'captures/model-inventory-20261023/functions/0x14076dc30.json', 'captures/model-inventory-20261023/functions/0x140c0be50.json', 'captures/revalidation-20261018/mixer-setters-v1/static-v1/gainBody.json', 'captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_body.json', 'captures/revalidation-20261023/model-reconstruction/project-v1/evidence.json', 'captures/model-inventory-20261023/functions/0x140c0e9e0.json', 'captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerPrepare.json', 'captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json']}

- Track：embedded subobject parent
- ScriptableNestedObject：tQm... base at+0; raw RTTI hierarchy
- FxParameters：embeds at+0x58
- MixerUndoAction：commit creates488-byte undo action
- ScriptDataOwner：embedded8B metadata owner at+0x30

**语义未定：**

- Native scalar flag+4A meaning.

## TrackNameColorUndoAction

native_class；96-byte combined Track name/color history action; vt14159DB58; ctor7740C0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x8 | NativeObjectPath | owned copied Track path | captures/revalidation-20261018/name-setters-v1/static-v2/trackActionCtor.json |
| first_perform | 0x40 | uint8 boolean | scalar; initial1 | captures/revalidation-20261018/name-setters-v1/static-v2/trackActionCtor.json |
| old_name | 0x48 | JuceString | owned reference-counted text | captures/revalidation-20261018/name-setters-v1/static-v2/trackActionCtor.json |
| new_name | 0x50 | JuceString | owned reference-counted text | captures/revalidation-20261018/name-setters-v1/static-v2/trackActionCtor.json |
| old_color | 0x58 | uint32 packed color | scalar | captures/revalidation-20261018/name-setters-v1/static-v2/trackActionCtor.json |
| new_color | 0x5c | uint32 packed color | scalar | captures/revalidation-20261018/name-setters-v1/static-v2/trackActionCtor.json |

**生命周期：** {'construct': 'C0D960/C0D860 allocate96 and7740C0 retains old/newstrings; constructor consumes its string argumentrefs', 'retain': 'Track virtualslot7 transfers to history when historyflag1, otherwise setterdeletes action; undoC14930 resolves typedTrack thenC0D860(oldcolor,history0) andC0D960(retainedoldname,history0); redoC14850 usesnewcolor/newname; firstperformD9A530 skips duplicate initial edit', 'release': '774190 releases newString+50 thenoldString+48, destroys both NativeObjectPath vectors+20/+8, optionally frees96-byte action', 'invalidation': 'history clear/branch replacement', 'evidence': ['captures/revalidation-20261018/name-setters-v1/static-v1/trackCore.json', 'captures/revalidation-20261018/name-setters-v1/static-v4/trackColorCore.json', 'captures/revalidation-20261018/name-setters-v1/static-v2/trackActionCtor.json', 'captures/model-inventory-20261023/functions/0x140774190.json', 'captures/model-inventory-20261023/functions/0x140c14930.json', 'captures/model-inventory-20261023/functions/0x140c14850.json']}

- Track：name setter captures same old/newcolor; color setter captures same old/newname
- NativeObjectPath：owned action target

## TrackOrderOperation

operation；24-byte notification descriptor; vtable0x14159CF70

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x0 | function table pointer | static borrowed | captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140befbd0.json |
| refs | 0x8 | atomic int32 | RefCountedNativeObject native ownercount; constructors initialize0 | captures/model-inventory-20261023/functions/0x140d99ce0.json |
| retained_link | 0x10 | RefCountedTargetLink* or NULL | owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link | captures/model-inventory-20261023/functions/0x140f501e0.json; captures/model-inventory-20261023/functions/0x1407a4240.json; captures/model-inventory-20261023/functions/0x140f50cb0.json |

**生命周期：** {'construct': 'native inline allocation/zero initialization by setter/commit', 'retain': 'D9B120 consumes; synchronous observerdispatch viaD99CE0', 'release': '70CC70 releases optional refcounted link+10 then optionally frees descriptor; dispatch consumes descriptor', 'invalidation': 'after observerdispatch', 'evidence': ['captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140befbd0.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d9b120.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140d99ce0.json', 'captures/model-inventory-20261023/functions/0x14070cc70.json', 'captures/model-inventory-20261023/functions/0x140f501e0.json', 'captures/model-inventory-20261023/functions/0x1407a4240.json', 'captures/model-inventory-20261023/functions/0x140f50cb0.json']}

- NativeObjectPath：D9B120 constructs receiverpath
- RefCountedNativeObject：reference-counted header prefix
- RefCountedTargetLink：optional owned recipient link+10
- AsyncModelNotification：asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly

## TrackReferenceArray

container；{'size_bytes': 16, 'element_stride_bytes': 8, 'applicability': 'owning raw-model pointer array; count/capacity are int32'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| data | 0x0 | pointer to NoteGroupReference* | owns backing and each attached raw model; holder transfer is synchronous and non-refcounted | captures/revalidation-20261018/navigation-v1/static-v2/refCount.json |
| capacity | 0x8 | int32 | scalar; insertion grows storage | captures/model-inventory-20261023/functions/0x140c08820.json |
| count | 0xc | int32 | scalar | captures/revalidation-20261018/navigation-v1/static-v2/refCount.json |

**生命周期：** {'construct': 'initialized empty by containing owner', 'retain': 'Insertion sets model.parent through virtualslot2 and consumes inputpointer holder; growth uses8-byte pointers, capacity rounded to multiple8 near1.5*newcount;7742F0 obtains sortedslot fromC08320 then grows/shifts/stores/count++; 774410 explicitslot grows/shifts ifslot<count, otherwise appends; C11F40 returns requestedslot+1 for explicit path', 'release': '774390 extracts indexed extra withoutdelete, compacts/count--/optionalshrink; C0D740 records optional snapshot, notifies with borrowed removedpointer then virtual-deletes(flags1); copyC08820 deletes oldextras and deep-clones536B newextras', 'invalidation': 'owner deletion or container reallocation', 'evidence': ['captures/revalidation-20261018/navigation-v1/static-v2/refCount.json']}


**范围与限制：**

- No universal allocationfailure/exception rollback or reentrancy guarantee inferred from selected complete normal paths.

## TrackReferenceUndoAction

native_class；616-byte reference insertion/removal action; vt14159DBD8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x8 | NativeObjectPath | owned copied Track path | captures/model-inventory-20261023/functions/0x140773e10.json |
| first_perform | 0x40 | uint8 boolean | scalar; initial1 | captures/model-inventory-20261023/functions/0x140773e10.json |
| index | 0x48 | int32; main0/extras1..N | scalar | captures/model-inventory-20261023/functions/0x140773e10.json |
| removal | 0x4c | uint8 boolean | scalar | captures/model-inventory-20261023/functions/0x140773e10.json |
| reference_copy | 0x50 | NoteGroupReference snapshot | embedded536-byte copy | captures/model-inventory-20261023/functions/0x140773e10.json |

**生命周期：** {'construct': '773E10(track,index,isRemoval)', 'retain': 'Track virtual slot7 transfers to history; shared undo76DBF0 calls insert(slot7) whenremoval1 else remove(slot8); redo76DC10 inverse; initial performD9A530 clearsfirstperform without mutating twice; insertC14E00 resolves typed Track/current Project, allocates536-byte Ref copy, restores ownUUID(action+90), finds targetUUID in library viaBF0760, binds throughC11830 thenC11F40(savedindex,history0). removeC14CE0 extracts extraRef(index-1), posts borrowed removed object synchronously, deletes removedRef', 'release': 'destroys embedded Ref+50 via76B3E0, destroys NativeObjectPath vectors+20/+8, optionally frees action', 'invalidation': 'history clear/branch replacement', 'evidence': ['captures/model-inventory-20261023/functions/0x140773e10.json', 'captures/model-inventory-20261023/functions/0x140c11f40.json', 'captures/model-inventory-20261023/functions/0x140773f20.json', 'captures/model-inventory-20261023/functions/0x14076dbf0.json', 'captures/model-inventory-20261023/functions/0x14076dc10.json', 'captures/model-inventory-20261023/functions/0x140c14e00.json', 'captures/model-inventory-20261023/functions/0x140c14ce0.json']}

- NativeObjectPath：constructed by D9A550
- NoteGroupReference：C0D4B0 copies then retained UUID replaces snapshot+64

## TrackUndoAction

native_class；1648-byte Track collection action; vt14159D0F8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| target_path | 0x8 | NativeObjectPath | owned copied Project path | captures/revalidation-20261018/track-retention-v1/action-static-v1/trackActionCtor.json |
| first_perform | 0x40 | uint8 boolean | scalar; initial1 | captures/revalidation-20261018/track-retention-v1/action-static-v1/trackActionCtor.json |
| index | 0x48 | int32 | scalar | captures/revalidation-20261018/track-retention-v1/action-static-v1/trackActionCtor.json |
| removal | 0x4c | uint8 boolean | scalar | captures/revalidation-20261018/track-retention-v1/action-static-v1/trackActionCtor.json |
| track_copy | 0x50 | Track | embedded1568-byte owned snapshot | captures/revalidation-20261018/track-retention-v1/action-static-v1/trackActionCtor.json |

**生命周期：** {'construct': '76DF60 ctor; allocation1648 inBEF3E0/BEFBD0', 'retain': 'UndoManager owns action through Project virtualslot7; shared firstperform/undo/redo dispatch', 'release': '76E000 destroys embedded Track+50 via76E060, frees both NativeObjectPath vectors+20/+8, optionally frees action', 'invalidation': 'history clear/branch replacement', 'evidence': ['captures/revalidation-20261018/track-retention-v1/action-static-v1/trackActionCtor.json', 'captures/revalidation-20261018/track-retention-v1/action-static-v1/trackActionReinsert.json', 'captures/revalidation-20261018/track-removal-v1/static-v1/actionRemove.json', 'captures/revalidation-20261018/track-removal-v1/static-v1/removeCore.json', 'captures/revalidation-20261020/layout-remainder/static-v1/functions/native_140befbd0.json', 'captures/model-inventory-20261023/functions/0x14076e000.json']}

- NativeObjectPath：constructed from Project throughD9A550
- Track：C12050 fresh snapshot thenC08820 copies graph

## UndoManager

native_class；{'storage_extent_bytes': 144, 'minimum_access_bytes': 138, 'applicability': 'Document embeds at+58 with nextPlayback+E8; no standalone sizeof assertion', 'vtable': '0x1415C74F8'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| broadcaster | 0x0 | NativeChangeBroadcaster | 80-byte base owns updater/listeners | captures/model-inventory-20261023/functions/0x140f4a8b0.json |
| transactions | 0x50 | JuceArrayHeader<UndoTransaction*> | owns transaction records | captures/model-inventory-20261023/functions/0x140f48f30.json |
| future_transactions | 0x60 | JuceArrayHeader<UndoTransaction*> | owns stashed future transaction records | captures/model-inventory-20261023/functions/0x140f4a810.json |
| new_transaction_name | 0x70 | JuceString | owned retained text copied into new transactions | captures/model-inventory-20261023/functions/0x140f48f30.json |
| total_units | 0x78 | int32 | constructor0; UndoManager perform accounting/trimming | captures/model-inventory-20261023/functions/0x140f4a8b0.json |
| max_units | 0x7c | int32 | constructor30000; UndoManager perform accounting/trimming | captures/model-inventory-20261023/functions/0x140f4a8b0.json |
| minimum_transactions | 0x80 | int32 | constructor30; UndoManager perform accounting/trimming | captures/model-inventory-20261023/functions/0x140f4a8b0.json |
| cursor | 0x84 | int32 | constructor0; UndoManager perform accounting/trimming | captures/model-inventory-20261023/functions/0x140f4a8b0.json |
| next_transaction | 0x88 | uint8 boolean | ctor1; success clears0, record boundary sets1 | captures/model-inventory-20261023/functions/0x140f48f30.json |
| inside_undo_redo | 0x89 | uint8 boolean | ctor0; perform whiletrue deletes passed action and returnsfalse | captures/model-inventory-20261023/functions/0x140f48f30.json |

**生命周期：** {'construct': 'F4A8B0 initializes broadcaster, emptycurrent/future collections, emptyname,unitlimits30000/mintransactions30,cursor0,flags1/0', 'retain': 'F48F30 consumes nonNULL action:perform first, coalesce/remove prior ifsupported, transfer to owned transaction; failed/reentrant perform deletes passedaction', 'release': 'F4A810 releases newname, destroysfuture/current transactions through80F6E0 andfreesbotharraybackings, destroys broadcasterlisteners/updater;80F6E0 removes and destroys each transaction;F468E0 first destroys previous stashed future, transfers transactions beyond cursor into future collection without destroying them, and subtracts their action units from current accounting', 'invalidation': 'document closure/history replacement', 'evidence': ['sdk/backend/live/sv_layout.h:1819', 'sdk/backend/live/sv_layout.h:1830']}

- UndoTransaction：owns array of transaction records
- Document：embedded owner
- NativeChangeBroadcaster：inherits80-byte base
- NativeUndoableActionInterface：consumes action; stores after successfulperform/coalescing

## UndoTransaction

native_class；32-byte record allocated by F48F30; stamp at+0x18

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| actions | 0x0 | JuceArrayHeader<NativeUndoableActionInterface*> | owns each polymorphic action and pointer backing | captures/model-inventory-20261023/functions/0x140f48f30.json |
| name | 0x10 | JuceString | retained transaction name from manager | captures/model-inventory-20261023/functions/0x140f48f30.json |
| stamp | 0x18 | int64 milliseconds timestamp token | Time conversion; not pointer/unique sequence guarantee | captures/model-inventory-20261023/functions/0x140f48f30.json |

**生命周期：** {'construct': 'F48F30 allocates32 bytes', 'retain': 'owned by UndoManager', 'release': '80F970 releases retained name,70FA00 removes actions from last to first and calls each virtual deleting destructor(flags1), frees pointer backing, then record', 'invalidation': 'history clear/branch replacement', 'evidence': ['sdk/backend/live/sv_layout.h:1830']}

- NativeUndoableActionInterface：owns action collection

## Var

native tagged value；{'size_bytes': 16}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| tag | 0x0 | VarOperations* | static image type operations | sdk/backend/live/sv_layout.h:3666; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectVarPrefix.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectReleaseSlot.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectReleaseDirect.json |
| value | 0x8 | union {int32,int64,double,bool,UTF8 char*,refcounted object*,NativeCallableHolder*,NativeBinaryBlock*} | owned or borrowed according to caller; no ownership bit in representation | sdk/backend/live/sv_layout.h:3666; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectVarPrefix.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectReleaseSlot.json; captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectReleaseDirect.json |

**生命周期：** {'construct': '16B value; only active payload width is meaningful. VOID/NULL producers may leave payload bytes unwritten; do not read or serialize them as an integer.', 'retain': 'tag+0x60(&destination.value,&source.value)', 'release': 'tag+0x58(&value); native operation does not zero the slot', 'invalidation': 'borrowed children die with owning outer container; synthetic model shells must never be retained/released', 'evidence': ['sdk/backend/live/sv_layout.h:3666', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectVarPrefix.json', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectReleaseSlot.json', 'captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/objectReleaseDirect.json']}

- JuceString：possible non-scalar payload
- DynamicObject：possible non-scalar payload
- VarArray：possible non-scalar payload
- NativeCallableHolder：possible non-scalar payload
- NativeBinaryBlock：possible non-scalar payload

## VarArray

native refcounted array value；{'size_bytes': 32}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vptr | 0x0 | vtable1415C6048 | static | sdk/backend/live/sv_layout.h:3685 |
| refs | 0x8 | atomic int32 | native owner count | sdk/backend/live/sv_layout.h:3685 |
| elements | 0x10 | JuceArrayHeader<Var> | owns Var elements | sdk/backend/live/sv_layout.h:3685 |

**生命周期：** {'construct': '32B allocation, native array append762180 copies each Var', 'retain': 'ARRAY native copy increments refs+8', 'release': 'final owner releases every child then allocation', 'invalidation': 'borrowed children require outer owner; growth also invalidates addresses', 'evidence': ['sdk/backend/live/sv_layout.h:3685']}

- Var：owned elements

## VarOperations

static native type operation table；{'size_bytes': 120, 'tag_flags': {'0': 'VOID1415C0CC0', '1': 'NULL sentinel1415C0ED0 used to erase script data', '2': 'INT32', '3': 'INT64', '4': 'BOOL', '5': 'DOUBLE', '6': 'STRING', '7': 'OBJECT or ARRAY', '8': 'ARRAY', '9': 'BINARY1415C0D40', '10': 'METHOD', '11': 'set for VOID/INT32/INT64/BOOL/DOUBLE/STRING; comparator-capability name not yet verified'}, 'clone_semantics': '7FD490 native value copy for scalar/METHOD tags;7FDFF0 recursively invokes child tag+50 into new array;7FDD60 clones RTTI-compatible DynamicObject through virtualslot1, elseVOID', 'semantic_unknowns': ['Flag11 exact semantic name/consumer outside the observed conversion and equality paths is not established.'], 'equality_evidence': ['captures/model-inventory-20261023/functions/0x1407fd4d0.json', 'captures/model-inventory-20261023/functions/0x1407fd5f0.json', 'captures/model-inventory-20261023/functions/0x1407fd730.json', 'captures/model-inventory-20261023/functions/0x1407fd860.json', 'captures/model-inventory-20261023/functions/0x1407fdb20.json'], 'scope': 'Operations table layout and native conversion/copy/clone/equality/cleanup are modeled. Slot70 is a native binary serialization hook; SV.print uses slot28 String conversion instead.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| type_metadata | 0x0 | tag flags[12] plus4B alignment | static | captures/model-inventory-20261023/046-var-tables.json |
| toInt | 0x10 | int32(value_slot*) | static code pointer | sdk/backend/live/sv_layout.h |
| toInt64 | 0x18 | int64(value_slot*) | static code pointer | sdk/backend/live/sv_layout.h |
| toDouble | 0x20 | double(value_slot*) | static code pointer | sdk/backend/live/sv_layout.h |
| toString | 0x28 | String*(owned_out*,value_slot*) | static code pointer | sdk/backend/live/sv_layout.h |
| toBool | 0x30 | bool(value_slot*) | static code pointer | sdk/backend/live/sv_layout.h |
| toObject | 0x38 | object*(value_slot*) | static code pointer | sdk/backend/live/sv_layout.h |
| toArray | 0x40 | borrowed array header*(value_slot*) | static code pointer | sdk/backend/live/sv_layout.h |
| toBinary | 0x48 | NativeBinaryBlock*(value_slot*); NULL for non-BINARY tags | static code pointer | sdk/backend/live/sv_layout.h |
| clone | 0x50 | Var*(owned_out*,const Var*); deep-container clone operation, distinct from copy | static code pointer | sdk/backend/live/sv_layout.h |
| cleanup | 0x58 | void(value_slot*) | static code pointer | sdk/backend/live/sv_layout.h |
| copy | 0x60 | void(dst_value*,src_value*) | static code pointer | sdk/backend/live/sv_layout.h |
| equals | 0x68 | bool(const own_value*,const other_value*,const VarOperations* other_tag); native tag-dependent coercion | static code pointer | sdk/backend/live/sv_layout.h |
| writeToStream | 0x70 | void(value_slot*,native output stream*) | static code pointer | sdk/backend/live/sv_layout.h |

**生命周期：** {'construct': 'fixed host image', 'retain': 'none', 'release': 'none', 'invalidation': 'host build changes invalidate addresses', 'evidence': ['sdk/backend/live/sv_layout.h']}


**语义未定：**

- Flag11 exact semantic name/consumer outside the observed conversion and equality paths is not established.

**范围与限制：**

- Operations table layout and native conversion/copy/clone/equality/cleanup are modeled. Slot70 is a native binary serialization hook; SV.print uses slot28 String conversion instead.

## VocalModeParameterBucket

native_hash_bucket_index；16B bucket entry; two pointers into map-owned circular list

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| first | 0x00 | VocalModeParameterNode*; sentinel when empty | borrowed_container_index | captures/model-inventory-20261023/functions/0x1407115b0.json |
| last | 0x08 | VocalModeParameterNode*; sentinel when empty | borrowed_container_index | captures/model-inventory-20261023/functions/0x1407115b0.json |

**生命周期：** {'construct': '7115B0 rounds requested bucket count to power2, fills2 pointers per bucket with sentinel through701DD0, then reconstructs first/last ranges while relinking existing nodes', 'retain': 'No independent retain', 'release': 'Whole-map701120 frees pointer vector; buckets do not delete indexed nodes', 'invalidation': 'Rehash replaces index allocation and changes node iteration order', 'evidence': ['captures/model-inventory-20261023/functions/0x1407115b0.json']}

- VocalModeParameterNode：indices borrow list-owned nodes; rebuilding relinks the same nodes without copying key/String owners

## VocalModeParameterInsertResult

native_stack_result_prefix；Atleast9B consumed result atloc763BE0 within saved7639B0 instruction span; decompiler omits this adjacent routine

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| node | 0x00 | VocalModeParameterNode* | borrowed_map_owned_node | captures/model-inventory-20261023/functions/0x1407639b0.json |
| inserted | 0x08 | uint8 boolean;0 existingkey,1 newnode | value | captures/model-inventory-20261023/functions/0x1407639b0.json |

**生命周期：** {'construct': '763BE0 receives caller-providedresultstorage; existingkey setsnode/false, insertion setsnewnode/true', 'retain': 'Result does not retain node or String', 'release': 'No resultowner release; stackstorage only', 'invalidation': 'Resultnode invalidated by maperase/destruction', 'evidence': ['captures/model-inventory-20261023/functions/0x1407639b0.json']}

- VocalModeParameterMap：result node remains owned by map; BAB510 writes triple into returned node

**范围与限制：**

- Unaccessed tailpadding/totalresultwidth; no16B size inferred solely from probable std::pair identity.

## VocalModeParameterMap

native_hash_container；775B40 constructs MSVC unordered-map-shaped layout:float max load,circular list,size,bucket vector,mask,bucket count; JUCE String -> three float32 values

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| max_load_factor | 0x00 | float32 initialized1.0 | value | captures/model-inventory-20261023/functions/0x140775b40.json |
| sentinel | 0x08 | 40-byte circular-list sentinel pointer | owned_allocation | captures/model-inventory-20261023/functions/0x140775b40.json |
| size | 0x10 | uint64 node count | value | captures/model-inventory-20261023/functions/0x14076fed0.json |
| buckets_begin | 0x18 | VocalModeParameterBucket*;16B entries | owned_bucket_vector | captures/model-inventory-20261023/functions/0x140775b40.json |
| buckets_end | 0x20 | VocalModeParameterNode** | allocation_end_pointer | captures/model-inventory-20261023/functions/0x140775b40.json |
| buckets_capacity_end | 0x28 | VocalModeParameterNode** | allocation_capacity_pointer | captures/model-inventory-20261023/functions/0x140775b40.json |
| mask | 0x30 | uint64 initialized7 | value | captures/model-inventory-20261023/functions/0x140775b40.json |
| bucket_count | 0x38 | uint64 initialized8 | value | captures/model-inventory-20261023/functions/0x140775b40.json |

**生命周期：** {'construct': '775B40 allocates40B sentinel,128B bucket vector and initializes empty8-bucket state; sentinel40Binitializesonlynext/previousselflinks; key/triplepayloadisunconstructedandnotreleasedasordinarynode', 'retain': '76FED0 independently allocates40B nodes or reuses existing nodes, atomically retains name String, copies12B triple; deletes surplus node/String owners; parentC18D60 rebuilds buckets via721820/7115B0; original763BE0 insertion and7115B0 rehash preserve independentnode/key ownership; clear70E6C0/70F830 releasesnodesbutpreservesindexallocation', 'release': '70A790 destroysbucketvector via701120(map18): normalfreeorlargealignedbackpointerfree,zerosbegin/end/cap;710A50(sentinel8) freeskey-owningnodes,then9E598C frees40Bsentinel.', 'invalidation': 'Map clear/replacement destroys nodes; owning acoustic destruction invalidates entire map', 'evidence': ['captures/model-inventory-20261023/functions/0x140775b40.json', 'captures/model-inventory-20261023/functions/0x140710a50.json', 'captures/model-inventory-20261023/functions/0x140701120.json']}

- VoiceParameters：embedded at acoustic70 (Ref130); native map includes list and hash-bucket index
- VocalModeParameterNode：owns40B nodes and40B sentinel; initial bucket vector128B has16 pointers all sentinel
- VocalModeParameterBucket：owns2-pointer index entries for each bucket; mask=bucket_count-1

## VocalModeParameterNode

native_sentinel_linked_container_node；40-byte circular doubly linked hash-map list node; key JUCE String+10 and12-byte float triple+18

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| next | 0x00 | VocalModeParameterNode* or sentinel | container_link | captures/model-inventory-20261023/functions/0x140bcbf20.json |
| name | 0x10 | JUCE String mode name | owned_string | captures/model-inventory-20261023/functions/0x140bcbf20.json |
| pitch | 0x18 | float32 | value | captures/model-inventory-20261023/functions/0x140bcbf20.json |
| timbre | 0x1C | float32 | value | captures/model-inventory-20261023/functions/0x140bcbf20.json |
| pronunciation | 0x20 | float32 | value | captures/model-inventory-20261023/functions/0x140bcbf20.json |
| previous | 0x08 | VocalModeParameterNode* or sentinel | container_link | captures/model-inventory-20261023/functions/0x14076fed0.json |

**生命周期：** {'construct': '76FED0 allocates40B per new node, retains source name String and copies12-byte triple; writes next/previous links; original insertion763BE0 allocates40B, retainskey10, initializes12Btriplezero beforelinking; BAB510 then assigns3 parsedfloat32 values', 'retain': 'Raw node borrowed while collection lives; projected native dictionary independently owns String/Var copies', 'release': '710A50 takes sentinel,breakslast.next toNULL,walksfirst->next,atomically releaseskeyString10 then9E598C-frees eachnode.76FED0 independently deletes surplusnodeswithsamekeyrelease. Acousticdtor separately frees sentinel.', 'invalidation': 'Acoustic destruction or collection replacement', 'evidence': ['captures/model-inventory-20261023/functions/0x140bcbf20.json', 'captures/model-inventory-20261023/functions/0x14076fed0.json', 'captures/model-inventory-20261023/functions/0x140710a50.json']}

- VoiceParameters：sentinel at acoustic+78; getter follows node.next until sentinel, dictionary uses mode String key and pitch/timbre/pronunciation DOUBLE values
- VocalModeParameterMap：owned circular-list node; sentinel and bucket index govern lifetime

## VoiceDatabaseCapability

native_shared_capability_consumed_prefix；Common152B initializedstate viaAA87F0; concretelegacy152B14158F420 orDNNI168B14158F210;24Bsharedcontrol14158F100 ownsrawpolymorphicpointer16

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x00 | nativecapabilityvirtualtable* | static_borrowed | captures/model-inventory-20261023/functions/0x140bab510.json |
| version | 0x28 | VoiceDatabaseVersionKey | inline_value | captures/model-inventory-20261023/functions/0x140aacb90.json |
| parent_group | 0x08 | VoiceDatabaseRegistryGroup*;AAF010 clearsbeforegroupdies | borrowed_parent | captures/model-inventory-20261023/functions/0x140aa87f0.json |
| path | 0x10 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140aa87f0.json |
| name | 0x18 | JuceString;copiedtogroupname10 | owned_string | captures/model-inventory-20261023/functions/0x140aaf620.json |
| vendor | 0x20 | JuceString;copiedtogroupvendor18 | owned_string | captures/model-inventory-20261023/functions/0x140aaf620.json |
| initialization_result | 0x34 | uint8;AAAE70 storesALfromvirtualslot17;initial0 | value | captures/model-inventory-20261023/functions/0x140aaae70.json |
| object38 | 0x38 | optionalnativepolymorphicobject*;constructorNULL | exclusive_virtual_owner | captures/model-inventory-20261023/functions/0x1407180e0.json |
| object40 | 0x40 | optionalnativepolymorphicobject*;constructorNULL | exclusive_virtual_owner | captures/model-inventory-20261023/functions/0x1407180e0.json |
| metadata | 0x48 | VoiceDatabaseCapabilityMetadata;80B | embedded_owned_metadata | captures/model-inventory-20261023/functions/0x140719db0.json |

**生命周期：** {'construct': 'AA8660 createsuniqueownedlegacy152B viaAA87F0/table14158F420 orDNNI168B via719E60/table14158F210. AAAE70 allocates24Bcontrol14158F100 strong/weak8/C=1,payload16=rawpointer,movesuniqueownerintoreturnpair. Commonconstructorretainsownedpath10,emptiesname18/vendor20,versionkey28 andmetadata48.', 'retain': 'NativeSharedPtrretainsresult; noindependentrawpointeeretain', 'release': 'Sharedstrongzero710B30 dereferencescontrol16 andcallsrawcapabilityvirtualslot0(flags1); legacy719BA0 andDNNI71B3C0 destroycommonmetadata48 via719DB0,basevia7180E0,thenfreeallocation. DNNI additionallyreleasesStringsA0/98 beforecommoncleanup. Controlslot1=70F180 frees24Bcontrolwhenweakzero.', 'invalidation': 'Laststrongowner', 'evidence': ['captures/model-inventory-20261023/functions/0x140aacb90.json']}

- VoiceDatabaseVersionKey：AACB90 comparesDWORD28,byte2C,DWORD30
- NativeSharedControlBlock：lookupresult pair retainsstrongowner; BAB510 releasesstrong8/weakC throughvirtualdispose/controlfree
- VoiceDatabaseCapabilityMetadata：embeddedat48; slot6 readsitsint32mode0

**范围与限制：**

- Opaqueexclusivepolymorphicpayloads38/40 areonlyvirtual-deletedinthesemethodpaths; internalDSPschemasunconsumed. Metadatapayloadsemanticsarenotinstallationoractivationpredicates.

## VoiceDatabaseCapabilityMetadata

native_owned_capability_metadata；80B embeddedatcapability48;AA87F0 initializesallownedfields;719DB0 destroys

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| mode | 0x00 | int32 initialized2;slot6 signedcompare<2 | value | captures/model-inventory-20261023/functions/0x140718410.json |
| text8 | 0x08 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140719db0.json |
| text10 | 0x10 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140719db0.json |
| strings18 | 0x18 | JUCEarray<JuceString>;16Bheader | owned_array_String_elements | captures/model-inventory-20261023/functions/0x140719db0.json |
| strings28 | 0x28 | JUCEarray<JuceString>;16Bheader | owned_array_String_elements | captures/model-inventory-20261023/functions/0x140719db0.json |
| records | 0x38 | JUCEarray<VoiceDatabaseCapabilityRow>;24Bstride | owned_array_elements | captures/model-inventory-20261023/functions/0x14071d7a0.json |
| flag48 | 0x48 | uint8 initialized0 | value | captures/model-inventory-20261023/functions/0x140aa87f0.json |

**生命周期：** {'construct': 'AA87F0 initializesmode2,2emptyStrings,3emptyarrayheaders,flag0;virtualmetadata-initializationmaypopulate', 'retain': 'Embeddedexclusivecontainers; noindependentretain', 'release': '719DB0 destroysrows38through71D7A0/freesbuffer,clearsStringarrays28/18through7063E0/freesbuffers,releasesStrings10/8', 'invalidation': 'Lastcapabilityowner', 'evidence': ['captures/model-inventory-20261023/functions/0x140719db0.json']}

- VoiceDatabaseCapabilityRow：owns24Brecordarray38

**语义未定：**

- MetadataString/flagsemanticnames andchoice-pool4Bvaluenumericinterpretation; externalmetadata-loaderinternalsunconsumedbytypedprofileprojection. Ownedfieldgraphisclosed.

## VoiceDatabaseCapabilityRow

native_owned_capability_metadata_row；24B row ownedbymetadata38;71D7A0 strides24B

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| name | 0x00 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x14071d7a0.json |
| choice_pool | 0x08 | JUCEarray<4Bselectionvalues>;data8/capacity10/count14;AABCF0 readsDWORDat4*index | owned_POD_buffer | captures/model-inventory-20261023/functions/0x140aabcf0.json |

**生命周期：** {'construct': 'AA79E0 virtualslot7 reads capabilityarray80/count8C,allocatesindependent24Browarray,retainsnameString0and70F110-copies4Bchoice_pool8foreachrow,thensortsreturnedrows; sourcecontainersremainindependent. AABCF0alsoinitializesanownedfallbackrowwithone4Bzerochoice.', 'retain': 'No rowsharedretain; Stringandbufferownedbyrow', 'release': '71D7A0 clearsnestedcount14,freesnestedbuffer8,releasesname0foreach24Brow;metadata719DB0 freesouterbuffer', 'invalidation': 'Capabilitymetadatadestruction', 'evidence': ['captures/model-inventory-20261023/functions/0x14071d7a0.json']}

- JuceString：rowString0 releasedthroughtextheaderrefcount

**语义未定：**

- Choice-pool4Bvaluenumericinterpretation/signedness; originalexternalmetadata-loadingfieldnames. Rowallocation/copy/String/buffer/stride/destructionareproved.

## VoiceDatabaseDescriptor

native_seven_String_descriptor；seven consecutive8-byte JUCE String slots; Ref-local at+0x80, resolver returns independent owned slots

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| name | 0x0 | JUCE String UTF-8 text pointer | independent_owned_string | sdk/backend/live/sv_voice.c:58; sdk/backend/live/sv_layout.h:1905; sdk/backend/live/sv_layout.h:1960 |
| language | 0x8 | JUCE String UTF-8 text pointer | independent_owned_string | sdk/backend/live/sv_voice.c:58; sdk/backend/live/sv_layout.h:1905; sdk/backend/live/sv_layout.h:1960 |
| phoneset | 0x10 | JUCE String UTF-8 text pointer | independent_owned_string | sdk/backend/live/sv_voice.c:58; sdk/backend/live/sv_layout.h:1905; sdk/backend/live/sv_layout.h:1960 |
| language_override | 0x18 | JUCE String UTF-8 text pointer | independent_owned_string | sdk/backend/live/sv_voice.c:58; sdk/backend/live/sv_layout.h:1905; sdk/backend/live/sv_layout.h:1960 |
| phoneset_override | 0x20 | JUCE String UTF-8 text pointer | independent_owned_string | sdk/backend/live/sv_voice.c:58; sdk/backend/live/sv_layout.h:1905; sdk/backend/live/sv_layout.h:1960 |
| backend | 0x28 | JUCE String UTF-8 text pointer | independent_owned_string | sdk/backend/live/sv_voice.c:58; sdk/backend/live/sv_layout.h:1905; sdk/backend/live/sv_layout.h:1960 |
| version | 0x30 | JUCE String UTF-8 text pointer | independent_owned_string | sdk/backend/live/sv_voice.c:58; sdk/backend/live/sv_layout.h:1905; sdk/backend/live/sv_layout.h:1960 |

**生命周期：** {'construct': 'Local constructor initializes empty strings with version -2; C13070 effective resolver returns7 fresh owned String references', 'retain': 'Each of7 owned String text buffers has atomic refcount at text-0x10; copy retains each independently', 'release': '709AF0 releases slots6..0 without nulling; all7 must be initialized/nonNULL. Ref setterC0F490 consumes seven caller-owned inputs even on equal/noop path', 'invalidation': 'Local slots overwritten/ref destroyed; independent resolved copies survive source overwrite until released', 'evidence': ['sdk/backend/live/sv_layout.h:1938']}

- NoteGroupReference：canonical local descriptor at+80; effective getter may inherit typed parent Track mainRef descriptor
- VoiceParameters：distinct adjacent acoustic model at Ref+C0; descriptor identity is not acoustic overrides

## VoiceDatabaseDnniCapability

native_concrete_capability；Exact168B allocationAA8660;primarytable0x14158F210

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| primary_dnni_path | 0x98 | JuceString;one/two*.dnniresultbranch | owned_string | captures/model-inventory-20261023/functions/0x140719e60.json |
| secondary_dnni_path | 0xA0 | JuceString;secondpathin2-resultbranch | owned_string | captures/model-inventory-20261023/functions/0x140719e60.json |

**生命周期：** {'construct': 'AA8660 selectsconcreteconstructorfromstaticfilesystembranch; no constructorcallperformed', 'retain': 'Ownedby24Bsharedcontrol14158F100 rawpointer16', 'release': 'Virtualdeletingdestructor0x14071b3c0.json disposesownedfieldsandfreesallocationwhenflags1', 'invalidation': 'Lastsharedstrongowner', 'evidence': ['captures/model-inventory-20261023/functions/0x14071b3c0.json']}

- VoiceDatabaseCapability：common152Bstateat0; no duplicatedbasefields

## VoiceDatabaseLegacyCapability

native_concrete_capability；Exact152B allocationAA8660;primarytable0x14158F420

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |

**生命周期：** {'construct': 'AA8660 selectsconcreteconstructorfromstaticfilesystembranch; no constructorcallperformed', 'retain': 'Ownedby24Bsharedcontrol14158F100 rawpointer16', 'release': 'Virtualdeletingdestructor0x140719ba0.json disposesownedfieldsandfreesallocationwhenflags1', 'invalidation': 'Lastsharedstrongowner', 'evidence': ['captures/model-inventory-20261023/functions/0x140719ba0.json']}

- VoiceDatabaseCapability：common152Bstateat0; no duplicatedbasefields

## VoiceDatabaseRegistryGroup

native_shared_version_group_consumed_prefix；Exact344B object atcontrol+10 in360B allocate_shared allocation; controltable14158F008; managerentries holdNativeSharedPtr

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| name | 0x10 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140ab0c50.json |
| preferred_version | 0x44 | VoiceDatabaseVersionKey | inline_value | captures/model-inventory-20261023/functions/0x140ab0c50.json |
| versions | 0x130 | MSVC vector<NativeSharedPtr<VoiceDatabaseCapability>>;begin130/end138/capacity140 | owned_vector_shared_elements | captures/model-inventory-20261023/functions/0x140aacb90.json |
| self | 0x00 | NativeWeakPtr<VoiceDatabaseRegistryGroup> | weak_control_owned | captures/model-inventory-20261023/functions/0x140aaf010.json |
| vendor | 0x18 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140aacdb0.json |
| folder_name | 0x20 | JuceString;pathlastcomponentinpathconstructor | owned_string | captures/model-inventory-20261023/functions/0x140aaf620.json |
| catalog_text | 0x28 | JuceString;source280BrecordString8 | owned_string | captures/model-inventory-20261023/functions/0x140aaf210.json |
| path | 0x30 | JuceString;ownedpathwhenpathconstructor,emptyforrecordfallback | owned_string | captures/model-inventory-20261023/functions/0x140aaf620.json |
| version38 | 0x38 | VoiceDatabaseVersionKey | inline_value | captures/model-inventory-20261023/functions/0x140aaf210.json |
| stable_version | 0x50 | VoiceDatabaseVersionKey;latestdot-release selectedbyrank | inline_value | captures/model-inventory-20261023/functions/0x140aaf620.json |
| genres | 0x60 | JUCEarray<JuceString>;16Bheader | owned_array_String_elements | captures/model-inventory-20261023/functions/0x140aacdb0.json |
| pitch_range | 0x70 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140aacdb0.json |
| profile_image_url | 0x78 | NativeUrl;80B | embedded_owned_metadata | captures/model-inventory-20261023/functions/0x140aacdb0.json |
| audio_sample_url | 0xC8 | NativeUrl;80B | embedded_owned_metadata | captures/model-inventory-20261023/functions/0x140aacdb0.json |
| languages | 0x118 | JUCEarray<JuceString>;16Bheader | owned_array_String_elements | captures/model-inventory-20261023/functions/0x140aacdb0.json |
| flag128 | 0x128 | uint8;recordfallback initializes1;missingpreferredversion sets1 | value | captures/model-inventory-20261023/functions/0x140aaf620.json |
| is_trialable | 0x129 | uint8boolean;metadataonly,notactivationverdict | value | captures/model-inventory-20261023/functions/0x140aacdb0.json |
| is_download_available | 0x12A | uint8boolean;metadataonly,notinstallationverdict | value | captures/model-inventory-20261023/functions/0x140aacdb0.json |
| extra | 0x148 | optionalpolymorphicobject*;initialNULL | exclusive_virtual_owner | captures/model-inventory-20261023/functions/0x140aaf010.json |
| flag150 | 0x150 | uint8 initialized0 | value | captures/model-inventory-20261023/functions/0x140aaf210.json |

**生命周期：** {'construct': 'AA6FE0 allocates360Bcontrol+object,setsstrong/weak8/C=1,table14158F008; constructorsAAF620(path,record)orAAF210(record)initialize344Bobjectatcontrol+10; selfweakpair0/8 isboundtocontrol; successfulpathbranchorrecordfallbackpublishesretainedpair into managerarray10.', 'retain': 'AB0C50 retains temporarygrouppair; releasesafterlookup; resultownsseparatecapabilitypair', 'release': 'Strongdisposer71D260 invokesAAF010(object=control+10): clearsborrowedparent8ineachretainedversion,virtual-deletesoptionalextra148,71BAF0releasesversionpairs/freesvector,clearsStringarray118,destroysmetadataC8/78through7038F0,releasesString70,clearsStringarray60,releasesStrings30/28/20/18/10,thenreleasesweakselfcontrol8. Controlslot1=70F180 frees360Ballocationwhenweakzero.', 'invalidation': 'Lastregistrygroupstrongowner', 'evidence': ['captures/model-inventory-20261023/functions/0x140ab0c50.json']}

- NativeSharedPtr：managerentrypairs retain grouppointee whilelockedlookupreadsname/key/vector; eachversionpair independentlyretainedforreturn
- VoiceDatabaseVersionKey：preferred12Bvalueat44; bothspecialselectorStrings-1/-2 use thissamekey
- VoiceDatabaseCapability：AACB90 searches16Bversionpairs bycapabilityversionkey28/2C/30
- NativeWeakPtr：selfpair0/8 retainsweakcontrol;AAF010 releasesweakonly
- NativeUrl：owns80Bmetadata78/C8
- VoiceDatabaseLegacyCapability：versionvectorcanholdlegacy152Binstances
- VoiceDatabaseDnniCapability：versionvectorcanholdDNNI168Binstances
- NativeProductRecord：source280Brecordinthepath/fallbackconstructors

**语义未定：**

- Flag128/150 product meanings remain unknown; optional148 pointee is an explicit virtual-delete-only boundary.

**范围与限制：**

- Optionalextra148 opaqueconcretepointeetypeonlyvirtual-deletedinthesepaths; flag128/150semanticnames; unconsumedpadding.344BString/weakself/URL/array/sharedversionownershipisclosed.

## VoiceDatabaseRegistryManager

native_lazy_singleton_registry；136B allocation7069B0/AB1360; global14191CC38; primarytable14158F3B0,listenerbase8 table14158F160

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| vtable | 0x00 | nativevirtualtable14158F3B0* | static_borrowed | captures/model-inventory-20261023/functions/0x140ab1360.json |
| listener_vtable | 0x08 | nativevirtualtable14158F160* | static_borrowed | captures/model-inventory-20261023/functions/0x140ab1360.json |
| entries | 0x10 | JUCE array<NativeSharedPtr<VoiceDatabaseRegistryGroup>>;16B elements | owned_array_shared_elements | captures/model-inventory-20261023/functions/0x140ab0c50.json |
| entry_capacity | 0x18 | int32 | value | captures/model-inventory-20261023/functions/0x140ab1360.json |
| entry_count | 0x1C | int32 | value | captures/model-inventory-20261023/functions/0x140ab0c50.json |
| entry_lock | 0x30 | nativecriticalsection; lockedthroughoutAB0C50 | embedded_OS_resource | captures/model-inventory-20261023/functions/0x140ab1360.json |
| metadata | 0x20 | JUCE array<VoiceDatabaseRegistryMetadataRow>;24B rows | owned_array_and_String_elements | captures/model-inventory-20261023/functions/0x140aa6fe0.json |
| metadata_capacity | 0x28 | int32 | value | captures/model-inventory-20261023/functions/0x140ab1360.json |
| metadata_count | 0x2C | int32 | value | captures/model-inventory-20261023/functions/0x140aa6fe0.json |
| signal | 0x60 | VoiceDatabaseRegistrySignal;40B | embedded_shared_owner | captures/model-inventory-20261023/functions/0x14071b880.json |

**生命周期：** {'construct': '7069B0 lazyconstructs136B onceundersingletonlock/recursionguard;AB1360 initializesarrays/lock,registerslistener8,thenAA6FE0populates; callingaccessorisnotread-only', 'retain': 'Singletonglobalrawowner; perentryNativeSharedPtr ownership', 'release': '71B670 clearsrelatedstaticowners,unregisterslistener8andconditionallyclearsglobal14191CC38;71B880destroys40Bsignal60;DeleteCriticalSection30;71D430destroys24Browsat20thenfreesbuffer;708130 releases16Bentrysharedpairsat10thenfreesbuffer;F50D50destroyscommonbase;flags&1 frees136Bmanager.', 'invalidation': 'Singletonteardown orregistryrefresh', 'evidence': ['captures/model-inventory-20261023/functions/0x1407069b0.json', 'captures/model-inventory-20261023/functions/0x140ab1360.json', 'captures/model-inventory-20261023/functions/0x140ab0c50.json', 'captures/model-inventory-20261023/functions/0x14071b670.json', 'captures/model-inventory-20261023/functions/0x14071b880.json', 'captures/model-inventory-20261023/functions/0x14071d430.json', 'captures/model-inventory-20261023/functions/0x140708130.json', 'captures/model-inventory-20261023/functions/0x140aa6fe0.json']}

- VoiceDatabaseRegistryGroup：owns16Bsharedpairarray10; name/versionlookup doesnotproveactivationorinstallation
- NativeSharedPtr：16Bentry/returnedcapability pair ownership
- VoiceDatabaseRegistryMetadataRow：owns24Browarray20
- VoiceDatabaseRegistrySignal：embedded40Bsignal60

**语义未定：**

- Metadata field meanings remain unknown; selected136B ownership and destruction are traced.

**范围与限制：**

- Unconsumedbase/listenerinternals; signalexternalobserverregistrationpointeesdocumentedseparately; metadatasemanticnames.136Bownedarrays/Strings/signal/criticalsectiondestructionistraced.

## VoiceDatabaseRegistryMetadataRow

native_owned_metadata_value；24B row inmanager20 JUCEarray; AA6FE0 copies2Stringsand2int32values

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| text0 | 0x00 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140aa6fe0.json |
| text8 | 0x08 | JuceString | owned_string | captures/model-inventory-20261023/functions/0x140aa6fe0.json |
| category | 0x10 | int32 observed0..4 | value | captures/model-inventory-20261023/functions/0x140aa6fe0.json |
| flag | 0x14 | int32 observed0/1 | value | captures/model-inventory-20261023/functions/0x140aa6fe0.json |

**生命周期：** {'construct': 'AA6FE0 obtains72BtemporaryrowscontainingtwoNativeStdStringvalues,convertsStringstotwoJuceStrings,andappends24Browinto manager20', 'retain': 'OwnedStringheaders copied/transferred,notborrowedtemporarytext', 'release': '71D430 walks24Brows,70A550 releasesbothStrings;managerdestructorfreestheouterbuffer', 'invalidation': 'Registryrefresh/managerdestruction', 'evidence': ['captures/model-inventory-20261023/functions/0x140aa6fe0.json']}

- JuceString：70A550 releasesString8then0; nootherownedrowpayload
- VoiceDatabaseRegistrySourceRow：owned72Btemporarysourceprojectedinto24Brow

**语义未定：**

- TwoString/category/flagsemanticnames; widthsandownershipareclosed.

## VoiceDatabaseRegistrySignal

native_shared_notification_prefix；40B manager60..87 state; initializedallzero byAB1360;71C4C0 dispatchesonlymode2

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| source | 0x00 | NativeSharedPtr<JUCEarray<borrowedobserver*>> | shared_control_owned | captures/model-inventory-20261023/functions/0x14071b880.json |
| active_iterations | 0x10 | NativeSharedPtr<MSVCvector<borrowediterationState*>> | shared_control_owned | captures/model-inventory-20261023/functions/0x14071c4c0.json |
| mode | 0x20 | int32;0 constructor,2 enablesdispatch/clear | value | captures/model-inventory-20261023/functions/0x14071c4c0.json |

**生命周期：** {'construct': 'AB1360 zeroinitializes40B; externalobserverregistrationproduceroutsidecurrentlookupbody', 'retain': '71C4C0 retainsbothpairswhilecallingborrowedobservervtable+8; iterationstateisborrowedstackrange registeredinvector', 'release': '71B880 mode2clearssourcepointerarray andwrites0toactiveiterationstate+4,thenreleasesbothNativeSharedPtrpairs', 'invalidation': 'Managerdestruction/notificationdispatch', 'evidence': ['captures/model-inventory-20261023/functions/0x14071b880.json']}

- NativeSharedPtr：sourceanditerationlist eachindependentstrongcontrolowners;dispatchretainsbothduringcallbacks,destructionreleasesboth
- NativeListenerListState：same40B two-owner-pair/mode state; selected cleanup71B880 and dispatch71C4C0 preserve borrowed observer/iteration pointers; concrete external observer classes are outside scope

**范围与限制：**

- Concreteexternalobserverregistrationproducer/controlpointees; lookup/constructorleavessignalemptyuntilotherhostcodeattachesobservers. No UIobserverclassesexpanded.

## VoiceDatabaseRegistrySourceRow

native_owned_metadata_source_value；72B temporaryvectorrowfrom009690; AA6FE0 consumesrow0/20Stringsand40/44int32

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| text0 | 0x00 | NativeStdString;32B | embedded_owned_string | captures/model-inventory-20261023/functions/0x140aa6fe0.json |
| text20 | 0x20 | NativeStdString;32B | embedded_owned_string | captures/model-inventory-20261023/functions/0x140aa6fe0.json |
| flag | 0x40 | int32 mapped0/1 | value | captures/model-inventory-20261023/functions/0x140aa6fe0.json |
| category | 0x44 | int32 mapped0..4 | value | captures/model-inventory-20261023/functions/0x140aa6fe0.json |

**生命周期：** {'construct': '009690 returnsindependentMSVCvector72Bsourcevalues; AA6FE0 iteratesfullrows', 'retain': 'MetadataappendcreatesnewJuceStringowners; nosourceStringaliasretained', 'release': 'AA6FE0 walksrows,7012E0(text20),7012E0(text0),thenfreesnormaloralignedouterbuffer', 'invalidation': 'Temporaryenumerationresultlifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140aa6fe0.json']}

- NativeStdString：AA6FE0 destroysbothStringsthrough7012E0foreach72Browbeforefreeingoutervector
- VoiceDatabaseRegistryMetadataRow：converts2StringstopersistedJuceStringrow; numericfieldsreorderedcategorythenflag

**语义未定：**

- String/category/flagsemanticnames andoriginalenumerationproducerbehavior.

## VoiceDatabaseVersionKey

native_version_lookup_value；12B key copied asQWORD0+DWORD8 byAB0C50; equalityconsumesDWORD0,byte4,DWORD8

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| major | 0x00 | int32 parsed decimal prefix | value | captures/model-inventory-20261023/functions/0x140717ec0.json |
| release | 0x04 | uint8 delimiter character a/b/dot; defaultsASCII dot | value | captures/model-inventory-20261023/functions/0x140717ec0.json |
| minor | 0x08 | int32 parsed suffix or0 when no delimiter | value | captures/model-inventory-20261023/functions/0x140717ec0.json |

**生命周期：** {'construct': '717EC0 consumesownedString,parsesdecimalprefix/firsta,b,dot/suffix into12B callerstorage; AB0C50 also copiespreferredkeyfromgroup44', 'retain': 'Copiedvalue only', 'release': 'Inlinevalue, noownerrelease', 'invalidation': 'Stack orcontainingregistrymodel lifetime', 'evidence': ['captures/model-inventory-20261023/functions/0x140717ec0.json']}


**语义未定：**

- Decimal parser conversion edge behavior beyond the12B key layout remains unverified; bytes5..7 are unaccessed padding.

**范围与限制：**

- Bytes5..7padding unconsumed; parser decimal conversion edge semantics beyond keylayout.

## VoiceParameters

embedded_native_structure_and_dictionary_projection；Polymorphic acoustic model subobject at Reference+0xC0; primary table0x14158F188; ctor0x140C18EE0

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| loudness | 0x30 | float32 | value | sdk/backend/live/sv_layout.h:966 |
| tension | 0x34 | float32 | value | sdk/backend/live/sv_layout.h:967 |
| breathiness | 0x38 | float32 | value | sdk/backend/live/sv_layout.h:968 |
| gender | 0x3C | float32 | value | sdk/backend/live/sv_layout.h:969 |
| tone_shift | 0x40 | float32 | value | sdk/backend/live/sv_layout.h:970 |
| consonant_strength | 0x4C | float32 | value | sdk/backend/live/sv_layout.h:971 |
| vocal_mode_inherited | 0x60 | uint8 | value | sdk/backend/live/sv_layout.h:985 |
| vocal_mode_preset | 0x68 | JUCE String UTF-8 text pointer | owned_string | sdk/backend/live/sv_layout.h:986 |
| vocal_mode_parameters | 0x70 | VocalModeParameterMap | embedded_owned_hash_container | sdk/backend/live/sv_layout.h:954; captures/model-inventory-20261023/functions/0x140c18ee0.json |
| singers | 0xB0 | int32 | value | sdk/backend/live/sv_layout.h:972 |
| spacing | 0xCC | float32 | value | sdk/backend/live/sv_layout.h:973 |
| index_provider | 0x28 | polymorphic parent/provider pointer (bound to owning Ref) | borrowed | captures/model-inventory-20261023/functions/0x140c0d4b0.json |
| transpose_cents | 0x44 | float32 | value | captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json; captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json |
| transpose_semitones | 0x48 | float32 | value | captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json; captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json |
| consonant_duration | 0x50 | float32 | value | captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json; captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json |
| render_mode | 0x54 | int32 enum: 0 omitted; 1 modePreferSpeed; 2 modePreferQuality | value | captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json; captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json |
| relaxed_pronunciation | 0x58 | int32enum;0 false,1 true,2 null/default; nativeStringcodec literal false/true/null | value | captures/model-inventory-20261023/functions/0x140c4c040.json; captures/model-inventory-20261023/functions/0x140c51e30.json |
| european_pronunciation | 0x5C | int32enum;0 false,1 true,2 null/default; nativeStringcodec literal false/true/null | value | captures/model-inventory-20261023/functions/0x140c4c040.json; captures/model-inventory-20261023/functions/0x140c51e30.json |
| choir_part_name | 0xB8 | JUCE String UTF-8 text pointer | owned_string | captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json; captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json |
| choir_seating_seed | 0xC0 | uint32; reader uses native Var int64 conversion then truncates to32 bits | value | captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json; captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json |
| choir_seating_full_size | 0xC4 | int32 | value | captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json; captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json |
| choir_seating_center_index | 0xC8 | int32 | value | captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json; captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json |

**生命周期：** {'construct': 'Ctor 0x140C18EE0; default six qNaN floats, inherited=1, empty preset, singers=1, spacing=0.7', 'retain': 'C18D60 copies scalar storage bits, retains preset68/other StringB8, independently copies node collection via76FED0 and transfers staged nodes via721820/7115B0; raw acoustic subobject has no separate wrapper retain', 'release': 'Deleting718FC0 calls70A790: releasesStringB8, destroys map buckets at88 via701120,list nodes atsentinel78 via710A50, frees sentinel, releasespreset68, destroys NestedObject base709990; flags&1 then rawfree. Embedded Ref destructor calls70A790 directly without freeing acoustic subobject.', 'invalidation': 'Reference destruction/tree or String replacement', 'evidence': ['sdk/backend/live/sv_layout.h:974', 'captures/model-inventory-20261023/functions/0x140c18d60.json', 'captures/model-inventory-20261023/functions/0x140718fc0.json', 'captures/model-inventory-20261023/functions/0x14070a790.json']}

- NoteGroupReference：embedded local override data; NaN float omits dictionary key; getter does not expose inherited/preset
- NestedObject：polymorphic native acoustic subobject with vptr0/provider28; host binds parent using vtable slot2 at adjusted Ref+C0
- VocalModeParameterNode：owns sentinel-linked mode nodes with mode String and three float32 dimensions
- VocalModeParameterMap：embedded native map at70; node pointer at78 is map sentinel, not a tree root

## WindowsCriticalSection

Windows x64 RTL_CRITICAL_SECTION platform ABI；{'size_bytes': 40, 'scope': 'Exact OS40B type, separate from the48B storage reservation of some JUCE parents. Header declaration plus prior native ABI test and current complete receiver-adjustment instructions establish this layout.'}

| 字段 | 偏移 | 类型 | 所有权 | 证据 |
| --- | --- | --- | --- | --- |
| debug_info | 0x0 | RTL_CRITICAL_SECTION_DEBUG* | managed by OS synchronization implementation | captures/model-inventory-20261023/independent-print-lock-review.json |
| lock_count | 0x8 | int32 LONG | OS-managed atomic state | captures/model-inventory-20261023/independent-print-lock-review.json |
| recursion_count | 0xc | int32 LONG | OS-managed recursive lock count | captures/model-inventory-20261023/independent-print-lock-review.json |
| owning_thread | 0x10 | Windows HANDLE | OS-managed ownership identifier | captures/model-inventory-20261023/independent-print-lock-review.json |
| lock_semaphore | 0x18 | Windows HANDLE | OS-managed wait resource | captures/model-inventory-20261023/independent-print-lock-review.json |
| spin_count | 0x20 | uint64 ULONG_PTR | OS-managed spin configuration | captures/model-inventory-20261023/independent-print-lock-review.json |

**生命周期：** {'construct': 'native OS initialization on40B aligned storage; descriptor allocatorA3F148 requests spin4000', 'retain': 'inline parent storage; no copying or manual field mutation is valid', 'release': 'matching platform critical-section deletion by owning parent', 'invalidation': 'parent teardown after synchronization users finish; OS resource internals are outside the native model ABI', 'evidence': ['captures/model-inventory-20261023/functions/0x140a3f148.json', 'captures/revalidation-20261018/inline-signatures-v1/import-abi-v3/report.json']}


**范围与限制：**

- Exact OS40B type, separate from the48B storage reservation of some JUCE parents. Header declaration plus prior native ABI test and current complete receiver-adjustment instructions establish this layout.

## 完整性缺口

缺失的方法：[]

缺失的模型关联：[]

缺失的证据文件：[]
