# 歌声听审的证据与候选模型

模型可提出复查线索。定位音符用工程和音素表，判断波形是否变化用[乐句核验](phrase-review.md)，评价唱法用[只读听审](../.agents/skills/sv2-phrase-critique/SKILL.md)。尚未接入自动听审。

## 已做的小样试验

本机 agy 1.5.32，Gemini 4 Carbon (Medium)。每题独立会话，只用 `read_file` 读取匿名 WAV，询问开头歌词、相同或增益或演唱差异、位置，允许不确定。未告知歌词、歌名和改动。下表是当时记录，临时样本已清理。原材料在本地 `output/kagiri-full/loop/r78/`，不随仓库分发。

- `base_主唱·副歌.wav` 和 `final_主唱·副歌.wav` 取工程 64–69 秒，另取 final 的 162–167 秒。原始双声道 48 kHz、24 位。试验按每三个采样帧混合平均成单声道 16 kHz，按各段 RMS 匹配后统一留峰值余量，转 16 位。每题为 A 五秒、静音一秒、B 五秒。这种处理不能检验立体声，也不能把 RMS 匹配当作严格的感知等响。
- 可复用的英文提问为 “Listen to A and B independently. Transcribe the opening words in the original language. Are the clips identical, different only in gain, different in performance, or uncertain? Give the affected word, time within each clip and direction if audible. Say unavailable if you received no audio.”

| 样本 | 观察 | 能得出的结论 |
|---|---|---|
| 64 秒处基线和定稿，正反各一次 | 两次都写对「くすんでしまったの灰色に…」，均不确定差异，猜的歌名不同 | 能识别这句歌词。缺少人耳真值，不计为漏检 |
| 162 秒处同一片段重复，PCM 已核对一致 | 首次超时，重跑称 A 更响，开头听写也错 | 存在误报 |
| 同段 B 乘 0.25，约 −12 dB | 判断只有增益变化，A 更响 | 这一题方向正确 |
| 64 秒处定稿，局部 2.960–3.235 秒降到 5%，两端各 10 ms 渐变 | B 被削弱时指出「才能」变轻，估计 3.1–3.8 秒。换到 A 被削弱时答不确定 | 命中词一次，边界不准且换序不稳定。人为改电平不能证明能听出唱法差异 |

另用 880、440、880 Hz 三个半秒纯音，中间各停半秒。Medium 超时前的部分回答和 Low 的完整回答均未说对顺序。样本很少，不能据此排名或推算泛化准确率。

## 待测候选

下列链接供后续选型，公开权重不保证本机可运行。未实测的模型不作为工作流依赖。

| 要回答的问题 | 候选与入口 | 先验证什么 |
|---|---|---|
| 现有客户端能否稳定比较短句 | agy 的 Gemini 4 Neon、Carbon；[Gemini API](https://ai.google.dev/gemini-api/docs/audio) | 先校验实际音频通道。客户端型号不假定等于公开 API 型号 |
| 不同厂商是否犯同样的错 | [Qwen3.8-Omni-Flash](https://www.alibabacloud.com/help/en/model-studio/qwen3-8-omni-flash)、[GPT-Audio-1.5](https://developers.openai.com/api/docs/models/gpt-audio-1.5)、[Qwen3-Omni](https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct) | 无歌词听写、同样本误报和顺序偏差 |
| 合成歌声哪里不自然 | [VocalCritic](https://github.com/opendilab/VocalCritic) 和[权重](https://huggingface.co/xiaoyi1734/Multimodal-Reaction-Model) | 日语点评能否定位到具体字，理由能否经对照复核 |
| 能否筛出值得复听的段落 | [SingMOS-Pro](https://github.com/South-Twilight/SingMOS)、[预测器](https://github.com/South-Twilight/SingMOS-Predictor) | 单人声自然度预测与人工偏好是否一致。分数不直接选版 |
| 能否解释整段递进与声部关系 | [MOSS-Music Instruct](https://huggingface.co/OpenMOSS-Team/MOSS-Music-8B-Instruct)、[Thinking](https://huggingface.co/OpenMOSS-Team/MOSS-Music-8B-Thinking)、[Music Flamingo](https://huggingface.co/nvidia/music-flamingo-2601-hf) | 同句人声与总混的归因，以及跨副歌表现。16 GiB 显存需先核对权重、运行余量与量化支持 |

## 后续怎样公平比较

参考 [MusicListenBench](https://arxiv.org/abs/2611.29375) 对目标变化和无关变化的区分。先固定问题和答案，再随机编号。相同 PCM 检查误报，整体增益检验方向，局部修改检验位置。另做只改变背景、演唱保持的样本，区分「声音变了」和「唱法变了」。真实演唱的审美题另收人工偏好。

按歌曲和声部分开留样。每题独立换序，记录模型版本、输入格式、提示、答案、超时及重试。分别报告有效题数、误报数、词与方向同时命中数、换序一致数、弃答数。超时单列，别只保留成功的一次。使用外部服务前核对素材授权与传输范围。
