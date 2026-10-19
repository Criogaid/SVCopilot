# 当前验证台账

**2026-10-19 里程碑提交接续。** 已按用户要求开始逐里程碑提交：`7e963fb` 为10项Mixer注册的静态提取／原始证据／独立67检查；下一独立证据批为ntdll锁导入，`inline-signatures-v1/import-abi-v3` 25检查通过。只读精确自有宿主的两个槽位等于实际ntdll导出RVA；独立进程用Windows SDK结构完成正常递归锁闭环。v1重建PE导入目录映射失败和v2printf编译失败保留，不归因宿主ABI。无宿主锁调用、RPC、注入或产品部署。

IDA两个数据旁注已保存并2/2读回，最新SHA见 `inline-signatures-v1/ida-imports-v1/checkpoint.json`，独立锁证据已提交 `b0ee304`。7处签名产品候选仍待新构建／部署／实际factory unwrap回归；旧代码相同的证据不适用于移除参数后的候选。已有大批未提交内容继续逐里程碑审查，不整仓暂存。详细提交范围见 `docs/MILESTONE_COMMITS.md`；完整读／CRUD复核未完成，旧“无commit”说明只属于原阶段。
