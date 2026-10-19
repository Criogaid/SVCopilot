# Note prepare flag1 与零时值 originals 复核

本批接续 `82119e8`，适用 Synthesizer V Studio 2 Pro 2.2.1 build 131585。证据目录为 `captures/revalidation-20261018/note-prepare-clear-v1/`。本批扩展私有宿主 prepare／resize 的输入范围，完整 ABI 复核目标仍在进行。

## 静态准入

通过 IDA MCP 新捕获 prepare `140BFAE90`、真实 UI caller `140D08860`、resize controller `140BF7150` 的完整函数。`static-replay-v1` 20 项检查通过，保留前一里程碑的 64 个实机加载字节核对范围。

非零 DL 分支先通过真实 Group 建立 undo 快照，再把 canonical Note duration 清零；零分支只建立快照。两者随后才清理、预留并重建 originals 数组，复制步长 312 字节。因此 flag1 下 originals 保存的是清零后的 resize 基线，undo clone 和 saved time 保存的是原始文件值。

真实 UI caller 静态使用 editor+100 的 NoteSelection、flag1、右侧 resize controller 和 editor+B8 的实际 grid。本批没有调用这一 UI event；左右核心 ABI 的测试不能证明完整的新建音符 UI 流程。

## 读取准入及实机矩阵

使用根目录原样例的字节一致副本：track6/ref1 的12Note组，偏移0；track8/ref2 的13Note共享组，偏移22,546,009,892，另有 track8/ref1 偏移0的别名。源文件、引用偏移、grid、settings 均未修改，没有添加 fixture。

新诊断 helper 只增加可选 `prepareFlag`（默认0，仅接受0／1）及实际调用标记，保留真实选择、grid、Ref、GUI 派发、所有权和事务路径。`helper-v1` 冻结18份依赖，构建及实机使用通过。admissionOnly 在 prepare 前退出。

| 证据 | native终态／RPC／控制器检查 | 独立复算检查 | 范围 |
| --- | --- | --- | --- |
| admission-live-v1／admission-replay-v1 | 4／21／444 | 640 | 两组只读选择／别名准入，resize0 |
| first-live-v1／first-replay-v1 | 4／25／601 | 1797 | 首个零偏移单选右侧案例，两次resize |
| live-v1／replay-v1 | 18／109／2018 | 15424 | 八个独立场景，16次resize |

八场景包括零／非零引用下的单选右侧、双选右侧、右邻接裁剪及核心左侧组合，使用真实 division8／snap1。每场景两次像素差，随后 commit／undo／redo／undo，并通过已验证原生 GUI 方法重载样例副本。first 与完整矩阵重复的场景没有另算为第九个独立场景。

独立预期由源工程、清零语义与此前通过的整数吸附 oracle 构成；undo 可见值仍由原始文件独立定义，不能从已清零的 originals 推导。

- 完整矩阵64阶段、2774方法调用、800Note记录；2400个官方 getter 标量与2400个实际导出C标量匹配。共享引用另有1216条Note记录／3648个C标量，验证真实 Group／Note 身份及可见值。
- 10条 prepared canonical duration 为0；70条 originals 记录保留零时值。38条 active typed clone／saved time 仍是文件中的正时值。8条 onset、38条 duration 的 canonical／getter 差异符合快照可见性。
- 右侧 resize 从零时值基线计算，左侧保留清零后的原始终点（即 onset），不保留清零前文件终点。18个时间值区分真实非零 Ref 与强制 offset0 的结果。
- 8次 commit／16次 undo／8次 redo，每场景一事务，所选与相邻音符一并恢复。8次原生重载后完整已采集 model／current／history 和文件投影恢复，history0/0 clean。

originals 缓存的零时值只跟踪到 commit／undo／redo／restored 阶段，即工程重载之前；未追踪同一缓存跨重载的寿命。这些缓存不能作为 pending 状态或 getter 快照的替代。

## 保存与验证边界

layout 定义旁已更新核验注释，没有新增运行时地址、偏移或签名。11条 IDA 函数注释保留既有内容；v1 有一处缓存范围措辞过宽，v2 仅修正本批新增后缀，保留 v1 原始记录。最终保存并逐条读回，IDB SHA256：`da346c6d64b369530781cb348ce40cf08ab50b61d18d15b461c90b6efb032a3e`。

`inventory-v2` 为17源／523定义／182VA／71函数指针词法命中，owner外数字地址0、原始字节不符0；只形成审查清单。v1保留为注释修订前的清单。

`product-v1/compare` 54项检查通过：13个产品消费者源码字节、layout代码tokens、前次完整汇编／native regression／guard证据及产品输出哈希保持，沿用前次产品验证结果。本批实际重新编译并实机测试的是诊断 helper，没有产品重建部署或新跑完整产品回归。

`host-after-v1.json` 确认 PID64984／FILETIME134368819959163195，session inactive，commits121→123→126→150，与已恢复干净的模型 history 区别记录；无残留 probe，10秒存活，源工程／副本／adapter 哈希保持。owner 为 `factory-arity-v1/deployment-v1/report.json`，最新 reference 为本批 `live-v1/report.json`。

诊断读取若在 flag1 清零后、首次 resize 前失败，helper 会通过原生右侧零像素 resize 完成最小值处理，再 commit／undo；这是失败恢复分支，所有通过场景 `normalizedCleanup=false`，本批未触发或核验该分支。没有新增原始字段写入。

本批未证明公共 setter 接受零时值，也未验证完整 UI 新建流程、其它 grid／settings、任意偏移极值、逐次 free／observer／重绘／audio。下一项继续剩余输入分支与 ABI 读取缺口。
