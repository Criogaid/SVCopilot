# HANDOFF — inherited record archived

原有内容来自先前 AI 工作记录，尚未由本轮独立复核，不再作为当前事实依据。

- [原文归档](archive/2026-10-18-inherited-records/originals/docs/HANDOFF.md)（逐字节保留，SHA256 见归档 manifest.json）。
- [当前状态入口](PROGRESS.md)与[精确会话身份](SESSION_STATE.md)。
- [当前验收总表](SDK_ACCEPTANCE.md)；[验证台账](REVALIDATION.md)保留领域历史。

2026-10-23当前终态：[双客户端实机验收](CLIENT_HOST_ACCEPTANCE.md)通过。修复版DLL已部署；Python-v2／TypeScript-v4各275项正例、275项选定反例、5964真实RPC。PID67712／FILETIME134372506501574771在测试期间没有重启或退出；owner在`captures/revalidation-20261023/client-host-acceptance/deployment-v1/report.json`。最终native四域恢复、inactive／commits29、无pending／owner／result，源与副本未改；循环已关闭但保留不生效的一拍范围。观察器已停止、宿主保留运行；再次操作前核实精确身份。483697项独立复核通过，详见SESSION_STATE首节。Mock仍32/275名字、243不支持且3差异；历史退出首个破坏写入／唯一原因未证实。代码已按里程碑提交：bdc1549修复所有权，648a4ae交付数据模型，826c6bc修正实机验收与日志；最终验收文档随后单列提交。

模型阶段已收口：所选275项的369模型／2107字段、参数／结果、真实主体及所有权依赖见[清单](NATIVE_DATA_MODELS.md)和[按要求审查](NATIVE_DATA_MODELS_REVIEW.md)。保留52条内部语义未定及最小接口／外部实现边界。最终图无未解释孤立模型；生成文件与六个维护源一致。不要因旧候选标记或历史349模型快照重启已完成的范围审查。

历史失败继续保留：原PID56664在Python运行273项业务／274项指定反例后以0xC0000374退出，该批次仍为失败，不能用旧codec帧或新成功记录改写。完整静态链确认旧SV getter使用已释放的`env+88`；当前修复使用原生工厂及引用所有权，证据见[验证台账](ARTIFACT_VERIFICATION.md)。本次用户明确要求实机测试后才建立新的专用宿主，随后无重启。声库复验、UI／剪贴板和外部Lua执行继续排除。
