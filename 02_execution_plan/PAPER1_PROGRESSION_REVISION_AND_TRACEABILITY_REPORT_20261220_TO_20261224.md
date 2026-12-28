# Paper 1 (*Nature Sustainability*) 推进、修改、审稿响应与前后复现对比可追溯报告（`dc1084b` / `b4874ab` → V5 定稿）

- **报告覆盖区间**：`2026-12-20`（独立审稿报告提交）至 `2026-12-24`（V5 全量闭环与 10% 柏林 40 轮 × 6 外循环收敛测试完赛封版）
- **基线提交版本**：
  - `dc1084b`（2026-12-04 范围重置与历史 phase7 终态归档）
  - `b4874ab`（2026-12-16 Paper 1 V4 Gold 初始投稿包及 Stage 0–7 复现基线，接续前期报告 [PAPER1_PROGRESSION_REVISION_AND_TRACEABILITY_REPORT_20260703_TO_20261216.md](file:///E:/papers/Nature_Emissions/02_execution_plan/PAPER1_PROGRESSION_REVISION_AND_TRACEABILITY_REPORT_20260703_TO_20261216.md)）
- **本轮主要 Git 提交链**：
  - `f6f5e9a`（2026-12-20）：完成 7 个完整四层边界微观面板（2,700/2,700 次仿真、80/80 分片审计）、Lean 4.37.1 形式化证明（5 定理 0 `sorry`）、Lock 3.0 中饱和 6 走廊补测、全套 9 张 V5 重构图、9 份纯相对路径 Source Data、V5 主文与精简 SI 重写及 XeLaTeX PDF 编译。
  - `b5f4b5f`（2026-12-24）：完成 `gpu1` 10% 柏林完整边界 **40 内循环 × 最多 6 外循环** 收敛审计（`t47151`/`t47152`/`t47153`，71.26 计算小时），回填 Fig. 5、Source Data Fig. 5、主文、SI Table S11/S12、投稿表单、XeLaTeX PDF 与 `311linux` 远端归档。
  - **本次封版提交**：补齐独立审稿逐条回复信（[Response_to_V4_Independent_Review.md](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Response_to_V4_Independent_Review.md) / `.pdf` / `.docx`）、同步刷新所有 `.docx` 与 `.tex` 消除任何遗留 V4 文件、归档离线核查与前后定量复现对比 JSON（[STAGE8_OFFLINE_EXACT_AUDIT.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE8_OFFLINE_EXACT_AUDIT.json) 与 [STAGE8_V4_VS_V5_BEFORE_AFTER_COMPARISON.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE8_V4_VS_V5_BEFORE_AFTER_COMPARISON.json)）以及本完整可追溯报告。
- **审稿依据文档**：[PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.md](file:///E:/papers/Nature_Emissions/02_execution_plan/PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.md)（22 页独立核查报告）与 [PAPER1_V5_REMEDIATION_PLAN_AND_PIPELINE_20261220.md](file:///E:/papers/Nature_Emissions/02_execution_plan/PAPER1_V5_REMEDIATION_PLAN_AND_PIPELINE_20261220.md)（V5 整改管线）。

---

## 一、本轮整改的总体出发点与核心科学原则

对提交版本 `dc1084b` / `b4874ab`（V4 Gold）的 22 页独立审稿给出了非常清醒、客观的诊断：

1. **核心科学发现真实且极具价值**：M-01 走廊的局部减排与路网增排背离、13 条留出走廊 13/13 相对原策略改善（61/65 跑次改善）与 10/13 净减排，在原有核算口径下均可复算，且无故意造假证据。
2. **但存在九大决定论文可信度的硬伤，直接阻碍冲击 *Nature Sustainability***：
   - 排放主分区遗漏路口内部车道（未开 `withInternal="true"`）；
   - 将期末未插入车辆（`waiting_end`）误述为“实际道路排队车辆”；
   - 预注册外环 6 走廊点预测 MAE（322.26 kg）劣于零预测（285.32 kg），且复合事件阈值由冻结的 150 kg 漂移为 250 kg；
   - 饱和度区间 `[0.484, 0.644]` 存在未观测空白带；
   - Eco-MPC 原策略（180 m）与保护策略（100 m）激活范围不对称，且缺 `causal_eco_mpc.py` 源码；
   - 柏林静态信号对照仅基于单种子 `1001`、缺分通道独立消融、缺周期项 $\Delta T/T_0$ 及奇异性公式未严格化；
   - 10% 柏林全适应两臂均未收敛且跨外循环符号反转，同时把相对原策略改善 $I$（48.13 t）与净减排 $N$ 混淆；
   - 将车载电功率（kW）扩大解释为配电网负荷、将混行公交车辆延误扩大解释为乘客公平性；
   - 稿件超过 *Nature Sustainability* 官方字数红线（摘要 174 词 > 150、正文 3,641 词 > 3,500），混杂内部工程黑话、代码变量名、过度防御句式，以及 Source Data 含私有硬编码路径和缺序列。

本轮 V5 整改严格遵守以下 **五项零容忍原则**：
- **原则 1（彻底实证补齐，拒绝估算替代）**：凡需真实轨迹/仿真才能判定的问题，全部通过 `scheduleurm` 高并行重跑真实仿真（累计新增 **2,700 次完整四层边界微观仿真** + **71.26 计算小时 10% 柏林 40 轮 × 6 外循环收敛测试**），绝不用近似缩放或跳过难点蒙混过关。
- **原则 2（严格保留旧档，新建独立目录）**：原有 V4/Stage 7 资产与失败记录保持只读不动；全部 V5 计算写入独立目录 `05_experiment_runs/stage8_v5_remediation_20261220/`，并与 V4 进行机算前后对比。
- **原则 3（物理与数学严格性）**：用 Lean 4.37.1 对 5 条核心代数定律进行机器零 `sorry` 证明，并用自动化测试校验代码实现与公式/伪代码逐行等价。
- **原则 4（彻底诚实汇报边界与负例）**：按预注册门控如实裁定外环 6 点预测 MAE 限制、S-04/S-01/S-09/Mid-01 局部失败边界、1% 柏林 ±38 t 噪声底噪与 10% 柏林全适应 `BOUNDED_SENSITIVITY_ONLY`，绝不选择性隐藏或夸大外推。
- **原则 5（*Nature Sustainability* 叙事体裁与去防御四原则）**：严格对标 Xia et al. (2023)、Hu et al. (2026)、Wang et al. (2026)，正文 ≤ 3,500 词、摘要 ≤ 150 词、标题 ≤ 10 词，彻底清除工程黑话与过度防御表述。

---

## 二、对 V4 独立审稿意见（22 节）的逐项研判、采纳/部分采纳决议与具体依据

| 编号 | 独立审稿报告章节与具体质疑 | 审前源码与数据核查事实（依据） | 研判决议 | V5 具体落地动作与验证载体 |
|---|---|---|---|---|
| **R-01** | **§04 排放核算边界**：主实验 `edgeData` 未开启 `withInternal="true"`，路口内部车道未纳入主分区，却在正文声称完整核算 | 核查 `stage7_controllers.py:454` 与 `stage1_2:285` 确未设 `withInternal="true"`。但离线复核既有 `run_summary.json` 中 0.5 s 在线 TraCI `by_vclass`（已含内部车道）发现核心结论不仅成立且更强（如 M-08 100% BEV 电耗惩罚扩大 5.3 倍），惟缺空间 4 分区拆解。 | **完全采纳并全量重跑** | 开发 [stage8_complete_micro_runner.py](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/stage8_complete_micro_runner.py) 与 [stage8_intas_lust_complete.py](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/stage8_intas_lust_complete.py)，开启 `withInternal="true"`，建立严格互斥四分区（受控普通路段 + 受控路口内部车道 + 缓冲普通路段 + 缓冲路口内部车道），对全部 **2,700 次** 微观仿真执行 XML 与 0.5 s TraCI 在线总质量对账（最大偏差 **0.1910% < 0.50%**）。 |
| **R-02** | **§05 拥堵崩溃与服务守恒**：`waiting_end` 统计的是 SUMO 期末未插入车辆（insertion backlog），并非道路在途排队车辆；未披露碰撞/瞬移 | 核查 `stage7_controllers.py:992` 确读取 `statistics.xml` `<vehicles waiting="..."/>`。同时发现在关闭拥堵瞬移后，M-01 仍有极个别碰撞/瞬移事件。 | **完全采纳并彻底拆分** | 在所有 V5 运行器中同步实时统计**真实在途停驶排队车辆**（$v < 0.1\text{ m s}^{-1}$ 瞬时停驶车数峰值/均值/P95）与**期末未插入入口需求积压**，并完整输出 loaded/inserted/arrived/running/collisions/teleports 服务守恒台账（主文 Fig. 1c、Fig. 2d、SI Table S1–S3）。 |
| **R-03** | **§06 控制器源码与公式一致性 & 缺失 `causal_eco_mpc.py` & Eco-MPC 范围不对称** | 逐行比对发现 V4 Methods 描述与 `stage1_2` 存在细节偏差；`causal_eco_mpc.py` 仅存于 `311linux`；原 Eco-MPC 激活半径 180 m 而保护臂为 100 m。 | **完全采纳并补齐实证** | (1) 拉回并随包提交 [causal_eco_mpc.py](file:///E:/papers/Nature_Emissions/scripts/stage7_ns_hardcore/vendor_mpc/causal_eco_mpc.py) 及 `SPEC.md`；(2) 新增完全对称 100 m 作用范围的 `eco_mpc_kamal_sig100` 跑遍 M-01 ($n=10$) 与 13 留出走廊 ($n=3$，196 runs，面板 R2.2），证实 100 m 原 Eco-MPC 崩塌程度完全相同（`+2,079.2` vs 180 m `+1,973.5 kg`, $p=0.893$）；(3) 新增拆分 Ch.3 独立消融臂 `eco_3ch_pregreen_only` 与 `eco_3ch_gapguard_only`；(4) 通过 [stage8_v5_manuscript_auditor.py](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/stage8_v5_manuscript_auditor.py) 5/5 自动化代码-公式一致性校验。 |
| **R-04** | **§07 理论公式与信号对照**：公式 (1) 漏周期项 $+\Delta T/T_0$；原公式 (2) 与 AMF 在 $\rho_0 \ge 1$ 或 $B_{\text{fixed}} \le 0$ 处奇异；静态克隆仅用单种子 `1001` 且缺真实感应早断遥测 | 核查确有 $\Delta T$ 变化（M-01 平均周期由 85.24 s 缩至 72.79 s），外环 S-02 存在 $\rho_0 = 1.437 > 1$。 | **完全采纳并升级为形式化证明 + 5 种子对照** | (1) 用 **Lean 4.37.1**（[FormalCapacityAndEmissionLaws.lean](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/FormalCapacityAndEmissionLaws.lean)）完成 5 条核心代数定理的零 `sorry` 机器证明，补充完整周期项 $\Delta T/T_0$，并用无奇异性的精确活动-强度-交互恒等式 $\Delta E = e_0\Delta D + D_0\Delta e + \Delta D\Delta e$ 替代奇异公式；(2) 构建 **5 种子基线均值匹配固定配时克隆**（[stage8_build_5seed_static_clones.py](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/stage8_build_5seed_static_clones.py)，面板 R2.3，450 runs）；(3) 在 SUMO 中逐周期实测 $\Delta G, \Delta T, \Delta L_4, \Delta h_{\text{late}}, \Delta Q_x$ 与真实早断比例 $\Delta f_{\text{early}}$（Fig. 3a–c）。 |
| **R-05** | **§08–10 预注册盲测、统计推断与饱和度空窗**：复合事件阈值由冻结 150 kg 漂移至 250 kg；“<4.4% 偏差”掩盖逐走廊 MAE 322.26 > 零基线 285.32 kg；`all_13` 键错误；`[0.484, 0.644]` 存在饱和度空白；需披露 S-01/S-09/S-04 负面结果 | 离线审计 [STAGE8_OFFLINE_EXACT_AUDIT.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE8_OFFLINE_EXACT_AUDIT.json) 100% 证实所有问题。 | **完全采纳并填补空白带** | (1) 严格按冻结 **150 kg**（并列报告 **250 kg** 敏感性）重算 Lock 2.0 全部指标，主动披露逐走廊 MAE（306.3 / 307.6 vs 零基线 274.4 kg）并诚实将 R2 定位为“风险排序（AUROC=0.800）与群体方向筛查有效，临界单点量级不可预测”；(2) 彻底修复 `all_13` 统计 bug；(3) 实施 **Lock 3.0 前瞻预注册**（[PREREGISTRATION_FREEZE_MIDBAND_LOCK3.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/preregistration_locks/PREREGISTRATION_FREEZE_MIDBAND_LOCK3.json)），提取 6 条全新中饱和走廊（`berlin_mid_c01..c06`, $\max\rho_0\in[0.491, 0.630]$，面板 R2.5，180 runs），填补全部空白带并如实披露 `Mid-01` 单种子分岔与 `Mid-06` 原策略省油反例；(4) 在 Fig. 5a 与 Table S12 中完整呈现全部负例与失效区。 |
| **R-06** | **§11–12 柏林都市耦合与收敛真实性**：10% 柏林 `A`（15 轮 × 3 外循环）两臂均未收敛（`r_fp = 0.080 / 0.117`）且跨外循环符号反转；48.13 t 是相对原策略改善 $I$ 而非净减排 $N$；微-宏接口参数未完全披露 | 源码与 `stage7_10pct_msa_A_summary.json` 100% 证实。 | **完全采纳并完成 40 轮 × 6 外循环收敛攻坚** | (1) 在 Methods 明确写出耦合传递函数、$f_C\in[0.35,1.10]$、$f_v\in[0.70,1.10]$、Robbins–Monro 步长 $\lambda_k=(k+1)^{-0.75}$ 与严格收敛门控（$r_{\text{fp}}<0.03$ 且末两轮同号）；(2) 修复 `stage2_1_berlin_outer_loop_coupler.py` 的 7,200 s 硬超时与 `stage8_berlin_10pct_convergence.py` 的队列字段 bug，在 `gpu1` 完成 **71.26 计算小时** 的 **40 内循环 × 最多 6 外循环完整边界测试**（`t47151`/`t47152`/`t47153`）；(3) 得到更具洞察的**非对称收敛实证**：放行保护第 3 轮严格收敛（`0.025 < 0.03`），原策略跑满 6 轮仍不收敛（`0.069 > 0.03`），严格维持 `BOUNDED_SENSITIVITY_ONLY` 裁决，绝不夸大为收敛均衡减排；全文与所有图表严格分离 $I$ 与 $N$。 |
| **R-07** | **§13 外部效度、五城角色、能源与公平措辞**：TEU 速度/流量指标需分清；五城角色不同（两城无微观生态驾驶）；车载电功率 ≠ 配电网负荷；公交车辆延误 ≠ 乘客公平影响 | 100% 证实；原文确存在把车载 kW 与公交车辆时间损失向配电网/乘客公平性外推的措辞问题。 | **完全采纳并严格收紧边界** | (1) 主表 Table 1 清晰界定五城三类独立证据角色；(2) TEU 验证如实展示流量 $r=0.511$ 与速度均差（实测 37.3 vs 仿真 36.5 km h⁻¹，ED Fig. 1a）；(3) InTAS 12 与 LuST 8 全量重跑完整四层边界（面板 R2.6a/b，594 runs），如实报告固定路径门控效应与动态绕行增排；(4) 严格改用**车队瞬时车载牵引电功率（vehicle-side kW，明确标注非配电变电站负荷）**与**混行公交车辆延误（vehicle-level time loss，明确标注非乘客加权公平指标）**。 |
| **R-08** | **§14–15 科研诚信与选择性呈现**：合规图隐匿 M-02 `(1.0, 0.4)` 尾部；单信号只画红灯子集；柱图截断；声明“15项缺陷关闭”过于绝对 | 100% 证实。 | **完全采纳并零隐藏重绘** | 彻底取消截断柱图（改用清晰对称对数轴 `symlog`）；合规图（Fig. 4c）完整保留并标注 M-02 `(1.0, 0.4)` `+433.7 kg` 崩塌单元；单信号图（ED Fig. 3a）同时呈现全部 18 相位（主）与 8 红灯相位（子集）；清除一切“15 缺陷全部关闭”等内部工程自夸表述。 |
| **R-09** | **§16–20 体裁规范、图 1 重构、Source Data 与写作风格**：超 NS 字数限制、工程日志腔与过度防御、图 1 缺乏宏观叙事、Source Data 含硬编码私有路径且缺序列 | 核查 V4 摘要 174 词（超 150）、正文 3,641 词（超 3,500），旧 Source Data 脚本含绝对路径。 | **完全采纳并全面重构** | (1) 主文重写至 **标题 9 词/61 字符、摘要 150 词、正文 3,487 词 ≤ 3,500 词、Methods 1,157 词、37 篇顺排文献**；(2) 严格贯彻 4 项反过度防御写作铁律，仿照 Xia et al. (2023)、Hu et al. (2026)、Wang et al. (2026) 的 *Nature Sustainability* 风格，实现 **0 内部黑话 / 0 代码变量 / 0 过度断言**；(3) 重构 **Fig. 1**（柏林 7,652 路段真实地图 + M-01 真实几何与四层边界 + 实测 0.5 s 轨迹与绿灯波形 + 嵌套边界对照与分离服务台账 + 五城三角色框架）；(4) 重写纯相对路径 [generate_source_data_v5.py](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/04_Source_Data/generate_source_data_v5.py) 生成 9/9 无空表、无私有路径、100% 对应图元的 `.xlsx`；(5) 精简 SI 至 9 页核心科学附表（Table S1–S12）。 |
| **R-10** | **§01/21 策略建议**：“暂不扩大实验规模，优先只解决三项可信度问题” | 反对盲目扩城/扩算法完全正确；但仅靠离线统计无法获得路口内部车道四分区拆解、真实在途排队、5 种子固定配时、100 m 对称 Eco-MPC、中饱和空白带与 10% 柏林 40 轮收敛这 6 项直接决定审稿人信任的实证证据。 | **部分采纳（不扩研究范围，实施外科手术式实证补齐）** | 严格不增加新城市、不增加新算法家族、不改变首篇范围，仅针对审稿报告指出的 7 个实证缺口执行高度聚焦的高并行补测（2,700 微观跑次 + 71.26 h 10% 柏林收敛审计），用无可辩驳的一手实证彻底封死审稿漏洞。 |

---

## 三、本轮新增与重跑的完整计算任务、故障定位与修复全台账

所有服务器计算严格通过 `scheduleurm` 调度执行，**严格排除 `cpu1`/`cpu2`**，不干扰集群内任何其他既有运行任务（`v40_remediatio`、`hegel_o2o`、`sensing-compre`），所有大数据分析均在服务端完成，仅回拉紧凑验证清单。

### 3.1 Stage R1：离线精确审计（零新仿真算力）
- **脚本**：[stage8_offline_exact_audit.py](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/stage8_offline_exact_audit.py)
- **产物**：[STAGE8_OFFLINE_EXACT_AUDIT.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE8_OFFLINE_EXACT_AUDIT.json)
- **作用**：在消耗任何算力前，精确核实了独立审稿报告的全部核心统计（如 Lock 2.0 冻结 150 kg MAE 320.92 vs 零基线 285.32 kg、既有 `by_vclass` 在线 TraCI 含内部车道的双边界一致性、碰撞/瞬移清单），避免盲目重跑。

### 3.2 Stage R2：7 个完整四层边界微观面板（HPC `node001`–`node007`，2,700 / 2,700 跑次）
- **调度与归并校验**：80 个独立分片 + 严格服务端归并核验任务 **`t47131`**（`node007`, `exit 0`, `all_audits_passed = True`），产物 [STAGE8_V5_MASTER_MANIFEST.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE8_V5_MASTER_MANIFEST.json)。
- **关键故障拦截与修复**：面板 R2.4 初次运行中有 20 个跑次触发 NFS XML 落盘竞态（`edgeData.xml` 未完全 flush 即被读取）；立即在 `stage8_complete_micro_runner.py` 增加最长 15 s `</meandata>` 落盘尾标等待，由定向修复任务 **`t47113`** 完整重跑该 20 跑次，最终 180/180 全部通过校验（`max_diff = 0.1549%`）。

| 面板 | 实验内容与规模 | 分片数 / 回执 | 完成跑次 | 缺失 / 重复 / 泄漏 | 对账失败 ($\ge 0.5\%$) | XML vs 实时轨迹最大偏差 | 审计结论 |
|---|---|---:|---:|---:|---:|---:|---|
| **R2.1** | 柏林 26 核心走廊（M-01 $n=20$、其余 25 条 $n=5$；含拆分 Ch.3、GLOSA、纯红灯） | 24 / 24 | 1,100 | 0 / 0 / 0 | 0 | **0.1910%** | **PASSED** |
| **R2.2** | 对称作用域 Eco-MPC（180 m、匹配 100 m、100 m 绿灯放开、100 m 三通道；M-01 + 13 留出走廊） | 8 / 8 | 196 | 0 / 0 / 0 | 0 | **0.1709%** | **PASSED** |
| **R2.3** | 5 种子基线均值匹配固定配时克隆 DiD（柏林内城 14 走廊） | 12 / 12 | 450 | 0 / 0 / 0 | 0 | **0.1675%** | **PASSED** |
| **R2.4** | 4 阶段电动化 + 车载电功率 kW + 1-Hz EPA MOVESTAR + 公交车辆延误（M-01 $n=10$, M-08 $n=5$） | 6 / 6 | 180 | 0 / 0 / 0 | 0 | **0.1549%** | **PASSED** |
| **R2.5** | Lock 3.0 前瞻中饱和 6 走廊（`berlin_mid_c01..c06`, $\max\rho_0\in[0.491, 0.630]$, $n=5$） | 6 / 6 | 180 | 0 / 0 / 0 | 0 | **0.1387%** | **PASSED** |
| **R2.6a** | 因戈尔施塔特全城（`InTAS`）12/12 走廊，F & R，完整四层边界（$n=3$） | 12 / 12 | 294 | 0 / 0 / 0 | 0 | **0.0095%** | **PASSED** |
| **R2.6b** | 卢森堡全城（`LuST`）8/8 走廊，原生固定 vs 感应信号，F & R，完整四层边界（$n=3$） | 12 / 12 | 300 | 0 / 0 / 0 | 0 | **0.0305%** | **PASSED** |
| **合计** | **3 座城市、52 条走廊、7 个微观完整边界实验面板** | **80 / 80** | **2,700** | **0 / 0 / 0** | **0** | **0.1910%** | **100% PASSED** |

### 3.3 Stage R3：10% 柏林 40 内循环 × 最多 6 外循环收敛攻坚（`gpu1`，71.26 计算小时）
- **故障 1 根因定位与修复（`t47093` / `t47127`）**：经排查并非 OOM（`gpu1` 可用内存 498 GB，Java 仅占 21–24 GB），而是 [stage2_1_berlin_outer_loop_coupler.py](file:///E:/papers/Nature_Emissions/scripts/stage2_breakthrough/stage2_1_berlin_outer_loop_coupler.py) 第 319 行存在硬编码 `timeout=7200`（2 小时），导致 40 轮 MATSim 单次运行超时中断。已修复为可配置环境变量 `MATSIM_STEP_TIMEOUT_S`（默认 43,200 s = 12 h）并将 `qsim.numberOfThreads` 合理封顶至 `min(threads, 12)`。
- **故障 2 实时拦截与修复（`t47150`）**：在监控首次重跑 `t47150` 时发现 [stage8_berlin_10pct_convergence.py](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/stage8_berlin_10pct_convergence.py) 读取 SUMO 队列统计键 `n_queued_eps` 而非新 schema 键 `n_queued_open`，导致 M-01 `fc` 被错算为 `1.0`。立即取消 `t47150`、清除无效 `F/` 缓存、修复为 `.get("n_queued_open", .get("n_queued_eps", 0))` 并在 `gpu1` 逐位核验真实 `fc`（M-01 `eco_ead = 0.43667`, `eco_3ch_protected = 0.97473`），随后拆分为无锁冲突的三路并行任务全部跑通：

| 任务 ID（`gpu1`） | 计算内容 | 实际耗时 | 最终验证结论 |
|---|---|---:|---|
| `t47151` | 10% 柏林 `F`（3 策略全边界）+ 40 轮全适应 `A` 基线 `no_eco` | 7.18 h (`1,741 s + 24,101 s`) | `F` 全城日改善 **$I = +29.69\text{ t day}^{-1}$**（4 种排放模型 $+28.70\text{–}+30.96\text{ t}$），$N=-2.84\text{ t}$；3 km 高峰区 **$I=+3.23\text{ t}$、$N=+0.10\text{ t}$**；`A` 基线 15,907.11 t（小汽车）/ 18,205.03 t（含 UBA 公交）。 |
| `t47153` | 10% 柏林全适应 `A`：`eco_3ch_protected`（40 轮 × 最多 6 外循环） | 20.39 h (`73,392 s`) | **第 3 外循环严格收敛**：$r_{\text{fp}} = 0.1620 \to 0.1479 \to \mathbf{0.0253 < 0.03}$，阻尼步长 `0.0111 < 0.015`。 |
| `t47152` | 10% 柏林全适应 `A`：`eco_ead`（40 轮 × 全部 6 外循环） | 43.69 h (`157,289 s`) | **跑满 6 轮仍未收敛**：$r_{\text{fp}} = 0.5500 \to 0.1106 \to 0.1224 \to 0.0980 \to 0.0770 \to \mathbf{0.0691 > 0.03}$。 |
| 合并验证 | [stage8_merge_r3_convergence.py](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/stage8_merge_r3_convergence.py) | < 1 s | 校验 4 份子摘要配置完全一致，产出权威清单 [STAGE8_R3_CONVERGENCE_SUMMARY.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE8_R3_CONVERGENCE_SUMMARY.json)，跨外循环含公交 $I = [+6.84, +137.92, -41.92, +168.06, +148.94, +2.75]\text{ t day}^{-1}$，严格裁定 `BOUNDED_SENSITIVITY_ONLY`。 |

---

## 四、V4（`b4874ab`）与 V5（当前定稿）定量前后复现对比总表

以下全部数据均由 [stage8_generate_before_after_comparison.py](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/stage8_generate_before_after_comparison.py) 直接从 `b4874ab` 归档清单与 V5 最新权威清单机算生成，完整 JSON 见 [STAGE8_V4_VS_V5_BEFORE_AFTER_COMPARISON.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE8_V4_VS_V5_BEFORE_AFTER_COMPARISON.json)：

| 核查维度 / 关键指标 | V4 Gold (`b4874ab`) 原值与口径 | V5 Final (`2026-12-24`) 完整边界新值 | 前后对比研判与物理/方法依据 |
|---|---|---|---|
| **稿件体裁与字数合规** | 标题 10 词 / 86 字符；摘要 **174 词**（超限）；正文 **3,641 词**（超限）；含工程黑话 | 标题 **9 词 / 61 字符**；摘要 **150 词**；正文 **3,487 词**；Methods 1,157 词；37 篇顺排文献；**0 黑话 / 0 代码变量 / 0 过度断言** | 100% 满足 *Nature Sustainability* Article 硬性投稿红线。 |
| **微观排放审计与形式化证明** | 未开启 `withInternal`；未强制 XML vs TraCI 对账；无机器定理证明 | **2,700 / 2,700** 次全开启 `withInternal="true"`，XML vs 0.5 s TraCI 最大偏差 **0.1910%**；Lean 4.37.1 **5 定理 0 `sorry`** | 彻底消除“排放边界口径与文本不符”与“公式奇异性”两大致命漏洞。 |
| **柏林焦段 M-01 ($n=20$)** | 仅普通路段：原策略全网 `+1,725.87 kg`（受控 `-63.00 kg`）；保护 `-24.43 kg`；把 `waiting_end` 混称为排队 | 完整 4 分区：原策略全网 **`+1,711.29 kg`**（受控含路口 **`-76.91 kg`**，受控普通 `-63.00 kg` 逐位吻合）；保护 **`-24.55 kg`**（$I=+1,735.84\text{ kg}$）；**真实在途停驶排队 `108.6 → 864.5 → 99.0 辆`**，严格分离期末未插入 `10.4 → 426.6 → 3.3 辆`；拆分单组件消融：时距保护 `-44.27 kg`、绿前释放 `-38.46 kg` | 核心符号反转在计入路口内部车道后完全稳健，且服务口径完全纠偏。 |
| **柏林内城 14 走廊 ($n=5/20$)** | 仅普通路段：原策略均值 `+81.66 kg`（中位 `+11.68`），**13/14 增排** | 完整 4 分区：原策略均值 **`+135.42 kg`**（中位 `+13.91`），**14/14 全部增排**（$p=0.000122$）；其中路口内部车道单独贡献中位 `+2.45 kg`（13/14 为正） | 纳入路口内部车道后，原策略增排普遍性从 13/14 升至 **14/14**，结论更强。 |
| **柏林 13 留出走廊 + 新测中饱和 6 走廊** | 仅普通路段：保护策略 $I>0$ **13/13**（`+63.68 kg`），净减排 $N>0$ **10/13**（`-8.65 kg`）；`[0.484, 0.644]` 存在空白带 | 完整 4 分区：13 留出走廊 $I>0$ **13/13**（`+61.70 kg`, $p=0.00024$），净减排 $N>0$ 升至 **11/13**（`-7.29 kg`, 中位 `-1.61 kg`, $p=0.0266$）；干净 12 走廊均值 `-56.99 kg`（11/12 净减排）；**新增 Lock 3.0 中饱和 6 走廊**（`0.491–0.630`）：原策略 5/6 增排，保护策略 **6/6 中位数净减排**（5/6 均值净减排，诚实披露 `Mid-01` 种子 1004 崩塌与 `Mid-06` 反例） | 独立留出净减排率从 10/13 提升至 11/13，并彻底填补中饱和空白带。 |
| **外环 6 走廊 Lock 2.0 预注册预测** | 强调组均值偏差 ~4.3%，弱化逐点 MAE（320.92 vs 零基线 285.32 kg），且阈值漂移 150 → 250 kg | 完整 4 分区零重调：组均值偏差 `-3.38% / +0.62%`，逐点 MAE **`306.25 / 307.59` vs 零基线 `274.40 kg`**，同时报告冻结 **150 kg** 与 **250 kg** 口径（均 `AUROC = 0.800`，Brier `0.141 / 0.138` vs 常数基线 `0.139`）；$I$ 方向预测 6/6 正确（MAE `111.00 < 115.38 kg`） | 彻底消除选择性报喜，科学准确地界定可预测性边界。 |
| **柏林内城 14 走廊静态信号 DiD** | 仅基于单种子 `1001` 基线绿灯克隆 | **5 种子基线均值匹配固定配时克隆**（450 次完整边界仿真）：感应 − 固定 DiD 均值 **`+70.27 kg h⁻¹`**（中位 **`+10.86 kg h⁻¹`**，**12/14 为正**，$p=0.00855$）；$\Delta G = -1.52\text{ s}$（感应）vs $-0.03\text{ s}$（固定） | 因果识别不再依赖单一种子，具备严格的非参数跨走廊统计显著性。 |
| **Eco-MPC 跨算法泛化（13 留出走廊）** | 原臂 180 m vs 保护臂 100 m（范围不对称）；缺 `causal_eco_mpc.py` 源码 | 归档 `causal_eco_mpc.py` 并新增**严格对称 100 m** 原 Eco-MPC（`+2,079.24 kg` vs 180 m `+1,973.54 kg`, $p=0.893$）；100 m 绿灯放开 `I = +2,064.67 kg`，100 m 三通道保护 `I = +2,008.69 kg`（**13/13 改善、11/13 净减排**） | 彻底排除“距离范围不公平”替代解释。 |
| **100% 电动化与混行公交外溢（M-01 / M-08）** | 仅普通路段；措辞外推至“配电网负荷”与“乘客公平” | 完整 4 分区：M-01 原策略 **`+830.19 kWh`**（保护 `-41.05 kWh`）、**95% 车载瞬时功率 `+1,412.73 kW`**（保护 `-121.36 kW`）、柴油公交碳排 `+76.59 kg`（+26.6%）、**混行公交车辆延误 `+47,091 veh-s`**（+13.1 车·小时）；M-08 `+10.21` vs `-2.71 kWh`；严格限定为车载电功率与车辆级公交延误 | 物理口径更完整（含内部车道电耗），且完全消除政策过度外推。 |
| **跨城全网微观复现（InTAS 12 & LuST 8）** | 仅普通路段；InTAS 固定路径与绕行差异未充分拆解 | 全量重跑完整 4 分区（594 runs，最大对账误差 0.0305%）：InTAS 绕行 `R` 原策略 `+96.70 kg`（`+1.71 g/km`, 11/12, $p=0.0269$）、保护 `I=+17.42 kg`；LuST 感应绕行 `R` 原策略 `+218.06 kg`（8/8, $p=0.0078$）、保护 `I=+93.11 kg`（7/8, $p=0.0234$），LuST 感应 − 固定 DiD **`+272.17 kg`**（$p=0.0078$）；同时诚实报告两城固定路径 `F` 门控效应 | 完整边界下动态绕行跨城复现全面成立，固定路径门控如实呈现。 |
| **10% 柏林城域耦合（526k 智能体）** | `F` 仅普通路段耦合（`I=+26.22 t, N=-1.92 t`）；`A`（15 轮 × 3 外循环）两臂均不收敛（`0.080 / 0.117`），含公交 `I = [-97.35, -144.93, +47.05] t` | **完整 4 分区耦合 `F`**：全城日 **`I = +29.69 t`**（4 模型 `+28.70–+30.96 t`）、$N = -2.84\text{ t}$，3 km 高峰区 **`I = +3.23 t`、净减排 `N = +0.10 t`**；**40 轮 × 6 外循环 `A`（71.26 h）**：**保护臂第 3 轮严格收敛（`r_fp = 0.0253 < 0.03`）**，原臂跑满 6 轮仍不收敛（`r_fp = 0.0691 > 0.03`），含公交 `I = [+6.84, +137.92, -41.92, +168.06, +148.94, +2.75] t` → 维持 `BOUNDED_SENSITIVITY_ONLY` | 既确认了“保护策略物理稳定都市耦合均衡”的新发现，又坚守了不夸大未收敛全城减排的学术底线。 |

---

## 五、数学形式化证明与“代码—公式—图表—稿件”四维一致性审计

1. **Lean 4.37.1 形式化证明**（[FormalCapacityAndEmissionLaws.lean](file:///E:/papers/Nature_Emissions/scripts/stage8_v5_remediation/FormalCapacityAndEmissionLaws.lean)）：
   - `exact_four_term_capacity_ratio`（四项精确通行能力比，显式包含周期项 $T_0/T_s$）
   - `exact_four_channel_loss_identity`（四通道精确放行能力损失恒等式及高阶余项）
   - `exact_activity_intensity_identity`（无奇异性活动量–排放强度–交互精确恒等式）
   - `exact_multistratum_emission_decomposition`（多空间层精确守恒与求和可加性）
   - `paired_improvement_vs_net_saving`（$I - N = \Delta E_e$，形式化证明当 $\Delta E_e > 0$ 时 $I>0$ 绝不蕴含 $N>0$）
   - 全部 5 定理编译退出码 `0`，**0 `sorry`**、**0 非标准公理**。
2. **自动化全检审计**（[STAGE8_V5_MANUSCRIPT_AUDIT.json](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE8_V5_MANUSCRIPT_AUDIT.json)）：
   - `code_formula_alignment`: **5/5 PASSED**（SHA-256 冻结校验 + 绿灯释放 + 4.5 s 绿前释放 + 2.6 s 时距保护 + Lean 4 零 `sorry`）
   - `main_manuscript` & `supplementary_information`: **PASSED**（0 黑话、0 代码变量、0 过度断言、0 `PENDING`）
   - `source_data`: **9/9 PASSED**（0 空工作表、0 私有硬编码路径）
   - **PDF 逐页字符与视觉审计**：主文 PDF（18 页）、SI PDF（9 页）、Cover Letter PDF（2 页）、Reporting Summary PDF（2 页）及逐条回复信 PDF 全部 **0 异常 LaTeX 符号**，全部 9 张主图/扩展数据图高分辨率目视检查零重叠。

---

## 六、本轮交付的完整可复现文件映射表与一键复现验证命令

### 6.1 核心定稿与回复信（`.md` / `.pdf` / `.docx` / `.tex` 全面同步至 V5 Final）
- **主文**：[NS_Main_Manuscript_Submission.md](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/01_Main_Manuscript/NS_Main_Manuscript_Submission.md) | [NS_Main_Manuscript_Submission.pdf](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/01_Main_Manuscript/NS_Main_Manuscript_Submission.pdf) | [NS_Main_Manuscript_Submission.docx](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/01_Main_Manuscript/NS_Main_Manuscript_Submission.docx) | [NS_Main_Manuscript_Submission.tex](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/01_Main_Manuscript/NS_Main_Manuscript_Submission.tex)
- **补充材料**：[NS_Supplementary_Information.md](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/02_Supplementary_Information/NS_Supplementary_Information.md) | [NS_Supplementary_Information.pdf](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/02_Supplementary_Information/NS_Supplementary_Information.pdf) | [NS_Supplementary_Information.docx](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/02_Supplementary_Information/NS_Supplementary_Information.docx)
- **期刊投稿信（Cover Letter）**：[Cover_Letter_Nature_Sustainability.md](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Cover_Letter_Nature_Sustainability.md) | [Cover_Letter_Nature_Sustainability.pdf](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Cover_Letter_Nature_Sustainability.pdf) | [Cover_Letter_Nature_Sustainability.docx](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Cover_Letter_Nature_Sustainability.docx)
- **V4 独立审稿逐条回复信（Response Letter）**：[Response_to_V4_Independent_Review.md](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Response_to_V4_Independent_Review.md) | [Response_to_V4_Independent_Review.pdf](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Response_to_V4_Independent_Review.pdf) | [Response_to_V4_Independent_Review.docx](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Response_to_V4_Independent_Review.docx)
- **报告摘要与政策核查表**：[Nature_Portfolio_Reporting_Summary.md](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Nature_Portfolio_Reporting_Summary.md) | [.pdf](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Nature_Portfolio_Reporting_Summary.pdf) | [.docx](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Nature_Portfolio_Reporting_Summary.docx) | [Editorial_Policy_Checklist_and_Declarations.md](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/05_Editorial_Submission_Forms/Editorial_Policy_Checklist_and_Declarations.md)
- **9 张高分辨率主图与扩展图**：[03_Figures_HighRes/](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/03_Figures_HighRes)（`Fig1`–`Fig5`、`Extended_Data_Fig1`–`Extended_Data_Fig4` 各含 `.pdf` 与 300 DPI `.png`）
- **9 份纯相对路径 Source Data**：[04_Source_Data/](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/04_Source_Data)（含 [generate_source_data_v5.py](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/04_Source_Data/generate_source_data_v5.py)）
- **审稿、推进、输出与前后对比档案**：
  - 独立审稿报告：[PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.md](file:///E:/papers/Nature_Emissions/02_execution_plan/PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.md) | [.pdf](file:///E:/papers/Nature_Emissions/02_execution_plan/PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.pdf)
  - 整改方案与执行摘要：[PAPER1_V5_REMEDIATION_PLAN_AND_PIPELINE_20261220.md](file:///E:/papers/Nature_Emissions/02_execution_plan/PAPER1_V5_REMEDIATION_PLAN_AND_PIPELINE_20261220.md) | [PAPER1_V5_REMEDIATION_EXECUTION_REPORT_20261220.md](file:///E:/papers/Nature_Emissions/02_execution_plan/PAPER1_V5_REMEDIATION_EXECUTION_REPORT_20261220.md)
  - 可复现清单与前后对比 JSON：[verified_manifests/](file:///E:/papers/Nature_Emissions/07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests)（包含 `STAGE7_MASTER_VERIFICATION_MANIFEST.json`、`STAGE8_OFFLINE_EXACT_AUDIT.json`、`STAGE8_V5_MASTER_MANIFEST.json`、`STAGE8_R3_CONVERGENCE_SUMMARY.json`、`STAGE8_V4_VS_V5_BEFORE_AFTER_COMPARISON.json`、`STAGE8_V5_MANUSCRIPT_AUDIT.json`）

### 6.2 本地一键复现全部图表、附表、Source Data、前后对比、PDF/DOCX 与审计命令
```powershell
# 1. 验证 Lean 4 形式化定理证明（5 定理 0 sorry）
lean scripts/stage8_v5_remediation/FormalCapacityAndEmissionLaws.lean

# 2. 重新生成 9 张 V5 矢量图与 9 份纯相对路径 Source Data
python scripts/stage8_v5_remediation/stage8_build_v5_all_figures.py
python 07_submission_package_paper1_ns/04_Source_Data/generate_source_data_v5.py

# 3. 重新生成精简 SI、V4 vs V5 前后定量对比 JSON 与全自动稿件/代码一致性审计
python scripts/stage8_v5_remediation/stage8_build_v5_si.py
python scripts/stage8_v5_remediation/stage8_generate_before_after_comparison.py
python scripts/stage8_v5_remediation/stage8_v5_manuscript_auditor.py `
  --main-md 07_submission_package_paper1_ns/01_Main_Manuscript/NS_Main_Manuscript_Submission.md `
  --si-md 07_submission_package_paper1_ns/02_Supplementary_Information/NS_Supplementary_Information.md `
  --source-data-dir 07_submission_package_paper1_ns/04_Source_Data `
  --out-json 05_experiment_runs/stage8_v5_remediation_20261220/STAGE8_V5_MANUSCRIPT_AUDIT.json

# 4. 一键编译全套 XeLaTeX PDF、DOCX 与 TEX 交付件
python scripts/stage8_v5_remediation/compile_ns_v5_pdfs.py --only all
```
