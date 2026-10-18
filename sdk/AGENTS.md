# NATIVE C SDK

## OVERVIEW
Owns the shared C ABI, host-independent JSON core, live host implementation and standalone offline mock. Host-specific ABI guidance is in `backend/live/AGENTS.md`.

## WHERE TO LOOK
| Task | Path | Notes |
| --- | --- | --- |
| Public contracts | `include/sv_sdk.h`, `include/sv_mock.h`, `include/sv_rpc_dispatcher.h` | Opaque C handles, errors, units and public data structures |
| Shared JSON boundaries | `core/sv_rpc_scalar.c`, `core/sv_bridge_json.c`, `core/sv_bridge_json.h` | Wire validation/serialization and authoritative bridge limits |
| Live backend ownership | `backend/live/AGENTS.md` | Access, transactions, thunks and legacy RPC |
| Mock model and bridge | `backend/mock/sv_mock.c`, `backend/mock/sv_mock_bridge.c` | Offline model and explicit supported method table |
| Mock HTTP transport | `backend/mock/server.py` | Python standard-library, single-threaded loopback server |
| Build and exports | `build_sdk.bat`, `sv_mock.def`, `gen_mock_def.py` | Libraries/DLL under `lib/`; live exports belong to `../adapter/dwmapi.def` |
| Offline verification | `tests/test_mock.c`, `tests/run_native_regressions.py` | Includes native boundary executables, harness and mock HTTP tests |
| Shared conformance | `tests/test_conformance.py` | Supported-subset calls on both backends, not universal host parity |
| Live test infrastructure | `tests/test_bridge_live.py`, `tests/test_bridge_live_harness.py` | Exact PID, DLL hash check, bounded survival and evidence reports |
| Wire documentation | `../docs/BRIDGE_JSON.md` | Contract details and coverage limitations |

## CONVENTIONS
- Keep `include/` and `core/` free of host addresses, native headers and raw memory access. `../tools/check_re_free.py` checks this lexical boundary.
- Public headers remain pure C with C++ linkage guards; mock-only factories stay in `include/sv_mock.h`.
- Divide C/C++ by failure mode: transaction cleanup invariants belong in the private C++ RAII slice; contracts, C FFI and cleanup-free reads stay C.
- Use the existing separate MinGW GCC/G++ build. The C++ slice uses C++20 with `-fno-exceptions -fno-rtti` and no C++ runtime allocation; this does not provide MSVC-host exception unwinding compatibility.
- Extend the shared JSON owner for endpoints shared by mock/live. Do not duplicate wire limits or silently apply the stricter bridge contract to unrelated legacy RPCs.
- The mock bridge method table defines its supported subset. Mock reset invalidates handles; freeing a bridge handle does not free the model allocation.
- A public ABI change reaches both backends, DLL export definitions, bindings, tests and contract documentation. Do not treat a compiled symbol as proof of a working live implementation.
- `third_party/yyjson/` is vendored code; keep project behavior in the JSON adapters rather than patching the vendor for local rules.

## VERIFICATION
Commands below run from the repository root after building the SDK with the root instructions.

```bash
python -X utf8 sdk/tests/run_native_regressions.py
python -X utf8 sdk/backend/mock/server.py --port 28766
```

- `tests/test_bridge_live.py`, `tests/test_conformance.py` and `tests/test_sdk_*_live.py` use `--pid <exact-host-pid>`. Read each suite's fixture prerequisites: `tests/test_sdk_scalars_live.py` requires an empty single-track project; the offset suite instead needs an existing reference whose offsets differ from its test values.
- The bridge suite needs an existing note in the first main group, or an empty single-main-group project where it creates/removes a note. The sample's first main group is empty while its notes live in extra references; use the empty fixture for this suite, not a patched sample.
- Live runners check installed/local DLL hashes and record calls, failure/cleanup state and bounded survival under `../captures/`. They do not rebuild or deploy automatically.
- Shared conformance does not prove undo, synthesis, FX or visual repaint equivalence. Use the applicable live-only suite and verify restoration.
- `tests/verify_parity.py` is a legacy aggregate, not the acceptance authority: its voice gate uses `sv_set_voice` with a singer URI, while the live API separates descriptor binding from acoustic writes. It also leaves note mutations behind. Do not weaken the production contract to make that gate pass.

## ANTI-PATTERNS
- Never introduce C++ standard-library dependencies into public C headers.
- Do not add mock fallbacks to the live path, or claim live support from successful mock tests.
- Do not invoke destructive live/legacy tests through indiscriminate test discovery; choose an explicit runner and disposable host state.
