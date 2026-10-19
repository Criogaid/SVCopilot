# 签名修正前的产品源码基线

该里程碑收录此前多轮 ABI 复核所依赖的 SDK/live、共享合同、mock、构建及离线回归前置实现。它将积累的产品改动保存为一个可重建的版本，后续 7 处调用签名修正单独提交。ABI 的静态、限定实机、未验证状态仍以定义旁注为准；收录进基线不表示全部 ABI 或 CRUD 已通过。

来源为 `inline-signatures-v1/build-v2` 冻结源码，其中 `sv_layout.h`、`sv_live.c`、`sv_thunk.c`、`sv_rpc_legacy.c` 恢复到 `fx-setters-v1/contract-gap-checkpoint-v1` 的已留存版本；锁函数替身恢复到先前快照。隔离重建没有修改当前工作区、宿主或暂存区。

`inline-signatures-v1/baseline-prepare-v1/report.json` 通过 385 项检查：10 个 SDK 对象与原先部署归档逐字节相同；完整 adapter 仅排除 COFF 时间戳、export 时间戳和 PE checksum 后逐字节相同。旧 adapter SHA256 为 `7f26a025631d3ce902b36ffd0103444b79068c00d6f70c69c9d68f7c2df070ad`，旧 SDK 归档 SHA256 为 `8269690a744935bb093eac9601c5ce0e83d893ea511038622faaa656a186b217`。这证明前置源码与既有产物的来源关系。

已有 `fx-setters-v1/contract-gap-replay-v1/report.json` 记录完整 native regressions 和 public/core guard 终态通过。该证据属于签名修改前的基线，不适用于新单参数 unwrap 的机器码。新候选已有完整 SDK/adapter 构建、三轮文件/官方/C 读取和实际 C Note 工厂回归，另作签名里程碑记录。

维护中的闭包目录与三个 JSON 输入一并收录：相对旧 HEAD 只补充 `MainEditorView.setCurrentGroup`、`MainEditorView.setCurrentTrack`、`TrackMixer.getFxParams`；原有条目保持，不推广尚未准入的 FX writer 候选。生成内容须与输入精确一致。

不纳入本基线的遗留改动包括 README、skills、旧报告归档、fixture 删除、废弃 version.def 及未参与本批构建的旧 live runner 配置。后续继续按证据审查和分里程碑提交。
