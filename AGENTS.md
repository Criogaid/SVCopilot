# SV2 Host MCP Server

- `server/` provides the in-process Streamable HTTP MCP server for Synthesizer V Studio 2 Pro (`2.3.1.0`) at `http://127.0.0.1:28765/mcp` (`sv_host_info`, `sv_project_overview`, `sv_eval`, `sv_list_singers`, `sv_set_singer`).
- When writing `sv_eval` Lua scripts, follow `docs/sv-lua-api.md`: keep group-local coordinates distinct from project offsets, call `SV:getProject():newUndoRecord()` before mutations, return JSON-encodable values, and do not use async callbacks (`SV:setTimeout`, `*Async`).
- Build `server/dwmapi.dll` with `cmd /c "cd server && build.bat"` and run offline protocol tests with `python -X utf8 server/tests/test_mcp.py`.
- Use `tools/host_session.py` (`python -X utf8 server/tests/live_check.py`) for serial live checks. Only operate on the owned host process; avoid UI automation and never disturb existing user SynthV sessions or projects.
- After a SynthV upgrade, use `.agents/skills/sv2-host-upgrade/SKILL.md` and `python -X utf8 tools/reverify_host.py`.
