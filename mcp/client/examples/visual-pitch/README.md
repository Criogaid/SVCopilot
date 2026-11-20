# 用中文改选区的音高

在 SynthV 的钢琴卷帘里进入一个人声组，选中同一句里的三个音符。AI 可以给最后一个音加下滑，也可以给第一个音加上滑。保持选区，继续说“浅一点”或“晚一点开始”，工具会从当前控件读出深度和跨度，直接修改同一条曲线。每次编辑都返回一张 PNG。

## 看一遍实机结果

下面三次编辑发生在同一个 Synthesizer V Studio 2 Pro 2.3.0 合成工程中。横轴从工程开头的第 0 拍开始计数，一个四分音符为一拍。音符虚线表示标称音高，包含音符微调和引用移调。彩色标记与连线展示 PitchControl 控件形状。

| 对 AI 说 | 实机读回时能看到什么 |
|---|---|
| “把最后一个音的尾部轻轻往下收。” | 最后一个音占第 5–7 拍，从第 6.5 拍开始下滑，末端低 40 音分。[第一张图](host/01-tail.png) |
| “再晚一点开始，幅度减半。” | 橙线是刚才的尾音。蓝线从第 6.75 拍开始，落到 −20 音分。两张图的坐标范围相同。[第二张图](host/02-later-shallower.png) |
| “给第一个音加一个短的上滑起音。” | 看左端第 2–2.2 拍，起音从 −50 音分升至本音。上方全句图还可以看到中间的既有控件和第 7 拍的尾音。[第三张图](host/03-scoop.png) |

![同一条尾音控件的前后对照](host/02-later-shallower.png)

“轻轻”的默认值为 40 音分，跨度为音符时长的四分之一。也可以说“最后一个音下滑 30 音分，占音符最后三分之一”。第二轮演示把剩余跨度也减半，滑音的结束位置仍在音符末端。默认起音上滑占首音时长的五分之一。[手势参数](../../src/visual-pitch/gesture.ts)

## 在自己的选区里使用

1. 准备 Windows、Node.js 22 或以上版本、支持 MCP 图片结果的 AI 客户端，以及启用了本机直连接口的 Synthesizer V Studio 2 Pro。本例使用的接口地址是 `http://127.0.0.1:28765/mcp`。
2. 在 SV2 仓库根目录打开 PowerShell。首次安装会执行项目的构建脚本。

   ```powershell
   npm --prefix mcp/client ci
   (Resolve-Path mcp/client/dist/visual-pitch/mcp.js).Path
   ```

3. 在 AI 客户端的 MCP 设置里添加 stdio 服务，名称填 `svcopilot-visual-pitch`，命令填 `node`，参数填上一步打印的完整文件路径。保存并重新连接后，工具列表会出现 `edit_selected_pitch`。
4. 打开 SynthV 工程，双击人声组进入钢琴卷帘。选中三个音符，让最后一个音留出明显的尾部。保持选区，在 AI 对话里依次发送上表的三句话。每次等待新的图片后再发下一句。
5. 对比第二张图下半部，橙色菱形标出修改前的控件点，蓝色圆点标出修改后的控件点。第三张图的下半部会切到首音。想换一个深度或时长，可以直接在下一句里指定音分数或占音符的比例。

这个入口发布一个音乐工具。AI 根据中文上下文决定手势和参数，写入后从宿主重新读取音符和控件。从仓库根目录运行 `node mcp/client/dist/visual-pitch/mcp.js` 即可启动同一个 stdio 入口，等待客户端请求。

## 复现同一句旋律的三张图

以下命令从 SV2 仓库根目录运行。两种演示共用一份四音符夹具，选择其中的第 1、3、4 个音。第 2 个音留在选区外，第 3 个音预先有一条短曲线。[合成旋律](../../tools/lib/visual-pitch-phrase.mjs)

**离线夹具**使用本地 Lua 5.4 执行注册的宿主程序。把 `LUA_BIN` 指向自己的 Lua 5.4 可执行文件。

```powershell
$env:LUA_BIN = Join-Path $env:APPDATA "Dreamtonics/Synthesizer V Studio 2/scripts/SynthVCopilotResearch/unsafe-experiment/lua.exe"
node mcp/client/tools/visual-pitch-demo.mjs --offline mcp/client/tools/out/visual-pitch/offline
```

**串行实机**使用本机现有的 owned-host launcher。结束当前 SynthV 工程会话后运行，launcher 会核对没有其他宿主，启动专用空白工程，完成后回收所持进程。演示在合成组中通过实际 stdio MCP 入口执行三个动作，随后删除该组并读回清理结果。

```powershell
& ./.venv/Scripts/python.exe -X utf8 mcp/client/tools/direct-host-session.py --host-session-dir mcp/tools -- node mcp/client/tools/visual-pitch-demo.mjs --owned mcp/client/tools/out/visual-pitch/host
```

每次运行在指定目录写入三张 PNG 和一份 `readback.json`。记录包含目标音符、控件 ID、编辑前后的点和同组其他控件的核对结果。可打开本次交付的[实机读回记录](host/readback.json)和[离线夹具读回记录](offline/readback.json)。离线的[第一张](offline/01-tail.png)、[第二张](offline/02-later-shallower.png)和[第三张](offline/03-scoop.png)也可以直接查看。
