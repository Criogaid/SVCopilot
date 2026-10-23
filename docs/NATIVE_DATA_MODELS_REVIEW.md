# 275项方法的数据模型收口审查

2026-10-23，Synthesizer V Studio 2 Pro build131585，固定基址`0x140000000`。静态分析输入为`captures/synthv-unpacked-fixed.exe`，SHA256为`a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3`。

本阶段已完成所选275项非UI方法使用的数据模型提取与逐项审查。交付包含369个模型／接口视图、2107个字段记录，以及参数、结果、接收者转换、嵌套容器、构造／复制／析构、引用所有权、撤销和通知依赖。这里的完成指下表所列静态数据合同范围；52条内部语义未定和明确的接口边界仍保留。没有新增宿主调用、构建、部署、重启或实机通过结论。

主清单为[NATIVE_DATA_MODELS.md](NATIVE_DATA_MODELS.md)，机器可读版本为[NATIVE_DATA_MODELS.json](NATIVE_DATA_MODELS.json)。六个维护模块位于`tools/model_inventory/`。原提取记录的`requires_semantic_review`是当时的候选标记，未被修改；每个方法新增的`reviewed_native_binding`链接实际审查结论、主体地址和接收者ABI。

## 按原要求核对

| 要求 | 完成依据 | 范围与限制 |
| --- | --- | --- |
| 精确275项方法 | 15类的原目录与四份逐方法台账逐项相等，3项computed重叠核查结果一致 | UI、剪贴板及外部Lua执行／yield不在所选目录 |
| 参数、返回值和真实调用主体 | 全部方法记录转换宽度、结果tag、具体invoker／body及接收者路径；内联主体与闭包`+8`环境单元分别处理 | 保留原生行为中的异常、边界及非有限数限制，不声称这些行为均安全 |
| 模型布局及容器 | 原PE字节支撑的字段偏移／宽度、继承调整、动态数组元素和嵌套记录 | 未访问的尾部不命名为字段或padding；最小接口视图不可当作完整`sizeof`或数组步长 |
| 构造、复制、析构和所有权 | Var按实际tag清理；模型wrapper与原对象寿命分开；强／弱控制块、转移和原生释放路径分别记录 | 不推导任意并发、重入或失效对象的安全性 |
| 撤销与通知 | 快照、路径副本、动作及消息载荷有具体所有权证据；保留`Track.setBounced`不记撤销的原行为 | 此轮未新增Ctrl+Z／redo或UI刷新实机验证 |
| 定时器与异步支持 | 环境弱门控、回调载荷、队列插入／消费／释放、控制块均有具体记录 | 延迟销毁结果的队列与真正执行回调的队列已区分；不把排队或超时等同执行成功 |
| computed缓存及来源 | 缓存根、行、note／变体、采样结果，以及后台任务、线程池和发布依赖已连接 | 支持生产者边不表示getter会调度后台工作 |
| 音频所用数据 | 播放会话、流、渲染请求、共享控制、缓存后端、实际DSP缓冲及释放链已记录 | 通过虚表使用的外部实现、OS／数据库内部算法、未调用的导出算法保留接口边界 |

对应的独立需求审查见[independent-final-369-model-requirement-assessment.json](../captures/model-inventory-20261023/independent-final-369-model-requirement-assessment.json)。该报告冻结后，最后补录了音频reference注册路径到24B请求控制块的生产依赖；`B40DA0→B663C0`创建控制块，engine队列保留强引用，reference数组保留弱引用。没有将控制块写成request拥有的子对象。最终依赖图与当前维护源一致，见[369模型关系审查](../captures/model-inventory-20261023/independent-model-link-reachability-review-369.json)：367项经调用模型和支持依赖可达，另2项明确属于独立Lua前端记录，没有未解释的孤立模型。

## 逐方法证据

| 台账 | 方法数 | 适用源码 |
| --- | --- | --- |
| [公共边界及SV](../captures/model-inventory-20261023/shared-33-method-affirmative-ledger.json) | 33 | shared.py |
| [音符、组、引用、retake及computed](../captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json) | 100 | notes.py、computed.py；3项SV参数／结果另与当前shared.py逐项比较 |
| [曲线、TimeAxis及通知](../captures/model-inventory-20261023/curves-notifications-affirmative-completion-ledger.json) | 74 | curves.py、notifications.py |
| [工程、轨道、混音和播放](../captures/model-inventory-20261023/project-positive-completion-matrix.json) | 71 | project.py |

合并去重恰为275项。生成器核对各台账适用模块的源码SHA、每项输入／结果和主体地址；重复审查须一致。曲线台账内较早的其它领域快照仅保留为历史，不覆盖当前公共／音符／工程台账。曲线台账原由只读Python编排产生，没有单独保存生成脚本；其74项实际转移、96个完整函数及37,112字节已由独立需求审查重新比对原PE。

## 这一轮纠正的实质问题

- `env+88`在构造结束前已经悬空，不能作为SV接收者；产品修复使用原生工厂和明确的引用所有权，后续双客户端实机验收已单独通过，见[验收表](CLIENT_HOST_ACCEPTANCE.md)。模型提取本身不替代该运行证据。
- 64B原生METHOD持有者与16B Lua userdata是不同数据模型；模型寿命单元与环境弱标记也不同。
- 组引用的两个64位原始字段、组延迟数组计数／容量、音频会话锁及定时器状态此前缺少明确布局，现按完整消费者补齐。
- 音频缓存后端`+544`是字节数组；reference位图计数是64位；新增856B请求、24B控制块及实际弱引用登记关系。
- 72B音频发布对象及24B队列元素实际负责延迟销毁结果；真正的96B定时回调载荷和144B控制块另行建模。

## 尚未作出的承诺

52条语义未定主要涉及内部字段的产品名称、DSP数值含义和外部生产算法；具体记录仍在各模型的`semantic_unknowns`。例如两个引用字段保留为raw64，不猜成时间戳或指针。最小清理／访问视图明确记录已消费字段和释放协议，不声明未知分配尾部、完整派生类或数据库内部节点都已还原。

独立校验器核对源码／生成文件一致、模型引用、声明尺寸边界、实际字节及逐方法主体关联。其`semantic_completion_proven=false`及清单的旧`completion_proven=false`继续表示工具本身不证明完整二进制语义或运行时正确性；本文件记录的静态范围收口来自逐要求、逐领域的人工审查。

后续Python／TypeScript真实连接的275项正例及275项选定反例均已通过，完整证据及清理边界见[双客户端实机状态](CLIENT_HOST_ACCEPTANCE.md)和[会话状态](SESSION_STATE.md)。Mock尚未对齐，原崩溃首个破坏写入／唯一原因未证实；这些结论与本阶段静态范围审查分开记录。

复现当前清单及结构核查：

```powershell
python -X utf8 tools/generate_native_models.py
python -X utf8 tools/verify_native_models.py --self-test
python -X utf8 tools/verify_native_models.py
```
