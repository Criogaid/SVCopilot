# NATIVE C SDK

## OVERVIEW
Maintains the unified C API contracts, in-process live engine implementations, and standalone offline mock simulation libraries for Synthesizer V Studio 2 Pro.

## WHERE TO LOOK
| Task | Path | Notes |
| --- | --- | --- |
| Public C API contracts | `include/sv_sdk.h` | 70+ functions covering notes, tracks, mixer, timeaxis |
| Standalone Mock API | `include/sv_mock.h` | In-memory mock lifecycle factories & simulated clock |
| Live host implementation | `src/sv_live.c` | Host in-process engine direct C++ dispatch (0x140000000) |
| Offline Mock implementation | `src/sv_mock.c` | Pure in-memory simulation without host dependency |
| Build & test script | `build_sdk.bat` | Compiles `libsv_live.a`, `libsv_mock.a`, `sv_mock.dll`, and tests |
| Static libraries | `lib/libsv_live.a`, `lib/libsv_mock.a` | Static C/C++ linking targets |
| Dynamic Mock DLL | `lib/sv_mock.dll` | Standalone DLL for Python `ctypes`, Node `koffi`, Rust FFI |
| Mock DLL export def | `sv_mock.def` | Export symbols for `sv_mock.dll` |
| Offline test suite | `tests/test_mock.c` | End-to-end unit test suite runnable on any machine |

## CONVENTIONS
- Keep `include/sv_sdk.h` clean, pure C (`extern "C"`), with zero mock pollution.
- All offline simulation logic belongs strictly in `src/sv_mock.c`.
- Build artifacts reside in `lib/` (`libsv_live.a`, `libsv_mock.a`, `sv_mock.dll`).

## ANTI-PATTERNS
- Never add filesystem crawling or hardcoded `%APPDATA%` paths; use in-memory models.
- Never introduce C++ standard library dependencies into public C headers.
