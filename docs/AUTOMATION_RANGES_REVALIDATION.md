# Automation 区间读取独立复核

适用 Synthesizer V Studio 2 Pro 2.2.1/build131585；承接 `428f8c5`。证据根目录 `captures/revalidation-20261018/automation-ranges-v1/`。本批解决layout中 `SV_VA_AUTO_GET_POINTS` 仍标为未实机验证的区间读取缺口，沿用此前已有getAllPoints／C完整点集证据，重新建立每次区间结果的文件预期。没有新增公共C范围API或修改模型。

## 静态合同

IDA MCP `static-v1`捕获6完整函数及3张表，逐字对照原始unpacked image。`Automation.getPoints` BODY `140BB8110`有效签名为 `(env-cell,Var*out,CallContext*) -> out`，恰好2参数。既有目录表 `14159B258` 的slot2是 `140B8B620`，trampoline将env指针加8再调用BODY，返回原始out。`getAllPoints` BODY `140BB7C80`、表 `14159A7E8` 和闭包 `140B8B6D0`是另一条无参路径。没有增加平行手写目录。

两个输入经tag+18转为signed int64，range保留begin，将end取为max(begin,end)，传给 `140BE48C0`，includeSelected字节为1。INT64 tag `1415C39B0` 的转换叶函数 `140701470`仅从value-slot加载64位值。区间核心以Automation tree+50/count+58做lower_bound(begin)和upper_bound(end)，因此两端包含；base count0先返回空vector，后面的selected merge未执行。返回vector由host BODY转成owned ARRAY，子元素是owned `[INT64,DOUBLE]` 数组，值从节点float32提升为double。核心没有作为独立ABI直接调用，selected overlay本批也未产生。

`static-replay-v2`25检查通过。v1误把整个BODY中用于结果清理的 `call rdx` 也计入两次参数转换，导致断言失败；修正为明确参数区域、两个value-slot地址和tag+18加载后通过。错误原tool/report保留，未调用宿主。首个 `helper-v1` 以Werror拒绝两处misleading-indentation；v2分开语句后构建成功，两个报告及冻结源码都保留。这些是验证工具／诊断代码错误，没有被改写成ABI失败或通过。

## 实机读取

`helper-v2`通过GCC C11/O2/Wall/Wextra/Werror，使用既有exact PID/path/FILETIME驱动进行LoadLibrary/run/FreeLibrary，GUI回调内解析typed Automation，调用维护目录中的官方getPoints闭包。实际导出C `sv_automation_get_type/get_points_count/get_point`取得完整点集；输入INT64为同步借用，结果只释放真正的outer owner，子数组借用到outer释放前。所有失败／终态请求和原始结果、bridge RPC都留存。既有 `automationWrite` JSON字段被复用为读取目标容器，action始终read，未执行setter。

从源文件选择全部7条不同的非空parameter曲线（84个控制点），另选track0/mainGroup空pitchDelta，共8条。每条13个范围：覆盖全部／精确首尾、首点／末点单点、范围之前／之后、内部、前两点、点间空隙、反向终点恰在已知key／空隙，以及负范围／零。单点曲线也实际覆盖。每个目标before／after各一次native范围矩阵，额外经bridge取得同一file UUID／parameter并调用13次getPoints和一次getAllPoints。所有预期从文件按float32归一化后独立筛选，不把两条host结果互相当作预期。

`live-v1`10native终态、263RPC、2000控制器检查；`replay-v1`独立1732检查。208次native range、104次bridge range、8次bridge full读取、16份实际C完整点集（168个输出点），均与84个源控制点及对应闭区间精确一致。反向终点行为确认为 `[begin,begin]`，没有交换两个端点；gap／负范围／范围外为空。40个bridge owner逐一释放，无剩余handle。全捕获模型、实际history count/cursor/dirty均保持clean，整个操作没有重载／重启或模型恢复写入。

PID64984/FILETIME134368819959163195，owner仍 `factory-arity-v1/deployment-v1/report.json`；最新reference为本批live-v1。host-after-v1确认inactive/commits33（与开始相同），无probe，额外10秒存活，源与副本SHA577adfb2…及adapter9f0448ed…和原build所有产物保持。6条IDA注释追加保留旧文、MCP保存读回，IDB SHA `86053eb746d61dd545d4507216e63b4836ef228e4bd53075e1c2b3efbfb03ac1`。

产品仅增加注释。`product-source-v1`验证13消费者和layout共14文件的code tokens与428f8c5相同，复用上一里程碑13消费者的完整汇编等价证据；没有产品构建／部署。完整native regressions、guard自测及guard的原始日志见checks-v1，checkpoint要求三项均终态0。

## 剩余范围

仅验证正常已保存曲线的有限INT64／bridge数值范围。selected overlay（包括base为空时隐藏selected）、任意Var转换／巨大端点、插值、逐free／observer／音频及并发生命周期没有新增证明。`Automation.get`在两个控制点之间的插值仍是明确读取缺口，下一批继续该路径，并继续整理剩余layout消费者证据。完整ABI目标active。

```powershell
python -X utf8 tools/verify_automation_ranges_live.py --live captures/revalidation-20261018/automation-ranges-v1/live-v1/report.json --out captures/revalidation-20261018/automation-ranges-v1/replay-new
```
