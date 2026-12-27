## Why

伴奏可调而人声推子锁定，叠唱过响时容易误改演唱强度。隔离探针还能直接取得整套效果参数，无法保证禁用的处理一直不可用。

## What Changes

- 在已有 `sv_eval` 中开放所有轨道的增益、声像、静音与独奏读写。
- **BREAKING** 取消 `SVMCP_FULL_API` 绕过。普通调用与隔离试验均永久禁止空间音效、均衡器和压缩。

## Capabilities

### New Capabilities

- `track-mixer-controls` 规定轨道混音台的可用方法和禁止项。

### Modified Capabilities

无。

## Impact

变更 Lua 包装、探针、工具描述、快照、测试和使用说明。维持 13 个工具、原协议和现有工程原样。
