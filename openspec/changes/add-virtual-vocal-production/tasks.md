# Tasks

## 1. 制作入口与方向

- [x] 1.1 接入可选制作技能与只读检查入口；用旧演唱示例验证原命令输出不变，草案没有执行副作用。
- [x] 1.2 提供虚构的演唱方向示例及用法；照文档运行可看到重心、保留项和 DIRECTED 待办，不依赖宿主或现有歌曲。

## 2. 虚拟录音与选段

- [x] 2.1 验证独立 Take 的基线、范围、保护项与版本隔离；离线覆盖同源局部试唱、串版和缺少复核。
- [x] 2.2 实现按完整乐句的选段检查并说明如何整合；验证未选、越界、来源变更、重复和选齐仍未复核的情况。

## 3. 整合验收、定稿与返工

- [x] 3.1 绑定整合工程、重开接缝、技术报告和用户确认；测试缺接缝、实测未确认、已确认但仍有待听项和过期证据。
- [x] 3.2 接入写前检查和限定返工；验证定稿拒写、旧轮不变、新轮不继承确认及无效来源拒绝，记录调声与验收交接方式。

## 4. 集成检查

- [x] 4.1 运行制作与相关离线回归、示例命令、OpenSpec 严格校验和工作树差异检查，确认没有改动歌曲或宿主。

验证记录：

- `python -B -X utf8 -m unittest tools.tests.test_production tools.tests.test_phrase_review tools.tests.test_render_review tools.tests.test_project_diff`：64 项通过，其中制作流程 14 项。只使用临时测试材料，不使用真实 SVP 或歌曲音频。
- `python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/review.py --production tools/examples/production/production.json`：返回 `DIRECTED`，P02 比较撑住与收回；旧逐句示例不加新参数时输出与改动前一致。
- `openspec validate --all --strict` 与 `git diff --check` 通过。未连接宿主，未实听、未对真实歌曲定稿。

## Workflow follow-up

- 用户指定试点后，用一段真实的副歌比较完整的两种唱法和接句；实测与用户听审分开记。没有授权不自动开始。
- 后续的[工作室变更](../connect-studio-production/tasks.md)已推进声部编配和混音交接的离线部分；真实试点、DAW 复原与发行仍待验收。归档本变更前复核任务清单。
