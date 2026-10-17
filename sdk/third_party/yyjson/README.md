# yyjson 0.13.0

Unmodified upstream C source, header and MIT license from
<https://github.com/ibireme/yyjson/tree/0.13.0>.

The release tree is `6447536015f3d600f3d65323b10976103b337ca7`.
Verified upstream Git blob IDs (`git hash-object <file>`):

| File | Blob |
| --- | --- |
| `yyjson.c` | `a9bc5f87a07758d07a33f87e2c28beabd67d94d4` |
| `yyjson.h` | `60561d535bd0be451c63a184d5452e7bb9830a09` |
| `LICENSE` | `a09bff355348932f9a1bd8c2e7417afb1ec0c943` |

The bridge uses default strict read/write flags. yyjson replaces jsmn plus the
handwritten decoder because strict syntax, Unicode surrogate pairs, string
lengths including NUL, and output escaping are all required at this boundary.
There are no local patches. Compile `yyjson.c` alongside the adapter.

Sources: upstream `src/yyjson.c`, `src/yyjson.h`, `LICENSE`; API examples checked
with Context7 `/ibireme/yyjson` against upstream `doc/API.md`.

See [the bridge contract](../../../docs/BRIDGE_JSON.md) and
[the offline regression runner](../../tests/run_native_regressions.py).
