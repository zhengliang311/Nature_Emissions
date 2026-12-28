# Paper 1 (*Nature Sustainability*) V5 全面整改研判、研究方案与可执行管线

- **日期**：2026-12-20
- **审阅基准**：本地提交 `dc1084b` / `b4874ab`（V4 Gold 投稿包）与独立核查报告 [PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.md](file:///E:/papers/Nature_Emissions/02_execution_plan/PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.md)
- **首篇研究主线（2026-12-04 范围锚定）**：
  - **总体科学问题**：局部生态驾驶的节能潜力如何受到交通相互作用与出行适应的影响，能否通过机制引导的局部控制改进，提高其系统收益？
  - **三段主线**：`R1` 效应识别（原策略相对无控制的局部与系统效果）→ `R2` 机制解释与独立预测（解释异质性并预测未见场景）→ `R3` 机制引导的干预验证（分别检验修正策略相对原策略的改善 $I$、相对无控制的净收益 $N$ 及适用边界）。
- **零容忍学术完整性红线**：绝不容许幻觉、偏倚、作弊、简化跳过、选择性汇报、混淆指标口径、夸大外推或用估计替换真实仿真。

---

## 一、对独立评审报告（22节）的逐项代码与数据核证及裁决

在撰写整改方案前，已逐行核查本地源码（`stage7_controllers.py`、`stage1_2_physics_optimal_controllers.py`、`stage7_master_verifier.py`、`stage7_prereg_freeze_r2.py`、`stage7_berlin_msa_coupler.py`、`stage7_berlin_actuated_did.py`、`stage7_micro_audit_checks.py`、`CoupledOfficialRestrictedScenario.java`、`stage2_1_berlin_outer_loop_coupler.py` 及从 `311linux` 拉回的 `causal_eco_mpc.py`）、全部已归档清单（`STAGE7_MASTER_VERIFICATION_MANIFEST.json`、`PREREGISTRATION_FREEZE_STAGE7.json`、`PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv`、`stage7_10pct_msa_A_summary.json`、`bundle_311linux.json`），并对 HPC NFS 与 `311linux` 上全部既有 Stage 7 `run_summary.json` 的在线 TraCI 逐类排放（`by_vclass`，含路口内部车道）完成了全量复算核对。

| 序号 | 评审报告章节与核心质疑 | 直接代码/数据复核结果 | 裁决 | V5 落地整改措施 |
|---|---|---|---|---|
| 1 | **第04节：主实验 `edgeData` 未开 `withInternal="true"`，与正文/方法声称“含路口内部车道”矛盾** | **100% 证实**：`stage7_controllers.py:454` 与 `stage1_2:285` 均未设 `withInternal="true"`。**关键新发现**：既有 Stage 7 `run_summary.json` 中的 `by_vclass`（0.5 s 在线 TraCI 全网订阅）实际上**已包含全部路口内部车道**！全量复核（1,530+ runs）证明核心结论在计入内部车道后**全部成立且更强**：M-01 (`n=20`) `eco_ead` 为 `+1,711.9 kg`（0/20 翻转）；Berlin-Mitte 14 走廊 `eco_ead` 减排走廊从 `1/14 → 0/14`，$I>0$ 从 `13/14 → 14/14`；M-08 100% BEV 电耗惩罚放大 **5.3 倍**（`+1.92 → +10.21 kWh`）。但 `by_vclass` 缺少空间分区拆解。 | **完全接受** | 新建 `stage8_complete_micro_runner.py`（保留全部旧目录只读不动）：开启 `withInternal="true"`，执行严格 4 分区无重叠核算（受控常规边 + 受控路口内部边 + 缓冲区常规边 + 缓冲区路口内部边）并与在线 0.5 s TraCI 逐跑次对账（误差 `<0.5%`）。 |
| 2 | **第05节：`waiting_end` 是 SUMO 期末未插入车辆（insertion backlog），不是在途排队车辆；正文遗漏碰撞/瞬移** | **100% 证实**：`stage7_controllers.py:992` 读取 `statistics.xml` `<vehicles waiting="..."/>`。M-01 (`n=20`) 中 `eco_ead`/`eco_2ch_only` 各有 1 次碰撞与 1 次瞬移；盲测 13 走廊有 2 次（`M-10`, `M-12`）。 | **完全接受** | (1) 将 `waiting_end >= 50` 严格更名为**期末未插入车辆积压（peak-end insertion backlog）**；(2) 新增**真实在途停车排队指标**（每步 $v < 0.1\text{ m s}^{-1}$ 在途停驶车数均值/P95/峰值、排队车时 `halting_veh_h` 与 `waitingTime`）；(3) 全文与 SI 完整披露服务守恒台账（loaded/inserted/arrived/running/waiting_insert/collisions/teleports/completed_VKT）。 |
| 3 | **第06节：Methods 控制公式与源码存在出入（`eco_2ch_only` 为 `OR` 非 `AND`、`eco_ead` 无信号限加速、`eco_3ch` `2.6 s` 仅在可滑行分支、`Eco-MPC` 保护臂有 `100 m` 提前退出而原臂没有、缺 `causal_eco_mpc.py`）** | **100% 证实**：逐行核实 `stage1_2:123–211` 与 `stage7_controllers.py:299–321`。已从 `311linux` 找回 `causal_eco_mpc.py`、`green_service_protected.py` 与 `SPEC.md` 并纳入本地仓库。 | **完全接受** | (1) 已将 `causal_eco_mpc.py` 等归档至 `scripts/stage7_ns_hardcore/vendor_mpc/`；(2) Methods/SI 的分段数学公式与伪代码与源码 100% 逐行一致，并附自动化单元测试等价校验；(3) 补跑**作用域完全匹配的 `eco_mpc_kamal_sig100`**（仅在 `local_sig <= 100 m` 激活，与 `green`/`3ch` 严格对称）以及**拆分 Ch.3 双保护子臂**（`eco_3ch_pregreen_only` 仅 4.5 s 绿前释放、`eco_3ch_gapguard_only` 仅 2.6 s 车头时距保护），彻底隔离各组件净效应。 |
| 4 | **第07节：公式 (1) 缺周期变化项 $+\Delta T/T_0$；M-01 实测 $\Delta L_4<0, \Delta h_{\text{late}}<0$；公式 (2) 在 $\rho_0=1$ 奇异且 $\rho_0>1$ 变号、AMF 在 $B_{\text{fixed}}\le 0$ 奇异；静态克隆仅用单种子 `1001` 且缺真实感应线圈早断事件统计** | **100% 证实**：M-01 `eco_ead` 实测 $\Delta G=-2.08\text{ s}$ 为主导，而 $\Delta L_4=-0.37\text{ s}, \Delta h_{\text{late}}=-0.011\text{ s}$；外环 S-02 $\rho_0=1.437>1$。 | **完全接受** | (1) **已完成 Lean 4.37.1 形式化机器证明**（`FormalCapacityAndEmissionLaws.lean`，5 条定理全部退出码 0、零 `sorry`、零额外公理）：严格证明四项通行能力精确恒等式（含周期项 $\Delta T/T_s$ 与精确高阶项）及**无奇异性的多层级活动-强度-交互精确分解恒等式** $\Delta E = \sum_k(\Delta A_k e_{0,k} + A_{0,k}\Delta e_k + \Delta A_k\Delta e_k)$，彻底替换有奇异性的 $\chi$ 与 $\text{AMF}$；(2) 在 SUMO 中直接采测每周期真实周期长度 $T$、相位终止类型（早断 `early_gap_out` vs 满绿 `max_out` vs 最小绿 `min_green`）及停车线感应线圈/虚拟检测器时距；(3) 静态克隆改用 **5 种子平均基线绿灯时长**重新标定。 |
| 5 | **第08–10节：预注册复合崩溃阈值漂移（冻结 `150 kg` vs 评分 `250 kg`）；`<4.4%` 误差为正负抵消的组均值误差，逐走廊 MAE `322.26 kg` 劣于零预测 `285.32 kg`；`all_13` 清单键实际 `n=6`；`[0.484, 0.644]` 存在饱和度空窗；SatDev S-01/S-09 失败与 clean-12 受 S-08 主导** | **100% 证实**：进一步核查 `PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv` 发现 `P0_2R` 6 个预测值几乎为常数（`96.8–102.5 kg`），`pred_ead_high_collapse` 全为 `0`！ | **完全接受** | (1) 严格按冻结 `150 kg` 口径重新评分 Lock 2.0（`250 kg` 仅作次要敏感性），**彻底删除误导性的 `<4.4%` 宣传**，如实报告逐走廊 MAE/RMSE、零预测与开发均值基线、Brier 与 Spearman $\rho_S$（如实区分“风险排序与改善方向预测成功”与“逐走廊点值量级预测受限于非线性崩溃随机性”）；(2) 修复 `stage7_master_verifier.py` 中 `rho_map` 拼接 bug 使 `all_13` 严格 `n=13`；(3) **填补 `[0.484, 0.644]` 饱和度空窗**：利用 `311linux` 已有的全柏林基线普查 `full_berlin_baseline_edgedata.xml` 发现中饱和过渡带走廊，**先冻结预注册预测再提取仿真**，实证检验连续过渡还是阈值相变；(4) 全量透明报告 S-01/S-09/S-04 与剔除 S-08 敏感性。 |
| 6 | **第11–12节：10% 柏林 `A` 两臂均未严格收敛（`3ch` 残差从 `0.085 → 0.117` 恶化，含公交 $I$ 出现 `−97.35 → −144.93 → +47.05 t` 符号反转）；1% 严格收敛仅 `R=1/19, A=5/19`；`+48.13 t` 是相对原策略的 $I$ 而非相对无控制的净减排 $N$；传递函数含 `waiting_end>=25` 混合与 `[0.45, 1.55]` 截断未写入 Methods** | **100% 证实**：10% 柏林 `A` 仅设 `matsim_iterations=15`、`k=3`，确有大幅振荡与符号反转。 | **完全接受** | (1) Methods 逐条如实披露传递函数、`waiting_end>=25` 混合权重、`[0.45, 1.55]` 截断及 3 走廊峰时替换边界；(2) 利用当前完全空闲的 `gpu1`（24 核、498 GB 内存，已有 10% Open Berlin 资产），开展 **10% 柏林收敛攻坚实验**（基于含内部车道的完整微观传递因子，将内循环增至 `40` 迭代、外循环增至 `k=6`，并检验更稳健阻尼步长与收敛判定）；(3) **预设硬裁决规则**：仅当 $r_{\text{fp}} < 0.05$ 且最后两轮外迭代 $I$ 与 $N$ 符号一致时，才将 10% 柏林作为收敛均衡结果报告；否则**诚实降级为有界情景/敏感性分析**，绝不宣称未收敛的城市级净减排；(4) 全文严格区分 $I = E(e)-E(m)$ 与 $N = E(0)-E(m)$。 |
| 7 | **第13节：TEU `r=0.511` 是流量而非速度；InTAS `R` 中 `eco_3ch` 比 `no_eco` 高 `+1.127 g/km`；五城角色不同（两城无生态驾驶控制器）；BEV 车载功率 ≠ 配电网负荷；公交车辆延误 ≠ 乘客公平负担** | **100% 证实**。 | **完全接受** | (1) TEU 如实分列流量相关性（`r=0.511`, GEH `<5` 为 `11.1%`）与速度相关性（`r=0.273`, 偏差 `-0.81 km/h`, RMSE `10.45 km/h`）；(2) InTAS `R` 如实表述为“相对无控制两策略均增排（`+1.83` vs `+1.13 g/km`），保护策略缓释 38.5% 的再路由代价”；(3) 明确界定五城三类角色（柏林/因戈尔施塔特/卢森堡=微观控制网络；莱比锡/洛杉矶=外生通行能力扰动均衡对照）；(4) 严格更名为**车队瞬时车载电功率需求（kW）**与**混行公交车辆延误（s/班次，区分完成与未完成班次）**。 |
| 8 | **第15节：选择性呈现（图3d 画中位数但正文写均值，掩盖 M-02 `(1.0, 0.4)` `433.66 kg`；图1c 单信号仅展示红灯子集 `n=8`；Eco-MPC 截断柱图）** | **100% 证实**。 | **完全接受** | (1) 合规图同时展示全部单种子散点、均值与中位数（直观呈现 M-02 尾部事件）；(2) 单信号同时完整呈现全部 18 相位与红灯 8 相位；(3) 取消一切截断柱图，改用清晰双面板或对称对数轴；(4) 全文统一符号约定：$\Delta E = E_{\text{trt}} - E_0$（负为减排、正为增排），$I = E_e - E_m$。 |
| 9 | **第14、16–20节：超过 *Nature Sustainability* 官方字数红线（标题≤10词、摘要≤150词、正文≤3,500词）；工程日志化黑话与过度防御；图1重构；Source Data 缺序列且含私有硬编码路径；SI 混杂内部开发细节** | **100% 证实**（V4 摘要 174 词、正文 3,641 词，且含大量阶段编号/SHA/防御性语句）。 | **完全接受** | (1) 严格对齐 NS 官方体裁：Title ≤ 10 词、Abstract ≤ 150 词、Main Text ≤ 3,500 词；(2) 严格执行四条去防御写作准则（删纯防杠句；先结论→再原因→最后具体定量条件；去模糊词；仅回应前人真实文献误解），清除全部内部代号与工程黑话，仿照 Xia et al. (2023)、Hu et al. (2026)、Wang et al. (2026) 的 *Nature Sustainability* 叙事风格与专业交通物理术语；(3) 重构图 1 为宏观叙事总览图（柏林真实路网地图+放大感应交叉口/内部车道几何+真实可比周期轨迹与线圈早断波形+嵌套边界效应对照+实验框架）；(4) 重建 100% 自洽、相对路径、零缺失序列的 Source Data `.xlsx`；(5) 精简 SI 聚焦核心科学证据与边界反例，内部审计日志迁入代码复现归档。 |
| 10 | **第01节建议：“暂不扩大实验规模，优先只解决三项可信度问题”** | 方向正确（反对盲目扩城/扩算法），但仅靠离线重算无法补齐“4分区内部车道空间拆解、真实在途排队、真实感应线圈早断与周期 $\Delta T$、对称作用域 Eco-MPC、拆分 Ch.3 双保护、中饱和 `[0.48, 0.64]` 空窗、10% 柏林 40 迭代收敛测试”这七项**直接决定核心可信度的实证闭环**。且当前 `gpu1`/`gpu2`/`311linux` 有 64+ 核空闲（外加 HPC 空闲槽位）。 | **部分接受、外科手术式升级执行** | **不盲目扩大研究范围**，仅通过 `scheduleurm` 高并行分片执行针对上述七大可信度缺口的外科手术式实证补测与收敛攻坚，以铁证彻底闭环全部审稿质疑。 |

---

## 二、分阶段、可验证、硬核落地的 V5 执行管线与里程碑门控（Gates）

### Stage R0 — 环境校验、缺失源码归档与中饱和带发现（已完成/收尾中）
- [x] 拉回并归档 `causal_eco_mpc.py`、`green_service_protected.py`、`SPEC.md` 至 `scripts/stage7_ns_hardcore/vendor_mpc/`。
- [x] 完成 `gpu1`（24 核空闲 / 498 GB RAM）、`gpu2`（24 核空闲 / 496 GB RAM）、`311linux`（16 核空闲 / 58 GB RAM）与 HPC NFS 环境摸排（严禁触碰 `cpu1`/`cpu2` 及既有 `v40_remediatio` 任务）。
- [ ] 在分发任何分片前，同步校验 `gpu2` 与 `gpu1` 缺失的走廊目录及 `stage8_v5_remediation` 脚本，确保**每个计算节点的前序依赖与运行环境 100% 就绪**。
- **Go/No-Go Gate R0**：所有参与计算的节点通过单跑次烟雾测试（`SUMO 1.25.0`、`withInternal="true"`、XML vs TraCI 误差 `<0.5%`、零泄漏）。

### Stage R1 — Lean 4 形式化数学验证与既有全量档案离线精确重算
- [x] **Lean 4.37.1 形式化证明通过**（[FormalCapacityAndEmissionLaws.lean](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/FormalCapacityAndEmissionLaws.lean)，5 条核心定理全部通过编译，零 `sorry`、零额外公理）。
- [ ] 在 `311linux` / HPC 运行 `stage8_offline_exact_audit.py`，产出 `STAGE8_OFFLINE_EXACT_AUDIT.json`：
  - 冻结 `150 kg` 与敏感性 `250 kg` 双口径复算 Lock 2.0 全部指标（逐走廊 MAE/RMSE vs 零预测/均值基线、Brier、Spearman、McNemar）；
  - 修复 `all_13` (`n=13`) 合并 bug；
  - 汇总既有 1,530+ 跑次 `by_vclass`（含路口内部车道）全量前后对比与碰撞/瞬移/未插入完整台账；
  - 核查既有 10% 柏林与 1% 柏林全部外循环迭代轨迹与公交 Shapley。
- **Go/No-Go Gate R1**：`STAGE8_OFFLINE_EXACT_AUDIT.json` 校验通过，与评审报告全部已证实统计逐位对齐。

### Stage R2 — 高并行分片微观完整边界与感应机理实证闭环（`scheduleurm` 调度）
编写并全节点同步 `scripts/stage8_v5_remediation/stage8_complete_micro_runner.py`（写入独立新目录 `05_experiment_runs/stage8_v5_remediation_20261220/`，绝不覆盖任何旧数据），每跑次完整采集：
1. **4 分区完整排放与交通核算（`withInternal="true"`）**：`controlled_normal` + `controlled_internal` + `buffer_normal` + `buffer_internal`，每跑次自动校验 `|XML_whole - TraCI_whole| / XML_whole < 0.005`；同时精确记录多层级活动 $A_k$（VKT / veh-s）与强度 $e_k$（g/km），直接落地 Lean 4 定理 3–4 的精确活动–强度–交互分解。
2. **完整交通服务与真实在途排队台账**：`loaded`, `inserted`, `arrived`, `running_end`, `waiting_insert_end`（严格区分插入积压）, `collisions`, `teleports`, `depart_delay_veh_s`, **真实在途停驶排队（`mean_halting_veh`, `p95_halting_veh`, `max_halting_veh`, `halting_veh_h`）**, 完成与未完成公交班次及延误拆解。
3. **直接感应信号机理与周期长度遥测**：每周期观测实际绿灯时长 $G$、**实际周期长度 $T$（直接测算 $\Delta T/T_0$）**、启动损失 $L_4$、稳态车头时距 $h_{\text{late}}$、周期放行量 $Q_x$，以及每个感应相位终止时的**早断（`early_gap_out`: $G < G_{\max}-0.5\text{ s}$）/ 满绿（`max_out`）/ 最小绿（`min_green`）精确计数**与停车线终止时刻车头时距。
4. **真实微观机理案例波形**：对 M-01 `seed=1001` 导出高分辨率 0.5 s 车辆轨迹与感应信号状态，用于 **图 1 真实可比周期时空图与检测器早断波形**。

**高并行分片执行矩阵（通过 `scheduleurm` 派发至空闲的 `gpu2` / `gpu1` / `311linux` 及空闲 HPC 节点，排除 `cpu1`/`cpu2`）**：
- **R2.1（柏林 26 走廊完整边界 + 拆分 Ch.3 双保护 + 感应早断遥测）**：
  - M-01 (`n=20` × 8 臂：`no_eco`, `eco_ead`, `eco_2ch_pure_red`, `eco_3ch_pregreen_only`, `eco_3ch_gapguard_only`, `eco_3ch_protected`, `eco_glosa_opt`, `eco_glosa_opt_3ch` = 160 runs)
  - 其余 25 条柏林走廊（Mitte 13 + SatDev 6 + SatHoldout 6，`n=5` × 6 核心臂：`no_eco`, `eco_ead`, `eco_2ch_pure_red`, `eco_3ch_pregreen_only`, `eco_3ch_gapguard_only`, `eco_3ch_protected` = 750 runs）
- **R2.2（公平对称作用域 Eco-MPC + GLOSA 完整边界复核）**：
  - 新增 `eco_mpc_kamal_sig100`（与 `green`/`3ch` 严格一致的 `local_sig <= 100 m` 作用域）对照 `eco_mpc_kamal`、`eco_mpc_kamal_green`、`eco_mpc_kamal_3ch`，覆盖 M-01 (`n=10`) + 盲测 13 走廊 (`n=3`)（约 196 runs）。
- **R2.3（5 种子标定柏林静态克隆 ACT-vs-STAT 因果 DiD + 真实早断对照）**：
  - 用 5 种子基线均值重新标定 `static_matched`（解决单种子 1001 争议），在 Berlin-Mitte 14 走廊 (`n=5`, M-01 `n=10`) 完整运行 4 核心臂（约 300 runs）。
- **R2.4（完整边界 100% BEV + 1-Hz MOVES + 公交完结/未完结延误）**：
  - M-01 (`n=10`) 与 M-08 (`n=5`) × 4 电动化档位 × 3 核心臂（180 runs），带 `withInternal="true"`、车载电功率 `kW` 与精确公交延误拆解。
- **R2.5（中饱和过渡带 `[0.48, 0.64]` 前瞻预注册补测）**：
  - 从 `full_berlin_baseline_edgedata.xml` 筛出 4–6 条未触碰的 `max_rho0 ∈ [0.48, 0.64]` 感应走廊 → **提取前先冻结预测（Lock 3.0）** → 提取路网并运行 `n=5` × 4 臂完整边界实验（~120 runs），实证检验相变过渡区！
- **R2.6（InTAS 12/12 与 LuST 8/8 完整边界 `withInternal="true"` 核实）**：
  - 在 `311linux` / HPC 对 InTAS (`12×3×F/R`) 与 LuST (`8×3×act/fix`) 开展含内部车道与完整服务台账的复核验证。

- **Go/No-Go Gate R2（严格多路汇合校验）**：在 `311linux`/`gpu1` 执行统一归并校验脚本 `stage8_reduce_and_verify.py`，强制检查：
  1. 每个分片回执完整性（缺失率 = `0/N`，重复键 = `0`）；
  2. 每跑次 4 分区求和与 `edgeData` 全网严格守恒且与 0.5 s 在线 TraCI 偏差 `<0.5%`；
  3. 零控制泄漏（`leakage = 0`）、零 `NaN`；
  4. 控制器数学公式与代码 AST/单元测试 100% 一致；
  生成单一权威清单 `STAGE8_V5_MASTER_MANIFEST.json`，仅拉回紧凑摘要至本地。

### Stage R3 — 10% 柏林城域耦合收敛攻坚（`gpu1` 独立调度）
- 在空闲的 `gpu1`（24 核、498 GB 内存，已有 10% Open Berlin 资产）上，采用 Stage R2 含内部车道的完整微观传递因子，运行 `stage8_berlin_10pct_convergence.py`：
  - 将 MATSim 内循环从 `15` 提升至 `40` 迭代，外循环扩展至 `max_outer_iters = 6`（`tol_raw = 0.03`），记录全部外迭代轨迹（`r_fp`, `damped_step`, `E_day`, `E_day_pt`, `I`, `N`, PT 客流与车公里）；
  - 优先完成 `mseed=1001` 的 `F, R, A` 全收口，若耗时允许追加 `mseed=1002` 独立宏观复现；
  - 同时对 10% 柏林单计划防泄漏机制进行显式断言日志留痕。
- **Go/No-Go Gate R3（诚实定位硬规则）**：
  - 若 `r_fp < 0.05` 且最后两轮外循环 $I$ 与 $N$ 符号一致 → 正式作为收敛的 10% 柏林均衡证据纳入正文（严格区分 $I$ 与 $N$）；
  - 若未能收敛或符号仍波动 → 如实降级为有界情景/敏感性分析，绝不夸大城市级减排结论。

### Stage R4 — 对标 *Nature Sustainability* 的图表重构与 100% 自洽 Source Data
- 精读并锚定 Xia et al. (2023)、Hu et al. (2026)、Wang et al. (2026) 及近两年 *Nature Sustainability* 城市交通论文的叙事节奏、图面留白与视觉规范。
- **五张主图重构**：
  - **Fig. 1（宏观叙事与机制总览）**：(a) 柏林全城真实路网地图标注全部测试走廊与 750 m 队列缓冲边界；(b) 放大真实感应交叉口几何（停车线感应线圈 + 路口内部车道 + 4 分区核算边界）；(c) M-01 真实可比周期时空轨迹与线圈早断波形（基线 vs 原策略 vs 保护策略）；(d) 局部受控段→完整走廊→全缓冲区嵌套边界的排放与服务反差；(e) 五城三角色实验设计与多尺度逻辑图。
  - **Fig. 2（效应识别与因果感应信号机制）**：三城子临界改善 + 5 种子标定柏林 ACT-vs-STAT 因果 DiD + 真实早断频次与周期变化 $\Delta T$ 统计 + 拆分双保护组件消融（绿前释放 vs 时距保护）。
  - **Fig. 3（临界相变、完整边界电动化与非完美合规）**：M-01 完整服务/排队/积压崩溃分布 + 二维负载-参与度相图 + 100% BEV 含内部车道车载电功率/柴油公交排放/NOₓ/公交车辆延误 + 含完整散点与均值/中位数的非完美合规响应。
  - **Fig. 4（预注册盲测、中饱和过渡带与三控制家族泛化）**：严格 150 kg 口径下盲测风险排序与误差诚实展示（含零基线对照） + 全柏林含 `[0.48, 0.64]` 过渡带的饱和度响应曲线 + 13 盲测走廊森林图（区分 $I$ 与 $N$） + 对称作用域 Eco-MPC 与 GLOSA 完整泛化。
  - **Fig. 5（跨城出行适应、网络非加性与柏林城域耦合边界）**：莱比锡 vs 洛杉矶（明确标注外生能力扰动与公交瞬移假设） + 柏林多走廊非加性 + 收敛核验后的 10% / 1% 柏林耦合边界与精确活动–强度分解。
- 重建 `04_Source_Data/Source_Data_Fig1.xlsx`–`Fig5.xlsx` 及 Extended Data Source Data，采用**纯相对路径**脚本，逐序列验证 100% 与图中每一数据点、误差棒、分母一致。

### Stage R5 — V5 主文、精简 SI 重写、自动化审查与本地 Commit
- **字数与体裁硬红线**：Title ≤ 10 词；Abstract ≤ 150 词；Main Text（引言+结果+讨论）≤ 3,500 词；Methods 精确透明并与源码 100% 一致。
- **四条去防御与自然表达写作铁律**：
  1. 若一句话仅用于防止被杠而不推进科学论证 → 直接删除；
  2. 先给核心结论，再给物理/交通机制原因，最后给具体定量适用条件；
  3. 拒绝一切模糊词，全部替换为具体定量条件与观测边界；
  4. 只回应前人文献中真实存在的假设或误解，绝不虚构稻草人；
  5. 彻底清除一切内部代号、工程黑话与验证日志腔（如 `W1.1/W2.4/B2/D6/Lock 2.0/zero-leakage/15-defect`），改用规范的交通流理论与可持续性科学术语。
- 精简 SI 聚焦核心科学方法、Lean 4 定理摘要、完整服务/异常台账及负例/边界条件，将工程日志迁入复现包。
- 编译高精度 PDF、视觉逐页检查、运行 V5 自动化数值/公式/字数/黑话全检器、同步至 `311linux` 并完成干净的本地 Git Commit。
