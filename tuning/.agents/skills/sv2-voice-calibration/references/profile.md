# 共享档案协议 v2

## 两个位置

- 共享：`output/_voice-calibration/B0001/profile-000001.json`。每个声库身份一个目录。只存身份、试听账、简短听感、参数响应及证据索引。按 UTF-8 读写；不要将声库文件、歌词、样音、逐帧数组或歌曲专属设置放在这里。此目录在本机，不随技能分发。
- 本曲：`output/<歌曲>/work/voice-calibration/`。保留窗口、渲染清单、采集、参数前后值、原始统计与图。每首歌记录实际使用的 `档案相对路径#响应ID`，例如 `output/_voice-calibration/B0001/profile-000003.json#R01`。路径相对 `tuning/`，不能用会随时间改变的“最新版”作证据。工程和既有文件不覆盖。

## 查找与版本

1. 目录不存在即无档案。存在时从 `tuning/` 运行 `rg --files --no-ignore -g 'profile-*.json' output/_voice-calibration`。按目录取最高六位修订号，核对 JSON 内 `schema`、`bankId`、`revision`、`previous` 和 `bank`。仅接受非示例、同一身份、连续无分叉的档案。缺页、损坏、新版协议不识别或同身份多目录时停止写入和试听，勿退回旧余额。
2. 身份取已核实的 `sv_list_singers.installed[]` 中 `name/version/backendType` 原值，版本保留字符串。目录名不是身份。同名不同版本或后端另建档，不继承预测。新建前查全目录，分配未用的 `B` 加四位编号。只读任务不分配。
3. 新修订完整继承已用额度和历史记录；追加新文件，首版 `previous:null`，其后指向上一版文件名。写前重新核对最新修订和目标文件不存在，写后重读。一次只允许一个写者，发现竞争或中断先停。已经引用旧版的歌曲仍可用其数据复核，**额度始终查最新账**。
4. 复用还要匹配 SV2 版本与声库代际、有效语种、模式与继承、预设、基准和曲线、Sing/Rap、Expression Pad、Retake、调音、音区、元音及邻接、测量方法与处理链。按目标补查整组辅音、词典和 Unison。影响结论的条件改变或无法确认，先在本曲重测，不重开试听。组轴、局部和不同音素槽不可互代。
5. v1 只读兼容：原状态、片段和已扣额度原样继承，获准追加时新修订用 v2，`previous` 仍指向原末版。旧 `measured_only` 即使为 0 也不改成 `deferred`；旧预扣或锁定账缺少 v2 的 `batch` 不补造，不恢复试听。状态不明拒绝输入。

首档的最小结构如下。尖括号和编号必须替换为核实值。只在授权且确认该身份从未建档后创建；`new` 表示未消费，不表示已经获准输入音频。

```json
{
  "schema": "sv2-voice-calibration/v2", "example": false,
  "bankId": "B0001", "revision": 1, "previous": null,
  "bank": {"name": "<name>", "version": "<version>", "backendType": "<backendType>"},
  "listening": {"state": "new", "usedMs": 0, "clips": [], "anchors": []},
  "responses": []
}
```

## 试听记账

先比对全链，不能通过新建目录、降版、换歌、换语种、重开宿主或压缩上下文重新获得额度。允许追加不改变状态与账目的纯测量修订。状态变更只允许下表：

| 当前 `listening.state` | 进入条件与下一步 |
|---|---|
| `new` | 未消费。首次校准可转 `reserved`；暂缺素材、能力或本次不使用音频转 `deferred`；明确永久禁用转 `measured_only`。 |
| `deferred` | 仍为 0，普通任务只测量。仅当用户后来明确要求补做首次试听、全链证明从未预扣且材料齐备，才转 `reserved`；也可按明确要求永久转 `measured_only`。 |
| `reserved` | 全部片段已一次预扣。只有完成预扣的当前连续操作可发出该批一次。完成后转 `locked`；中断、重入或不确定时也按已消费锁定，不补发。 |
| `locked` | 终态。保留预扣、片段与实际取得的听感，即使不足 20 秒也不再发。 |
| `measured_only` | 终态。仅数值校准，不能恢复试听。 |

`new/deferred/measured_only` 必须是 `usedMs:0`、`clips:[]`、`anchors:[]`。暂缓或永久禁用在本曲记录原因。`reserved/locked` 保留非空的预扣清单和相同的 `usedMs`。只有锁定后可以记录有依据的模型听感；无证据留空。用户的文字反馈另记来源。

1. 在本曲 `work/voice-calibration/` 先保存唯一的本次清单，列出所有 `bankId`、预扣修订号、各段唯一 `id`、证据路径、最终提交文件的正整数 `frames` 与 `sampleRate`。每段向上取整 `ceil(1000 × frames / sampleRate)` 后累加，包含留白、重复和 A/B。禁止变速或叠放规避额度；本地分析和用户自行试听不计。
2. 核对各库 `usedMs` 与其片段和一致，且各库及本次全部片段均 ≤ 20000 ms。例如两库各 12 秒不能一起发送。为每库追加 `reserved` 修订，`listening.batch` 指向同一清单。全部重读匹配后才发。清单丢失、部分写入、出现其他写者或额度不明则不发，已预扣不退。
3. 另存 `locked`，保留清单和扣账，按片段写 `anchors`（编号、片段、比较对象、观察、把握与来源）。有中断则记录已确认部分及不确定处，不把预扣毫秒冒充实际听过的时长。

## 结果如何共享

按[虚构示例](example.json)组织字段，不能把样例放进真实检索目录。每个响应有稳定 `id`，指向一组固定条件与实验。`responses[].anchors` 只能引用同档 `listening.anchors[].id`，没有匹配听感就用空数组。新测点或结论更改要新修订；记录替代或否定原因。缺失数据用 `null` 并说明原因，不写 NaN、无穷或假零。证据路径必须指向真实的本地记录；失去证据的条目降为待复核。

**整套扫描的登记方式。** `tools.voice_sweep` 加 `tools.audio.voice_response`（用法见 [音频分析脚本](../../../../docs/audio-analysis.md#voice_response声库对参数的反应)）一次测完全部参数，在 `responses` 里登记成一条，加 `"form": "sweep"`：

- 共用的 `conditions`、`limitsOfUse` 和 `report` 只写一次，`baseline` 与 `misheard` 照抄工具输出。
- `userRemarks` 放用户对这位歌手某项设置的原话，写明日期、数值和歌名。没有原话就不写，不要转述。
- `rows` 照抄工具的 `responses`，每行加一个 `id`，如 `tension`、`Powerful.timbre`，引用时写 `档案相对路径#R01/tension`。曲线与组级字段的变化一致时只留组级一行，在 `limitsOfUse` 说明。
- 可信度按指标给。`holdout` 为 `[幅度在容差内, 方向一致, 检查次数]`：全部在容差内的指标才算 `validated`，写进该行的 `validated`；其余只是 `observed`，方向一致也只能当方向用。没有留出句的行（单独的轴、曲线）全部按 `observed`。
- `combined` 照抄工具的 `combined.score`，另把没通过的叠加列成 `combined.misses`，每条写 `parts`、`register` 和这些指标的预测与实测。通过的不逐条登记，按各项之和估计。
- 换音区或补测后重登一条新 `id`。旧条目只留 `id`、`supersededBy`、`see`（旧修订里的完整数据，如 `profile-000002.json#R01`）和原因，不重复抄整张表。

| 状态 | 可复用范围 |
|---|---|
| `observed` | 一句或少数测点，只能提出局部候选 |
| `validated` | 同条件的独立留出句通过，限已测范围；换歌仍先试代表句 |
| `inconclusive` | 变化未超过波动、比较条件不同或有效帧不足，不用于预测 |
| `rejected` | 方向翻转、独立验证失败或保护项受损，保留反例。用户仅否定感知解释时撤回 `interpretation`，不改写原始读数。 |

已验证的是具体声学响应，不是情感标签。跨曲读取时只摘匹配行和风险；对照、学习或策划时只有读取权。没有可用条目时返回缺项及下一次可测动作，不伪造引用。无歌曲工程的单独校准也要在 `output/` 下单独建本次素材的工作目录，共享区只放摘要。
