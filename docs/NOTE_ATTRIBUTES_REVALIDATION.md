# Note 属性 ABI 复核

适用 Synthesizer V Studio 2 Pro 2.2.1 / build131585。证据根目录 `captures/revalidation-20261018/note-attributes-v1/`。已完成 setter 静态确认及固定输入的限定实机准入；尚未实机调用 setter，不表示公共 C 属性写入已受支持。

已有 `structured-reads-v1` / `structured-boundary-v1` 独立记录覆盖451份正常态属性字典及12个非零属性音符组合。本次检查了现有源码、台账和原始 getter 指令，沿用这些已验证范围；临时态、完整默认值和所有权仍按原限制记录。没有重新运行使用 Frida 的旧流程。

`registrations-v1` 通过维护提取器与 IDA MCP 重新捕获 Note 注册，得到25项。只对本次两个方法作结论：getAttributes table `0x14159B770` / slot2 `0x140B8A910` / BODY `0x140BBE350` / arity0；setAttributes table `0x14159A2F0` / slot2 `0x140B8B0A0` / BODY `0x140BBA3B0` / arity1。两者 closure 均将自身加8后调用 BODY；BODY 接收 `(env-cell, Var*out, CallContext*)` 并返回 out。维护目录原已有这两项且与新证据一致，本次不改目录。

`static-v2` 经IDA捕获6个完整函数及12处数据前缀，与权威映像原字节一致。`static-replay-v2` 的 **106项检查**独立解码绑定、字段、转换、原始常量和事务调用点。v1是较小的提取/检查范围，原件保留；v2增加正确ARRAY tag及NaN、+1/-1常量，并加强各字段guard与常量加载对应检查。没有把较小检查改写为失败或把新增检查称为实机覆盖。

| 输入字段 | Note 字段 | BODY 中的转换 |
| --- | --- | --- |
| rTone、rIntonation、dF0VbrMod、expValueX、expValueY、cTimeDispersion、cPhraseTailDispersion、cPitchDispersion | +80、84、88、8C、90、94、98、9C | tag slot+20转数值，紧接float32转换和存储；两者间无BODY边界处理 |
| muted、evenSyllableDuration | +B1、+B0 | tag slot+30，存低字节 |
| languageOverride、phonesetOverride | +B8、+C0 | tag slot+28转owned String，交换字段指针并释放旧引用 |
| phonemes | array +A0/capacity+A8/count+AC | array metadata+8检查和slot+40取得16B Var序列；清count，按元素DynamicObject重建20B条目 |

字段缺省时跳过对应更新。属性存在性检查的tag metadata byte +0A为0，不能解释为“只允许数值／字符串”：STRING、OBJECT、NUMBER、DOUBLE、BOOL、VOID的捕获前缀均为0。具体转换接受类型、错误和NaN语义尚需专项验证，不照搬旧反编译类型。

phoneme条目最初四个float位模式为NaN/NaN/NaN/0；leftOffset直接转换为float32，position/activity对有限值使用0..1范围，strength使用-1..1范围，追加的第五个int32写0。没有将该int32擅自命名为文件alt字段。缺phonemes保留原数组；有array输入才清count并遍历，非DynamicObject元素跳过。异名、空数组、非法元素、NaN及越界效果尚未实机测试。

attached路径先经Note虚函数取得实际parent并转换为Group，group+2C0非零时在写字段前走错误路径；正常分支调用C109B0 prepare，再更新字段、BEA700通知、C104F0(index,-1,1) commit。无Group的路径跳过group undo。BEA700构建宿主操作描述符并尾调D9B120；它区别于数值setter路径的BEAB20。调用点和构造代码不证明通知完成或undo实际效果，更不能把BODY当作 `void(Note*, CAttrs*)` 调用。

已在layout的setAttributes定义旁补限定旁注。两条IDA repeatable函数注释追加保留旧文，保存及2/2读回见 `ida-static-v1`；IDB SHA256 `700e7f54df95c7c9c1aff19d82aeac5bd5ab3165acaa605fb4d6fa37c26bd20a`。只读host审计仍为自有PID66412/FILETIME134368673029754368、inactive/commits5、无probe、源/副本/DLL哈希保持、另存活10秒。本轮未构建产品、部署、重启、加载工程、修改模型、调用setter或注入probe。

复算（新输出目录）：

```powershell
python -X utf8 tools/verify_note_attributes_static.py --out captures/revalidation-20261018/note-attributes-v1/static-replay-new
```

上述静态里程碑后，按下列固定输入准入里程碑推进；完整读取／临时态／CRUD目标继续。

## 固定属性输入实机准入

`input-static-v2` 经 IDA MCP 捕获6个完整函数和8处数据前缀。`input-static-replay-v1` 独立64检查确认官方构造器的32B数组对象 vtable `0x1415C6048`、refs+8、Array头+10，以及 ARRAY tag slot+40。该槽以 value-slot 指针为 RCX，通过 RTTI `0x1418C5708` → `0x1418C2258` 转换其 pointee，成功返回 object+10。普通 DynamicObject vtable 不能替代此类型。容量/数量为 int32，元素为16B Var。借用栈数组不能传入 native owning copy/cleanup。

同批确认 DOUBLE slot+20 为 `double(const uintptr_t*)`；BOOL slot+30 为低字节到 EAX；STRING slot+28 为 `(out String slot, input value slot) -> out`，复制 text 指针并保留引用（空 singleton 除外）。这些签名和新运行时常量集中在 layout，已有 ABI 旁补限定实机状态及范围。

`attribute_input_tree.h` 只构造固定的3个字典、2个 phoneme 元素和两份独立 owned String。full/unicode/sparse/empty-array/empty-object 五种模式在独立进程中通过48个 acquisition 失败点的逆序清理；这只是工具自身生命周期测试。`input-native-build-v1` 冻结编译源、编译命令、工具链和 helper 哈希，未改变产品 DLL/SDK。

`input-admission-live-v1` 在精确自有 PID66412／FILETIME134368673029754368 完成7次 LoadLibrary/run/FreeLibrary 终态步骤，覆盖5种模式及前后基线。GUI 内实际 RTTI 和 tag 转换接受9个 typed 字典、3个数组（2/2/0元素）、33次数值、4次 bool、4次 String copy，其中包含中文与补充平面 Unicode。借用输入在转换前后逐字节保持，自有 Identifier/String 引用及额外 String copy 均执行释放，随后 poison 调用方输入。模型、history/current 和 session 全程保持；未调用属性 setter、开启 session、重载工程或修改模型。

独立 `input-admission-replay-v3` 的311检查从请求/响应原件、原始头字节、浮点位模式、官方构造器的 RIP vtable target、固定预期和输入哈希复核结果。v1错误的预期字典 vtable 触发失败；v2修正后308检查通过；v3再从已捕获构造指令推导预期，311检查通过。原件全部保留。更早 input-static-v1 中三个标签误配到相邻转换函数，v2在运行准入前已按真实 tag slot 修正；v1不作为准入依据。其它工具异常见 `input-tool-failures.md`。

四条 IDA 函数注释追加保留旧注、MCP保存并4/4读回，`ida-input-v1/checkpoint.json` 的 IDB SHA256 为 `6acb242b8d0c4302c97136f206e03ce1a83eeeff89d7be982fe124f0581e5049`。`host-after-input-v1.json` 确认同一进程、inactive/commits5、无残留 probe、源/副本/DLL哈希保持及额外10秒存活。离线回归终态及原始输出见 `input-checks-v1/report.json`；最终冻结以 `input-checkpoint-v1/report.json` 为准。

此批不证明任意 schema、数组 native retain/copy/escape、每次原子引用计数或宿主分配失败，更不证明 setter、通知、dirty 或 undo。下一项在上述准入基础上调用官方 setter，核验稀疏／完整／空输入、属性读回、转换/拒绝语义、session通知及undo/redo并恢复样例副本。

独立复算（新输出目录）：

```powershell
python -X utf8 tools/verify_attribute_input_static.py --out captures/revalidation-20261018/note-attributes-v1/input-static-replay-new
python -X utf8 tools/verify_attribute_input_admission.py --live captures/revalidation-20261018/note-attributes-v1/input-admission-live-v1/report.json --out captures/revalidation-20261018/note-attributes-v1/input-admission-replay-new
```
