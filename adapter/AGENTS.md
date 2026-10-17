# IN-PROCESS MCP ADAPTER

## OVERVIEW
Maintains the Windows `version.dll` dynamic export proxy and in-process MCP event dispatcher loaded into Synthesizer V Studio 2 Pro.

## WHERE TO LOOK
| Task | Path | Notes |
| --- | --- | --- |
| Main adapter implementation | `src/main.c` | Standard API forwarding, DllMain, event trampoline |
| Export definitions | `version.def` | Exports 17 System32 APIs + 70+ native SDK `sv_*` symbols |
| Build script | `build.bat` | MinGW GCC command compiling `version.dll` |
| Host deployment script | `deploy.bat` | Copies `version.dll` to `C:\Program Files\Synthesizer V Studio 2 Pro\` |

## CONVENTIONS
- Links `../sdk/backend/live/` and `../sdk/core/` with `-I ../sdk/include`.
- Never include offline mock code into `version.dll`.
- Keep binary ultra-lightweight (< 25KB) with standard Windows API forwarding.

## ANTI-PATTERNS
- Never hardcode absolute host paths outside `deploy.bat`.
- Never rename system API export symbols; must match System32 `version.dll` 1:1.
