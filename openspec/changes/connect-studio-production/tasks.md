# Tasks

## 1. 制作单与试唱

- [x] 1.1 关联 P0 轮次，完成前期素材与逐段演唱卡、可重建的 PRODUCTION.md 视图和虚构示例；运行示例与测试，核对原链、试唱、待听和留力处。
- [x] 1.2 复用盲听打包实现三组独立对照并说明入口；用临时 WAV 验证编号隔离、近似等响、同窗及不覆盖。
- [x] 1.3 提供显式新歌建档命令，生成空白八阶段目录和可读草案；临时目录测试拒绝覆盖和路径越界。

## 2. 声部编配

- [x] 2.1 接入 sv2-vocal-arrangement、按遍次进入表、齐字与应答、和声和独立 Double 设计；测试缺主线、越界、局部参与和重复演唱身份。
- [x] 2.2 将声部表连接到合听检查；用合成分轨验证主唱、加叠唱、加和声、全人声与整混的读数和缺省组合。

## 3. 粗混与交接

- [x] 3.1 接入 sv2-mix-prep 与既有导出报告，检查工程、文件、静音、时基、峰值、干湿及残差；用虚构报告与真实测试 WAV 验证异常。
- [x] 3.2 实现粗混返工归属、定稿约束与分轨交接单；验证漏轨、未决、过期和未锁不能正式交接。

## 4. 后期与发行的离线部分

- [x] 4.1 支持分组路由、静态平衡、动态空间和词句自动化计划，带位置的多版修改与批准；测试旧批准失效和上下游分离。
- [x] 4.2 复用响度/真峰值/立体声测量，按约检查母带、交付文件、归档资料与签收；测试越界、少交和替换文件。
- [x] 4.3 补全中文操作指引、跨阶段示例和离线回归；运行 P0 兼容性、工作室、音频、OpenSpec 严格校验。

离线复核记录：`openspec validate --all --strict` 与 `git diff --check` 通过。旧逐句示例输出逐字符一致；[制作单示例](../../../tools/examples/production/PRODUCTION.md) 可复现。[操作手册](../../../docs/studio.md) 覆盖无宿主命令和输入格式。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m unittest tools.tests.test_studio tools.tests.test_studio_post tools.tests.test_production tools.tests.test_phrase_review tools.tests.test_render_review tools.tests.test_project_diff tools.tests.test_deliver tools.tests.test_mix_analysis tools.tests.test_audio_analysis
```

初验 146 项通过。并行审查后再覆盖跨链副本、中间候选、跨轮返工、盲听目录隔离、编配绑定、逐句漏轨、遮蔽标尺、有效位深和交付音频查重。上列模块连同 `tools.tests.test_vocal_design`、`tools.tests.test_f0_gestures` 分组运行共 199 项通过。使用虚构计划、临时工程标识和测试 WAV；模拟批复和签收只覆盖逻辑，不能抵扣以下实作。

## 5. 现场验收（需实际素材、听者或目标环境）

- [ ] 5.1 获用户授权后以指定乐段核导唱与伴奏，制作两个独立 Take，收取真实盲听反馈，在新整合工程验证气口和选段。
- [ ] 5.2 按授权编配制作多声部，重开导出、实际合听与用户人声定稿；核对同一份交接清单。
- [ ] 5.3 在用户选择的 DAW 复原首中尾、路由与空间，执行混音自动化和实际返修；留存混音师与用户对当前版的批复。
- [ ] 5.4 按发行需求实际母带处理、编码和跨设备听审，完成真实交付签收及归档恢复演练；无上游批准不执行。
