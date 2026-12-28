# 城市生态驾驶跨尺度排放研究：论文执行方案

## 2026-12-04 首篇研究设计（当前依据）

用户已同意取消首篇的等资源选点优化，将R3改为机制引导的局部控制改进及其适用边界。本节取代旧R3部署、政策联合比较及相应任务要求；下方带日期的运行事实仍按其原始边界保留。此前方案完整保存在99_archive/research_scope_20261204/before/。

### 中心问题与递进关系

局部生态驾驶的节能潜力如何受到瓶颈通行、交通相互作用与出行适应的影响，能否通过机制引导的局部控制改进，提高其系统收益？

- R1效应识别：原生态驾驶策略相对匹配的无生态驾驶对照，在局部、固定计划系统及适应系统中的排放和服务效果分别是什么？允许收益放大、保留、削弱、反转或很小。
- R2机制解释与独立预测：通行服务余量、启动与后段放行、下游接收、替代路径及行为适应，能否解释异质性，并利用事前信息预测完整未见地点或相互作用走廊的效应与不确定性？
- R3机制引导的干预验证：针对开发证据支持且实际可干预的机制，事先确定一种有限局部修正，在独立情景中检验其相对原策略的改善、相对无控制对照的净收益及服务代价。

R1建立事实，R2解释并预测，R3检验认识能否指导有效改变。不是三个平行项目，不把预测准确自动等同于干预有效，也不要求减排、显著性、排序反转或特定期刊结果。

### 比较对象与决策主体

无生态驾驶对照、原策略e、机制修正策略m构成至多三个主要条件。优先复用已实现的同类局部MPC及服务保护候选，不另开控制器竞赛。现有候选尚需实际交通有效性验证；已有加速度限制及放行保护结果仅作机制开发，不能改名为新R3证据。

R1主比较先聚焦无控制与原策略；修正策略可在开发阶段用于机制对照，但R3须有预先确定的解释、规则和独立评价。两策略既有实现不自动等于已经证实机制。R1不以修正策略有效或有利为前提；未完成的修正分支不阻塞已具备条件的原策略R1。

装备能力、主动启用、实际执行分别记录。主比较固定同一参与车辆名单、采用比例与执行模型，不把私人驾驶人的选择当作道路管理者的配置权。R3改变参与车辆上局部控制/建议的生成规则，不改变谁必须参与、哪里新增基础设施或道路容量。驾驶辅助建议与自动执行的适用对象须明确；只研究有限且有依据的参与率/执行程度敏感性，不声称估计了真实采用行为。实际控制暴露可随交通及适应变化，应作为结果报告，不能强行配平。

### 共同物理与核算边界

F固定路径、出发时间和方式；R仅路径重选；A允许模型支持的路径、出发时间和方式适应。每个行为条件都有自己的匹配无控制对照；交通时间仍由仿真产生，各干预条件分别求解其适应后的交通，不挪用原策略的适应结果。

共同人口、初始计划、偏好、初态、车型、排放口径、参与身份、服务资源与评价周期保持可比。政策、信号规则及参数、路网和基础设施固定；感应信号实际相位可随交通响应，不能回放或改定时迁就控制。当前参考车队热道路CO2是条件模型端点，不是实际柏林全生命周期或全城市净碳。入口等待、未服务、后续未执行、未完成活动和未知排放分别保留；不能用减少服务或缺失填零制造减排。

沿用B_s=E_F(0)-E_F(s)，R_s=[E_A(s)-E_F(s)]-[E_A(0)-E_F(0)]，B_s-R_s=E_A(0)-E_A(s)。R3同时报告I_A=E_A(e)-E_A(m)与N_A=E_A(0)-E_A(m)：前者为相对原策略的改善，后者为相对无控制的净收益。均用同边界绝对质量与配对不确定性；分母接近零或符号不确定时不以保留率为主要结果。服务保护也改变轨迹，其总效果不是自动识别的纯容量中介。

### 执行顺序与条件分支

1. 关闭已完成的有限机制对照；保留九次完整运行及两处理均增排的结果，不重跑官方基线或历史开发实验。
2. 解决统一物理参考中会改变比较的输入依赖，建立完整共同核算与无控制基准；单独验证原策略的实现、安全和局部作用范围（T105/T107）。
3. 一条开发走廊先完成无控制/原策略的匹配F/R/A（T115），再按事前代表性进入R1与有限机制哨点（T97/T98/T100/T102/T103）。
4. 用开发结果形成机制假设和R2预测模型；同时确定是否存在一种有依据的可实现修正，明确其可观测输入、动作、信息代价和失败情形。只调整开发定义，不改独立评价结果。
5. 固定R2模型、R3修正规则、比较指标及场景选择后，开展独立R2（T106）与条件R3（T108）。可共用事先规划的独立成对系统面板；若根据R2留出结果修改规则，原面板转为开发，修改后的干预须新独立评价。
6. 联合报告排放、旅行时间、排队、服务完成和未服务结果，并在有限参与/执行情景下检验适用边界。没有稳定解释或可实现修正时如实关闭R3设计分支，以R1/R2及其边界组织论文，不强造有效策略。

原至多27条开发轨迹仅为有条件上限，不增加预算或新增派发授权。无控制/原策略先行，修正分支仅在具体定义与实现条件满足后进入剩余额度；正式重复数按开发方差、事前精度和独立组数决定，不由空闲核心数或效应符号决定。

### 并行与证据使用

输入解决、原策略实现、独立地点来源核对和方法写作可并行。独立轨迹和离线分片通过Scheduleurm按已验证环境及实时资源派发；不用cpu1/cpu2。共享交通、相关走廊及有序适应迭代不按车辆或时间拆成独立实验。服务器端按科学身份、实际退出、完整人腿/车辆/服务记录及共同排放覆盖汇合，失败不补零、重试不当新seed。

已有九地点和所有已见响应只作开发；独立资格不因修改方案而增加。事前微观信息允许用于micro-informed预测，但适应后的排放、暴露与交通活动不能进入预测或修正规则调参。外部验证依最终主张保留，不能借取消部署优化而省略。

首篇五图为研究边界、R1效应、机制、独立R2预测、R3干预及适用边界。取消首篇uniform/局部收益/预测收益选点与预算优化；未来仅在有明确实施主体和成本依据时重新定义。收费、停车或公交供给联合优化、全路径/hybrid协同设计仍属后续研究。此次仅修订设计，不改控制代码、路线、信号、参与参数或任何实验输出，不启动新仿真。

## 2026-10-20 Full Human Progression

2026-11-25: Three offline branches and exact terminal join diagnose158220534->575620718#0 for bb_b22e19a4 leg3. Cause classification:source_adjacent_roads_have_no_native_direct_turn;raw-network agreement=True. The accepted passenger connector retains40549.40m of entered-edge length. Diagnostic constraint comparisons:{"passenger_roads_ignore_lane_turn_permissions": "40549.40", "all_vehicle_classes_native_connections": "40549.40", "passenger_roads_shared_junction_ignore_turn_connections": "45.74"};none is adopted. The source pair occurs in6ride records,including1of the22unbound candidates. All22candidates and the126previously integrated paths remain unchanged;the single backward-position record stays unresolved. Decide the source-reference treatment from this evidence before binding;no traffic or R1-R3 effect is added. Canonical result:05_experiment_runs/phase7_long_connector_cause_20261125/analysis/attempt_1/FINAL_RESULT.json.


## 2026-10-20 Full Reference Source-Zero Progression Terminal

Full-reference initialization accepted=True. Exact actual task join: {"capture": "t12664", "controller": "t12498", "execution": "t12518", "failed_execution": "t12497", "load": "t12814", "stock": "t12496"}. All62415bodies retain source-zero native type/speedFactor/route/stops and signal/RNG;1second held-stock validation has124830body intervals and0unknown emission intervals. Four corrected full-assembly binding cases passed. Fixed-controller eligibility covers16996passenger bodies; actual native control validity remains pending. Original t12497 pre-engine syntax failure is preserved and replaced by the accepted corrected preparation; no scientific seed was added. No source actor or full-human/control/A/T115traffic was executed. Independent qualification remains0. Define the complete human execution horizon, source-outcome termination and resource budget; then separately execute one human feasibility realization using this actual full initial state and corrected assembly. Canonical result: 05_experiment_runs/phase7_full_reference_source_zero_20261020/analysis/attempt_1/FINAL_FULL_INITIALIZATION_RESULT.json.


## 2026-10-20 Terminal Stock And Unserved Joint Retry Terminal

Explicitly authorized retry t11465 is terminal: complete_bounded_execution_with_unserved. Actual task exit0; served/unserved/downstream/unresolved legs {'served': 22, 'unserved': 1, 'downstream_not_executed': 7, 'unresolved': 0}; native-XML matched completed bus stops 2116/2116. Original failures remain separate. Resolved implementation accepted=True; all source demand served=False. This is not full-reference human, control effects, A or T115. Canonical result: 05_experiment_runs/phase7_terminal_stock_and_unserved_resolution_20261019/analysis/attempt_1/FINAL_RETRY_RESULT.json. Separately define full-reference native initialization/common human before controls and T115.

## 2026-10-19 Terminal Stock And Unserved Resolution Prepared

The user approved explicit unserved PT outcomes, not fictitious completion. t11011 actualexit0 passed five new cases plus three fixed-source registration-clock reproductions: source tram91---1079_4 last boards at58320s; the retained chain arrives about58368s, with no omitted source departure. The isolated owner retains the failed leg and downstream not-executed keys without incrementing completion. Independent source-only proposal t11010 actualexit0 covers23075private bodies/82804source vehicle legs and identifies8514stores requiring a proposed quota change. The named private-parking-1001 has52distinct full-source destination bodies, current capacity1; its proposed52 is not yet adopted, and no source/route/signal/clock or original output changed. Capacity model choice remains pending. After approval, integrate exact served/unserved/downstream accounting, validate revised source-zero load and separately dispatch the bounded joint retry. No new traffic engine or scientific seed has run in this unit; full-reference human, controls,A,T115 and independent qualification remain unaccepted. Canonical status: 05_experiment_runs/phase7_terminal_stock_and_unserved_resolution_20261019/execution.json.


## 2026-10-19 Ride Terminal Gate Repair Terminal

Explicitly authorized retry t10371 is terminal: authorized_retry_incomplete_no_automatic_retry. Actual task exit1; source legs 20/30; native-XML matched completed bus stops 2116/2116. Original t8649 failure and the10repair checks remain separate. Complete implementation accepted=False. This is not full-reference human, control effects, A or T115. Canonical result: 05_experiment_runs/phase7_ride_terminal_gate_repair_20261019/analysis/attempt_1/FINAL_RETRY_RESULT.json. Retain the actual named source/service/native dependency. No additional engine or automatic retry in this unit.

## 2026-10-18 Source Defined Bus Inventory Retry Terminal

Explicitly authorized retry t9721 is terminal: authorized_retry_incomplete_no_automatic_retry. Actual task exit1; source legs 14/30; native-XML matched completed bus stops 1321/2116. Original t8649 failure and the10repair checks remain separate. Complete implementation accepted=False. This is not full-reference human, control effects, A or T115. Canonical result: 05_experiment_runs/phase7_source_defined_bus_inventory_retry_20261018/analysis/attempt_1/FINAL_RETRY_RESULT.json. Retain the actual named source/service/native dependency. No additional engine or automatic retry in this unit.

## 2026-10-18 Bus Terminal Background Service Dependency

Actual t9225 parking events and retained inventory show a saturated terminal with omitted source departures. Source-supported closure: 29593 buses across 553 stores; necessary final-capacity failures=211. Resolve the finite terminal stock representation before native redispatch. No traffic engine, capacity change or scientific sample was added. Canonical result: 05_experiment_runs/phase7_bus_terminal_service_closure_20261018/analysis/attempt_1/RESULT.json.


## 2026-10-18 Native Stop Handoff Repair Terminal

Explicitly authorized retry t9225 is terminal: authorized_retry_incomplete_no_automatic_retry. Actual task exit1; source legs 3/30; native-XML matched completed bus stops 155/2116. Original t8649 failure and the10repair checks remain separate. Complete implementation accepted=False. This is not full-reference human, control effects, A or T115. Canonical result: 05_experiment_runs/phase7_native_stop_handoff_repair_20261018/analysis/attempt_1/FINAL_RETRY_RESULT.json. Retain the actual named source/service/native dependency. No additional engine or automatic retry in this unit.

## 2026-10-18 Authorized Joint Retry Terminal

Explicitly authorized retry t9145 is terminal: authorized_retry_incomplete_no_automatic_retry. Actual task exit1; source legs 0/30; native-XML matched completed bus stops 0/2116. Original t8649 failure and the10repair checks remain separate. Complete implementation accepted=False. This is not full-reference human, control effects, A or T115. Canonical result: 05_experiment_runs/phase7_source_zero_joint_authorized_retry_20261018/analysis/attempt_1/FINAL_RETRY_RESULT.json. Retain the actual named source/service/native dependency. No additional engine or automatic retry in this unit.

## 2026-10-18 Joint Source-Zero Execution Closed Incomplete

The sole source-zero joint task t8649 ended with actual task exit1 after5632.89s wall time at native29112.5s. All6427bodies were initially observed at source zero, but bus pt_631---16200_2_21 was blocked on36973658_0, teleported beyond its arrival edge at29112s and disappeared; the common observer stopped. Native engine exit0 is not implementation acceptance. Analysis t9007 completed actualexit0:1/30source legs and154/2116bus stops completed;154arrival/departure pairs match native XML under the declared0.5s observation convention. One ride trip remains pending. The374212075body intervals retain one unknown interval(0.5vehicle-s);253970.550835g is observed partial hotCO2, not complete mass or an effect. Four preparation tasks and their14new checks remain exactly joined. Original join t9024 stopped on a mistaken trip/stop-field comparison before writing output; its script and failure remain. The corrected join uses retained departure identities. This unit is closed incomplete, with its original inputs, exception, initial stop-assignment warning and all outputs preserved. Next resolve the retained bus route/current-stop/terminal-store dependency and inspect pending ride observations before any separately defined engine; no automatic retry, extension, thinning or seed. Full-reference human, actual two-control traffic validity, A andT115 remain pending; independent qualification remains0. Canonical result: 05_experiment_runs/phase7_source_zero_joint_execution_20261018/analysis/final/FINAL_JOINT_RESULT.json.

## 2026-10-18 Source-Zero Fixture Established; Complete Joint Execution Next

The source-zero initial-state unit 05_experiment_runs/phase7_source_zero_native_state_20261018 has an accepted exact three-route join. User-approved sole corrected check t8525 observes all6,427fixture bodies actually parked at source zero, unchanged per-body/source definitions and12,854held-stock intervals with0unknown rates. The complete source/service/body-mass chain and full-reference native initialization remain before common human/control/T115; no source actor or scientific seed ran. R/M/D candidate inputs and 212-unit response-free source/geometry lookup are prepared, not A or independent R2 evidence. Current decision and evidence are in PROJECT_STATUS.md and the unit's next_unit_plan.json.

## 2026-10-18 Source-Zero Native Stock Is The Current Dependency

The parallel unit 05_experiment_runs/phase7_joint_native_execution_20261018 is joined, but native initialization remains incomplete: t8404 retained 6,053/6,427 parked bodies by 120s; t8426 analyzed the stopped attempt. Full source inputs contain nine source-zero person events. Native loading cannot be relabeled as source-zero readiness. Next establish the unchanged-clock native finite initial stock and complete joint source/service/mass execution; common human, two-control traffic validity and T115 still follow. See PROJECT_STATUS.md and the unit's next_unit_plan.json. No R1/R2/R3 completion is inferred.

## 2026-10-18 Shared Native Assembly Prepared

Unit05_experiment_runs/phase7_native_shared_assembly_20261017 parentt8367 joins actual command interfaces and exact6427-body initial dependencies for the unchanged4-person/30-leg implementation case;62new cases pass, with0engines/seeds. Source-preserving legal ride connectors are explicitly adopted. Actual joint native execution remains before common human, fixed two-control traffic validity andT115. See currentPROJECT_STATUS.md and this unit'snext_unit_plan.json; noR1/R2/R3completion is inferred from preparation.

## 2026-10-17 Joint Access And Conditional Parking Inputs

Unit05_experiment_runs/phase7_common_reference_joint_binding_20261017 parentt8274retains exact affected source keys and resolves376access speeds plus31user-adopted person-access rules. A separately declared finite off-road inventory retains62,415physical body IDs and adds5,433abstract storage units while retaining old capacities and legacy geometry evidence.49new implementation cases, zero traffic engines/seeds. Native placement/access/shared operators and complete hot mass remain before common human, two-control traffic validity andT115; this is not newR1/R2/R3evidence. SeePROJECT_STATUS.md and the unit'snext_unit_plan.json. Do not turn an unbound fixed-duration API into a new data wait when native-observed access may provide the supported mechanism.

## 2026-10-17 Whole-Reference Integration Milestone

05_experiment_runs/phase7_whole_reference_runtime_integration_20261017 advances the existing common-accounting dependency:128exactly merged source-binding shards preserve49,006persons/452,773legs; shared R/M/D cost/service and fixed-controller owner interfaces are implemented. The user adopted the separate5,503-carrier conditional ride reference. No traffic or scientific sample was added. Next close explicit access/location and joint finite parking inputs, then shared physical execution before common human, two-control validity andT115. Current counts, evidence and next work are inPROJECT_STATUS.md and the unit'snext_unit_plan.json. R1/R2/R3scope and independent/external validation requirements are unchanged.

## 2026-10-17 Actual Source Completion Recovered

Corrected native retryt8165and analysist8179in05_experiment_runs/phase7_source_stop_completion_rerun_20261017complete18/18private legs, all21actual bus stop pairs and232,348common-epoch body intervals with0unknown mass intervals. The original leg16path, persistent bodies and source clocks remain; prior failures are retained. Canonical result:analysis/FINAL_SOURCE_STOP_RESULT.json. This closes the bounded two-body implementation unit, not a loaded common human or new R1/R2/R3 evidence. Next integrate whole conditional demand/shared capacity and actual adaptation/operator services before human/control/FRA; detailed next work is in this unit'snext_unit_plan.json andPROJECT_STATUS.md.

## 2026-10-17 Actual-Source Retry Outcome

Seven user-authorized replacement roles are terminal: six normal exits and native retryt7339failed after traffic began. The private chain reached16/18legs before the retained-body route/stop assertion; bus service remained incomplete. Exact merge and selected-plan verification are in05_experiment_runs/phase7_actual_source_authorized_rerun_20261017/analysis/FINAL_AUTHORIZED_RETRY_RESULT.json andverification/RESULT.json. Resolve these physical execution dependencies before common human, two-control traffic validity andT115; no complete mass or new scientific sample is claimed. Detailed current state and bounded next work are inPROJECT_STATUS.md and the retry unit'snext_unit_plan.json. Prior outcomes remain archived.

## 2026-10-17 Actual Source Unit Closed; Physical Execution Still Unvalidated

Accepted parentt7326 is complete in05_experiment_runs/phase7_actual_source_execution_20261017/analysis/attempt_3/FINAL_ACTUAL_SOURCE_EXECUTION_RESULT.json. Fixed reference profiles bind56,912 physical bodies, distinct from90,749role bindings. R preserves9trips/29legs with4path changes; the single M draw preserves9trips/23legs with2PT-to-ride changes. Merge the actual selected=yes plan, not the first XML plan.

Sole SUMOt7318 stopped at the first version handshake with0traffic steps. Only peer shutdown is logged; the10s client receive limit is a possible cause, not proven. First-command60s/runtime10s separation passed2pure checks; no SUMO rerun occurred. Failed sources, both rejected merge attempts and accepted existing M output remain archived.

Next separately define bounded completion of the unchanged18-leg private/21-stop bus case before common human. Future-mode vehicle/operator initialization and shared capacity remain open; ride operator mass is not zero. No moreM/D draws, registry batches, old-trial replay or human/control/FRA in this closed unit. Independent/externalR2and direct-jointR3 remain required.

## 2026-10-17 Three Execution Dependencies Advanced

Unit05_experiment_runs/phase7_common_reference_execution_resolution_20261017 is closed after parent merget7223. Ten child tasks are terminal, nine successful andt7202failed with four explicitly completed private slots reused; bus recoveryt7205and the sole access merget7208completed.22 distinct new implementation/input checks passed. Complete sources and failure evidence remain; no predecessor inputs or accepted tests were rerun.

The one corrected artificial native enginet7203completed4/4legs with614 exact body intervals. shutOffAutoDuration=-1was an invalid disable interpretation; omission restores the native disabled default while retaining planned-stop300s. Common-epoch post-step hot mass565.591901163g has no missing interval after5same-key native XML observations cover unavailable getters. The cumulative/export difference-0.7988666715g is explained by6stop entries/4resumes/2insertions and native update order, not forced correction. This is implementation evidence, not a treatment effect or empirical ignition/fleet observation.

Full access inputs contain63,646 facilities,165,608 private endpoint links,162,810 stop occurrences and90,749 body-role bindings. The last count is23,075private vehicles plus two roles for33,837bus vehicles:56,912 physical bodies, not90,749vehicles. Parent adopts the conditional activity/access/front distinction inREFERENCE_EXECUTION_DECISIONS.json: original activity coordinates, roads/classes,50m support and prior capacity proposals remain; requested fronts differ by up to15.5m for endpoint cases. Actual native placement, last-meter service and bus operations remain unqualified.

The actual-source MATSim bridge preserves one person's9primary trips/29legs/30activities and generates a native departure-time proposal. Parent retains the original initialEndTime-centered1800s,1s native timing policy. Route/mode common-cost providers, new service clocks/selection, initialized vehicles and joint capacities remain pending; do not export all49,006people or call A ready. Next bind supported fixed reference profiles, adopted access and actual service/activity execution, then define a bounded real-source check before common human/two-control validity/T115. Independent/externalR2and direct-jointR3 remain required. Canonical result:analysis/attempt_1/FINAL_EXECUTION_RESOLUTION_RESULT.json in this unit.

## 2026-10-17 Explicitly Authorized Lifecycle Rerun Completed

The user requested rerunning failed tasks. Input failuret6836 was already successfully recovered byt6851 and was not repeated. A separate one-engine re-entry correctiont7133 completed exit0; reductiont7134 accepted all307 durable steps/614 body intervals with no missing or duplicate keys,4/4 completed person legs and two retained final parked bodies. Four new implementation cases passed. Original failed sources and outputs remain intact.

This resolves artificial continuous parking/re-entry execution, not common emissions accounting. Five unavailable getter intervals (2.5vehicle-s) retain actual loaded-but-invisible native values, not zero. All451 visible moving observations after initial parking have zero native CO2 rates; engine/profile behavior remains unresolved. Native lifetime versus rate integration still differs by0.399433334g. No human, controller, F/R/A or scientific seed was added. Canonical result:05_experiment_runs/phase7_native_lifecycle_authorized_rerun_20261017/analysis/attempt_1/FINAL_RERUN_RESULT.json.

Next resolve native ignition/emission-profile behavior and a consistent common hot-mass definition, explicit activity/vehicle access and feasible whole-plan alternatives. Reuse the72 accepted input slots. This authorized one-engine rerun is closed; no additional automatic engine or repeated successful input compilation.

## 2026-10-17 Physical Reference Dependencies Sharpened

The approved three-route unit 05_experiment_runs/phase7_native_lifecycle_and_reference_inputs_20261017 is closed. Exact source-bound input construction is complete, but native continuous execution is not: the sole engine stopped after initial parking/resume before completing any person leg. An unexplained native rate/lifetime discrepancy and zero/near-zero source access semantics now determine the next scientific decision.

Do not enlarge city batches or reduce the candidate population to bypass these dependencies. First make body observation, common hot-road mass and finite access definitions consistent, then complete the common human and both fixed-control validation beforeT115. Source availability mappings do not establish feasibleA. Preserve the first-paperR1-R2-R3 chain and its independent/external evidence requirements.

## 2026-10-17 Conditional Reference Definition Result

05_experiment_runs/phase7_conditional_reference_definition_20261017 now defines the source-supported whole-chain candidate population and whole-service supply with exact original identity retention.49,006 persons/452,773 legs and23,075 selected private vehicles form the candidate, not an adopted or observed Berlin population. Parking anchors and persistent-body code are available; the sole artificial native invocation failed before connection. No new R1 effect, R2 prediction or R3 joint outcome was obtained.

The decisive next work is fixed finite physical parking/source definition and one separately bounded corrected lifecycle validation, then complete common human execution and both-controller validity beforeT115. Keep the first-paperR1-R2-R3 chain, adverse results, nonroad/operator/cold boundaries, feasible A alternatives and dependence-aware independent evaluation. Do not restart broad constructors or closed trials.

## 2026-10-17 Reference Representation Decision Required

The bounded followup in05_experiment_runs/phase7_common_reference_execution_closure_20261017 is complete; t6242 reconciled exact road/activity/PT/whole-unit identities. Existing approved mapping/routing cannot complete the current full-source physical reference:14 requests are native-class-disconnected and4072 bus-used virtual stops still lack supported access.39 new cases passed, but no traffic effect was evaluated. Next define and review the executable conditional reference domain and continuous vehicle/source/parking model; do not launch another full constructor batch orT115. R1-R2-R3 remains the first-paper evidence chain, with dependence-aware prospective evaluation rather than automatic independence from topology.

## 2026-10-16 Physical Execution Inputs Complete

The completed three-branch unit is05_experiment_runs/phase7_common_physical_execution_inputs_20261016/analysis/FINAL_PHYSICAL_EXECUTION_INPUT_RESULT.json. Native road requests, physical bus inputs and conditional vehicle initialization now share exact identities and canonical endpoints. This is not R1 evidence or complete physical activity. Remaining access/source/parking and ride reference choices precede a separately specified common human, both-controller traffic validation andT115; independentR2/direct-jointR3 remain required. Follow the unit's next_unit_plan.json, not another broad input-construction repeat.

## 2026-10-16 Common Reference Implementations Merged

Canonical result: 05_experiment_runs/phase7_executable_common_reference_20261016/analysis/FINAL_EXECUTABLE_REFERENCE_CONSTRUCTION_RESULT.json. The four input/runtime branches are merged with exact complete identity coverage. The approved unified-source corridor and linear-reference geometry supersede legacy-geometry assumptions for new work only. This advances T105/T107 implementation, not R1 evidence: common physical source/parking, road-transit and access execution still precedes matched human and two-controller traffic validation, then T115. Follow the completed unit's next_unit_plan.json; retain R1-R2-R3 scope and all closed trials.

## 2026-10-16 Parallel Physical Input Closure Complete

Unit 05_experiment_runs/phase7_physical_reference_closure_20261016 is complete:112 distinct input slots were reconciled on311linux (t4707), reusing three accepted first slots; t4706 bound all69,351 PT legs to source services. Exact identity, coverage and cross-branch keys passed. Canonical result: 05_experiment_runs/phase7_physical_reference_closure_20261016/analysis/FINAL_PARALLEL_CLOSURE_RESULT.json.

Changed judgment: legal waypoint-bridge routes include full-edge detours adding up to53.001km, so legal connectivity alone does not define a usable common reference.4,070 unsupported bus stops still need source-supported access/domain definition;32 vehicle continuity gaps and ride operator assignment remain. Preserve all identities and route alternatives; do not relax50m or silently substitute one OD shortest path.

Two source-backed ecological MPC candidates passed23 original pure/mock tests and17 added pair-interface tests, not traffic validation. Next close common physical route feasibility, activity access, modal services and source/parking representation, then separately specify human and controller implementation checks. T105/T107 remain open; T115 is not ready. No traffic engine, expansion, scientific seed or closed-branch restart occurred.


## 2026-10-16 Three Physical Input Branches Reduced

Unit05_experiment_runs/phase7_physical_reference_construction_20261016 is complete. All28 HPC groups and five runtime/input checks finished exit0; t4437 collected109 logical slots throughGPU1, and t4448 reduced all112 slots on311linux with exact identity/coverage and legal-path checks. The three accepted central slots were reused; no result was replaced.

Of83,814 physical legs,81,047 have legal paths and supported endpoints,2,598 have legal paths with unqualified endpoints and169 remain unresolved;19,766 routes changed. Clock rules retain52,263 persons/509,829 legs, with32 vehicle relocation gaps. Of16,876 bus routes,6,666 have conditional legal stop-routed paths,10,186 lack supported stop anchors and24 have unreachable stop pairs. All78,106 transit departures remain identified. See analysis/FINAL_CONSTRUCTION_RESULT.json.

Next close physical scope/access, modal services and source-engine/loading definitions from these persisted assets before a separately specified human; do not rerun constructors, relax50m or drop unresolved trips/services. No traffic engine, expansion, seed or official-baseline edit occurred. T105 is not yet an executable common account; T107 still needs two valid local controls and T115 remains pending.


## 2026-10-16 Unified Physical Reference Inputs Complete

The user approved defining MATSim behavioral choices with one physical road-traffic executor. Input-only unit05_experiment_runs/phase7_unified_physical_reference_inputs_20261016 is complete: t4284/t4289 passed9 focused tests; t4286/t4287/t4288 compiled three independent inputs; t4296 reduced exact accepted attempt1 databases on311linux. All six tasks are done/exit0. t4286 had one pre-launch SSH reset, then one actual input run; this is not an added realization.

The complete52,263-person selected chains retain509,829 legs, including57,090 car/truck/freight driving legs, and all modeled modes. The retained full SUMO network contains215,889 external roads. All150,745 distinct driving-route road IDs exist in both networks, and driving/transit vehicle references are present. However12,843 driving legs contain14,689 direct turns absent from SUMO;19,098 transit route definitions include733,950 virtual-link visits. Exact IDs and vehicle records do not establish legal physical routes, endpoint positions or calibrated service.

Changed dependency: the complete reference population, full retained source graph and scheduled services are now compiled, replacing the selected629-episode/20-road boundary as the construction basis. Next construct legal routes and endpoint positions on this common physical graph, preserve vehicle chains and planned requests separately from historical experienced clocks, and define physical road-transit background and engine-on source activity. See02_execution_plan/COMMON_REFERENCE_SERVICE_DEFINITION_20261016.md. No traffic engine, scientific seed, expansion, citywide geometry rebuild or official-baseline edit occurred. Do not repeat these source reads or route-coverage screens. A separately specified human requires the executable construction; T107's two valid controls and T115 remain open.


## 2026-10-16 Native Request Export Implemented

The isolated T105 unit 05_experiment_runs/phase7_native_boundary_request_export_20261016 is complete. Native single-thread (8 artificial agents) and eight-thread (48 artificial agents) fixtures retain identical complete vehicle-event multisets and arrivals with/without observation. All160 accepted network-cut transfers across the two distinct fixtures have native attempts; retain cases separately, not as scientific seeds. Five focused merge tests passed. Native supply was initialized and queried for all38 original interface roads without city agents. No original source event/plan rescan, city replay, real-data SUMO engine, population expansion or official-baseline edit occurred.

Native head-of-queue turn attempts and immediate receiving snapshots now have an executable exporter. Historical840 network-cut request clocks remain unrecovered; a snapshot is not guaranteed future receiving.26 of38 native effective storage values exceed the simple unrounded geometric scaling; native storage spans0.041013-1.387689 PCU. The two fictional fixtures retain9 and68 native forced receiving transfers under the unchanged removeStuckVehicles=false/stuckTime=30 configuration; these are not city counts or controller effects. These results do not establish a scalar0.01 physical/micro service equivalence.

Canonical result: 05_experiment_runs/phase7_native_boundary_request_export_20261016/analysis/FINAL_NATIVE_REQUEST_EXPORT_RESULT.json; native effective supply:analysis/native_effective_boundary_supply.json. Preserve t4114/t4115's explicit-binding failures before observed-engine construction. t4118 corrected the single missing factory binding; t4120/t4121 reused the completed native controls rather than rerunning them. t4116 supply and t4119 merge tests were reused; t4122 reduced exact accepted attempts {single_thread:2,native_threads:2,supply:1}. Next define one common reference service representation connecting demand, PCU storage, upstream waiting, receiving restrictions and hot-road activity before a separately specified real-data human unit. Do not repeat these fixtures or add seeds/state grids. T107's two valid controls remain open; T115 is not ready.


## 2026-10-16 Native Episode Inputs and Next Dependency

T105 input reconstruction is complete in 05_experiment_runs/phase7_native_episode_reference_reconstruction_20261016 (scheduleurm t3289/t3290 parallel reads, t3291 merge and t3292 plan-clock separation). All629 native road episodes now have original leg-departure events and executed full paths, linked to481 people/vehicles and their unique selected plans. All845 fragments and2764 retained context clocks reconcile exactly;214 episodes reenter the context, so216 additional fragments are not independent trips. Planned departure differs from actual native request in420 episodes; preserve both clocks and match plans by actual leg ordinal, mode, vehicle, endpoints and complete route. Eighteen focused tests passed. Source requests and full-route identity are now available; no traffic engine, new scientific seed, population expansion or official-baseline edit occurred.

Canonical result:05_experiment_runs/phase7_native_episode_reference_reconstruction_20261016/final/FINAL_RECONSTRUCTION_RESULT.json; canonical episode inputs:final/native_episode_reference_manifest.json. Retain analysis/FINAL_RECONSTRUCTION_RESULT.json as the superseded exact-clock matching attempt. The629 routes span94702 visits/21875 roads,21855 outside the existing20-road microscopic network; none is wholly covered. Origin departure requests are not requested arrivals at the local boundary. Next define a supported corridor-boundary request/receiving and sampled-city/micro service representation using the reconstructed episode paths; do not default to a21875-road micro rebuild, reuse accepted entries as requests, expand fragments or start human/control/F/R/A. T107 still requires two valid controls; all closed trials remain closed. Do not repeat the completed source event/plan reads.


## 2026-10-15 Available-Data Execution Direction

The user states that the requested joint active-fleet data cannot be obtained and directs continued work with available inputs. External fleet correspondence is no longer an awaited development prerequisite; no message will be sent. The first-paper R1/R2/R3 question and the completed adverse results remain unchanged. This section supersedes obsolete pending-spacing and unavailable-data waiting statements below.

### Data and Inference

Use the existing public network/demand, retained original-source geometry and clock records, and explicitly supported emissions classes. The next development specification uses a declared reference-fleet hot-road-CO2 endpoint, initially the already implemented HBEFA3/PC_G_EU4 reference where applicable. It is a conditional model experiment, not an estimate of Berlin's actual joint fuel/Euro composition. Do not relabel freight or transit vehicles as passenger cars, infer Euro classes from fuel alone, multiply marginal fleet shares, or restart the completed mixture diagnostics.

Actual vehicle class, reference emission class and population/flow sampling are distinct fields. Keep the official sampled population and original sampling metadata; do not multiply sparse arrivals by 100 and call the result observed traffic. Geometry, all relevant arrivals/background, actual timing, human service correspondence and complete affected-activity accounting still require a supported construction. Available-data execution removes the external-fleet wait, not these physical/computational requirements.

For reference-class results report absolute hot-road CO2 on the same simulated activity and period, with service and travel-activity outcomes. Missing source waiting, unfinished activity, cold starts and affected non-road-mode operating emissions remain explicitly unquantified where inputs are absent. This endpoint does not fulfill the original complete-city net-emissions claim. Adaptation can be studied using the model's supported choices, but a car-to-transit response alone is not a measured net climate benefit. Submission claims must follow the demonstrated endpoint and independent validation; no journal outcome is promised.

### Next Executable Work

1. Environment preparation is reconciled: 18 terminal attempts comprise 12 done, 2 failed and 4 cancelled. Six HPC nodes have per-node proofs (node001/002/004/005/006/007; 512 installed physical cores in total), alongside gpu1/gpu2/311linux. node003 was deferred/cancelled and is not counted as verified; cpu1/cpu2 remain excluded.
2. T105 reference inputs and human recording are now complete in phase7_available_data_reference_inputs_20261015 and phase7_reference_accounting_recording_20261015. All845 context blocks/268 selected blocks/8 native categories were retained; three declared hypothetical reference profiles were accepted. The new reference cohort completed845/845 with zero source delay, residual or recorded traffic anomaly. An initial omitted emissions device was retained as an output-configuration failure; one separately defined recording stage added emissions/FCD output and preserved all per-vehicle traffic fields. Its186.035085594523kg hot CO2 is a conditional baseline mass, not an effect or actual-Berlin fleet estimate; the recording is not another independent seed. Regional partial accounting t0210 now retains44.569038kg inside,115.340176kg outside and26.125872kg unlocated (14.0435%), with whole-device mass closure within XML precision. Three endpoint reconstructions fail the unchanged numerical envelope; the5.443020kg lifecycle boundary remainder is unlocated, not independently reconstructed. Reference/source exit clocks differ by-205.060s mean/-33s median. Cost-interface t0220 and server reduction t0223 now retain845 blocks/2764 visits exactly once, with at most2s road-time support width and5 native partial extents. Reference/native fragment time is36421/209697 vehicle-s; native flow/storage factors are0.01/0.01, reference demand unexpanded. Next define a common reference supply/loading benchmark and QSim-consistent service response; no direct native cost/capacity transfer, default expansion or official-baseline change. See phase7_reference_regional_accounting_20261015; no new traffic engine or seed was used. Do not repeat input assembly or human runs, and do not launch native-city treatment effects while those dependencies remain. The authorized100-fold reference loading is now closed after its sole native human engine t0246. All84500 entries report arrival and have exact unique trip/route coverage; native terminal time is118800s, with zero running/waiting residual,78 teleports (26 jam/52 yield),0 collisions,0 emergency stops and1 emergency braking. Genuine unmodeled source queuing is289879614 vehicle-s, separate from request-clock rounding. It is not a valid complete-boundary benchmark or a control effect. The launcher ended with-15 after42.506s, but its native child continued and wrote complete outputs after116.942s; this was the same engine, not a retry. Earlier partial-output summaries are superseded by 05_experiment_runs/phase7_reference_completed_loading_human_20261015/FINAL_LOADING_RESULT.json (terminal reduction t0273). Preserve all failures and official inputs. No automatic retry, demand reduction, source extension, control or F/R/A dispatch. Next define the common reference loading/supply representation; any separately defined future engine must control the actual native process, not only its wheel launcher. T107 still requires two valid controls.
3. T107: the newly authorized corrected-harness GLOSA check (phase7_native_glosa_completion_check_20261015; t0150) used its sole engine and stopped at54370s after an unexpected native speedFactor change outside the declared local region. It inserted80/1029 vehicles, completed0, retained135 in-scope samples and observed no advice; partial recorded collisions/teleports/emergency stops were zero. This is a local-implementation failure, not an emissions effect or full-run safety result. Close it without tuning, another seed or automatic retry. The October13 original stop cause remains unknown despite the matching clock. Two-controller readiness remains open.
4. T113 scope is prospective prediction across untouched whole sites or interacting corridors within the declared public-data model domain, not zero-new-information or cross-city transfer. Historical nine-site responses and connected interacting neighbors remain development. Reserve inputs before opening response data; new fixed-demand micro information is permissible only under micro-informed prediction and its preparation cost is reported.
5. T115 follows usable common accounting and two valid controls. Independent trajectories can then be sharded, but each adaptive trajectory's ordered loop and each interacting deployment remain intact. Formal replication follows development precision, not idle-core availability. Representative R1, independent R2 and directly evaluated equal-resource R3 remain required.

### Result Collection

Keep a campaign-specific expected-task table with scientific identity (corridor/group, split, treatment, F/R/A, penetration, equipment/micro/replanning seeds, input and emission profile, evaluation period, units and sampling interpretation). Workers write distinct realization directories. Merge by scientific identity and expected coverage, not file discovery order or scheduler task count; retain failed/cancelled attempts separately from realized scientific replicates.

Before paired analysis reject duplicate or missing realizations, unmatched human/control identities, incompatible periods/units/profiles, incomplete traffic activity and unresolved mass partitions. Check per-realization inside plus outside against the same total and match vehicle/cohort coverage; never fill missing outputs with zero or average repeated attempts as new seeds. Pool absolute matched masses before reporting aggregate percentage effects. Do not silently substitute another baseline for a missing pair.

Processing and consolidation stay on gpu1/gpu2/311linux, with the authoritative archive on311linux. Only completed final products are returned locally; raw traces, intermediate tables and checkpoints stay on servers. The completed environment consolidation is in 05_experiment_runs/phase7_plan_review_env_20261015/terminal_analysis; it is infrastructure evidence, not an R1/R2/R3 result.


## 2026-10-13 Finite-Cohort Comparison Completed

The authorized 7.01 m initial front spacing resolved insertion: all nine runs (three conditions, paired seeds 1001/1002/1003) have 1600 vehicles initially present and completed, zero source insertion waiting or end residual, matching signals and no recorded traffic anomalies. Model minGap remains 2 m; the original 7 m failure, source and outputs remain intact. The accepted human seed1001 was reused.

Against each seed-matched human, acceleration limitation increased whole-cohort reference-class hot CO2 by a mean 1.347940% (seed range 1.052667-1.693839%; +44.252169 kg), travel time by 18197.333 vehicle-s, waiting by 14054.667 vehicle-s and stopline t95 by 8.419157 s. Discharge protection reduced these penalties, but remained above human: +0.335500% CO2 (0.262628-0.443532%; +11.011565 kg), +3875.500 travel vehicle-s, +4871.000 waiting vehicle-s and +2.086057 s stopline t95. All three paired signs agree for each treatment. These are descriptive three-seed results, not evidence of a population-wide sign or a pure capacity-mediated effect; protection changes trajectories as well as discharge. Stopline times are cumulative observed passage measures, not saturated capacity estimates.

Core decision: this finite stationary-cohort experiment does not support net hot-CO2 reduction by either acceleration proxy; protecting discharge mitigates its penalties without delivering net reduction relative to human. Close this bounded comparison: no extra seeds, placement changes, source extension, controller tuning or finer spatial analyses to obtain a favorable sign. Its loading definition differs from continuous arrivals, so no causal old/new loading comparison or urban-adaptation conclusion is made.

Evidence: 05_experiment_runs/phase7_public_common_emission_development_20261011/finite_on_network_cohort_controlled_contrast/spacing_7p01m_20261013/analysis/comparison_summary.json and paired_seed_effects.csv. Next return to T105 development-corridor common accounting and T107 implementable controls before T115 F/R/A: use actual original background/arrivals, reconciled geometry and clock, declared physical/sampling scale, and supported fleet/factors. Existing sparse-human bridge and outside predictor do not supply these missing dependencies. Reuse official baseline results; do not launch native fixed/adaptive treatment runs while required inputs remain unresolved. Do not repeat spacing authorization or restart this completed comparison.

## Historical First-Paper Scope

The2026-10-13design is superseded by the2026-12-04section above; its unedited text is retained in99_archive/research_scope_20261204/before/.

### 2026-10-13 当时状态与下一步（历史保留）

首篇范围已获用户同意。官方两seed200it/500it及归档、终端分析已完成，共同漂移保留；城市净效应、独立预测与部署优势尚未建立。有限车队1600辆定义已获同意，但7.00到7.01 m摆放调整仍待单独明确授权，本次主线确认不覆盖该拦截；不改间距、不重跑human、不启动处理组。原失败运行、源码和持续到达源等待结果全部保留。

最近依赖仍为上述有限机制单元；并行仅推进能实际解除车队/因子、原生走廊输入或独立输入预留缺口的已授权工作。无可行动变化则等待，不重复审核、提问或制造报告；不发送未经授权的外部邮件。首篇正文按五幅图组织，见现行故事线；旧六图/八类策略/政策网格保留作历史和后续素材，不作为首篇完成要求。

## 2026-10-11 Finite-Cohort Initialization Outcome

The first finite-cohort human trial stopped at the initial-state check: 1,328 of 1,600 vehicles were present, 332 per lane. The first uninserted rank (332) matches the first floating-point bumper gap below the 2 m minimum (1.9999999999998863 m). No treatment or full comparison completed. A proposed common front-spacing adjustment from 7.00 to 7.01 m was rejected by automatic action review pending explicit user approval; it was not applied and no retry was launched. Vehicle count, network and model parameters remain unchanged. Preserve all outputs at 05_experiment_runs/phase7_public_common_emission_development_20261011/finite_on_network_cohort_controlled_contrast; next action is recorded in its next_unit_plan.json.


## 2026-10-11 Confirmed Finite On-Network Cohort

The user explicitly confirmed the common 1,600-vehicle stationary on-network cohort. First run new human seed1001; only after complete initial insertion and full dissipation without traffic anomalies, run at most three conditions by three paired seeds. Reuse the existing network and controller at 05_experiment_runs/phase7_public_common_emission_development_20261011/finite_on_network_cohort_controlled_contrast. All conditions require this new human baseline. Preserve the earlier continuous-arrival failure. Formal city endpoints remain unchanged.


## 2026-10-11 源边界可执行性结果与待决事项

主线收束后的首个human试验已完成，但延长源路段仍产生大量网外插入等待，不能进入三条件净效应比较。暂停该处理组，不继续增加源区长度或补怠速质量。建议采用同一有限在网初始车队的受控对照，使完整队列进入核算；这改变原定持续到达过程，已提交用户判断，尚未实施。原来的三条件设计、城市终点及历史证据保持不变。详见PROJECT_STATUS同日Human Source-Extension Feasibility记录；批准前不启动依赖试验。


## 2026-10-11 主线审核与收束决策（当前优先顺序）

中心问题保持不变：局部生态驾驶收益经过瓶颈服务变化和城市出行适应后，在什么条件下保留、削弱或反转？R1比较跨尺度效应，R2检验独立预测，R3评价等资源部署。核心结果成立指比较可信、支持或不支持均有证据，不要求减排、反转或部署优势必须出现。

当前判断：固定路线核算与受控服务机制已有开发证据；官方200it/500it运行及终端分析已完成但共同漂移仍在；城市净效应、独立预测和部署优势尚未建立。近期空间细分、单车状态和参考车型诊断积累较多，但没有补成核心跨尺度比较。外部资料等待曾被过度扩大；本日稍早把独立预测设计列为首要任务也偏早。两者均在此纠正，原结果与记录保留。

首要工作收束为一个完整交通边界内的受控配对比较：复用既有排队场景，比较human、加速度限制、同条件队首放行保护，直接计算包含实际模拟上游等待的全系统热排放，并同时报告服务与总行程时间。已有试验在网排放下降却增加源等待；这项遗漏可能改变方向，必须处理。它是R1可信比较和R2机制解释的开发前置，不是已校准的城市或真实车队结果。

下一单元只补这项对照必需的源区、加载和车辆生命周期输入，先做一个human可执行性试验。要求同一完整车队、请求需求与信号、实际源排队进入物理仿真、统一计量时段至队列消散；未进入、截断及发动机状态不得默认为零。不能用等待时长乘假定怠速率替代已经观测到的完整排放。优先沿用原三seed和已声明参考排放类别；一旦改变网络/源边界，human与两处理均在同一新边界重跑，旧human仅作历史比较。

可执行性成立后，最多开展三条件乘三配对seed的首轮对照，不增加策略、渗透率或政策网格。所有条件同时使用同一基于需求与消散的终止规则，不按有利符号停跑。若关键源输入仍不可确定，指出具体缺项并停止依赖试验，不转为一串新的空间诊断。若结果仍不可辨，保留未定，仅处理主导不确定性，不追加seed追求显著。

暂停扩展单车/亚路段分配、重复车型混合敏感性、旧微区外预测器的继续拟合、附加图和大规模政策搜索。已失败的预测器不得用于区外收益修正；开发比较先采用直接累计/积分质量。独立样本划分只做必要的输入侧预留，不读取留出响应；车队与因子申请并行。完整原生需求重放仍保留入口/端点、绝对时钟、几何/背景和车队等依赖，不能以参考车型受控试验替代。

完成上述对照后，回到一条开发走廊的共同核算与固定/适应需求比较；随后再做独立预测和有限部署评价。现行科学终点、原始数据、已完成结果及六图组织不变。每项新增工作只需简短说明它改变哪一个核心判断；不能改变者暂缓，不另造评分表或周期性审核报告。


更新日期：2026-10-05。科学方案与任务依赖的现行入口。
权威目录：`/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions`。
本文件是内部执行材料；理论表述见 `07_manuscript_materials/THEORY_OPERATIONAL_DEFINITIONS.md`，实验操作见 `03_experiment_design/CONFIRMATORY_EXPERIMENT_PROTOCOL.md`。

## 执行位置与最终交付

311linux是本项目的总控、权威文件保存和完整归档位置，不是唯一计算节点。权威工作目录为`/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions`；完整项目归档保存在`/home/zhengliang/Nature_Emissions_Central`下。

代码编写与修改、统计分析、图表制作、参考文献准备、主文及电子补充材料编写和编译均在311linux完成。仿真实验可按既定研究方案、资源和任务依赖自动派发GPU1或CPU1，也可在311linux执行。计算节点保存必要的运行副本和暂存输出，311linux保存权威代码、配置、实验记录及完整结果；输出从计算节点直接归集311linux，不经本地中转。此授权不取消既定科学前置条件，也不允许重复启动已有任务。

本地电脑只发送命令和进行对话，不再作为工作副本、分析目录或中间结果存储位置。日志、CSV、轨迹、checkpoint、代码、源数据、环境依赖及过程文稿不回传本地。

项目完成后，在311linux保留完整的代码、原始及派生数据、运行配置、环境说明、日志、历史结果、图表源文件、文献、主文及补充材料，形成可复现归档。该完整档案不回传本地。本地只接收最终可投稿的论文主文和电子补充材料；其他文件仅在投稿需要且用户明确指定时另行交付。这是工作位置约定，不改变实验设计、终点或已有不利结果。

## 1. 研究目标与当前判断

研究问题：车辆轨迹层面的减排，经过瓶颈交通流与城市出行行为适应后，在什么条件下被保留、削弱、放大或反转？

拟建立的解释链：

```text
驾驶控制 -> 速度、加速度、车头时距
         -> 单位活动排放、有效容量、排队传播
         -> 路线、出发时间、方式及城市交通活动变化
         -> 替换式排放核算
         -> 微观收益保留的条件曲面
```

论文潜在贡献是具有样本外预测能力的跨尺度机制和部署条件。排放恒等式只是核算基础；理论推进来自用独立可测的容量余量、容量变化、活动暴露和行为弹性预测新的瓶颈或部署情景，并解释预测何时失效。工作标题：**When local eco-driving benefits survive urban travel adaptation**。

当前已完成原型、实路网局部试验、代表面板和行为反馈探索；尚未完成可直接投稿的城市排放定量证据。方案无法保证录用，以下安排用于获得足以支持高水平论文的证据。

### 1.1 已有工作的地位

| 已有内容 | 核实到的事实 | 后续用途 |
|---|---|---|
| synthetic grid、压力与政策扫描 | 程序与机制可研究，响应可能非单调 | 方法开发、解析检验、补充材料 |
| Berlin-Mitte四edge与60333313 | 映射、控制、实际需求再仿真已有原型 | 单瓶颈机制和模型接口 |
| V5九候选 | 加权route CO2 -0.686596%，micro CO2 -1.324006% | 探索性面板结果，不是城市排放总量 |
| B1/B2/B3 | 历史城市proxy -0.143970%、-0.013446%、+0.158806% | 行为反馈假设与确认性设计 |
| lane/FCD | 4/9 queue-front信号；高VSP和低速活动可异向 | 机制线索与干预实验选点 |
| policy seeds | -0.0525至-0.0575为2/3，-0.0600为3/3 preserved | 未来确认区间，不是确定政策阈值 |
| Tier-3a | 四个候选已完成，-679256467待完成；正负结果并存 | 保留全部样本，研究异质性 |
| 14.352% coverage | top-500分组的组合排序权重占比 | 不等于全市车公里或基线排放覆盖 |

历史数据来自现有小表、报告和任务记录。2026-10-04方案修订后已开始持续执行：四次固定车流核算试验完成，车辆需求完整、互斥分区闭合，首末时间步与累计排放在舍入范围内一致。连续路径human诊断已完成，但交通条件尚未匹配：两个完整通过行程的MATSim/SUMO耗时为443/72秒和241/90秒。几何、完整背景及0.01人口/容量尺度需先对齐。已有461个计数路段可用于诊断；20it只有两次停止创新后的观测，不足以证明收敛。从未接受生态驾驶或新政策的0it中性输入开展的100it开发基线已在GPU1实际迭代，结果直接归集311linux。停止线小试已验证观测被动性和信号时间配对，但没有饱和放行样本。暂不扩展城市效果扫描。详细结果见`ACCOUNTING_INTERFACE_EXECUTION_RECORD.md`；未新增确认性城市结论。

### 1.2 对旧方案的实质修订

1. 局部SUMO百分比与城市MATSim百分比分母不同，差值不能解释成路线反弹。旧瀑布图保留为探索记录，最终使用共同单位的反事实差分。
2. SUMO总CO2已包含等待、低速和加减速影响，再加queue排放会重复计数。核算归因与机制解释分开。
3. 排放过零是环境效果边界；交通相变是动力学性质。取消“三项现象满足两项即可称相变”的规则。
4. observed outflow不自动等于capacity。低需求下outflow相同不足以证明容量非劣。
5. 只让微观减排且容量非劣候选进入城市层会造成结果筛选。安全、需求完整的负向和容量下降情景也用于机制实验。
6. 60%/35%是资源规划值，不是代表性或期刊标准。样本充分性由总体、实际暴露覆盖、误差和外样本表现判断。
7. cutout外控制路段仍可能属于SUMO route slice；其减排率经状态/车型匹配后才可用于全网外部区域。
8. 关闭创新策略不等于固定选择维度。原中性输入每人有5个计划，其中1,756名person同时有含car与不含car的备选，10,402名person有不同的主要活动结束时间。原B1在没有方式创新时car份额仍变化，因而历史B1/B2只能作为名义策略配置的探索响应，不能直接作为纯路线/出发时间归因。正式全因子共用仅含原选定计划的初始人群，并检查实际计划属性。
9. 现用MATSim的SubtourModeChoice包含后续ReRoute模块；仅移除独立ReRoute不能保证R0M1中原方式行程的路线不变。新方式的可行路径生成与原方式下的自适应路线重选须在实现和归因定义中分开，不能把程序开关名称当作已实现的因果干预。

## 2. 理论组织

### 2.1 三个层次

核算层统一空间、时间、车型、交通活动和质量单位。交通流层研究控制如何改变车头时距、绿灯利用和排队传播。城市层识别成本变化经行为适应如何改变排放，以及覆盖、装备比例、部署支持的组合条件。

### 2.2 明确反事实的排放关系

令E_F(s,g)表示在共同基线出行计划下的固定需求排放，E_A(s,g)表示允许行为适应后的排放。两者均采用相同区域替换核算；s=0为human，g=0为无新增政策。

```text
B_s = E_F(0,0) - E_F(s,0)
R_s = [E_A(s,0)-E_F(s,0)] - [E_A(0,0)-E_F(0,0)]
G_s(g) = E_A(s,0) - E_A(s,g)
Delta E_package = E_A(s,g)-E_A(0,0) = -B_s + R_s - G_s(g)
M_s(g) = -Delta E_package
```

各项单位为kg CO2/评价周期。R_s、G_s(g)允许为负。M_s(g)>0表示净减排；这一恒等式本身不构成新的物理定律。

政策另设human、eco、policy-only、eco+policy四组；同时报告E_A(s,g)-E_A(0,g)，辨别同一政策下生态驾驶的附加收益。

### 2.3 AMF与活动-强度分解

```text
AMF = [E_A(s,0)-E_A(0,0)] / [E_F(s,0)-E_F(0,0)]
Delta E = e0*Delta X + X0*Delta e + Delta X*Delta e
```

AMF以共同城市边界和模型计算，只在固定需求确有减排且分母远离零时解释。局部SUMO百分比单列，不能替代城市分母。AMF不直接命名为韧性指标，韧性用恢复时间、服务损失和队列消散另测。

第二式在车型×道路×时段的匹配层内使用，X为veh-km、e为kg/veh-km。交互项显式报告或对称分配；新增活动层单列。route、mode、queue等相关机制不作为彼此独立的会计加项。

### 2.4 容量余量与队列放大

h以秒计，单车道饱和流率s_sat=3600/h；信号进口有效容量C=n_lane*s_sat*g_eff/T_cycle。只在持续排队且下游可以接收时估计饱和流率。未饱和样本报告服务流量，并用受控加载识别容量。

在车道配置不变时，令phi=g_eff/T_cycle，则服务近似给出Cs/C0=(h0/hs)*(phi_s/phi_0)。当前真实进口使用actuated信号，驾驶控制也可能经到达/占用改变有效绿灯比例。选定开发场景补共同信号历史重放与响应式信号对照，区分headway变化和信号反馈；不能把全部服务变化归给驾驶平滑。

g_eff是可用于服务的有效绿灯，包含一致定义的起步损失；同一TLS绿灯时长不保证g_eff相同。现有加速度干预已出现后部headway略缩短而起步超额增加、G内服务降低的组合，后续模型同时使用起步、后部服务、实际绿灯与接收条件。服务计量还保留请求至实际进入的源等待；路网内CO₂减少与入口积压增加同时出现时，先判定该等待的真实空间和发动机状态，再推断完整交通或排放效益。

```text
rho0 = D/C0
ell = (C0-Cs)/C0
queue growth = C0*max(rho0-1+ell,0)  # 简化定常点队列
chi = ell/(1-rho0)                  # 仅rho0<1且余量可辨识
```

ell>1-rho0表示控制容量损失超过基线余量。chi是候选无量纲解释量；与仅使用策略名称、渗透率、VSP的模型比较，检验留出瓶颈预测能力。

队列遵守dQ/dt=a-y；y由上游发送能力、有效容量、下游接收能力共同约束。有限存储路段须显式研究spillback。点队列理论不能替代网络存储和交叉口阻塞。

### 2.5 部署边界为隐式曲面

```text
F(c,p,s,rho,g) = E_A(c,p,s,rho,g)-E_A(human,0) = 0
```

c以基线车公里或基线排放暴露定义，p为装备车辆比例，同时报告实际装备车公里比例。容量、强度和行为响应均可能随c/p改变，临界覆盖和渗透应通过数据定位，不能直接线性相除。

只在局部可微且F_p不接近零时估计dp*/dg=-F_g/F_p；多个根意味着多个有效区间，不强制单调。

### 2.6 可证伪预测

| 科学预测 | 检验 |
|---|---|
| 相对容量余量比绝对平滑程度更能解释队列放大 | 留出类型/地点比较chi模型与策略名称、p、VSP模型 |
| 轨迹改善可以与总排放增加共存 | 相同需求同时测高功率、等待、完成量和CO2 |
| 行为适应改变生态驾驶效应 | 成对固定需求/适应需求差分和区间 |
| 邻近瓶颈存在非加和部署效应 | 两瓶颈联合效应与各自效应之和比较 |
| 队首保护改善排放-服务折衷 | 与同等驾驶强度的无保护控制对照 |
| 政策和生态驾驶存在条件性互补 | eco×policy交互与policy-only比较 |

允许确认数据否定探索解释，不将正结果写成任务完成条件。

### 2.7 中心命题与三个核心结果

待检验中心命题：**城市生态驾驶的减排价值取决于局部排放改善、交通容量余量与城市行为适应之间的关系；这种关系可用于预测收益保留的条件，并指导空间与交通状态匹配的部署。** 这是一项研究命题，预测能力和部署价值均须由独立实验评价。

| 核心结果 | 科学问题 | 主要证据链 | 判别方式 |
|---|---|---|---|
| R1 跨尺度策略评价 | 局部评价是否保留城市尺度的效果方向与策略排序？ | C1耦合、C3行为，C4解释 | 对相同策略对分别比较局部、固定需求城市、适应需求城市的成对差及区间 |
| R2 收益有效域的预测 | 容量余量、排放强度、暴露与行为参数能否预测新地点的收益及边界？ | C2有效域、C4物理，C3行为 | 地点/类型留出，事前预测，比较简单基准和物理模型的误差、区间及边界偏差 |
| R3 条件部署的决策价值 | 空间与状态匹配是否在相同资源下优于均匀部署？政策是否提供互补收益？ | C5部署，C2与C3约束 | 等装备预算的uniform/targeted对照、资源-收益前沿和eco×policy四组比较 |

三个结果是拟组织的结果主题，不预设排序一定反转、简单模型一定被超越、targeted一定更好。若假设未获支持，报告稳定排序、预测局限或无部署优势，并相应缩小论文结论。

五条证据链是支撑上述三个结果的互补证据，不再各自构成一个独立论文故事。既有八类策略、三层瓶颈选择和历史结果保留。

### 2.8 科学优先级与推进条件

最高优先级为：**统一可信核算 -> 机制干预 -> 独立预测 -> 部署决策**。

当前核算修正包括交通类别身份：Open Berlin部分公交/铁路服务的事件使用car网络模式标记，必须依据transit vehicle定义从道路小汽车活动中分离。现有两个100it运行的原车公里/时长属于混合网络模式诊断；不据此认定小汽车收敛或排放。新监听器及终端事件重算采用服务身份分类，公共交通运营单独保留。

- 核算：共同质量单位、车队、时空边界、需求完整性及差值敏感性；先完成T94/T104和T105核算原型。四次SUMO接口小试只验证方法，不构成独立效果确认。
- 干预：在开发样本实施队首保护、headway/容量匹配及下游阻塞对照，结合城市行为开关识别解释。不能只用相关图替代干预。
- 预测：T106单独负责样本外评价；开发响应面与机制估计在T100/T103。在读取留出响应前记录预测量、可用信息和方法，独立seed用于重复精度，不能替代新地点验证。
- 决策：完成预测评价后执行T108的广泛部署比较。只有有支持的适用域采用模型指导部署；预测无优势的区域改用直接仿真，保留预测失败结果，不继续以同一验证集调参。

census、观测准备、控制器复现和独立评价样本设计可在前期并行；它们不必等待全部机制试验结束。开发阶段允许小规模覆盖/policy试验用于估计响应，但大规模政策网格与择优部署不先于独立评价。T113的泛化范围设计前置于样本划分，额外城市运行仍按结论范围决定。

## 3. 相变、有效域和MFD

### 3.1 两类边界分别识别

排放有效域由Delta E决定，分为区间支持的减排、方向未定、增排。跨seed符号变化说明不确定性，不自动等于metastability。

交通状态依据持续队列、储车占用、放行流率和恢复过程区分未饱和、近容量、过饱和。物理状态与排放效果交叉展示。

### 3.2 动力学论断的实验

在同一OD、信号与策略下实施上升/下降需求加载和保持阶段；同一参数分别从低/高拥堵初态运行，观测队列、积存、生产量与扰动恢复。

若声称bifurcation，需给出降阶动力系统、平衡分支及局部稳定性变化，再对照仿真。经验性状态转换写作traffic-state transition。滞回、方差增大和符号翻转是诊断线索，不能自动判定相变。

### 3.3 MFD约定

对预先定义的连通区域、统一Delta t和总车道长度L：

```text
N = sum(vehicle time inside region)/Delta t       [veh]
P = sum(vehicle distance inside region)/Delta t   [veh-km/h]
K = N/L                                          [veh/lane-km]
q = P/L                                          [veh/h/lane]
```

边界驶出量与行程完成率单列，不与P互换。N不是veh-km。优先完整轨迹；edgeData sampledSeconds/duration可以估计平均积存，但需处理internal junction、车辆前端/重叠占用约定。

不同时间的断开cutout加权曲线不称为城市MFD。报告空间密度异质性，在相同积存区间比较loading/unloading生产量。任意未闭合时序首尾连线面积不是充分滞回证据。60/300/600秒聚合作敏感性。

### 3.4 传播机制

旧patient-zero定位在论文中称earliest divergence。成对初态与随机数定位首次headway/queue分歧，跟踪上下游传播，再做单路段控制开关或headway匹配干预。时序领先只是起因假设。

## 4. 五条证据链与主图

| 证据链 | 主问题 | 必需比较 | 主图 |
|---|---|---|---|
| C1 耦合框架 | 省略微观反馈会改变什么 | 同场景、模型、装备名单的MATSim-only/单向后处理/迭代外循环 | Fig.2：共同kg和城市百分比、政策排序 |
| C2 有效域 | 压力、p、c怎样影响净排放 | 分阶段响应面与独立seeds；动力学加载另做 | Fig.4：有效区间及物理状态 |
| C3 行为来源 | 哪条通道改变效应 | route/departure/mode 2^3成对干预及Shapley | Fig.5：归因、交互、活动与强度 |
| C4 物理规律 | 轨迹为何不能决定总收益 | headway、容量余量、queue、区域MFD和干预 | Fig.3：解析预测与留出验证 |
| C5 部署条件 | 什么组合提供额外减排 | 队首放行保护、eco×policy、成本与人群影响 | Fig.6：组合边界和可实施范围 |

Fig.1介绍三层作用、研究总体与排放核算。主图目标六幅，最终随证据组织。严格相变不是必须得到的结果，C2/C4可用有效域和已辨识的交通状态机制成立。

主文按三个结果组织：R1使用Fig.2呈现跨尺度效果/策略排序，并由Fig.5解释行为来源；R2使用Fig.3的机制干预与Fig.4的留出预测/有效域；R3使用Fig.6的等资源部署和政策附加收益。Fig.1呈现共同问题。补充材料保留全部行为组合、策略和敏感性；严格相变只有证据充分时才成为主文发现。

## 5. 城市范围与瓶颈选择

### 5.1 原有三层设计保持

1. 单瓶颈：60333313等，验证物理与接口。
2. Open Berlin全域census：由network/events系统识别符合操作定义的候选link/corridor/junction/area。
3. census多瓶颈面板：按类型、压力、地理、基线暴露分层，逐步扩展覆盖。

高覆盖与所有主要瓶颈是第三层的递进。所有瓶颈直接SUMO化是计算终点选项；未直接模拟部分明确标为未模拟或预测，不与直接证据混合。

### 5.2 校准与收敛先行

MATSim按score、mode share、car-km和关键travel time的稳定性评价。20it是历史长度，不是收敛证明；比较末两段统计与baseline随机波动，并记录未执行计划。

至少使用可得的counts与速度/旅行时间，分开校准位置和验证位置。缺实测数据时结论范围为实路网模拟。

1%人口采样须与capacity/storage scaling一致。16辆车短窗口只支撑小样本案例；扩大窗口、提升样本率或恢复完整边界需求获取足够放行周期，不能简单复制车辆当作真实全需求。

### 5.3 覆盖与代表性

分别报告候选数、基线veh-km、排放、延误覆盖，以及直接SUMO/代理预测覆盖。旧组合分数继续用于排序，不作排放加总权重。

按同一事先指定优先级构建累计集合S1/S2/S3，首批5-10个，再按剩余估计误差与计算成本扩展。60/70/80%是工作目标，不是科学充分条件。为未选空间层保留系统或随机抽样验证。

先选候选再看策略结果，负例保留。仅对有利地点部署另列targeting情景并在留出地点检验。代理模型按完整地点/类型留出，预测误差与真实效应相比，不能只报告拟合优度。

互斥核心用于排放核算，缓冲区提供背景；同一车辆不同区域的不同行驶可以相加，同一时空活动不可重复。相邻瓶颈至少做一组联合SUMO以检查spillback相互作用。

## 6. 两阶段实验

### 6.1 固定需求策略比较

保留已经商定的八类结构：

| 策略 | 瓶颈外 | 瓶颈/信号/排队区 |
|---|---|---|
| human | human | human |
| trip-wide mild | mild eco | mild eco |
| local SPaT | human | 信号信息辅助 |
| local queue | human | 排队/放行辅助 |
| local ACC/CACC | human | 自适应/协同跟驰 |
| hybrid SPaT | mild eco | 信号辅助覆盖 |
| hybrid queue | mild eco | 排队/放行辅助覆盖 |
| hybrid ACC/CACC | mild eco | 跟驰控制覆盖 |

文献策略交代公式、所需信息、控制周期、实现偏差和验证。weaker/balanced属参数代理。先在信号进口与走廊做八类比较；无信号道路不机械套SPaT，CACC注明通信与混合车队条件。

主文保留human、mild proxy、至少一个可复现文献控制和放行保护；aggressive smoothing作机制压力对照。只因工程/安全异常暂停，不因净增排或容量下降删除案例。

### 6.2 混合车流与背景需求

p={0,0.25,0.5,0.75,1}用于筛选；预先按assignment seed生成名单，高p包含低p，同一车辆/出行者跨路段保持装备状态。非装备车也可能受外部性影响。

记录名义p、实际车辆数与veh-km比例。引入所有主要进口、转向、交叉交通及影响容量的公交/重型车。未插入、未结束车辆、残余队列都计入服务结果，延长仿真用于清队列，避免少完成出行造成虚假减排。

### 6.3 城市实验A：局部部署

局部策略只在控制区域实施，外部强度不增加预设折扣。SUMO传递时变travel time、discharge、queue/storage相关信息；MATSim响应路线、出发时间、方式。排放不直接进入效用，除非情景明确碳价。

human桥接用于识别两模拟器自身差异。travel-time修正只补MATSim尚未表示的部分；不得既将全部SUMO排队时间放入freespeed，又降低capacity让同一延误再产生。

At 60333313, raw OSM directional endpoints, lanes and nominal speed agree with SUMO declarations. The saved trace confirms the unresolved U-turn occurs inside one traffic activity, not across separate activities or partial boundaries. Turn permission remains unresolved; no movement change is justified. The 29-episode background originates from historical B3_20it_uncorrected_baseline and is development/interface evidence, not the official neutral baseline. After terminal stability and category/scale assessment, extract fresh background from the same official baseline used in city comparisons. Evidence: complete_background_demand/source_turn_evidence/within_episode_transition_assessment.json.

外循环每轮以新的实际需求重新跑SUMO。一次回灌称one-update feedback；time-windowed只说明输入分辨率。收敛依据边界流、成本和城市活动的变化，不能只看MATSim内部迭代数。

### 6.4 城市实验B：全路径部署

外部强度证据来自三方面：

1. SUMO全路径瓶颈外路段的车型/状态分层差值：直接校准。
2. 文献中可比策略、车队、道路的范围：外部对照和敏感性。
3. 城市过零所需outside benefit：需求量诊断，不是校准观测。

三者不任意平均，也不用break-even要求调高观测减排。将状态匹配差值应用到MATSim外部实际装备veh-km，非装备交通外部性单列；SUMO已核算的区域不再次折扣。

保留zero outside benefit、观测值及其区间。若外部驾驶风格改变traffic cost，则反馈行为层，不能只更改排放后处理。

### 6.5 行为归因

采用R0D0M0至R1D1M1命名，保持旧B1/B2/B3含义。每组合都跑human/control，从共同baseline中性计划集出发。

在v(A)=E_control(A)-E_human(A)上计算Shapley，贡献之和等于v(RDM)-v(empty)，并报告route×mode等交互。它是模型内部干预归因，不替代实测弹性识别。

降低replanning选择频率改变搜索过程，不自动代表需求管理。政策通过费用、服务、可选集或校准效用系数实现。

### 6.6 跨尺度排序与独立预测

R1至少包含human与两个开发阶段选定的控制策略。不能只有human/control一对便声称控制策略排序改变。对策略a、b分别报告局部质量差、共同城市固定需求差和城市适应需求差；局部与城市不相减。两尺度成对差符号相反且区间支持时才称排序反转，否则报告方向未定或排序保持。微观收益大小、渗透率和控制范围同时给出。

R2划分完整地点/走廊为开发、独立验证组；邻近相互作用瓶颈放在同一组，历史已见响应仅属开发证据。类型迁移另留出一个实际可用类型；第二城市的需要在T113早期评估。小面板不足以同时承担开发与独立验证时，先补样本或缩小外推范围。

分别评价两种预测任务：

1. transfer-only：仅使用human基线交通、路网、独立校准行为参数及开发样本得到的控制响应模型，预测新地点的局部/城市效应。
2. micro-informed：允许在新地点先测固定需求SUMO响应，预测尚未运行的城市适应效应。这证明从微观到城市的预测，不称为无需新微观仿真的跨地点预测。

两者分别记录预测成本。留出地点的适应后暴露变化、城市排放或事后反弹不能作预测输入。与微观减排线性外推、策略/p简单经验模型比较；输出共同kg误差、区间覆盖、远离零点的方向判别及边界偏差。接近零点允许方向未定，不靠强制二分类提高表面准确度。

### 6.7 等资源部署

R3比较uniform与预测指导的targeted部署，使用同一车队、策略和名义装备名单预算，并报告基线装备veh-km、实际控制veh-km、覆盖及基础设施成本。以基线预算匹配，不用适应后活动反推相等预算。某对照无法同时匹配装备与基础设施成本时，固定一项并报告另一项，比较成本-收益前沿而非宣称全面占优。

targeted规则从开发关系选定，在未用于选点的地点/部署面板上直接仿真评价；全体结果已知后择优属于理想上界，不能冒充可部署预测。先比较无新增政策部署，再用human、eco、policy-only、eco+policy识别政策作用。政策交互与额外CO2收益分开报告，同时观察服务、公平性和可达性。

## 7. 排放与现实政策

### 7.1 区域替换核算

```text
E_city = E_SUMO(union of micro spatial-temporal cells, actual demand)
       + E_MATSim(outside the same union, actual demand)
```

human/control分别使用各自适应后的车辆、时间与路线再跑SUMO；固定需求结果另用于B_s。全周期总质量为主，per-vehicle/per-km为机制指标。

车队、燃料与排放标准统一；核对mg/s积分与累计输出单位。冷启动按真实起点计一次，进入cutout不新增冷启动。尾气CO2与电耗/上游电力、生命周期碳分清。

方式转移不能把新增公交/轨道出行默认为零排放。首要清单明确包含的车辆类别：小汽车、公交及其他受影响道路车辆；若声称城市交通系统总效益，还需用一致边界计入新增非道路方式的运营能源/排放。若仅有car清单，结果标题应限定为小汽车排放，政策比较另列公交增班和转移方式的排放变化。

MATSim emissions contrib是候选工具，不自动等于准确。HBEFA授权可用则记录版本和获取办法；否则用可公开复现因子并桥接。至少比较共同车队/状态的模型差异；约0.1%的主效应须报告差值的排放模型敏感性。

### 7.2 两类首选政策

首批选择收费/停车成本与公交服务/广义成本改善，分别做human、eco、policy-only、eco+policy。货币项Delta U=-mu_money*fee；时间和等待用校准系数。

car mode constant不直接等于欧元。配额/准入改变可选集，公交服务变化也影响运营排放和容量。报告附加减排、财政/出行成本、可达性与人群负担。

先定位政策区间，再找满足减排和服务要求的非支配组合，不默认越强越好。若政策单独解释所有收益，应明确生态控制无额外价值的情景。

## 8. 统计与规模

### 8.1 探索与确认

已有101/202/303等seeds属探索。新确认先选1001-1005成对seed估计方差，边界初始2001-2010。数量是启动预算，不保证充分；用预定最小有意义效应和区间精度决定最终固定重复数，不以刚显著或全部减排停止。

装备分配、SUMO随机性、MATSim重规划分别记录。车辆/时间点不是独立重复。主终点为同一完整周期城市kg CO2差；其余为机制终点。

配对差给区间，成功比例给二项区间；3/3或10/10只代表已测样本。确定性选择的九点不能通过简单bootstrap取得全城代表性。容量非劣界根据实际可接受损失定义，方差用于样本量而非定义界值。

### 8.2 分批规模

| 批次 | 初始设计 | 成本口径 |
|---|---|---|
| 核算接口 | 1既有瓶颈×human/control×2seed | 4 SUMO运行 |
| 文献结构比较 | 2场景×8结构×5seed，p=1 | 至多80 SUMO；不适用项注明 |
| 物理压力-p | 3类型×3控制×3压力×4个p>0×5seed + baseline | 585 SUMO；限sentinel |
| 耦合对照 | 1 panel×3框架×human/control×5seed | 最多30城市求解轨迹 |
| 策略排序 | 同一panel×human/两个开发阶段预定控制×固定/适应需求×5seed | 至多30城市轨迹；相同框架基线复用，不与上一行盲目相加 |
| 行为归因 | 3预设压力×8行为组合×2处理×5seed | 240城市轨迹 |
| 覆盖-p | 3累计panel×3个p×2处理×5seed | 上限90城市轨迹 |
| 政策 | 2措施×候选强度×2处理×10seed | 先3档定位，再确认 |

城市轨迹可能含多轮SUMO，不能把一次MATSim运行当作整个外循环成本。严格相同配置可复用baseline；先测CPU时、内存、输出量，再派下一批。

585/240/90等为开发上限而非必须全部运行的完成条件。独立地点预测预算与部署预算在样本划分后单列；不得把这几批开发seed重新命名为独立验证。开发批次按机制信息与计算成本分批派发，不因追求显著方向追加确认样本。

## 9. 工作包与立即行动

| 顺序 | 任务 | 输出与完成定义 |
|---|---|---|
| A 可信核算 | T94、T104、T105原型；T92-T93同步整理 | 有单位反事实、四次接口小试、共同清单与差值敏感性 |
| B 总体/样本 | T95-T97、T113范围设计 | 第五候选、校准census、开发/验证地点与空间核心 |
| C 机制干预 | T98-T101、T107 | 全背景headway/CO2、放行保护干预、加载卸载与开发响应面 |
| D 城市机制 | T102-T103、T105完整清单 | 固定/适应需求策略排序、行为因子干预、开发期覆盖试验 |
| E 独立预测 | T106 | 事前预测、留出地点/类型、独立seed、简单模型比较与适用范围 |
| F 部署决策 | T108 | 等资源uniform/targeted、2×2政策、独立部署评价与成本-收益区间 |
| G 论文 | T109-T114 | 6主图、正文/SI、source data、可复现材料 |

依赖见任务矩阵。T104排放模型、T107策略定义前置。T105先做可用核算原型，再随城市实验产出完整清单，避免事后改单位重跑全批。

当前在311linux完成的A阶段工作：四运行质量小试和互斥清单原型已完成；T94的固定后部窗口、加速度单因素与局部放行保护共3seed已完成。限制加速度降低在网CO₂，却增加初始放行拖延与源等待，后部headway略降仍伴随G内服务减少；保护缓解而未完全恢复human服务。起步相对超额与实际前缀用时同时报告，避免参照headway变化造成解释歧义。此结果把机制从headway单一路径拓展为起步、后部服务、实际绿灯和接收条件的共同作用。入口待插入车辆的发动机状态未模拟，下一批优先补真实上游、交叉背景与统一尺度，源等待敏感性不作为城市减排结果。原984次固定路线通过只提供一个可用起步后间隔。排放聚合误差已分解到速度、低速及带符号加/减速信息；T104已完整提取29段局部道路活动，经7个分段对应后28段路径连续，剩余一段MATSim直接掉头在SUMO没有连接。先依据网络解决这项不一致，保留全部活动，再处理共同物理边界、车型和抽样尺度，不以删除/绕行难映射车辆完成背景。两个中性100it开发seed均已完成，但项目方式常数与官方校准输出不同，用户已选择完整官方终点重建，T96正在准备匹配输入与中性运行，原100it结果仅作项目参数适应诊断。T103共用单计划输入的八种组合均通过3it实际限制检查，禁用的道路路径、计划时间或方式变化按组合均为零；尚不计算校准效应或Shapley。T92/T93已有局部Results草稿与三个结果的证据映射。基线和接口成立后做-679256467及converged census，并确定开发/独立验证划分。当前不扩大正式城市效果扫描；新局部结果及未完成条件均记录在任务板，不把方法测试完成等同于城市独立证据。

当前追加结果：两个100it终端events已分别独立分类，道路car车公里为750,804.534/751,469.343，各2次未退出；旧混合活动窗口不据终端比例反推。行为短程限制八组合全部通过：R0D0M1时间修正版曾有363个重复新方式路径变体，显式控制器共享缓存后实际检查变体为零；最后R0D1M1耗时1029.376秒、52,263人及85,969个保存计划完整，允许计划时间/方式变化而固定道路路径保持不变。行为限制实现已验证，校准配对效应、收敛和Shapley仍待完成。正式配置重建同时处理已准备输出配置被原生程序再次追加策略的问题。候选passenger/truck/delivery在已有道路连接上无权限冲突，剩余掉头仍未解决。这些是实现和诊断进展，不改变正式城市实验对匹配校准基线的依赖。

### 9.1 时间和资源

首两周：理论/核算定义、图表适用性修订、接口小试、第5候选和census准备。第3-6周校准/微观，第7-10周城市反事实/覆盖，第11-14周独立确认/政策，第15-18周论文/复现。资源与实测可用性确定后调整，不将周数作为科学完成证明。

311linux负责总控、分析、图表、写作与归集；节点运行后向311linux回传。本地仅小日志/摘要及最终TeX/PDF，不回拉大轨迹。GPU节点的Java/SUMO通常仍按CPU工作负载安排。

CPU1/GPU1历史原始输出继续按用户意见暂缓；只有核心结论追溯需要时才传相关输出到311linux。保存命令、参数、版本、种子、装备名单、来源、事件和源数据，不覆盖历史，不额外为每行建立指纹。

## 10. 文稿、复现与期刊

已开始T92/T93的具体文稿工作：`07_manuscript_materials/MAIN_TEXT_RESULTS_DRAFT_V1.md`仅写入有直接数量来源的固定路线核算、聚合信息损失、受控放行及源等待敏感性；正式城市三个结果仍待补齐。`02_execution_plan/NATURE_CLAIM_EVIDENCE_GATE_REGISTER.md`及`03_experiment_design/MAIN_FIGURE_PANEL_MATRIX.csv`逐项连接三个结果、五条证据链、24个拟主图面板与实际证据，后续随实验更新，不以文字准备替代独立验证。

### 当前基线路线与下一步

用户已确认完整官方配置及匹配人口/计划重建，不再等待基线路线选择。新输入来自公开013校准终点；原013的私有011起始计划未公开，因此本次是终点继续运行，不声称逐步复现原校准历史。完整评分、策略、容量/储车比例与车辆/公交输入一并保留；独立入口不重复调用原生prepareConfig。发布配置中的策略权重已由原生退火启动处理，重新载入需恢复运行前表示；原生处理一次后的实际输出仍须精确匹配发布配置，不变更权重比例、退火设置或评分。旧运行、失败、微观机制与开发面板结果不覆盖。

服务器按顺序执行：下载并清点官方输入；seed 4711零迭代载入与真实配置比较；通过后seed 1001/1002各200it中性运行。保持官方0.9创新关闭和score-MSA比例，比较181-190/191-200窗口及两seed差异，随后评价道路活动、计数和桥接尺度，再恢复城市census。200it是提供两个10轮终端窗口的初始预算，不自动代表稳定性；需要时依据实际漂移延长。正式八组合从新的共同中性状态准备，沿用已验证的限制定义，并确保新入口不重新追加策略。

基线重建是证据可信度的基础，不是论文创新本身。仍以三个核心结果为目标：共同核算下的跨尺度评价、独立地点的收益有效域预测、等资源空间/状态匹配部署。校正后历史反转若减弱或消失，报告实际结果；不能为维持故事调整校准参数。完整背景、车队及外区排放模型验证仍需完成。

Results围绕跨尺度策略评价、收益有效域的预测、条件部署的决策价值三个主题组织；物理机制和行为来源为其提供解释，不分别扩展成独立故事。Methods写数据校准、采样、算法、耦合、排放、反事实、独立预测与统计。SI包含完整候选、策略公式、车队/排放模型/样本率、非单调附加截面与负结果。

可投稿内容采用saturation discharge、queue propagation、travel adaptation、traffic activity、emission intensity等专业表达。任务编号、版本门、锁、指纹、审批仅留内部执行/复现档案；算法参数和方法复现信息照常进入Methods。

开放材料应足以重算主结果：输入获取方式与许可证、配置、代码环境、关键运行输出、聚合数据、作图脚本和数据/代码可用性声明。演示一次微观和一次城市运行只是复现样例，不替代全部主图源数据。

理论贡献与既有eco-driving、回弹、容量损失、MFD文献逐项比较，形成明确新意段落。若不能超越“耦合模型可运行”的工程结论，优先补独立预测与现实校准，而不是继续扩充算法数。

Nature Cities贴合城市机制；若碳核算和可持续政策含义突出，评估Nature Sustainability；若可迁移物理/计算贡献最强，评估Nature Communications。此为项目定位，不是官方实验数量要求。

## 11. 限制和决策

当前限制集中为：实路网模拟尚不等于观测验证；Berlin不代表所有城市；尾气CO2不是生命周期温室气体；确定性小面板不代表全城；有限seed不能证明必然减排；MFD滞回不单独证明分岔。

在线耦合只在边界spillback无法被外循环充分表示且影响主结论时开发。第二城市由最终外部有效性需要决定。若控制器无净改善或相变未获支持，按数据收束贡献，不用强行正结果替代科学发现。

## 12. 依据

- 历史：`RESEARCH_PACKAGE.md`、`CITYWIDE_MICRO_MACRO_EXECUTION_PIPELINE.md`、`HYBRID_CITY_DEPLOYMENT_EXPERIMENT_FLOW.md`、`THEORY_ELEVATION_FOR_NATURE.md`、V18思想摘录、T0-T90任务和Fig.5/6小表。
- [Geroliminis与Daganzo：城市MFD实证](https://escholarship.org/content/qt2rq792j1/qt2rq792j1.pdf)。
- [Gayah与Daganzo：网络不稳定性与MFD滞回](https://doi.org/10.1016/j.trb.2010.11.006)。
- [SUMO traffic measures](https://sumo.dlr.de/docs/Simulation/Output/Lane-_or_Edge-based_Traffic_Measures.html)与[emission output](https://sumo.dlr.de/docs/Simulation/Output/EmissionOutput.html)：字段与单位。
- [Nature Sustainability编辑标准](https://www.nature.com/natsustain/submission-guidelines/editorial-process)、[Nature Cities范围](https://www.nature.com/natcities/aims)、[数据与代码政策](https://www.nature.com/nphys/editorial-policies/reporting-standards)，核对日期2026-10-04。

### 2026-10-06 中性基线终端诊断与追加预算

两条200it均实际退出0且全部源配置模块核对一致，但两个非创新终端窗口仍有共同趋势：car份额增加0.143-0.152个百分点、平均已退出小汽车活动时间降低10.46-13.63秒。两seed相近不是充分收敛证据，不进入正式城市效果扫描。使用同一公开013输入的原生500it预算重做中性适应，保留0.9停止/score-MSA比例及完整官方参数；不从200it计划续接，不改变方式常数或增加需求管理。其更长退火时间轴与450边界须明确，不能把预算间差当作控制效应。事前窗口为481-490/491-500，并报告451-475/476-500；先判断核心活动的持续漂移、类别/有限终止残余、计数与桥接尺度，再决定census。原200it原始输出继续直收311linux，全部不利结果保留。

### 2026-10-06 First completed official 200it count assessment

Seed1002's complete archive and automatic final-iteration count analysis are now available; seed1001's existing collector continues. At 461 reference links / 11,064 hourly car cells, the model records 61,886 sampled road-car passages. The 1% expansion reference is 6,188,600 passages against 8,379,915.57 in the 2018 reference (-26.1496% aggregate difference); MAE is 330.8046 veh/h and weighted absolute percentage error 43.6761%. These are repeated station passages, not citywide unique trips, demand change or a treatment effect. No transit-service passages occur in these cells; 8,583 other-mode passages remain unexpanded and are not identified as trucks.

The input also contains 275 truck stations / 6,600 hourly truck cells, which the current car diagnostic does not validate. The available VMZ builder separates total-minus-freight car volumes and truck volumes; original workbook/build provenance remains to be established. Native countsScaleFactor and flow/storage factors remain 0.01. Source-config preservation is not independent traffic calibration. Sampling variability and day-boundary effects require analysis, not an assumption that the aggregate deficit is harmless.

Next: retain this adverse diagnostic, complete the already-running seed1001 archive/count analysis and native 500it repetitions, then assess category, period and sample/full-background consistency before census or city effects. Do not fit new scale factors, mode constants or policy offsets to this deficit without resolving the reference comparison. Source: phase7_official_calibrated_weight_restore_20261005/official_200it_counts_assessment_seed1002.json and the completed run's analysis/counts. No simulation or completed count evaluation was repeated.

### 2026-10-06 Count comparison update

Both 200it full archives/count diagnostics are complete. Category-specific final-event population expansions show station-passage differences of -26.0422% / -26.1496%; retain these adverse diagnostics. The source-preserved native count table uses multiplication by 0.01, five-iteration averaging and filterModes=false; it is not interchangeable with final-iteration road-car counts expanded by 100. Preserve the native configuration and assess counts with explicit categories, matching time support and consistent units. See ACCOUNTING_INTERFACE_EXECUTION_RECORD.md and official_200it_counts_pair_assessment.json.

Continue only the existing neutral 500it repetitions under the predeclared primary and additional windows. Count/reference categories, sampling/full-background consistency and model-bridge assessment remain prerequisites for census and city treatment-effect work; do not fit policy offsets or mode constants to this discrepancy.

### 2026-10-06 Observation category and model-bridge update

Completed seed1002 terminal classification separates actual car, truck and freight event modes. Freight's declared vehicle-type networkMode=truck does not replace its actual freight event mode. Retain source subpopulation, actual mode, declared type, HBEFA vehicle category and transit-service identity in observation and MATSim-SUMO joins. The public source offers route/departure/mode innovation to ordinary persons but only route innovation and plan selection to four commercial/freight groups; preserve that distinction in city behavioral experiments. Actual-JAR tracing and metadata parsing now confirm that the dashboard analysis supplies no missing categories and generic car/freight/truck fail conversion. Establish source-supported fleet/category assignments before formal CO2, separately from emission-factor access; do not infer factors from names or exclude motorized types as NON_HBEFA_VEHICLE. A category-based alternative overwrites engine attributes with averages and requires an explicit map; it does not preserve the original fleet automatically. Evidence is in phase7_official_emissions_assignment_trace_20261006/emissions_assignment_assessment.json. Truck-only and truck+freight reference comparisons remain explicit alternatives until commercial sampling and observational taxonomy/period are established; do not select by fit or remove either physical background cohort. Keep the existing 500it protocol and downstream dependencies unchanged. Evidence: ACCOUNTING_INTERFACE_EXECUTION_RECORD.md and terminal_count_category_audit/category_mapping_assessment.json.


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

### 2026-10-07 Emission-only classification decision implemented

The approved light8t heavy-goods category is now applied only to two independent postprocessing vehicle-definition copies. Native-category files remain the sensitivity reference; original traffic inputs/results and all non-category attributes are unchanged. Three focused tests and both actual-JAR XML/metadata probes passed. This resolves the category decision, not mass/fleet-factor selection or generic car/freight coverage. Complete the common fleet/CO2 representation and retained observation/terminal/model-bridge dependencies before city effects; do not restart completed 500it runs. See the assignment JSON and postprocessing_category_assignment_20261007 execution records.

### 2026-10-07 Current fleet/factor dependency

The completed joint-fleet source-context assessment distinguishes converted NOx/PM10 fleet representations from CO2 assignments and inherited nine-site traffic inputs from current event-derived states. Neither supplies city activity weights. Next obtain authorized matching native factors and numerical joint composition, following EMISSION_RESOURCE_ACQUISITION.md; no access is yet supplied and no formal model has changed. A different common emission-model proposal requires scientific review before adoption. Retain the unresolved terminal, observation and physical-bridge dependencies; reuse completed simulations and source analyses.

### 2026-10-07 Physical bridge dependency in the official population

The unresolved commercial turn also occurs in the selected plans of the public 013 input and both native 500it endpoints; it is not solely a legacy slice artifact. Reconcile physical movement permission and SUMO junction representation before generating a full-background comparison at this junction. Retain the movement and existing traffic results. Endpoint plans do not establish executed counts, legality or terminal stationarity. Native 100-round snapshot spacing cannot identify terminal plan turnover; no new adaptation run or rule change is implied. See the planned_turn_correspondence assessment under the 500it extension.

### 2026-10-07 Emission-response sensitivity evidence

Fixed-trajectory evaluation now shows whole-route benefit directions differing between gasoline and diesel passenger-car reference parameterisations, while the micro-region signs remain seed-dependent. The result strengthens the need for quantitative fleet composition and matched emission-model comparisons before city-scale deployment inference. Preserve this adverse sensitivity; it does not authorize changing the formal model or choosing a favorable class. Full record: phase7_fixed_trajectory_profile_sensitivity_20261007.

### 2026-10-07 Emission-state difference budget

Use the exact fixed-trajectory budget Delta E_c = 1e-6 * sum_s phi_c(v_s,a_s) * Delta T_s to distinguish traffic-state redistribution from emission-response parameterisation. The completed response partition shows large offsetting contributions and a net sign difference between gasoline/diesel references even while whole-route stopped/creeping time falls. This is an accounting diagnostic, not a new physical law or causal traffic intervention. Native fleet/factor and model-correspondence prerequisites remain required; the result does not authorize city treatments or favorable-class selection.

### 2026-10-07 Proposed public common emission model

An implementable alternative design is now available in ../03_experiment_design/PUBLIC_COMMON_EMISSION_MODEL_PROPOSAL.md. The user has authorized the bounded hot-exhaust, reference-class development comparison while pursuing authorized native resources. No formal model, fleet weighting, cold-start scope, traffic input or city endpoint has changed.

The proposed shared SUMO HBEFA3 kernel requires a conditional movement-state estimator outside micro-regions; MATSim average speeds do not identify acceleration histories. Human-only development and held-out paired-difference evaluation precede formal adoption. Unresolved fleet, traffic-state, observation and physical-network dependencies remain; no new city simulation or policy search is implied.

### 2026-10-07 Initial Public-Model Development Result

The first human-only aggregate-state prototype is complete: phase7_public_common_emission_development_20261007. Same-site human1001-to-human1002 reconstruction covers 86.7131% of outside vehicle-seconds. Gasoline/diesel aggregate bias is -0.11768%/-0.14361%, but normalized summed cell absolute error is 5.34527%/5.45306%; aggregate cancellation is not small-effect accuracy. Eight mass-partition sums and five focused tests pass. Aggregate inputs are SUMO-derived, not yet matched MATSim activity.

Next keep this human estimator unchanged and challenge paired differences on existing human/mild common supported edge/time cells; report unsupported activity separately. This remains development evidence. Formal fleet/factors, cold-start scope, terminal stability, observed-traffic correspondence and the physical/background bridge are unchanged dependencies. No new city run or policy search is authorized by the diagnostic.

### 2026-10-07 Paired Response Does Not Transfer from Baseline Agreement

The frozen human-prior difference challenge is complete. On identical supported outside cells, seed1002 diesel EU6 has reference +0.474981% versus estimated -1.429591%; the other three class/seed estimates also overstate reductions. Common-support time coverage is approximately 87.5% at seed1001 and 80% at seed1002. No whole-outside estimate is available.

The next bounded unit is residual/movement-state diagnosis from the saved paired cells, keeping all current parameters fixed. Separate shared-active and one-sided cells and include both reference functions and seeds. Baseline mass agreement and moment conservation do not validate treatment-response transportability. The exact reference residual identity is Delta E_ref = Delta E_est + Delta R, where R_c = E_ref,c - E_est,c, on the same supported domain. This is a diagnostic identity, not a new physical law.

Do not attach outside intensity credit or begin city policy search from the current estimator. Any revision requires separately evaluated response differences and coverage; the formal model and existing scientific dependencies are unchanged. Evidence: ../05_experiment_runs/phase7_public_common_emission_development_20261007/paired_difference_challenge/PAIRED_DIFFERENCE_CHALLENGE.md.

### 2026-10-07 Activity Conservation and Response-State Information

The frozen-prior residual diagnosis is complete using saved small tables only. In the primary diesel seed1002 case, reference-minus-estimate paired error (+16.535448 kg) decomposes exactly into a shared duration term (-0.275971 kg), shared unit-time rate term (+16.762267 kg) and one-sided time-cell term (+0.049153 kg). Both seeds and classes show rate-dominated response mismatch. On the supported domain, correct total-duration change coexists with a stopped/creeping direction error and underestimated driving-state redistribution.

The next unit is an observable-availability and state-response model specification, not another fit to the examined pair. Identify what MATSim provides at prediction time, what must be learned conditionally from SUMO, and how within-state kinematics, strategy and traffic regime enter without using evaluation trajectories as input. Specify separate locations/regimes for training and evaluation before any revised estimator. This remains within authorized development; no formal endpoint, fleet or outside credit changes.

The identity E_class=sum_s T_s*mean_phi_class,s separates occupied-duration conservation from state and within-state emission response. The residual budget is an exact model-error diagnosis, not a causal traffic mechanism or a city effect. Evidence: ../05_experiment_runs/phase7_public_common_emission_development_20261007/paired_difference_challenge/residual_state_diagnosis.

### 2026-10-07 Response-State Observables and Alignment

The completed source inspection supports ../03_experiment_design/RESPONSE_STATE_OBSERVABLE_SPECIFICATION.md. Native link boundaries identify residence time and completed-traversal geometry, but not distance travelled inside each clock window. Entry-cohort D/T and the earlier SUMO clock-window speed integral are different inputs; uniform distance allocation cannot be relabelled as observed. Existing formal spatial/time accounting stays unchanged.

The next bounded unit implements traversal/cohort and exact occupied-time overlap alignment using archived records, preserving first/last partial links, censoring, physical mapping gaps and geometric/integral discrepancy. Then specify a conditional movement-state occupation measure with within-state kinematics and declared strategy/equipment dependence. Neither coarse state fractions nor correct D/T alone suffice for emission-response representation.

Prediction inputs are available after MATSim scenario execution, not evaluated SUMO states or CO2. Future independent sites/regimes must be assigned after historical exposure review; none is established here. Native service/category/sample scopes and capacity units remain explicit, including the observed 0.01 flow/storage factors. No formal model adoption, outside credit or policy search follows.

### 2026-10-07 Bounded Traversal and Occupied-Time Extraction

The existing-record dry run passed eight tests and conserved completed geometric distance (434,301.33 m) and event residence (36,320 vehicle-s). It separates completed, partial and prefix-censored movement. Real initial-link records have 0 m geometry with 1 s event residence; these cannot be converted into physical idling labels. The sample ends at 3,570 s and is not representative or independently validating.

Next reconcile sampled SUMO traversals and geometry versus speed-integral distance, retaining sampling uncertainty, internal edges and physical mapping gaps. No exact SUMO exit-time archive or matched native vehicle cohort was established. Existing formal accounting and city-experiment dependencies are unchanged. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261007/traversal_clock_overlap_dry_run.

### 2026-10-08 SUMO Trip Conservation and Spatial Sampling

The bounded 32-vehicle historical human reconciliation passed eight extraction tests and one endpoint test. Whole-trip time closes; speed-integral distance differs from tripinfo length by +0.082265%, almost entirely localized to the arrival-position convention (remaining difference -0.000072 m). This is correct numerical conservation, not validated spatial allocation or CO2 response.

Retain 269 lane-change visits, ten ambiguous entry cohorts and 92 unsampled external-edge occurrences, alongside all 3,037 sampled visits. Next prepare a small connected corridor's native demand and physical traversal correspondence, with explicit internal ownership, short-link treatment and background categories/scaling. Compatible observations and separate evaluation still precede fitting. No formal accounting or city experiment was changed. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261007/sumo_sampled_traversal_reconciliation.

### 2026-10-08 Internal Geometry Before Native Demand Replay

Selected official seed1002 geometry matches the historical six-link source, so the existing projection is reused. Internal connection geometry adds 95.00 m: nominal corridor length differs by -3.386385%, while per-link differences reach +29.580294%. Total-length agreement is insufficient for exposure allocation.

Next locate shared native boundaries on complete lane paths including junction interiors; preserve lane alternatives and residual offsets. Fresh background extraction still requires terminal stability and category/scale assessment under Section 6.3. No length normalization, capacity/cost transfer, formal emission change or policy simulation follows. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261007/corridor_internal_geometry_applicability.

### 2026-10-08 Shared Boundaries Within Junction Geometry

Three retained no-lane-change paths have ordered native projections, zero shape gaps and exact nominal partition closure. The paired external-only control isolates improvement at nine internal boundaries; maximum residual changes from 31.087754 to 21.792155 m. Target-link length agreement (+0.151588% to +0.167351%) does not resolve position offsets or remaining local length differences.

Next prepare a spatial overlay and shared-boundary proposal, separating junction aggregation, lateral lane offsets and nominal length representation. Do not normalize lengths or adopt nearest projections as physical exposure boundaries without the corresponding scientific decision. Existing native stability/category/scale, turn, fleet and formal-model dependencies remain; no new demand replay or policy experiment follows. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261007/corridor_internal_boundary_projection.

## 2026-10-08 Spatial Correspondence Before Common-Region Adoption

The spatial overlay distinguishes a junction-centre/through-lane offset (E lies inside its associated polygon) from an adverse same-ID association (D is 80.710731 m outside) and clipped upstream support (A is truncated on all three paths). The next unit is a static upstream extension and source correspondence diagnosis, not demand replay. Follow ../03_experiment_design/CORRIDOR_SHARED_SPATIAL_BOUNDARY_PROPOSAL.md; it is a proposal, not a formal region change. Retain historical five-edge results and the existing native stability/category/scale, turn and fleet/model dependencies. Formal paired accounting requires mutually exclusive common physical exposure and its outside complement.

## 2026-10-08 Static Entry Support Resolved; Spatial Definition Still Pending

The three inherited paths now have connected upstream/internal support and no A head clipping. Source records establish different native/SUMO segmentation around D, not a unique conversion cause. Stop one-to-one identifier substitution at this interface. Next prepare a bounded common-outer-cross-section proposal, including native whole/partial-link coverage and its outside complement, for scientific review. Do not adopt a region, replay native demand or change the historical five-edge ledger. Baseline terminal stability/category/scale, the commercial turn and physical fleet/emission-model dependencies remain. Updated proposal: ../03_experiment_design/CORRIDOR_SHARED_SPATIAL_BOUNDARY_PROPOSAL.md.

## 2026-10-08 Spatial Accounting Direction Requires Review

A fixed mainline cross-section candidate has four whole and two partial native link embeddings, retaining five internal crossings. Conditional native distance and SUMO distance remain distinct. Entry/exit events do not identify regional residence on the partial links, even with conserved totals. Review the physical-section accounting direction before a formal region change. The proposed next method work is sub-link allocation development/evaluation with a separately specified independent cohort; previously inspected seeds or trajectories cannot be relabelled independent. No dependent native replay or policy experiment proceeds from static geometry alone. Complete movement/population support and existing baseline/category/scale, turn and fleet/model prerequisites remain. Theory: ../07_manuscript_materials/SPATIAL_EXPOSURE_IDENTIFIABILITY.md.


## 2026-10-08 Spatial Allocation Development Executed

The user authorized physical-section plus explicit sub-link allocation development. Fifteen focused tests and the new development analysis passed. Uniform time allocation fails in the entry development sample: observed 182-226 vehicle-s versus predicted 110.530-132.540 vehicle-s across 22 visits; at least 49.460 vehicle-s under-allocation. Exit sampling is inconclusive, not a pass. Fourteen lane-changing visits remain explicit.

Next specify a location-conditioned excess-residence comparator, usable speed assumptions and evaluation procedure before any new output. Prospective neutral seeds 202610081/202610082 are same-site stochastic evaluation only. Preserve original primary time steps; finer-step simulation changes the numerical dynamics and is a separate sensitivity study. No formal region, native replay or policy experiment is enabled. Protocol: ../03_experiment_design/SPATIAL_ALLOCATION_DEVELOPMENT_PROTOCOL.md. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_development.

## 2026-10-08 Fixed Excess-Residence Comparators Completed

Seven focused tests and a new comparison of the existing 64 development visits passed. On the 50 common-support visits, downstream localization has no interval-separated entry discrepancies, whereas uniform allocation has ten; this is compatibility evidence, not zero error or observed queue placement. The nominal desired-speed reference clipped 35 duration lower bounds and is not a hard road-speed cap. A separately supported human type cap of 50 m/s gives broad residence bounds (mean width 9.90 s), not precise prediction.

Next prepare exact cold neutral configurations and selected-output capture for reserved seeds 202610081/202610082 under the unchanged primary numerical and demand settings. Retain both fixed localization hypotheses and the original metrics. These are same-site stochastic repeats, not independent-site/regime or native-demand evidence. No fresh simulation, formal accounting change, native replay, outside credit or policy experiment was launched. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_delay_localization_comparator.

## 2026-10-08 Prespecified Repeat Inputs Prepared

311linux access recovered after three heartbeat banner failures. Source-derived recipes for seeds 202610081/202610082 preserve the completed human benchmark's 1029 routes, driving settings, 1 s primary simulation/output periods and full FCD/emission capture. Eight focused tests and actual preparation passed. The original network remains referenced on 311linux; no fresh simulation or response was generated.

The first 64 input IDs and their first32/next32 grouping are fixed. Six residence/localization source files and common sections were copied before fresh responses. Next build/test a separately labeled prospective evaluator: the development CLI hardcodes 32 vehicles. Then prove the chosen worker's actual child environment, path mapping, output isolation and disk space, inspect jobs and dispatch exactly the two reserved repeats with direct return to 311linux. These are same-site historical fixed-demand responses, not native013 or independent-site evidence. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_prospective_preparation.

### 2026-10-08 Prospective Evaluator Ready

The 64-ID first32/next32 driver passed 10 synthetic tests before fresh responses. GPU1's SUMO 1.25.0 child is available, but the SUMO network and repeat inputs are not deployed. Next perform direct server-to-server deployment and path comparison, then run exactly the two prepared seeds. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_prospective_driver.

### 2026-10-08 Direct Deployment Prepared; Worker Link Unavailable

Six unique mapping tests passed for direct input deployment, exact worker checks and full central collection. A controller-library issue was corrected without an engine attempt. After one successful direct SSH probe, two connections reset and the persistent connection timed out before authentication. No worker initialization or simulation succeeded. Next inspect CPU1's compatible environment/direct link under the existing worker authorization, or resume prepared GPU1 inputs after recovery. The two seeds and scientific definitions are unchanged. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_prospective_execution.

### 2026-10-08 Central Execution of Prepared Repeats

311linux provides the original prepared SUMO 1.25.0 commands and suitable sequential CPU resources. Both exact actual-input comparisons and three focused location-mapping tests passed before execution. The two prespecified seeds have begun sequentially without changing demand, capture, cohorts, geometry or allocation methods. Frozen evaluation will follow completed responses; no outcome is yet claimed. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_prospective_central_execution.

### 2026-10-08 Fresh Spatial-Allocation Assessment Completed

The original central commands produced two complete responses, each with 1029 inserted/finished vehicles and no collisions or teleports. Frozen evaluation found 17/13 uniform-allocation interval separations versus 0/0 for downstream localization on 95/98 common-support visits. The entry result repeats across both fixed input cohorts; exit is less discriminating. Next create stratified panels and examine lane-change coverage, without changing the methods or releasing native-demand/fleet/emission dependencies. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_prospective_central_execution.

### 2026-10-08 Fresh Panels and Residence-Weighted Coverage Completed

Lane-changing visits account for 28/64 and 20/64 entry visits but 50.7-60.6% and 48.4-61.4% of observed entry boundary-link residence inside the common physical section. Single-lane compatibility therefore cannot be generalized to all entry activity. Two stratified figure sets and three tests passed without rerunning engines or frozen evaluation. Next diagnose lane sequences, crossing positions and spatial residence of the retained lane-changing visits on existing trajectories before defining a multi-lane predictor. Preserve the physical sections and all frozen comparisons; no new simulation or larger application is scheduled. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/spatial_allocation_fresh_panels_and_coverage.

### 2026-10-08 Retained Lane-Change Residence Diagnosis Completed

All 61 retained visits were diagnosed, yielding 67 observed lane-identity transitions. Entry inside-only transition patterns occur in 16/28 and 11/20 visits; boundary-bracket patterns occur in 9/28 and 2/20. The entry inside portions contain 128/106 vehicle-s of zero-reported-speed sample pairs in 13/10 visits. All 4/9 exit visits have transitions only downstream, outside the section. Six tests and descriptive analysis passed without a new engine or repeated frozen evaluation. Next derive a multi-lane residence-allocation enclosure and specify inputs available to both MATSim and SUMO. Do not use realized SUMO lane changes as unavailable native predictor inputs. Keep the existing physical sections and all previous hypotheses unchanged; independent assessment of any new predictor requires uninspected responses. The inspected responses are development data for that future method. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/lane_change_residence_diagnosis.

### 2026-10-08 Conditional Multi-Lane Enclosure Implemented

A conditional shared-progress enclosure is implemented and passed nine focused tests. Entry/exit source geometry has 5/3 equal-nominal-length lanes (48.20/140.41 m), with cut bands 0.077613/0.118367 m wide. At the source human type cap of 50 m/s, the conditional geometric width increments are 0.001552/0.002367 s, not empirical prediction errors. This is analytical implementation plus static geometry, not empirical or cross-model validation. Next verify the complete supported SUMO lane-change caller and progress-speed semantics before any development response application; then resolve the native physical-cut/progress mapping and model-compatible speed bound. Any new predictor's independent assessment requires uninspected responses. No new simulation or native accounting application is scheduled. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/multilane_residence_enclosure_development.

### 2026-10-08 SUMO Longitudinal Progress Semantics Resolved

Existing SUMO settings support an explicit Euler nominal-progress reconstruction with position-preserving same-edge lane hops. Planar coordinates may jump and are not governed directly by the nominal speed cap. Next implement the reconstruction and test timing, lane-switch ordering and length conversion before a development-only containment assessment; native correspondence and independent evaluation remain unresolved. No new engine or old evaluation was run. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_shared_progress_semantics.

### 2026-10-08 Retained Interior Longitudinal Reconstruction Completed

Nine tests and source-aligned reconstruction passed for all 61 retained development visits (811 pairs, 67 lane hops). Next obtain existing adjacent boundary states and reconstruct entry/exit timing before whole-link enclosure containment. This concerns fixed-route human road cars without native expansion; no new engine, prior prediction revision or independent validation occurred. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_longitudinal_reconstruction_development.

### 2026-10-08 Boundary Entry and Exit Timing Completed

All 61 retained visits now have source-aligned complete boundary-link timing after 13 focused tests. Connected cross-edge paths cover 122 crossings, including 15 skipped internal-lane passages and two endpoint lane switches. Endpoint pieces add about 66.206 vehicle-s to 811 vehicle-s of retained interiors. Next reconstruct complete inside/outside residence, then assess the conditional multi-lane enclosure on already inspected development responses. No new engine or repeated frozen evaluation occurred; native correspondence and independent assessment remain unresolved. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_boundary_entry_exit_timing_development.

### 2026-10-08 Complete Residence Containment Assessed

Ten tests and first complete-residence assessment passed on all 61 retained development visits. Every reference is contained, but enclosure width median is 10.127334 s and 91.05% of corresponding whole duration. Retain broadness as adverse informativeness evidence, not accurate allocation or independent validation. Next inspect native physical-section/progress mapping, whole-link timing and coordinate cap before cross-model application or fresh independent assessment. Original cuts/cap/predictions are unchanged; no new engine or frozen evaluation repeat occurred. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/multilane_complete_residence_containment_development.

### 2026-10-08 Native Shared Physical Inputs Assessed

The native input assessment passed eight focused tests. Unique node-chord intersections do not establish physical cut correspondence; the native one-second queue timing does not establish continuous local motion. Next trace original road geometry and link aggregation before native shared-boundary application or fresh independent assessment. Existing baselines and formal emission definitions remain unchanged. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_shared_physical_input_assessment.

### 2026-10-08 Native Geometry Source Located and First Link Assessed

The official native geometry sidecar is available; one complete target record passed its first assessment after seven tests. Its downstream endpoint differs from the native junction coordinate by 5.381013 m. The remaining five records await the existing source transfer. Continue source junction/edge correspondence before shared-boundary application; do not repeat completed simulations or adopt the current OSM/BeST geometry as native history. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_network_geometry_provenance_assessment.

### 2026-10-08 Incremental Native Geometry and Junction Assessment

Five selected source shapes are assessed after three incremental tests; four are new and the first record is retained. A 14.249582 m gap between adjacent shapes must not be silently joined or counted as missing vehicle distance. Converter nodes, shape export and maximum-lane nominal length are separate representations. Continue the existing interrupted archive through its detached recovery, obtain 23851917#0, and diagnose fixed-plane intersections before native spatial application. Existing configuration, categories, sample scale and independent-evaluation requirements are unchanged. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_geometry_incremental_junction_assessment.

### 2026-10-08 Fixed Sections Diagnosed on Recovered Source Polylines

The received boundary-road shapes allow a bounded fixed-section diagnosis without waiting for the missing interior shape. Eight new tests passed; both sections have unique downstream intersections. Entry source/chord cut coordinates differ by 3.559281 m, exit by 0.002378 m; the source cuts lie 0.000546/0.001733 m from the fixed reference anchors under stored coordinates. Preserve the planes and distinguish geometry from native motion. Complete 23851917#0 and junction spatial support before continuous-corridor/residence application; no nominal rescaling or new independent response. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_source_polyline_section_diagnostic.

### 2026-10-08 Six Selected Source Road Records Completed

All six target source road shapes are assessed after only the final pending record was newly measured. Source-road arc sum in native CRS is 589.632110 m versus 615.670000 m nominal length; four adjacency pairs meet and one retains a 14.249582 m gap. Both previously diagnosed boundary intersections remain unchanged. The selected-road dependency is complete without waiting for the entire public archive, but continuous corridor/junction support is not. Next inspect original source junction/lane/connection semantics and model-compatible native progress; no connectors, nominal rescaling or dependent independent/policy response. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_six_road_source_geometry_completion.

### 2026-10-08 Native Junction Representation and Progress Observability

Full source geometry acquisition is complete. The source network omits internal edges, and the inspected native vehicle state/event prefix does not establish continuous physical progress. Existing microscopic internal lanes are a different static path representation, not a native gap correction. Next develop the explicit motion reconstruction/observation contract and known-trajectory allocation validation; no new simulation, independent/policy response or formal accounting change. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_junction_progress_observability_assessment.

### 2026-10-08 Explicit Physical Motion Allocation Contract Validated

Explicit physical-motion allocation passed 10 tests and four analytical cases. Next apply to existing small source-aligned reconstruction records with unresolved portions retained; no native motion recovery, formal accounting change or independent/policy response. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/explicit_physical_motion_allocation_contract.

### 2026-10-09 Reconstructed SUMO Interior Physical Allocation Completed

First-use physical allocation of 811 archived interior steps across 61 selected lane-changing development visits is consistent with earlier residence values (maximum difference 1.78613e-12 s). All 67 lane hops retain unknown spatial distance; whole-path distance is unresolved for every selected visit. Next adapt archived entry/exit temporal support. Native motion, fleet-specific emissions and independent evaluation prerequisites remain unchanged. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_explicit_physical_interior_allocation.

### 2026-10-09 SUMO Endpoint Physical Allocation Completed

The complete boundary-link development assembly is consistent: 122 newly allocated endpoints, 61 reused interiors, nine new tests and unchanged inherited rounding support. All 69 instantaneous spatial hops retain unknown distance. This completes the selected SUMO visit application, not native continuous-motion identification or emission calibration. Next locate already-archived native traversal clocks for an explicit unresolved-motion representation; inspect existing small tables before any additional event extraction. Do not impute continuous native progress. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/sumo_explicit_physical_endpoint_allocation.

### 2026-10-09 Native Clock Inputs Adapted With Unresolved Physical Motion

The native first-use adapter passed eight tests and preserved 2,188 records/36,320 vehicle-s, without providing physical-progress allocation. Current text now distinguishes the preserved 434,301.33 m native nominal extent from physical geometric distance; the earlier extraction remains archived unchanged. Next prepare the source-path, vehicle-cohort and temporal-support contract for native-to-microscopic physical replay; no uniform progress, nominal-distance normalization or dependent formal/independent experiment. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_clock_unresolved_motion_adaptation.

### 2026-10-09 Native-to-Microscopic Replay Input Contract

The source-path, vehicle-population and temporal-support requirements are recorded in SPATIAL_ALLOCATION_DEVELOPMENT_PROTOCOL.md. The existing prefix supplies one selected-road visit and no completed six-link sequence; historical SUMO demand has no supplied source correspondence. Five new tests passed. Next locate archived official-final corridor inputs before bounded extraction or replay. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261008/native_microscopic_replay_input_contract.

### 2026-10-09 Official Terminal Corridor Clock Inventory

The full-observation six-road development inventory is complete: 1,081 records, 268 episodes, 135 ordered six-link event sequences and seven new tests. Next resolve observed directed source paths and side-entry/exit support from these small tables, without another event scan or through-only demand substitution. Native motion, fleet emissions and independent evidence remain outstanding. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/official_final_corridor_clock_inventory.

### 2026-10-09 Observed Native Corridor Path Support

The complete selected-record path partition is preserved: 268 blocks, 46 category/boundary patterns and 17 native directed movements. Five new tests passed; source node/mode support is correct. Next assess microscopic connection and lane-category support for all observed movements and side flows before replay. No new event scan, simulation or formal accounting change. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/observed_native_corridor_path_support.

### 2026-10-09 Observed SUMO Movement Support

Static support is now catalogued for every observed source movement and path. Six of 17 literal-ID pairs have full lane chains; a same-way candidate adds one, without physical acceptance. All 268 blocks remain, including the 237 unresolved under literal-ID paths. Resolve segmentation and the two absent direct literal-ID side turns from existing source geometry before defining replay demand. No new simulation, event scan or policy experiment. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/observed_sumo_movement_support.

### 2026-10-09 Observed Junction Geometry Correspondence

Twelve new side-flow shapes complete the 18-road observed source geometry; five new tests passed and selected-road measurements are reused. Four observed native turns across two approximately 180-degree movements have no direct microscopic connection. Full paired replay requires scientific review of microscopic scenario alignment; do not insert turnarounds, discard these movements or overwrite the existing scene. A source-consistent development scenario, if authorized, must first examine original road and turn evidence and remains separate from formal accounting and independent evaluation. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/observed_junction_geometry_correspondence.

### 2026-10-09 Original Source Turn Support

All 18 observed roads and 17 directed source movements are supported by the original compiled network; 18/18 maximum-lane nominal lengths equal the native definitions. The two missing BeST turnarounds have explicit source declarations. Eleven active-method tests passed. Next assess an isolated source-consistent microscopic scene under the pending scientific review, preserving the existing scene and formal definitions. Full demand replay, physical motion, fleet emissions and independent evaluation are not supplied by static correspondence. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/observed_original_sumo_turn_support.

### 2026-10-09 Original Source Conditional Lane Paths

Original-source conditional lane paths are assessed: 46 patterns/268 blocks have pairwise support, but seven patterns/13 blocks require intra-edge lane repositioning at 23851917#0. Six tests passed. Preserve every block/category and local endpoint. A separately authorized source-consistent scene must examine junction trajectories and these lane changes before full source-demand replay; scenario review remains pending. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/original_source_conditional_lane_path_support.

### 2026-10-09 Source-Consistent Development Scene Constructed

The user-approved separate scene is constructed: 20 context roads, 67 internal lanes, all 17 observed movements and all 54 context lane/control signatures retained. Ten tests passed. Explicit source junction and lane shapes reduce endpoint drift to 0.01 m; two exact-coordinate mismatches and changed nominal lengths remain recorded. Next perform conditional low-demand lane-change/turn checks, retaining all source categories and blocks. No full native-demand replay or formal accounting change; scene authorization is no longer pending. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/source_consistent_scene_geometry.

### 2026-10-09 Conditional Motion Development Completed

All 20 isolated motion trials passed with unchanged routes and no recorded safety events. Static path support now has conditional single-vehicle motion support, not congested or native-trajectory validation. Next assess local endpoint semantics and complete source replay inputs, retaining all 268 blocks and native categories. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/conditional_lane_change_turn_motion.

### 2026-10-09 Local Endpoint Semantics Completed

Four boundaries have source-supported bookkeeping semantics, not microscopic poses. Preserve separate mode departure, accepted traffic entry and endpoint-link clocks. Eight tests passed. Next prepare the complete source replay boundary/time input specification without lane-end substitution, native motion imputation or source-block deletion. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/native_local_endpoint_semantics.

### 2026-10-09 Complete Source Boundary and Time Inputs Specified

The complete observation manifest passed eight tests. Next recover adjacent context-road clocks from existing source records. Microscopic inlet conditions and reduced-domain background demand remain unresolved. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/source_replay_boundary_time_input_specification.

### 2026-10-10 Context Road Clocks Recovered

Adjacent clocks are recovered. Context-only traffic (361 episodes) remains part of the 629-episode surrounding-road inventory. Next assess complete context paths/inlets in the existing scene; full physical replay remains deferred. Record: ../05_experiment_runs/phase7_public_common_emission_development_20261009/context_road_clock_inventory.

### 2026-10-10 Context Path Development

Complete 20-road context paths and observed boundaries are now catalogued. Next repair the candidate's duplicated internal-lane index, retaining the current network as historical evidence, then assess the newly observed source-supported reversal. Requested microscopic inflows, local endpoint poses and joint fleet characteristics remain unresolved; no full-demand replay or policy search starts.

### 2026-10-10 Internal-Lane Reader Correction

The candidate requires no physical reconstruction for the repeated serialized index. Use installed SUMO lane-index semantics; retain the prior helper and network. Five regression tests and four affected-chain probes passed. Next assess 328426193#0 -> -328426193#2 conditionally. Requested inflows, native endpoint poses and joint fleet characteristics still prevent full-demand replay.

### 2026-10-10 New Reversal Development Completed

All four new conditional reversal probes passed. Next assess original-source scene correspondence with the already fixed physical sections and explicit-allocation inputs, without changing boundaries or replaying native demand. Inflow conditions, native endpoint poses and joint fleet attributes remain unresolved.

### 2026-10-10 Original-Source Fixed Sections

Original-source correspondence is complete for five entry and three exit lanes. Recomputed reference-lane nominal cuts differ by -0.9765 m and +1.6282 m from the earlier scene; old nominal positions cannot be transferred. Next develop a conditional complete passage across both fixed sections before attributing section exposure.

### 2026-10-10 Conditional Complete Passage

The first of 135 native path blocks spanning both boundary roads supplied the route before new outputs were observed. Four conditional full passages passed. Explicit linear sample-segment allocation is internally consistent; next compare source-polyline step reconstruction and retain cross-lane ambiguity. Formal accounting, fleet assignment and independent evaluation are unchanged.

### 2026-10-10 Source-Step Motion Comparison

Partial source-polyline allocation retains 404 unresolved intervals across the four new complete passages. Prior sample-linear residence values fall within the partial temporal support, but this is not continuous-motion validation. Next investigate lateral motion and the common internal-lane switch from retained records; full native-demand replay remains paused.

### 2026-10-10 Retained Lateral-Motion Diagnostic

The common internal switch is a same-edge primary-lane change compatible with continuous lateral motion, not evidence requiring an unconnected via-chain jump. Preserve all 404 unresolved intervals. Next obtain posLat, speedLat and change reasons in one isolated truck probe; native-demand replay stays paused.

### 2026-10-10 Targeted Truck Lateral Telemetry

Output-only truck replay preserved physical controls and old-field observations. Telemetry separates keep-right entry carryover from the internal urgent strategic change. Unconditional speed integration fails at terminal position reset. Resolve update order and within-step meaning before extending reconstruction; all 404 unresolved intervals and paused native-demand replay remain unchanged.

### 2026-10-10 Terminal Lateral Completion Reset

The version-matched source applies full-step displacement before completion-position reset. Six tests and the retained truck telemetry support all 1,127 selected endpoint updates, including the previous 0.11 m failure under unconditional integration. This resolves the discrete endpoint explanation, not continuous terminal motion. Proceed with partial conditional allocation only; preserve previous failures, 404 unresolved historical intervals and paused native-demand replay.

### 2026-10-10 Telemetry-Supported Partial Allocation

The retained instrumented truck supports conditional regular-step spatial allocation using recorded longitudinal position and lateral offset, with the existing physical planes and allocator. Eight tests passed; 2.2 of 114 s remain unresolved. The earlier sample-linear residence lies within conditional partial support. Next assess the 14 cross-edge transitions using actual topology and step accounting; keep primary switches/resets unresolved. No historical reclassification, fleet assignment, formal boundary adoption or native-demand replay.

### 2026-10-10 Cross-Edge Conditional Motion

Thirteen regular source transitions support a stated timed-polyline representation without connectors; one lateral carryover and all four primary switches/four completion resets remain unknown. Conditional inside support narrows to [80.328913,81.228913] s, retaining the earlier sample-linear value. Preserve prior allocations and the repaired container-integration failure. Next synthesize the fixed-section development evidence visually; formal geometry/accounting adoption, native-demand replay and independent evaluation remain unchanged.

### 2026-10-10 Fixed-Section Partial-Motion Figure

The fixed-section development evidence is synthesized without new evaluation. Next test partial spatial mass ownership for explicitly supplied emission-rate intervals, reusing existing time allocation and rate-partition methods. Retain unknown ownership rather than zero-fill it. This is an analytic interface study, not a fleet/kernel assignment, native replay, outside eco correction or formal accounting adoption.

### 2026-10-10 Explicit-Rate Partial Spatial Mass

The partial mass interface is analytically established without estimating vehicle emissions. Next reconcile the temporal meaning of retained simulator/kernel rate samples with explicit integration intervals. Keep the frozen-prior response failure, native motion/fleet/hot-cold gaps and paused replay; do not assign rates by residence or proceed to city effects.

### 2026-10-10 Retained Emission Rate Clocks

Source and retained output support a conditional rate-clock contract, not continuous emission recovery. Next obtain paired rate/acceleration observations for one existing hypothetical-passenger complete passage with unchanged geometry, route and dynamics. Verify the actual emitted reference class before use; no class substitution, native replay, revised outside estimator or formal accounting change.

### 2026-10-10 Passenger Rate Telemetry

The one output-only passenger passage establishes paired serialized motion/rate observations without disturbing the retained traffic trajectory. Its actual HBEFA4 category does not match the authorized HBEFA3 reference kernel. Stop dependent spatial mass application pending a choice between a separate explicitly specified HBEFA3 passenger reference experiment and prior HBEFA4 source/model review. Do not modify this passage, infer a native fleet class or adopt formal accounting. Native-demand replay and the adverse frozen outside response remain unchanged.

### 2026-10-10 Explicit HBEFA3 Passenger Reference

The human-confirmed HBEFA3 reference passage resolves the development class mismatch without changing traffic controls or formal accounting. Next perform passenger-specific partial spatial mass allocation using retained telemetry and existing methods, with no simulation, native fleet assignment or transfer of truck motion classifications.

### 2026-10-10 Passenger Partial Spatial Mass

The explicit HBEFA3 passenger now has conditional partial spatial CO2 integration: 195.2065 g inside, 89.2385 g outside, 3.0969 g unlocated over 114.2 s. Next prepare its separate mass/residence figure, not a city-emission or eco-driving effect. No new simulations, policy search or full native-demand replay.

### 2026-10-10 Passenger Spatial Mass Figure

The passenger mass/residence panel is archived separately from the truck panel. Next use retained aggregate supports to compare explicit rate integration with a declared whole-window mean-rate-times-residence comparator. This is a bounded accounting diagnostic, not intervention or independent predictive evidence; paused native-replay dependencies remain unchanged.

### 2026-10-10 Residence-Proportionality Diagnostic

The retained passenger record rules out residence-proportional mean-rate allocation even after allowing unknown ownership. Next review existing native vehicle/type/engine evidence for joint physical, fuel and emission-standard classes, reusing prior audits. Do not assign the hypothetical HBEFA3 class to the native fleet; keep full native replay and intervention searches paused.

### 2026-10-10 Native Joint Class Evidence

Existing native category evidence now covers all 8 retained context categories: 6 explicit fuel declarations, no emission-standard evidence and no identified joint emission class. This is not fleet calibration. Reuse the prior physical-category decision and retain the source category separately; keep public transit and source sampling distinct. Next inventory joint fleet composition and reference-period resources before a consequential scientific choice. No native rate assignment, full replay or intervention search follows from this review. Record: `05_experiment_runs/phase7_public_common_emission_development_20261009/native_joint_emission_class_evidence_review`.

### 2026-10-10 Joint Fleet Resource Inventory

The bounded inventory reuses the retained 2018 active-road survey evidence and distinguishes it from later passenger-car registration stock. It does not resolve numerical joint composition, activity weighting or the project's fleet reference period. Next specify the missing anonymous aggregate data and source coverage before requesting external contact; do not substitute stock weights or multiply marginals. No formal definition or dependent-experiment status changed. Record: `05_experiment_runs/phase7_public_common_emission_development_20261009/external_joint_fleet_resource_inventory`.

### 2026-10-10 Aggregate Fleet Data Request

The targeted Berlin joint-data request is ready for authorized contact, not sent. Obtain sender identity and explicit contact authorization, then assess actual available campaigns and joint dimensions before any population/reference-period decision. Keep compatible licensed factors and transit scope separate; no stock substitution, marginal reconstruction, native assignment or full replay. Record: `05_experiment_runs/phase7_public_common_emission_development_20261009/joint_fleet_aggregate_data_request_specification`.

### 2026-10-11 Parallel Method Development

The external fleet request is not a blanket prerequisite for approved reference-class development. The completed reference-mixture analysis retains the predictor's reduction overstatement across both reference kernels and every uniform mixture, separately in each seed. Next prepare input-only independent site/regime allocation and response-state/error-budget specifications. Do not fit on the examined challenge or restart completed neutral runs. Full native replay and formal city accounting retain their existing dependencies. Evidence: `05_experiment_runs/phase7_public_common_emission_development_20261011/reference_class_mixture_sign_identification`.
