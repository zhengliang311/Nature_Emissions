# 扩展文献精读笔记

状态：A1b 扩展版。已下载开放全文 25 篇，已有本地全文 6 篇，另有 10 篇目前只能取得摘要/元数据或网页内容。本文档的用途不是最终综述文字，而是把每篇文献放进论文证据链里，明确“为什么必须引用、支撑哪条证据链、是否需要全文精读”。

## 证据链编号

| 编号 | 含义 | 对应论文任务 |
|---|---|---|
| C1 | 耦合框架会改变结论 | 证明单独 SUMO、单独 MATSim、顺序耦合、在线边界耦合得到的结论可能不同。 |
| C2 | 有效性域和相边界 | 证明生态驾驶/平滑控制不是全域有效，而是在需求、饱和度、渗透率和瓶颈容量附近出现分区。 |
| C3 | 行为反馈分解 | 证明路线、出发时间、方式选择和诱导需求会重塑城市尺度结果。 |
| C4 | 交通流物理取证 | 证明回火不是黑箱结果，而是头距、放行率、排队、溢出、MFD/拥堵传播等机制。 |
| C5 | 建设性修复 | 证明可以提出 discharge-protected / queue-aware 的低碳控制，而不只是指出失败。 |

## 总体判断

现在不是“只有几篇文章”的状态。可用核心文献已经扩展到 41 条，其中 31 条有本地或外部 PDF，10 条为待机构访问或待 OCR。真正必须写进主文证据链的不是全部 41 条，而是大约 18-22 条；其余用于方法附录、审稿防御和后续实验设计。

优先级建议：

1. 必须全文精读并进入主文：L001-L005, L007-L009, L012-L018, L022-L023, L029-L030。
2. 方法/附录选择性精读：L010-L011, L019-L021, L024-L028, L031。
3. 需要补全文后再决定：L033-L041。
4. 暂不支撑正式论断：L006，除非 OCR 成功。

## 本地已有核心文献

### L001 Wu et al. 2025

为什么必须引用：这是“交通信号控制可以带来大规模减碳”的近期高影响力正面基准。如果我们的论文要说微观低碳控制未必能在城市尺度成立，必须先承认这类研究的贡献，而不是把它当作稻草人。

支撑证据链：C1、C3、C4。它支撑“固定需求/合成 OD + 信号优化 + 排放估计”这条主流路线，也暴露行为闭环不足。

是否需要全文精读：需要。当前已做一读，但写 Introduction 和 Related Work 时还要复核其 OD、路径、排放、城市扩展和局限表述。

深度判断：它是本项目的主要反差对象。主文可以这样使用：在固定需求和信号优化框架下，改善速度、怠速和制动可以产生显著 CO2 收益；但如果 route/mode/departure 和诱导需求不闭环，这个收益不能直接等价为长期城市均衡收益。

### L002 Jayawardana et al. 2025

为什么必须引用：这是动态生态驾驶领域最强的近年城市尺度基准之一，包含 SUMO、深度强化学习、MOVES 衍生排放代理、吞吐/安全约束和大规模交叉口场景。

支撑证据链：C2、C4、C5。它定义了“普通/先进生态驾驶在交叉口尺度能做到什么”，也给我们提供队列、吞吐、安全和 adoption 的指标语言。

是否需要全文精读：必须。尤其要复核其网络分解、ghost intersections、queue constraint、throughput harm 判定、adoption sampling 和 MOVES surrogate。

深度判断：它不是我们的反例，而是最重要的 benchmark。我们的新意应该表述为：即使强生态驾驶方法在微观交叉口和固定需求采样下表现稳健，仍需要测试它进入 MATSim 行为闭环后是否改变路线、出发时间、方式选择和瓶颈装载。

### L003 Li et al. 2025

为什么必须引用：它证明 MATSim 行为反馈不是装饰变量。路线调整、方式转移和出发时间变化可以提高或降低系统韧性。

支撑证据链：C1、C3。

是否需要全文精读：需要。重点读行为干预设置、MATSim scoring/replanning 和跨城市比较，而不是灾害场景本身。

深度判断：这篇给我们的城市行为层背书：没有 MATSim，论文只能说“微观控制在这个固定流量下如何”；有 MATSim，才能问“旅客适应后城市结果是否仍成立”。

### L004 Hu et al. 2026

为什么必须引用：它提供高分辨率城市排放估计的强证据，说明信号、速度变化、车队异质性和 MOVES/MOVES-Matrix 类方法会显著影响排放结果。

支撑证据链：C1、C3、C4。

是否需要全文精读：需要。重点读排放估计框架、信号/速度/车队误差量级、拥堵收费前后观察。

深度判断：它给我们排放方法上的“审稿护城河”。如果我们只用平均速度或总延误推 CO2，会被这类论文挑战；因此后续实验应至少保留 trajectory-to-emission 或 MOVES-like surrogate 的可替换接口。

### L005 V18 internal draft

为什么必须引用：不能作为外部文献引用，但它是机制假设的内部来源。

支撑证据链：C2、C4、C5。

是否需要全文精读：内部需要。需要把草稿概念转成正式机制图和实验量：headway expansion、discharge-rate loss、spillback、MFD hysteresis、patient-zero bottleneck、tau(S)。

深度判断：V18 的贡献是把“生态驾驶减排”和“瓶颈容量损失”放到同一个相图里。正式论文不能直接依赖它，必须用 L014-L018、L022-L023 来外部支撑。

### L006 Chinese review

为什么必须引用：目前不能判断。它可能对中文综述和模型术语有用，但没有可读文本层。

支撑证据链：暂不支撑正式证据链。

是否需要全文精读：需要 OCR 成功后再决定。

深度判断：不要在主文用它支撑任何关键 claim。若时间有限，可先跳过。

## 框架与耦合文献

### L007 MATSim book / User Guide

为什么必须引用：MATSim 的 canonical source。任何关于 agent、plan memory、score、replanning、route/mode/departure/destination choice、QSim 的方法描述都需要它。

支撑证据链：C1、C3。

是否需要全文精读：选择性全文精读。重点是 Introduction、replanning strategies、QSim、multimodal QSim、emissions extension。

深度判断：MATSim 是本项目“行为闭环”的骨架。它的交通流模型为了大规模计算而简化，这正好解释为什么不能只用 MATSim 判断微观排放，也不能只用 SUMO 判断行为均衡。

### L008 Ziemke et al. 2019 Open Berlin Scenario

为什么必须引用：它是 Berlin MATSim 路线的直接文献，涵盖开放数据、合成需求、多方式、全日 agent plans 和 policy-sensitive route/mode/departure-time choice。

支撑证据链：C1、C3，并支撑场景路线决策。

是否需要全文精读：需要。它决定后续是用 Open Berlin / eqasim 路线，还是继续从 SUMO Berlin-Mitte 反推需求。

深度判断：如果论文主场景选择 Berlin，这篇是必须引用。它还能帮我们把“Berlin-Mitte SUMO 子区”与“Berlin 全日 MATSim 行为层”连接成合理叙事。

### L009 Lopez et al. 2018 SUMO

为什么必须引用：SUMO 的标准引用之一，说明微观仿真、信号、车流模型、耦合和公开场景能力。

支撑证据链：C1、C4。

是否需要全文精读：选择性精读。方法章节引用足够，模型细节按需要查 SUMO 文档。

深度判断：SUMO 在本文中的角色是瓶颈/轨迹/排放物理层，不是长期出行行为层。这个边界要写清楚。

### L010 Krajzewicz et al. 2012 SUMO

为什么必须引用：可作为 SUMO 历史和工具链补充引用，但不必作为主文核心。

支撑证据链：C1、C4 方法背景。

是否需要全文精读：不需要，略读即可。

深度判断：用于审稿人希望看到 SUMO 成熟度背景时补充；主文可优先 cite L009。

### L011 Guastella et al. SUMO tutorial

为什么必须引用：不一定必须。它更像复现实操参考，帮助我们规范网络、需求和输出管线。

支撑证据链：方法支持。

是否需要全文精读：不需要，按任务查阅。

深度判断：除非主文写 SUMO 场景搭建流程，否则不建议放进核心参考文献。

### L012 Triebke et al. MATSim-SUMO sequential coupling

为什么必须引用：它直接指出 MATSim 与 SUMO 耦合会遇到网络表示、route choice、traffic dynamics、performance 对齐问题；且 MATSim queue model 与 SUMO car-following 不一致可能导致微观侧严重 gridlock。

支撑证据链：C1、C4。

是否需要全文精读：需要。尤其是 queue model limitations 和 conclusion。

深度判断：这是我们耦合方案的“前人踩坑图”。它说明不能只做一次 MATSim route export 到 SUMO 就宣称耦合完成，必须有边界流量、链路匹配、信号、瓶颈和回传指标。

### L013 Schweizer et al. 2024 hybridPY

为什么必须引用：它明确展示全区域微观仿真计算代价过高，因此需要 meso/micro hybrid；也指出 MATSim links 与 SUMO edges 匹配、route transfer 和 link-level feedback 是未来重点。

支撑证据链：C1、C4。

是否需要全文精读：需要，尤其是 abstract 和 conclusion。

深度判断：这篇支撑我们的架构选择：MATSim 负责大范围 demand and behavior，SUMO 负责小范围 bottleneck and trajectory physics，二者的接口本身就是研究对象。

## 交通流物理与拥堵传播

### L014 Geroliminis and Daganzo 2008 MFD

为什么必须引用：MFD 是网络级相图和 trip-completion rate 的基础。没有它，C2/C4 的“临界区、容量损失、网络效率下降”会缺少交通流理论支点。

支撑证据链：C2、C4。

是否需要全文精读：需要。重点读 Yokohama 实证、聚合后散点收敛、trip completion relation。

深度判断：用它定义我们后续 Phase 1/Phase 2 的 network-level diagnostics：accumulation、mean speed、production/completion rate 和 hysteresis。

### L015 Colak et al. 2016

为什么必须引用：它将城市道路 supply 与 travel demand profile 连接起来，并讨论 route-choice relief 的边界。

支撑证据链：C2、C3。

是否需要全文精读：需要。

深度判断：它给“为什么不能只优化路线/信号/个体轨迹”的宏观背景：拥堵是供需与空间需求共同作用的结果，中等程度的社会最优意识可能产生集体收益，但 route choice 不是万能药。

### L016 Olmos et al. 2018

为什么必须引用：它把城市交通分成 free flow、traffic jam、network collapse，并用临界加载率和恢复时间描述崩塌。

支撑证据链：C2、C4。

是否需要全文精读：必须。重点读 Fig. 1、Fig. 3/4、critical loading rate 和 recovery-time divergence。

深度判断：这是本文“低碳控制相边界”的强理论靠山。我们的实验应报告不只是 CO2，还要报告 recovery time、vehicles in network、jam persistence 和是否跨过 critical threshold。

### L017 Saberi et al. 2020

为什么必须引用：它提出 congestion propagation rate 与 dissipation rate，将拥堵传播转成可估计的宏观动力学。

支撑证据链：C4、C5。

是否需要全文精读：需要。

深度判断：它适合服务“取证图”：如果生态驾驶回火，我们可以问 beta 增大了还是 mu 降低了；如果 discharge-protected 修复有效，应表现为传播减弱或消散恢复。

### L018 Duan et al. 2023

为什么必须引用：它研究 bottleneck emergence、growth、recovery，并说明早期 growth speed 能预测严重拥堵。

支撑证据链：C4、C5。

是否需要全文精读：需要。

深度判断：这篇给 patient-zero bottleneck 追踪提供外部依据。我们的 Phase 1 不应只报告总排放，而要追踪哪个瓶颈先被平滑策略触发、增长速度是否变大、恢复是否变慢。

### L019 Treiber et al. 2000

为什么必须引用：IDM 和拥堵状态基础文献。若 SUMO 设置采用 IDM/类 IDM car-following，必须引用或至少理解。

支撑证据链：C4。

是否需要全文精读：选择性精读。重点是模型、headway、拥堵态和 stop-and-go。

深度判断：它不是论文故事核心，但它支撑“微观跟驰参数改变会改变宏观拥堵态”。

### L020 Kesting et al. 2008

为什么必须引用：它说明自动纵向控制可以影响 dynamic capacity 和拥堵避免。这与我们担心的“平滑导致放行率下降”形成正反对照。

支撑证据链：C4、C5。

是否需要全文精读：选择性精读。

深度判断：不要把所有自动控制都写成负面。Kesting 的重要性在于提醒我们：好的纵向控制应保护容量和稳定性；坏的过度平滑才可能牺牲放行。

### L021 Duranton and Turner 2011

为什么必须引用：诱导需求经典证据。城市尺度改善若降低出行成本，长期可能引入更多 VKT。

支撑证据链：C3。

是否需要全文精读：概念性选择精读。

深度判断：它用于 Introduction 的行为反馈背景，而不是直接证明生态驾驶回火。谨慎使用，避免把高速道路扩容结论硬套到交叉口控制。

## 生态驾驶、队列与建设性修复

### L022 Yang et al. 2020

为什么必须引用：它同时涉及多信号、SPaT、queue information、MPR、demand、offset、spacing 和 over-saturated rolling queues，是最贴近我们机制的生态驾驶文献之一。

支撑证据链：C2、C4、C5。

是否需要全文精读：必须。

深度判断：关键不是它报告最高 13% 左右的 fuel savings，而是它指出过饱和时 rolling queues 会破坏队列预测和优化速度建议。这正是我们 Phase 1 要验证/扩大到城市行为闭环的边界。

### L023 Dong et al. queue discharge eco-approach

为什么必须引用：它明确把 queue discharge prediction 放进 eco-approach 控制框架，证明队列放行不是可忽略扰动。

支撑证据链：C4、C5。

是否需要全文精读：需要，尤其是 queue prediction 对性能影响。

深度判断：它支持 constructive fix：我们的改进策略不能只是“少加速”，而要把 discharge window、队列消散时间和安全跟驰约束纳入控制。

### L024 Simoni et al. congestion pricing with AVs

为什么必须引用：不是主文必须，但它展示 MATSim 能处理技术变化下的 departure time、route、mode、activity 反馈。

支撑证据链：C3。

是否需要全文精读：选择性。

深度判断：可放在后续政策拓展或 supplement 中，说明低碳控制之外还可以用定价/预算回馈管理诱导需求。

### L025 Cascetta and Montanino 2022

为什么必须引用：不是当前 Phase 1 必须。它可支持后续多目标政策修复：效率、环境、接受度、公平。

支撑证据链：C3、C5。

是否需要全文精读：选择性。

深度判断：如果未来把 constructive fix 从车辆控制扩展到 trip pricing，这篇才进入主文。

## 排放模型与实现文献

### L026 EPA MOVES2004 Energy and Emission Inputs

为什么必须引用：MOVES/VSP operating-mode 方法的技术基础之一。

支撑证据链：C4。

是否需要全文精读：选择性方法精读。

深度判断：用于追溯 VSP/OpMode 逻辑，不宜作为最新排放因子源。

### L027 EPA MOVES4 GHG and Energy Rates

为什么必须引用：如果采用 MOVES4 或 Hu et al. 的 MOVES4/MOVES-Matrix 路线，这是主技术报告。

支撑证据链：C4。

是否需要全文精读：选择性方法精读。

深度判断：它说明 energy and GHG rates 如何按 fuel type、regulatory class、model year、process 和 operating mode 组织。后续代码要尽量保留这些维度或明确简化。

### L028 EPA MOVES5 GHG and Energy Rates

为什么必须引用：它是目前已下载的较新 EPA 技术备份。

支撑证据链：C4。

是否需要全文精读：选择性。

深度判断：若论文实际模型不是 MOVES5，不要为了“最新”而主引用 MOVES5；可在方法选择说明中提到当前 EPA 版本背景。

### L029 MOVESTAR

为什么必须引用：它把 MOVES 思路轻量化到二秒级/逐秒速度输入，便于和微观仿真器集成。

支撑证据链：C4、C5。

是否需要全文精读：选择性，但如果采用它则必须精读。

深度判断：它是现实实现候选：比官方 MOVES 易集成，比纯平均速度模型可信。局限是它未必覆盖所有需要的车队/地区/污染物维度。

### L030 NeuralMOVES

为什么必须引用：它是近期 MOVES surrogate，强调毫秒级、可微、微观控制可用。

支撑证据链：C4、C5。

是否需要全文精读：如果采用 surrogate emissions，必须精读。

深度判断：它很适合我们的 scale 问题，但要写清 caveat：当前版本主要是 running CO2，不覆盖 NOx/PM/start emissions 等所有过程。

### L031 CMEM User Guide

为什么必须引用：可作为 modal emissions 的经典背景，不一定是主模型。

支撑证据链：C4。

是否需要全文精读：选择性。

深度判断：CMEM 的意义是证明“逐秒轨迹很重要”不是 MOVES 独有观点。若最终用 MOVES surrogate，CMEM 可作背景对照。

## 待补全文或元数据文献

### L032 USDOT Eco-Approach and Eco-Departure Planning Study

为什么必须引用：不一定必须，但它是生态接近/离开技术的大型综述和项目报告，包含大量早期 field/simulation 文献线索。

支撑证据链：C2、C5。

是否需要全文精读：如引用则选择性精读。

深度判断：网页可读但命令行下载被拒。它适合作为文献地图，不适合作为主证据压舱石。

### L033 Mintsis et al. 2020 systematic review

为什么必须引用：动态生态驾驶近信号交叉口的系统综述，主文 Related Work 很难绕开。

支撑证据链：C2、C5。

是否需要全文精读：需要，但目前没有全文。

深度判断：必须通过学校/图书馆/作者渠道补全文。拿到全文后重点提取研究分类、未来方向、是否讨论 mixed traffic、队列和过饱和。

### L034 Mintsis et al. 2024 advisory versus automated dynamic eco-driving

为什么必须引用：如果讨论 near-term deployment，它区分 advisory 和 automated eco-driving，非常相关。

支撑证据链：C2、C5。

是否需要全文精读：如果写 adoption/部署，则需要。

深度判断：当前只是摘要级信息。不要在主文使用超过摘要能支持的细节。

### L035 Liu et al. 2019 MOVES-Matrix

为什么必须引用：如果采用 MOVES-Matrix 或引用 Hu et al. 的高速 lookup 逻辑，这篇是方法源头。

支撑证据链：C4。

是否需要全文精读：方法使用时必须。

深度判断：出版方下载被 Cloudflare/访问限制挡住。下一步应通过机构访问补 PDF；在此之前可记录 DOI 和 ORNL 元数据。

### L036 Rakha et al. 2004 VT-Micro

为什么必须引用：经典 microscopic speed/acceleration emission model，生态驾驶文献常作为基础。

支撑证据链：C4。

是否需要全文精读：若进行排放模型比较则需要。

深度判断：目前不建议作为主排放路线，除非我们要和 MOVES/MOVESTAR/NeuralMOVES 做敏感性对照。

### L037 Daganzo 2007 Urban gridlock

为什么必须引用：如果理论部分深入 gridlock mitigation，需要补。

支撑证据链：C2、C4。

是否需要全文精读：选择性。

深度判断：L016 和 L014 已足够支撑第一版机制；L037 是理论加厚层。

### L038 Saeedmanesh and Geroliminis 2017

为什么必须引用：动态拥堵聚类和传播分区，可帮助定位回火的空间区域。

支撑证据链：C4、C5。

是否需要全文精读：如果我们做 spatial cluster/pocket 分析则需要。

深度判断：这篇适合 Phase 2/3 的城市网络诊断；Phase 1 SUMO micro 可以先不强依赖。

### L039 Mahmassani et al. 2013

为什么必须引用：城市 gridlock 动力学基础文献，常被后续拥堵传播文章引用。

支撑证据链：C2、C4。

是否需要全文精读：选择性。

深度判断：用于补充 older gridlock theory。第一版主文可先用 L014-L018。

### L040 Qian 2013 queue discharge eco-driving

为什么必须引用：它的摘要已经几乎直指我们的核心问题：gentle acceleration 在 queue discharge 过程中是否损害 traffic flow 和系统 fuel economy。

支撑证据链：C2、C4、C5。

是否需要全文精读：高优先级需要。

深度判断：这是待补全文中最值得追的文献之一。它可能直接给“生态驾驶回火”提供前史，不应只停留在摘要。

### L041 Chen et al. 2014

为什么必须引用：早期 signalized-intersection eco-driving optimization，使用 queue discharge time 和 MOVES。

支撑证据链：C2、C5。

是否需要全文精读：选择性。

深度判断：适合作为 queue-aware eco-driving 的早期 peer-reviewed predecessor。如果 L040 无法取得全文，这篇可作为替代背景。

## 下一步建议

1. 先把 L001-L005、L007-L009、L012-L018、L022-L023、L029-L030 标为主文核心阅读集。
2. 为每条证据链做一张小表：claim、supporting papers、our experiment that closes the gap、expected figure。
3. 同步补全文：L033、L035、L040 优先级最高。
4. 进入机制图之前，先画一版“固定需求微观收益 -> 瓶颈容量损失 -> 行为重分配 -> 城市排放净效应”的因果图。
