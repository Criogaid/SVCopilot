# Note resize 输入读取复核

本里程碑仅完成 resize 依赖的真实网格、两项 Editor 设置和 snap 读取。`BFA2C0` resize 及相邻音符修改仍为静态确认，未执行。适用 Synthesizer V Studio 2 Pro 2.2.1 build 131585。

证据目录：`captures/revalidation-20261018/note-selection-resize-v1/`。

## 真实网格类型与失败归因

`static-v1` 捕获 13 个完整函数、两个原始 24B 设置描述符及其窄字符串；`static-replay-v2` 85 项检查通过。正常 UI edge 路径使用 prepare flag0；另一条 UI 分支使用 flag1，后者会先清 canonical duration 再复制 originals，不能将其理解为普通 resize 的通用准备标志。resize 的有效输入为 `(NoteSelection*, uint8 left, int32 pixels, TimeGrid*, actual Ref* fifth)`，返回值忽略；像素差除以网格 double scale 后截断为 int64。上述 UI 路径均未调用。

`read-live-v1` 和 `v2` 在类型准入时返回 NotReady，DLL 均正常终态并卸载，没有调用 snap 或 resize。v2 增加逐项诊断，定位到 editor+B8 的实际 vptr 为 `1415A23C0`，不符合原探针误用的基类表 `14158DD58`。这是诊断工具假设错误，不能归类为宿主 ABI 调用失败；原始失败证据保留。

`grid-static-v1` 另外捕获实际 editor owner 和派生网格构造函数、14 个 RTTI/表数据范围；独立 `grid-static-replay-v1` 48 项检查确认：editor 实际构造并持有派生对象，RTTI 包含偏移零的非虚基类，字段 scale48、division5C、snap61 与读取函数一致。正常 UI 临时副本使用基类表，实际 editor 持有派生类表，两者不能混用身份检查。所有提取均通过 IDA MCP 并逐字节匹配原始 unpacked image；没有运行构造函数或制造替代网格。

## 实机读取范围

`helper-read-v4` 使用冻结的 native DLL/driver；`read-live-v3` 四次 native load/run/unload、23 次 RPC、405 项控制器检查通过。`read-replay-v1` 对原请求/响应进行独立的 213 项复算：

- 实际 editor 网格 scale 为 `1.3307823129251702e-7`，division8，snap1；native automatic division 返回8，minimum 为44,100,000 blick。
- 42 次原生 snap 输入由样例指定音符 onset/end 与实际网格构建，结果与独立 divmod 整数算法完全一致。包括6个负输入、18次左边最短时值调整、15次右边调整，24个结果与输入不同。
- 已初始化的 preferences singleton slot 与 getter 返回指针相同；只查询原始 `Editor/overlaplessPlacementMode` 和 `Editor/overlaplessResizingMode` 描述符，AL 均为1。没有读取完整配置树或修改设置。设置含义仍需后续真实 placement/resize 行为印证，默认值1本身不构成运行时证明。
- 四次完整 C 模型快照分别与原样例文件投影一致，完整 model/current/history 保持，history0/0、stamp clean；session inactive、commits62 全程不变。没有调用 project open 或任何模型修改方法。

未覆盖 disabled/FF01/其它 division/奇数 quantum/其它 zoom 模式，未覆盖 resize 的 duration 差异、左右相邻裁剪、undo/redo、完整 UI controller、逐次释放或重绘/audio。这里的读取通过不等于 resize 已通过。

## 留存与接续

新定义和有效签名均集中在 `sv_layout.h`，相邻注释明确静态、实机范围及被否定的类型假设。15 条 IDA 注释追加后保存、读回，保存 IDB SHA256 为 `3d3756dd9937b65ab7fedf759eca8fe50032ee909fb300ba7924cce6587e101a`。

13 个产品消费者使用旧/新 layout 的完整优化汇编一致；本批完整 native regressions、guard self-test 和 guard 通过。没有重建或部署产品。新增 helper 只用于诊断，不扩大公共 SDK 合同。

最终只读核对 `host-after-read-v1.json`：PID64984 / FILETIME134368819959163195，session inactive/commits62，无残留 probe，10秒存活，源样例、字节一致副本及全部产品输出哈希保持。owner 为 `factory-arity-v1/deployment-v1/report.json`，最新 reference 为本批 `read-live-v3/report.json`。词法 inventory 为17源/520定义/181VA/71指针命中，owner外数字地址与字节不符均0；这些计数不表示全 ABI 已验证。

下一里程碑：在上述读取准入基础上，使用真实 Ref/网格、flag0 验证左右 resize、临时时值读取、commit、相邻音符及 undo/redo，结束后恢复样例。完整 ABI goal 保持 active。
