---
name: sv2-lyrics
description: Use for Japanese songwriting, fitting lyrics to a SynthV melody, counting morae, checking kana readings and note underlay, or adapting a lyric for another language.
---

# 日语作词、填词和核词

拿到旋律、文本或音符快照后，按请求交可唱歌词、逐句落字表或只读差异报告。翻唱默认保留授权歌词和原语种。核词到指出位置与候选解释为止。写入另走[工程编辑](../sv2-project-edit/SKILL.md)。

## 先确定读法和时值

1. 用歌曲、版本、段名、遍次、角色、轨名与引用位置定位。官词决定文字，实际演唱决定缩约和延长，谱面决定现有容纳空间。保留原文、假名读法、实际音素三列。遇到熟字训、专名、当て字、英文插句或方言，按该版本逐词标读，不让字典默认读音覆盖演唱。
2. 先按**モーラ（音拍）**分词，再分音符。きょ 是一拍，きょう 是两拍，きっと 是三拍。っ 留闭塞位置，ん 先留一拍，ー 或实际长元音保留延续。拗音的小假名和前字一起。音拍可以合唱在一颗音符上，长元音也可以跨几颗音，不能用字符数等于音符数验收。
3. 记录句法切分、词的重拍、旋律顶点、延长的元音、换气和下一声部抢入处。は／へ／を 先看在句中是否作助词，再核对实际 `w a`／`e`／`o`。例如「はなは」只把最后一拍读成 わ。把词头、元音核、闭塞和拍点分别标出来。日语高低重音是听辨线索，旋律可以改变音高走向。
4. 同词重复、轮唱、问答分别按本次引用对齐。先听独唱能否辨词，再听叠唱有没有把字头盖掉。已确定是音素问题转[日语发音](../sv2-phoneme-edit/SKILL.md)，参考轨与 LRC 时钟不稳转[素材对齐](../sv2-cover-prep/SKILL.md)。

## 实际核对

命令从仓库根运行，使用[工程采集](../sv2-project-build/SKILL.md)的分组 JSON。先做清单，再只对需要核对的句子提供人工目标。工具不读写宿主。

```sh
python -X utf8 .agents/skills/sv2-lyrics/scripts/kana.py --text "きょうは きっと はれ"
python -X utf8 .agents/skills/sv2-lyrics/scripts/kana.py groups.json --out inventory.json
python -X utf8 .agents/skills/sv2-lyrics/scripts/kana.py groups.json --expect readings.json --out check.json
```

第一条得到 8 拍。第二条列出各遍的原词、工程起点、逐音音拍和待确认索引。第三条的 `readings.json` 是数组，从清单原样取 `track,id,offset`，补入目标假名。可选 `underlay` 为每个音拍对应的组内音符序号，从 1 开始。可选 `readings` 按序号提供某音的已核读法。

```json
[{"track":"Lead","id":"当前组 UUID","offset":705600000,"reading":"きっとはれ","underlay":[1,1,2,3,4]}]
```

`match` 只说明指定的文本与可选落字相符。相同读法落错音报 `shifted`，读法不同报 `mismatch`，遇到未解读的覆盖、汉字、外语或多音节推进记号报 `review`。有后三项退出 1，输入有误退出 2。无对照时只列清单。工具按常见组合分小假名，特殊拉腔和缩约需人工核对。连音 `-` 与吸气 `br` 保留事件，不计新词。组首和吸气后的 `-` 缺少可承接的发音，列为待查。书写的长音和分写元音先保留差异。

原创、改词、韵脚、叙事、国风与中文倒字见[创作和修订](references/writing.md)。交付标明每处改词的理由、影响的韵脚与相邻句；写明独唱、带伴奏和读稿三项中实际完成了哪几项。
