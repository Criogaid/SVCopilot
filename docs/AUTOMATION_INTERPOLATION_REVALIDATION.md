# Automation 标量插值独立复核

适用Synthesizer V Studio 2 Pro 2.2.1/build131585；承接 `2d5ff6c`，证据根目录 `captures/revalidation-20261018/automation-interpolation-v1/`。本批补上 `SV_VA_AUTO_GET` 原来只有84个控制点值、没有点间插值证据的缺口。源样例及字节一致副本不变，没有模型写入、重载、重启或新公共scalar C API。

## 有效 ABI 与数学模型

IDA MCP `static-v4`捕获9完整函数、3张方法闭包表和首个56B参数定义DATA记录，另捕获11处RIP浮点常量。`static-replay-v2`53检查逐字核对原始image并独立复算RIP目标和值。get BODY `140BB89A0`、getLinear BODY `140BB85F0`、mode getter `140BB8D50`来自维护目录 `14159A768/141599D08/14159A088`；闭包均将env加8传入BODY，合同为 `(env-cell,Var*out,CallContext*) -> out`，前两者arity1、后者arity0。

`140BE4CD0`有效签名是 `float32(Automation*,int64 blick,int32 interpolation_mode)`。旧IDA类型漏第三参且标为__rust；`mov r11d,r8d`、get从实际mode+38加载R8D及getLinear清R8D证明了第三个整数参数。经静态与限定实机证据后，`ida-type-v1`正式改为fastcall三参，读回参数宽度8/8/4、返回4并保存；诊断没有直接调用核心。

工作树count+88为0时用base tree+50/count+58，否则优先working+80（本批未制造working状态）。无点时经定义返回default+34，范围外延伸首值／末值。mode2且点数>2进入cubic；样例7条非空曲线和空pitchDelta均为文件cubic／实际enum2，getLinear独立强制mode0。mode1/cosine及ARRAY输入未宣称实机通过。

`tools/automation_interpolation_oracle.py`不调用宿主，从文件控制点建立预期。值归一化为float32，按SS指令对时间比例、t²/t³、相邻差分／切线、权重逐步舍入，按SD指令合成Hermite系数后舍入最终float32。保留宿主实际切线混合，其中线性差分项未额外乘区间长度，不能直接用通用样条包替代。原始常量包含705600000、0.25、4、10、1及3。空pitchDelta的默认0同时由原始type0记录的default0及当前按key读取的默认0验证。

## 实机证据

`helper-v2`冻结native诊断与布局，GCC C11/O2/Wall/Wextra/Werror通过；v1也成功构建，v2将DOUBLE标签检查放在解码之前。GUI callback使用typed Automation、维护目录及scalar INT64，检查DOUBLE／String并释放真native结果，model字段全部只读。实际导出C完整点集仍经已有type/count/point路径读取，额外与文件核对。

覆盖全部7条不同非空样例曲线（84控制点）加1条空main pitchDelta；每个控制点、各相邻区间L+1／1/4／1/2／3/4／R−1，以及范围外／负／零，共501个去重时间位置。`live-v2`10个native终态、1169RPC、9951控制器检查；`replay-v1`独立10656检查确认1002native get、1002native getLinear、501bridge get及501bridge getLinear与文件＋精度模型逐位一致。216个位置区分cubic／linear。16份native mode String和8次bridge mode均为cubic，16份实际C完整点集（168输出点）保持原84源点。40个bridge owner全部释放，完整模型／实际history count/cursor/dirty始终clean。

保留工具失败：`static-v2`因IDA内置Python无Capstone在函数提取后停止；改用IDA DataRefsFrom，再由外部Python独立复算，原部分证据及说明保留。`live-v1`错误地将含runtime String指针的定义记录整段加入固定字节准入，新进程String地址不同使code_match=false，GUI／business callback没有执行，status−5，驱动terminal0／unload1。v1报告及实际bytes保留；`static-replay-v2`分开mutableDataRanges与23条immutable代码／数值常量，运行时按key读default。这些没有被当成宿主ABI失败，也没有重试悬挂调用。

宿主PID64984/FILETIME134368819959163195，owner仍 `factory-arity-v1/deployment-v1/report.json`；最新reference为本批 `live-v2/report.json`。host-after-v1确认inactive/commits33与初始相同、无probe、额外10秒存活，source/copy SHA577adfb2…、adapter9f0448ed…及原build全部产物保持。9条IDA注释和三参类型修正同批保存读回，IDB SHA `eecdc43f8666271a0443f580eb968e62c109058f763008f47fade68ffdcb8a2a`。13现有产品消费者使用旧／新layout的完整汇编相同，完整native regressions及guard自测／guard通过；没有产品构建／部署。

## 尚未覆盖

ARRAY输入、cosine模式、working/selected edit、任意numeric转换／巨大端点、逐free／observer／音频及并发生命周期没有新增证明。下一批核验vector读取及ARRAY所有权，再继续剩余layout消费者证据；完整ABI目标active。

```powershell
python -X utf8 tools/verify_automation_interpolation_live.py --live captures/revalidation-20261018/automation-interpolation-v1/live-v2/report.json --out captures/revalidation-20261018/automation-interpolation-v1/replay-new
```
