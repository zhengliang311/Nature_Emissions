# Nature Emissions MATSim-SUMO Project Index

## 2026-12-04 当前首篇入口

研究主线：局部生态驾驶的跨尺度效应 -> 机制解释与独立预测 -> 机制引导的局部控制改进及适用边界。原等资源部署优化不再作为首篇要求。

以[总方案](02_execution_plan/NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md)、[执行管线](02_execution_plan/CITYWIDE_MICRO_MACRO_EXECUTION_PIPELINE.md)、[实验说明](03_experiment_design/CONFIRMATORY_EXPERIMENT_PROTOCOL.md)、[五图故事线](01_research_package/FIGURE_STORYBOARD.md)、[状态](02_execution_plan/PROJECT_STATUS.md)的最新节为准。下方早期任务仅作历史索引，不作为当前派发指令。

无控制/原策略的R1先行；一种有机制依据的修正策略在独立R3中评价，不以有利结果为前提。参与和执行属于明确情景假设，不假设管理者能决定私人驾驶人采用。物理核算、独立与外部验证继续保留。数据与代码留311linux，本轮只修订设计，不启动仿真。

## 历史入口记录

> Current canonical entry (2026-08-10): the project is in the Nature-subjournal
> evidence-closure stage. Historical next-step text below is retained for context
> but is superseded by the following files:
>
> - `02_execution_plan/NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md`
> - `02_execution_plan/NATURE_SUBJOURNAL_EXECUTION_MATRIX.csv`
> - `02_execution_plan/TASKBOARD.csv` tasks `T91+`
>
> Scientific writing, analysis and result aggregation run on 311linux. The
> Windows copy is a lightweight control and final-delivery copy.


本目录用于推进 MATSim-SUMO 中观-微观双向耦合的低碳交通研究。

## 当前工作原则

项目已经从耦合原型阶段进入 Nature 子刊证据闭合阶段。当前重点不是继续扩充
synthetic 参数池，而是围绕统一理论、五条证据链、Open Berlin 高覆盖面板、
strict D3 城市排放清单和可复现投稿包逐项关闭证据缺口。权威工作目录位于
311linux；本地 Windows 只保留轻量控制副本并接收最终投稿包。

## 目录结构

- `00_literature_sources/`：文献索引与后续文献笔记。原始 PDF 暂时保留在根目录，避免破坏已有引用路径。
- `01_research_package/`：可执行研究包，包括研究问题、耦合架构、图表故事线。
- `02_execution_plan/`：执行计划、项目状态、任务板和 Phase 协议。
- `03_experiment_design/`：实验矩阵、主文/补充材料映射。
- `04_simulation_assets/`：后续放置 MATSim/SUMO 场景、转换脚本和外部数据索引。
- `05_experiment_runs/`：实验运行输出。当前归档 SUMO/MATSim smoke-test、MATSim synthetic B1-B3 behavior-check、B0-B3 20it ablation、static-feedback MVP、trip-slice handoff 和 SUMO micro smoke 报告；大体量 run outputs 被 Git 忽略。
- `06_figures_and_tables/`：后续论文图表、统计表和可视化输出。
- `99_archive/`：自动归档的旧文件或重复文件。

## 关键入口

- 研究包：`01_research_package/RESEARCH_PACKAGE.md`
- Nature 子刊总控手册：`02_execution_plan/NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md`
- 可执行工作矩阵：`02_execution_plan/NATURE_SUBJOURNAL_EXECUTION_MATRIX.csv`
- 耦合架构：`01_research_package/COUPLING_ARCHITECTURE.md`
- 执行计划：`02_execution_plan/EXECUTION_PLAN.md`
- 当前状态：`02_execution_plan/PROJECT_STATUS.md`
- 任务板：`02_execution_plan/TASKBOARD.csv`
- 实验矩阵：`03_experiment_design/EXPERIMENT_MATRIX.csv`

## 下一步

1. 在 311linux 完成 verified-evidence-only Results v1。
2. 建 claim-evidence-falsifier register 与 Fig. 1-6 panel matrix。
3. 把 preservation margin、strict AMF、Shapley 和相变判据写成可估计定义。
4. 随后关闭 Tier-3a、重建 converged census，并按任务矩阵恢复高覆盖实验。
