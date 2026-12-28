# MATSim-SUMO 低碳驾驶反噬研究执行计划

## 2026-10-04 当前执行顺序

现行依据为 `NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md`、`NATURE_SUBJOURNAL_EXECUTION_MATRIX.csv` 和 `../03_experiment_design/CONFIRMATORY_EXPERIMENT_PROTOCOL.md`。

最高优先级为**统一可信核算 -> 机制干预 -> 独立预测 -> 部署决策**。先完成T94/T104及T105核算原型，T92/T93同步组织已有证据；继而4运行接口小试、T89第五候选、converged/calibrated census和分层面板。T113先确定泛化范围，再由T97划分开发与独立地点。

T98-T101/T107实施微观机制干预，T102-T103比较跨尺度策略排序及城市行为来源。T106专门评价事前预测，分开transfer-only与micro-informed；大规模覆盖/政策搜索及等资源部署比较放在T108。预测失败不阻止如实报告或有限直接仿真，但限制预测指导部署的适用范围。

论文以R1跨尺度策略评价、R2收益有效域预测、R3条件部署决策三个结果主题为骨架；五条证据链为其提供支撑。C1/C3服务R1，C2/C4服务R2，C5及C2/C3服务R3。核算、校准和复现是所有结果的基础。当前中心命题是物理与行为关系能否预测减排价值并指导匹配部署，不预设其成立。

研究不再采用混合分母瀑布图归因、症状计数式相变判定或只让减排样本进入城市层的筛选规则。所有量的现行定义见 `../07_manuscript_materials/THEORY_OPERATIONAL_DEFINITIONS.md`。

## 历史执行记录

## 0. 执行原则

本项目按“理论先验 -> 最小可行验证 -> 闭环耦合 -> 主文五条证据链 -> 补充稳健性”的顺序推进。不要一开始铺开所有实验变量；先证明核心机制，再扩展政策和城市异质性。

核心论文命题：

**低碳驾驶控制的微观收益不能线性外推到城市尺度，因为车辆层排放收益、瓶颈层容量代价和城市层行为反馈共同决定最终排放。**

Nature 主线应表述为：**在什么物理机制和行为反馈条件下，微观低碳收益会被保留、放大、削弱或反转。** 本文不是比较所有生态驾驶算法谁最好，而是证明微观低碳控制必须经过车辆层、瓶颈层和城市行为层的闭环检验；只有在保护瓶颈 discharge 并约束 induced demand / route side effects 的条件下，微观收益才可能在城市级被保留或放大。

主文五条证据链：

1. 耦合框架改变结论。
2. 存在有效域和相变边界。
3. 城市级反弹来自可分解的行为反馈。
4. 增排反噬来自可解释的交通流物理机制。
5. discharge-protected eco-driving 可以缓解反噬。

## 1. 阶段路线

### Phase 0：资产盘点与环境确认

目标：明确现在能立刻做什么、缺什么。

已知结果：

- SUMO 可用：`D:\Sumo\bin\sumo.exe`，版本 1.25.0。
- Java 不在 PATH，但 PyCharm JBR 可用：`D:\PyCharm 2025.2.5\jbr\bin\java.exe`，OpenJDK 21。
- 项目本地 Maven 可用：`tools/maven/apache-maven-3.9.11`，不纳入 Git。
- MATSim runtime runner 已可用：`tools/matsim_runner`，当前固定 `org.matsim:matsim:2025.0`，`scripts/run_matsim_runtime.ps1 -CheckRuntime -SkipBuild` 已通过。
- Synthetic MATSim B0 0-iteration smoke test 已通过，报告：`05_experiment_runs/phase2_matsim_synthetic_smoke/SMOKE_TEST_REPORT.md`。
- Synthetic MATSim B1-B3 0-3 iteration behavior checks 已通过，报告：`05_experiment_runs/phase2_matsim_synthetic_smoke/BEHAVIOR_CHECK_REPORT.md`。
- Synthetic MATSim B0-B3 0-20 iteration behavior ablation 已通过，报告：`05_experiment_runs/phase2_matsim_synthetic_behavior_ablation/BEHAVIOR_ABLATION_20IT_REPORT.md`。
- Synthetic outer-loop static feedback MVP 已通过，报告：`05_experiment_runs/phase3_outer_loop_feedback_mvp/FEEDBACK_MVP_REPORT.md`。
- MATSim micro-region trip-slice handoff 已完成，报告：`05_experiment_runs/phase3_outer_loop_feedback_mvp/TRIP_SLICE_HANDOFF_REPORT.md`。
- Synthetic SUMO micro-region smoke 已通过，报告：`05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_MICRO_SMOKE_REPORT.md`。
- Synthetic SUMO-derived measured feedback 已生成，报告：`05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_DERIVED_FEEDBACK_REPORT.md`，反馈表：`05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_tables/sumo_derived_micro_region_feedback_v1.csv`。
- Synthetic SUMO-derived MATSim reinjection 已完成初版，报告：`05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_DERIVED_REINJECTION_REPORT.md`，对比表：`05_experiment_runs/phase3_outer_loop_feedback_mvp/summary_sumo_derived_feedback_v1_20it.csv`。
- 当前目录 `E:\papers\Nature_Emissions` 已建立研究包、执行计划、文献证据表和本地 Git 仓库。
- 已隔离复制可复用 SUMO 场景到 `04_simulation_assets/sumo/berlin_mitte_best`，后续实验只使用本地副本，不直接引用外部项目目录。
- Open Berlin 已作为本地真实路网候选跑通 `v6.4 / 1pct / 0it` standalone smoke；原始仓库和 2GB 输出均作为外部资产忽略，项目内只保留摘要和检查记录。

阶段交付：

- `PROJECT_STATUS.md`
- `TASKBOARD.csv`
- `PHASE1_PROTOCOL.md`

### Phase 1：先跑通 SUMO 微观机制验证

目标：在不等待 MATSim 的情况下，先验证 capacity-smoothness trade-off 是否能在微观场景出现。

最小案例：优先使用 Berlin-Mitte cutout 或 Berlin-Mitte SUMO 场景。

实验对照：

- human baseline
- ordinary eco-driving
- aggressive smoothing
- discharge-protected eco-driving

核心输出：

- CO2 proxy / fuel proxy
- idle time
- acceleration variance
- queue length
- saturation headway proxy
- throughput
- spillback duration

成功判据：

- ordinary eco-driving 能降低急加减速或怠速。
- aggressive smoothing 在高需求或瓶颈场景下可能降低 throughput 或增加 queue。
- discharge-protected 策略相较 aggressive smoothing 保留更多 throughput。

这一阶段对应主文证据链 2、4、5 的微观基础。

### Phase 2：MATSim 环境与城市行为层准备

目标：建立最小可运行的 MATSim 行为反馈层。

路径选择：

1. 优先寻找或下载公开 MATSim 场景，例如 Sioux Falls、Berlin、equil、Manhattan-like synthetic。
2. 如果短期无法获得真实场景，先构建 synthetic MATSim city：网格路网、合成活动链、car/pt/walk 三方式。
3. 使用 JBR Java 21 和本地 Maven/MATSim runner 作为临时运行环境；当前 runner 固定 MATSim 2025.0。
4. MATSim 2026.0 已尝试但需要比 Java 21 更新的 class-file level；除非确有版本需求，否则先不安装 JDK 25。

最小行为模块：

- route choice
- departure-time replanning
- mode choice
- scoring function

成功判据：

- MATSim 能跑 20-50 轮并收敛到稳定 travel time / score。
- 能输出 link travel time、events、plans 或 trips。
- 能按策略关闭/开启 route、departure-time、mode 三类反馈。

### Phase 3：外循环耦合 MVP

目标：先实现可落地的 MATSim <-> SUMO 半闭环，不急于完整在线同步。

流程：

1. MATSim 运行若干轮，得到穿越微观区的 trip slice。
2. 转换为 SUMO routes。
3. SUMO 运行微观区，输出 travel time、queue、capacity proxy、emission proxy。
4. 将 SUMO 反馈写入 MATSim link cost / travel time / capacity correction。
5. MATSim 继续 replanning。
6. 重复外循环直到宏观指标和微观反馈稳定。

接口对齐原则：

- SUMO 是微观跟驰、换道、排队、轨迹和排放模型。
- MATSim 是城市行为、路线、出发时间、方式选择和队列网络模型。
- 二者不追求逐秒逐车轨迹一致，而是在 inflow/outflow、travel time、time loss、outflow/capacity、queue/spillback proxy、每车公里排放代理和 time-windowed link-level correction 上对齐。

输入/评价分离原则：

- MATSim 可以表达和感知局部交通成本或容量变化，例如 link freespeed、capacity、time-windowed `networkChangeEvents`、travel-time/generalized-cost correction。
- 这些交通成本/容量信号才是当前驱动 route choice、departure-time choice 和 mode choice 的行为输入。
- SUMO 的作用不是替代 MATSim，而是为这些局部扰动提供微观物理依据：eco-driving 是否改变 discharge、speed、time loss、queue、waiting 和 capacity。
- 微观 CO2、VSP/high-VSP、idling 和 acceleration 指标主要用于效果评价和 AMF/混合排放核算，不直接作为当前 MATSim 行为选择的输入。
- 如果只用 MATSim，也可以做“假设某 link 容量下降/速度改变”的情景分析，但不能独立验证低碳驾驶是否真的带来微观减排、是否牺牲瓶颈 discharge、等待/低速爬行是否抵消高-VSP 下降。

为什么局部交通代价要用 SUMO 微观仿真估计，而不是只用 MATSim：

- MATSim 可以从自身 events 里识别哪些 link/corridor 拥堵、旅行时间高、流量大，因此适合做 Open Berlin 全城市 bottleneck census 和城市行为传播。
- 但本研究需要的不是“这个 link 是否拥堵”这一类基线事实，而是“低碳/生态驾驶控制施加后，这个瓶颈的 discharge、queue、time loss、speed profile 和 CO2 相对 human baseline 如何变化”的干预增量。
- 这个干预增量由车辆跟驰、起步加速度、反应时间、车头时距、随机性、换道、排队释放和怠速共同决定。它可能表现为：高 VSP 降低但 waiting 增加；CO2 下降但 discharge 轻微下降；或 discharge 被保护但低速爬行抵消减排。
- MATSim 的 link/queue 表示可以接收 capacity/freespeed 变化，却不能从 eco-driving 参数本身推导这些微观轨迹和排放结果。如果不用 SUMO，就必须预先假设“容量下降 5%”或“CO2 下降 3%”，这会把论文最核心的机制变成外生假设。
- SUMO 因此作为扰动生成器：在相同 route slice 和真实/合成瓶颈上运行 human 与控制策略，测得 outflow、time loss、queue、speed/acceleration、direct CO2/VSP；再把其中 travel-cost/capacity 部分转译成 MATSim feedback，把 emissions 部分用于 AMF 和混合排放评价。

最终城市级排放采用替换式混合核算：

```text
E_city =
E_SUMO(micro regions, selected time bins)
+
E_MATSim(all links/time bins outside those micro regions)
```

MATSim 负责城市行为、路线、方式、出发时间和全网 car-km；SUMO 替换 micro-region 内的精细轨迹/排放计算；非 micro-region 仍使用 MATSim link/time-bin 排放模型。微观区不能重复计算。

对照框架：

- MATSim-only
- MATSim -> SUMO 后处理
- MATSim <-> SUMO 外循环

成功判据：

- 三种框架在同一情景下给出不同 citywide CO2/VHT 结论。
- 后处理框架高估或误判至少一类低碳驾驶收益。

### Phase 4：在线边界耦合原型

目标：证明 spillback 和车辆所有权转移会带来外循环无法捕捉的增量信息。

核心机制：

- micro-region entry gate
- vehicle transfer package
- SUMO 接管车辆
- exit event 回到 MATSim
- boundary holding queue
- spillback pressure 回写

成功判据：

- 同一车辆不在两个仿真器重复存在。
- SUMO 内部堵塞能阻断 MATSim 上游注入。
- 在线边界耦合比外循环更清楚地捕捉 queue spillback 和 MFD 崩塌。

### Phase 5：主文五条证据链实验

目标：形成论文主结果。

主文实验：

- E01-E04：耦合必要性。
- E05-E10：有效域、临界区和相变。
- E18-E20：行为反馈消融。
- E08 + E05-E10：capacity-smoothness 物理机制。
- E09/E17：discharge-protected 修复。

主文图：

- Fig. 1：问题、三层闭环和证据链。
- Fig. 2：耦合方式改变结论。
- Fig. 3：capacity-smoothness trade-off。
- Fig. 4：有效域相图和行为反馈。
- Fig. 5：MFD / spillback / patient-zero 物理证据。
- Fig. 6：discharge-protected 策略。
- Fig. 7：泛化和部署原则。

### Phase 6：补充材料和稳健性

目标：扩展但不发散。

补充实验：

- 公交服务水平：E11-E12。
- 汽车依赖城市：E13-E14。
- 信号控制组合：E15-E17。
- 拥堵收费与停车：E21-E24。
- 排放模型敏感性。
- 微观区域选择敏感性。
- 多城市或合成城市原型稳健性。
- 后期标记的低碳/生态驾驶策略扩展：signal-aware eco-driving、queue-aware eco-driving、V2I / connected eco-driving、ACC/CACC eco-driving、eco-routing、platooning。
- 不同渗透率、不同瓶颈类型、多瓶颈 weighted panel、full-background traffic sensitivity。

### Phase 7：论文写作与投稿包装

目标：让结果服务 Nature 风格故事。

写作顺序：

1. 先写 Results 的五条证据链。
2. 再写 Methods 的耦合框架和策略实现。
3. 再写 Introduction，把文献空白压到“微观收益线性外推错误”。
4. 最后写 Discussion，强调技术部署边界和政策含义。

## 2. 当前下一步

A2-A5 已完成当前版本：

- Figure 1 三层闭环机制图草案：`06_figures_and_tables/Figure1_mechanism_sketch.md`
- 精修资产清单：`04_simulation_assets/ASSET_INVENTORY.md`
- MATSim 场景路线决策：`04_simulation_assets/MATSIM_SCENARIO_DECISION.md`
- MATSim Open Berlin 可行性清单：`04_simulation_assets/MATSIM_OPEN_BERLIN_FEASIBILITY.md`
- MATSim synthetic city 备用机制场景规格：`04_simulation_assets/MATSIM_SYNTHETIC_CITY_SPEC.md`
- MATSim synthetic city 实现清单：`04_simulation_assets/MATSIM_SYNTHETIC_CITY_IMPLEMENTATION_CHECKLIST.md`
- MATSim synthetic city generator 设计：`04_simulation_assets/MATSIM_SYNTHETIC_CITY_GENERATOR_DESIGN.md`
- MATSim synthetic city dry-run 脚本：`scripts/matsim_synthetic/generate_synthetic_city.py`
- MATSim synthetic city network skeleton：`04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/network.xml`
- MATSim synthetic city mapping skeleton：`04_simulation_assets/matsim/synthetic_high_density_grid_v1/mapping/`
- MATSim synthetic city scenario skeleton：`04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/population.xml`
- MATSim synthetic city B0-B3 behavior configs：`04_simulation_assets/matsim/synthetic_high_density_grid_v1/variants/`
- Phase 1 决策门：`PHASE1_DECISION_GATE.md`
- Phase 1 纸面运行设计：`05_experiment_runs/phase1_sumo_micro_mechanism/PHASE1_RUN_DESIGN.md`
- Phase 1 vType 参数表：`05_experiment_runs/phase1_sumo_micro_mechanism/PHASE1_VARIANT_PARAMETERS.md`
- Phase 1 本地 baseline 配置草案：`05_experiment_runs/phase1_sumo_micro_mechanism/configs/drafts/w57600_61200_s100_baseline.local.sumocfg`

当前 Phase 3 外循环 MVP 已完成到 synthetic mechanism spine 固化：measured-feedback stress test、需求/容量 sweep、time-windowed capacity-aware feedback、emissions proxy AMF、eco-driving strategy spine、trajectory VSP bins、true TraCI discharge protection、行为归因、D0-D3 边界、D3 calibration、Fig. 6 deployment-boundary panel 和 medium-pressure extra-seed robustness 均已完成。

当前最合理的下一步已经切换为真实路网外部有效性验证：

1. Open Berlin `v6.4 / 1pct / 0it` standalone smoke 已完成，先清理 no-postprocessing run recipe。
2. 用 emitted Open Berlin network 空间识别 Berlin-Mitte / BeST SUMO cutout。**当前已生成 first-pass footprint。**
3. 建立 `04_simulation_assets/mapping/open_berlin_to_sumo_mitte/` 版本化映射包。**当前已生成 first-pass package。**
4. 做 visual geometry QA 和 topology-aware review，确认 top boundary gates 与 micro-bottleneck candidate。**当前 visual geometry QA 与 topology-aware route-gate trace 已完成第一版。**
5. 用 flow、delay、spillback risk、behavior relevance 和 SUMO overlap 排名真实 micro bottleneck。**当前已选 primary 4-edge cluster 和 fallback，并完成 real-road demand slice 与 SUMO-only human/protected smoke。**
6. Open Berlin 全城市 bottleneck census first pass 已完成：从 `v6.4 / 1pct / 0it` MATSim outputs 解析 202,828 条 road-mode links，流式读取 6,869,572 条 `left link` events，筛出 36,230 个候选 link，输出 top-500 candidate table 和 10-link preliminary representative panel。**当前下一步是 panel QA：把 link 级候选合并/解释为 corridor、junction 或 area，并判断哪些能直接用 Berlin-Mitte cutout 跑 SUMO，哪些需要新 cutout。**
7. 只复刻已验证主线：human baseline、`protected_traci_v1`、B1/B2/B3 reinjection 和 AMF。**进入正向 AMF 叙事前，必须先通过真实 SUMO direct emissions gate；当前 `60333313` role-aware protected v1 尚未通过这个 gate。**
8. 暂不继续扩展 synthetic variable pool，除非真实路网映射或运行遇到需要机制沙盒复核的 blocker。

真实路网外部有效性路线已明确为三层：

1. 单瓶颈机制验证：当前 Berlin-Mitte 四边 cluster 已完成 SUMO-only human/protected smoke，用来证明真实 SUMO 路网、route slice 和 TraCI protected controller 能跑通；但它现在定位为 early engineering gate。正式主文 Layer 1 canonical bottleneck 应从 Open Berlin citywide census / panel QA 候选中重新选择，并重新跑 human/protected 验证。
2. Open Berlin 城市瓶颈 census：已完成 link-level first pass，以 Open Berlin 全城市 MATSim network/events 为母体，系统识别候选瓶颈 link，并输出 flow、delay、time loss、v/c proxy、activity/OD relevance、SUMO matchability 和 bottleneck type；下一步要把 link 级结果人工/拓扑归并为 corridor/junction/area。
3. 多瓶颈代表性面板：从 census 中选 5-10 个代表类型，包括信号交叉口、主干路瓶颈、汇入/交织区、桥隧/狭窄通道、商业中心拥堵区，并按流量、延误或 car-km 加权汇总。

Berlin-Mitte 是当前已有 SUMO cutout 的微观覆盖区，不是最终城市级瓶颈母体。真正 Nature 级外部有效性应以 Open Berlin 全城市 census 为母体，再选择可 SUMO 化的代表性瓶颈面板。不在 Berlin-Mitte SUMO cutout 内的重要瓶颈，需要后续生成新的 SUMO cutout 或扩展 SUMO coverage。

详细执行说明见：`02_execution_plan/REAL_ROAD_CITYWIDE_VALIDATION_PLAN.md`。

更新：Phase 1 纸面运行设计、exact vType 参数表、本地 baseline 配置草案、Open Berlin 可行性清单、synthetic city fallback specification、synthetic implementation checklist、synthetic generator design、dry-run 脚本、synthetic network/mapping skeleton、synthetic scenario skeleton，以及 B0-B3 behavior config skeleton 已完成。

## Phase 3 status update: measured-feedback stress test

2026-05-27: The measured-feedback stress test has been executed and summarized. It is confirmed as the most scientific next step after the first mild SUMO-derived feedback because it isolates the missing signal: whether a stronger measured queue/capacity penalty can propagate into MATSim behavior feedback. The stress runs used 4x compressed SUMO demand, a lower bottleneck speed, and conservative car-following parameters. SUMO completed cleanly; MATSim B1/B2/B3 stress-feedback reinjection completed for 20 iterations. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_STRESS_FEEDBACK_REPORT.md`.

The current next step is no longer to design this stress test, but to turn the single stress point into a compact demand/capacity sweep, or to upgrade the feedback table from static freespeed-only correction to time-windowed/capacity-aware correction before moving into full phase-diagram experiments.

2026-05-27 update: The compact demand/capacity sweep spine has now been executed. SUMO covers 2x/3x/4x demand and 7.0/5.0/3.5 m/s bottleneck speeds across B1/B2/B3. The low/mid/high cells (`d2_b7p0`, `d3_b5p0`, `d4_b3p5`) have been reinjected into MATSim B1/B2/B3 and summarized. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_SWEEP_FEEDBACK_REPORT.md`. The next step is to replace the current static freespeed-only feedback with a time-windowed and capacity-aware feedback table for the same sweep spine.

2026-05-27 update: Time-windowed capacity-aware feedback has now been executed for the selected sweep spine. It uses the 08:00-09:00 SUMO edgeData window and applies explicit bottleneck capacity factors while leaving non-bottleneck capacities unchanged. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_TWCAP_FEEDBACK_REPORT.md`. The next step is to add the emissions proxy layer and compute the first AMF table.

2026-05-27 update: The first emissions/VSP proxy AMF table has now been computed for the selected sweep spine. Outputs are in `05_experiment_runs/phase3_outer_loop_feedback_mvp/emissions_proxy/`, with method notes in `EMISSIONS_PROXY_METHOD.md` and the headline table in `emissions_amf_proxy_selected_spine.csv`. The current next step is no longer to add a proxy, but to upgrade toward trajectory/direct emissions or use the same proxy interface for ordinary/aggressive/discharge-protected eco-driving variants.

2026-05-27 update: A first SUMO eco-driving strategy spine has now been executed for B3 full-behavior demand and the selected low/mid/high pressure cells. It uses static vType proxies for human, ordinary eco-driving, aggressive smoothing, and discharge-protected behavior. All 12 SUMO runs completed cleanly. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_eco_variant_spine_v1/ECO_VARIANT_SPINE_SUMO_REPORT.md`. The next scientific step is to convert these strategy-level SUMO signals into MATSim feedback and compute strategy-level emissions AMF; in parallel, the protected strategy should later be upgraded from static proxy to TraCI state-dependent discharge protection.

2026-05-27 update: Strategy-level MATSim feedback and emissions AMF have now been computed for the B3 eco-driving spine. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/eco_strategy_amf_v1/ECO_STRATEGY_AMF_REPORT.md`. The key new result is that microscopic strategy benefits can reverse after city behavior feedback: ordinary/protected reduce SUMO excess VSP proxy but increase MATSim city tailpipe proxy in this synthetic setup. The next scientific step is to implement true TraCI discharge-protected control and trajectory-level VSP bins, then rerun the strategy AMF.

2026-05-27 update: Trajectory-level FCD/VSP-bin summaries have been added for the same SUMO eco-driving strategy spine. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_eco_variant_spine_v1/trajectory_vsp/ECO_STRATEGY_TRAJECTORY_VSP_REPORT.md`. The next scientific step is now narrower: implement true TraCI state-dependent discharge protection and compare it against the current static protected proxy.

2026-05-27 update: True TraCI state-dependent discharge protection has now been implemented and run for the selected low/mid/high pressure cells. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_traci_discharge_protected_v1/summary/TRACI_DISCHARGE_PROTECTED_REPORT.md`. The controller applies ordinary eco-smoothing away from the bottleneck and switches to human-like discharge parameters on upstream-approach and bottleneck links. All three runs completed cleanly with zero control errors. The next scientific step is to translate `protected_traci_v1` into the existing time-windowed capacity-aware MATSim feedback interface and recompute the strategy-level emissions AMF against human, ordinary, aggressive, and static protected strategies.

2026-05-28 update: TraCI protected v1 has now been translated into MATSim time-windowed capacity-aware feedback and reinjected into B3 full behavior for all three selected pressure cells. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/eco_strategy_amf_with_traci_v1/ECO_STRATEGY_AMF_WITH_TRACI_REPORT.md`. The result is scientifically important but negative for the current solution: `protected_traci_v1` remains `benefit_reversed` in all three cells. The next scientific step is not to assume that a stronger controller can guarantee city-scale success, but to formulate a feedback-neutrality boundary experiment: after discharge is protected, test whether network-neutral and demand-neutral deployment conditions are required for the microscopic benefit to survive MATSim behavioral feedback.

2026-05-28 update: TraCI protected v1 behavior attribution has now been executed across B1, B2, and B3 for the selected low/mid/high pressure cells. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/traci_protected_behavior_attribution_v1/TRACI_PROTECTED_BEHAVIOR_ATTRIBUTION_REPORT.md`. The key result is a two-stage rebound: route choice alone is sufficient for a small city-scale benefit reversal, departure-time adaptation adds almost nothing, and mode choice is the dominant amplification channel. The next scientific step is now to quantify the rebound budget and design a falsifiable boundary test, not to present `protected_v2` as a guaranteed fix.

2026-05-28 update: The feedback-neutrality rebound budget has now been computed. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_neutrality_boundary_v1/FEEDBACK_NEUTRALITY_REBOUND_BUDGET_REPORT.md`; design note: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_neutrality_boundary_v1/FEEDBACK_NEUTRALITY_BOUNDARY_EXPERIMENT_DESIGN.md`. The result clarifies that neither a demand-neutral accounting bound nor a network-neutral accounting bound alone is sufficient in this synthetic attribution. The next scientific step is to define a runnable integrated boundary test and treat any positive result as conditional on deployment constraints.

2026-05-28 update: The D0-D3 feedback-neutrality accounting-boundary cases have now been generated. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_neutrality_boundary_v1/FEEDBACK_NEUTRALITY_BOUNDARY_CASES_REPORT.md`; table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_neutrality_boundary_v1/feedback_neutrality_boundary_cases.csv`. D1 network-neutral-only and D2 demand-neutral-only remain `still_reversed`; D3 integrated feedback-neutral reaches only `near_break_even_boundary`. The next scientific step is to convert D3 from an accounting boundary into a concrete deployment package and test it through the same B3 full-behavior AMF interface.

2026-05-28 update: The first concrete D3 deployment-package MVP has now been run through MATSim B3. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_deployment_v1/D3_FEEDBACK_NEUTRAL_DEPLOYMENT_REPORT.md`; table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_deployment_v1/d3_feedback_neutral_deployment_amf.csv`. It preserves the microscopic TraCI protected benefit at city scale in all three cells, but the benefit is policy-dominated: the package reduces car-trip share and car-km substantially relative to the human reference. The next scientific step is to calibrate a milder deployment package that targets the near-break-even D3 boundary instead of overshooting it.

2026-05-28 update: The D3 deployment interpretation has been tightened for manuscript use. The current MVP is a strict induced-demand-neutral envelope: existing car users may still leave car, but initially non-car users are not allowed to become induced car demand because eco-driving has improved car generalized cost. This should be mapped to policy instruments such as parking management, congestion/access pricing, commute management, mobility credits, and route-cost controls, not to the vehicle controller alone. The next experiment should therefore be a mild/neutral D3 calibration sweep, with explicit quantitative guards on car share, car-km, and route side effects. The target is the weakest deployment package that avoids `benefit_reversed`, not a stronger policy-dominated reduction.

2026-05-28 update: The D3 mild/neutral calibration sweep has now been executed. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_calibration_sweep_v1/D3_CALIBRATION_SWEEP_REPORT.md`; AMF table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_calibration_sweep_v1/d3_calibration_amf.csv`; boundary table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_calibration_sweep_v1/d3_calibration_boundary_by_cell.csv`. The sweep ran 75 MATSim B3 cases across three pressure cells and a 5 x 5 grid of route-cost and induced-demand guards. It finds that low pressure is near break-even without guards, medium pressure has a near-break-even route-only candidate at `route_guard = 0.75`, and high pressure can avoid reversal with either `demand_guard = 0.25` or `route_guard = 0.50` on the current grid. The next scientific step is not to strengthen policy, but to refine the grid around these sign-change points and add stochastic seeds.

2026-05-28 update: The D3 refined stochastic calibration sweep has now been executed. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_calibration_refined_v1/D3_CALIBRATION_SWEEP_REPORT.md`; AMF table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_calibration_refined_v1/d3_calibration_amf.csv`; boundary table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_calibration_refined_v1/d3_calibration_boundary_by_cell.csv`; seed summary: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_feedback_neutral_calibration_refined_v1/d3_calibration_seed_summary.csv`. The sweep ran 123 MATSim B3 cases with three stochastic seeds and all completed with exit code 0. The current coupling remains outer-loop MATSim-SUMO feedback: MATSim generates the city behavior equilibrium, SUMO supplies the micro-region TraCI protected bottleneck signal, and the measured SUMO signal is translated back into MATSim network/cost and demand-guard deployment variants. Key result: demand-only `0.15` is the weakest mean-plus-majority boundary for low and medium pressure, high pressure reaches an all-seed boundary at `0.15`, and a high-pressure route-only near-break-even point at `route_guard = 0.45` is seed-unstable. The next scientific step is to prepare Fig. 6 deployment-boundary inputs and, if more rigor is needed, add more seeds or a narrower local grid around the medium-pressure all-seed gap.

2026-05-28 update: Fig. 6 deployment-boundary inputs have now been prepared. Draft PNG/SVG panels, panel data tables, boundary annotations, and caption material are in `06_figures_and_tables/fig6_deployment_boundary_panel/`. The next scientific step is a targeted medium-pressure robustness sweep around `demand_guard = 0.15, 0.20, 0.25, 0.30` with additional stochastic seeds to test whether the missing all-seed boundary is stochastic noise or evidence that medium pressure requires stronger demand-management support.

2026-05-28 update: The targeted medium-pressure robustness sweep has now been executed. Report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_medium_pressure_extra_seed_robustness_v1/D3_CALIBRATION_SWEEP_REPORT.md`; seed summary: `05_experiment_runs/phase3_outer_loop_feedback_mvp/d3_medium_pressure_extra_seed_robustness_v1/d3_calibration_seed_summary.csv`. The sweep ran 40 MATSim B3 cases for `d3_b5p0`, using 10 stochastic seeds and demand guards `0.15, 0.20, 0.25, 0.30`. It confirms that `0.15` is a mean-plus-majority boundary, with 8/10 preserved seeds, but no all-seed boundary appears even at `0.30`. The next step is to stop expanding synthetic variables and begin real-road preparation: confirm the real MATSim scenario route, select candidate micro bottlenecks, and define the Berlin/Open Berlin handoff needed to rerun the validated spine.

2026-05-28 update: Open Berlin real-road preparation has now passed the first engineering gate. The `matsim-scenarios/matsim-berlin` repository was cloned as a local-only asset, built into `matsim-berlin-6.4-v6.0-350-g04d23cd.jar`, and run as `v6.4 / 1pct / 0it` with exit code 0. Core outputs include events, plans, network, trips, legs, persons, links and the emitted config. Reports: `04_simulation_assets/matsim/open_berlin/OPEN_BERLIN_LOCAL_INSPECTION.md` and `05_experiment_runs/phase2_matsim_open_berlin_smoke/OPEN_BERLIN_SMOKE_REPORT.md`. Caveat: post-processing still requires encrypted emission resources (`MATSIM_DECRYPTION_PASSWORD`), so this is a runnability/mapping gate rather than a clean emissions baseline. The next step is to build the Open Berlin to SUMO Berlin-Mitte mapping package and rank real micro-bottleneck candidates.

2026-05-28 update: The first Open Berlin to SUMO Berlin-Mitte mapping package has now been generated. Script: `scripts/real_road_mapping/prepare_open_berlin_to_sumo_mitte_mapping.py`; outputs: `04_simulation_assets/mapping/open_berlin_to_sumo_mitte/`. It parses 357,978 SUMO route records, transforms 4,214 active SUMO edges into EPSG:25832, selects 9,698 Open Berlin MATSim links inside the first-pass footprint, and exports 100 boundary gate plus 100 bottleneck candidates. The next scientific/engineering step is a visual geometry QA overlay and topology-aware review before selecting a real bottleneck for human/protected small-sample tests.

2026-05-28 update: Visual geometry QA has now been generated and inspected. Script: `scripts/real_road_mapping/plot_open_berlin_sumo_mitte_geometry_qa.py`; outputs: `geometry_qa_preview.png`, `geometry_qa_top_candidates.png`, `geometry_qa_primary_bottleneck_cluster.png`, and `top_candidate_review.md` under `04_simulation_assets/mapping/open_berlin_to_sumo_mitte/`. No gross coordinate-system mismatch is visible. The provisional primary bottleneck cluster (`bn_0001`-`bn_0004`) has good geometric matches and lies on a coherent road corridor. The next step is topology-aware route-gate review: trace actual route entry/exit paths, confirm boundary gates, and select one primary plus one fallback bottleneck.

2026-05-28 update: Topology-aware route-gate tracing has now selected the first real-road smoke target. Script: `scripts/real_road_mapping/trace_open_berlin_sumo_route_gates.py`; outputs: `route_gate_trace.csv` and `selected_bottleneck.md`. Primary target is a 4-edge SUMO corridor cluster (`154381208#1`, `-195430952`, `-38505062#0`, `-461900066`) corresponding to `bn_0001`-`bn_0004`, traversed by 14,153 of 357,978 parsed SUMO route records. Fallback is `bn_0018` / `81112790#1`. The next step is not full coupling yet; it is to prepare a small real-road demand-slice design and run SUMO-only human/protected smoke for this selected cluster.

2026-05-28 update: The real-road demand-slice design has now been prepared. Script: `scripts/real_road_mapping/prepare_real_road_demand_slice_design.py`; outputs: `05_experiment_runs/phase3_real_road_mitte_spine/REAL_ROAD_DEMAND_SLICE_DESIGN.md`, `selected_cluster_route_slice.csv`, `inputs/selected_cluster_human_routes.rou.xml`, and `human_vs_protected_smoke_plan.md`. The selected hour is `50400-54000 s` with 1,073 passenger vehicle routes crossing the primary cluster. The next step is to adapt the protected TraCI runner for an external cluster definition and run a SUMO-only human/protected smoke.

2026-05-28 update: The real-road SUMO-only human/protected smoke has now been executed. Script: `scripts/real_road_mapping/run_real_road_sumo_smoke.py`; report: `05_experiment_runs/phase3_real_road_mitte_spine/sumo_smoke/summary/REAL_ROAD_SUMO_SMOKE_REPORT.md`. Both variants insert and complete 1,073 vehicles. The protected TraCI controller reaches the real selected cluster and logs 62,765 discharge-control samples with zero control errors. Relative to human, protected v1 lowers mean time loss by 13.48 s, lowers route-slice high-VSP share by 0.0329, and increases cluster peak outflow by 240 veh/h. Caveat: protected v1 has 5 teleports/collisions versus 2 for human, so this is a successful runnability/control smoke but not yet a clean validation baseline. The next scientific step is to diagnose teleport quality and decide whether to add ordinary/aggressive route-slice variants, background traffic, or a controlled real-road stress signal before MATSim B1/B2/B3 reinjection.

2026-05-29 update: The real-road external-validity plan has been sharpened. The final citywide emissions accounting will use replacement-style hybrid accounting: SUMO replaces selected micro-regions/time bins, while MATSim accounts for all non-micro-region links/time bins and citywide behavior. The bottleneck-selection route is now three-layered: single-bottleneck mechanism validation, Open Berlin citywide bottleneck census, and representative multi-bottleneck weighted panel. Supplementary experiments are explicitly marked for later: signal-aware, queue-aware, V2I/connected, ACC/CACC, eco-routing, platooning, penetration-rate sweeps, emissions-model sensitivity, bottleneck-type sensitivity, multi-bottleneck panels, and full-background traffic sensitivity. Detailed note: `02_execution_plan/REAL_ROAD_CITYWIDE_VALIDATION_PLAN.md`.

2026-05-29 update: The first Open Berlin citywide bottleneck census has now been executed. Script: `scripts/real_road_mapping/prepare_open_berlin_citywide_bottleneck_census.py`; outputs: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/`. The census starts from Open Berlin full-network MATSim outputs rather than from the Berlin-Mitte SUMO cutout. It parses 202,828 road-mode links, streams 6,869,572 `left link` events, filters to 36,230 candidate links using minimum observed and peak-hour count gates, and writes a top-500 candidate table plus a preliminary 10-link representative panel. Ranking uses full-scale-equivalent proxies from the 1% sample and log-scaled flow/delay/activity terms to reduce domination by sparse pathological links. The next scientific step is representative-panel QA: group top links into real corridors/junctions/areas, check geometry/topology and SUMO matchability, then choose which candidates enter immediate Berlin-Mitte SUMO tests and which require new SUMO cutouts.

2026-05-29 update: Representative-panel QA has now been executed. Script: `scripts/real_road_mapping/prepare_open_berlin_panel_qa.py`; report: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/OPEN_BERLIN_BOTTLENECK_PANEL_QA_REPORT.md`. The QA groups the top census links into preliminary local corridor/junction groups, computes nearest existing SUMO edge matches, and separates immediate Berlin-Mitte candidates from outside-Mitte expansion candidates. Result: the preliminary 10-link panel has 9/10 links inside the existing Berlin-Mitte cutout; 8/10 are immediate candidates after route-gate tracing, 1/10 needs geometry review, and 1/10 requires a new SUMO cutout. Because the first panel is asset-biased toward existing SUMO coverage, a separate outside-Mitte expansion panel has been generated using a no-overlap score. The next step is a concrete panel decision package: choose 2-3 immediate Berlin-Mitte bottlenecks for repeat SUMO smoke and 2-3 outside-Mitte bottlenecks for new-cutout feasibility.

2026-05-29 update: The concrete panel decision package has now been generated. Files: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/OPEN_BERLIN_PANEL_DECISION_PACKAGE.md` and `open_berlin_panel_decision_shortlist.csv`. Recommended immediate Berlin-Mitte SUMO smoke candidates are `60333313`, `-24242882`, and `-159081775`, covering arterial corridor, bridge/narrow passage, and commercial/activity-center corridor. Recommended outside-Mitte new-cutout feasibility candidates are `330951949#0`, `226972815`, and `322543975`. The next experiment should be `multi-bottleneck Berlin-Mitte SUMO smoke v1`: trace gates, select one-hour route slices, run human/protected TraCI for 2-3 candidates, and compare completion, teleports, time loss, waiting, peak outflow, VSP proxy, and queue proxy.

2026-05-29 update: The formal Layer 1 reselection rule has been marked. File: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/FORMAL_LAYER1_CANONICAL_BOTTLENECK_RESELECTION.md`. The old four-edge cluster is retained as an early engineering proof, while the formal manuscript single-bottleneck case must be selected from census-first anchors after fresh SUMO validation. Candidate anchors are `60333313`, `-24242882`, and `-159081775`; each must be expanded into a route-gated SUMO cluster and compared under human/protected TraCI before one is promoted to the canonical Layer 1 case.

2026-05-29 update: The route-gated SUMO input packages for the three census-first anchors have now been generated. Script: `scripts/real_road_mapping/prepare_multi_bottleneck_sumo_route_slices.py`; report: `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/MULTI_BOTTLENECK_ROUTE_SLICE_PREP_REPORT.md`. The prepared candidates are `60333313` with 1,029 vehicles in the 15:00-16:00 selected slice, `-24242882` with 52 vehicles in the 17:00-18:00 slice, and `-159081775` with 198 vehicles in the 16:00-17:00 slice. Each candidate now has a `selected_bottleneck.md`, `cluster_definition.csv`, `selected_cluster_route_slice.csv`, and SUMO route XML. The next step is to run SUMO-only human/protected TraCI smoke for these prepared directories.

2026-05-29 update: Multi-bottleneck Berlin-Mitte SUMO smoke v1 has now been run and summarized. Script: `scripts/real_road_mapping/summarize_multi_bottleneck_sumo_smoke.py`; report: `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/MULTI_BOTTLENECK_SUMO_SMOKE_REPORT.md`. To keep FCD/VSP comparable across the panel, all final summaries use 10 s FCD sampling; an earlier `60333313` 1 s protected run was aborted by I/O timeout and is not used as evidence. All three final human/protected runs completed with zero teleports/collisions and zero control errors. `60333313` / Molkenmarkt is the current formal Layer 1 promotion candidate: it has 1,029 selected-hour vehicles, protected time loss is lower by 11.56 s, high-VSP share is lower by 0.0320, and observed cluster peak outflow is higher by 720 veh/h relative to human. `-24242882` is clean but low-volume; `-159081775` is a useful capacity-smoothness trade-off panel case because protected v1 lowers high-VSP share while reducing peak outflow. The next step is a focused canonical-bottleneck validation package for `60333313`, followed by SUMO-to-MATSim B1/B2/B3 real-road AMF only after interface metrics are clean.

2026-05-29 update: The focused canonical-bottleneck validation package for `60333313` / Molkenmarkt is complete. The runner `scripts/real_road_mapping/run_real_road_sumo_smoke.py` now supports role-aware cluster definitions via `--cluster-definition`, and the new canonical run uses upstream/target discharge protection while keeping downstream edges as diagnostic context. Report: `05_experiment_runs/phase3_real_road_canonical_bottleneck_60333313_v1/CANONICAL_BOTTLENECK_VALIDATION_REPORT.md`; interface table: `canonical_interface_correction_table.csv`; supporting script: `scripts/real_road_mapping/prepare_canonical_bottleneck_validation.py`. The role-aware protected run remains clean and preserves the core sign pattern: lower mean time loss (-4.69 s), lower high-VSP share (-0.0298), and higher target/core peak outflow (+240 veh/h), with a small waiting/excess-proxy penalty. The next scientific step is to build real-road MATSim B1/B2/B3 reinjection from this interface table rather than claiming citywide emissions benefits from SUMO alone.

2026-05-29 update: The direct SUMO micro-emissions gate has now been run for the same focused `60333313` canonical case. The SUMO runner supports `--emission-output` and explicit route-level `emissionClass="HBEFA3/PC_G_EU4"`; summary script: `scripts/real_road_mapping/summarize_canonical_micro_emissions.py`; report: `05_experiment_runs/phase3_real_road_canonical_bottleneck_60333313_v1/CANONICAL_MICRO_EMISSIONS_GATE_REPORT.md`. The result is intentionally treated as a gate: protected v1 increases CO2 by `+2.91%` over the full route slice and by `+2.33%` inside the canonical micro-region. This means high-VSP reduction and discharge preservation are not sufficient for a direct micro-emissions-benefit claim on the current real-road setting. The next scientific step should be a real-road micro-emissions calibration/comparison pass for controller variants, or a B1/B2/B3 propagation test explicitly framed as propagation of an adverse/ambiguous SUMO signal.

2026-05-29 update: The real-road micro-emissions calibration/comparison pass has now been run. Script: `scripts/real_road_mapping/run_real_road_micro_emissions_calibration.py`; report: `05_experiment_runs/phase3_real_road_micro_emissions_calibration_v1/REAL_ROAD_MICRO_EMISSIONS_CALIBRATION_REPORT.md`. The comparison explicitly includes the synthetic strategy ladder (`ordinary`, `aggressive`, `protected`) plus weaker/refined protected variants. The key result is constructive: current `ordinary`, `aggressive`, and `protected_traci_v1` do not pass the direct CO2 gate, but three refined static protected variants do. `protected_static_weaker` has route-slice CO2 `-0.737%` and micro-region CO2 `-4.733%` with preserved peak outflow; `protected_static_balanced` has route-slice CO2 `-0.267%`, micro-region CO2 `-4.062%`, and peak outflow `+360 veh/h`. The next scientific step is to choose a strict-pass calibrated protected variant as the real-road micro-benefit input for B1/B2/B3 AMF, while separately refining the TraCI state-dependent implementation so the final discharge-protected controller is not merely a static parameter setting.

Mechanism rule added after the calibration pass: the real-road micro layer should be evaluated with a two-gate criterion. Gate 1 is direct SUMO CO2 reduction; Gate 2 is no loss of bottleneck discharge/outflow. Smoothness metrics such as high-VSP share are now treated as explanatory diagnostics only. This distinction is central to the paper because the same strategy can show a plausible smoothing signal while direct CO2 rises through waiting, idling or low-speed penalties.

High-VSP follow-up: the strict-pass calibrated protected variants all reduce high-VSP share relative to human (`0.161648`): `protected_static_weaker` to `0.140574`, `protected_static_weak_sigma_only` to `0.137708`, and `protected_static_balanced` to `0.132323`. This confirms that the passing variants have a real smoothing signal, but the non-monotonic relation between high-VSP reduction and CO2 reduction reinforces the need for direct emissions gating.

2026-05-30 update: The real-road B1/B2/B3 AMF input package is now prepared. Script: `scripts/real_road_mapping/prepare_real_road_b1b2b3_amf_input.py`; report and tables: `05_experiment_runs/phase3_real_road_b1b2b3_amf_input_v1/`. The package selects `protected_static_weaker` as the primary real-road micro-benefit input, `protected_static_balanced` as the discharge-positive robustness input, and `protected_static_weak_sigma_only` as the minimal-change robustness input. The last strategy should be considered because it isolates a very weak intervention: acceleration, braking and headway remain human-like, while only stochastic driver imperfection is reduced. It is not the main effect size, but it is useful for testing whether a tiny variance-reduction control can survive city feedback.

The next execution step is no longer to choose a micro strategy. It is to implement the Open Berlin B1/B2/B3 runtime wrapper/config path. The current Open Berlin jar adds route, departure-time and subtour-mode-choice strategies in code, so a real B1/B2/B3 AMF experiment needs a controlled wrapper that can isolate: B1 route choice only, B2 route plus departure-time choice, and B3 route plus departure-time plus mode choice. The first run should use `protected_static_weaker`; robustness runs should then use `protected_static_balanced` and `protected_static_weak_sigma_only`.

Wrapper progress: `scripts/real_road_mapping/java/OpenBerlinB123Scenario.java` and `scripts/real_road_mapping/compile_open_berlin_b123_wrapper.ps1` now provide a compile-tested behavior wrapper without changing the ignored external Open Berlin repository. The wrapper exposes `--behavior-variant B1|B2|B3` and removes the person-level innovation strategies required for the ablation. The next execution gate is a 0-iteration B1/B2/B3 wrapper smoke, followed by applying the prepared link/time-window correction candidates to the wrapper runs.

2026-05-30 update: The 0-iteration Open Berlin B1/B2/B3 wrapper smoke has now passed. Script: `scripts/real_road_mapping/run_open_berlin_b123_wrapper_smoke.py`; report: `05_experiment_runs/phase3_real_road_b123_wrapper_smoke_v1/OPEN_BERLIN_B123_WRAPPER_SMOKE_REPORT.md`. The runner uses local Open Berlin smoke outputs for network, plans, facilities, counts and transit inputs, avoiding remote SVN dependencies in the restricted workspace. All three variants completed with exit code 0. The emitted strategy table verifies the intended passenger behavior ladder: B1 keeps route choice only, B2 keeps route plus departure-time mutation, and B3 keeps route, departure-time and subtour mode choice. This is still a runtime/behavior-isolation gate, not an AMF result. The next execution step is to apply the prepared `protected_static_weaker` link/time-window correction candidates to these wrapper runs and summarize B1/B2/B3 city-response metrics.

2026-05-30 update: The first `protected_static_weaker` correction-application gate has now passed. Script: `scripts/real_road_mapping/run_open_berlin_b123_primary_correction.py`; report: `05_experiment_runs/phase3_real_road_b123_primary_correction_v1/OPEN_BERLIN_B123_PRIMARY_CORRECTION_REPORT.md`. The current wrapper cannot yet apply time-dependent link-cost corrections, so the prepared time-windowed SUMO signal is compressed into a static correction on Open Berlin link `60333313`: freespeed `x1.020934`, capacity `x1.013568`. B1/B2/B3 all complete at 0 iterations and their emitted configs reference the corrected network. The identical city proxy response (`+0.007390%`, no car-trip or car-km change) is a QSim/static-network smoke result, not a behavioral AMF result. The next execution step is a multi-iteration primary propagation run, preferably B3 full behavior first and then B1/B2 attribution; robustness should then use `protected_static_balanced` and `protected_static_weak_sigma_only`.

2026-05-30 update: The B3 full-behavior primary propagation has now been run as paired uncorrected/corrected Open Berlin cases. New script: `scripts/real_road_mapping/run_open_berlin_b3_primary_propagation_pilot.py`; reports: `05_experiment_runs/phase3_real_road_b123_primary_correction_v1/OPEN_BERLIN_B3_PRIMARY_PROPAGATION_3IT_REPORT.md` and `OPEN_BERLIN_B3_PRIMARY_PROPAGATION_20IT_REPORT.md`. The 3-iteration pilot shows an early `benefit_preserved` signal, but the 20-iteration run flips to `benefit_reversed`: city tailpipe proxy `+0.065324%`, car trips `+95`, car-km `+0.044029%`, mean car travel time `+2.935 s`, AMF proxy `-0.088661`. This is the first real-road Open Berlin evidence that a direct SUMO micro-CO2 benefit does not automatically survive city behavior feedback. The next execution step is B1/B2 20-iteration paired attribution using the same correction path, then robustness with `protected_static_balanced` and `protected_static_weak_sigma_only`.

2026-05-30 update: The B1/B2/B3 20-iteration attribution is now complete. Report: `05_experiment_runs/phase3_real_road_b123_primary_correction_v1/OPEN_BERLIN_B123_PRIMARY_ATTRIBUTION_20IT_REPORT.md`. B1 route-only remains `benefit_preserved` (`-0.059347%` city proxy), B2 route plus departure-time flips to `benefit_reversed` (`+0.074313%`), and B3 full behavior remains `benefit_reversed` (`+0.065324%`). In this real-road static-correction setting, the sign flip is driven by the departure-time increment rather than route choice alone. Mode choice adds car trips relative to B2, but slightly reduces the tailpipe-proxy rebound due to distance/time composition. The next execution step is either robustness propagation for the two additional strict-pass micro inputs or an upgrade from static correction to time-windowed link-cost/capacity correction before treating the real-road AMF as final.

2026-05-30 update: The feedback-operator upgrade has now passed its Open Berlin B3 smoke/pilot gate. Script: `scripts/real_road_mapping/run_open_berlin_b3_time_windowed_feedback.py`; reports: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B3_TIME_WINDOWED_FEEDBACK_0IT_REPORT.md`, `OPEN_BERLIN_B3_TIME_WINDOWED_FEEDBACK_3IT_REPORT.md`, and `OPEN_BERLIN_TIME_WINDOWED_VS_STATIC_COMPARISON.md`. The runner converts the same one-minute SUMO correction table into MATSim `networkChangeEvents` and verifies that Open Berlin runs with `network.timeVariantNetwork=true`. The 0-iteration gate passes with a small immediate proxy improvement (`-0.002076%`). The 3-iteration B3 pilot reverses the micro benefit (`+0.094285%` city proxy, `+43` car trips, `+0.088112%` car-km), whereas the earlier static 3-iteration pilot had been `benefit_preserved`. This means the current next step should prioritize time-windowed B1/B2/B3 attribution, then decide whether a 20-iteration dynamic B3/B1/B2 batch is needed before robustness strategies.

2026-05-30 update: Time-windowed B1/B2/B3 attribution has now been run as a 3-iteration pilot. Script: `scripts/real_road_mapping/run_open_berlin_time_windowed_attribution.py`; report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B123_TIME_WINDOWED_ATTRIBUTION_3IT_REPORT.md`. Under the dynamic operator, B1 route-only already reverses the direct SUMO micro-CO2 benefit (`+0.030685%` city proxy), B2 route plus departure-time amplifies the reversal (`+0.110131%`), and B3 full behavior remains reversed but smaller than B2 (`+0.094285%`). The dynamic attribution therefore differs from the static 20-iteration pattern. The next execution step is a 20-iteration dynamic B3 check; if it confirms the same sign, decide whether dynamic B1/B2 20it is necessary for main-text attribution or can remain a pilot diagnostic.

2026-05-31 update: The 20-iteration dynamic B3 check has now completed. Report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B123_TIME_WINDOWED_ATTRIBUTION_20IT_REPORT.md`; comparison note updated: `OPEN_BERLIN_TIME_WINDOWED_VS_STATIC_COMPARISON.md`. The B3 full-behavior reversal persists and strengthens under the time-windowed operator: city tailpipe proxy `+0.123807%`, AMF proxy `-0.168038`, car trips `-22`, car-km `+0.118530%`, mean car travel time `+4.725 s`. Because car trips fall while car-km rises, the 20it dynamic rebound should be interpreted as route-distance / network-cost composition rather than simple induced car demand. The next execution step should prioritize time-windowed B3 robustness for the two other strict-pass micro-benefit inputs (`protected_static_balanced` and `protected_static_weak_sigma_only`). Dynamic B1/B2 20it should be reserved for main-text mechanism attribution if the 3it attribution is judged insufficient.

2026-05-31 update: The time-windowed Open Berlin B3 20-iteration robustness check is complete for all three strict-pass real-road micro-benefit inputs. Report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_TIME_WINDOWED_B3_20IT_ROBUSTNESS_REPORT.md`; summary table: `open_berlin_time_windowed_b3_20it_robustness.csv`. All three inputs remain `benefit_reversed`: `protected_static_weaker` city proxy `+0.123807%`, `protected_static_balanced` `+0.069831%`, and `protected_static_weak_sigma_only` `+0.128694%`. The sign is therefore robust to the calibrated micro-benefit strategy. The mechanisms are mixed: `balanced` has a small induced-car component (`+28` car trips), while `weaker` and `weak_sigma_only` reduce car trips but increase car-km and excess time, showing route-distance / network-cost rebound without net car-trip induction. The next execution step should be either replacement-style hybrid emissions accounting for the canonical micro-region or dynamic B1/B2 20it only if a long-adaptation attribution figure is needed.

2026-06-01 update: The paper logic has been expanded from "behavioral rebound can reverse micro benefits" to a broader preserved-benefit boundary problem. New plan file: `02_execution_plan/PRESERVED_BENEFIT_BOUNDARY_EXPERIMENT_PLAN.md`. New diagnostic: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B3_20IT_SIGNAL_SUFFICIENCY_BOUNDARY_REPORT.md`. The accounting target is now explicit: `Delta E_city = Delta E_SUMO_micro_region + Delta E_MATSim_outside_micro_region`, and preserved benefit requires the sum to be negative. The single-bottleneck Open Berlin bridge is below break-even for all three strict-pass inputs. Under micro-region replacement, `protected_static_weaker` needs about `25.9` equivalent independent bottleneck signals or `96.1%` rebound reduction, `protected_static_balanced` needs about `17.0` signals or `94.1%` reduction, and `protected_static_weak_sigma_only` needs about `428.6` signals or `99.8%` reduction. The next execution step should implement replacement-style hybrid accounting and then convert this into a boundary sweep over bottleneck coverage, penetration/effect size, route/cost guards, demand-management guards, strategy class and B1/B2/B3 behavior.

2026-06-01 update: Replacement-style hybrid accounting v0 has been implemented and run. Script: `scripts/real_road_mapping/analyze_open_berlin_replacement_hybrid_accounting.py`; report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_REPLACEMENT_HYBRID_ACCOUNTING_V0_REPORT.md`. The v0 accounting uses:

```text
E_hybrid =
E_MATSim_city_proxy
-
E_MATSim(anchor link/time-window mask)
+
E_SUMO(micro-region CO2 per vehicle * MATSim mask traversals)
```

This is deliberately exposure-scaled: the SUMO 1029-vehicle route slice is not inserted as a raw absolute city quantity. Instead, SUMO direct micro-region CO2 is converted to per-vehicle CO2 and scaled by the number of Open Berlin car traversals observed in the same mapped mask. The result remains `benefit_reversed` for all three strict-pass inputs (`+0.124060%`, `+0.070014%`, `+0.129128%` hybrid proxy delta for weaker, balanced and weak-sigma respectively). The important mechanism is that the current one-link anchor mask has very low baseline exposure and corrected B3 runs route more vehicles through it, so even a per-vehicle micro-region CO2 benefit does not guarantee an absolute local or citywide benefit. The next execution step should expand the replacement mask from one anchor link to the full SUMO corridor/micro-region mapping, then use that mask in the preserved-benefit boundary sweep.

Mechanism clarification: per-vehicle micro-region CO2 reduction should not be written as identical to a capacity increase. It is an emissions-intensity result. Capacity or cost improvement must be shown separately by SUMO outflow, discharge, travel-time, time-loss, queue and speed metrics. The current strict-pass protected inputs are interesting because they combine lower per-vehicle CO2 with discharge-preserving or discharge-positive traffic signals. MATSim then responds to the traffic-cost/capacity signal, not to CO2 itself.

Metric hierarchy clarification: per-vehicle CO2 was added for the hybrid accounting bridge only. It is not replacing the earlier primary and mechanism metrics. For fixed SUMO route-slice comparisons, total route-slice CO2 and total micro-region CO2 remain the main micro-emissions tests. VSP/high-VSP, acceleration, idle share, waiting and time loss explain why direct CO2 changes. Outflow, discharge, capacity, queue and travel time test the bottleneck mechanism. MATSim city proxy, hybrid emissions, car trips, car-km, mode share and AMF test the city response. Per-vehicle CO2 is the conversion factor used when SUMO emissions intensity must be scaled to the number of vehicles actually exposed in the MATSim mask after B3 feedback.

The B3 reversal is best interpreted with an intensity-exposure decomposition. If `e_per_vehicle` falls but the number of vehicles exposed to the treated bottleneck rises, local absolute emissions can still rise:

```text
E_micro = N_mask * e_per_vehicle
Delta E_micro approx N0 * Delta e + e0 * Delta N + Delta N * Delta e
```

The outside-network rebound term is the change in non-mask emissions caused by route redistribution, extra car-km, extra moving-excess/stop-go time, departure-time shifts and induced car demand. The Open Berlin results show that this rebound is not only a mode-choice story: two strict-pass strategies reduce car trips but still increase car-km and moving-excess time. The preserved-benefit boundary must therefore cover both demand guards and route/cost guards.

Final strict accounting route for manuscript-grade citywide emissions:

```text
MATSim B3 baseline/corrected re-equilibrium
-> extract actual vehicles, entry times and route fragments entering the micro-region mask
-> regenerate SUMO route slices for the actual exposed demand
-> rerun SUMO human/control micro-region simulations
-> compute SUMO direct micro-region total CO2 for actual exposed demand
-> replace corresponding MATSim micro-region/time-bin emissions
-> retain MATSim non-micro-region emissions
```

This is the target for final quantitative claims. It should follow, not precede, the corridor/micro-region mask upgrade. The current per-vehicle scaled hybrid v0 is an accounting gate and signal-sufficiency diagnostic; the next concrete execution step is to build the defensible corridor mask, then move to actual-demand SUMO reruns.

2026-06-01 update: T29 has produced the defensible corridor/micro-region mask and rerun hybrid accounting as v1. Script: `scripts/real_road_mapping/build_open_berlin_corridor_replacement_mask.py`; mask report: `04_simulation_assets/mapping/open_berlin_corridor_replacement_masks/60333313_CORRIDOR_REPLACEMENT_MASK_REPORT.md`; accounting report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_REPLACEMENT_HYBRID_ACCOUNTING_V1_REPORT.md`. The mask has 6 same-direction MATSim links across upstream/core/downstream and excludes opposite-direction near-misses. Baseline exposure is 22 corridor traversals, compared with 3 in anchor-link v0. Corrected B3 exposure still increases to 32, 33 and 51 traversals across the three strict-pass strategies, and hybrid deltas remain `benefit_reversed`: `+0.124546%`, `+0.070632%`, `+0.131166%`. The next concrete execution step is now T30 actual-demand SUMO replacement accounting, because the corridor boundary is no longer the main blocker.

2026-06-03 update: T30 has started with a completed actual-demand extraction gate (T30a). Script: `scripts/real_road_mapping/extract_open_berlin_corridor_actual_demand.py`; report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_CORRIDOR_ACTUAL_DEMAND_EXTRACTION_V1_REPORT.md`. This step streams the B3 20it MATSim event files and extracts actual car vehicles, entry/exit times, link traversals and grouped corridor episodes for the 60333313 replacement mask. The extraction exactly matches hybrid v1 traversal counts (`22` baseline, `32/33/51` corrected), so the event-level demand handoff is aligned with the prior accounting boundary. It also shows that corrected B3 increases actual corridor exposure at the vehicle-episode level: total episodes rise from `6` to `8/11/12`, while bottleneck-core-crossing episodes rise from `3` to `6/5/8`. A new caveat is now explicit: the corridor mask contains legitimate upstream/downstream context links, and some vehicles touch context without crossing the core. Therefore T30b should produce both a full-corridor SUMO replacement and a core-crossing subset before any manuscript-grade citywide emissions claim. The next concrete step is to build the SUMO route-regeneration bridge from these actual MATSim episodes to SUMO route templates or local route fragments.

2026-06-03 update: T30b has produced a working actual-demand SUMO route-regeneration and direct-CO2 rerun smoke. Script: `scripts/real_road_mapping/run_open_berlin_actual_demand_sumo_replacement.py`; report: `05_experiment_runs/phase3_real_road_actual_demand_sumo_replacement_v2/ACTUAL_DEMAND_SUMO_REPLACEMENT_V1_REPORT.md`. The rerun creates legal local SUMO route fragments from actual MATSim corridor episodes and runs seven conditions: baseline human, corrected-demand human counterfactual, and corrected-demand strategy for `protected_static_weaker`, `protected_static_balanced`, and `protected_static_weak_sigma_only`. All conditions exit with code `0`. The decomposition confirms the exposure mechanism: in the stable `full_corridor_micro_region` scope, total CO2 deltas are `+50.244%` (balanced), `+68.325%` (weaker), and `+125.758%` (weak-sigma). Exposure-only deltas are already `+50.478%`, `+73.932%`, and `+124.466%`; strategy-intensity deltas are much smaller (`-0.156%`, `-3.224%`, `+0.576%`). The rerun should be written as a bridge/smoke rather than final inventory because it lacks full-background traffic and multi-bottleneck coverage. Its main value is that the actual-demand SUMO handoff, full-corridor/core-crossing split, and exposure-versus-intensity accounting are now executable.

2026-06-03 update: A literature-aligned eco-driving controller package has been implemented as the next strategy layer beyond the calibrated static proxies. New files: `scripts/real_road_mapping/literature_eco_controllers.py`, `scripts/real_road_mapping/run_real_road_literature_eco_controllers.py`, and `02_execution_plan/LITERATURE_ALIGNED_ECO_DRIVING_CONTROLLER_PLAN.md`. The package implements three executable TraCI controller classes: `spat_eco_approach`, `queue_aware_eco_approach`, and `acc_cacc_adaptive`. A dry-run has generated routes, SUMO configs, parameter tables and a package report under `05_experiment_runs/phase3_real_road_literature_eco_controllers_v1/`. A shortened runtime API check for `spat_eco_approach` also exits with code `0` and records 4386 control samples with zero control errors; this is a plumbing check, not a CO2 result. Scientific interpretation: `protected_static_weaker` and `protected_static_balanced` remain mechanism-calibrated probes, not literature algorithms; the new SPaT-aware, queue-aware and ACC/CACC controllers provide literature-aligned strategy tests. The next experimental step is to run a SUMO-only canonical-bottleneck gate for these controllers and compare direct CO2, discharge/outflow, waiting/time-loss, VSP/high-VSP, teleports/collisions and control traces before any MATSim B1/B2/B3 reinjection.

2026-06-03 update: The SUMO-only canonical-bottleneck gate for literature-aligned controllers is complete through v2. The v1 full-route SPaT gate is retained as a failed-scope diagnostic: all-route speed guidance raised route CO2 by `+63.282%`, micro-region CO2 by `+49.229%`, reduced outflow by `-300 veh/h`, and increased mean time loss by `+457.423 s`, proving that eco-driving interventions must be localized to the selected micro-region/upstream control window. The v2 localized gate uses `upstream,cluster` roles and safety-bounded speed guidance. Results: `spat_eco_approach` fails the hard safety/CO2 gate (`17` collision teleports; route CO2 `+1.417%`; micro-region CO2 `+0.166%`); `acc_cacc_adaptive` fails the hard safety gate despite apparent CO2 reductions (`1350` collision teleports; route CO2 `-4.771%`; micro-region CO2 `-26.733%`); `queue_aware_eco_approach` is the only clean literature-aligned candidate (`0` collisions/teleports; micro-region CO2 `-0.479%`; route CO2 `+1.442%`; mean time loss `-12.324 s`; outflow `-60 veh/h`). Hard rule added: no controller with additional collision/teleport artifacts can be promoted to MATSim B1/B2/B3, even if its SUMO CO2 looks favorable. The next scientific step is a queue-aware refinement sweep, not city-scale reinjection: calibrate saturation headway, startup lost time, discharge distance, and/or penetration rate to seek zero-collision, route-neutral or route-reducing CO2 with preserved discharge.

2026-06-03 update: The first queue-aware refinement pilots are complete. Pilot v1 relaxes the discharge guard so upstream vehicles can receive queue/SPaT speed guidance; it improves the emissions direction (`+0.728%` route CO2, `-5.570%` micro-region CO2) but creates `21` collision teleports, so it is a safety-failed boundary point. Pilot v2 keeps the upstream guidance but makes it gentler (`6 s` command duration, `0.5 m/s` max speed drop per command, `20 s` max hold-for-green, `4.0 m/s` minimum guidance speed, and `40 m` close-signal no-command distance). Pilot v2 is clean (`0` collisions/teleports), has micro-region CO2 `-3.134%`, lowers mean time loss by `-11.895 s`, and improves peak outflow by `+120 veh/h`, but route-slice CO2 remains positive at `+0.802%`. Interpretation: queue-aware discharge protection is the most promising literature-aligned path, but it still needs a small grid calibration over penetration rate and speed-guidance limits before it can become a strict-pass micro-benefit input for MATSim B1/B2/B3.

2026-06-03 update: The queue-aware pilot-v2 mini-sweep is now complete. The new report is `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_pilot_v2/QUEUE_AWARE_REFINEMENT_MINI_SWEEP_SUMMARY.md`. Penetration-rate response is non-monotonic and no strict-pass point was found. `p = 0.25` is the best clean near-boundary point, with route-slice CO2 `+0.329%`, micro-region CO2 `-2.127%`, mean time loss `-1.523 s`, and outflow `+480 veh/h`. `p = 0.10` is safe but too weak, `p = 0.50` and `p = 0.75` trigger additional collision teleports, and `p = 1.00` is clean but still route-positive. Additional `p = 0.25` intensity/guard checks did not remove the route CO2 penalty without sacrificing safety, micro CO2 benefit or discharge. The next scientific step is not MATSim reinjection for this literature-aligned controller; it is route-side-effect diagnosis by edge role and time bin, then narrower upstream eligibility or side-effect guards. The current real-road AMF input set remains the calibrated static strict-pass variants.

2026-06-04 update: The queue-aware route-side-effect diagnosis has been implemented and run. Script: `scripts/real_road_mapping/analyze_queue_aware_route_side_effects.py`; reports: `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_penetration_p025_v1/route_side_effect_diagnostics/QUEUE_AWARE_ROUTE_SIDE_EFFECT_DIAGNOSTIC_REPORT.md` and `05_experiment_runs/phase3_real_road_literature_eco_controllers_queue_refine_pilot_v2/route_side_effect_diagnostics/QUEUE_AWARE_ROUTE_SIDE_EFFECT_DIAGNOSTIC_REPORT.md`. The diagnosis confirms that the route-positive sign comes from outside the treated micro-region. At `p = 0.25`, the treated micro-region saves `-3.117 kg CO2`, but non-micro route-slice edges add `+8.926 kg`, producing a net route-slice increase of `+5.809 kg`. At `p = 1.00`, the treated micro-region saves `-4.593 kg`, but non-micro route-slice edges add `+18.752 kg`, producing a net increase of `+14.159 kg`. This is a nested version of the paper's main accounting problem: local benefit can be reversed by outside exposure/side-effect terms. The next controller step is to inspect top positive `other_route_slice` edges/time bins and constrain command eligibility or add route-side-effect guards.

2026-06-04 update: The next-stage hybrid city deployment workflow has been formalized. New operating manual: `02_execution_plan/HYBRID_CITY_DEPLOYMENT_EXPERIMENT_FLOW.md`; boundary plan updated: `02_execution_plan/PRESERVED_BENEFIT_BOUNDARY_EXPERIMENT_PLAN.md`. The key correction is that `penetration` is now defined as a vehicle-level eco-equipped state that must be used consistently across the SUMO micro-region and MATSim outside-region accounting. The micro-region is therefore a mixed fleet, not automatically 100% eco-driving:

```text
eco-equipped vehicle:
  SUMO micro-region -> eco / queue-aware / hybrid controller
  MATSim outside region -> EF_base * (1 - r_outside)

non-equipped vehicle:
  SUMO micro-region -> human driving
  MATSim outside region -> EF_base
```

The workflow also separates the next experiments into two MATSim lines. Stage 2A is `micro-only injection`: only SUMO-derived traffic-cost/capacity signals are fed to MATSim B1/B2/B3, and no outside-region mild-eco benefit is credited. Stage 2B is `full hybrid deployment`: outside-region mild eco is represented explicitly in emissions accounting through `r_outside`, and only later in behavior-coupled runs if the strategy also changes speed, capacity, travel time or route attractiveness. The outside intensity benefit is not an arbitrary discount. It must be constrained by three sources: SUMO full-route/non-micro route-slice CO2/km, literature-reported eco-driving benefit ranges, and break-even inversion under observed MATSim rebound. The immediate next experimental step is therefore a SUMO-only mixed-fleet hybrid strategy gate, followed by `r_micro` / `r_outside_observed` estimation and then the Stage 2A/2B MATSim workflow.

2026-06-04 update: The SUMO-only mixed-fleet hybrid strategy gate v1 has now been implemented and run. New runner: `scripts/real_road_mapping/run_real_road_hybrid_strategy_gate.py`; report: `05_experiment_runs/phase3_real_road_hybrid_strategy_gate_v1/HYBRID_STRATEGY_GATE_REPORT.md`. The compact gate used the fixed `60333313` / Molkenmarkt route slice with 1029 vehicles and `p = 0.25, 1.00`. It compared human, whole-trip mild eco, local queue-aware, and hybrid mild-plus-queue variants with a stable equipped-fleet assignment.

Key result: whole-trip mild eco is the current clean fixed-route candidate, not the queue-aware hybrid. `trip_wide_mild_eco_weaker` passes at both penetrations (`route CO2 -0.280% / -0.737%`; `micro CO2 -3.447% / -4.733%`). `trip_wide_mild_eco_balanced` passes at full penetration (`route CO2 -0.267%`; `micro CO2 -4.062%`) and is partial at `p = 0.25`. Local queue-aware and hybrid queue-aware variants remain diagnostics: they either raise route-slice CO2, raise micro-region CO2, lose outflow, or create additional collision/teleport artifacts at full penetration. This is scientifically useful because it shows that adding a local queue override is not automatically superior to a simpler calibrated mild-eco driving style.

Immediate next step: convert the Stage-1 gate into Stage-2 inputs. First, derive `r_micro`, `r_outside_observed` and traffic-cost/capacity correction tables from the strict-pass mild-eco conditions. Then run Stage 2A micro-only MATSim propagation for `trip_wide_mild_eco_weaker` (primary) and `trip_wide_mild_eco_balanced` (robustness). After that, run Stage 2B outside-intensity accounting using the observed non-micro route-slice signal as a bounded input, not as an unconditional citywide discount. Queue-aware/hybrid queue should remain in the diagnostic branch until route-side effects are controlled.

2026-06-04 update: The Stage-2 input package has now been generated. New script: `scripts/real_road_mapping/prepare_hybrid_stage2_input_package.py`; report: `05_experiment_runs/phase3_real_road_hybrid_stage2_input_v1/HYBRID_STAGE2_INPUT_PACKAGE_REPORT.md`. It produces strategy selection, edge/time-bin metrics, region/time-bin metrics, CO2/km intensity deltas, outside-intensity boundary inputs, time-windowed interface feedback, network-correction candidates and a B1/B2/B3 run manifest. The key scientific input is that `trip_wide_mild_eco_weaker_p025` has a clear micro-region CO2/km benefit (`+3.434%`) but essentially neutral outside-route intensity evidence (`-0.004%`), while `trip_wide_mild_eco_weaker_p100` has the strongest full-penetration outside signal (`+0.388%`). This keeps the workflow falsifiable: Stage 2A tests traffic/cost propagation without outside benefit, and Stage 2B can only credit outside-region intensity using bounded evidence.

Stage 2A has also passed the B3 0it interface gate for `trip_wide_mild_eco_weaker_p025`. The parameterized runner `scripts/real_road_mapping/run_open_berlin_b3_time_windowed_feedback.py` now accepts custom input/output paths. Report: `05_experiment_runs/phase3_real_road_hybrid_stage2a_micro_only_v1/OPEN_BERLIN_B3_TIME_WINDOWED_FEEDBACK_0IT_REPORT.md`; status: `exit_code = 0`, 63 time-bin events plus one reset, change-events and `timeVariantNetwork` confirmed in the emitted config. This is not yet a behavioral AMF result because `0it` has no replanning. A B3 20it attempt reached about iteration 9 before the one-hour command timeout and must be rerun with a longer wall-time budget. The immediate next runtime step is therefore a Stage 2A B3 behavior run for `trip_wide_mild_eco_weaker_p025`, preferably a 10it pilot followed by the full 20it run.

2026-06-05 update: The Stage 2A B3 behavior run for `trip_wide_mild_eco_weaker_p025` has now completed. The runner was upgraded with conservative light-output support after an initial failure caused by disk pressure and an overly aggressive `writePlansInterval=0` setting. The successful light mode disables large events/snapshots/graphs but keeps plans/trips outputs required by Open Berlin and the city-proxy summarizer. A matched B3 10it pilot gives city proxy `-0.054351%`, AMF `+0.194441`, `-30` car trips and `-0.042383%` car-km. The full B3 20it corrected run gives city proxy `-0.091758%`, AMF `+0.328266`, `-144` car trips and `-0.104984%` car-km against the existing B3 20it uncorrected baseline. This is the first real-road hybrid Stage 2A case in which the primary low-penetration micro-only signal is preserved after B3 behavior feedback. It remains distinct from Stage 2B because no outside-region mild-eco intensity benefit has been credited.

2026-06-07 update: The Stage 2A full-penetration robustness panel and the first Stage 2B break-even boundary diagnostic have now been generated. New script: `scripts/real_road_mapping/analyze_hybrid_stage2a_robustness_boundary.py`; outputs: `05_experiment_runs/phase3_real_road_hybrid_stage2a_micro_only_v1/HYBRID_STAGE2A_ROBUSTNESS_BOUNDARY_REPORT.md`, `hybrid_stage2a_robustness_panel.csv`, and `hybrid_stage2a_stage2b_break_even_boundary.csv`. The low-penetration `trip_wide_mild_eco_weaker_p025` case remains `benefit_preserved` in Stage 2A (`-0.091758%` city proxy, AMF `+0.328266`). Both full-penetration robustness cells reverse under micro-only accounting: `trip_wide_mild_eco_balanced_p100` gives `+0.069831%`, while `trip_wide_mild_eco_weaker_p100` gives `+0.123807%` despite the strongest SUMO route and micro-region CO2 reductions. This makes the paper's boundary logic sharper: penetration and micro benefit size are not sufficient by themselves; the sign depends on route-distance exposure, demand response and outside-region emissions intensity.

The next execution step should be Stage 2B accounting-only outside-intensity sweep. Use the break-even values from the diagnostic: `balanced_p100` requires about `0.072%` outside CO2/km benefit but has adverse observed outside evidence (`-0.070%`), while `weaker_p100` requires about `0.128%` and has observed outside evidence of about `+0.388%`. Stage 2B should be labelled as accounting-only unless the deployment also represents behavior-coupled cost, route and demand effects. After Stage 2B, run route/cost guard and demand-guard boundary tests only for cells that remain reversed or policy-ambiguous.

2026-06-07 update: The Stage 2B outside-intensity accounting sweep has now been executed. New script: `scripts/real_road_mapping/analyze_hybrid_stage2b_outside_intensity_sweep.py`; outputs: `05_experiment_runs/phase3_real_road_hybrid_stage2a_micro_only_v1/HYBRID_STAGE2B_OUTSIDE_INTENSITY_SWEEP_REPORT.md`, `hybrid_stage2b_outside_intensity_sweep.csv`, and `hybrid_stage2b_outside_intensity_sweep_summary.csv`. Under observed outside-route evidence, `weaker_p025` remains preserved (`-0.088307%`), `balanced_p100` remains reversed and worsens (`+0.137605%`), and `weaker_p100` becomes accounting-preserved (`-0.253205%`). The next execution step is route/cost and demand-guard boundary testing for the full-penetration cases, especially to distinguish an accounting-preserved `weaker_p100` cell from a behavior-coupled deployment that may still generate route-distance or demand rebound.

2026-06-07 update: The first Stage 2C route/cost and demand-guard diagnostic has now been executed. New script: `scripts/real_road_mapping/analyze_hybrid_stage2c_route_demand_guard_boundary.py`; outputs: `05_experiment_runs/phase3_real_road_hybrid_stage2a_micro_only_v1/HYBRID_STAGE2C_ROUTE_DEMAND_GUARD_BOUNDARY_REPORT.md` and `hybrid_stage2c_route_demand_guard_boundary.csv`. This diagnostic decomposes positive rebound into induced-demand distance, route-residual distance and stop-go proxy components. `balanced_p100` is mainly induced-demand plus small route-distance; it cannot be rescued by a single distance or demand guard under the observed adverse outside signal. `weaker_p100` is mainly route-distance plus stop-go rebound; without outside credit it needs nearly complete combined rebound control, while with observed outside credit it is accounting-preserved but still needs behavior-coupled side-effect testing. The next executable experiment should be a small behavior-coupled guard scenario rather than another accounting table.

2026-06-08 update: The small behavior-coupled guard scenario has now been run on GPU1 for `trip_wide_mild_eco_weaker_p100_routeguard050`. Result package: `05_experiment_runs/phase3_remote_gpu1_stage2c_routeguard050_v1`; report: `GPU1_STAGE2C_ROUTEGUARD050_B3_20IT_RESULT_REPORT.md`. The B3 20it guard run completes cleanly and reduces the unguarded full-penetration weaker rebound from `+0.123807%` to `+0.070131%`, with car trips `-85`, car-km `+0.057499%`, moving-excess time `+4.903 s`, and AMF `-0.095186`. The direction remains `benefit_reversed`, which is scientifically useful: route/cost guarding is a partial mitigation rather than a standalone proof of preserved benefit.

The same routeguard050 final behavior state was replayed with events and passed through a corridor hybrid-accounting diagnostic. New report: `05_experiment_runs/phase3_remote_gpu1_stage2c_routeguard050_v1/ROUTEGUARD050_HYBRID_ACCOUNTING_ROUTEGUARD050_V1_REPORT.md`; compatibility runner: `scripts/real_road_mapping/analyze_routeguard050_hybrid_accounting_py36.py`. The corridor replacement mask sees exposure grow from `22` baseline traversals to `62` corrected traversals. Therefore micro-region replacement alone remains reversed (`+0.073260%`) even after replacing the MATSim mask proxy with scaled SUMO micro CO2. When the observed outside-route intensity benefit is credited (`0.375131%` CO2/km), the hybrid accounting crosses to `-0.290646%`, `benefit_preserved`. This should be framed as conditional preserved benefit: preservation requires a combination of route/cost guard, enough measured outside-intensity benefit, and bounded exposure rebound. The next execution step is to replace the scaled corridor accounting with an actual-demand SUMO replacement rerun for the routeguard050 final behavior, then run an outside-intensity break-even/sensitivity sweep.

2026-06-08 update: The routeguard050 actual-demand SUMO replacement gate has now been executed on GPU1 and analyzed locally. Outputs: `05_experiment_runs/phase3_remote_gpu1_stage2c_routeguard050_v1/OPEN_BERLIN_CORRIDOR_ACTUAL_DEMAND_EXTRACTION_ROUTEGUARD050_V1_REPORT.md`, `actual_demand_sumo_replacement_routeguard050_v1/ACTUAL_DEMAND_SUMO_REPLACEMENT_V1_REPORT.md`, `ROUTEGUARD050_ACTUAL_DEMAND_BOUNDARY_ROUTEGUARD050_V1_REPORT.md`, `routeguard050_actual_demand_boundary_routeguard050_v1.csv`, and `routeguard050_actual_demand_outside_intensity_sweep_routeguard050_v1.csv`. The strict actual-demand bridge shows that micro replacement is not the source of the preserved sign. The generated SUMO replacement demand rises from `6` baseline route fragments to `15` corrected fragments. For the full-corridor micro-region scope, direct SUMO CO2 changes by `+233.350%`; `+232.410%` is exposure-only and `+0.283%` is the strategy-intensity term. After removing the MATSim mask proxy and adding this actual SUMO delta, the city proxy remains `+0.070368%`. Break-even requires only `0.072537%` outside-route CO2/km benefit, and the measured outside evidence is `0.375131%`, which gives `-0.293545%`. This confirms conditional preservation but also makes the limitation sharper: the deployment works only if outside-region intensity evidence is accepted and generalizes; actual-demand micro replacement alone still reverses.

2026-06-09 update: The Open Berlin multi-bottleneck weighted panel has been initialized and the first three-candidate SUMO-only strategy gate has completed. Panel manifest: `05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_v1/OPEN_BERLIN_MULTIBOTTLENECK_WEIGHTED_PANEL_V1_REPORT.md`; strategy-gate package: `05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1/OPEN_BERLIN_WEIGHTED_PANEL_STRATEGY_GATE_V1_REPORT.md`; scripts: `scripts/real_road_mapping/prepare_open_berlin_multibottleneck_weighted_panel.py` and `scripts/real_road_mapping/summarize_open_berlin_panel_strategy_gate.py`. The first completed-panel result is heterogeneous. `trip_wide_mild_eco_weaker` remains plausible with weighted route CO2 deltas of `-0.261%` (`p = 0.25`) and `-0.256%` (`p = 1.00`), but it is clean on only `1/3` candidates. `trip_wide_mild_eco_balanced` has positive weighted route CO2 at both penetrations and should not be carried as the main panel candidate. The next execution step is to expand the executable panel by route-gate tracing and smoke-testing `4615457#0` and `-4399488`, then rerun the same weighted aggregation before a panel-level MATSim reinjection decision.

2026-06-09 update: The existing-cutout panel expansion has now been completed. `prepare_multi_bottleneck_sumo_route_slices.py` was updated to support explicit reserve-candidate selection, then `4615457#0` and `-4399488` were route-gated, smoke-tested and run through the mixed-fleet strategy gate. The regenerated five-candidate panel summary gives `trip_wide_mild_eco_weaker_p025` route CO2 `-0.408%`, micro CO2 `-0.867%`; `trip_wide_mild_eco_weaker_p100` route CO2 `-0.569%`, micro CO2 `-1.806%`; `trip_wide_mild_eco_balanced_p025` route CO2 `+0.510%`; and `trip_wide_mild_eco_balanced_p100` route CO2 `+0.272%`. This reinforces the heterogeneity finding: weaker is the only panel-boundary candidate, while balanced remains route-positive at panel level. The next execution step is to construct panel-level preserved-benefit boundary inputs from the five-candidate gate, then choose between panel-level MATSim reinjection and outside-Mitte new SUMO cutouts for external validity.

2026-06-09 update: The five-candidate panel has been converted into a panel-level Open Berlin Stage-2 input and deployed to CPU1 for MATSim coupling. New preparer: `scripts/real_road_mapping/prepare_open_berlin_panel_stage2_input.py`; package: `05_experiment_runs/phase3_open_berlin_panel_stage2_input_v1/OPEN_BERLIN_PANEL_STAGE2_INPUT_REPORT.md`. The selected panel strategy is `trip_wide_mild_eco_weaker_p100`, with weighted route CO2 `-0.568968%`, weighted micro CO2 `-1.805772%`, `1/5` clean candidates, and `1602` network-correction rows. The B3 0it dynamic coupling smoke passed on CPU1 after adding local MATSim vehicle and network-change-event XSD localization to avoid remote schema timeouts; the emitted config confirms both change-events and `timeVariantNetwork=true`. A matched B3 20it uncorrected baseline also completed on CPU1 in `2694.688 s`. The corrected B3 20it feedback run has been launched as a detached background job and was observed at least through iteration `it.7`; direct rerun attempts failed because the background run held the output-directory logfile lock, so they are operational collisions rather than model results. The next concrete step is to reconnect, wait for the corrected Stage2b output, compute panel city proxy/AMF, and then decide whether the evidence supports broader outside-Mitte cutout expansion before panel B1/B2 attribution.

2026-06-10 update: The panel-level Open Berlin B3 20it time-windowed MATSim coupling result has been retrieved from GPU1 and summarized locally. Result package: `05_experiment_runs/phase3_open_berlin_panel_gpu1_b3_20it_v1`; report: `OPEN_BERLIN_B3_TIME_WINDOWED_FEEDBACK_20IT_REPORT.md`. The run exits with code `0`, writes `it.1` through `it.20`, uses `305` time-bin change events plus `5` resets, and confirms both `network.inputChangeEventsFile` and `timeVariantNetwork=true`. Against the matched B3 20it uncorrected baseline, the five-candidate panel remains `benefit_reversed`: city tailpipe proxy `+0.112405%`, AMF proxy `-0.197559`, car trips `+270`, and car-km `+0.108558%`. This is scientifically important: even a heterogeneous five-bottleneck panel with weighted route-slice CO2 `-0.568968%` and weighted micro-region CO2 `-1.805772%` does not automatically preserve the benefit after B3 route/departure/mode feedback.

2026-06-10 update: The panel-level Stage 2B outside-intensity accounting boundary has now been computed. New analyzer: `scripts/real_road_mapping/analyze_open_berlin_panel_stage2b_outside_boundary.py`; report: `05_experiment_runs/phase3_open_berlin_panel_gpu1_b3_20it_v1/PANEL_STAGE2B_OUTSIDE_INTENSITY_BOUNDARY_REPORT.md`; tables: `panel_stage2b_outside_intensity_boundary_summary.csv`, `panel_stage2b_outside_intensity_sweep.csv`, and `panel_stage2b_candidate_outside_intensity_evidence.csv`. The Stage 2A B3 rebound requires only `0.115810%` outside-route CO2/km benefit to break even when credited to corrected car-km exposure. The observed weighted panel outside-route benefit is `0.424788%`, giving an accounting city delta of `-0.299894%`; even the unweighted candidate-mean outside benefit (`0.197919%`) gives `-0.079695%`. This is conditional accounting preservation, not a behavior-coupled universal claim, because candidate-level outside evidence is heterogeneous: `60333313`, `4615457#0`, and `-24242882` are beneficial, while `-4399488` and `-159081775` are adverse. The next execution step is to start the outside-Mitte SUMO cutout queue for external validity before making any citywide coverage claim; panel B1/B2 attribution can follow later if the manuscript needs the behavior-channel decomposition.

2026-06-10 update: The outside-Mitte SUMO cutout queue has been initialized. New preparer: `scripts/real_road_mapping/prepare_open_berlin_outside_mitte_cutout_queue.py`; package: `05_experiment_runs/phase3_open_berlin_outside_mitte_cutout_queue_v1/OUTSIDE_MITTE_SUMO_CUTOUT_QUEUE_V1_REPORT.md`; queue table: `outside_mitte_cutout_queue_v1.csv`. The coverage-first order is `330951949#0` (arterial corridor, 1,800 m radius), `226972815` (merge/ramp, 2,200 m), `322543975` (commercial/activity-center, 2,000 m), followed by reserve type-coverage candidates `462969550#0` (signal/intersection, 1,200 m) and `-1079247911` (bridge/narrow passage, 1,200 m). This step produces an asset-generation sequence, not new SUMO evidence. The blocking requirement is now explicit: each candidate needs an OSM-derived or equivalent SUMO network covering its recommended bbox, geometry QA against the Open Berlin MATSim link, route-gate tracing, a one-hour route slice, and human/strategy smoke gates before entering the weighted panel.

2026-06-10 update: T49 has generated the first outside-Mitte executable cutout for `330951949#0` as a MATSim-derived SUMO engineering skeleton. New generator: `scripts/real_road_mapping/generate_open_berlin_outside_mitte_matsim_cutout.py`; package: `05_experiment_runs/phase3_open_berlin_outside_mitte_cutout_330951949_v1/OUTSIDE_MITTE_330951949_MATSIM_DERIVED_CUTOUT_REPORT.md`. The cutout contains `1293` ordinary edges, `6005` lanes and the target edge. The route-slice generator was repaired to read only MATSim `selected="yes"` plans and to remove same-vehicle/same-depart duplicates; this changes the formal target-hour exposure from the earlier 96 engineering route instances to `22` selected-plan route instances, with `221` all-day selected-plan crossings. The repaired MATSim-derived human smoke is clean: `22/22` arrived, `0` collisions, `0` teleports, mean time loss `77.430 s`, direct SUMO CO2 `27304.768 g`. This remains an engineering skeleton for ID alignment and handoff testing, while OSM-derived cutout parity is the preferred micro-physics gate before publication-strength external-validity claims.

2026-06-10 update: The OSM-derived cutout parity gate has now been executed and repaired for the same `330951949#0` bbox. Direct Overpass QL download succeeded after the SUMO `osmGet.py` default endpoint returned `406` and alternative endpoints returned `429/404`. New scripts: `scripts/real_road_mapping/qa_open_berlin_outside_mitte_osm_cutout.py` and `scripts/real_road_mapping/build_open_berlin_osm_routed_slice.py`; package: `05_experiment_runs/phase3_open_berlin_outside_mitte_osm_cutout_330951949_v1`. The OSM-derived SUMO net has `1297` ordinary edges, `1919` ordinary lanes, `1179` junctions and `82` traffic-light logics. Geometry parity is strong: nearest OSM/SUMO edge `1319270528#1` lies `0.000 m` from the MATSim target line. The initial broad anchor-scope route gate was diagnostic, not clean: the old 96-route engineering slice produced `11` jam teleports, and after selected-plan repair the broad anchor scope still had `2` teleports because vehicles traversed unrelated downstream roundabouts. The valid single-bottleneck gate is now the `local_target_window` scope: upstream gate `4453036#0`, target edge `1319270528#1`, downstream gate `1454229218#3`; `22/22` vehicles route and arrive with `0` collisions and `0` teleports, mean time loss `6.420 s`, and direct SUMO CO2 `3623.778 g`. Therefore the next step is a local-window mixed-fleet strategy gate for this candidate, while broad anchor-scope OSM runs remain diagnostic for future larger-corridor modeling.

2026-06-10 method note: The outside-region emissions-intensity correction `r_outside` has been formalized for manuscript use. New note: `07_manuscript_materials/OUTSIDE_INTENSITY_BENEFIT_METHOD_NOTE.md`. The correction is computed as `1 - (CO2/km)_eco_outside / (CO2/km)_human_outside` on SUMO non-micro route-slice or full-route evidence, checked against literature-plausible eco-driving/connected-control ranges, and compared with the break-even value inverted from the MATSim B3 rebound. This makes clear that Stage 2B uses a measured or bounded outside-route CO2/km benefit for eligible eco-equipped outside exposure, not an arbitrary citywide emissions discount.

2026-06-10 update: T51 has completed the first outside-Mitte OSM local-window mixed-fleet strategy gate for `330951949#0` / Am Juliusturm. The OSM cutout is now usable for the single-bottleneck local-window gate, with upstream `4453036#0`, target `1319270528#1`, and downstream `1454229218#1/1454229218#3`. The tested route slice has `22` Open Berlin selected-plan vehicles; all strategy conditions complete with `22/22` arrived, `0` collisions and `0` teleports.

The local-window strategy result should be used as external-validity micro evidence, not yet as a citywide deployment result. Low-penetration mild eco produces the cleanest signal: `trip_wide_mild_eco_weaker_p025` gives route CO2 `-0.991%` and micro-region CO2 `-1.241%`, and `trip_wide_mild_eco_balanced_p025` gives route CO2 `-0.831%` and micro-region CO2 `-1.283%`. Full-penetration weaker is still negative but small (`-0.135%` route CO2), while full-penetration balanced becomes adverse (`+1.462%` route CO2). Therefore the next panel step should not blindly promote full penetration. Treat this result as a route-scope-clean OSM micro-physics gate and use it to update the weighted-panel candidate evidence; any MATSim reinjection or Stage 2B outside-intensity use still requires the same exposure, penetration and `r_outside` accounting rules as the existing panel workflow.

2026-06-10 update: The outside-Mitte panel has now moved from one OSM candidate to two OSM candidates. V2 adds `330951949#0`; V3 adds `226972815`, a merge/ramp candidate. `226972815` passes the engineering and OSM gates: `343` all-day matched selected-plan routes, `27` target-hour routes, OSM nearest edge `226972815` at `1.599 m`, and local-window human smoke with `27/27` arrived, `0` collisions and `0` teleports. Its strategy result is adverse: weaker p=0.25 route CO2 `+0.048%` and micro CO2 `+0.461%`; weaker p=1.00 route `+0.871%` and micro `+0.443%`; balanced cells are also positive. In the seven-candidate panel, weaker remains the only route-benefit family but the weighted benefit weakens (`-0.499%` at p=0.25, `-0.261%` at p=1.00). This makes the next scientific move clear: continue the outside-Mitte type-coverage queue before new MATSim B3 reinjection. The next candidate should be `322543975`, the commercial/activity-center case.

2026-06-10 update: T54 has completed `322543975`, adding the third outside-Mitte OSM type: commercial/activity-center corridor. It has stronger exposure than the previous outside-Mitte candidates (`60` target-hour route instances) and a clean OSM local-window baseline with visible delay (`17.983 s` waiting, `26.301 s` time loss). The strategy result is near-neutral: weaker p=0.25 route CO2 `-0.039%`, micro `-0.036%`; weaker p=1.00 route `+0.022%`, micro `-0.174%`; balanced is route-positive. The eight-candidate V4 panel keeps weaker route-negative but weaker than before (`-0.406%` at p=0.25 and `-0.203%` at p=1.00). This is a useful boundary result: as outside-Mitte type coverage broadens, the average mild-eco benefit shrinks rather than strengthens. Before a new panel-level MATSim B3 run, add at least one signal/intersection reserve candidate, `462969550#0`, to avoid making a behavior-feedback claim on a panel that still lacks signal/intersection external validity.

2026-06-10 update: T55 has completed the signal/intersection reserve candidate `462969550#0` / Alt-Mahlsdorf and generated the nine-candidate V5 panel. The MATSim-derived engineering cutout produced `184` all-day selected-plan crossings and `15` target-hour route instances; the OSM-derived cutout has exact target parity (`462969550#0`, `0.000 m`). A short 24 m immediate edge window was intentionally rejected as mechanistically too small. The final signal-approach local window spans about `612 m` from `473757825` to `151465238#2`, and the human smoke is clean (`15/15` arrived, `0` collisions, `0` teleports) with visible signal delay (`22.07 s` waiting, `37.48 s` time loss). The fixed-route strategy gate gives the strongest outside-Mitte positive signal so far: `trip_wide_mild_eco_weaker_p100` route CO2 `-5.176%` and micro CO2 `-5.085%`; `trip_wide_mild_eco_balanced_p100` route `-4.593%` and micro `-4.164%`. The nine-candidate panel V5 now gives weaker p=0.25 weighted route CO2 `-0.374%` and micro `-0.542%`, and weaker p=1.00 route `-0.687%` and micro `-1.324%`; balanced is still route-positive at panel level.

Scientific implication: adding a signal/intersection candidate does not overturn the heterogeneity thesis; it sharpens it. Arterial and signalized-intersection windows can produce clear mild-eco benefits, while merge/ramp and some activity-center windows are adverse or near-boundary. The next execution step should therefore move from fixed-route SUMO panel evidence to behavior-coupled validation: build/update the panel Stage-2 input package from V5 and run a new Open Berlin B3 propagation for `trip_wide_mild_eco_weaker_p100`, with `p=0.25` as a lower-penetration comparator if runtime allows. The remaining `-1079247911` bridge/narrow-passage candidate is useful supplementary coverage, but it should not block the first V5 panel-level B3 run.

2026-06-12 update: T56 has completed the V5 panel-level Open Berlin B3 behavior propagation on CPU1. The V5 input package was built from nine completed panel candidates and used `trip_wide_mild_eco_weaker_p100` as the main heterogeneous panel strategy. A small but important runtime fix was required: on CPU1, MATSim XML parsing can time out when it tries to retrieve remote DTD/XSD files. The runner now writes local offline copies for plans, facilities, transit schedule, counts, vehicles and network-change events, so long Open Berlin jobs no longer depend on external schema downloads.

Execution status: the corrected B3 20it run reached `it.20` and exited with code `0`; the matched uncorrected B3 20it baseline also exited with code `0`; summarize-only then generated the paired city proxy under `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs/`. The dynamic feedback operator contains `414` one-minute time-bin events and `9` reset events, with `network.inputChangeEventsFile` and `timeVariantNetwork=true` confirmed in the emitted config.

Main result: the nine-candidate V5 panel remains `benefit_reversed`. Direct SUMO evidence is negative at the weighted panel level (`route CO2 -0.686596%`, `micro-region CO2 -1.324006%`), but Open Berlin B3 city tailpipe proxy increases by `+0.158806%` after route/departure/mode feedback. AMF proxy is `-0.231294`; car trips increase by `+178`; car-km increases by `+0.146183%`; mean car travel time changes by `-0.663 s`; moving-excess time increases by `+1.471 s`.

Scientific consequence: V5 is a sharper result than the five-candidate panel because it includes broader outside-Mitte type coverage and a stronger signal/intersection benefit, yet the city-scale sign still reverses. The next execution step is not to claim failure or success of eco-driving. It is to quantify the preserved-benefit boundary for V5: compute the Stage 2B outside-intensity break-even, compare it with weighted and candidate-mean outside-route evidence, and then decide whether the missing `-1079247911` bridge/narrow-passage candidate or B1/B2 behavior attribution is the more valuable next experiment.

2026-06-12 update: T57 has completed the V5 Stage 2B outside-intensity boundary on CPU1. Output report: `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs/PANEL_STAGE2B_OUTSIDE_INTENSITY_BOUNDARY_REPORT.md`.

Result: V5 cannot be rescued by the currently observed outside-route evidence. The B3 city rebound is `+0.158806%`, and the break-even outside-route CO2/km benefit is `0.163555%`. However, the V5 weighted outside-route evidence is adverse: `-3.331814%` benefit, meaning outside-route CO2/km increases relative to the human baseline. The candidate-mean outside evidence is also adverse at `-0.322158%`. Crediting the observed weighted outside evidence worsens the accounting city delta to `+3.393871%`; using candidate-mean evidence gives `+0.471609%`. Both are `benefit_reversed`.

Scientific consequence: this turns Stage 2B from a possible preservation path into a falsification of that path for the current V5 strategy/panel scope. The five-candidate panel could become accounting-preserved if outside-route benefit was credited, but V5 shows that broader outside-Mitte coverage can make the outside term adverse. Therefore outside intensity must remain an empirically measured boundary variable, not an assumed eco-driving discount.

Next branch: either add `-1079247911` as a bridge/narrow-passage supplementary candidate and regenerate V6 panel evidence, or run V5 B1/B2 attribution to explain whether the B3 rebound is mostly route choice, departure-time choice or mode-choice. The choice depends on manuscript needs: external-validity coverage favors `-1079247911`; mechanism decomposition favors B1/B2.

2026-06-12 update: T58 has completed the V5 B1/B2/B3 behavior-channel attribution on CPU1. Result files are under `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs/`, including `OPEN_BERLIN_B1_TIME_WINDOWED_FEEDBACK_20IT_REPORT.md`, `OPEN_BERLIN_B2_TIME_WINDOWED_FEEDBACK_20IT_REPORT.md`, and the existing B3 report.

Attribution result:

```text
B1 route-only:
  city proxy delta = -0.143970%
  AMF = +0.209686
  car trips = -132
  car-km = -0.165811%
  direction = benefit_preserved

B2 route + departure-time:
  city proxy delta = -0.013446%
  AMF = +0.019584
  car trips = -96
  car-km = -0.035745%
  direction = benefit_preserved, near break-even

B3 route + departure-time + mode:
  city proxy delta = +0.158806%
  AMF = -0.231294
  car trips = +178
  car-km = +0.146183%
  direction = benefit_reversed
```

Scientific consequence: in the nine-candidate V5 panel, route choice alone is not the sign-changing rebound channel. Route-only adaptation actually reduces city car exposure enough to preserve the benefit. Adding departure-time choice weakens the preserved result and brings it close to zero, but still does not reverse the sign. The sign flips only when the full B3 behavior set, including mode choice, is active. Therefore the V5 rebound should be written as a mode/exposure boundary, not as a generic route-choice rebound. Because each B level has its own paired baseline equilibrium, the ladder should still be presented as a behavioral-channel attribution rather than a single deterministic causal increment. The next most scientific test is a V5 demand/mode-guard or lower-penetration B3 sensitivity: if mode-induced car exposure is bounded, does the panel return to near break-even or preserved? The remaining `-1079247911` bridge/narrow-passage cutout remains useful supplementary external-validity coverage, but it is no longer the blocking step for explaining the V5 B3 reversal.

2026-06-12 update: T59 has completed the first V5 lower-penetration sensitivity on CPU1. Because the original V5 Stage-2 input package only retained the `trip_wide_mild_eco_weaker_p100` time-bin outputs, a p025-specific gate root was assembled from the already completed candidate-level SUMO gates and converted into `05_experiment_runs/phase3_open_berlin_panel_stage2_input_v5_p025/`. The Stage-2 input contains `9` candidates and `2172` correction rows. A small report-generation bug was also fixed so `prepare_open_berlin_panel_stage2_input.py` now writes the actual number of Open Berlin anchor links instead of a hard-coded five-link phrase.

Runtime result: the p025 corrected B3 20it run exits with code `0` on CPU1 and has been pulled back to `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_p025/`. It uses `417` time-bin events plus `9` reset events. The fixed-route SUMO input is weaker than p100 but still route-negative: weighted route CO2 `-0.373775%` and micro-region CO2 `-0.542078%`; the outside-route slice is adverse at `+1.746374%` CO2.

City result: p025 remains `benefit_reversed` and is not an improvement over p100. The B3 city tailpipe proxy increases by `+0.196092%`, AMF proxy is `-0.524624`, car trips increase by `+35`, car-km increases by `+0.182111%`, mean car travel time increases by `+5.705 s`, and moving-excess time increases by `+4.305 s`. By comparison, p100 had a stronger direct SUMO route benefit (`-0.686596%`) and a smaller city rebound (`+0.158806%`), despite adding more car trips.

Scientific consequence: lower penetration is not a monotonic preserved-benefit solution in the V5 panel. It reduces the induced car-trip increment relative to p100, but the weaker microscopic signal and larger car-km/moving-excess rebound still produce a larger city proxy increase. The next most scientific experiment is therefore a V5 demand/mode-guard B3 boundary test rather than further penetration-only tuning. The question becomes: how much mode-induced car exposure must be bounded for this panel to move from `benefit_reversed` toward near break-even or `benefit_preserved`?

2026-06-13 update: T60 has completed the V5 partial mode-choice guard sweep on CPU1. The Open Berlin wrapper now supports `--mode-choice-weight-scale`, which multiplies the `person` subpopulation `SubtourModeChoice` strategy weight after B1/B2/B3 ablation. The time-windowed runner also supports `--run-tag`, so guard runs write distinct output directories and reports. Detaching these long runs from SSH was attempted with `Start-Process`, PowerShell, Task Scheduler and WMI, but CPU1 killed or denied detached child processes; the final three 20-iteration runs were therefore completed through maintained foreground SSH sessions.

Result: partial mode-choice suppression does not rescue V5. All three guard levels remain `benefit_reversed`, and all are worse than unguarded B3:

```text
B2 reference, no mode choice:
  city proxy = -0.013446%
  car trips = -96
  car-km = -0.035745%

modeguard075, mode-choice weight x 0.75:
  city proxy = +0.471270%
  AMF = -0.686386
  car trips = +469
  car-km = +0.430386%

modeguard050, mode-choice weight x 0.50:
  city proxy = +0.857691%
  AMF = -1.249193
  car trips = +1083
  car-km = +0.794559%

modeguard025, mode-choice weight x 0.25:
  city proxy = +1.074541%
  AMF = -1.565026
  car trips = +1838
  car-km = +1.022949%

B3 unguarded, mode-choice weight x 1.00:
  city proxy = +0.158806%
  car trips = +178
  car-km = +0.146183%
```

Scientific consequence: the mode boundary is not a smooth monotonic interpolation between B2 and B3. B2 is near break-even because mode choice is removed as a behavioral degree of freedom; partial mode-choice weights still allow large induced car exposure and can produce worse route/time composition than the unguarded B3 equilibrium. Therefore a "soft" mode-choice-weight guard should not be used as the deployment fix. The next valid boundary step is either an explicit car-demand-neutral B3 run, in which non-car baseline users are prevented from being newly attracted to car, or an accounting/policy boundary that quantifies how much induced car exposure must be removed to recover break-even.

2026-06-13 update: T61 has completed the first explicit car-demand-neutral accounting boundary for the V5 panel. New analyzer: `scripts/real_road_mapping/analyze_v5_car_demand_neutral_boundary.py`. Result package: `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_demand_neutral_boundary/`; report: `V5_CAR_DEMAND_NEUTRAL_BOUNDARY_REPORT.md`.

The analysis reads the full Open Berlin `output_trips.csv.gz` files for the V5 B3 uncorrected baseline and corrected `trip_wide_mild_eco_weaker_p100` run. It matches trips by `person + trip_number`, recomputes the same city tailpipe proxy used by the B3 summaries, and then asks what the corrected city proxy would become if induced non-car-to-car car exposure were removed after the fact.

Key result:

```text
observed V5 B3:
  city proxy delta = +0.158806%
  net car trips = +178
  direction = benefit_reversed

trip-level non-car-to-car neutral:
  induced car trips removed = 3592
  induced car-km removed = 17,206.235 km
  induced proxy removed = 3,341,187 g
  city proxy delta after boundary = -2.142282%
  direction = benefit_preserved
  break-even removal fraction = 0.069013

person-level baseline-zero-car neutral:
  induced car trips removed = 2721
  induced car-km removed = 14,594.981 km
  induced proxy removed = 2,823,460 g
  city proxy delta after boundary = -1.785721%
  direction = benefit_preserved
  break-even removal fraction = 0.081668
```

Mode-transition detail: the net `+178` car-trip increase hides large bidirectional churn. The corrected run contains `3592` non-car-to-car trip transitions (`1007` ride-to-car, `995` walk-to-car, `862` bike-to-car, `727` pt-to-car, plus one missing-to-car), while many baseline car trips also move out of car (`938` car-to-walk, `926` car-to-ride, `831` car-to-bike, `719` car-to-pt). The city-scale sign is therefore controlled by gross induced exposure, not just net car-trip count.

Scientific consequence: a real car-demand-neutral deployment boundary is strong enough to preserve V5 in accounting terms, and only about `6.9-8.2%` of the induced proxy would need to be removed to break even. This is very different from the failed soft mode-weight sweep. It suggests that the next executable deployment test should not reduce replanning weights; it should enforce a policy-legible condition: baseline non-car users cannot be newly attracted into car, while baseline car users can still reroute, retime or leave car. The next engineering step is to prototype that true car-demand-neutral B3 run or, if runtime enforcement is too invasive, report this as the quantitative demand-management boundary and move to route/cost guard composition.

2026-06-13 update: T62 has completed the first true car-demand-neutral runtime B3 deployment run for the V5 Open Berlin panel. New input generator: `scripts/real_road_mapping/prepare_open_berlin_car_demand_neutral_plans.py`. The time-windowed runner now accepts `--plans-file` and `--baseline-output-dir`, and the shared Java resolver now skips inaccessible Windows paths and prefers the repository-local `tools/jbr` runtime when present. Result package: `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_car_demand_neutral_runtime/`.

Runtime guard construction:

```text
baseline source = V5 B3 uncorrected 20it output_plans + output_trips
population persons = 52,263
passenger persons = 48,968
baseline car users = 10,925
guarded baseline-zero-car passenger persons = 40,335
removed car-containing alternative plans = 3,805
guarded persons without any non-car plan = 0
runtime rule = carAvail=never and hasLicense=no for guarded persons
```

The guard is deliberately not a soft replanning-weight reduction. It is a policy-legible runtime condition: passenger persons who did not use car in the baseline cannot be newly attracted into car by the eco-driving deployment, while baseline car users remain free to reroute, retime, keep car, or leave car. The 0it smoke passed first, confirming that Open Berlin can read the guarded population and the time-windowed network-change events.

Key 20it result:

```text
V5 B3 unguarded:
  city proxy delta = +0.158806%
  car trips = +178
  car-km = +0.146183%
  direction = benefit_reversed

V5 B3 car-demand-neutral runtime:
  city proxy delta = -2.532640%
  AMF proxy = +3.688691
  car trips = -3861
  car-km = -2.365035%
  mean car travel time = +63.470 s
  direction = benefit_preserved
```

Scientific consequence: the accounting boundary was not just a post-processing artifact. A runnable MATSim deployment condition that suppresses induced car adoption among baseline non-car users is sufficient, in this V5 panel, to move the city-scale result from reversed to preserved. This does not prove that eco-driving is universally beneficial. It proves the conditional boundary: city-scale preserved benefit requires microscopic benefit plus explicit induced-demand control. The remaining caution is that this runtime guard is strong; the next scientific step should calibrate milder, policy-realistic variants, such as car-access guard only, parking/access pricing proxy, route-cost guard composition, or partial compliance, and then test whether preserved benefit remains near the break-even boundary.

2026-06-13 update: T63 completed the first milder runtime calibration: `carAvail-only / keep-license`. The input generator was rerun with `--keep-license`, so guarded baseline-zero-car passenger persons keep their original `hasLicense` attribute while receiving `carAvail=never` and having car-containing alternative plans removed. Result package: `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_caravail_only_runtime/`.

The first long foreground SSH session hit the local tool timeout while the Java child process continued on CPU1. The MATSim output completed and produced `output_trips.csv.gz`; because the original Python runner was interrupted before writing its summary, the run was post-summarized with `--summarize-only`. During the rerun attempt, a separate robustness issue was found and fixed: `local_inputs_with_offline_vehicle_definitions()` now also rewrites the network XML to use a local `network_v2.dtd`, avoiding remote DTD timeouts when Open Berlin reads the network.

Key result:

```text
carAvail-only / keep-license guarded input:
  population persons = 52,263
  passenger persons = 48,968
  baseline car users = 10,925
  guarded baseline-zero-car passenger persons = 40,335
  removed car-containing alternative plans = 3,805
  forced hasLicense=no = 0

V5 B3 carAvail-only runtime:
  city proxy delta = -2.532640%
  AMF proxy = +3.688691
  car trips = -3861
  car-km = -2.365035%
  direction = benefit_preserved
```

Scientific consequence: the `hasLicense=no` part of T62 was not necessary for this Open Berlin B3 result. The preserved sign is reproduced when only car availability and car-containing plan alternatives are guarded. This is a more realistic boundary interpretation: the relevant policy lever is not "people lose their license"; it is that baseline non-car users are not newly granted or induced into practical car use by the eco-driving deployment. In MATSim terms, `carAvail=never` is enough because SubtourModeChoice considers car availability. In policy terms, this maps better to parking/access management, employer car-use eligibility, household car access, or pricing conditions than to driver-license removal. The next calibration should relax the boundary further through partial compliance or a pricing/cost proxy rather than weakening the guard by changing license state.

2026-06-14 update: T64 has completed the first V5 partial-compliance runtime boundary on CPU1. The guarded-plan generator now supports `--guard-fraction` and `--guard-seed`, using deterministic SHA256 sampling over eligible baseline-zero-car passenger persons. This keeps the policy interpretation of T63, but allows only a controlled fraction of the eligible group to receive the car-availability guard. License status remains unchanged.

Result package: `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_partial_compliance_boundary/`; detailed run packages: `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_partial_guard001_runtime/` and `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_partial_guard010_runtime/`.

Key boundary table:

```text
V5 B3 unguarded:
  actual guard fraction = 0.000000
  city proxy delta = +0.158806%
  AMF proxy = -0.231294
  car trips = +178
  car-km = +0.146183%
  direction = benefit_reversed

V5 B3 partial guard 1%:
  requested guard fraction = 0.010
  actual guard fraction = 0.010239
  guarded persons = 413 / 40,335 eligible baseline-zero-car passenger persons
  removed car-containing plans = 26
  city proxy delta = -1.085171%
  AMF proxy = +1.580509
  car trips = -2057
  car-km = -1.020209%
  direction = benefit_preserved

V5 B3 partial guard 10%:
  requested guard fraction = 0.100
  actual guard fraction = 0.099269
  guarded persons = 4004 / 40,335 eligible baseline-zero-car passenger persons
  removed car-containing plans = 420
  city proxy delta = -1.196231%
  AMF proxy = +1.742264
  car trips = -2468
  car-km = -1.102834%
  direction = benefit_preserved

V5 B3 carAvail-only full guard:
  actual guard fraction = 1.000000
  guarded persons = 40,335
  city proxy delta = -2.532640%
  AMF proxy = +3.688691
  car trips = -3861
  car-km = -2.365035%
  direction = benefit_preserved
```

Provisional T64 interpretation, superseded by T65 controls: the first reading was that the sign change was crossed by the 1% partial-compliance run. This is no longer the correct causal interpretation after the warm-start controls below. T64 should remain in the record as the experiment that triggered the control check, not as a publishable compliance threshold.

2026-06-14 update: T65 has completed the warm-start control check for the V5 partial-compliance boundary. The trigger was scientifically important: the `0.1%` and `0.01%` partial-compliance runs were already strongly `benefit_preserved` even though they guarded only `41` and `6` persons, respectively. A matched 0% control was therefore required.

Control design:

```text
raw warm-start control:
  uses B3 uncorrected baseline output_plans directly as --plans-file
  no guard generator

generated 0% control:
  uses the guard generator with --guard-fraction 0.0
  no guarded persons, no car plans removed
```

Both controls produce the same result:

```text
city proxy delta = -0.907190%
AMF proxy = +1.321287
car trips = -1852
car-km = -0.832694%
direction = benefit_preserved
```

Corrected boundary interpretation:

```text
original cold-start V5 B3 reference:
  +0.158806%, benefit_reversed

matched warm-start 0% control:
  -0.907190%, benefit_preserved

partial guard 0.01%, actual 0.000149, 6 persons:
  -1.173745%, incremental vs warm-start control = -0.266555 pp

partial guard 0.1%, actual 0.001016, 41 persons:
  -1.336925%, incremental vs warm-start control = -0.429735 pp

partial guard 1%, actual 0.010239, 413 persons:
  -1.085171%, incremental vs warm-start control = -0.177981 pp

partial guard 10%, actual 0.099269, 4004 persons:
  -1.196231%, incremental vs warm-start control = -0.289041 pp
```

Scientific consequence: the partial-compliance experiments cannot be compared directly to the original cold-start unguarded V5 result. They must be compared to the matched warm-start 0% control. Under that corrected comparison, small car-availability guards still add reductions, but they do not prove a sign-change threshold because the matched 0% control is already preserved. The main T65 finding is therefore methodological and mechanistic: demand-guard boundary experiments are sensitive to the MATSim initial plans state, and any publishable compliance threshold requires warm-start-matched controls plus multiple guard seeds or MATSim seeds.

Next scientific step: stop claiming a minimum partial-compliance threshold from T64/T65. Either run a proper matched-design seed sweep where every guard seed has its own warm-start 0% control, or move to a policy-cost proxy that can be introduced without changing the corrected-run plans-file baseline.

2026-06-15 update: T66 has completed the first V5 policy-cost proxy MVP on CPU1. This follows directly from T65: instead of editing the population/plans file or scaling mode-choice weights, the Open Berlin wrapper now supports a policy-cost parameter:

```text
--car-mode-constant-offset
```

The wrapper adds this value to the MATSim scoring car mode constant after Open Berlin config preparation. Negative values represent a generalized-cost offset against car use, such as parking fees, access charges, congestion pricing, employer commute management, parking cash-out, or an equivalent mobility-credit package. The offset is in MATSim utility units and should not yet be translated into a literal toll or fee without the scenario's marginal utility of money.

Implementation:

- Java wrapper: `scripts/real_road_mapping/java/OpenBerlinB123Scenario.java`
- Runner: `scripts/real_road_mapping/run_open_berlin_b3_time_windowed_feedback.py`
- Result package: `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_policy_cost_proxy_mvp_v1/`

Key result:

```text
original V5 B3, no policy:
  city proxy delta = +0.158806%
  car trips = +178
  car-km = +0.146183%
  direction = benefit_reversed

car_mode_constant_offset = -0.050:
  city proxy delta = +0.089653%
  car trips = -29
  car-km = +0.074657%
  direction = benefit_reversed

car_mode_constant_offset = -0.075:
  city proxy delta = -0.005690%
  car trips = -66
  car-km = -0.017022%
  direction = benefit_preserved, near break-even

car_mode_constant_offset = -0.100:
  city proxy delta = -0.197232%
  car trips = -574
  car-km = -0.146631%
  direction = benefit_preserved

car_mode_constant_offset = -0.500:
  city proxy delta = -1.199329%
  car trips = -2058
  car-km = -1.111675%
  direction = benefit_preserved
```

Initial break-even estimate: linear interpolation between `-0.050` and `-0.075` places the boundary near `car_mode_constant_offset ~= -0.0735` utility.

Scientific consequence: this is a cleaner deployment-boundary result than the partial `carAvail` sampling. It does not warm-start from edited plans and does not remove the mode-choice degree of freedom. It lets MATSim agents respond to a policy-legible generalized-cost offset. The current V5 panel therefore supports a conditional deployment statement: the same microscopic SUMO benefit that reverses under unrestricted B3 behavior can be brought to near break-even with a modest car generalized-cost offset. This is not evidence that eco-driving alone is sufficient; it quantifies the support needed to preserve its benefit at city scale.

Next scientific step: run a narrow policy-cost boundary sweep around `-0.060`, `-0.065`, `-0.070`, `-0.075`, and `-0.080`, with multiple MATSim seeds if runtime allows. If runtime is constrained, prioritize `-0.065` and `-0.070` because the first MVP bracket suggests the sign change lies close to `-0.0735`.

2026-06-20 update: T67/T68 have now refined the V5 policy-cost deployment boundary on CPU1. The first narrow single-seed sweep showed that the sign change is lighter than the initial MVP interpolation: `-0.0525` was reversed in the original seed, while `-0.05375`, `-0.055`, and `-0.065` were preserved. Because this narrow region was locally non-monotonic, the runner was extended with `--matsim-random-seed`, passed through to MATSim as `--config:global.randomSeed`, and a three-seed panel was run for offsets `-0.0525`, `-0.05375`, `-0.055`, and `-0.060`.

2026-06-30 reinforcement: T69 added the missing midpoint `-0.0575` with MATSim seeds `101`, `202`, and `303` on CPU1. The reinforced point remains seed-unstable: city deltas are `-0.014017%`, `-0.086018%`, and `+0.004599%`, so only `2/3` seeds preserve the city-proxy benefit. The all-tested-seed preserved boundary therefore remains `-0.0600`, while the majority-preserved transition band extends to `-0.0575`.

Result package:

```text
05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_policy_cost_proxy_seed_sweep_v1/
```

Summary files:

```text
policy_cost_proxy_seed_sweep_summary.csv
policy_cost_proxy_seed_sweep_by_offset.csv
POLICY_COST_PROXY_SEED_SWEEP_SUMMARY_REPORT.md
06_figures_and_tables/fig6_real_road_policy_cost_boundary/
```

Key result:

```text
offset -0.0525: 2/3 seeds preserved
offset -0.05375: 2/3 seeds preserved
offset -0.0550: 2/3 seeds preserved
offset -0.0575: 2/3 seeds preserved
offset -0.0600: 3/3 seeds preserved
```

Scientific consequence: the real-road V5 policy-cost boundary is not a hard monotonic single-seed threshold. The interval `-0.0525` to `-0.0575` is a seed-unstable transition band where route, departure-time and mode-choice adaptation can push the same generalized-cost support to either side of zero. In the current three-seed panel, the majority-preserved boundary appears by `-0.0525` to `-0.0575`, while the first all-tested-seed preserved offset is `-0.0600`. This should be framed as a probability/stability deployment boundary, not a direct toll or fee threshold.

Accounting note: the T69 midpoint exposed a runner-reporting pitfall. The V5 correction candidate table contains multiple rows with the same `strategy_key`; the report helper reads the first candidate row, while the Fig. 6 policy-cost boundary must use the weighted-panel aggregate micro denominator from `phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v5` (`route-slice CO2 = -0.686596%`, `micro-region CO2 = -1.324006%`). The MATSim city deltas from T69 are valid; only AMF and direction labels must be recomputed against the weighted-panel aggregate to remain comparable with the earlier seed sweep.

Next scientific step: use the reinforced Fig. 6 real-road deployment-boundary panel in the manuscript package, and stop tuning this single offset unless a reviewer asks for a narrower bracket. The more scientific next experiment is to strengthen external validity through multi-bottleneck and outside-Mitte coverage, then translate the utility offset into concrete parking/access/pricing packages using Open Berlin scoring parameters and literature/policy ranges.

2026-06-30 external-validity reinforcement: T70 completed the remaining outside-Mitte bridge/narrow-passage candidate `-1079247911` on CPU1 as a post-V5 supplementary type-coverage gate. The MATSim-derived engineering cutout produced `82` deduplicated matched routes and `11` selected target-window route instances. The OSM-derived cutout has good geometry parity: nearest OSM/SUMO edge `-1134445169#1` is `1.306 m` from the Open Berlin target geometry, with the opposite direction `1079247911#0` at `1.555 m`. The valid local route window is:

```text
-1145125736 -> -1134445169#1 -> 9896647#5
```

The route gate is clean at the interface level: `11/11` trip requests route through the local target window. The SUMO-only strategy gate also runs cleanly in the operational sense (`exit = 0`, no extra collisions or teleports), but it is not a positive micro-benefit candidate. All tested trip-wide mild-eco cells increase route and micro-region CO2:

```text
weaker_p025:    route +0.348%, micro +0.182%
weaker_p100:    route +1.642%, micro +1.482%
balanced_p025:  route +1.022%, micro +0.861%
balanced_p100:  route +3.326%, micro +3.094%
```

Scientific consequence: this result should not be promoted into the V5 positive Stage-2 input, because the microscopic emissions gate fails before any MATSim reinjection. Its value is external-validity and transferability evidence: the same mild-eco family that is beneficial at the signal/intersection reserve can be adverse on a bridge/narrow-passage window. This strengthens the paper's boundary claim and prevents a cherry-picked positive-panel narrative. If a later V6 weighted panel is built, `-1079247911` should be included as an adverse type-coverage case and the resulting panel micro denominator should be recomputed before any city-level AMF statement.

Result packages:

```text
05_experiment_runs/phase3_open_berlin_outside_mitte_cutout_1079247911_v1/
05_experiment_runs/phase3_open_berlin_outside_mitte_osm_cutout_1079247911_v1/
05_experiment_runs/phase3_open_berlin_outside_mitte_osm_strategy_gate_1079247911_v1/
```

Engineering note: T70 also hardened the SUMO smoke/config writer for server-migrated paths. When the config or target paths are absolute, `run_real_road_sumo_smoke.py` now writes absolute path values into SUMO config/additional XML; relative-path behavior is preserved for the older local packages.

2026-06-30 theory elevation: V18 has been absorbed into a dedicated Nature-style theory package: `07_manuscript_materials/THEORY_ELEVATION_FOR_NATURE.md`. The manuscript should now be framed around a cross-scale benefit-preservation theory rather than a pure simulation workflow. The central inequality is:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

This consolidates the current results into one theoretical object:

- `B_micro`: SUMO fixed-route micro-region or route-slice benefit.
- `B_outside`: measured or bounded outside-route CO2/km benefit.
- `G_policy`: generalized-cost, access, parking or demand-management support.
- `R_queue`: bottleneck queue/discharge penalty from the capacity-smoothness trade-off.
- `R_route`: route-distance and network loading rebound.
- `R_exposure`: induced car exposure, car-km and mode-choice rebound.

The V18 concepts are translated into this paper as follows:

- Linear-extrapolation fallacy: micro CO2 benefit is not sufficient evidence for city CO2 benefit.
- Capacity-smoothness trade-off: smoothing can reduce vehicle intensity while increasing effective discharge headway, `tau(S)`, causing `Delta C_b ~= -Delta tau / tau^2`.
- Three-regime phase theory: low-leverage under-critical domain, metastable seed-sensitive transition domain, and oversaturated bifurcation/rebound domain.
- Resilience leverage: AMF becomes the cross-scale index of how the city transforms a microscopic emissions signal.
- Spatial-temporal decoupling: smooth in link interiors, protect discharge at bottleneck nodes/queue heads, and pair local control with city-scale exposure-neutral deployment.
- Forensic verification: MFD hysteresis, patient-zero bottleneck tracing and spillback/exposure decomposition should be the next physical-evidence layer.

Next scientific step: do not immediately run more policy-cost offsets. First create the manuscript theory/figure package around the preservation inequality and identify the missing physical-evidence figures. Then run targeted forensic analyses:

```text
F1: MFD / production-accumulation hysteresis for preserved vs reversed cases
F2: patient-zero link or corridor tracing for V5 B3 reversal
F3: exposure decomposition into micro intensity, route distance, outside intensity and mode/demand terms
F4: optional V6 weighted panel recomputation including -1079247911 as adverse bridge/narrow-passage evidence
```

This is the most Nature-relevant next direction because it turns the completed experiments into a falsifiable physical theory of cross-scale emissions benefit preservation.

2026-06-30 Fig. 5 physical-forensics package v1: the first manuscript-facing
physical evidence package has been generated from completed real-road runs:

```text
06_figures_and_tables/fig5_physical_forensics/
scripts/real_road_mapping/prepare_fig5_physical_forensics_package.py
```

This package is a summary-level forensic synthesis, not a new simulation. It
consolidates four evidence blocks:

- Candidate-level capacity-smoothness trade-off from the nine-candidate V5
  SUMO weighted panel. For `trip_wide_mild_eco_weaker_p100`, `5/9` candidates
  reduce micro-region CO2, `8/9` preserve or improve peak outflow, and `4/9`
  do both. This directly supports the claim that discharge protection is a
  measured bottleneck-condition, not a property guaranteed by an eco-driving
  label.
- Behavior-channel propagation from V5 B1/B2/B3. The same weighted SUMO input
  has route-slice CO2 `-0.686596%` and micro-region CO2 `-1.324006%`; city
  proxy deltas are B1 `-0.143970%`, B2 `-0.013446%`, and B3 `+0.158806%`.
  This locates the sign reversal at the full behavior/mode-exposure layer.
- Seed-sensitive deployment transition from the policy-cost seed panel. The
  interval from roughly `-0.0525` to `-0.0575` utility is majority-preserved
  but seed-unstable; `-0.0600` is the first all-tested-seed preserved offset.
- Outside-intensity sufficiency. The observed outside-route benefit is
  `-3.331814%`, below the break-even requirement of `+0.163555%`, explaining
  why a negative fixed-route micro signal is still insufficient for city-scale
  preserved benefit.

Manuscript implication: Fig. 5 should now be written as a physical-forensic
mechanism figure around the preservation inequality, not as a generic
"traffic plot." The current v1 figure can support the logical structure, while
the next hardening step should add direct time-series evidence:

```text
F1a: direct MFD / production-accumulation hysteresis for preserved vs reversed cases
F2a: patient-zero link/corridor onset tracing for V5 B3 reversal
F3a: queue/spillback front or lane/edge time-series from SUMO edge/lane/FCD outputs
F4a: accounting bridge from summary decomposition to replacement-style hybrid emissions
```

Do these targeted forensic analyses before launching another broad policy or
strategy sweep. The paper's next marginal gain is stronger causal mechanism
evidence, not more unstructured simulation cells.

2026-06-30 Fig. 5 temporal-forensics package v2: the first direct time-series
hardening layer has been generated from existing V5 SUMO edgeData:

```text
06_figures_and_tables/fig5_temporal_forensics/
scripts/real_road_mapping/prepare_fig5_temporal_forensics_package.py
```

Input scope:

- raw SUMO edgeData root:
  `05_experiment_runs/phase3_open_berlin_multibottleneck_stage2_gate_root_v5`;
- scenarios: `human_baseline` versus `trip_wide_mild_eco_weaker_p100`;
- spatial roles: candidate-level `upstream`, `cluster/core`, and `downstream`
  edges from `summary/hybrid_strategy_cluster_definition.csv`;
- time axis: normalized within each candidate's own SUMO route-slice window.

Key v2 findings:

- The panel production-accumulation/MFD proxy loop area changes from
  `41.709804` in human to `17.641828` under the eco strategy. This is a
  temporal-state diagnostic, not yet a calibrated city MFD claim.
- Weighted queue/spillback proxy has substantial localized spikes:
  upstream peak `+100.824368 s` at minute `34`, cluster/core peak
  `+4.050783 s` at minute `21`, downstream peak `+102.945073 s` at minute
  `27`, and all-micro peak `+172.693477 s` at minute `34`.
- Patient-zero diagnostics detect adverse onsets in `7` candidates. The
  earliest normalized onset is candidate `4615457#0`, upstream edge
  `338573434#1`, at minute `1.0`. This is an edgeData onset threshold, not a
  causal proof by itself.

Manuscript implication: Fig. 5 can now be written in two layers. v1 provides
the cross-sectional mechanism evidence; v2 provides time-resolved edgeData
evidence that local queue/production states change before the MATSim city
feedback stage. The remaining publication hardening is lane/FCD-level
queue-front tracking if reviewers require direct vehicle trajectory proof.

2026-06-30 Fig. 5 lane/FCD-forensics package v3: the first lane-level and
vehicle-trajectory hardening layer has been generated from existing Berlin-
Mitte five-candidate FCD outputs:

```text
06_figures_and_tables/fig5_lane_fcd_forensics/
scripts/real_road_mapping/prepare_fig5_lane_fcd_forensics_package.py
```

Input scope:

- raw SUMO lane/FCD root:
  `05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1`;
- scenarios: `human_baseline` versus `trip_wide_mild_eco_weaker_p100`;
- candidate scope: the five Berlin-Mitte FCD candidates retained in the
  early weighted-panel gate;
- metrics: lane-level queue proxy, role-specific queue-front onset, FCD
  high-VSP share, idle/low-speed share, mean speed, and patient-zero vehicle
  traces around onset/peak lanes.

Key v3 findings:

- `5/5` candidates have complete human/strategy lane and FCD outputs.
- `4/5` candidates cross a lane-level adverse queue-front threshold
  `delta(queue proxy) >= 30 s`.
- `5/5` candidates have a matching FCD vehicle trace on the onset or peak
  lane/time window.
- The largest lane-level strategy-minus-human queue proxy increase is
  `226.99 s`, on candidate `60333313`, downstream lane `82654055#0_2`.
- Weighted cluster FCD diagnostics show high-VSP share `-18.090` percentage
  points, idle/low-speed share `-0.020` percentage points, and mean speed
  `+2.679 m/s`.
- The earliest lane-level queue-front onset appears at `4615457#0`, minute
  `6.0`, downstream lane `341080390_0`, with delta queue proxy `48.87 s`.

Scientific consequence: v3 makes the physical mechanism sharper. The same
strategy can reduce high-VSP exposure and raise mean speed in the cluster
while still producing lane-resolved queue-front burdens in upstream/downstream
roles. This is exactly the non-linear mechanism behind the preservation
inequality: microscopic intensity improvement is not sufficient unless queue,
route and exposure rebounds remain bounded.

Interpretation boundary: v3 is a five-candidate Berlin-Mitte FCD subset, not
yet a nine-candidate V5 full-panel lane/FCD census. The remaining publication-
grade hardening is to regenerate lane/FCD outputs for the nine-candidate V5
panel or the final Open Berlin census panel, then rerun the same queue-front
and patient-zero extractor.

2026-06-30 Fig. 5 V5 full-panel lane/FCD-forensics package v4: the nine-
candidate V5 lane/FCD evidence has now been assembled from the original source
strategy-gate packages, so no SUMO rerun was required:

```text
06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics/
scripts/real_road_mapping/prepare_fig5_v5_full_panel_lane_fcd_forensics_package.py
```

Input scope:

- V5 main strategy: `trip_wide_mild_eco_weaker_p100`;
- scenarios: `human_baseline` versus `trip_wide_mild_eco_weaker_p100`;
- candidate scope: all `9` V5 Open Berlin panel candidates;
- source logic: V5 Stage-2 root retained edgeData/emissions only, but the
  original source strategy-gate packages retained `lane_60s.xml` and `fcd.xml`.

Key v4 findings:

- `9/9` V5 candidates are ready for lane/FCD reuse; rerun needed is `False`.
- `4/9` candidates cross the lane-level adverse queue-front threshold
  `delta(queue proxy) >= 30 s`.
- `9/9` candidates have a matching FCD vehicle trace on the onset or peak
  lane/time window.
- The largest lane-level strategy-minus-human queue proxy increase remains
  `226.99 s`, on `60333313`, downstream lane `82654055#0_2`.
- Weighted cluster FCD diagnostics show high-VSP share `-8.459` percentage
  points, idle/low-speed share `+0.081` percentage points, and mean speed
  `+1.167 m/s`.

Scientific consequence: the physical mechanism is now supported at the same
panel scope as the V5 city-scale B3 reversal. This is stronger than the v3
subset: it shows that the full panel simultaneously contains trajectory-
intensity improvement and lane-resolved queue-front risk. The next marginal
gain is no longer to search for lane/FCD files; it is to build a calibrated
MFD/exposure-decomposition figure that connects these lane/FCD events to
city-level `R_queue`, `R_route` and `R_exposure`.

## 2026-06-30 Pipeline Reset: Citywide Micro-Macro Route

The current execution route is now fixed in:

```text
02_execution_plan/CITYWIDE_MICRO_MACRO_EXECUTION_PIPELINE.md
07_manuscript_materials/THEORY_AND_FIGURE_VALIDITY_AUDIT.md
```

This reset restores the original large plan in a more executable sequence:

```text
Open Berlin citywide bottleneck census
    -> grouped corridor/junction/area bottleneck units
    -> representative and high-coverage SUMO micro-region panels
    -> SUMO human/control fixed-route micro gates
    -> MATSim B1/B2/B3 time-windowed feedback
    -> replacement-style hybrid emissions accounting
    -> preservation-inequality decomposition
```

The project should no longer be read as "we selected a few Berlin-Mitte edges."
Berlin-Mitte is the current reusable SUMO coverage area. Open Berlin is the
citywide behavioral and bottleneck-census parent population. V5 is the current
representative weighted panel, while the next external-validity step is a
grouped high-coverage census panel.

The next scientific priority is therefore not to continue tuning one
policy-cost offset. The seed panel has already established the main claim:

```text
-0.0525 to -0.0575 utility: seed-sensitive transition band
-0.0600 utility: first all-tested-seed preserved offset in the current 3-seed panel
```

Future seed expansion is optional and should be reserved for a precise
policy-threshold claim or reviewer response. The immediate priority is:

1. create a V5 preservation-inequality decomposition package;
2. refine the Open Berlin census from link candidates into grouped
   corridor/junction/area bottleneck units;
3. design the Tier 3 high-coverage panel by weighted bottleneck exposure;
4. add SUMO cutouts only for high-weight groups missing from current coverage;
5. rerun panel-level B3 only if the new high-coverage panel changes the V5
   micro signal materially.

Figure-validity rule: the current Fig. 5 temporal loop is a SUMO edgeData
production-accumulation proxy, not a calibrated full-city MFD. The conceptual
macro diagrams remain valid if labelled as theory-guided classic traffic-flow
diagrams. A true MFD claim requires region-level accumulation and production
computed over a clearly bounded urban reservoir.

2026-06-30 T78 update: the V5 preservation-inequality decomposition package is
complete:

```text
06_figures_and_tables/fig5_preservation_inequality_decomposition/
```

The key waterfall closes the theory loop:

```text
SUMO fixed-route benefit       -0.686596%
B1 route-choice attenuation    +0.542626%
B2 departure-time increment    +0.130524%
B3 mode/full-behavior increment +0.172252%
final B3 city proxy             +0.158806%
```

This should be used as the next manuscript bridge. The next experimental task
is T79: refine the Open Berlin link-level census into grouped
corridor/junction/area bottleneck units and design the high-coverage panel.

2026-06-30 T79 update: the high-coverage Open Berlin bottleneck panel design is
complete:

```text
04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/high_coverage_panel_v1/
```

Key result:

```text
top-500 link candidates -> 266 grouped bottleneck units
current V5/supplement coverage = 14.352%
60% / 70% / 80% coverage requires 67 / 95 / 128 groups
80% target contains 67 new or mixed SUMO cutout groups
```

This confirms that V5 should be written as a representative mechanism panel,
not a full-city deployment coverage panel. The next step is T80: select a
practical Tier-3a high-priority missing-cutout batch from the queue and generate
SUMO smoke gates for that batch.

2026-06-30 T80 update: the Tier-3a high-priority missing-cutout batch has been
selected:

```text
04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/tier3a_missing_cutout_batch_v1/
```

The selected first batch is:

```text
463150094
-4906395#0
192497995#0
4764111
-679256467
```

Together these five groups add `5.778%` normalized exposure weight from the
top-500 grouped Open Berlin bottleneck census. The batch deliberately balances
exposure rank and geographic spacing, rather than choosing multiple adjacent
links from one local cluster.

The first generation attempt for `463150094` exposed an asset-source gate:
direct Overpass QL returned public-endpoint failures (`504`, SSL EOF), and SUMO
`osmGet.py` returned `406`. The modeling tools themselves are ready
(`netconvert` and `duarouter` are available), but repeated public Overpass calls
are not a reliable production source for the high-coverage panel. The next task
is therefore T81: obtain a stable Berlin/Brandenburg OSM source, preferably an
offline PBF or server-side extract, then generate OSM-derived SUMO cutouts and
run geometry QA for the selected Tier-3a batch.

Scientific interpretation: the earlier synthetic, single-bottleneck and V5
experiments still matter. They are the calibration evidence that defines the
preservation inequality, the AMF/rebound mechanism, the admissible strategy
gates and the physical-forensics terms. What changes after T79/T80 is their
scope: they should be written as mechanism and representative-panel evidence,
not as the final all-city coverage result.

2026-06-30 T81 update: the first Tier-3a OSM/PBF asset gate is now complete for
`463150094`. The project downloaded the Geofabrik Berlin PBF
(`berlin-latest.osm.pbf`, MD5 `a046dbc7bc0aea02547e0afb57e904d7`) and added a
local extractor:

```text
scripts/real_road_mapping/extract_osm_bbox_from_pbf.py
```

The PBF extraction for the 1200 m `463150094` bbox selected `1918` highway
ways, `7522` nodes and `3` restriction relations. SUMO `netconvert` then
generated a usable OSM-derived micro-network:

```text
05_experiment_runs/phase3_open_berlin_tier3a_osm_cutout_463150094_v1/sumo_pbf/463150094_geofabrik_pbf.net.xml
```

Geometry QA passes: nearest SUMO edge is `463150094`, `2.605 m` from the Open
Berlin target line. MATSim route slicing also passes: `769` matched routes and
`71` selected target-window route instances. The broad anchor route gate is
diagnostic only (`3/71`), while the local target window
`463143005 -> 463150094 -> 463150093` routes `71/71`. Human-baseline SUMO smoke
passes with `71/71` arrivals, `0` teleports, `0` collisions and direct
`CO2_abs = 10467.973 g`. The next step is T82: run the canonical fixed-route
strategy gate for this same local window.

2026-06-30 T82 update: the canonical fixed-route strategy gate for `463150094`
is complete. This is a clean safety/engineering pass but not a positive CO2
candidate:

```text
all conditions: 71/71 arrived, 0 teleports, 0 collisions
cluster peak outflow: unchanged at 180 veh/h

weaker_p025 route/micro CO2:   +0.074% / -0.076%
weaker_p100 route/micro CO2:   +0.342% / +1.381%
balanced_p025 route/micro CO2: +0.357% / +0.062%
balanced_p100 route/micro CO2: +0.723% / +0.982%
```

Mean time loss and high-VSP share improve, but direct route-slice CO2 rises in
all eco-driving cells. This candidate should be used as heterogeneity/adverse
evidence and as a successful pipeline validation, not as a positive
micro-benefit sample for the weighted panel. The next practical experiment is
T83: repeat the PBF-derived cutout, route-gate and human-smoke workflow for the
second Tier-3a target `-4906395#0`.

2026-06-30 T83/T84 update: the second Tier-3a target `-4906395#0` has passed
both the asset/smoke gate and the canonical strategy gate. The PBF cutout uses
bbox `13.17697105,52.49620783,13.23296052,52.52660225`; extraction selected
`3820` highway ways, `13700` nodes and `17` restriction relations. The SUMO net
has `767` ordinary edges, `1021` lanes and `37` TLS logics. Geometry QA nearest
edge is exactly `-4906395#0` at `3.639 m`.

MATSim route slicing found `267` deduplicated matched routes and `16` selected
target-window routes. The local OSM/SUMO window is:

```text
-172431877#1 -> -4906395#0 -> -4474789#0
```

It routes `16/16` vehicles and the human smoke completes with `0` collisions
and `0` teleports. Baseline congestion is substantial (`31.250 s` waiting and
`45.633 s` time loss), making this a useful arterial bottleneck sample.

The p100 strategy gate is clean:

```text
weaker_p100 route/micro CO2:   -6.533% / -6.668%
balanced_p100 route/micro CO2: -5.798% / -5.862%
```

Both p100 cases preserve peak outflow and reduce waiting/time loss. The p025
cells equip only `1/16` vehicles, so they are underpowered diagnostics rather
than robust low-penetration evidence. Carry `-4906395#0` forward as a positive
Tier-3a panel candidate with a small-sample caveat. Next practical target:
`192497995#0`.

2026-06-30 T85/T86 update: the third Tier-3a target `192497995#0` has passed
the PBF cutout, geometry, route, human-smoke and strategy gates. The extraction
bbox is `13.52098652,52.49431404,13.57720110,52.52453987`; the cutout contains
`1401` ordinary SUMO edges, `1809` lanes and `42` TLS logics. Geometry QA
nearest edge is `192497995#0` at `0.812 m`.

The route slice has `337` deduplicated matched routes and `37` selected
target-window routes. The selected local window is:

```text
439101183 -> 192497995#0 -> 192497995#8
```

It routes `37/37` vehicles. The smoke window starts at `24000 s`, not `60000 s`,
because two selected route instances depart early but reach the target during
the target window. Human smoke is clean (`37/37`, `0` collisions/teleports).

The strategy result is condition-specific:

```text
balanced_p025: clean fixed-route candidate
  route/micro/outside CO2 = -2.074% / -2.231% / -0.396%

weaker_p025 and weaker_p100: partial candidates
  route and micro CO2 decrease, but outside-slice CO2 increases

balanced_p100: adverse
  route/micro/outside CO2 = +1.170% / +0.922% / +3.820%
```

This confirms a non-monotonic benefit boundary: stronger penetration or a
slightly different smoothing profile does not guarantee larger benefit. Next
practical target: `4764111`.

2026-06-30 T87/T88 update: the fourth Tier-3a target `4764111` has passed the
PBF cutout, geometry, route, human-smoke and strategy gates. The extraction bbox
is `13.25248372,52.50963765,13.31477434,52.54336598`; the cutout contains
`1991` ordinary SUMO edges, `2969` lanes and `101` TLS logics. Geometry QA is
direction-sensitive: nearest edge `328440042` is at `0.000 m`, but the
directionally correct target edge `4764111` is present at `4.563 m` and is used
for the local window.

The route slice has `798` deduplicated matched routes and `70` selected
target-window routes. The selected local window is:

```text
460608297 -> 4764111 -> 460614422
```

It routes `70/70` vehicles and the human smoke is clean (`70/70`, `0`
collisions/teleports, `0.000 s` waiting, `7.068 s` time loss, `240 veh/h` peak
outflow). The strategy result is adverse:

```text
weaker_p025:   route/micro CO2 +0.235% / +0.242%
weaker_p100:   route/micro CO2 +0.664% / +0.475%
balanced_p025: route/micro CO2 +0.308% / +0.455%
balanced_p100: route/micro CO2 +1.208% / +0.973%
```

High-VSP share and time loss fall, but direct CO2 rises. This motorway/free-flow
case reinforces that smoother or faster fixed-route traffic is not equivalent
to lower emissions. Next practical target: `-679256467`.

## 2026-08-10 Nature-subjournal master-plan reset

Future experiments and writing are governed by `NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md`,
`NATURE_SUBJOURNAL_EXECUTION_MATRIX.csv`, and tasks `T91+` in `TASKBOARD.csv`.
Earlier sections remain method and evidence history; their old next-step statements are superseded.

### Unified scientific organization

1. Test one preservation condition: whether micro/outside intensity gains and policy support exceed queue, route and exposure rebound.
2. Ground the capacity-smoothness trade-off in discharge headway, start-up loss, saturation flow, queue propagation and direct CO2 rather than VSP or waiting alone.
3. Use under-critical, metastable and oversaturated regime language until preregistered transition or true-MFD hysteresis diagnostics justify phase-transition wording.
4. Keep the five chains fixed: coupling conclusion, effective domain, behavior source, traffic physics and constructive deployment boundary.
5. Label every conclusion by its support level: single bottleneck, representative panel, high-coverage panel or all-major-bottleneck estimate.
6. Use strict D3 actual-demand replacement in absolute mass, with each vehicle-link-time cell counted exactly once.

### Mandatory order

1. `T92-T94`: Results v1, claim-evidence-falsifier register and operational theory.
2. `T95-T97`: close Tier-3a, rebuild the converged/calibrated census and freeze the final high-coverage panel.
3. `T98-T101`: multi-seed SUMO gates, direct discharge estimates, real-road effective domain and transition diagnostics.
4. `T102-T103`: matched coupling comparison and the `2^3` behavior Shapley decomposition.
5. `T104-T106`: formal emissions model, strict D3 inventory and hierarchical uncertainty.
6. `T107-T108`: hysteretic discharge-protected v2 and real policy-support boundaries.
7. `T109-T114`: figures/source data, manuscript, reproducibility package and mock review.

No new large parameter pool or strategy is authorized without a claim-register gap. Online coupling and a second city are conditional enhancements, not blockers of the core chains.

### Immediate action

`T92` is the sole writing priority: turn the scaffold into a verified-evidence-only Results v1 on 311linux. Lightweight `T93-T94` work may proceed in parallel; compute-heavy work resumes from `T95` according to dependencies.
