# 确认性实验操作说明

## 2026-12-04 Current Design

R1: original-controller cross-scale effects. R2: mechanism explanation and independent prediction. R3: one mechanism-guided local correction tested independently against the original and no-control. Equipment/activation/execution, matched F/R/A, paired mass contrasts and applicability are specified below. Historical deployment/policy batches are not first-paper tasks; no new engine is authorized.

## Matched No-Eco-Driving Reference Comparisons

The no-eco-driving reference uses the existing microscopic driving behaviour without the study's local eco-driving instructions. It is a counterfactual comparator, not a separate human-subject experiment or a claim of empirically calibrated human behaviour. The same declared physical reference, service resources, source clocks, infrastructure and emission-accounting boundary are used for both local controls and their matched reference.

F fixes paths, departure times and modes while allowing traffic to evolve. R permits route reselection only. A permits the supported route, departure-time and mode adaptations. Each behavioural condition has its own matched no-eco-driving reference; the reference is not synonymous with F. Adapted traffic is evaluated under the corresponding intervention and behavioural condition rather than assumed to retain the reference travel times.

Report total modeled hot emissions over the same declared activity boundary together with travel time, service outcomes, unserved demand and incomplete activity. A reduction in service is not itself an environmental benefit. Implementation tests of shared traffic and accounting do not constitute intervention-effect estimates. The computational model is a means to identify these contrasts; unrelated urban services are not additional study objectives.


## 2026-11-10 Congestion And Vehicle Conservation

Congestion-triggered vehicle teleportation is disabled for newly defined physical-reference experiments (`--time-to-teleport -1`). Vehicles remain explicitly represented on the road until native traffic and service dynamics permit movement, or remain unresolved at the declared observation boundary. Actual queueing and hot emissions remain within the modeled time boundary. Timetable release constraints, demand, routes, signal rules, infrastructure and service capacities are retained, and this setting is common to the matched reference and both local controls under F/R/A. Source insertion waiting, on-road waiting and incomplete service are reported separately. Collisions and other unintended vehicle transfers remain implementation anomalies. Earlier trajectories with a different setting retain their original interpretation and are not pooled with the new matched comparisons.


## 2026-12-04 Prospective Prediction And Intervention Evaluation

Allocate complete sites or interacting corridor groups before opening evaluation responses. Previously observed groups remain development; unknown provenance is not independence. Reuse accepted input reservations. Independent group and paired seed counts follow development variability and prespecified precision, not vehicle counts, time steps, available cores or desired significance.

R1 primarily compares the original eco-driving controller e with the matched no-eco-driving reference0 under F/R/A. Any development comparison with correction m is labelled development. R2 predicts the paired adaptive whole-system effect from baseline demand/service/network information and permissible new-site fixed-demand micro responses. Adapted exposure, adaptive emissions and held-out responses are not predictors, calibration data or tuning inputs. Compare with simple scaling and empirical models with the same available information; report absolute mass error, direction/ranking, interval coverage and unresolved near-zero effects.

R3 tests one mechanism-guided local correction m against e and0 in independent matched scenarios. Its mechanism rationale, observable inputs, local actions, safety constraints, information availability and parameters are specified using development evidence before evaluation. Prefer the existing comparable MPC/service-protected implementation if justified and valid; do not require extra controller families or relabel old proxy experiments as new confirmation. A failed predictor does not establish a control benefit; absent a supported actionable mechanism, record why the R3 design is not pursued rather than tune to a favorable result.

The primary adaptive contrasts are I_A=E_A(e)-E_A(m) and N_A=E_A(0)-E_A(m), with positive values denoting lower emissions for m. Report both with paired uncertainty and the corresponding F/R contrasts where prespecified. These distinguish mitigation of an adverse effect from net improvement over no-control. Report total and local hot CO2, travel time, queues, completed/unserved/downstream-not-executed/unresolved activity, residual vehicles and observed control exposure. No environmental-benefit claim follows merely from lower served demand. A correction changes trajectories as well as service; it does not by itself identify a pure capacity-mediated effect.

All three conditions share population, initial plans/preferences, physical initial state, fleet/emission definitions, participation roster, assumed execution model, accounting boundary and evaluation horizon. They use the same available information, except any justified additional sensor/input requirement is explicitly declared and costed. Infrastructure, signal rules/parameters and service supply remain fixed; traffic-responsive signal phases may differ. F/R/A traffic and adaptation are solved separately under each intervention; do not reuse e's adapted traffic for m. Safety validity is separated from adverse scientific results.

Equipment capability, voluntary activation and actual compliance/execution are separate quantities. Fixed participation is a declared experimental scenario, not a claim that a planner controls private drivers. Advice and automatic control have distinct execution assumptions. A small predeclared set of participation/execution cases assesses applicability; do not infer real adoption behaviour or choose cases after outcomes. Actual exposure is an outcome and need not be identical after adaptation.

R2 and R3 may use the same untouched system groups only if predictions, correction rules, comparison identities, endpoints and uncertainty analysis were fixed before any response was opened. Save both predictions and expected intervention consequences first. If evaluation results change the correction or model, keep the old result and use new independent groups. Null/adverse outcomes and no superiority remain publishable findings, not reasons to rerun or exclude.

External traffic/service and emissions validation must match final claims. Reference fleets, finite parking and model-based travel choices remain explicit conditional assumptions. No city-total, actual-Berlin or empirical adoption claim follows from the present hot-road endpoint; a second simulator alone is not empirical validation. This design revision neither opens held-out responses nor fits a model, changes an input or starts a traffic engine.

## 2026-10-13 Signal Information and Policy Invariance

For native actuated signals, keep the signal-control rules, parameters and infrastructure common across treatments; realized phase durations may respond to changed traffic. Fixed policy does not imply identical realized signal sequences. Nominal duration is not guaranteed future SPaT: declare whether the controller uses observed state, a forecast or guaranteed timing, and keep that information assumption consistent across comparisons. Replaying an exogenous signal sequence is a separate mechanism design, not a silent replacement of the native signal process. The current development signal gneJ7 is actuated (first green nominal 33 s, allowed 20-50 s). This does not alter the already completed finite-cohort design.

## 2026-10-13 Finite-Cohort Comparison Completed

The authorized 7.01 m initial front spacing resolved insertion: all nine runs (three conditions, paired seeds 1001/1002/1003) have 1600 vehicles initially present and completed, zero source insertion waiting or end residual, matching signals and no recorded traffic anomalies. Model minGap remains 2 m; the original 7 m failure, source and outputs remain intact. The accepted human seed1001 was reused.

Against each seed-matched human, acceleration limitation increased whole-cohort reference-class hot CO2 by a mean 1.347940% (seed range 1.052667-1.693839%; +44.252169 kg), travel time by 18197.333 vehicle-s, waiting by 14054.667 vehicle-s and stopline t95 by 8.419157 s. Discharge protection reduced these penalties, but remained above human: +0.335500% CO2 (0.262628-0.443532%; +11.011565 kg), +3875.500 travel vehicle-s, +4871.000 waiting vehicle-s and +2.086057 s stopline t95. All three paired signs agree for each treatment. These are descriptive three-seed results, not evidence of a population-wide sign or a pure capacity-mediated effect; protection changes trajectories as well as discharge. Stopline times are cumulative observed passage measures, not saturated capacity estimates.

Core decision: this finite stationary-cohort experiment does not support net hot-CO2 reduction by either acceleration proxy; protecting discharge mitigates its penalties without delivering net reduction relative to human. Close this bounded comparison: no extra seeds, placement changes, source extension, controller tuning or finer spatial analyses to obtain a favorable sign. Its loading definition differs from continuous arrivals, so no causal old/new loading comparison or urban-adaptation conclusion is made.

Evidence: 05_experiment_runs/phase7_public_common_emission_development_20261011/finite_on_network_cohort_controlled_contrast/spacing_7p01m_20261013/analysis/comparison_summary.json and paired_seed_effects.csv. Next return to T105 development-corridor common accounting and T107 implementable controls before T115 F/R/A: use actual original background/arrivals, reconciled geometry and clock, declared physical/sampling scale, and supported fleet/factors. Existing sparse-human bridge and outside predictor do not supply these missing dependencies. Reuse official baseline results; do not launch native fixed/adaptive treatment runs while required inputs remain unresolved. Do not repeat spacing authorization or restart this completed comparison.

## Historical First-Paper Scope

The2026-12-04prospective comparison above replaces the old deployment design. The completed finite-cohort runs remain closed; their original results and former plan are preserved. Historical blocks below do not authorize new work.

## 2026-10-11 Finite-Cohort Initialization Outcome

The first finite-cohort human trial stopped at the initial-state check: 1,328 of 1,600 vehicles were present, 332 per lane. The first uninserted rank (332) matches the first floating-point bumper gap below the 2 m minimum (1.9999999999998863 m). No treatment or full comparison completed. A proposed common front-spacing adjustment from 7.00 to 7.01 m was rejected by automatic action review pending explicit user approval; it was not applied and no retry was launched. Vehicle count, network and model parameters remain unchanged. Preserve all outputs at 05_experiment_runs/phase7_public_common_emission_development_20261011/finite_on_network_cohort_controlled_contrast; next action is recorded in its next_unit_plan.json.


## 2026-10-11 Confirmed Finite On-Network Cohort

The user explicitly confirmed the common 1,600-vehicle stationary on-network cohort. First run new human seed1001; only after complete initial insertion and full dissipation without traffic anomalies, run at most three conditions by three paired seeds. Reuse the existing network and controller at 05_experiment_runs/phase7_public_common_emission_development_20261011/finite_on_network_cohort_controlled_contrast. All conditions require this new human baseline. Preserve the earlier continuous-arrival failure. Formal city endpoints remain unchanged.


## 2026-10-11 Source Feasibility Outcome

The extended-source human trial has complete arrivals but incomplete requested-source coverage. Do not start acceleration-limited/protected treatments under the current loading definition. A proposed finite on-network initial-cohort experiment requires user confirmation of the changed arrival definition; no initial states, demands or scientific endpoints have been silently substituted. Evidence: `05_experiment_runs/phase7_public_common_emission_development_20261011/complete_boundary_human_feasibility`.


## 2026-10-11 当前执行收束

按总方案同日决策，下一单元先补完整源边界受控对照，不提前启动独立预测拟合或全原生需求重放。复用既有human/加速度限制/队首保护设计，先一个human可执行性试验，随后最多三条件各三配对seed；共同新边界、完整车队、实际模拟源排队、相同外生请求/信号及至消散的统一核算。边界变化时不能沿用旧human作为新处理的成对基线。未模拟源等待的怠速附加量仍仅属敏感性，不能升级为实测净效应。

完成标准是全系统质量差与服务变化可以解释，允许无减排、保护无效或方向未定。只修复会改变该比较的输入缺口，暂停重复空间细分与车型混合诊断。下文原实验设计保留；大批次、真实城市、独立预测与部署仍按各自前置条件推进。


### 2026-10-06 Completed 200it terminal event reconciliation

Both final event reconstructions match the road-car observer: started/ended episodes 53,453/53,451 and 53,510/53,508, with two unclosed road-car episodes each. Reconstructed sampled distance differs by less than 2.7e-7 km; total ended activity time agrees exactly. All 158 person stuck events per seed occur at the native 129,600 s (36 h) horizon. Event car/bike/walk counts are 3/3/152 and 3/2/153; one car-labelled event is a known transit-service driver. Ten unclosed transit-service episodes each are distinct from road-car residuals and person stuck events. No active episode was overwritten.

Limits and next action: terminal-horizon abort timing does not identify root causes, and stage legMode is not whole-trip main mode. Retain people, unfinished observed movement and aborts without imputing remaining distance/emissions or adjusting the native horizon for a clean result. Temporal drift remains unresolved. Assess the predefined 500it windows, final counts and physical/sampling bridge before city effects.

Sources: phase7_official_calibrated_weight_restore_20261005/terminal_two_seed_event_audit.json and each 200it terminal_event_audit. Two scope/classification tests passed. Use explicit --activity-scope road_car with the current observer. Historical unfiltered audits remain selectable. After foreground connection loss, seed1001's saved exit0 was retained; seed1002 completed detached without repeating seed1001 or any simulation.


更新：2026-10-05。内部运行材料，与总控方案共同使用。

执行位置：311linux负责总控、权威文件保存、代码开发、分析、图表、文稿及最终完整归档；仿真可按既定任务依赖自动派发GPU1或CPU1，结果直接归集311linux。节点仅保留必要的运行副本和暂存输出。本地仅发送命令、交流和接收最终论文主文及电子补充材料，不回传中间数据、日志、代码或文稿草稿。自动派发仍以实际前项结果符合实验条件为前提，不重复启动。详细约定见总执行方案的“执行位置与最终交付”。

## 0. 科学任务顺序

顺序为**统一可信核算 -> 机制干预 -> 独立预测 -> 部署决策**。三个结果主题为R1跨尺度策略评价、R2收益有效域预测、R3条件部署决策。五条证据链为这三个主题提供比较和解释。

本说明A为核算，B为抽样/校准准备，C-D为微观干预，E-F为城市机制，G为有限开发期边界试验，H为独立预测，I为部署决策。G不启动大规模政策搜索；只有完成H的预测适用范围评价，才在I决定哪里用预测指导、哪里仍需直接仿真。阶段完成按设计执行与证据完整性判断，不要求某种效应方向成立。

## 1. 首批工作及终点

首先使用已经具备网络、路线和控制结果的60333313，验证同一周期的质量核算、需求完整性和两模拟器human桥接。完成之后再恢复Tier-3a第五候选与城市census，避免扩大仍不可比较的百分比结果。

首要终点：同一研究边界、车队和完整评价周期的城市kg CO2差。机制终点：micro total CO2、kg/veh-km、g/vehicle、完成量、真实饱和headway、queue storage、waiting和traffic activity。总质量和单位活动指标同时报告。

## 2. 每个运行必须给出的输入

沿用现有目录与脚本，不另建运行框架。配置表按现有字段扩充：

```text
scenario_id; site_or_panel; strategy; spatial_scope
network_file; route_file; region_definition; begin; end; drain_end
population_sample; flow_capacity_factor; storage_capacity_factor
simulator_seed; assignment_seed; matsim_seed; penetration
fleet_mapping; emission_model; emission_class
behavior_route; behavior_departure; behavior_mode
policy_type; policy_level; iteration_stop; outer_iteration
core_result; evidence_role; site_group; prediction_task; resource_budget
```

一个assignment seed对应一个保存的装备名单；human/control用相同基础车辆和随机数。策略是否控制全部路线必须写入spatial_scope。human没有装备效应但仍保留同一分组供比较。

扩展字段记录在实验设计表，现有runner不支持的字段不直接作为命令行参数传入。evidence_role为development或independent_evaluation；site_group以完整地点/相连走廊为单位。预测文件必须早于对应城市响应模拟/读取，文件内容记录预测、区间、输入来源和模型参数，不额外建立校验指纹。

输出轻量summary至少含质量、暴露、完成量、未插入、残余队列、安全事件、实际装备比、城市活动、outer iteration。CSV/日志仅留在311linux；本地回传必要几行。

## 3. 已有脚本和待开发内容

| 功能 | 可复用入口 | 需要补齐 |
|---|---|---|
| census | scripts/real_road_mapping/prepare_open_berlin_citywide_bottleneck_census.py | 换成收敛events；总体覆盖与排序权重区分 |
| 分组/候选 | prepare_open_berlin_high_coverage_bottleneck_panel.py | 实际veh-km/CO2覆盖，保持全部候选结果 |
| hybrid | run_real_road_hybrid_strategy_gate.py | 全背景需求、装备名单保存、结果不按正负筛选 |
| 文献控制 | literature_eco_controllers.py及run_real_road_literature_eco_controllers.py | 公式和状态动作对照，算法信息可得性验证 |
| 时变回灌 | run_open_berlin_b3_time_windowed_feedback.py | 区分自由流和排队，外循环重算需求和收敛 |
| actual-demand | run_open_berlin_actual_demand_sumo_replacement.py | 从单走廊推广到互斥panel，baseline/control各自需求 |
| 物理提取 | prepare_fig5_temporal_forensics_package.py等 | 直接headway、连通区域MFD和区间单位 |
| 归因 | prepare_v5_preservation_inequality_decomposition.py | 重写共同质量分母；原函数百分比差不能作归因 |

上述入口存在不代表最终方法已实现。2^3行为开关、迭代外循环、全panel排放替换和正式外部因子仍是开发任务。

## 4. 操作顺序

### A. 核算和接口小试

1. 在311linux读取已有network/route/region文件的路径和运行日志，确认当前输入，不搬运到本地。
2. 一个瓶颈，两配对seed，human与mild共4次SUMO。先不改政策。
3. 同车辆统计micro、route-slice outside和whole slice质量，验证whole=micro+outside；包括内部交叉口的分配。
4. 逐步排放率积分使用仿真/输出约定的时间步；与已累计输出对比，识别单位或采样误差。
   SUMO 1.25.0的逐步快照与运动累计有首末步差异：已完成的一秒步长行程需要扣除插入快照并独立补算到达运动步，不能把差异视为减排或用比例归一化强行闭合。独立重算必须与车队、坡度和时间步一致；其他模型/坡度/未完成行程重新确认相应约定。
5. baseline MATSim对应时空cell与human SUMO对照流入/流出、旅行时间、距离和同车队排放，估计bridge误差。

For 60333313's remaining movement, the saved within-leg sequence is continuous and internal to the local traffic activity; no concatenation or partial-endpoint artifact was found. Keep the unmatched episode while physical turn permission remains unresolved. These saved arrivals come from historical B3_20it_uncorrected_baseline and are not official neutral-baseline demand. Generate the formal human/control background from the same stable official terminal events, preserving vehicle categories, physical arrivals and source provenance. Do not close the historical comparison by inserting a movement, deleting the vehicle or substituting a detour.
   对齐前核实拓扑、路段长度、车道和交叉口聚合；同名ID不能替代几何/路径对齐。已测60333313在SUMO仅0.20米，MATSim为162.37米，应形成一对多走廊路径映射。信号容量测量使用实际进口停止线。
   同时核实人口、flow/storage capacity factors与SUMO边界流量的尺度；旧human的两个factor均为0.01。稀疏采样车流在完整SUMO车道上的自由流诊断可验证接口，不能验证采样模型拥堵或真实饱和容量。
   各交通类别的扩展比例由原输入的抽样与服务定义确定；公交运行频次若完整保留，不按人口1%比例再扩展100倍。ride旅客需与实际车辆/占用关联，不因没有独立网络车事件便计零排放，也不凭一个旅客新造一辆车。
   背景重建包括所有相关进口、转向、货运/公交和局部起终点，不只选择完整穿越主走廊的车辆。现已查明gneJ7有4个进口、18个车道转向连接；150米搜索邻域的历史样本包含20个car及8个货运车辆ID，而两车对照仅含2个car ID。先保留完整流动与未匹配项，再按共同空间边界重建，邻域本身不作为排放核心。
6. 有缺失需求或重复计数则修复提取。评价共同模型下成对差的敏感性和区间，不把绝对清单误差直接等同于差值误差；差值方向不可辨时保留方向未定，不继续解释AMF。

最新全方向提取保留29段道路活动并追踪原时段末截断；7个明确分段映射后28条完整局部路径连续，无缺失edge，剩余商业小汽车的直接掉头在SUMO没有连接。候选passenger/truck/delivery类别在已有edge和连接车道上没有权限冲突，尚不代表真实车型赋值。完成剩余转向的依据与共同部分起终边界后才导出仿真需求，不能为通过运行删掉未匹配进口/转向，也不以自动最短路无声改变原路径。区内既有车辆与新的边界到达分开；道路模式仅用于需求分类，不直接指定排放车队或统一扩展100倍。

微区外核算先作粗粒度敏感性诊断，再在统一尺度的开发样本上比较交通状态/停车与轨迹聚合模型。已完成的同模型恒定平均速度近似夸大两个seed的配对减排量约15-16 kg；不是所有宏观排放模型的误差估计，也不作为城市修正系数。正式转移采用匹配车型与状态的实测关系，评估样本外误差和差值方向。

### B. 校准census与第5候选

在独立可得观测上确定baseline交通流、旅行时间和方式比例的误差。继续MATSim至主要活动指标稳定，20it后仍漂移则增加迭代。冻结中性计划的生成方式，排除旧warm-start历史方案改变可选集。

当前实施两个100it、1%中性开发基线（seed 1001/1002），从相同既有0it human输入开始，不加入生态驾驶或新政策，创新关闭及score MSA起始比例均为0.8。按81-90与91-100两个窗口报告score、car share、事件累计car车辆公里及旅行时间的均值、离散度和漂移，同时记录stuck与残余活动。车辆公里使用traffic entry/exit的相对位置和link运动计量，不能以car passenger-km代替。固定迭代次数与两个开发seed不是收敛或真实交通校准结论；若仍漂移或需求损失明显，先处理原因，再进入census。2018年的461个计数路段用于原Open Berlin场景的校准，因此本轮只作开发诊断；独立验证需要另有观测。官方1%/10%参考输出均为500it，终点car份额分别约0.293977/0.277082；它们是不同场景运行，不作为同一配置的采样率因果对照。

已发现项目0it的car/bike/pt/ride方式常数与官方1%末迭代不同。上述两个运行只诊断当前项目参数，不用于宣告官方校准状态恢复。正式城市实验前，先确定并验证完整行为配置、人口/计划来源和采样口径；官方配置复现与现有参数重新校准是不同路线。初始方式份额相同不能代替这项匹配。历史创新消融、政策边界和旧城市proxy均保留为开发证据，正式效应需在匹配基线下重新确认。

读取已经由OpenBerlinScenario处理过的输出配置再执行其原生prepareConfig，会追加另一套策略设置。正式输入必须只采用一次明确的策略准备，检查实际输出中的策略名称、子人群及合计权重，而不只看命令行开关。当前项目参数诊断保留共同配置，重复设置的问题随校准来源重建一并处理，不在配对运行之间单独改变权重。

用户现已选择完整官方终点重建。运行入口为`OfficialCalibratedBaselineScenario`，保留公开013的完整配置及匹配输入，不再次调用原生prepareConfig；只调整文件位置、输出、迭代预算和随机种子/线程。首先seed 4711、0it实际仿真并比较源模块设置；通过后seed 1001/1002各200it，官方0.9创新关闭及score-MSA比例不改，终端两窗口为181-190/191-200。数据准备和协调入口为`prepare_official_calibrated_inputs.py`、`continue_official_baseline_reconstruction.py`；结果直接从GPU1归集311linux。初始检查失败则保留输出，不启动两条长运行。公开输出包含原生退火启动后的策略权重；新入口按同一启动系数恢复载入前表示，原生处理一次后的策略与完整配置必须和发布输出一致。策略总数、评分和退火设置不改，不能以忽略权重变化通过核对。公开终点继续运行不等于原私有011起始计划的500it校准重放；源一致、模型稳定和观测有效性分别评价。完成之后才用新共同状态重建census及行为配对输入。

2026-10-06两条200it实际完成且源配置核对通过。相邻终端窗口181-190/191-200中，两个seed的car份额分别上升0.14328/0.15177个百分点，平均已退出小汽车活动时间下降13.6345/10.4616秒；两seed末窗口car份额差仅0.01901个百分点、平均时间差2.4419秒。共同漂移不能由重复一致消除。车辆公里漂移分别为+0.05783%/+0.12684%，仍可能影响千分量级城市效应辨识；暂不称中性基线稳定。

按原方案“若仍漂移则增加适应预算”，下一批采用公开配置本身的500it预算，seed仍为1001/1002，官方评分、策略、退火、容量及0.9创新关闭/score-MSA比例均不改。两次均从同一公开013人群和全部保存计划开始，不载入200it输出。预算改变原生退火时间轴并使创新/MSA边界从180移至450，因此这是更长原生预算的中性重复，不是原进程续跑300步；不能将预算差解释成生态驾驶或政策效应。新的主要窗口事前指定481-490与491-500，另完整报告451-475与476-500两个25轮非创新窗口，不选择较有利的一组来宣布稳定。二seed与迭代内标准差仍不是充分随机不确定性估计；独立观测、交通类别和桥接尺度继续单独核查。协议与命令记录在phase7_official_calibrated_500it_extension_20261006，未读取新运行响应前完成定义。

用收敛输出运行census，比较0it与收敛top candidates，但最终以全可观测网络为总体。top-500是资源筛选，不称所有瓶颈。原T89可独立完成，但不因其结果好坏修改入选规则。

在读取新候选策略响应前指定开发/独立评价地点；历史已见结果全部归开发。相邻相互作用地点同组。T113在此决定所声称的迁移范围及是否需要不同类型/第二城市；独立seed用于重复，不替代地点迁移。

道路小汽车活动根据车辆身份及服务类别筛选，不仅依赖event networkMode或legMode。现用Open Berlin输出中部分公交/铁路服务使用car标记；正式统计排除transit vehicle定义中的车辆，公共交通运营在自己的类别内保留。终端未退出活动和stuck分别按类别报告。旧100it监听器只有网络模式过滤，其车公里/时长是混合服务诊断，正式小汽车收敛分析采用修正后的分类。

### C. 微观策略与机制

八类human/trip-wide/local/hybrid结构先在两个适用场景、p=1、5配对seed比较。文献算法逐步检查状态输入与期望动作，如红灯到达时间、队列消散时刻、车队通信假设。参数调整单列，不能称精确文献复现。

进入压力试验的sentinel按signal、arterial、merge/受限通道选3种，若没有相应可用网络先完成建模。需求按baseline估计rho0={0.70,0.95,1.10}设置；这些是目标值，结果报告实际arrival/capacity及误差。保持OD/车型/信号，用到达时间或需求率受控变化，压力变化不与容量修改混为一项。

策略3类：mild、文献控制、放行保护；p={0.25,0.5,0.75,1}；5配对seed，baseline按各地点压力复用，共585 SUMO运行上限。aggressive另作少量机制压力对照，非每格增加一条算法。

饱和周期中取剔除起步阶段后的连续停止线通过时刻估计headway；起步损失单列。输出queue-front位置、信号相位和下游阻塞。每车道若无足够饱和周期，应增加观察/加载，不能用最大分钟outflow充当容量。

60333313走廊的真实上游进口由actuated控制器gneJ7控制（直行index 10-13）。未来运行保存真实TLS states/switches；名义phase duration不能替代实际有效绿灯。首批一秒FCD没有对应TLS状态，先报告服务通过量与时间分辨率，不从该数据反推精确饱和容量。

停止线headway采用车辆前端到前端的通过时刻；instant detector的gap是前车尾部到后车前端的清空间隔，不能直接代替headway。按真实信号状态分组并按时间排序，避免输出行序影响计算。当前测量点设在对应内部movement lane入口0.1米处，使用直接movement测量，不依赖未产出记录的内部edge路由过滤。

SUMO 1.25.0的instant detector在运动步`(t-TS,t]`内插值，SaveTLSStates以同一运动步编号t记录状态；检测时刻需与覆盖它的运动步配对，不取上一条TLS记录。已用两车原运行验证每车一次计数、同一行程/累计CO2及转相时间配对；两车不同车道的稀疏通过不构成饱和headway样本。

新增human固定路线测量已有984次通过，最终只有一个初始车队起步后间隔，仍不足以估计饱和服务。扩展上游的受控human加载已完成两seed、各1200辆，取得多阶段车队间隔，但剔除4/6/8辆的均值仍有差异，不能因采用固定起步排除数就宣布稳定headway。比较相同长车队阶段及通过次序，先辨识稳定段，再换算饱和流率。排队识别跟踪绿灯前停止车队，起步计数只使用其已通过车辆；接收阻塞使用停止尾部到入口的距离，而非正常移动车队占用。受控加载是计量/机制开发，不用人为生成的车辆当作已重建的真实背景。

延长红灯积队和绿灯观测后的两组1600辆human试验取得最多28辆的初始停止车队。相同长车队阶段的12/20起步排除均值差最多1.549%，用于确定后部服务观察范围。不得在每个处理组分别挑选有利的稳定段：由human开发数据确定同一通过次序范围，并在新测量中检查其稳定性；处理若延长起步过程或未达到同一稳定条件，则报告该失败和完整序列。起步损失、请求/实际输入、下游接收和绿灯时长仍单列，不以这个受控信号容量替代真实背景校准。

下一批受控机制测量保持相同车长、间距、tau、sigma、减速能力、请求到达、固定车道、透明下游及信号序列：seed为1001/1002/1003；1001/1002既有human重用，1003是新的测量重复，不是独立地点验证。human加速上限1.50 m/s²；acceleration-limited为1.30；保护组仅在当前直行G、车辆前端距停止线不超过90米时恢复1.50，区外仍为1.30。此单参数干预不是完整文献策略。

在读取1003及处理结果前，后部服务窗口指定为初始停止车队第13-28辆，分13-20与21-28两半；每阶段必须有全部16个合格前端间隔且两车属于初始车队、绿灯连续、接收空间可用。逐车道保留初始队列不足、窗口不完整及全部放行序列，不为处理另选窗口。按绿灯阶段汇总，再作seed配对；CO₂使用完整累计质量，请求/实际进入延迟与终点残余同时报告。阶段序列和后部窗口差异用于判断放行是否稳定，不要求CO₂或容量效应有利。

三条件、三seed均已完成，各1600辆且无安全事件或残余。限制组后部headway略降，但起步超额增加且绿灯实际服务降低；局部保护缓解服务损失但未完全恢复human通过量。后续不以headway单指标或完整到达数宣告容量中性。起步超额以首个G运动区间开始为时间原点，至第12辆的时长减12倍共同后部窗口均值；这是有限初始车队的相对指标，正式经典起步损失仍需验证。

实际前12辆通过用时与相对超额同时保留，因为后者含各条件参照headway的变化。相同有效阶段上报告`Delta L12=Delta elapsed_to_12-12*Delta h_late`，不把相对超额降低单独解释为更早放行。当前限制组实际前缀拖延0.585-0.860秒；保护组相对human并非三seed都更早。

两个处理的在网CO₂均下降，入口插入延迟却增加。正式核算先确定这些车辆在现实中是尚未开始的发动机关闭出行，还是已在研究区上游行驶/排队；后者需扩大有效交通边界或重建源队列，不能默认零排放。已有`Delta E_augmented(f)=Delta E_simulated+f*r_idle*Delta H_pending`仅作未模拟源等待的条件敏感性，f不是渗透率或政策参数，不能自动计入城市AMF。实际道路排队已有轨迹排放时不再附加同一等待项。下一批优先处理所有进口/转向、真实上游流入及采样尺度，再用实际信号与接收条件评价这些动作的适用性。

在用于正式压力水平前，先用human加载试验识别容量与观测的限制：保证多周期有足够排队车辆，分别检查开放下游与实际下游条件；记录请求到达、实际进入、未插入车辆和消散尾部。只改变到达过程、不修改司机类型以制造饱和样本。保持同一信号历史的对照识别驾驶服务，原actuated程序另作信号响应对照。没有识别出容量时不以最大分钟outflow设置rho0。

响应式信号可能因eco控制的到达/占用变化改变实际有效绿灯。选定开发场景采用相同需求下的human信号历史重放对照，并与保留原actuated响应的结果比较，量化headway与绿灯利用对容量变化的不同作用。在线控制器仍只使用其部署时可得的信号信息；重放是机制干预，不作为未来信号完美可知的假设。

在相同mild设置下开关队首放行保护，保持车型、到达、信号和随机数配对；同时测headway、有效绿灯、下游阻塞和CO2。headway匹配干预会同时改变轨迹，须报告这种伴随变化，不能假设它只影响容量。通过下游接收空间干预区分自身服务损失与外部阻塞。保留反例与保护无效结果。

### D. 动力学与区域图

在一个信号区域和一个互联瓶颈区域做0.70->0.85->0.95->1.05->1.15再反向加载，每档保持，使用相同OD和控制。先用pilot估计排队消散时间确定保持长度，完整确认期间固定长度。

同一临界参数分别用低/高积存初态，并施加短时arrival pulse测恢复。比较解析容量余量预测、单瓶颈与相邻双瓶颈联合部署。MFD使用连通区域全车活动，单位veh、veh-km/h，并报告密度异质性。

### E. 城市三框架对照

1. MATSim-only：同一城市需求和政策，采用事先声明的常规强度/容量假设；另设oracle微观修正敏感性，以区分MATSim能力与输入信息缺失。
2. 单向：MATSim计划固定，由SUMO估计策略轨迹与排放，城市不适应微观结果。
3. 外循环：从MATSim需求生成SUMO，估计traffic-cost服务变化，返回MATSim，再提取实际需求重跑SUMO。

三者最终用共同排放核算器。费用、可选集、车队、渗透和控制范围相同。政策本身可能改变城市行为时，所有框架都使用同一政策基线。

每外轮记录micro流入/流出、cost、car-km、mode share与总排放变化；先验证两个独立seed的稳定性。迭代结束条件基于预定数值容差及baseline随机噪声，最多轮数到达但未稳定须报告残余变化。

容量与cost不能双算同一队列；一次回灌必须与多轮结果分开。必要时先只校准capacity与自由流时间，用held-out demand检验排队travel time，再考虑额外残差修正。

R1另设human及两个在开发样本确定的策略，不能只用一个human/control对比声称策略排序反转。对策略a、b，分别计算局部质量差、城市固定需求差D_F=E_F(a)-E_F(b)与适应需求差D_A=E_A(a)-E_A(b)。D_F和D_A符号相反且成对区间支持时称行为适应导致排序反转；否则报告保持或未定。局部与城市差只比较方向/排序，不跨分母相减。控制范围、p、同一评价周期和策略集合保持一致。

### F. 行为全因子

route/departure/mode三个开关产生8组合，名字为R0D0M0...R1D1M1。每组合均运行human/control共16条城市轨迹/seed。3压力、5seed上限240条。关闭一个选择维度必须固定对应属性并保持其他输入相同。

所有8组合从同一中性选定计划开始，每人仅有一个计划；保留人员属性、car availability、license、活动地点、初始方式、时间和路径，不删除人或限制某类人可选car。当前原型从0it输入保留52,263个选定计划、删除209,052个未选计划；这是共同实验初始化，不是需求管理。正式输入在中性基线稳定性判断后按相同方法准备，当前100it校准运行不改动。

R控制原方式下的路线重选，D控制主要活动的计划结束时间/持续时间调整，M控制主要出行方式变化。对所有模型中的子人群明确适用范围：当R=0时不能保留货运/商业人群的自适应ReRoute却称全网固定路线；原本不具备D/M策略的子人群不额外引入这些选择。运行前后比较全体备选及选定计划的trip routingMode、主要活动时间约束和道路link序列。实际到达/离开时刻可以因交通变化，不作为计划时间选择的替代指标。

现用SubtourModeChoice随后调用ReRoute，可能重算未换方式的行程。R0M1需要保持原方式行程路径，仅为换方式的行程生成可行路径；生成方法、使用的交通成本及其归属在分析前固定。新方式所需路径是M干预的一部分，不能同时归给独立R贡献。阶段活动与腿级access walk不能当作额外主要方式转换；以trip的routingMode和主要活动锚点匹配。D0检验计划时间约束，不要求新方式阶段活动或实际事件时间逐秒相同。

R0M1的实现采用原生SubtourModeChoice及其可选方式限制，并按“人—主要行程序号—routingMode”固定道路路径。初始方式保存共同输入的道路link序列；首次采用新方式时，由原生路由器按当轮可得交通成本生成可行路径，之后再次采用该方式时复用其道路几何，换回初始方式也恢复初始路径。D1可改变主要活动时间，但不因此额外重选固定道路路径。时刻表/非道路通用路径仍由原生路由器按时间计算，此处R的干预范围是道路路径而不是冻结公交班次。恢复路径后按当前方式的原生TravelTime、车辆与出发时刻重算固定道路预计时间；采用现有access/egress路由器的内部link与终止link时间约定，并沿原生TimeTracker计算后续行程。bike/ride虽采用网络路线，其QSim执行为teleportation，预计时间不能留空或沿用另一条最短路。运行后同时比较初始方式路径与每个trip/mode在全部保存计划中的道路路径变体，R0要求两种禁用变化均为零。

路径缓存由同一控制器的所有方式选择策略共享，不能按策略注册项各自保存首次新方式路径。实际短程测试已发现重复策略注册使新方式获得不同路径；这项失败说明必须检查全部保存计划中的道路变体，而不能仅比较初始方式或移除独立ReRoute。缓存共享不等于共享可变策略执行模块，也不改变方式可选集。

先运行小规模human计划限制检查，再做排放处理对照。若禁止维度仍变化，修复实际策略组合/可选集，不计算Shapley；保留失败输出。历史B1/B2/B3名称与数值保留为探索记录，原B1/B2不是纯行为通道的已确认效应。

当前八种R-D-M组合均通过各3it human实际运行检查。R0D1M0保存85,969个计划，允许person时间调整而道路路径和方式不变；R1D1M0保存87,252个计划，允许时间和路线变化而方式不变。52,263人均保留，货运/商业等非person子人群没有新增时间/方式选择。R0D0M1时间修正版曾出现重复新方式路径，显式共享缓存后实际输出的初始路径改变与trip/mode道路变体均为零。最后R0D1M1仿真及检查退出0，耗时1029.376秒；85,969个保存计划中person的计划时间比较变化15,969处、方式比较变化35,163处，道路路径禁用变化、重复trip/mode变体及全部计划违反数为零。这些变化是计划或行程比较计数，不是人数。此项完成行为限制实现验证，不替代行为收敛或校准配对排放效应；后续先确定完整基线配置与人口/计划来源，再运行human/control及Shapley。

trip routingMode表示计划选择，统计输出中的实际腿级方式、有效道路车活动及完成量另行记录。路线重新计算可能产生PT的步行fallback或改变阶段腿数，这些不是新的方式创新。M0要求选定主要方式固定，但不掩盖路线可行性或交通造成的实际出行变化。

以处理效应v(A)计算Shapley，报告route×mode等交互与完整8组合，不把模型中的贡献比例称为现实城市普适因果份额。

### G. 开发期覆盖与边界定位

S1/S2/S3为同一census优先级形成的嵌套部署集合，选型与正负结果无关；每集合报告实际活动/排放覆盖。p先取0.25/0.5/1，单一主策略，5成对seed，上限90条城市轨迹。在过零附近才补0.1或更细网格，预先固定新增预算。

开发期需要政策响应时，仅跑无政策及两档可实施强度，选择pricing/parking和transit两类。每档同时human/control，保持policy-only。大规模强度搜索与择优部署留到I。探索与确认集合分开，非单调则保留多个有效区间。

比较费用、可达性和旅行时间的Pareto前沿。求最小必要支持必须依赖校准的效用系数，不能把replanning权重当作现实需求管理力度。

policy-only与联合情景还要统计公交加班、方式转移的运营排放；仅有小汽车清单时结论限定为car emissions，不把未建模方式视为零排放。

### H. 独立预测评价

1. T106承接开发响应面、城市机制和B中确定的留出划分，事先指定目标为城市kg差、非近零区效果方向、有效域边界及区间。开发与确认使用不同完整地点；仅换seed不是独立地点验证。
2. 分开transfer-only与micro-informed。前者使用human基线、独立校准行为参数和开发期控制模型；后者允许新地点固定需求SUMO响应，但不能使用其适应后MATSim活动或排放。前者的局部预测目标不能偷用后者已测的局部处理响应。
3. 用相同可用输入比较物理模型、微观效益线性外推、策略/p简单经验模型。城市反弹、实际Delta car-km等响应只能作评价或事后解释，不能作为事前特征。行为响应系数从独立数据或开发样本估计。
4. 在模拟/查看留出城市响应前保存预测表，列出site、任务、预测kg、区间、预计符号、边界区间、输入来源、开发模型和时间。随后只运行预定留出场景与配对种子。
5. 报告误差、区间覆盖、近零未定比例、边界偏差和预测成本，并与简单模型在相同地点成对比较。预算由可用地点数与先导精度决定，不能把车辆或时间点当独立地点。
6. 预测无优势也是有效结论。需要改模型时返回开发集，原留出结果继续报告；新的独立主张使用未见地点/情景。未验证的范围不进入预测指导部署主张。

### I. 等资源部署与政策附加价值

比较uniform与targeted，使用相同车队、主策略及基线装备车辆预算，另记录基线装备veh-km、实际受控veh-km、设施与实施成本。不能按适应后的veh-km反向配平基线。无法同时匹配两种预算时，明确固定维度并报告成本-收益前沿。

targeted由开发模型和human基线信息选点；在未用于部署选择的地点/面板上直接仿真评价。不能读取全部真实处理结果再把最优地点称为预测部署。初始比较采用uniform/targeted×eco/no-eco、相同评价seed，共享完全相同的human基线；主终点为成对城市kg差及服务结果。选点/设施本身改变交通时，为两种布置分别保留human基线。

然后在两种可实施政策中运行human、eco、policy-only、eco+policy四组，报告生态驾驶附加收益及交互，不把总政策收益归给控制器。仅在已经定位的区间补细网格，用事先确定的独立seed数估计边界，不以刚过零停止。

如果H显示某域预测不足，I在该域用直接仿真评价有限部署方案，并限定结论；不声称已有可迁移部署规律。严格相变、策略排序反转或targeted优越性均不是试验完成的必要条件。

## 5. Linux命令模板

以下路径变量由311linux现有manifest填写。只展示已核实存在的命令参数；最终完整外循环和Shapley没有现成一键命令。

```bash
cd /home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions
python scripts/real_road_mapping/prepare_open_berlin_citywide_bottleneck_census.py \
  --open-berlin-run "$CONVERGED_RUN" --sample-rate "$SAMPLE_RATE" \
  --output-dir "$CENSUS_OUT"

python scripts/real_road_mapping/run_real_road_hybrid_strategy_gate.py \
  --sumo-binary "$SUMO_BINARY" --sumo-tools "$SUMO_TOOLS" \
  --net-file "$NET" --base-route "$BASE_ROUTE" --route-slice "$SLICE" \
  --cluster-definition "$REGION" --output-dir "$OUT" \
  --strategies "$STRATEGIES" --penetration-rates 0.25,0.5,1.0 \
  --seed 1001 --assignment-key "$ASSIGNMENT_KEY" \
  --begin "$BEGIN" --end "$DRAIN_END"
```

采用脚本支持的strategy key；首次只跑一个配置确认当前Linux依赖，随后节点批处理。此处模板不能替代算法修改和实际需求生成。

## 6. 结果结构与数据量

每个情景汇总保留：绝对排放、baseline差、activity、intensity、完成数、真实p、queue/headway/capacity、交通及政策参数、行为组合、seeds、适用空间时间。保留按地点和车队层分解的小表。

详细FCD用于sentinel、异常机制和论文实例；确认城市清单所需events、routes及CO2汇总存311linux，不回拉本地。保留足以再生成主图的数据；不为每次运行重复保存相同网络和依赖。

## 7. 统计和停止

事先指定主终点、最小有意义效应、配对设计和最终确认样本量。用探索方差规划精度，不在确认试验中反复查看显著性并停止。主效应随机重复是seed，区域外推依据抽样/外样本设计。

负结果按同样格式保留。若策略无法减少排放，继续报告有效域与机制，并将建设性结论限定为可测部署条件；不通过调强政策掩盖控制本身无附加收益。

### 2026-10-06 First completed official 200it count assessment

Seed1002's complete archive and automatic final-iteration count analysis are now available; seed1001's existing collector continues. At 461 reference links / 11,064 hourly car cells, the model records 61,886 sampled road-car passages. The 1% expansion reference is 6,188,600 passages against 8,379,915.57 in the 2018 reference (-26.1496% aggregate difference); MAE is 330.8046 veh/h and weighted absolute percentage error 43.6761%. These are repeated station passages, not citywide unique trips, demand change or a treatment effect. No transit-service passages occur in these cells; 8,583 other-mode passages remain unexpanded and are not identified as trucks.

The input also contains 275 truck stations / 6,600 hourly truck cells, which the current car diagnostic does not validate. The available VMZ builder separates total-minus-freight car volumes and truck volumes; original workbook/build provenance remains to be established. Native countsScaleFactor and flow/storage factors remain 0.01. Source-config preservation is not independent traffic calibration. Sampling variability and day-boundary effects require analysis, not an assumption that the aggregate deficit is harmless.

Next: retain this adverse diagnostic, complete the already-running seed1001 archive/count analysis and native 500it repetitions, then assess category, period and sample/full-background consistency before census or city effects. Do not fit new scale factors, mode constants or policy offsets to this deficit without resolving the reference comparison. Source: phase7_official_calibrated_weight_restore_20261005/official_200it_counts_assessment_seed1002.json and the completed run's analysis/counts. No simulation or completed count evaluation was repeated.

### 2026-10-06 Count comparison update

Both 200it full archives/count diagnostics are complete. Category-specific final-event population expansions show station-passage differences of -26.0422% / -26.1496%; retain these adverse diagnostics. The source-preserved native count table uses multiplication by 0.01, five-iteration averaging and filterModes=false; it is not interchangeable with final-iteration road-car counts expanded by 100. Preserve the native configuration and assess counts with explicit categories, matching time support and consistent units. See ACCOUNTING_INTERFACE_EXECUTION_RECORD.md and official_200it_counts_pair_assessment.json.

Continue only the existing neutral 500it repetitions under the predeclared primary and additional windows. Count/reference categories, sampling/full-background consistency and model-bridge assessment remain prerequisites for census and city treatment-effect work; do not fit policy offsets or mode constants to this discrepancy.

### 2026-10-06 Observation category and model-bridge update

Completed seed1002 terminal classification separates actual car, truck and freight event modes. Freight's declared vehicle-type networkMode=truck does not replace its actual freight event mode. Retain source subpopulation, actual mode, declared type, HBEFA vehicle category and transit-service identity in observation and MATSim-SUMO joins. Source eligibility gives route/departure/mode innovation to ordinary persons, but only route innovation and plan selection to the four commercial/freight groups; behavioral switches must respect this source distinction. Truck-only and truck+freight reference comparisons remain explicit alternatives until commercial sampling and observational taxonomy/period are established; do not select by fit or remove either physical background cohort. Keep the existing 500it protocol and downstream dependencies unchanged. Evidence: ACCOUNTING_INTERFACE_EXECUTION_RECORD.md and terminal_count_category_audit/category_mapping_assessment.json.

#### Emissions-category metadata for the bridge

Actual event network mode, declared vehicle-type network mode and HBEFA vehicle category are distinct fields. In the archived actual vehicle file, mercedes313 declares LIGHT_COMMERCIAL_VEHICLE and vwCaddy declares PASSENGER_CAR, although both execute in car mode. The generic car and freight types do not expose HbefaVehicleCategory in that file. Actual-JAR metadata conversion now rejects generic car/freight/truck; the dashboard analysis does not populate their categories. Require a source-supported fleet mapping and factor coverage before formal CO2. The category-based analysis maps absent IDs to NON_HBEFA_VEHICLE and replaces engine fields by averages, so it must not silently omit motorized activity or overwrite supported detailed types. Keep traffic inputs unchanged while resolving this accounting prerequisite; no CO2 effect is inferred from missing metadata. Evidence: phase7_official_emissions_assignment_trace_20261006/emissions_assignment_assessment.json. This does not affect the neutral traffic runs.

The category-audit source now preserves these type metadata. The exact source used for the completed event scan is retained as source_executed_event_audit.py; the original event summary is unchanged. The additional archived metadata are in terminal_count_category_audit/declared_vehicle_type_metadata.json. No event scan was repeated to extract them.


### Completed native 500it neutral repetitions: common adaptation remains

Both native 500it neutral repetitions completed with exit 0 and unchanged source modules. All predeclared windows are reported: the final 10-round comparison has car-share drift +0.020555 / +0.031136 percentage points and ended road-car activity-time drift -1.616 / -2.965 s; the 25-round comparison retains +0.167814 / +0.114646 percentage points and -12.854 / -10.361 s. Road-car distance drift is -0.004435% / +0.008611% in the narrow comparison and +0.102499% / +0.050347% in the broad comparison (relative to the two-window mean). This is slower terminal adaptation, not confirmed stationarity. Retain both comparisons, completed inputs and residual episodes; continue final events/counts and scale/category/model-bridge assessment without changing native schedules, fitting away count deficits or launching city effects. See phase7_official_calibrated_500it_extension_20261006/official_500it_terminal_assessment.json and terminal_analysis_receipt.json.


The final 500it event reconciliation is now complete: road-car episode counts agree exactly, ended activity time agrees exactly, and sampled distance differs by less than 3.5e-7 km. Retain 3/2 horizon-censored road-car episodes separately from ten unclosed transit-service episodes per seed. Proceed to counts/category/sample/reference and model-bridge assessment without repeating event scans; terminal stationarity remains unconfirmed. Record: phase7_official_calibrated_500it_extension_20261006/terminal_two_seed_event_audit.json.


Final 500it count comparisons are complete: fixed 1% road-car expansions differ from the 2018 car-labelled reference by -25.7940% / -26.3131%, with all 24 across-station hourly aggregates below reference. Retain the discrepancy and native input settings. Next resolve source reference categories, period and commercial/population sampling; do not increase iteration budgets or rescale demand by default. Completed identical-input count results are reused by the existing collectors. Evidence: phase7_official_calibrated_500it_extension_20261006/counts_reference_assessment.json.


Reference construction is now source-supported: the archived VMZ converter and actual JAR use Kfz-minus-Lkw daily volume with typical Monday-to-Thursday hourly coefficients for car-labelled counts. Exact public artifact provenance and sensor thresholds remain pending. Even overinclusive reassignment of all recorded other nontransit modes at a common 1% scale leaves deficits of 15.4538% / 16.1925%; category relabelling within this assumption cannot close the gap. Keep traffic inputs unchanged and resolve source categories, period and sampling before city effects. See count_reference_source_trace/reference_construction_assessment.json under the 500it extension record.

Official 2018 lane/directional-hour archives have been located and their local-hour, missing-observation and quality-branch semantics recorded. The public files were revised/published after the historical workbook; they must not silently replace its DTVW/typical-day reference. Current converter/diagnostic hour indices agree. Next establish station/direction and workbook/build provenance before a matched observation comparison; sensor class thresholds, commercial sampling, terminal stationarity and formal fleet/factor readiness remain unresolved. Seed1001 full collection completed with result reuse; seed1002 collection continues. No repeated analyses or new simulation. Evidence: 05_experiment_runs/phase7_official_calibrated_500it_extension_20261006/count_reference_source_trace/official_detector_metadata/official_metadata_assessment.json.

Both full 500it archives are complete and their collectors reused completed analyses. A 2022 public station-label comparison identifies 210 unique candidates, 59 ambiguous reference locations and 192 locations without a label candidate out of 461. The 2018 hourly archive uses TE short names rather than reference numeric IDs. These labels do not establish physical/historical correspondence. Next examine coordinates, position and lane aggregation for bounded candidates before choosing an observational comparison; no traffic-fit selection, reference replacement or new simulation. Source: 05_experiment_runs/phase7_official_calibrated_500it_extension_20261006/count_reference_source_trace/station_correspondence/station_label_assessment.json.

Physical station diagnostics are complete: 246 empirical numeric-ID candidates are direction-consistent and close to reference link chords, while 20 reference locations have their nearest same-label candidate over 1 km away. The 582 metadata records represent 548 distinct detectors, with repeated IDs/aliases in 11 cross-sections. Spatial proximity and current metadata do not establish 2018 station identity or justify lane/category merging. Next resolve historical ID/lane and workbook/build correspondence before matched observations; retain all existing adaptation/count/emission dependencies. Evidence: 05_experiment_runs/phase7_official_calibrated_500it_extension_20261006/count_reference_source_trace/station_correspondence/physical_correspondence/station_correspondence_interpretation.json.

A predeclared two-date source comparison now supports four lane/cross-section correspondences: 192 station-hours agree exactly for Kfz/Pkw/Lkw. The fifth candidate has 48 selected hours missing despite 571 January records; missingness is temporal, not absent demand. Distinct nearby BUS/HF_R-labelled candidates remain separate. Original reference workbook/build, historical lane/class definitions and annual typical-day correspondence remain pending before matched model observations; no simulation or fitted correction. Evidence: 05_experiment_runs/phase7_official_calibrated_500it_extension_20261006/count_reference_source_trace/station_correspondence/historical_source_consistency_20180108_09/historical_source_consistency.json.

The configured public count input now matches all five archived official/executed reference artifacts exactly in parsed station and measurement contents. Offline conversion did not change traffic observations. Retain the count deficit; next reconcile original workbook construction, observation classes/time support and sampling rather than repeating this input comparison or fitting corrective demand. Evidence: 05_experiment_runs/phase7_official_calibrated_500it_extension_20261006/count_reference_source_trace/official_reference_input_provenance/count_reference_semantic_comparison.json.

The official 2019 representative-day method is contextual evidence, not the unresolved 2018 VMZ definition. Keep dated-source consistency separate from annual-reference validation; obtain source day-mask, missing-hour denominators and class definitions before numerical conversion. See 05_experiment_runs/phase7_official_calibrated_500it_extension_20261006/count_reference_source_trace/official_traffic_count_method/official_method_assessment.json.

Runtime fleet/source bindings are complete, but 36,480 / 36,496 road registry entries lack HBEFA categories. Reuse existing native metadata results; obtain supported generic car/freight assignments using event-linked activity coverage before formal factors/CO2. Preserve bus engine declarations and distinguish non-road transit exclusions from zero operating emissions. Evidence: 05_experiment_runs/phase7_official_emissions_assignment_trace_20261006/runtime_fleet_registry_500it/runtime_fleet_registry_assessment.json.


Event-linked activity coverage is now completed, with previous car totals reproduced. Generic car/freight account for 40.5009% / 40.5068% of unexpanded nontransit motorized km, not the 92.91% registration proportion. Use the mode/type/subpopulation activity table to guide source-supported fleet assignment; do not equate activity coverage with factor coverage, emissions share or citywide expansion. The invalid initial namespace join and corrected execution are retained in the accounting execution record. No completed scan or traffic simulation needs repetition. Evidence: 05_experiment_runs/phase7_official_emissions_assignment_trace_20261006/activity_weighted_coverage_500it/native_namespace_corrected/activity_weighted_coverage_summary.json.


A separate physical-category issue is now established: native light8t denotes a nominal 7.5t goods vehicle but uses LIGHT_COMMERCIAL_VEHICLE, inconsistent with the HBEFA4.1 category definition. It contributes approximately 7.96% of raw nontransit motorized km. Preserve traffic/engine source files and completed activity; applied emission-category correction and formal CO2 remain held for user scientific review of a postprocessing-only mapping with native-category sensitivity. Parsing success is not physical-class validation; mass bin, fleet weights and factor access are not yet established. No dependent city-emission experiment is launched. See 05_experiment_runs/phase7_official_emissions_assignment_trace_20261006/physical_vehicle_category_review/physical_vehicle_category_assessment.json and the accounting execution record.

### Local fleet representation and observation classes

Use the archived same-year local fleet source to develop joint fuel/size/emission-standard composition on a common MATSim/SUMO basis. Keep pooled survey fuel proportions separate from city vehicle-km weights, and physical emission classes separate from event modes and detector categories. Alternative fuels require explicit treatment. No assignment or factor has yet been applied; the pending physical-class decision remains a prerequisite. Source evidence: 05_experiment_runs/phase7_official_emissions_assignment_trace_20261006/berlin_observed_fleet_2018/fleet_source_assessment.json.

### Emission-only category correction for the nominal heavy-goods type

For light8t, use HEAVY_GOODS_VEHICLE in the independent emission-accounting copies and retain the native LIGHT_COMMERCIAL_VEHICLE files as the category sensitivity. Vehicle IDs, type bindings, PCE, dimensions, capacity, native technology/size/concept labels and all traffic results remain unchanged. Both copies pass the native reader and metadata converter. Preserved average labels do not select a calibrated mass bin or fleet factor; complete common fleet/factor coverage before formal CO2. Source: 03_experiment_design/OPEN_BERLIN_EMISSION_CATEGORY_ASSIGNMENTS.json; verification: physical_vehicle_category_review/postprocessing_category_assignment_20261007 within phase7_official_emissions_assignment_trace_20261006.

### 2026-10-07 Fleet/factor source correspondence

Do not load Table 4-6's inherited stop-and-go fractions as current model states or transfer the report's NOx/PM10 fleet conversions into CO2. The completed nine-site extraction and three tests are archived in joint_fleet_source_context under the observed-fleet study. The next resource operation is specified in 02_execution_plan/EMISSION_RESOURCE_ACQUISITION.md. Only after authorized factors and numerical composition are available should actual factor coverage, units and common-model correspondence be evaluated; this does not by itself resolve terminal adaptation, observations or topology. No automatic factor-family substitution or new city treatment experiment is authorized by the source assessment.

### Official planned-turn correspondence and temporal observability

The public input and both 500it endpoints retain one selected-plan occurrence of the unresolved commercial turn. Preserve this route rather than dropping its traffic or inserting a SUMO movement without physical rule correspondence. Count planned network legs separately from executed traffic episodes and whole trips. The targeted analysis is engineering evidence, not turn-permission validation.

The native writePlansInterval=100 does not supply a plan-level history within the predefined terminal windows. Do not use 400-to-500 plan differences as non-innovation-only turnover or revise the existing stability conclusion from the targeted endpoint assessment. Formal emissions and affected-junction background simulations retain all existing prerequisites. Source: phase7_official_calibrated_500it_extension_20261006/planned_turn_correspondence/negative_id_argument_corrected/paired_assessment.json.

### 2026-10-07 Development emission-reference comparison

Existing human/mild trajectories for seeds 1001/1002 were evaluated at fixed one-second speed/acceleration with five SUMO HBEFA3 classes. Original regional ownership and completed-trip boundaries were retained; four tests and 12 original-class replay checks passed. The diesel passenger-car references reverse the whole-route direction found with the gasoline reference. These are development parameterisation comparisons within one model family, not independent confirmation, Berlin fleet weighting or five separate emission models. No formal accounting definition changed. Detailed outputs: phase7_fixed_trajectory_profile_sensitivity_20261007.

### 2026-10-07 Fixed-trajectory response partition

The development reference-profile comparison is now additively partitioned at v<=0.1 m/s for stopped/creeping and, above that speed, a>0.1, a<-0.1, or within +/-0.1 m/s2. Existing factors and trajectories were reused; all 60 mass sums pass the prespecified 1e-6 kg arithmetic tolerance and four focused tests pass. Contributions combine state duration and within-state kinematics; they are not independently manipulated causal effects. Whole-route idle/creeping time falls despite diesel-reference net increases. Preserve this result and the joint fleet/factor requirements before any formal city-scale benefit inference.

### 2026-10-07 Alternative model development proposal

See PUBLIC_COMMON_EMISSION_MODEL_PROPOSAL.md for the proposed public common-kernel comparison. This is not an adopted replacement for native emissions. The user authorized limited development on 2026-10-07; distinguish hot-exhaust reference-class diagnostics from the formal city endpoint and retain licensed-resource acquisition in parallel.

Outside-region state durations must conserve matched distance and occupied time. Do not substitute zero acceleration, attach a fixed outside credit or infer a joint fleet from marginal shares. Independent evaluation separates complete sites/regimes and tests paired CO2 differences as well as baseline masses. Existing terminal drift and affected-junction physical/background prerequisites remain unchanged.

### Initial Aggregate-State Prototype and Next Comparison

The first human-only same-site cross-seed diagnostic is complete under phase7_public_common_emission_development_20261007. Report its support coverage and normalized cellwise absolute error alongside total-mass bias; do not label it independent evaluation. Moment conservation uses recorded SUMO speed-integral distance, not matched MATSim link-length activity.

For the next development unit, keep the human1001 estimator fixed. Compare estimated and reference human/mild differences over edge/time cells supported in both scenarios, explicitly handling zero-activity cells and reporting uncovered activity/reference mass separately. Predictions use only aggregate inputs; reference outcome columns are not predictor inputs. Do not tune to the paired sign, infer a fleet mixture or promote a supported subtotal into a city total.

### Frozen-Prior Difference Challenge: Completed Development Evidence

The existing human/mild paired analysis is complete with the human1001 prior unchanged. Union edge/time pairing includes true inactive cells as zero activity, but excludes a pair if either active side is unsupported. No unsupported prediction is imputed. Seed1001/1002 have 8,869/12,177 and 7,281/12,183 supported union cells. Record both scenarios' time/distance coverage, supported reference/predicted differences, and excluded reference differences.

The primary seed1002 diesel EU6 case gives +4.123774 kg reference and -12.411674 kg prediction on the same supported cells. Its excluded reference difference is -1.541630 kg; the full outside reference difference is +2.582144 kg, while the full outside prediction remains unestimated. This distinguishes response-prior error from support selection. Percentages use the corresponding supported reference-human mass; they do not estimate per-km intensity or fleet effects.

All six focused tests and eight mild regional mass checks passed. The initial archive-import failure is retained. Next use saved aggregate/prediction tables for paired residual versus state-redistribution diagnosis without fitting. Associations do not establish causal acceleration effects; any revised model must subsequently undergo separate evaluation. Records: ../05_experiment_runs/phase7_public_common_emission_development_20261007/paired_difference_challenge.

### Completed Residual/State Diagnosis and Observable Specification

The frozen-prior diagnosis separates shared-active, human-only, mild-only and excluded edge/time cells. For shared-active cells with r_c=(E_ref,c-E_est,c)/T_c, use the exact symmetric product decomposition Delta R=Delta T*(r_m+r_h)/2+Delta r*(T_m+T_h)/2. One-sided residuals remain separate, with no invented inactive rate; excluded predictions remain absent. State-duration errors use the same duration/share identity. Units are kg, vehicle-s and state-share percentage points, not per-km outside intensity.

Seven focused tests passed; actual archived prediction correspondence and new residual identities passed. Per-state increase/decrease/unchanged groups are separate associations and must not be added across states as causal CO2 contributions. Correct total duration does not validate state response: seed1002 supported stopped/creeping changes by +486 recorded versus -2,755.790 estimated vehicle-s.

Next specify prediction-time observables and the strategy/regime-conditional state distribution, including within-state kinematics, before fitting. Do not use evaluation SUMO state durations or emission outcomes as outside prediction inputs. Keep the examined pair as development data and preserve separate-site/regime response evaluation, support coverage and existing fleet/hot-cold/traffic/physical requirements. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261007/paired_difference_challenge/residual_state_diagnosis.

### Response-State Input and Evaluation Specification

RESPONSE_STATE_OBSERVABLE_SPECIFICATION.md now defines the next development sequence. Five focused tests and a bounded native output-schema inspection passed. Use completed mapped traversals for independently defined geometry-based distance/duration; derive exact clock-window occupied time by interval overlap. A clock-window distance allocation requires separate evaluation. Entry-cohort aggregates are conditioning records, not instantaneous clock-window mass.

Next implement the bounded input-alignment exercise without fitting, retaining partial/censored movement and unresolved physical correspondence. Keep simulator vehicle type, transit-service status and physical joint emission class distinct. Use nominal/runtime capacity metadata only after unit and scope correspondence; do not double-apply the 0.01 factor or interpret occupancy as physical stopped queues.

Any later conditional-state model uses only post-MATSim deployable inputs and declared strategy/equipment/context. Evaluated SUMO kinematics and emission outcomes are training/evaluation targets, not deployment features. Previously examined pairs remain development data; no independent site/regime split or formal time-window convention is adopted here. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261007/response_state_observable_specification.

### Completed Bounded Traversal/Clock-Overlap Dry Run

Eight focused tests passed. The native1002 prefix contains 2,172 completed and 16 right-censored road-car link records. Preserve partial-link relative positions, exclude known transit IDs, retain irregular boundaries and finish the cutoff timestamp group. Completed geometry and exact clock overlap conserve their respective totals; there is no observed clock-bin distance. Initial 0 m/1 s link residence is an event-boundary observation, not a physical stopped-state target.

Next reconstruct historical SUMO sampled traversal/cohort quantities, distinguish sampling-bounded exits from exact times and compare geometric versus speed-integral distance. Do not claim native paired demand, exact physical conflation or an independent regime from this early-day prefix. The real unresolved turn is not removed and has not been tested here. No formal endpoint or emission model changes. Records: ../05_experiment_runs/phase7_public_common_emission_development_20261007/traversal_clock_overlap_dry_run.

### Completed Sampled SUMO Geometry/Time Reconciliation

Eight extraction tests and one terminal-position test passed on the first 32 fixed-input human seed1001 vehicles. Preserve actual trip endpoints; do not count an arrival twice. Whole-trip interval time equals 23,126 vehicle-s. The +180.470620 m speed-integral discrepancy is localized to final-position handling; its corrected remainder is -0.000072 m.

Intermediate edge entry/exit times remain sample brackets, not exact sub-step times. Retain all 3,037 sampled visits, 269 lane-change visits, ten ambiguous entry cohorts and 92 unsampled prescribed short-edge occurrences. Do not supply nominal same-lane geometry or endpoint-assigned time as exact physical traversal observations. Next establish corridor topology/native demand, internal ownership, short links and separate background vehicle categories/scaling before collecting matched trajectories or fitting. Formal accounting and the adverse paired-response result remain unchanged. Records: ../05_experiment_runs/phase7_public_common_emission_development_20261007/sumo_sampled_traversal_reconciliation.

### Internal-Inclusive Corridor Geometry Preparation

Six tests and the selected-network analysis passed. Reuse the historical projection only for the verified six link records and seven nodes. Retain all 17 lane connections; complete no-lane-change chains, not independent pairwise minima, supply the 95.00 m internal nominal distance.

Candidate crossing associations remain distinct from accepted physical boundary ownership. Locate native boundary coordinates on internal-inclusive paths next; keep short edges and lane alternatives. Fresh native background extraction remains dependent on terminal stability and category/scale assessment. SUMO permissions do not assign physical fleet classes; the unresolved commercial U-turn is not removed. No simulation or formal accounting change. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261007/corridor_internal_geometry_applicability.

### Completed Internal-Inclusive Boundary Projection

Eight projection tests plus two paired-control tests passed. Project each shared native node once per complete lane path; retain nearest-point alternatives and ordered or reversed results without forcing agreement. In this corridor all paths are ordered, gap-free and conserve nominal partition length. Nine path-node boundaries split internal connection geometry.

Use a same-lane external-only control, not the inherited representative-lane result, to distinguish internal geometry from lane choice. Retain geometric residuals (maximum 21.792155 m), nominal/shape-axis differences and remaining link disparities. Next prepare overlay evidence and a shared-boundary proposal. No physical exposure correspondence, formal spatial definition or native-demand replay is adopted. Existing baseline/category/scale, unresolved turn and fleet/model dependencies remain. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261007/corridor_internal_boundary_projection.

## 2026-10-08 Shared Physical Boundary Preparation

Junction membership and longitudinal support are distinct: E is inside its junction, D is outside the same-ID polygon, and A projects to all selected path heads with negative upstream tangent displacement. Six tests and automated figure checks passed. Next extend static geometry around A and resolve D's source correspondence. Do not move native nodes, normalize lengths or turn intermediate nearest projections into exposure partitions. The proposal in CORRIDOR_SHARED_SPATIAL_BOUNDARY_PROPOSAL.md is not adopted. Historical five-edge accounting is unchanged; a future spatial change needs scientific review and consistent reference/intervention re-accounting. No new native demand or policy experiments precede existing baseline/category/scale and turn/fleet/model dependencies.

## 2026-10-08 Entry Support and Source Segmentation

The static prefix resolves A's path-head truncation on all three paths with zero shape gaps; six tests passed. All entry connections are retained, including those outside the frozen no-lane-change paths. Lane permissions do not define emission classes. D's source segmentation differs: native 23851922 has no same-ID SUMO edge, and 60333313 refers to different spatial extents. Do not transfer counts or emissions by identifier alone. Next describe candidate common outer cross-sections, whole/partial-link activity support and the outside complement before human review of any formal region change. No new simulation, native demand or accounting definition is authorized by this static result.

## 2026-10-08 Cross-Section Candidate and Spatial Allocation

The candidate uses one common plane per boundary, not independent lane-fraction cuts. It retains four whole native intervals, partial first/last intervals and all five selected internal crossings. Native overlap fractions are conditional geometric assignments; sub-link residence and emissions are not observed from full-link events. The analytical example conserves whole-link quantities while changing regional time/emissions. Scientific review precedes any formal scope change. After agreement, specify allocation assumptions, development data and a genuinely uninspected evaluation cohort before estimation; retain adverse performance and timing/distance uncertainty. The mainline candidate is not complete lane-changing/side-road support. Historical accounting and all existing simulation prerequisites remain unchanged.


## 2026-10-08 Spatial Allocation Development Evidence

Physical-section/sub-link method development is now authorized; formal adoption is not. The previously inspected 32 human seed1001 vehicles remain development data. Fifty single-observed-lane boundary visits were evaluated; 14 lane-changing visits retain timing bounds without invented geometry. Entry uniform allocation has ten errors outside sampling bounds; exit overlap is inconclusive. Conservation does not validate the split.

Use SPATIAL_ALLOCATION_DEVELOPMENT_PROTOCOL.md for prospective data and interval metrics. Specify the next location-conditioned estimator before examining fresh outputs. New neutral seeds are same-site evaluation, not independent-site/regime transfer. Primary time steps remain unchanged; changing to 0.1 s is a distinct numerical-resolution experiment, not merely denser output. Existing native, population, fleet and model prerequisites remain.

## 2026-10-08 Unfitted Localization Comparators

EXCESS_RESIDENCE_LOCALIZATION_PROTOCOL.md fixes downstream/upstream assignments and the common-support comparison. Vehicle-specific nominal desired speed is min(type maxSpeed, lane limit multiplied by realized speedFactor); it is a reference assumption, not an asserted hard cap. Keep all 35 lower-support restrictions and any future complete conflicts explicit. The distinct 50 m/s human type cap supplies conditional outer bounds only.

The development comparison retained 64 visits, evaluated 50 and passed seven tests. Downstream entry compatibility exceeds uniform compatibility, but this does not establish zero error or an observed delay mechanism. Next freeze exact cold-run inputs and selected-output capture for the already reserved fresh seeds and predetermined 64-input-vehicle cohort. Retain original simulation/output periods as primary, both hypotheses, timing intervals, inapplicable cases and seed separation. No independent response has yet been generated or inspected. Formal native, spatial-population, fleet and emission requirements remain unchanged.

## 2026-10-08 Exact Prospective Preparation

The two reserved seed recipes and 64 input IDs are now archived in spatial_allocation_prospective_preparation. Preserve all 1029 original fixed routes, source human type/device options, 54000-61200 s horizon, 1 s time step/output periods and complete original FCD capture. Extract only the prespecified cohort after completed execution; do not add a selected-device option or reinterpret incomplete/missing visits as exclusions.

The evaluation contract retains uniform/downstream/upstream hypotheses and signed/absolute timing bounds, support restrictions, cap widths and all statuses, separated by seed, boundary and first32/next32 cohort. Do not treat vehicle or timestep variation as seed uncertainty. No scientific adoption threshold was selected. A prospective 64-ID driver and actual worker environment/path/disk proof are required before dispatch. Existing development entry points remain unchanged and retain development labels. No fresh output has been generated or examined, and formal native, population, emission-model and accounting prerequisites remain.

### 2026-10-08 Fresh Same-Site Evaluation Implementation

The separately archived driver evaluates the fixed 64 IDs for each seed and boundary using unchanged spatial functions. Missing/unfinished vehicles and unsupported visits remain in the census; fresh speed factors are required, common-support errors use the same visits, and cap contradictions or internal sampling gaps hold dependent applications. Ten synthetic tests passed; no fresh responses exist. Direct worker deployment must precede the two prepared repeats. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_prospective_driver.

### 2026-10-08 Fresh Responses Still Pending

The two prepared seeds remain unexecuted. Direct deployment/collection code passed six unique synthetic checks, but three operational SSH connections failed before worker initialization. System Python supplies the controller SSH library; the SUMO worker environment/settings are not changed. A compatible authorized worker and stable direct return path remain prerequisites. No outcome-driven method revision or response consumption occurred. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_prospective_execution.

### 2026-10-08 Prespecified Same-Site Responses Evaluated

Both reserved seeds ran with their original prepared central commands after exact actual-input comparisons. The frozen evaluator completed without method revision and retained all selected vehicles and unsupported lane-changing visits. Entry compatibility repeats across both input cohorts, while exit remains less discriminating. This satisfies the bounded fresh same-site comparison only; independent-site, native-demand and emission-model prerequisites remain. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_prospective_central_execution.

### 2026-10-08 Fresh Panels and Residence-Weighted Coverage Completed

The fixed-method fresh response panels are generated without additional simulations, refitting or repeated frozen evaluation. Entry lane-change residence shares are 50.7-60.6% and 48.4-61.4%; all unsupported visits remain explicit. This coverage diagnosis does not release independent-site, native-demand, fleet or emission-model requirements. Next inspect existing multi-lane trajectories before a separate predictor specification. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_fresh_panels_and_coverage.

### 2026-10-08 Retained Lane-Change Residence Diagnosis Completed

All 61 previously retained lane-changing visits have now been inspected descriptively; original prediction results and physical sections remain unchanged. Any multi-lane model developed using these diagnostics must be evaluated on uninspected responses, not retrospectively declared validated on these seeds. No new simulation, formal account, native-demand or independent-site release occurs. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/lane_change_residence_diagnosis.

### 2026-10-08 Conditional Multi-Lane Enclosure Implemented

Nine focused tests and static geometry analysis passed without consuming a new response or changing previous hypotheses. The shared-progress/cap premises still need model support; native physical-cut correspondence and cap inputs are absent. The two inspected repeats remain development evidence for any new multi-lane predictor. Next verify the complete supported SUMO lane-change caller and progress-speed semantics before any development response application; then resolve the native physical-cut/progress mapping and model-compatible speed bound. Any new predictor's independent assessment requires uninspected responses. No new simulation or native accounting application is scheduled. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/multilane_residence_enclosure_development.

### 2026-10-08 SUMO Longitudinal Progress Semantics Resolved

The source assessment supports only the present uncontrolled human, instantaneous-lane-change, equal-nominal-length boundary setting. A new multi-lane comparison must first define source-aligned longitudinal reconstruction and retain possible physical-membership switches within the cut band. Previously inspected seeds remain development responses, not independent confirmation. No response evaluation or new engine occurred. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_shared_progress_semantics.

### 2026-10-08 Retained Interior Longitudinal Reconstruction Completed

The retained-interior implementation passed nine focused tests and its first application to 811 existing sample pairs. These already inspected repeats remain development evidence. Recover adjacent FCD states and explicit boundary timing before a whole-link containment comparison; missing endpoint residence must not be inferred from the tested predictor. No new simulation, old hypothesis revision or independent evaluation occurred. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_longitudinal_reconstruction_development.

### 2026-10-08 Boundary Entry and Exit Timing Completed

Thirteen tests and first timing recovery passed for all 61 retained visits using original FCD prefixes and unchanged identities. All 122 cross-edge displacements match network-connected nominal lengths within six-decimal rounding; no predictor cap filled missing time. These inspected responses remain development data. Next combine complete endpoint residence with retained interiors before conditional-enclosure containment; no independent prediction assessment, original-hypothesis revision or new simulation occurred. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_boundary_entry_exit_timing_development.

### 2026-10-08 Complete Residence Containment Assessed

All 61 already inspected references and their duration supports are contained in the unchanged multi-lane enclosure after 10 tests. Median width is 91.05% of each visit's whole duration; containment does not establish precise prediction. This remains development evidence, with all eight seed/cohort/boundary groups and joint I+O=T retained. No cap fitting, adoption threshold, original-hypothesis revision, new response or independent assessment occurred. Next establish native shared-input correspondence before independent application. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/multilane_complete_residence_containment_development.

### 2026-10-08 Native Shared Physical Inputs Assessed

Native geometry/timing inspection is development evidence only. Eight diagnostic tests passed; no new response was simulated. Retain original planes, source PassingQ/kinematicWaves settings, road-car/service distinctions and sample scale. Native physical cuts and a supported local progress bound remain prerequisites for cross-model application, not grounds to alter the completed 200it/500it comparison. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_shared_physical_input_assessment.

### 2026-10-08 Native Geometry Source Located and First Link Assessed

Provenance identification and the first received-link diagnostic are development evidence. The full archive remains in progress and five target records are pending. Preserve original cuts, source configuration, car/service categories and sample scale. Geometry recovery does not establish native progress speed or independent response accuracy; no confirmatory simulation or completed terminal evaluation was repeated. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_network_geometry_provenance_assessment.

### 2026-10-08 Incremental Native Geometry and Junction Assessment

The incremental source assessment passed three tests without repeating the earlier link evaluation or coordinate tests. Four new shapes bring coverage to five of six selected records. Preserve endpoint gaps and nominal/geometric distinctions; missing 23851917#0 remains pending. The interrupted central archive has one detached recovery, comparing the saved prefix before append. These are development diagnostics, not native residence observations or independent emission evidence. No new simulation or completed terminal evaluation was dispatched. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_geometry_incremental_junction_assessment.

### 2026-10-08 Fixed Sections Diagnosed on Recovered Source Polylines

Eight polyline tests and source geometry/anchor comparisons passed using existing central small tables. The entry and exit source shapes each have one downstream intersection with the unchanged physical section. This is a boundary geometry result, not a native crossing-time observation, speed-cap validation or independent response. The missing interior shape and junction spans remain unresolved. Source recovery is not duplicated; no simulation, terminal evaluation, parser/coordinate test or formal emission definition was repeated or changed. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_source_polyline_section_diagnostic.

### 2026-10-08 Six Selected Source Road Records Completed

The last target row was assessed once; five previous measurements/partitions and both fixed-section results were retained. Source assembly and arc partition passed with analysis exit 0. All six road records are complete, but a 14.249582 m inter-shape gap and native continuous progress remain unresolved. Retain nominal/native-projection/section-projection length distinctions, car/service categories and sampling scale. No completed geometry/terminal test, simulation, event scan or formal emission definition was repeated or changed. Full-source acquisition continues separately. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_six_road_source_geometry_completion.

### 2026-10-08 Native Junction Representation and Progress Observability

Four new source-header/event-scope tests and one archived-evidence assessment passed. All selected-road and terminal analyses remain untouched. Event evidence is limited to the existing 25,000-event prefix; traffic relativePosition and activity x/y are not continuous vehicle progress. The source omits internal edges and the inspected queue APIs provide clocks, not a physical trajectory. Full source-table acquisition is complete. Preserve physical sections, scheduling/geometric lengths, categories and sample scale; independent spatial allocation remains deferred pending a validated explicit motion contract. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_junction_progress_observability_assessment.

### 2026-10-08 Explicit Physical Motion Allocation Contract Validated

Known physical pieces allocate time and geometric distance separately; unresolved pieces retain unknown distance even at zero elapsed time. Ten tests/four analytical cases passed. Native clocks, nominal distance, vehicle classes and sampling scale remain distinct; no formal or independent use. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/explicit_physical_motion_allocation_contract.

### 2026-10-09 Reconstructed SUMO Interior Physical Allocation Completed

The new adapter passed eight focused tests and retained all 61 identities, 811 steps and 67 lane hops. The fixed physical sections and old rounding intervals are unchanged; observed numerical agreement is development consistency, not independent accuracy. The lane-change-selected sample is not a network coverage estimate. Only separately archived entry/exit adaptation may follow; formal emission, independent and deployment experiments still require their outstanding physical-motion and fleet inputs. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_explicit_physical_interior_allocation.

### 2026-10-09 SUMO Endpoint Physical Allocation Completed

Nine endpoint tests and the first-use assembly passed; all complete residence values remain within the unchanged earlier intervals. The two uniquely connected entering lanes differ from first observed lanes and retain explicit zero-time hops. Rounding support is not independent-seed uncertainty. No previous enclosure assessment was repeated. Native motion, fleet accounting, independent evaluation and policy prerequisites remain outstanding; inspect existing traversal summaries before any additional event extraction. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_explicit_physical_endpoint_allocation.

### 2026-10-09 Native Clock Inputs Adapted With Unresolved Physical Motion

The completed inspected prefix supplies event clocks, censoring and nominal XML-length extents only. Eight adapter tests passed; all positive-duration spatial residence remains unresolved. The 21 zero nominal-extent/1 s records do not establish idling; 30 candidate mappings are not accepted. This source clarification does not change formal accounting or authorize independent fitting. Next prepare the source-path, vehicle-cohort and temporal-support contract for native-to-microscopic physical replay; no uniform progress, nominal-distance normalization or dependent formal/independent experiment. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_clock_unresolved_motion_adaptation.

### 2026-10-09 Native-to-Microscopic Replay Input Contract

The development input assembly passed five tests. Native actual link IDs, ordered complete link sequences, censoring and vehicle/person roles are retained; literal identifier overlap cannot establish population correspondence. Native downstream event times remain comparison outcomes rather than imposed microscopic trajectories. No new reconstruction assumption or independent experiment is adopted. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_microscopic_replay_input_contract.

### 2026-10-09 Official Terminal Corridor Clock Inventory

The extraction design preceded the single source scan: already-inspected seed1002 iteration500, all events to 129,600 s, all modes and transit registrations, with partial and censored records retained. Seven new tests passed. The 135 completed link-event sequences are not accepted physical through trajectories or independent simulation seeds. No microscopic vehicle parameters, route replay, uniform native progress or common population expansion were imposed. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/official_final_corridor_clock_inventory.

### 2026-10-09 Observed Native Corridor Path Support

All 1,081 source clocks enter one path block each; internal transitions are counted once rather than from both adjacent records. Five new tests passed. The 266 outside entries/exits and two local origins/destinations remain represented. Native node adjacency and mode membership do not assign a physical junction trajectory, microscopic route, lane-specific turn permission or physical start position. The observed catalogue remains development evidence. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/observed_native_corridor_path_support.

### 2026-10-09 Observed SUMO Movement Support

Seven new tests passed for missing identifiers/turns, complete internal-lane permissions and retained partial/local paths. All 17 movements, 95 categorized rows, 46 patterns and 268 blocks were assessed without filtering. Conditional passenger/delivery/truck/bus permissions do not assign native vehicle type, fuel or emission standard. Identifier and historical projection candidates remain unaccepted; downstream native clocks, physical sections, source gap, sampling scale and independent evaluation are unchanged. Missing microscopic support is retained, not repaired through connector insertion or demand exclusion. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/observed_sumo_movement_support.

### 2026-10-09 Observed Junction Geometry Correspondence

Five new geometry-comparison tests passed. All 18 source road definitions/shapes are available; no event or previous selected-road measurement was repeated. Signed source and microscopic headings identify the two absent movements as approximately 180-degree reversals (three and one observed transitions). The microscopic no-turnarounds setting is contextual source metadata, not proof of a historical build cause or physical road legality. Keep all 268 source blocks, local endpoints, source gaps, vehicle categories, sample scale and independent-data separation. Full paired replay remains paused pending scenario-alignment review; no scientific definition changed. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/observed_junction_geometry_correspondence.

### 2026-10-09 Original Source Turn Support

The complete original XML supports all 17 observed directed pairs, including both direction reversals, with valid endpoint lane references. All 18 native nominal lengths match the source maximum-lane definitions. Preserve all 268 blocks and native categories; the source no-internal-links setting does not supply junction trajectories. No simulation, connector insertion, demand deletion, population expansion or accounting change. Full source-demand replay remains paused pending source-consistent scenario review. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/observed_original_sumo_turn_support.

### 2026-10-09 Original Source Conditional Lane Paths

The four conditional SUMO classes each support all 268 blocks pairwise; only 255 have a no-intra-edge-lane-change sequence. The 13 others remain, including their native categories. Static permissions do not assign native fleet classes or prove physical feasibility. Six tests passed. No simulation, event rescan, independent evaluation, population expansion or accounting change. Full replay remains paused for scenario review. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/original_source_conditional_lane_path_support.

### 2026-10-09 Source-Consistent Development Scene Constructed

The isolated candidate preserves observed movement signatures, permissions and source controls, but is not independent physical or emission evidence. Two lane endpoints differ by 0.01 m; nominal lengths change when internal motion is represented. Retain all three construction outcomes, ten focused tests and no-vehicle loading records. Conditional motion probes must state vehicle parameters without native fleet assignment, preserve fixed sections and all 268 source blocks, and not enforce native downstream clocks. Scene authorization is complete; full replay still requires motion/endpoint/input support. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/source_consistent_scene_geometry.

### 2026-10-09 Conditional Motion Development Completed

Three repositioning paths and both observed reversals were tested under four hypothetical SUMO profiles, deterministic seed17, 0.1 s steps and 2 s lane changes. All 20 trials passed; eight tests passed. No native class/emission assignment or downstream-clock constraint was imposed. Full replay still depends on local endpoints and source-input support. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/conditional_lane_change_turn_motion.

### 2026-10-09 Local Endpoint Semantics Completed

The four source endpoints retain constant link-end markers and downstream-node interaction coordinates. Native node and microscopic lane ends differ by about 1.69 m. Departure-to-entry intervals (1/275 s) are separate from endpoint clocks (1/31 s). Neither is automatically an engine-on idle interval. Eight tests passed; full replay still requires an explicit input definition. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/native_local_endpoint_semantics.

### 2026-10-09 Complete Source Boundary and Time Inputs Specified

Preserve all 268 blocks and native categories. Accepted entries and downstream outcomes are observations, not prescribed microscopic departures/arrivals. Recover context-road clocks without new response simulations; independent evaluation and formal accounting remain unchanged. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/source_replay_boundary_time_input_specification.

### 2026-10-10 Context Road Clocks Recovered

Retain all 629 context episodes, not just the 268 visiting selected roads. All 532 adjacent clocks are complete, with zero event-time gaps; these are not measured microscopic junction times. No new simulation or formal accounting change. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/context_road_clock_inventory.

### 2026-10-10 Context Path Assessment

The eight tests and static context assessment are development evidence only. Preserve all 845 blocks, 133 categorized patterns and eight native categories. Four hypothetical vehicle classes all support 832 complete no-lane-change blocks; 13 require repositioning. Do not convert native accepted entries into requested SUMO departures or observed exits into imposed arrival times. Repair the identified candidate lane-index inconsistency before dependent motion trials.

### 2026-10-10 Targeted Internal-Lane Development Check

The previously unresolved alternative was a static-reader artifact. All 51 alternatives now resolve, without geometry, permission or source-control changes. Four single-vehicle probes using the existing hypothetical profiles traversed the targeted chain without collision or teleport. This does not identify observed lane choices, congested feasibility or fleet emissions. The 13 no-lane-change failures remain; independent evaluation and formal accounting are unchanged.

### 2026-10-10 Conditional New Reversal

Four hypothetical-profile probes passed for 328426193#0 -> -328426193#2. The one source occurrence remains car/golf1.4, not a four-class fleet or independent seed sample. Zero safety events do not establish congested feasibility or emissions. Independent evaluation and formal accounting remain unchanged.

### 2026-10-10 Original-Source Fixed Sections

Four coordinate/progress/input tests passed; eight static lane intersections are resolved. Retain all 28 hypothetical-profile trajectories, including 24 without either boundary road. No retained trajectory covers the exit or both section roads, so joint passage allocation remains untested. Formal accounting and independent evaluation are unchanged.

### 2026-10-10 Conditional Complete Passage

Six focused tests passed before four isolated trials. Each profile has one downstream contact per unchanged section, zero safety events and consistent time/distance partition under specified linear front-point interpolation. Crossing observation brackets remain separate from interpolation times and independent-seed uncertainty. No source clocks, native poses or vehicle-class assignments were imposed.

### 2026-10-10 Source-Step Motion Comparison

Used actual two-decimal FCD rounding and the existing next-step Euler check; source arcs were split before reprojection. Six tests passed; all 4,552 intervals were retained, with 4,148 qualifying and 404 unresolved. Partial temporal support is not independent-seed uncertainty. Do not replace unresolved transitions with specified chords or relax the centreline rounding envelope.

### 2026-10-10 Retained Lateral-Motion Diagnostic

This retrospective development diagnostic used unchanged source geometry, loaded lane widths, recorded 2 s duration and q=0.005 m precision. Both observed onset-bracket endpoints were evaluated; one candidate per profile was compatible. Exact manoeuvre states and reasons were not observed. Five tests passed; independent evaluation and formal accounting are unchanged.

### 2026-10-10 Targeted Truck Lateral Telemetry

Six tests preceded exactly one replay with unchanged inputs/dynamics and output-only telemetry additions. All 1,141 old samples match within combined original/new rounding. One lateral increment differs by 0.11 m, far beyond its 1.05e-6 m bound; retain the failed rule. Completion-state reset does not itself justify a clamped continuous interpolation.

### 2026-10-10 Terminal Lateral Completion Reset

Retrospective source/state diagnostic only: zero new simulations or native event scans. The source threshold 1-NUMERICAL_EPS=0.999 was used unchanged; cumulative six-decimal speed-rounding support did not make any of four completion decisions ambiguous. Six focused tests passed; 1,127 selected endpoints were compatible under the original positional rounding bound. Preserve the failed unconditional rule and distinguish endpoint compatibility from continuous-path identification or independent evaluation.

### 2026-10-10 Telemetry-Supported Partial Allocation

Eight focused tests preceded one retained-data application; no new simulation or native-event scan. The q=0.5e-6 state and pose rounding bounds were unchanged. All 1,118 regular steps qualified; 22 transition/reset steps retained 2.2 s unknown. Conditional inside support is [79.428913,81.628913] s, not independent-seed uncertainty. Preserve all previous outputs and failed rules; continuous native motion and emissions remain unevaluated.

### 2026-10-10 Cross-Edge Conditional Motion

Exactly 14 retained transitions were assessed with version-matched source update order, actual direct/via connections and unchanged six-decimal rounding bounds. Thirteen qualified, all with identical loaded geometry endpoints; maximum nominal residual was 7.29e-14 m. Eight tests passed after repairing only mixed coordinate containers in the new adapter. The failed initial application is archived. No simulation, native scan, tolerance change or historical interval reclassification occurred.

### 2026-10-10 Fixed-Section Partial-Motion Figure

The existing truck supports and all nine unresolved intervals are shown without connectors. No independent sample or confidence interval is added. The next analytic mass-interface study must distinguish explicitly known but spatially unlocated mass from unknown emission rate, conserve supplied mass, and avoid assigning the hypothetical truck a convenient passenger-car emission class. No simulation or formal emission endpoint change is permitted.

### 2026-10-10 Explicit-Rate Partial Spatial Mass

Ten tests cover boundary/stopped motion, rate breakpoints, unlocated mass, missing/null/zero rates, affected regional supports and invalid overlapping/unit inputs. Synthetic application preserves the existing nine unknown intervals. Next inspect timestamp, simulation-step and output-period conventions using existing source/configuration and outputs, not a new response or model fit.

### 2026-10-10 Retained Emission Rate Clocks

Seven tests passed: step scaling, right-labelled consecutive brackets, sparse/missing output, mismatched state and first/absent vehicle records. Ten retained frames support nine conditional intervals; insertion and terminal spatial support remain separate. Next use one output-only passenger probe and compare every original field within the original rounding bounds; preserve failures, no fallback class or dynamics change.

### 2026-10-10 Passenger Rate Telemetry

Seven prelaunch tests and one empty-horizon regression passed. The exact child command accepted the configuration without simulation before one actual trial. Original identity/time/lane and motion fields match their existing precision comparator; safety counts and warnings are zero. Class HBEFA4/PC_petrol_Euro-4 was read from emitted output rather than inferred from vClass; no fallback is allowed. Keep first insertion and final unobserved movement outside the supplied intervals. Preserve the prelaunch reader failure and first incorrect horizon summary; the simulation was not repeated. No independent evaluation or formal definition change.

### 2026-10-10 Explicit HBEFA3 Passenger Reference

Five focused tests and resolved-command checks preceded one simulation. Only emissionClass was added to the separate route input; exact emitted class, original-field agreement and zero safety/warning events passed. Insertion and the final unobserved 0.1 s remain excluded. This is reference-model development, not independent validation.

### 2026-10-10 Passenger Partial Spatial Mass

Seven adapter tests passed. Preserve first application failure (26 nonidentical projected joins, maximum 0.534 micrometre) and its diagnosis. Uniform source-frame path construction retained all 14 cross-edge qualifications/times and unchanged precision bounds. Nine passenger-specific unknown steps remain; iteration/step variability is not independent-seed uncertainty. This is development evidence only.

### 2026-10-10 Passenger Spatial Mass Figure

Four tests cover rate-derived grams, unlocated mass, interval/exclusion labels and source immutability. Renderer checks found no clipped/overlapping text and exact bar-value mapping after explicit in-range ticks; retain the first review. No simulator, factor query or scientific reevaluation was performed.

### 2026-10-10 Residence-Proportionality Diagnostic

Five focused tests include constant-rate agreement, opposite signed differences, unit/unknown preservation, zero unresolved duration and missing-rate rejection. The one aggregate-only application conserves both methods' coupled endpoint totals (residual 5.7e-14 g). Separated outer supports suffice to rule out agreement; support overlap would not prove path feasibility. No source result was recomputed.

### 2026-10-10 Native Joint Class Evidence

Six evidence-synthesis tests passed. Both retained 500it activity category catalogues and the complete context category set were preserved; only vehicle-type headers were parsed, with no event/binding re-evaluation or simulation. Source petrol/diesel words and average engine fields do not supply an emission standard or a joint fleet distribution. Native emission-class assignment and dependent experiments remain paused. Independent evaluation and formal accounting are unchanged. Record: `05_experiment_runs/phase7_public_common_emission_development_20261009/native_joint_emission_class_evidence_review`.
