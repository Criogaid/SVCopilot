# SynthV 宿主 MCP 服务

`server/` 是 Synthesizer V Studio 2 Pro（已核对 `2.3.1.0`）的进程内 Streamable HTTP MCP 服务，监听 `http://127.0.0.1:28765/mcp`，提供 `sv_host_info`、`sv_project_overview`、`sv_check_project`、`sv_eval`、`sv_list_singers`、`sv_set_singer` 和 `sv_vocal_mode_inheritance`、`sv_save_project`。

`sv_save_project` 调用宿主自己的 `Document::save`（与菜单 File > Save 相同，含最近文件列表与“未保存”标记的更新）。带 `path` 时先把工程的文件路径换成该绝对 `.svp` 路径（与宿主 Save As 回调相同），再调用同一个保存函数。保存前拒绝相对路径、非 `.svp`、不存在的目录、宿主恢复目录，以及未带 `overwrite=true` 时覆盖当前文件以外的已有文件；保存后按目标文件的修改时间判断宿主是否写出，未写出时恢复原路径并报错（宿主可能另外弹出自己的 “Save Failed” 提示）。

`sv_eval` 的脚本环境额外提供 `SVMCP.setVocalModeInherited(ref, inherited)`：脚本成功返回后，包装脚本（`lua/eval_wrapper.lua`）把请求换算成当时的 (轨道, 组) 下标，写到结果文件旁的 `.act` 文件；DLL 在同一次界面线程调用里用 `sv_voice_apply_deferred_inheritance` 原生执行。执行前先校验全部请求，写入时不新开撤销记录，并入脚本的撤销步骤。

## 构建与检查

将 x64 MinGW GCC 和 Python 3 加入 `PATH`，在仓库根目录运行：

```powershell
cmd /c "cd server && build.bat"
python -X utf8 server/tests/test_mcp.py
```

构建产物为 `server/dwmapi.dll`。离线检查会启动假宿主验证 MCP 握手、工具目录、版本校验与错误处理；运行前请确保 `127.0.0.1:28765` 端口空闲。

## 实机检查与文档

- 串行实机检查（需先关闭现有 SynthV 进程）：`python -X utf8 server/tests/live_check.py`
- 官方 `SV.*` Lua API 速查：[../docs/sv-lua-api.md](../docs/sv-lua-api.md)
