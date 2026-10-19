# Note resize 与相邻音符复核

适用 Synthesizer V Studio 2 Pro 2.2.1 build 131585。本批在已提交的 `a13a4b4` 读取准入上，核验原生 resize、临时 getter 可见性、相邻音符处理和历史恢复。证据在 `captures/revalidation-20261018/note-selection-resize-v1/`；此前读取证据保持不变。

## 签名与输入来源

`BFA2C0` 的有效输入是 `(NoteSelection* RCX, uint8 left DL, int32 pixels R8D, real TimeGrid* R9, actual Ref* fifth)`，返回值忽略。每次在 GUI 线程取得真正的 MainEditor selection、editor+B8 派生网格和当前 Ref，使用 flag0 prepare，再调用宿主 resize 和 commit。没有原始字段写入、输入模拟、Frida 或 hook。

额外 `edge-static-v1` 捕获 Note time vtable 四槽及 slot3 完整函数。`766650` 使用虚拟 onset+duration，因此 snapshot active 时返回保存的原始结束时间。独立 `edge-static-replay-v2` 17项检查/64个 immutable loaded gates；v1 因验证器误用 manifest 键 `vtables` 而提前结束，未调用宿主，失败工具保留。相邻裁剪有固定 floor44,100,000 blick，与所选音符依赖网格的 minimum 概念不同。

`helper-write-v1` 因诊断源码的 Werror 排版警告构建失败，未运行；修正后的 v2 冻结18个源码依赖，成为唯一被调用的修改探针。产品 SDK/adapter 没有重建或部署。

## 独立核验矩阵

先单独执行 `write-first-v1` 左侧相邻场景，三个 native 终态、21 RPC、423控制器检查；独立首版1555检查、加强场景识别后的v2为1556检查，均通过。之后执行主矩阵，再补左右相邻限制场景。

| 场景 | 文件定义目标 | 两次像素差 | 实际行为 |
| --- | --- | --- | --- |
| left-adjacent | 接触两侧邻居的 Note1 | −16、−32 | 移动左边界并缩短前一音符 |
| right-adjacent | Note1 | +16、+32 | 延长右边界，移动后一音符起点并缩短其时值 |
| right-gap | 后方有空隙的 Note3 | +16、+32 | 只改变所选音符时值 |
| left-minimum | Note3 | +512、+1024 | 左侧收缩被限制到一个吸附单位时值 |
| right-minimum | Note3 | −512、−1024 | 右侧收缩被限制到一个吸附单位时值 |
| left-origin | 第一音符 Note0 | −1024、−2048 | 绝对起点限制为零，保持原结束点 |
| right-pair | Note1、3 | +16、+32 | 双选跳过单音符相邻裁剪分支 |
| left-pair | Note1、3 | −16、−32 | 双选移动左边界，不改未选择邻居 |
| left-adjacent-limit | Note1 | −512、−1024 | 前一音符保留一个吸附单位时值 |
| right-adjacent-limit | Note1 | +512、+1024 | 后一音符保留一个吸附单位时值 |

目标索引由原样例的接触／空隙关系复算。实际 grid 固定division8/snap1、scale `1.3307823129251702e-7`，吸附单位88,200,000，minimum44,100,000；真实 Ref 的文件及 C offset均0。没有改网格字段或设置。

主矩阵 `write-live-v1` 为17native终态/105RPC/1822控制器检查，独立 `write-replay-v1` 为12195检查；左右限制各3native终态/21RPC/423控制器检查，独立各1557检查。十个不同场景合计80阶段、20resize、3332官方方法调用、960Note记录，2880官方getter标量及2880实际C标量与文件／像素／整数吸附 oracle 一致。前述首轮准入是重复的左相邻场景，未混入十场景统计。

第二次 resize 相对 prepare 的 originals 计算。临时 canonical 值已改变时，官方／C getter 仍返回原始保存值：实际16条 onset、32条 duration 差异记录；commit 后才返回新值。44条 active typed clone记录匹配原文件，group pending为选择数加至多一个邻居，child/track counters保持0。相邻指针在8个 resized阶段非空，commit后清零；独立originals数组保持312B stride，缓存可在无pending时留存。

每场景仅一个模型事务，10commit、20undo、10redo均成功；相邻音符与所选音符被同一次 undo恢复。每场景再通过原生 project open重载字节一致测试副本，完整已采集model/current/history及独立文件投影恢复，history0/0 clean。所有 native结果owner释放，诊断DLL均完成并卸载。

## 持久记录与范围

layout集中新增 adjacent floor、time slot3和函数地址，使用已有 time函数签名；新增／相关ABI旁注区分静态、直接调用与间接组合验证。13条IDA注释最终在 `ida-write-v2` 保存读回，IDB SHA256为 `b9b03ae724db7375ce44d53a4f0dea11fd5abc3b8166581a7de8c023e1da6f79`。v1读回发现三条新增注释截短，保留原始请求、实际读回及旧工具；v2保留全部原注释，长函数注释分行，两个数据位置只留短结论与证据链接。其完整证据链保存在本台账和原始记录。

13个产品消费者新旧layout完整优化汇编一致；本批完整native regressions、guard self-test和guard通过。最终只读审计 `host-after-write-v1.json`：PID64984 / FILETIME134368819959163195，session inactive，commits62→95（含首轮和10场景的session完成，区别于已清理的模型history），无残留probe，10秒存活。源项目、测试副本和所有产品输出哈希保持。

owner仍为 `factory-arity-v1/deployment-v1/report.json`；最新reference为 `write-right-limit-v1/report.json`。inventory17源/523定义/182VA/71函数指针词法命中，owner外数字地址0/字节不符0；这些计数不表示全部ABI通过。

未覆盖flag1、完整UI事件控制器、其它grid/settings模式、非零Ref偏移和逐次free／observer／重绘／audio完成；当前吸附使相邻时值下限为一个单位，因此没有触发固定44,100,000 floor以下的比较。不能将私有UI核心的clamp行为套用为公共C setter的静默clamp。下一项继续非零引用偏移等输入范围和剩余读取缺口；完整ABI goal保持active。
