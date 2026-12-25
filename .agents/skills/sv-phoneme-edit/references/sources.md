# 发音操作出处

[スズモフ的 SetConsonantPhonemeDuration.js](https://github.com/suzumooof/synthv-suzu-scripts/blob/a988863efc04e99498c23ba0d4fec257734684f8/dist/editNote/SetConsonantPhonemeDuration.js) 提供相邻音的检查思路。本技能在 SV2 读取合成时间和 `getAttributes().phonemes` 逐槽设置，核对 `leftOffset`、`strength`、目标及相邻音；不使用旧版时长倍率。

## SetConsonantPhonemeDuration.js 许可

```text
MIT License

Copyright (c) 2020 スズモフ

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
