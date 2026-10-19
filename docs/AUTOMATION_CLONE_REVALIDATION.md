# Automation.clone 的所有权与临时态复制语义

本批接续 `ae4f9c4`，适用 Synthesizer V Studio 2 Pro 2.2.1 build 131585。证据目录为 `captures/revalidation-20261018/automation-clone-v1/`。结果确认：官方 clone 创建独立、detached 的 Automation，只复制 base tree；临时编辑中的 selected／original／working 树不随之复制。

## 静态核验与准入

IDA MCP重新捕获实际Automation注册函数`140BB9B90`，确认已有目录的 `Automation.clone` 表`141598D88`、slot2 `140B8B200`、BODY `140BB9940` 和arity0；没有增加重复mapping。BODY有效合同为 `(env-cell, Var*out, CallContext*) -> out`，返回owned Automation OBJECT，不是 `Automation*(Automation*)`，也没有新增公共C clone API。

`static-v2`包含20个完整函数及相关表：BODY分配144B，经`BE39D0`构造，再由env slot1 `BCE860`包装并retain结果。构造先清parent provider并创建四棵空树；`BE2EA0`复制mode/type、retain suffix、通过`76A290→769070→7698B0`深复制base，以及metadata。选中及working树没有该赋值。原始node copier递归分配48B节点，复制时间／float32 payload。

OBJECT tag+58 cleanup接收value-slot地址，递减引用并在最后一个引用时调用wrapper deleting destructor；handle destructor仍有其原生shared/weak计数与isManaged条件，不能凭cleanup返回OK推导逐次free数量。

`static-replay-v2`77检查通过，56个唯一原始字节范围作为实机门禁。静态结论在layout定义旁注释；复制构造、env wrap、tree copier等内部函数仅通过官方clone组合验证，未直接构造或删除模型。

## 普通状态先读

新诊断feature `--automation-clone`沿用精确PID／path／FILETIME native driver、真实GUI派发和现有getter，先克隆源曲线，再用第一个owned结果克隆第二代。两个owner保持到所有读取结束，逆序调用native cleanup；不读取释放后的模型。

每次记录两个代际的table/tag/wrapper/typed raw/provider、四树header与点集、实际C getter、owned官方getAllPoints、mode String、get/getLinear标量、cleanup状态及清零后的SDK slot。源曲线在整组clone释放前后重新读取。使用原样例字节一致副本，不改Ref／grid／偏好／源工程。

| 证据 | native终态／RPC／控制器检查 | 独立检查 | 范围 |
| --- | --- | --- | --- |
| first-live-v2／first-replay-v2 | 3／21／421 | 297 | 空主组pitchDelta，4个克隆 |
| reads-live-v1／reads-replay-v2 | 10／63／680 | 2530 | 7条不同非空曲线／84源点及1条空曲线 |
| transient-live-v1／transient-base-replay-v1 | 6／39／3620 | 4099 | 两个真实stage／shift／commit及history序列 |
| 同一transient原件／transient-replay-v2 | 上述同一实机运行 | 19250 | 临时态的两代克隆、源状态及插值差异 |

普通矩阵16次clone operation、32个克隆、336条实际C clone point记录、704项源／克隆标量均匹配源文件及独立精度oracle。provider均0，typed raw地址不同，三对象间tree sentinels独立，非空clone root与源不同；官方点集与实际C点集一致。每个结果cleanup完成且SDK tag/value清零，sourceAfter逐字等于sourceBefore。

这些是本批复算器计数，未把外层原曲线的其它getter也算入总数；first的4个克隆另计。没有把独立分配的不同地址要求跨operation保持相等。

## 真实临时态

普通矩阵独立通过后，在原样例4点mouthOpening曲线上选择2点／全部4点，通过已验证宿主stage、两次原值相对位移（+16／+0.125、+32／+0.25）、commit、undo／redo／undo，最后原生重载样例副本。

原有阶段复算4099检查确认16phase、1792源标量、48range结果及所有四树／history。新增clone复算19250检查确认20次clone operation、40个克隆、124条clone C point记录、136条source C point记录、8960项源／克隆标量：

- partial阶段source base仅剩2个未选点；clone复制这2点，selected/original/working均空；source的get()仍优先读取完整working4点。
- all-selected三个临时phase中base0、working4，每phase两个clone均为空，共6条观测。source的getAllPoints也因base-count guard为空，而source的get()仍能读到working；clone的get()则返回该参数空树默认值0。
- 1206项clone标量区别于同operation的sourceBefore读数，全部匹配file／float32精度及base-only复制oracle；这不应被“补全”为复制可见列表或working map。
- 2commit／4undo／2redo正常恢复；两次原生样例重载后完整已采集model/current/history及文件投影恢复，history0/0 clean。没有修改任何clone或将clone附着到Group。

普通与临时矩阵共72个克隆；首轮及重试首例另有8个。所有实机native步骤均正常run终态、卸载，无未知远程操作。source/copy字节保持。

## 保存、验证与失败记录

8条IDA函数注释保留旧文追加，经MCP保存并全部读回。IDB SHA256为 `96b354277d7ec334734d1a3f1a399d50a1dc9188fbbc3ad69f81012b7eb65428`。inventory仍17源／523定义／182VA／71函数指针词法命中，owner外数字地址0、字节不符0；不是全ABI通过证明。

helper-v2冻结15份依赖，构建并实际用于全部实机步骤；默认legacy feature另以14依赖构建通过。`product-v1/compare`54检查复用13产品消费者完整汇编／既有native regression／guard证据，确认源码字节、layout代码tokens及全部产品哈希保持。未进行产品重建、部署或新跑完整产品回归。

最终`host-after-v1.json`仍PID64984／FILETIME134368819959163195，inactive/commits215，初始179，失败首轮后181、首例重试后183、普通矩阵后199。bookkeeping读数不等于undo action数。无probe，10秒存活，源／副本／adapter保持；owner为`factory-arity-v1/deployment-v1/report.json`，最新reference为本批`transient-live-v1/report.json`。

失败原件均保留：static-replay-v1只在最后唯一性门禁失败，继承范围有3条同地址同字节重复，v2验证后去重；helper-v1因misleading-indentation/Werror停止，v2修正并避免原始字段与getter输出重名；tool-failure-v1为生成器过宽替换的检查失败，修正后才使用生成工具；first-live-v1控制器误比较独立clone地址，原生读取／释放及原工程状态经first-failure-replay-v2的289检查确认，原失败状态未改写；transient-replay-v1误要求undo后history count恢复0，v2仅在edit action把history交给独立phase proof验证，read action与最终恢复仍严格比较history。修正复算器后，对首例、失败首轮及普通矩阵离线重放，未重跑已完成实机矩阵。

未覆盖mode0/1、非空suffix／metadata、任意树形／大点集、克隆后增删改／附着、bridge.clone、无效self／arity、OOM／异常、逐atomic／free、完整lifetime／observer／音频。其它clone及剩余ABI/CRUD继续核验，完整goal保持active。
