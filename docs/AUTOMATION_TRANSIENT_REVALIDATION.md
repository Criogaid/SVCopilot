# Automation 差异临时编辑态读取独立复核

适用 Synthesizer V Studio 2 Pro 2.2.1/build131585，承接 `00e912c`。证据根目录 `captures/revalidation-20261018/automation-transient-v1/`。本批补 working/selected 非空且数值不同于源文件的读取，验证它与 base 点集读取的区别，并以真实 commit/undo/redo/undo 和 native reload 恢复。旧 `automation-overlay-v1` 的 Frida记录仅作线索；本批没有Frida、hook、输入模拟或raw模型写入。

## 有效 ABI 与树含义

IDA MCP `static-v1` 捕获14完整函数：stage、shift、commit及各自官方caller、tree assignment、curve ctor、copyAll、range core、evaluator、两个官方点集BODY和point action。`static-replay-v1`43独立检查/37不可变准入范围匹配原始image，逐项确认参数寄存器、字段、owner和transaction调用。

`140BE1220`使用RCX typed Automation、RDX借用16B `{int64* data,int32 capacity,count}`；读取data/count、按现有blick键选择，caller在返回后自行释放缓冲。stage把完整base50复制到working80，将所选从base移到selected60，再保存original70。传的是时间键，不能用索引或不存在的key。

`140BE0E70`有效输入为 `(curve*,int64 timeDelta,float valueDelta)`：保存RDX及XMM2。每次从未选base50和保存original70重建working80、selected60，因此第二次shift相对original，不累加第一次。定义边界转换／clamp是静态存在；本批输入刻意处于正常非碰撞／非clamp范围。

`140BE09F0`构造owning point action，virtual+38 perform转交所有权，working80复制回base50，清空60/70/80并发出host通知descriptor。所有返回值均忽略；layout中的void函数指针只表示调用者丢弃返回，未额外断言真实返回类型。三项指针签名及16B key/tree headers集中 `sv_layout.h`。

## 实机状态与独立预期

复用原字节一致样例副本中4点mouthOpening，源轨道6/ref1，UUID `f414bf62-a074-4a67-9d48-041c6cb08bd0`。两个case分别选择首末2键和全部4键；每个case顺序为 before、staged、shifted1（+16blick/+0.125）、shifted2（+32blick/+0.25）、committed、undo、redo、restored。两个增量均非零，避免只看计数或同值状态。

`helper-v1`冻结14源码并以C11/O2/Wall/Wextra/Werror编译。新native诊断在一个同步GUI callback内检查原始base4和其余树空、逐键确认输入存在，再调用原生stage/shift/commit；借用key数组和header在同步调用范围内存活，不作为native owner释放，结束后逐字节比较保持。所有临时读取也在GUI完成。`automation_working_read`只在该callback的私有Capture副本启用；普通读取仍拒绝意外working非空。

四棵树在全部16阶段与未变SVP独立推导的状态完全一致。选中原值70在两次shift期间保持，第二次working是原值+0.25和原时间+32，未累加为+0.375/+48。部分选择时真实C count/point及官方getPoints暴露base+selected排序结果；全选时base0令getAllPoints/getPoints提前返回空，3个临时阶段均如此。此时working仍有4点，标量get/getLinear却按working给出正确结果。这个官方差异必须保留，不能为追求“完整点集”合成隐藏条目。

partial47、all65个文件定义位置包含原键／两次移动后键、区间内部、边界前后、负和零。`live-v1`6个native终态、39RPC、3584控制器检查。`replay-v1`4098独立检查从原始请求／native JSON复算：16阶段、1792个标量IEEE值（含零符号）、48份owned范围ARRAY、16份实际C点集和16份owned mode String均通过；每次读取核对实际GUI、tag、status及结果cleanup。SDK C点集与官方标量路径都与文件及已验证SS/SD精度模型比较，不以两条宿主路径一致代替独立预期。外层before/after另含448个正常态标量值，未混入1792的临时阶段覆盖计数。

## 事务、清理与提交

共2次stage、4次shift、2次commit及4次实际C undo/2次redo。每个case的stage/shift均无history记录；commit后count1/cursor1/stampMismatch=true，undo后1/0/false，redo后1/1/true，最终undo后1/0/false。两个case各经已核验内部GUI project-open重载样例副本，清除redo记录；最终完整model/current/history与baseline相同，count/cursor0、stamp不变。不是只看API成功布尔值。

`host-after-v1`确认PID64984/FILETIME134368819959163195不变、inactive/commits50、无probe且额外10秒存活；初始commits44，+6是session完成计数，区别于模型history，也不构成任意UI／observer效果证明。owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。source/copy SHA577adfb2…、adapter9f0448ed…及原build全部产物保持，无产品部署。

14条IDA追加注释MCP保存／读回，IDB SHA `5158f9741e7965f1950508c794b4cbb05b7f63a6f639b84572e3aee7c6693233`。`sv_layout.h`在各树、有效签名和getter附近注明本批通过与限制。13现有产品消费者使用旧／新layout的完整优化汇编相同；完整native regressions、guard自测和guard本批重新执行通过。checkpoint冻结当前源码及证据，定向暂存本批内容和三份台账的新前缀，保留其它历史未提交改动。

## 未覆盖

本批是低层curve编辑及临时读取，未经过完整GUI selection/drag controller或其parent pending bracket。非法键、重复键、碰撞、clamp、任意类型／巨大值、working vector、跨GUI回调生命周期、逐free、通用observer与音频未证明。下一项回到剩余layout消费者与读取缺口证据矩阵，完整ABI目标继续active。

```powershell
python -X utf8 tools/verify_automation_transient_static.py --out captures/revalidation-20261018/automation-transient-v1/static-replay-new
python -X utf8 tools/verify_automation_transient_live.py --live captures/revalidation-20261018/automation-transient-v1/live-v1/report.json --out captures/revalidation-20261018/automation-transient-v1/replay-new
```
