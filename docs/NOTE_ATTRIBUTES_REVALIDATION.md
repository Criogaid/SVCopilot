# Note 属性 ABI 复核

当前适用性（2026-10-19）：`attributes-current/consumers-complete`核对已编译字典/owned结果消费者、完整thunk代码及所用布局/签名/closure指针；变化只有等价fixed0/1 arity检查与intern可见性。`note-attributes-v1/current-{read,basic,clear,coercions,bounds}-replay-20261019`从原始请求/输出复算正常读取、full/sparse、非空清空、转换、有限边界及history/恢复；当前strict helper构建通过。pending/detached原件也复算，但其C factory/共享scalar owner仍保留原采集范围，不凭这份字典核对升级整条旧C调用链。无新宿主操作，不表示已有public typed属性C API或generic nested JSON输入合同；ABI/IDA核对见PROGRESS。

适用 Synthesizer V Studio 2 Pro 2.2.1 / build131585。证据根目录 `captures/revalidation-20261018/note-attributes-v1/`。已完成 setter 静态确认、固定输入准入、所选 attached Note 的写入／历史回放、非空 phoneme 清空及固定有限越界值／quiet NaN。仍无公共 typed C 属性接口，未覆盖项见最后一节。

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

## 官方属性 setter 与历史回放

在 `fe0b159` 准入提交基础上，增加 GUI-only 的72B `SvHostNoteAttributes` 和20B `SvHostNotePhoneme` 诊断读取类型，集中在 layout。没有增加原始写字段路径。`write-native-build-v2` 构建的独立诊断只通过维护目录的 Note.setAttributes 官方闭包调用 setter、按已有 SDK session/newUndoRecord/finish 协议完成会话，自有输入引用在调用后释放并 poison。产品 DLL、SDK archive 未重建部署。

所选目标由样例文件推导为 track0/ref1 的第一个 Note，组UUID `56a3c470-ed6b-4797-aa5c-ae21aa352877`。`write-reads-live-v2` 的两个原生只读步骤和一次官方 getAttributes，与文件建立独立基线；`write-reads-replay-v1` 的93检查独立重放原始字段、float32/NaN位、布尔/String/phoneme投影和所有捕获模型/历史。getter显式输出两布尔值（包括false），数值NaN override省略。

`write-live-v2` 在相同精确自有 PID66412／FILETIME134368673029754368 上完成16个 load/run/unload终态步骤：5次 setter、9次实际C undo/redo和前后基线。五次输入为 sparse、full、empty-object、already-empty-array、explicit sparse。三个有变化输入逐一验证 undo→redo→undo，原生字段和15次官方 getter均对应预期，相关 captured Note language和其它捕获工程字段一致。full包含8float、2bool、2String及2个phoneme条目，释放自身输入后读回仍正确。隐式session结束、显式session保留至外层finish、commit计数和dirty stamp与历史对应。

空对象和向已空数组再次写空都返回VOID且无变化，不新增undo action，也不将它们强行配上一次undo。这修正了首次工具对“prepare/commit调用点意味着必然新增undo”的错误预期。`write-live-v1` 原始失败保留：此前sparse/full和各自undo/redo/undo均已通过，遇empty-object不新增历史后停止并native reopen。恢复工具又错误比较了重载后的Group裸地址；`write-failure-replay-v1`42检查确认业务字段、原生属性和干净历史已恢复，原始失败报告没有改写。新工具只在跨重载业务比较中排除明确记录的Group/typed地址，仍比较scale type/root及全部其它捕获字段。详见 `write-tool-failures.md`。

`write-replay-v1` 的866检查独立复核原始请求/响应、宿主映像字节、固定预期、setter结果、历史游标、dirty、session、15个official结果和最终native reopen。样例源/副本保持字节一致，最终完整捕获模型与属性恢复且history count/cursor为0。`host-after-write-v1` 另确认inactive/commits23、无probe、DLL哈希保持及额外10秒存活。两条IDA函数注释追加保留旧注，MCP保存并2/2读回，`ida-write-v1/checkpoint.json` IDB SHA256 `2f473810d1d5959febb43ea94cdc9b48480a42c458812ae1fa04192426f191f3`。

离线回归、旧notes feature构建与边界guard日志见 `write-checks-v1/report.json`；最终冻结以 `write-checkpoint-v1/report.json` 为准。

此批的empty-array起点已经为空，不能证明清除非空数组；下项必须专门覆盖非空→空及其undo/redo。有限越界phoneme clamp、顶层数值无BODY bounds、无效tag/转换/NaN、detached／真实pending／临时态、每个observer回调和音频仍未实机覆盖。当前记录只证明session完成、捕获业务字段、dirty/history及限定官方行为；不声称完整属性/所有ABI/CRUD完成。

```powershell
python -X utf8 tools/verify_attribute_write_reads.py --live captures/revalidation-20261018/note-attributes-v1/write-reads-live-v2/report.json --out captures/revalidation-20261018/note-attributes-v1/write-reads-replay-new
python -X utf8 tools/verify_note_attributes_write.py --live captures/revalidation-20261018/note-attributes-v1/write-live-v2/report.json --out captures/revalidation-20261018/note-attributes-v1/write-replay-new
```

## 非空 phoneme 清空与缺省字段

`clear-live-v1` 沿用 `write-native-build-v2` 的同一冻结 helper，不增加原生入口或模型字段写入。先通过 full 官方 setter 建立两个已知20B phoneme条目；随后空对象保留全部属性和完整历史；显式 `phonemes:[]` 将2条清为0，且其它8float/2bool/2String和所有捕获业务字段保持。清空的undo恢复2条，redo清为0，再undo恢复2条，最后撤销seed回到样例基线。最终native reopen恢复干净历史，源/副本哈希不变。

本批9个load/run/unload终态步骤、3次setter、4次实际C history、8次official getter，`clear-replay-v1` 独立525检查核对原始映像字节、全部请求/响应、真实2→0前提、所有状态转换及session/dirty/history。原setter回放器新增clear分支后，也对4993702原始记录另行离线回放867检查通过（新增1个matrix识别检查）；未重复旧实机矩阵。controller和verifier仅扩展测试时序；运行时C源码与冻结helper有效token保持，沿用上一批完整native regressions/旧notes构建/边界guard证据。

layout setter定义旁已追加限定实机结论。两条IDA函数注释追加保存并读回，见 `ida-clear-v1/checkpoint.json`。`host-after-clear-v1` 确认精确自有PID66412/FILETIME134368673029754368、inactive/commits30、无probe、源/副本/DLL哈希保持及10秒存活。最终冻结依 `clear-checkpoint-v1/report.json`，本批没有失败或未知终态操作。

此前“已空→空不代表非空清空”的缺口已由本批覆盖。有限越界/NaN/无效tag转换、detached/真实pending/临时态、每个observer回调及音频仍待核验。下一项先从原始指令确认边界和NaN预期，再扩展固定数值输入，独立准入后调用官方setter。

```powershell
python -X utf8 tools/verify_note_attributes_write.py --live captures/revalidation-20261018/note-attributes-v1/clear-live-v1/report.json --out captures/revalidation-20261018/note-attributes-v1/clear-replay-new
```

## 固定有限越界值与 quiet NaN

`bounds-static-v1` 经IDA重新捕获setter、属性构造器的完整原始字节、3段纯算术片段和3组原始常量。`bounds-static-replay-v1`50检查复核COMISS/JBE/MINSS分支、两侧寄存器及原字节；独立进程执行3段真实17/17/19B片段（测试末尾加RET，未调用任何宿主函数），30例覆盖负值、负零、端点、越界、canonical quiet NaN和正负infinity。自身进程暂时mask invalid并恢复原MXCSR；这些不等于宿主的infinity/negative-zero写入覆盖。

新增固定 `finite-bounds`、`quiet-nan` 输入沿用同一13键/3字典/2phoneme schema。7种输入、94 acquisition失败点离线清理通过。`bounds-native-build-v1`只读准入helper在GUI上记录MXCSR，固定canonical positive double qNaN为 `0x7ff8000000000000`；诊断不改变宿主浮点模式，invalid mask未开启时拒绝该模式。4个native终态步骤的输入准入经 `bounds-admission-replay-v1`248检查，覆盖6typed字典/32double/4bool/4String/2array，模型/history/session保持。qNaN转换以uint64位记录，避免诊断JSON本身携带非有限数。

随后 `bounds-native-build-v2` 增加官方owned属性结果的限定递归位记录器；输入builder、准入逻辑和thunk源码与准入build逐文件同哈希，不重复执行相同输入准入。新记录器在调用方输入引用释放/poison后调用官方 getAttributes，保留double位模式、数组/字典类型和字段名，最后释放真正owned结果。它不改变产品JSON合同，也不释放借用输入数组。

`bounds-live-v1`8个load/run/unload终态步骤、2setter/4实际C history/7次桥接getter另加2次native getter位记录，`bounds-replay-v1`独立507检查通过。finite输入的顶层八个值 `[-2.25,2.5,-3.75,3.5,-4.25,4.5,-5.75,5.5]`原样存储；leftOffset为±2.5原样存储；position/activity的-2/+2变0/1，strength的-2/+2变-1/1。再用canonical quiet NaN从上述显式值重置8个override及两条phoneme的4个float，原生均为 `0x7fc00000`。undo/redo恢复有限值／NaN状态，撤销finite回文件基线，最终native reopen恢复干净历史。

原生getter与桥接结果严格区分：构造器省略top8 NaN override和phoneme前三个NaN字段，但始终输出strength DOUBLE。两份native结果确认NaN strength为 `0x7ff8000000000000`；现有 `bridge_write_json` 使用标准JSON选项，无法编码它，故qNaN setter后和redo后两次getAttributes均返回 `-32603 / result encoding failed`。这是明确记录的线编码限制，没有改成NaN省略、null、0或伪造getter通过。其它5次桥接读取正常并匹配预期。原始错误响应、原生类型/位模式和所有权清理状态一起保留。

新版verifier对原始输入准入/basic setter/clear三份历史原件分别离线回放311/868/526检查通过。5条IDA注释（2函数/3算术地址）保存5/5读回，`ida-bounds-v1/checkpoint.json` IDB SHA `23b82b4bec11b297f7e8883ec98f2a1a2ed73a6900b74ee56b491836acc02a2c`。layout getter/setter旁已补限定实机事实和wire限制。`host-after-bounds-v1`确认同一精确自有PID66412/FILETIME134368673029754368、inactive/commits35、无probe、源/副本/DLL哈希保持及10秒存活。离线/旧notes构建/guard依bounds-checks-v1实际终态，最终冻结依bounds-checkpoint-v1。

本批无未知native终态，无产品构建部署。未覆盖signaling NaN、其它payload/符号、宿主infinity/negative-zero/溢出/舍入或subnormal、任意invalid tag/转换、detached/真实pending/临时态、逐observer回调及音频。两次预期编码错误不计为native ABI或setter失败。下一项复核固定错误/类型输入的宿主拒绝与转换路径，并持续推进其它ABI和临时状态；完整目标未完成。

```powershell
python -X utf8 tools/verify_attribute_bounds_static.py --out captures/revalidation-20261018/note-attributes-v1/bounds-static-replay-new
python -X utf8 tools/verify_attribute_input_admission.py --live captures/revalidation-20261018/note-attributes-v1/bounds-admission-live-v1/report.json --out captures/revalidation-20261018/note-attributes-v1/bounds-admission-replay-new
python -X utf8 tools/verify_note_attributes_write.py --live captures/revalidation-20261018/note-attributes-v1/bounds-live-v1/report.json --out captures/revalidation-20261018/note-attributes-v1/bounds-replay-new
```

## 参数个数与根输入类型拒绝

`rejections-static-v1` 经 IDA MCP 捕获 setter、Lua InvocationError 槽及三层报错函数的完整字节。`rejections-static-replay-v2` 30检查确认 arity0/2 与非 DynamicObject 根输入在 parent prepare 之前进入错误分支。Lua 环境表 `1415974A0` 的 slot7 为 `140B84D30`，与五槽 observer 表 `14159C420` 区分。该槽构造错误对象，最终经 `E56A80 → E4DC80 → E4D820(status2)` 报错。`rejections-static-v3/rejections-static-replay-v4` 从原始 RIP、ThrowInfo、catchable type 数组和 `.PEAUlua_longjmp@@` 类型描述符字节扩展复算，共39检查；没有用 IDA 类型名称代替证据。因此使用官方 Lua `pcall` 捕获真实错误，不从 MinGW 直接调用无效输入的 closure。

`rejections-native-build-v1` 冻结专用 helper，沿用已独立验证的两参数 `sv_session_eval` → source slot9，在 GUI 上执行固定脚本。先单独验证 pcall、io.open 和目标 UUID，再测试 arity0、arity2、nil、false、true、42、String 七种输入。脚本只向本批新 captures 文件记录错误字段的 UTF-8 字节，不修改工程文件。错误均为 `InvocationError`、`methodName=setAttributes`；中文文案为“预期 1 个参数，实际得到 0 个。”“预期 1 个参数，实际得到 2 个。”和“无效的输入类型。”。捕获七次后脚本继续，source 返回 SV_OK，随后正常 finish。

`rejections-live-v2` 在精确自有 PID66412／FILETIME134368673029754368 上完成4个 load/run/unload 终态步骤：baseline、capability、reject 和 final-restored；独立 `rejections-replay-v1` 281检查。每批执行前后全部捕获快照完全一致，包括原生属性、模型、当前轨道及 history/dirty；没有新增 undo action。最终 verified native open 重载样例副本，确认干净历史和基线属性。这里只有整批前后快照，不能称为逐条错误后的独立模型快照。

首轮 `rejections-live-v1` 三个原生步骤完成，七个错误均已捕获，控制器随后因仅接受英文文案停止；原报告保持 failed/restored=false。`rejections-failure-replay-v1` 独立46检查确认实际中文错误、继续标记、不变快照和无未知终态。修正限定文案预期后才运行 v2。静态复算首版误把 slot load+register call 当成单条间接 call；扩展类型证据首版少捕获字符串终止符；失败分别留在 static-replay-v1、static-v2/static-replay-v3，后续版本修正通过。

新版 common verifier 对旧 basic/clear/bounds 原件分别离线回放868/526/507检查通过，没有重复旧实机写矩阵。layout setter 和 source/error 边界已加旁注；两条 IDA 函数注释保存2/2读回，`ida-rejections-v1/checkpoint.json` IDB SHA256 为 `594452d64b24990ec8906d51943432bb1ae2b400c5a50dc6493e1e330e2921ac`。`host-after-rejections-v1` 确认同一宿主、inactive/commits40、无 probe、源/副本/DLL哈希保持及10秒存活。native regressions、旧 notes feature 构建和 guard 终态见 `rejections-checks-v1/report.json`；最终冻结见 `rejections-checkpoint-v1/report.json`。没有产品构建、部署或重启。

未覆盖 malformed native tag/pointee、invalid self、字段转换、真实 pending、detached/临时态、逐 observer 回调或音频。尤其 ARRAY tag 配错误 pointee 不属于安全的类型测试：静态 setter 清 count 后会直接解引用 slot40 返回值，无 NULL 检查；本批未执行。没有新增公共 typed attributes API。下一项固定字段转换准入、官方 setter/undo/恢复，以及其余 ABI 缺口；完整目标保持 active。

```powershell
python -X utf8 tools/verify_attribute_rejections_static.py --out captures/revalidation-20261018/note-attributes-v1/rejections-static-replay-new
python -X utf8 tools/verify_note_attributes_write.py --live captures/revalidation-20261018/note-attributes-v1/rejections-live-v2/report.json --out captures/revalidation-20261018/note-attributes-v1/rejections-replay-new
python -X utf8 tools/verify_attribute_rejection_failure.py --out captures/revalidation-20261018/note-attributes-v1/rejections-failure-replay-new
```

## 固定字段类型转换与 phoneme 元素过滤

`coercions-static-v2` 经 IDA MCP 捕获14个完整函数和8处 tag/常量数据，`coercions-static-replay-v3`75检查确认 NUMBER/BOOL/STRING/VOID 转换槽、有效签名、String分配/空singleton以及非数组跳过和非对象元素过滤分支。NUMBER→double读取signed int32，BOOL→double为0/1，STRING→double通过本地text指针cell解析，VOID→double为0。NUMBER→bool测试int32非零；固定String `yes` 转true。NUMBER→String经格式化、span构造及 `9E5C38→9E5710` 分配；VOID→String为空singleton。首版复算器误把分配trampoline当直接入口，失败保留在static-replay-v1，捕获原始jmp后才通过；不是宿主ABI失败。

固定输入增加 `typed-coercions`、`nonarray-phonemes`、`mixed-phonemes`、`filtered-phonemes` 四种模式，最多5个独立owned String，保持13键/3字典/2元素上限。`coercions-native-build-v1` 冻结helper和全部构建依赖，独立进程11模式/124 acquisition失败清理通过。`coercions-admission-live-v1`6个终态步骤，`coercions-admission-replay-v1`独立376检查，验证7typed字典、17次数值/3bool/2String转换和3array，借用输入及捕获模型/history/session保持。真实String转换结果的临时owner分别释放；数组只借用，从不native owning cleanup。

`coercions-live-v1` 在精确自有PID66412/FILETIME134368673029754368上完成17个load/run/unload终态步骤，5setter、10实际C history、16official getter，`coercions-replay-v1`独立958检查。typed输入将top8写为 `[-7,1,-.625,0,9,0,2.75,.5]`，String yes→muted1，NUMBER0→even0，NUMBER42→language `"42"`，VOID→空phoneset。两个phoneme转换后为 `[-2,1,.25,0]` 和 `[.375,1,0,-1]`，仍执行既有有限clamp。释放输入refs并poison后，String和数值持续正确，undo/redo/undo恢复相应状态。

随后full官方setter seed两条已知phoneme。非array BOOL `phonemes` 保留2条及完整历史；mixed数组的NUMBER元素跳过，唯一object只设strength=NUMBER2，最终一条20B记录为 `[NaN,NaN,NaN,1,word4=0]`，official getter输出 `{strength:1}`。filtered数组的NUMBER42和VOID两元素均跳过，将2条清为0。mixed和filtered均undo/redo/undo，最后seed undo回样例基线，native reopen恢复clean history。除预期language和属性外，所有捕获业务字段保持；源/副本字节保持一致。

新common verifier对旧basic/clear/bounds/rejections原件分别离线868/526/507/281检查通过，没有重复旧实机矩阵。layout转换签名与setter定义旁已补范围注释。10条IDA函数注释保存10/10读回，`ida-coercions-v1/checkpoint.json` IDB SHA256为 `d828d48c2c4c0f8148c3cb9101e9ee281687cff696113db911d83835f09a7e7b`。`host-after-coercions-v1`确认同一精确宿主、inactive/commits51、无probe、源/副本/DLL保持及10秒存活。native regressions、旧notes构建、guard终态见 `coercions-checks-v1/report.json`；最终冻结见 `coercions-checkpoint-v1/report.json`。没有产品构建、部署或重启，无未知native终态。

此批只覆盖上述固定文字/数值和两个元素的schema，不证明任意String语法、locale/overflow、非规范BOOL、malformed native tag/pointee、per-atomic refcount/free、detached/真实pending/临时态、逐observer回调或音频。没有新增公共typed属性API。下一项复核合法factory拥有的detached Note属性路径，再继续parent/pending、临时读取及其余ABI/完整CRUD；完整goal active。

```powershell
python -X utf8 tools/verify_attribute_coercions_static.py --out captures/revalidation-20261018/note-attributes-v1/coercions-static-replay-new
python -X utf8 tools/verify_attribute_coercion_admission.py --live captures/revalidation-20261018/note-attributes-v1/coercions-admission-live-v1/report.json --out captures/revalidation-20261018/note-attributes-v1/coercions-admission-replay-new
python -X utf8 tools/verify_note_attributes_write.py --live captures/revalidation-20261018/note-attributes-v1/coercions-live-v1/report.json --out captures/revalidation-20261018/note-attributes-v1/coercions-replay-new
```

## SDK-owned detached Note、附着与 redo

`detached-static-v1` 经IDA MCP捕获12个完整函数和3处vtable/singleton数据；`detached-static-replay-v1`54检查从原始字节确认构造默认值、getAttributes直接读取Note+80、parent slot3/provider+28、缺parent跳过prepare和commit、仍执行notify，以及missing-root通知释放分支。Note ctor初始化pitch60、detune/onset/duration0、8个canonical qNaN、even1/muted0、空String和phoneme数组。`D9A550` 在NULL provider时将路径结果word+30置0100，`D9B120`据missing-root字节经descriptor slot0/flags1释放通知对象，跳过工程派发；此处是静态分支和间接实机结果，不是entry/free/observer跟踪。

诊断通过实际 `sv_note_create` 取得SDK owner持有的Note，只在GUI和有效owner范围内读/写；从不直接调用ctor、raw写模型或猜测释放入口。`session_end`负责释放未转交owner并清env；成功C add按已有SDK协议转交给Group。`probe_attribute_state.h`将原读取器提取为explicit-note内部函数，旧选中Note路径复用它。新诊断每个default/configured/attached记录均包含8个C scalar/text/detached读数、provider、72B raw attrs、owned official getter bits和当时的history/dirty。

`detached-native-build-v3`是本批实际使用的冻结helper，11模式/124 acquisition失败清理通过。独立先读：`detached-reads-live-v2`3个load/run/unload终态步骤，`detached-reads-replay-v3`228检查确认一次factory默认值与原始构造指令、C读数和official getter一致，未调用属性setter或add。全部sample track/ref/Note基本字段另与源副本JSON逐项比较；读完SDK end确认envNULL、inactive，模型及记录的history/dirty保持。

随后 `detached-live-v1` 在精确自有PID66412/FILETIME134368673029754368执行10个终态步骤：discard、attach两次factory各配置5个C scalar/text setter和一次full属性setter；一次C add；C undo/redo/undo和各次重新解析Group后的inspect；最终native clean reopen。`detached-replay-v2`679独立检查，计数2factory/2属性setter/6native official getter/1add/3history。配置为pitch64/onset0/duration705600000/lyrics `detached-ABI`/phonemes `a`，属性沿用已准入full模式。两次detached属性setter均VOID；输入Identifier/String refs释放并poison后，8float/2bool/2String/2phoneme仍正确，provider0和C detached=true保持，记录的project/history/dirty不变。discard通过SDK end结束owner范围，未读取失效指针。

附着目标是源样例中track0/ref0的空main group。C add后provider非零、detached=false，仅增加1个真实undo action。undo移除，redo后按Group index0重新解析Note，原生属性和official getter仍与配置一致，再undo移除；没有跨undo复用原始Note裸指针。最终native reopen恢复样例字段、原选中Note属性和clean history，源/副本保持字节一致。这证明固定值的转交/历史保留，不证明逐次allocator/free/refcount或任意copy拓扑。

本批保留工具失败：build-v2因 `-Werror=misleading-indentation` 停止，误提前启动的reads-live-v1在helper门禁失败，0native步骤/无pending；v1 build为未使用的早期helper。reads-replay-v1错误要求sessionActive也逐字一致，实证end之后的快照调用冷 `sv_get_current_project` 会重建SDK session；verifier只从业务相等比较排除此明确字段，另验证end清env和控制器随后finish。该冷root行为也与 `sv_access.c` 的root_read实现相符。detached-replay-v1错误要求SDK commits只增1；实际代码每次newUndoRecord也增加历史bookkeeping计数，故5个scalar边界+finish=6，附加add为7；这不是6/7个真实undo action。修正复算器后离线重放同一实机原件通过，没有重跑已完成的写矩阵。

layout的setter、provider、属性块和ctor定义旁已补限定结论。7条IDA注释追加保存7/7读回，`ida-detached-v1/checkpoint.json` IDB SHA256为 `b8ba4c666c7650618b05d454f6d5b0a23bc1dceb9d2f8a8abcf7008b086b0ee3`。`host-after-detached-v1`确认同一精确宿主、inactive/commits75、无probe、源/副本/DLL保持及10秒存活。离线native regressions、旧notes feature构建和guard终态见 `detached-checks-v1/report.json`，最终冻结依 `detached-checkpoint-v1/report.json`。没有产品构建、部署或重启，无未知native终态。

仍未覆盖真实pending/临时编辑态、任意malformed pointer/tag、逐observer回调、音频或公共typed属性C API。下一项调查由合法宿主入口产生的pending/临时状态，先确认读取语义和进入/退出协议，再做setter拒绝核验；其它ABI及完整CRUD目标保持active。

```powershell
python -X utf8 tools/verify_detached_attributes_static.py --out captures/revalidation-20261018/note-attributes-v1/detached-static-replay-new
python -X utf8 tools/verify_detached_attributes_live.py --live captures/revalidation-20261018/note-attributes-v1/detached-reads-live-v2/report.json --out captures/revalidation-20261018/note-attributes-v1/detached-reads-replay-new
python -X utf8 tools/verify_detached_attributes_live.py --live captures/revalidation-20261018/note-attributes-v1/detached-live-v1/report.json --out captures/revalidation-20261018/note-attributes-v1/detached-replay-new
```

## 真实 pending 事务内读取与属性拒绝

`pending-static-v1` 由 IDA MCP 捕获 prepare `140C109B0`、commit `140C104F0`、setter/getter、Note ctor/assign 和时间变化判断，共7个完整函数；`pending-static-replay-v1` 50检查核对原始image字节和有效Win64参数。prepare接收Group和int32 index，创建Note的时间快照与owned Note克隆、增加Group+2C0；commit接收Group/index/target/uint8 record，官方组合为index0/-1/1，清flag/clone并最终减少counter，返回值忽略。record1分支确实构造并提交动作，因此仅凭无字段变化不能从静态代码断言没有undo。新增函数类型在layout统一定义；诊断不采用旧skill中的Frida和raw字段写法。

`pending-native-build-v1` 冻结实际使用的诊断DLL、driver和依赖；11输入模式/124失败清理检查通过。精确自有PID66412、FILETIME134368673029754368、GUI86872，先以 `pending-reads-live-v1` 三个load/run/unload终态步骤验证读取，`pending-reads-replay-v1` 245独立检查通过后才进入拒绝测试。目标源于样例副本JSON：track0/ref1/group UUID `56a3c470-ed6b-4797-aa5c-ae21aa352877` 的第一个Note，pitch59、onset3528000000、duration705600000。全部track/ref/451 Note基础字段另与fixture投影比较。

prepare/read/commit在同一GUI回调完成，不通过选中、模拟输入、钩子或raw写伪造状态。阶段读数为Group+2C0 `0/1/0`、Note+118 `0/1/0`、+130 `NULL/独立typed Note*/NULL`，Group+2C4全程0。pending时saved onset/duration等于源数据，canonical与clone的72B属性相同；3个owned官方getAttributes结果和C标量读数匹配文件预期，结果逐次清理。commit关闭后才finish；真实history count/cursor、dirty stamps、title、nextTransaction均保持，SDK commits只因finish增1。这一具体空事务没有留下真实undo，不据此泛化所有无效动作过滤。

`pending-live-v1` 保留了首轮控制器失败：它错误地预期Lua空表 `{}` 与有效属性对象得到相同pending消息。原始三条Lua错误表明sparse和phoneme数组对象返回 `目标音符组有未完成的编辑操作。`，空表返回 `无效的输入类型。`。历史case名 `empty-object` 不证明它被转换为native DynamicObject；也不从消息推断其具体native tag。三个错误均被官方Lua pcall捕获，source返回OK；原生afterRejection显示仍pending1，commit成功清理，整个before/after model/history完全相同，无未完成远程调用。该失败是控制器预期错误，原件不改写为通过。

修正逐case消息预期后，`pending-live-v2` 三个终态步骤经 `pending-replay-v1` 276检查，计数1prepare/1commit/4native getter/3Lua refusal/1C refusal。其中两个有效属性输入的pending拒绝、一例先于pending的Lua空表root类型拒绝须分开计数；合法C pitch+1调用返回NOT_READY(-5)，SDK boundary bookkeeping不增加。全部错误被捕获、Lua继续执行；afterRejection保持相同clone和属性，commit关闭状态后finish。最终通过native open重新加载同一个字节一致样例副本，恢复clean count/cursor0、源/副本和产品DLL哈希保持，精确进程存活。

layout的getter/setter、Group pending、prepare/commit签名、Note clone/time/attrs旁已有本批状态和范围注释；`ida-pending-v1` 追加4条函数注释后经MCP保存、读回并记录IDB哈希。`host-after-pending-v1.json` 确认inactive/commits79、无残留probe、源副本DLL保持及10秒存活。完整native regressions、旧NOTES功能构建和RE-free检查通过；冻结依 `pending-checkpoint-v1/report.json`。

覆盖限制：两个真实pending括号中canonical和clone属性始终相同，尚未实测二者属性不同的临时编辑态；未覆盖nested/多Note/invalid index/重排/分配失败/异常展开、逐observer回调或音频。没有新增公共typed C属性API或产品部署。其它读取缺口和完整CRUD目标继续。

```powershell
python -X utf8 tools/verify_attribute_pending_static.py --out captures/revalidation-20261018/note-attributes-v1/pending-static-replay-new
python -X utf8 tools/verify_attribute_pending_live.py --live captures/revalidation-20261018/note-attributes-v1/pending-reads-live-v1/report.json --out captures/revalidation-20261018/note-attributes-v1/pending-reads-replay-new
python -X utf8 tools/verify_attribute_pending_live.py --live captures/revalidation-20261018/note-attributes-v1/pending-live-v2/report.json --out captures/revalidation-20261018/note-attributes-v1/pending-replay-new
```
