# 三个核心结果的证据与推断记录

## 2026-12-04 Current Claim Map

- R1: paired original-controller versus no-control local/F/R/A mass and service effects; representative complete comparisons remain required.
- R2: mechanism-informed predictions made before independent adaptive responses, with information-matched baselines and uncertainty. Current input checks do not establish predictive success.
- R3: one mechanism-guided correction, independently compared with original/no-control; report incremental improvement and net benefit separately, including null/adverse outcomes and applicability. No deployment-selection or policy-value claim is required.
- Existing favorable, adverse and unresolved evidence retains its original scope. Finite-cohort protection reduced an emissions penalty but did not establish net reduction or pure mediation; implementation/source repairs do not establish R1-R3. Unknown independent provenance remains unknown.

The2026-12-04master/protocol and five-figure panel mapping supersede earlier deployment wording below. Source files, numerical results and failed attempts are untouched.

## 2026-11-09 已验证进展与下一步

本节更新下方历史记录的当前用途与未完成项；原始正向、中性和不利结果均保留。首篇仍围绕局部控制的系统效应、适应前预测及等资源联合部署。

### 已保存的可用结果

- **机制发现。**九次1,600辆完整有限车队对照中，放行保护在三个配对seed均减轻增排和服务代价；相对human的热CO2均值增量由1.347940%降为0.335500%，但两处理仍增排。沿用历史节完整数值和来源，作为Fig.3机制开发素材，不追加seed或追求有利符号。主文Results草稿已补入对应专业表述，原稿另存。
- **完整车队的短窗共享执行已通过。**采用共同方向性出入口规则的62,415辆、49,006人、452,773源腿诊断从源钟0实际运行至1,800秒，完成3,600步；原生、终端分析及精确汇合均实际exit0。窗口内3,028次已发生公交停靠与原生记录全部配对，未配对数0。224,694,000个车辆时间区间的热排放覆盖完整，未知区间0、异常步0，窗口合计3,150,154.1690778094 g。原生XML补齐1,773个getter不可用区间，不用假定怠速，不重复累计原生总量。
- **原受阻交换在共享背景中实际完成。**同一停车点的出库车与容量预留入库车均在1,021.5秒观察到跨越，旧出库配额保留至实际并入道路。两车在同一0.5秒观察步完成，不推断步内先后。前次止于1,436秒的失败轨迹、异常区间及原因分析原样保留，不与成功轨迹拼接。既有两车验证及12项共享检查继续复用。
- **源输入与写作准备已精确汇合。**8个完整人员分片恰好覆盖49,006人/452,773腿，无重复源腿身份。固定走廊有85条直接绑定私家乘用车的源计划候选腿，最早名义出发为12,603秒（03:30:03），1,800秒前名义候选数0。该筛选未枚举运行时分配的ride接客空驶、载客及返库路径，不能作为全控制车队最早暴露或完整暴露清单；仍不是实际到达或合法MPC输入。前瞻R2/R3评价规则已写入既有确认性说明，未打开留出响应，未新增独立评价资格。
- **既有已接受结果继续保留。**0-120秒的14,979,600区间核算已闭合（8个同车同时间XML区间补齐，总量14,965.897730002347 g）；小型联合单元22完成/1未服务/7后续未执行/0未判定及2,116次停靠吻合；62,415辆源零初态和既有函数级性能比较均按原来源使用。未服务不改写为完成，函数计时不称全程加速。

- **排放准备函数的有界计算改进。**同一已结束区间的62,415辆完整角色逐字段一致，12项定向案例通过；九次交替计时中，包含控制输入构建的准备函数中位耗时为原实现0.228162秒、候选实现0.205796秒。只更改角色构建和固定域归属检查，未改交通、服务指令或排放率/累计方法。候选实现可供下一已定义执行单元采用。这不是完整轨迹加速、独立seed或控制效果。这份私家乘用车源计划清单至06:00有6条名义候选腿，不含完整运行时ride暴露；仍需实际暴露验证。`phase7_accounting_prepare_cost_and_exposure_20261109/FINAL_PREPARATION_COMPLETION.json`保存四路实际回执与精确汇合。

本轮最终来源：`05_experiment_runs/phase7_directional_full_cohort_1800s_20261109/FINAL_CAMPAIGN_RESULT.json`；其引用的`analysis/attempt_1/FINAL_1800S_RESULT.json`及`parallel_analysis/attempt_1/RESULT.json`分别保存实际运行/核算和源输入/设计/写作汇合。旧失败来源仍为`phase7_full_cohort_1800s_diagnostic_20261108/analysis/attempt_1/FINAL_1800S_RESULT.json`，原因见`phase7_bus_terminal_block_diagnosis_20261108/FINAL_BUS_BLOCK_RESULT.json`。120秒修正见`phase7_emission_reconciliation_diagnosis_20261108/repair/attempt_1/FINAL_RECONCILIATION_RESULT.json`，两车修复见`phase7_directional_portal_repair_20261109/FINAL_DIRECTIONAL_REPAIR_RESULT.json`；以上均位于`05_experiment_runs/`。

### 限制

该短窗源腿分区为42完成、0未服务、0后续未执行、452,731尚未判定；总数和身份完整，但窗外腿不是452,731个失败重跑任务。本轮采集器仅接收道路行驶阶段（phase=road），该范围内有效记录0；接驳/停靠状态未被这项数量枚举。无控制基准未调用生态驾驶优化器或下发生态驾驶速度建议，共享交通服务指令仍按共同模型执行。完整共同human、两个控制器交通有效性、A、T115、独立R2和直接联合R3仍未完成，独立评价资格0。参考车队与停车是条件模型，非实测柏林车队/停车供给；三seed不提供总体显著性或纯容量中介识别。

### 主线下一步

不再重复已通过的1,800秒诊断。实测原生墙钟7,043.188秒；按早窗平均成本线性外推至12,603秒约需13.7小时，至246,600秒保守源日程包络加21,600秒清理期约需12.1天/轨迹。这只是早窗线性成本估算，不是后续运行时保证。现有阶段耗时表显示原生步进之外，逐车排放与私家车观察也占用显著时间；嵌套计时不能相加。

单一计算热点的有界改进已经完成，到此收口；保留候选实现及精确等价性记录，不继续一般性能扫描，也不以函数计时推定全程预算已解决。

当前关键路径是固定开发走廊的无生态控制基准与两个既定MPC的交通验证：沿用100m局部范围、0.5秒步长、原信号规则、源钟、车队和共享服务；明确同一装备名单，覆盖实际到达的私家乘用车及运行时分配的ride服务车辆。记录适用状态下的实际观测、预设决策/求解、指令和退出恢复，不以有利排放或放行不降作为通过条件。先完成输入绑定、有限运行范围与资源预算定义，再运行最小可解释比较，不直接派发27条轨迹；03:30:03及06:00的源计划统计不能决定全车队实际暴露边界。

可并行准备F/R/A的共同初始计划、既有选择权限、交通时间/费用反馈、未服务结局及统一排放接口，复用已通过的RDM权限证据，不新增城市功能或重跑历史权限网格。完整参考活动按源日程与结局终止定义，不用短窗结果代替完整系统效应。并行整理既有机制结果与Methods。独立输入212单元预留已结束，仅补拟评价完整地点/相互作用走廊所缺的使用历史和外部验证依据；缺少可行动输入时等待，不重复目录调查或读取留出适应响应。

随后按共同human与两控制器有效性 -> 一走廊匹配F/R/A -> 代表性/机制哨点 -> 独立R2及等资源直接联合R3推进；确认性重复数由开发方差和事前精度确定。长计算通过Scheduleurm按独立情景、seed、完整走廊及离线分析分片；同一共享交通不能按车辆或时间切成独立实验。本次完成既有单元分析和记录，不提交新仿真。

## 2026-11-06 可复用的已验证进展

本节用于后续组织写作，区分科学发现、方法可执行性和计算性能。原始正向、中性、不利及未完成结果均保留；以下来源采用已经完成的汇合结果，不重做历史实验。当前首篇仍按R1效应、R2解释与独立预测、R3等资源联合部署及五图组织。

### 已验证内容与用途

- **机制发现：放行保护减轻代价。**有限初始在网车队中，三条件各三配对seed、每次1,600辆均完成，初始插入等待和末端残余为零。相对human，加速度限制的热CO2平均增加1.347940%（44.252169 kg）；加入放行保护后平均增加0.335500%（11.011565 kg）。三个seed中保护均缓解增排及服务代价。旅行时间增量由18,197.333降至3,875.500 vehicle-s，停止线t95增量由8.419157降至2.086057 s。用途：Fig.3机制开发结果，支持同时考察车辆轨迹与通行服务；完整比较及不利human差值同时呈现。
- **联合活动与服务实现。**4人、30源腿、6,427辆的条件联合单元正确终止，22腿完成、1腿未服务、7腿后续未执行、0腿未判定；2,116/2,116次公交停靠与原生记录吻合。用途：Methods与补充材料中的活动结局和服务一致性检验。
- **完整参考初态。**49,006人、452,773源腿所对应的62,415辆实体完成源钟0初始化；1秒保留库存验证的124,830个车辆时间区间均有排放观测。原车型、speedFactor、路线、停靠、信号及随机数状态保留。用途：Methods中的共同物理参考情景初始化依据。
- **全车队短时执行。**120秒、240步共享诊断正常结束，原生XML闭合，源腿分区精确，13次已发生公交停靠吻合，无记录的交通异常。用途：执行及共同核算方法的短时验证；缺失排放另列于下。
- **计算优化。**单次复制的角色构造在62,415辆的保留帧上逐字段一致；9次交替计时的中位耗时由0.146440降至0.065519秒，相关7项检查通过。用途：复现材料中的执行效率；候选优化尚未合入原生交通运行。

### 限制与尚缺证据

有限车队两处理均未低于human；三配对seed只支持描述性比较，保护同时改变轨迹，不能归为纯容量中介。累计停止线通过时间不是饱和容量。小型联合单元的正确终止不等于全部需求完成；完整初态与120秒运行不等于完整human。120秒记录仍有8个源端区间、4 vehicle-s排放未知，不能从旧tripinfo恢复；原生排放输出方案尚需实际接入验证。候选优化仅测角色构造，不代表整个主循环或全日加速。现有轨迹没有固定控制走廊的有效求解输入，真实MPC调用仍为0。完整共同human、两控制器原生有效性、A、T115及独立R1-R3证据仍缺，独立评价资格为0。

### 原始来源

- 机制：`05_experiment_runs/phase7_public_common_emission_development_20261011/finite_on_network_cohort_controlled_contrast/spacing_7p01m_20261013/analysis/comparison_summary.json`与`paired_seed_effects.csv`。
- 小型联合：`05_experiment_runs/phase7_terminal_stock_and_unserved_resolution_20261019/analysis/attempt_1/FINAL_RETRY_RESULT.json`。
- 初态：`05_experiment_runs/phase7_full_reference_source_zero_20261020/analysis/attempt_1/FINAL_FULL_INITIALIZATION_RESULT.json`。
- 短时执行：`05_experiment_runs/phase7_executor_stage_timing_20261105/analysis/attempt_1/FINAL_STAGE_RESULT.json`。
- 优化与缺口：`05_experiment_runs/phase7_source_observation_and_executor_optimization_20261106/join/attempt_1/RESULT.json`及该单元三路`RESULT.json`；t30318-t30321实际退出均为0。旧失败轨迹没有参与拼接。

### 最近推进顺序

并行准备三路：原生源端排放观测及同车同时间区间汇合；单次复制优化集成并保持事件顺序及输出一致；固定控制走廊的真实状态与调用成本采集接口。随后另行定义一个保留完整人车、源钟、信号和共享服务的1800秒诊断；控制器求解只使用实际支持的输入。短时诊断通过后，按实测后续时段资源代价确定完整human预算，再验证两控制并进入匹配F/R/A。独立地点准备仅在能解除实际输入依赖时进行，不读取留出响应。本次仅保存证据及推进建议，不提交新仿真。

## 2026-10-13 First-Paper Inference Scope

R1-R3 now refer to the user-approved first paper on fixed-policy local eco-driving: cross-scale effects, micro-informed prospective prediction and equal-resource deployment. The current master plan, protocol and five-figure storyboard govern over historical policy/phase-transition requirements below. R1 still needs credible whole-system contrasts; R2 requires untouched whole-site/corridor responses; R3 requires direct joint evaluation of uniform, local-benefit and predicted-system-benefit selections. These outcomes remain unestablished.

Policy-only/joint interaction and trip-wide/hybrid co-design belong to the later paper. No favorable sign, phase transition, successful targeting or Nature-family acceptance is a scientific completion criterion. The subsequently authorized 7.01 m finite-cohort initialization and its completed comparison are recorded above; the original failed 7 m case remains preserved. The formal city endpoint is unchanged.

以下为2026-10-04历史记录。内部研究组织材料；文稿草案位于`07_manuscript_materials/MAIN_TEXT_RESULTS_DRAFT_V1.md`，不把本记录的执行状态写入论文叙事。

## 当前判断

现有证据能够支持固定路线排放边界差异、轨迹聚合的差值误差，以及受控条件下起步服务、后部headway和源等待的不同响应。尚不能支持已校准城市净减排、独立收益有效域预测或等资源部署优势。五条证据链分别为跨尺度策略评价、独立预测和部署决策提供比较与解释，而不是五个独立故事。

## R1：跨尺度策略评价

**C1 耦合与评价结论。**估计量是相同车队、评价周期和政策下，固定需求与适应需求的城市kg CO2差，以及不同策略的排序差`D_F`和`D_A`。对比MATSim-only、单向微观评估和迭代外循环，使用共同排放核算器。四次固定路线试验已经支持局部与全路径排放方向可以不同；同模型平均速度近似也改变处理差值。但这些结果没有城市需求适应，不能证明城市策略排序反转。历史九候选与B1/B2/B3的百分比结果作为开发来源保留。主图为Fig.2，软件/核算方法见Fig.1及补充材料。

**C3 行为来源。**估计量为每个选择集合内配对human/control的城市质量差`v(A)`，以及完整八组合的Shapley贡献和路线-方式等交互。八种组合均有3it实际限制证据，包括重复方式道路路径变体为零的R0D0M1与R0D1M1；最后一项52,263人完整、85,969个保存计划均无违反。计划比较证明选择限制是否成立，不是排放贡献。原多备选输入使旧B1/B2仍可能改变既有方式和时间选择，不能从B3减B2识别纯mode贡献。正式效应需要匹配校准基线及全部配对排放结果。主图为Fig.5，服务于R1而非另立城市反弹故事。

## R2：机制解释与独立有效域预测

**C4 物理机制。**九次受控运行以同一请求、车道、信号、其他驾驶参数及透明下游比较加速度限制和局部恢复。每次1,600辆全部完成；限制组在网CO2下降但初始放行与源等待变差，后部headway略短仍伴随G内通过减少。保护缓解服务损失，未完全恢复human服务。此证据支持区分起步、后部服务、实际绿灯、接收能力和研究边界。不能单凭后部headway换算真实容量，也不能把未模拟源等待敏感性称实测城市反转。主图为Fig.3。

**C2 有效域与交通状态。**环境效果边界定义为共同质量口径的`F(c,p,s,rho,g)=0`。独立预测只使用允许的基线信息和开发响应；micro-informed任务可另用评价地点固定需求的微观结果，但不能使用其已适应城市结果。对完整未见地点/相连走廊预测城市效应和边界，并与线性外推及简单经验模型比较误差、区间覆盖和未定近零效应。历史政策种子过零、受控源等待阈值及MFD式局部图都不是这项预测的完成证据。严格交通相变另依赖加载/卸载、扰动恢复和相同需求下的不同初态；排放过零不等于相变。主图为Fig.4，并由Fig.3机制解释支撑。

## R3：条件部署的决策价值

**C5 部署方案。**比较同一基线装备预算的均匀与位置/交通状态定向部署；同时比较eco-only、policy-only和联合措施的城市kg CO2、成本和可达性。部署选择使用评价响应出现前的信息，并直接评价选定方案；观察结果后的最优选点仅作理想上界。现实收费、停车、公共交通改善等采用校准的成本/供给变量，不以方式创新搜索频率代替政策力度。现有guard、效用偏移和outside-intensity扫描提供开发线索，尚无独立等资源部署效应。主图为Fig.6；城市收益保留不是预定结果。

## 已完成材料的来源

共同目录：`05_experiment_runs/phase7_accounting_interface_60333313_20261004`。

- 固定路线质量差：`boundary_reconciliation/reconciled_paired_differences.csv`；逐运行闭合：`boundary_reconciliation/reconciled_mass_checks.csv`。根目录的原始快照表保留为历史输入，文稿及核算图采用对齐后的表。
- 平均速度差值误差：`kinematic_coarsening/paired_kinematic_coarsening.csv`；绝对总量比较：`mean_speed_coarsening/run_mean_speed_comparison.csv`；加/减速分解：`kinematic_coarsening/acceleration_states`。
- 受控配对效应：`controlled_acceleration_intervention_summary/paired_seed_effects.csv`；逐阶段：`matched_green_episode_effects.csv`；完整条件和窗口：`controlled_acceleration_intervention_protocol.json`。
- 源边界敏感性：`controlled_acceleration_intervention_summary/source_backlog_definition.json`与`source_backlog_break_even.csv`。
- 正式理论定义：`07_manuscript_materials/THEORY_OPERATIONAL_DEFINITIONS.md`。实际软件限制、失败实现和未匹配需求保留在`ACCOUNTING_INTERFACE_EXECUTION_RECORD.md`及各运行目录，不加入Results。

## 关键缺口与决策

官方校准配置与项目方式常数不同，已准备输出配置的重复使用还追加了两套策略。用户已选择完整官方基线重建：以公开013终点的完整配置及匹配输入继续中性运行，而非复现未公开的011起始计划和全部校准历史。零迭代输出配置与两seed稳定性仍待实际验证；现有100it项目诊断不能解除这一差异。全背景仍有一条直接掉头缺少SUMO连接，构建记录`no-turnarounds=true`不证明现实转向规则；真实流量、车型及0.01采样/容量尺度未匹配。完整城市清单、配对行为效应、未见地点预测、等资源部署和最终主图仍待完成。因此当前英文草案只包含有直接数量来源的局部与受控结果，未填充其余主题的预期结论。
