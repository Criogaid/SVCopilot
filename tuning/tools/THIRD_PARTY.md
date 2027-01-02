# tools/ 参考的第三方脚本

- `lua/bake.lua` 参考 [chichiRetro 的 BakeAIPitch.js](https://github.com/chichiRetro/svp2cevio/blob/eea831743292c344cbaa3202234caa44d144f5d7/scripts/BakeAIPitch.js)，按同步 Lua 接口重新实现。保留先取样再写、扣除移调和转换副本语义，改为指定目标、旧值保护和逐音取样检查。MIT，Copyright (c) 2026 chichiRetro。
- `boundary.py` 和 `lua/notes.lua` 的相邻音检查思路来自 [スズモフ的 SetConsonantPhonemeDuration.js](https://github.com/suzumooof/synthv-suzu-scripts/blob/a988863efc04e99498c23ba0d4fec257734684f8/dist/editNote/SetConsonantPhonemeDuration.js)。使用本项目的音素槽编辑方式，不搬用 SV1 的 dur 数组算法。MIT，Copyright (c) 2020 スズモフ。
- [Dannyu NDos 的 MandarinTweaks.js](https://github.com/DannyuNDos/SynthV2-Mandarin-Tweaks/blob/d13fb11bba56b51abe992bfc329a451347c9f3f21a59528b224d4da0ba0fc322/MandarinTweaks.js) 是 [GPL-3.0](https://github.com/DannyuNDos/SynthV2-Mandarin-Tweaks/blob/d13fb11bba56b51abe992bfc329a451347c9f3f21a59528b224d4da0ba0fc322/LICENSE) 的侧栏脚本。只参考介音辨析任务。这里用独立的逐槽选择和有限音节拆分，保留原声母和韵尾。原面板、源码、整套正则规则及延时回调均未引入。

## MIT License

适用于 BakeAIPitch.js（Copyright (c) 2026 chichiRetro）和 SetConsonantPhonemeDuration.js（Copyright (c) 2020 スズモフ）。

```text
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
