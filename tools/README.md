# 核验工具的使用范围

本目录维护构建、部署、诊断控制器、离线复算器和特定领域验证器。工具源码属于业务验证基础设施，但单个工具成功不自动等于完整宿主支持。

| 工具 | 用途与限制 |
| --- | --- |
| `extract_*_ida.py`、`annotate_*_ida.py` | 通过 IDA MCP 保存静态证据；使用前核对目标数据库与地址适用性 |
| `probe_*.py` | 多数会加载诊断 DLL 或访问宿主；只对已核定的自有测试进程使用 |
| `verify_*.py`、`checkpoint_*.py` | 按指定源码、哈希和证据复算；不是全量 SDK 验收入口 |
| `build_*_probe.py` | 编译独立诊断产物；构建成功不证明宿主支持 |
| `deploy_abi_read_fixes.py` | 只按生命周期流程替换精确 ownership 的专用宿主 |
| `archive_legacy_records.py` | 保留旧说明原字节，不提升旧结论可信度 |

- `frida_mcp_bridge.py` | 通过 Frida attach 当前宿主，动态定位 `sv_rpc_dispatch` 并以标准 MCP stdio 转发 JSON-RPC；默认只读，写入需显式 `--allow-write`
启动示例：`C:\Python312\python.exe -X utf8 tools/frida_mcp_bridge.py --pid <PID>`；服务使用 MCP stdio，不占用 28765 端口。
业务范围和测试入口见 [`docs/BUSINESS_SUMMARY.md`](../docs/BUSINESS_SUMMARY.md)。不要用无差别测试发现、旧文档或模拟输入代替明确的宿主验收计划；不允许原始模型写入、桌面输入、声库／恢复文件补丁。

`captures/` 下的输出、冻结源码副本和失败记录默认留在本地。重放需要对应的本地证据和外部目标文件；干净检出只保证维护源码存在，不自动携带宿主二进制或实机报告。

Automation 克隆增删改诊断仍是单独实验范围；它不自动计入当前 Full 业务通过。
