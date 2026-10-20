# 后续工作计划

规划基线：2026-10-20，提交`21ab153`。执行进度更新：第1批及第2批的tune／pitch子包已完成，证据见`captures/revalidation-20261020/owner-publication/`的冻结构建、`live-v1`及独立`replay-v1`。第2批的六个读取、九个导航／控制及mixer入口也已实机通过，证据见`captures/revalidation-20261020/product-controls/`的`build-v1`、`live-v2`及独立`replay-v1`（1140项检查、0失败，复算127次RPC和17份native记录）。第2批仍有下列后续，第3至7批继续开放；具体进程身份在执行前按[SESSION_STATE.md](SESSION_STATE.md)重新核实。

目标：补齐现有产品接口的正确性和对象生命周期，打通已安装声库到实际使用的流程，再扩大宿主方法和音频的实机覆盖。每批交付代码、合同、针对性回归和可复算的实机证据。

已完成基线包括：共用metadata的代表性真实写入与撤销、五点到两点的实际曲线简化、受控AudioSource的原生初始化/释放、递归JSON与固定事件回调、三库语言/音域描述，以及最近的poll容量、singer别名和TimeAxis四写修复。已有证明按原范围复用，新增工作只验证变化及未覆盖分支。三库描述字段的正向证据来自此前登录会话，不能自动外推当前进程的就绪状态。

| 批次 | 优先级与目标 | 主要交付 | 进入下一步的条件 |
| --- | --- | --- | --- |
| 1 | 已完成：响应失败后的资源与session正确性 | 未发布句柄清理；冷环境及调用者session归属 | 本批代表性实机及隔离边界通过，资源清理不等于模型回滚 |
| 2 | P0：tune／pitch、六读取、九控制及mixer已完成，其余继续 | shared scalar／track name边界；main_ref可用产品合同 | 非法输入不产生操作；成功来自实际读回；错误真实传播；冷环境正确收尾 |
| 3 | P1：已安装声库直接绑定 | 从宿主注册版本取得有效descriptor，新增明确绑定入口 | 无同名工程donor时，三库分别绑定、读回、撤销恢复并核计算就绪 |
| 4 | P1：模型删除、撤销与混合调用生命周期 | weak对象、子对象、callback和跨入口session的组合验收 | 旧token不误指替代对象；失败后仍可正常调用；完整清理 |
| 5 | P1：结构化真实写入和目录业务覆盖 | FX/scale改值；其余方法按业务族补场景 | 每项有具体输入、独立预期和明确支持范围，不以注册地址代替实机证明 |
| 6 | P2：三库实际计算、音频与客户端流程 | 最小业务流程；渲染/音频取得路径调查与验收 | 真实结果、未就绪状态、资源释放和恢复可验证 |
| 7 | P2：UI、复杂回调与独立core余项 | 逐项核可自动完成的调用及关闭路径 | 可支持项有实机证据；无法满足当前合同的项明确原因和依赖 |

1. **响应失败后的资源与session正确性：已完成。**

   create、通用call及root现检查完整成功信封，复用结果编码的句柄检查点，回收本次未发布引用并恢复已有句柄类型。poll沿用同一机制。实际C工厂／callback的容量失败、槽位后续复用、已有对象可用性及active／inactive／冷环境归属已验收；模型及history保持，测试工程恢复。

   隔离回归另覆盖小buffer、长id、已有对象复用及类型恢复、嵌套对象结果和连续失败不耗尽槽位。引用回收不等于回滚已经执行的模型写入；没有把普通方法变成自动回滚事务，也不扩称所有失效对象和并发场景安全。

   `set_voice_main`现于Project导航之前确定session归属，getter隐式建session后的正常与拒绝路径按该归属收尾。tune实机覆盖隐式通知完成及调用者显式session保持，导航／setter等受控失败由隔离测试覆盖。数据库绑定RPC仍保留已有独立提交合同；跨入口混合生命周期留在第4批。

2. **修复剩余产品RPC。**

   已完成tune／pitch子包：两个tune别名执行tension／breathiness稀疏写入并返回实际C值，未定义的vibrato／pitchShift整单拒绝；`sv_set_pitch`严格解析并返回实际存储pitch，不额外建立undo记录。`owner-publication/live-v1`及`replay-v1`覆盖拒绝、字段保持、实际写入、no-op／session和撤销恢复。pitch场景为一个已有组中的单音符，样例中该组只有一个引用，不宣称多共享引用覆盖。

   本次完成六个读取、九个导航／控制及mixer入口，复用已经验证的C owner，没有新增宿主ABI。`product-controls/live-v2`记录`passed_strict_product_reads_and_controls`、`restored=true`、无未完成远程操作，独立`replay-v1`已复算通过：

   - 写入：`sv_set_mixer_params`严格验证全部字段，gain/pan通过现有setter写入并返回实际读回。`reverbMix`现明确定义为normalized `0..1`，映射完整FX v2的`reverb.dryWetRatio`；先读取完整快照，只改该字段，保持`enabled`、类型及其它FX参数。返回宿主float32投影后的实际值；多字段请求保留各setter的history，后续字段失败时报告已完成字段，不宣称整单原子回滚。旧FX结构继续按原合同UNSUPPORTED。
   - 导航／控制：选轨检查setter结果并返回实际选中轨道及编码后的名称，宿主忽略instrumental目标时不回显请求索引；选区读取实际`groupTimeOffset`。seek的seconds必填、有限且非负；play/pause传播真实SDK错误，状态和位置来自实际getter，不假定play后立即为PLAYING。
   - history：GUI派发失败、无Project和newUndoRecord的typed错误真实传播。现有C undo/redo仅返回bool，`false`既可能是无历史，也可能是C内部拒绝，RPC无法进一步区分；不把它伪造成typed错误。实际应用history可按现C合同结束已有session，newUndoRecord不强行结束调用者session；其余仅收尾本次隐式session。
   - 读取：track_info、get_notes、project_info、TimeAxis info及两个get使用直接params／整数校验，保留合法缺省值。文本在下一getter或session收尾前复制，输出保留Unicode和精确数值，容量不足返回完整错误。读取路由保留忽略未知字段的兼容行为，只拒绝已识别字段重复；不把嵌套字段当直接参数。

   **第2批后续仍未完成：**

   - `sdk/core/sv_rpc_scalar.c`的shared scalar和`sv_get_track_name`／`sv_set_track_name`：在首个Project getter前记录session归属，对冷环境成功、导航／setter／读回失败统一收尾，仅保留显式调用者session。当前cold getter可先开启session，使下层C setter误判归属。底层已验收C setter继续负责官方undo；`Track.setBounced`保持官方非undo语义，不额外增加事务。
   - 同批入口补直接params内重复字段拒绝，以及写入前完整响应／id容量预检。目前`yyjson_obj_get`取首个重复值，响应编码不足又在写入后才发现，可能向客户端报失败但模型已改变。名称先保持既有255 UTF-8字节合同；修复需覆盖真实SDK／cleanup错误、Unicode文本所有权和失败后状态。
   - `sv_track_add_main_ref`：当前RPC按工程trackIndex取得attached Track，现C合同仅允许detached Track，因此该产品入口没有可成功的正常请求；embedded main ref本已存在于索引0。下一步确认实际产品需求，定义可用入口及对象／library donor归属，再复用适用的C owner。严格索引、请求局部参数、隐式session收尾和删除多余newUndoRecord只是边界清理，不能代表功能完成；不以改报UNSUPPORTED结案，也不放宽已核定的attached拒绝。

   后续针对变化验证重复键、嵌套诱饵、错误类型、边界、Unicode和实际状态；写入验证未提供字段保持及宿主本来支持的history。样例主组可能为空，音符场景通过实际计数选择有内容的Ref。更新tools/list及文档，使工具说明与真实能力一致。诊断raw入口和JSON-RPC batch/notification规范不混入这批产品修复。

3. **打通已安装声库到实际绑定。**

   当前库存查询有效，但四个便捷绑定RPC只在当前工程主轨寻找donor；这是能力边界，不是未知名称拒绝的实现错误。静态调查已定位宿主从注册版本生成descriptor的producer，尚未实际调用；继续核可调用前置、完整七字段和所有权，再用受控原生观察验证。已有descriptor lookup接收descriptor，不能当生成器使用；静态发现不表示安装条目绑定入口已实现。

   设计明确的安装条目/版本选择入口及同名歧义规则，复用已验证数据库setter；保持现有donor入口含义。对Teto、AVER、Mai分别在没有同名donor的测试工程验证绑定、七字段及继承读回、no-op、undo/redo、正常计算就绪和恢复。不存在或未就绪返回真实错误，不从在线目录补造库存，不修改授权状态。此批静态调查可与第2批剩余实现并行，宿主验证仍串行执行。

4. **验证模型与回调生命周期。**

   token代际、free及正常工程重载已有证据；新增重点是底层对象删除后的weak wrapper。先核官方weak-target处理，再覆盖Note、Track及嵌入Mixer/Ref的删除→旧token接收者/参数→undo→redo→重新获取。旧token不得误指替代对象；C裸指针仍遵守删除后重新查询的合同。

   增加显式session中C、bridge和legacy混合写入/拒绝/finish/end，核通知、undo分组、异常后的环境重建和callback epoch。回调补嵌套容器及模型参数的持有/释放、非空队列和待执行timer时的工程重载、新session再次使用。保留原固定nil返回合同；同步返回逻辑与yield另在第7批定义。

5. **扩大结构化写入与宿主目录的实际覆盖。**

   第一组做bridge的FX嵌套改值和有效scale改值。完整FX C v2已经实测，不重复当作未实现功能；新证据应覆盖bridge输入到实际变化的链路、无关字段保持和非法字典。FX验证undo/redo；scale遵守官方非undo行为，验证不随无关undo回退并显式恢复，不能人为要求新增撤销。

   随后从369项目录按业务族选择尚无适用动态证据的方法，先处理模型读写及SVCopilot实际需要的方法，再处理UI。更新现有验收总表，逐项记录静态结论、实际可调用输入、有效副作用、所有权、错误和缺口。共用闭包证据复用，消费者仍须核接线与特有语义；不按方法数堆重复测试，也不把整个目录改标“已实机通过”。

6. **完成三库实际计算、音频与客户端业务链。**

   先基于第3批做最小闭环：查询注册条目→绑定→写入少量音符/歌词→计算就绪→读取真实F0→调整声学参数→读回及撤销恢复。三库分别验证；未就绪与无声样本按真实合同表达。

   同时调查宿主的渲染或音频取得入口，再确定自动化音频验收路径。当前受控AudioSource初始化和真实F0不等于波形导出已实现。取得验证过的路径后，检查短片段的采样率、时长、有限样本、非静音及停止/释放，不以“函数返回成功”判定有音频。设备初始化、可听播放与离线渲染分别记录范围。正常启动就绪的观察与必要部署合并，避免为账户前提反复重启。

7. **处理UI、复杂回调和其它独立core。**

   对modal/widget/clipboard、需要业务返回值的callback、yield及未实际调用core列出具体消费者和前置条件。先核调用、完成、取消/关闭和owner释放路径，证明可零人工收尾后才执行。全程使用已验证宿主方法，不使用模拟点击/键盘。没有可验证自动化路径的项保留明确未支持结论；若需要协议扩展，先定义返回值、取消、错误和寿命，再实现与实机验收。

执行安排：第1批及第2批的tune／pitch、六读取、九控制和mixer子包已完成，下一步推进第2批shared scalar／track name边界与main_ref产品合同，并继续第3批descriptor producer的受控验证；第4批的纯验证可复用当前已验证产物。第3、4批形成稳定基础后做第5、6批，第7批按业务需求和可自动完成的条件推进。所有宿主修改测试串行执行，同一进程同一时刻只有一个操作owner。

每批完成条件统一为：目标源码/合同可审查；相关离线边界和构建通过；部署匹配产物；实际C或官方独立读回与预期一致；宿主支持的撤销/重做完成；测试副本与源文件保持、模型恢复、session与临时owner收尾；原始记录独立复算；现有总表与会话记录更新。部署前合并已就绪改动，通常每个产品交付批次一次必要重启；纯文档、静态调查和适用性复核不触发重启。

当前下一交付是第2批剩余产品RPC，第3批继续从已定位producer推进实际调用。第4至7批及其它未完成项目保持开放；已完成范围以对应实机与独立复算记录为准。
