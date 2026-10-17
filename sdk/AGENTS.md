# NATIVE C SDK

## OVERVIEW
Maintains the unified C API contracts, in-process live engine implementations, and standalone offline mock simulation libraries for Synthesizer V Studio 2 Pro.

## WHERE TO LOOK
| Task | Path | Notes |
| --- | --- | --- |
| Public C API contracts | `include/sv_sdk.h` | 70+ functions covering notes, tracks, mixer, timeaxis |
| Standalone Mock API | `include/sv_mock.h` | In-memory mock lifecycle factories & simulated clock |
| Shared JSON boundaries | `core/sv_rpc_scalar.c`, `core/sv_bridge_json.c` | SDK-only scalar RPC and bridge envelopes |
| RE-free gate | `../tools/check_re_free.py` | Public/core lexical boundary checks and self-test |
| Live host implementation | `backend/live/sv_live.c` | Host API validation and orchestration |
| C++ host offset transactions | `backend/live/sv_scalar_setters.cpp` | GUI-thread thunks and scoped session cleanup behind the C ABI |
| Offline Mock implementation | `backend/mock/sv_mock.c` | Pure in-memory simulation without host dependency |
| Build & test script | `build_sdk.bat` | Compiles `libsv_live.a`, `libsv_mock.a`, `sv_mock.dll`, and tests |
| Static libraries | `lib/libsv_live.a`, `lib/libsv_mock.a` | Static C/C++ linking targets |
| Dynamic Mock DLL | `lib/sv_mock.dll` | Standalone DLL for Python `ctypes`, Node `koffi`, Rust FFI |
| Mock DLL export def | `sv_mock.def` | Export symbols for `sv_mock.dll` |
| Offline test suite | `tests/test_mock.c` | End-to-end unit test suite runnable on any machine |

## CONVENTIONS
- Keep `include/sv_sdk.h` clean, pure C (`extern "C"`), with zero mock pollution.
- Offline simulation belongs in `backend/mock/`; its bridge uses the shared JSON core.
- `backend/mock/server.py` serves the mock DLL over single-threaded loopback HTTP.
- `tests/test_conformance.py` runs identical supported-subset calls on mock/live; it does not assert full host parity.
- Build artifacts reside in `lib/` (`libsv_live.a`, `libsv_mock.a`, `sv_mock.dll`).
- Divide C/C++ by failure mode, not by layer: host mutation transaction brackets (an "every exit path must clean up" invariant) live in the C++ slice under RAII; contracts, C-FFI surfaces and cleanup-free reads stay C.
- Use the existing MinGW GCC/G++ mixed build. Do not compile `.c` files as C++.
- C++ stays private: shared C declarations need `extern "C"` guards; keep public ABI and RPC contracts stable.
- The first C++ module uses no exceptions, RTTI or C++ runtime allocation. This does not make MinGW compatible with host MSVC exception unwinding; RAII cleanup is verified for normal/error returns only.

## ANTI-PATTERNS
- Never add filesystem crawling or hardcoded `%APPDATA%` paths; use in-memory models.
- Never introduce C++ standard library dependencies into public C headers.
