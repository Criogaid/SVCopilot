# SV2 pitch editing

- Follow the user workflow in `client/examples/visual-pitch/README.md`. The AI calls the Node application over stdio. The application reads and edits the selection through the SynthV service over loopback HTTP.
- Draw control shapes from host read-back. Keep the project's beat coordinates distinct from group-local positions, and label computed pitch separately when used.
- Revisions update the same gesture using its observed control points. Preserve unrelated notes and controls. Use the fixed musical operations and the existing host transaction semantics.
- Run offline tests with `npm --prefix client test`. Set `LUA_BIN` to a Lua 5.4 executable when it is outside PATH. The client guide documents the official API test data.
- Use the owned-host launcher in `tools/` and a disposable fixture for serial live checks. Avoid mouse or keyboard automation and preserve user projects and sessions.
