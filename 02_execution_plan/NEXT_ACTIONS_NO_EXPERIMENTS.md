# Next Actions Before Running More Experiments

当前用户决策：暂时不继续跑实验，先把执行计划、资产结构和研究逻辑做扎实。

2026-05-29 更新：真实路网外部有效性路线已明确为“单瓶颈机制验证 -> Open Berlin 城市瓶颈 census -> 多瓶颈代表性面板”。详细计划见 `02_execution_plan/REAL_ROAD_CITYWIDE_VALIDATION_PLAN.md`。最终城市级排放应采用替换式混合核算：SUMO 替换 selected micro-regions/time bins，MATSim 负责非微观区 link/time-bin 排放和城市行为响应。

## A. 立即推进的非实验任务

### A1. 文献证据表

状态：已完成第一轮和扩展版。

目标：把已有 PDF 文献转成可引用的证据表，而不是只停留在摘要层。

输出文件：

- `00_literature_sources/LITERATURE_EVIDENCE_TABLE.csv`
- `00_literature_sources/LITERATURE_NOTES.md`
- `00_literature_sources/LITERATURE_REVIEW_MATRIX.csv`
- `00_literature_sources/LITERATURE_DEEP_READING_NOTES.md`
- `00_literature_sources/external_papers/`
- `00_literature_sources/external_text/`

字段建议：

- paper
- research question
- data source
- model/simulator
- spatial scale
- behavioral feedback included or not
- microscopic mechanism included or not
- emission model
- main quantitative finding
- limitation relevant to our paper
- how it supports our gap

### A2. 三层闭环机制图草案

状态：已完成草案。

目标：把理论机制从文字变成主图 Figure 1 的结构。

输出文件：

- `06_figures_and_tables/Figure1_mechanism_sketch.md`

必须包含：

- vehicle layer
- bottleneck layer
- city behavior layer
- feedback arrows
- measurable variables for each layer
- falsifiable predictions

### A3. 数据与场景资产清单

状态：已完成精修。

目标：分清楚“已有、可复用、需要下载、需要构建”的资产。

输出文件：

- `04_simulation_assets/ASSET_INVENTORY.md`

资产类型：

- SUMO scenarios
- MATSim scenarios
- OSM/network sources
- demand/OD/population data
- signal timing data
- emission model parameters
- validation data

### A4. MATSim 场景路线决策

状态：已完成决策草案。

目标：在开始 MATSim 前确定采用哪条路线。

候选路径：

1. 使用公开 MATSim 示例场景，快速跑通行为学习。
2. 构建 synthetic city，控制机制更干净。
3. 寻找 Berlin/Manhattan/LA 现成 MATSim 场景，增强真实感。

输出文件：

- `04_simulation_assets/MATSIM_SCENARIO_DECISION.md`

### A5. Phase 1 实验决策门

状态：已更新；等待用户明确是否恢复实验。

目标：明确什么时候才恢复实验运行。

恢复实验的条件：

- 用户确认继续 Phase 1。
- 明确使用哪个 SUMO 场景。
- 明确是先用 vType 参数近似 eco-driving，还是直接写 TraCI 控制。
- 明确输出指标和目录。

输出文件：

- `02_execution_plan/PHASE1_DECISION_GATE.md`

## B. 暂停事项

以下任务暂不继续执行：

- 新增 SUMO baseline 或高峰运行。
- 实现 eco-driving 控制器。
- 运行 demand-scale sensitivity。
- 下载或安装新的 MATSim 版本。
- 执行 MATSim-SUMO 耦合。

## C. 推荐顺序

已完成：

1. 完成三层闭环机制图草案。
2. 精修资产清单。
3. 决定 MATSim 场景路线。
4. 更新 Phase 1 决策门。

当前下一步：

Phase 1 纸面运行设计已完成：`05_experiment_runs/phase1_sumo_micro_mechanism/PHASE1_RUN_DESIGN.md`。

Phase 1 exact vType 参数表已完成：`05_experiment_runs/phase1_sumo_micro_mechanism/PHASE1_VARIANT_PARAMETERS.md`。

本地 baseline 配置草案已完成：`05_experiment_runs/phase1_sumo_micro_mechanism/configs/drafts/w57600_61200_s100_baseline.local.sumocfg`。

MATSim Open Berlin 可行性清单已完成：`04_simulation_assets/MATSIM_OPEN_BERLIN_FEASIBILITY.md`。

MATSim synthetic city 备用机制场景规格已完成：`04_simulation_assets/MATSIM_SYNTHETIC_CITY_SPEC.md`。

MATSim synthetic city 实现清单已完成：`04_simulation_assets/MATSIM_SYNTHETIC_CITY_IMPLEMENTATION_CHECKLIST.md`。

MATSim synthetic city generator 设计已完成：`04_simulation_assets/MATSIM_SYNTHETIC_CITY_GENERATOR_DESIGN.md`。

MATSim synthetic city dry-run 脚本已完成：`scripts/matsim_synthetic/generate_synthetic_city.py`。

MATSim synthetic city network/mapping skeleton 已完成：`04_simulation_assets/matsim/synthetic_high_density_grid_v1/`。

MATSim synthetic city scenario skeleton 已完成：`04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/population.xml`。

MATSim synthetic city B0-B3 behavior config skeleton 已完成：`04_simulation_assets/matsim/synthetic_high_density_grid_v1/variants/`。

MATSim runtime 已经建立：本地 Maven 3.9.11 + `tools/matsim_runner`，当前固定 MATSim 2025.0，并已通过 `scripts/run_matsim_runtime.ps1 -CheckRuntime -SkipBuild`。Synthetic B0 0-iteration smoke test 已通过，报告见 `05_experiment_runs/phase2_matsim_synthetic_smoke/SMOKE_TEST_REPORT.md`。Synthetic B1-B3 0-3 iteration behavior checks 已通过，报告见 `05_experiment_runs/phase2_matsim_synthetic_smoke/BEHAVIOR_CHECK_REPORT.md`。Synthetic B0-B3 20-iteration 初步行为消融已通过，报告见 `05_experiment_runs/phase2_matsim_synthetic_behavior_ablation/BEHAVIOR_ABLATION_20IT_REPORT.md`。Synthetic static-feedback MVP 已通过，报告见 `05_experiment_runs/phase3_outer_loop_feedback_mvp/FEEDBACK_MVP_REPORT.md`。MATSim micro-region trip-slice handoff 已完成，报告见 `05_experiment_runs/phase3_outer_loop_feedback_mvp/TRIP_SLICE_HANDOFF_REPORT.md`。Synthetic SUMO micro-region smoke 已通过，报告见 `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_MICRO_SMOKE_REPORT.md`。下一步如果继续 synthetic 路线，应跑剩余 B2/B3 baseline 与 B1/B2/B3 feedback SUMO micro demands，并生成 SUMO-derived MATSim feedback table；如果转向 Open Berlin，则先检查其版本/JDK 要求，再下载并只做 v6.4 1pct standalone smoke test；如果恢复 Phase 1，则先生成 V1/V2 派生 route 文件和正式 baseline config，并只运行 baseline。
