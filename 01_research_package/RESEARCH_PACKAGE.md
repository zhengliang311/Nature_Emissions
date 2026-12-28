# MATSim-SUMO 双向耦合的城市交通减排研究包

## 2026-10-04 研究组织更新

现行研究以 `02_execution_plan/NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md`、`03_experiment_design/CONFIRMATORY_EXPERIMENT_PROTOCOL.md` 和 `07_manuscript_materials/THEORY_OPERATIONAL_DEFINITIONS.md` 为准。

保留单瓶颈、Open Berlin全域census、多瓶颈代表面板及覆盖扩展。理论重点是容量损失相对基线余量的预测、固定需求与适应需求的反事实差分、覆盖-渗透-政策的隐式有效域。排放符号边界与交通动力学相变分别检验。八类human/trip-wide/local/hybrid结构全部保留，负排放收益或容量下降样本不因结果方向被排除。

政策采用human、eco、policy-only、eco+policy四组，区分整体减排与生态控制附加收益。可投稿正文和SI使用领域科学表述；内部版本、任务和审批语言留在执行/复现档案。

### 中心命题与结果组织

待检验命题：城市生态驾驶的减排价值取决于局部排放改善、交通容量余量与城市行为适应之间的关系；这种关系能否预测收益保留的条件，并指导空间与交通状态匹配的部署，是本研究的核心问题。

主文组织为三个结果主题：R1跨尺度策略评价，检验局部/城市效果及策略排序；R2收益有效域预测，用物理与行为变量预测独立地点；R3条件部署决策，在相同资源下比较uniform/targeted并识别政策附加收益。C1/C3主要支撑R1，C2/C4主要支撑R2，C5及C2/C3支撑R3。

执行优先级为统一可信核算、机制干预、独立预测、部署决策。开发样本和独立地点分开；预测输入只使用决策时可获得的信息。先做新地点SUMO再预测城市响应属于micro-informed，不等于无需局部仿真的transfer-only。大规模部署搜索后置，历史策略、三层瓶颈选择和正负结果继续保留。

排序反转、相变、预测优越性、targeted优势均为可被否定的假设。论文不以预设这些结论成立为完成条件，严格相变也不是主文必须获得的发现。

## 历史研究记录

> 2026-08-10 总控说明：本研究包保留历史理论形成过程；后续可检验主张、实验顺序和
> 投稿门槛以 `02_execution_plan/NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md`
> 为准。最终结论不预设 discharge protection 或 demand management 在所有情景下
> 都是必要条件，而是估计它们在不同压力、渗透率、瓶颈覆盖和行为弹性下何时必要，
> 以及实现城市收益保留的最小组合边界。文中旧的“只有……才……”表述应理解为待检验
> 机制假设，而不是已经成立的普适定论。


## 0. 一句话定位

本研究不再问“生态驾驶、自适应信号或自动驾驶平滑控制能减多少排放”，而是问：

**当城市居民会重新选择路线、出发时间、交通方式和目的地可达性时，局部微观低碳控制的收益是否仍能稳定转化为城市级减排；如果不能，它在什么交通状态、路网结构和行为弹性下反而会增排？**

Nature 主线不应写成“比较各种生态驾驶算法谁最好”，也不应只写成“微观收益能否在城市级放大”。更准确的主线是：

**在什么物理机制和行为反馈条件下，微观低碳收益会被保留、放大、削弱或反转。**

因此，本文的核心贡献是跨尺度机制和部署边界：低碳/生态驾驶的微观排放收益不能线性外推到城市尺度。它受到车辆层平滑收益、瓶颈层放行能力损失、城市层行为反馈共同控制。只有在保护瓶颈 discharge 并约束 induced demand / route side effects 的条件下，微观收益才可能在城市级被保留或放大。

建议主标题：

**When eco-driving backfires: capacity-smoothness trade-offs in adaptive urban transport systems**

建议中文标题：

**低碳驾驶何时反噬：城市自适应交通系统中的通行能力-平滑性权衡**

目标期刊优先级：

1. Nature Sustainability
2. Nature Communications
3. Nature Cities
4. Science Advances

直接冲 Nature 主刊需要更强全球外推、真实城市多地验证和更广泛的社会-气候机制。

## 1. 文献提炼

### 1.1 Nature 系列近期交通减排文章的共同范式

近几年 Nature 系列交通方向有一个很清楚的审稿偏好：不是单纯算法性能，而是把 **城市级数据、微观机制、可推广规律和政策含义** 连成一个故事。

代表性文章的逻辑如下。

| 文献 | 核心贡献 | 可借鉴之处 | 关键不足 |
|---|---|---|---|
| Wu et al., Nature Communications 2025, Big-data empowered traffic signal control could reduce urban carbon emission | 在中国 100 个拥堵城市评估自适应信号，峰时出行时间下降 11%，非峰时下降 8%，年减排 31.73 Mt CO2 | 大规模城市比较、成本收益、信号控制与排放结合 | 需求多为合成 OD，缺少 agent 行为适应、诱导需求和方式转移闭环 |
| Hu et al., Nature Sustainability 2026, Ubiquitous data-driven framework for traffic emission estimation and policy evaluation | 用交通摄像头和手机 OD 数据估计曼哈顿高分辨率排放，发现忽略信号、速度和车队结构会导致 -49% 至 +25% 偏差；拥堵收费 8 周后减排 16-22% | 高分辨率排放估计、真实政策评估、摄像头和手机数据融合 | 更像观测估计框架，不是行为仿真闭环，难以回答反事实策略的长期适应 |
| Jayawardana et al. 2025, Mitigating metropolitan carbon emissions with dynamic eco-driving at scale | 在 6,011 个信号交叉口和约百万场景中评估 eco-driving，发现交叉口 CO2 可降 11-22%，10% 渗透率获得 25-50% 总收益 | 大规模微观情景、eco-driving 影响评估、交叉口级 Pareto 部署 | 优化和评估多在交叉口微观层，城市级需求、方式和路径反馈较弱 |
| Li et al., Nature Sustainability 2025, Adaptive capacity for multimodal transport network resilience to extreme floods | 用 MATSim 建立多方式交通韧性模型，揭示洪水下 mode shift 与网络密度、可行出行之间的规律 | MATSim 作为城市级行为适应平台，强调模式转换和韧性规律 | 没有进入车道、交叉口、信号、排队和微观轨迹排放 |
| V18.pdf | 提出 AV/eco-driving 的平滑行为可能增加车头时距、削弱瓶颈放行能力，引发 capacity-smoothness trade-off 和系统分叉 | 机制尖锐，有 Nature 故事潜力：低碳技术可能失效甚至反噬 | 需要更强理论闭环、跨尺度仿真验证和城市行为反馈 |

### 1.2 可发表空白

现有研究的断层是：

**微观研究证明了“平滑驾驶、少怠速、少急加减速”可以减排；城市级研究证明了信号控制、拥堵收费、方式转移可以减排。但二者之间缺少闭环：微观控制改变局部容量和延误，城市居民又会重新学习并改变全局需求分布。**

因此，核心科学空白是：

**局部低碳控制的微观收益，在自适应城市交通系统中是否具有稳定的宏观可加性？**

更具体地说：

- 如果 SUMO 看到交叉口排放下降，MATSim 层的 agent 是否会因为旅行时间改善而增加小汽车使用？
- 如果 eco-driving 增加车头时距，局部瓶颈容量是否下降？
- 如果瓶颈容量下降，排队外溢是否会使城市级 VKT、VHT 和排放增加？
- 哪些城市结构和行为条件决定低碳控制是“减排杠杆”还是“增排扰动”？

这比“又提出一个更好的 eco-driving 算法”更像 Nature 级问题，因为它挑战了一个常见外推假设：**微观减排收益可以线性放大到城市尺度。**

## 2. 主研究主题

### 2.1 研究问题

**生态驾驶、自动驾驶平滑控制和自适应信号在单个交叉口常被证明可以减少怠速、急刹和 CO2 排放；但当城市居民会长期适应并重新选择路线、出发时间和交通方式时，这些微观收益是否仍能稳定转化为城市级减排？**

### 2.2 核心假设

存在一个由下列因素共同决定的临界边界：

- 交通需求强度
- 瓶颈饱和度
- 路网冗余
- 信号密度
- AV/eco-driving 渗透率
- 公交竞争力
- 出行方式和出发时间弹性

低于临界边界时，平滑控制主要减少怠速和加减速，城市级排放下降。

接近临界边界时，平滑控制的效应变得非单调，微观收益和容量损失互相竞争。

超过临界边界时，平滑控制可能因车头时距增加、饱和流率下降、排队外溢和诱导小汽车需求而产生城市级增排。

### 2.3 预期发现

目标发现不是一个单点数字，而是一组规律：

1. **有效域规律**  
   eco-driving 和 AV 平滑控制的减排不是线性函数，而存在低密度无效区、临界不确定区和过饱和反噬区。

2. **capacity-smoothness trade-off**  
   平滑度越高，单车加速度排放越低，但瓶颈放行能力可能下降；两者共同决定总排放。

3. **行为反馈放大机制**  
   MATSim 中的路径、出发时间和方式选择会放大或抵消 SUMO 中的局部微观收益。

4. **部署错位规律**  
   单纯按交叉口微观减排潜力排序部署 eco-driving 或自适应信号，可能不是城市级最优；最优部署点随渗透率、需求强度和方式弹性变化。

5. **建设性控制策略**  
   提出 discharge-protected eco-driving：路段中段平滑以减少激波和急加减速，瓶颈放行区保护饱和流率，避免因平滑损失容量。

## 3. MATSim-SUMO 双向耦合框架

### 3.1 分工

MATSim 层负责城市级行为适应：

- 活动链
- 出发时间选择
- 路径选择
- 交通方式选择
- 长期迭代学习
- 政策成本、旅行时间和可达性的效用反馈

SUMO 层负责关键区域微观运行：

- 跟驰和换道
- 信号控制
- 排队和 spillback
- 交叉口放行能力
- 车辆速度、加速度、怠速
- VSP/MOVES 排放
- TTC/PET 等安全 surrogate 指标

耦合器负责：

- 网络映射
- 微观区域边界定义
- 车辆所有权转移
- 时间同步
- travel time、capacity loss、queue spillback 和 emission cost 回写
- 避免同一车辆在两个仿真器中重复存在

### 3.2 四种对照框架

必须设置四种实验框架，否则无法证明双向耦合的价值。

| 框架 | 描述 | 目的 |
|---|---|---|
| A. MATSim-only | 全城中观 QSim，微观区域不进入 SUMO | 基线，代表传统城市行为仿真 |
| B. MATSim -> SUMO 后处理 | MATSim 收敛后，把局部需求导入 SUMO 评估微观排放 | 代表常见松耦合方法 |
| C. MATSim <-> SUMO 外循环 | SUMO 的局部 travel time、capacity correction 回写 MATSim，下一轮重新学习 | 代表可落地半闭环 |
| D. 在线边界耦合 | 车辆进入微观区后由 SUMO 接管，离开后返回 MATSim，SUMO 实时反馈边界延误和容量 | 代表本文主创新 |

关键对比不是“谁更准”这么简单，而是：

**B 是否会系统高估微观低碳控制收益？C/D 是否会揭示反弹、分叉和部署错位？**

### 3.3 在线耦合机制

在线边界耦合的基本逻辑：

```text
MATSim 全城运行
  |
  | 车辆到达微观区入口边界
  v
耦合器冻结车辆在 MATSim 中的微观区行程
  |
  | 传递 vehicle id、agent id、mode、vehicle type、route segment、enter time
  v
SUMO 接管车辆并进行秒级微观仿真
  |
  | 输出 exit time、micro travel time、queue delay、emissions、spillback pressure
  v
耦合器把车辆送回 MATSim 下游 link
  |
  | 更新 MATSim travel time memory、link disutility、score components
  v
下一轮 MATSim agent 重新选择路线/时间/方式
```

车辆所有权规则：

- 车辆在 MATSim 区域时，SUMO 不存在该车辆。
- 车辆在 SUMO 微观区域时，MATSim 不重复推进该车辆的微观区路段。
- SUMO 微观区域内的 MATSim link 使用 shadow link 或代理 travel time。
- 微观区域边界需要记录进入队列，防止 SUMO 内部 spillback 被 MATSim 上游无限注入掩盖。

### 3.4 反馈变量

SUMO 每个时间窗向 MATSim 回写：

- `T_l,t`: 微观区域 link 或 path 的实际旅行时间
- `Q_l,t`: 队列长度或排队车辆数
- `S_l,t`: spillback pressure，表示排队是否阻塞上游边界
- `C_l,t`: 估计有效容量或容量损失率
- `E_l,t`: CO2/NOx/PM2.5 排放
- `R_l,t`: 急加速、急刹、怠速比例
- `SSM_l,t`: TTC/PET 等安全 surrogate

MATSim 使用这些反馈更新：

- route travel time
- mode-specific disutility
- departure time reliability
- pricing/carbon cost 情景下的 money cost
- 下一轮 replanning 的路径和方式选择

### 3.5 接口对齐与替换式混合排放核算

SUMO 和 MATSim 不需要、也不应该在逐秒逐车轨迹上完全一致。SUMO 是微观跟驰、换道、排队和轨迹排放模型；MATSim 是城市行为均衡和队列网络模型。二者应在接口层对齐：

- 进入/离开微观区的流量；
- travel time；
- time loss；
- outflow / effective capacity；
- queue 或 spillback proxy；
- 每车公里排放代理；
- 同一时间窗内的 link-level cost / capacity correction。

最终城市级排放应采用替换式混合核算：

```text
E_city =
E_SUMO(micro regions, selected time bins)
+
E_MATSim(all links/time bins outside those micro regions)
```

也就是说，MATSim 负责城市行为、路线、方式、出发时间和全网 car-km；SUMO 替换 micro-region 内的精细轨迹/排放计算；非 micro-region 仍使用 MATSim link/time-bin 排放模型。微观区不能被 SUMO 和 MATSim 重复计算。

## 4. 实验设计

### 4.1 低碳驾驶控制的类型与实验操作化

本文中的低碳驾驶控制不是单一算法，而是一组能够改变车辆速度、加速度、停车、怠速和放行行为的微观控制策略。它们在 SUMO 层被实现为车辆级或信号-车辆协同控制，在 MATSim 层通过旅行时间、可靠性、成本和排放评价反馈到 agent 的路线、出发时间和方式选择。

六类低碳驾驶控制如下。

| 类型 | 控制对象 | SUMO 操作化 | 主要风险 |
|---|---|---|---|
| 单车轨迹平滑 | 单辆车速度和加速度 | 限制急加速、急刹和速度波动，降低 VSP 高排放区间占比 | 过度保守可能增加跟驰间距 |
| 信号感知 eco-approach/departure | 车辆接近和离开信号交叉口过程 | 基于 SPaT 调整接近速度，减少红灯前急刹、停车和绿灯起步急加速 | 若过慢接近绿灯，可能损失绿灯利用率 |
| AV/ACC/CACC 平滑控制 | 自动驾驶、辅助驾驶和协同跟驰车辆 | 通过自动跟驰、协同跟驰和速度控制减少 stop-and-go | 平滑控制可能增加车头时距并削弱饱和流率 |
| 队列感知低碳控制 | 车辆与下游队列状态 | 根据 queue length、spillback pressure 和信号状态提前减速或保持巡航 | 若忽略瓶颈放行阶段，可能放大排队外溢 |
| V2I/C-V2X 速度引导 | 车辆与基础设施协同 | 使用信号相位、剩余绿灯时间、排队长度和下游拥堵推荐速度 | 依赖通信覆盖和数据可靠性 |
| 车辆类型专用低碳控制 | 公交、货车、网约车/出租车 | 对不同车辆类型设置差异化加速度、停靠、起步和路侧行为策略 | 可能改变公交准点率、货运效率或路侧干扰 |

实验对照组采用以下控制策略编码：

- `human_baseline`：无低碳驾驶控制的人类驾驶基线。
- `ordinary_eco_driving`：普通平滑驾驶，限制急加速、急刹和速度波动。
- `aggressive_smoothing`：更强平滑约束，用于测试容量损失和反噬风险。
- `signal_aware_eco_driving`：基于 SPaT 的 eco-approach/departure。
- `queue_aware_eco_driving`：将下游队列和 spillback 纳入速度控制。
- `v2i_speed_guidance`：通过 V2I/C-V2X 发送推荐速度和信号信息。
- `discharge_protected_eco_driving`：本文核心创新策略，在路段中段执行平滑，在瓶颈放行区保护饱和流率。

`discharge_protected_eco_driving` 不是一味追求平滑。它遵循“时空解耦”原则：在 link 中段减少速度波动和急加减速，在 node 或 stop-line 附近的绿灯放行阶段切换到 capacity-max 模式，避免因平滑起步增加车头时距、降低瓶颈通行能力。

### 4.2 城市原型

至少需要 2-3 类城市原型，避免结论只对一个路网成立。

1. 高密网格城市  
   代表：曼哈顿、上海核心区。  
   特征：信号密度高、短 link 多、排队外溢风险高。

2. 公交强城市  
   代表：南京、苏黎世、汉堡或已有 MATSim 场景。  
   特征：公交/轨道可替代性强，方式选择反馈重要。

3. 汽车依赖城市  
   代表：洛杉矶、亚特兰大。  
   特征：公交替代弱，路径重分布和 VKT 变化主导。

如果资源有限，第一阶段使用一个真实核心区 + 两个合成原型路网即可。

### 4.2.1 真实路网瓶颈选择：从单瓶颈到城市 census

当前 Berlin-Mitte 四边 cluster 的作用是单瓶颈机制验证：证明真实 SUMO 路网、route slice、TraCI protected controller 和 SUMO 输出汇总可以跑通。它不是全城市瓶颈全集。

更科学的真实路网路线分三层：

1. 单瓶颈机制验证
   选一个高质量瓶颈，证明机制能在真实路网上跑通。筛选依据包括是否位于 MATSim/SUMO 重叠区域、是否有足够 SUMO route 经过、最近 MATSim link 匹配距离是否小、上游/下游 route gate 是否清楚，以及是否形成连续可解释 corridor。

2. Open Berlin 城市瓶颈 census
   以 Open Berlin 全城市 MATSim network/events 为母体，系统识别候选瓶颈 link / corridor / junction / area，输出 ranked bottleneck panel。指标包括流量、速度、delay、queue、spillback risk、是否靠近高需求 OD 或活动中心、是否能与 SUMO 微观区域匹配，以及瓶颈类型。

3. 多瓶颈代表性面板
   不盲目全跑所有边，而是从 census 中选 5-10 个代表性瓶颈类型：信号交叉口、主干路瓶颈、汇入/交织区、桥隧/狭窄通道、商业中心拥堵区。再按流量、延误或 car-km 权重汇总，形成真实路网外部有效性验证。

Berlin-Mitte 是当前已有 SUMO cutout 的覆盖区域，不是最终城市级母体。真正 Nature 级外部有效性应以 Open Berlin 全城市 census 为母体，再选择可 SUMO 化的代表性瓶颈面板。不在 Berlin-Mitte SUMO cutout 内的重要瓶颈，需要后续生成新的 SUMO cutout 或扩展 SUMO coverage。

### 4.3 场景变量

核心变量：

- 交通需求强度：0.5, 0.7, 0.9, 1.0, 1.1, 1.2 倍基准需求
- eco-driving/AV 渗透率：0%, 5%, 10%, 20%, 50%, 100%
- 平滑强度：none, mild, medium, aggressive
- 控制策略：human baseline, eco-driving, adaptive signal, eco-driving + adaptive signal, discharge-protected eco-driving
- 公交服务水平：baseline, improved headway, degraded headway
- 行为弹性：低、中、高三档 mode/departure-time replanning 权重
- 微观区选择：top-volume intersections, top-emission intersections, top-spillback intersections, algorithmic optimal set

### 4.4 系统环境变量：为什么要加入公交服务、拥堵收费和停车政策

公交服务水平、拥堵收费和停车政策不是低碳驾驶控制本身，而是决定微观低碳收益能否转化为城市级减排的系统环境变量。它们影响 MATSim 层的出行方式、路线、出发时间和小汽车需求，也会改变 SUMO 层的局部容量、排队和路侧摩擦。

**公交服务水平**决定城市是否存在方式转移缓冲垫。公交频率高、覆盖好、可靠性强时，低碳驾驶控制带来的小汽车吸引力提升不一定转化为大量新增开车需求；公交弱或汽车依赖城市中，同样的微观改善更可能诱导小汽车出行，使局部减排被 VKT 增长抵消。

**拥堵收费**用于抑制或暴露 induced demand。无收费情景可以观察 eco-driving 改善旅行时间后是否诱导更多小汽车出行；有 cordon pricing 或 carbon pricing 情景可以测试需求管理是否能保留微观技术减排收益，并区分“技术减排”与“需求管理减排”。

**停车政策**同时影响行为选择和微观运行。高停车价格和有限供给会降低小汽车方式吸引力，帮助保留低碳驾驶收益；低价且充足的停车供给会放大诱导需求；路侧停车、临停和停车场入口排队会在 SUMO 中表现为车道占用、合流干扰和局部容量损失，可能抵消 eco-driving 的轨迹收益。

在当前部署边界实验中，现实政策与模型参数不是一一等价，而是通过行为和网络效果对应：

| 现实 demand-management 类别 | 典型措施 | 主要模型抽象量 | 解释 |
|---|---|---|---|
| 价格型 | 拥堵收费、区域通行费、按里程收费、停车费 | `cost_neutrality` / `demand_guard` | 抵消 eco-driving 降低小汽车 generalized cost 后带来的诱导需求 |
| 准入型 | 低交通区、车辆通行许可、高峰进入管制、停车供给上限 | `demand_guard` | 限制非 car 初始用户被吸引成新增 car demand |
| 停车管理 | 停车价格、供给、许可、雇主 parking cash-out | 主要是 `demand_guard`，也可进入 `cost_neutrality` | 直接影响 mode choice；若显式建模停车巡游/路侧摩擦，也可能影响 `route_guard` |
| 替代出行改善 | 公交提频、接驳改善、骑行/步行改善、mobility credits | `demand_guard` 的行为结果，或非 car utility 提升 | 保持非 car 选择吸引力，避免低碳驾驶改善小汽车后诱发转 car |
| 网络副作用控制 | 外部性约束 route guidance、绕行限制、瓶颈保护信号、匝道/区域控制 | `route_guard` | 限制 route redistribution、extra car-km 和局部拥堵转移 |

因此，`demand_guard = 0.15` 不应解释为“停车费提高 15%”或“收费提高 15%”。它表示在当前模型中，需要相当于这一强度的诱导小汽车需求抑制，才能让微观低碳收益更稳定地保留到城市层。真实路网阶段必须重新校准具体政策工具对 car share、car-km、generalized cost 和 route redistribution 的影响。

因此，实验变量分为三类：

| 变量类型 | 示例 | 作用 |
|---|---|---|
| 技术变量 | eco-driving 渗透率、平滑强度、信号自适应比例、V2I 覆盖率 | 控制微观低碳技术本身 |
| 交通状态变量 | 需求强度、瓶颈容量、信号密度、路网拓扑 | 控制系统是否接近临界拥堵 |
| 行为/政策背景变量 | 公交服务、拥堵收费、停车价格和供给 | 控制居民如何反馈和适应 |

本文的核心判断是：**微观低碳技术只有在多方式替代能力和需求管理足够时，才更可能稳定转化为城市级减排；否则，局部平滑和效率提升可能通过诱导需求、路径重分布或容量损失被削弱甚至反转。**

### 4.5 主文五条证据链与补充材料实验池

当前实验设计不应在主文中平均展开，而应收束为五条证据链。主文只服务一个核心判断：**微观低碳驾驶收益不能被线性外推到城市尺度，因为车辆层收益、瓶颈层容量损失和城市层行为反馈共同决定最终排放。**

| 证据链 | 主文问题 | 必要实验 | 对应图 |
|---|---|---|---|
| 1. 耦合框架改变结论 | 双向耦合是否真的必要？ | 对比 MATSim-only、MATSim->SUMO 后处理、外循环耦合、在线边界耦合 | Fig. 1-2 |
| 2. 有效域和相变边界 | eco-driving 何时减排、何时失效或反噬？ | 扫描 demand scale、eco/AV penetration、smoothing level | Fig. 3-4 |
| 3. 行为反馈来源 | 宏观反弹来自路径、出发时间还是方式选择？ | 关闭和开启 route choice、departure-time choice、mode choice | Fig. 2, Fig. 4 |
| 4. 交通流物理机制 | 增排反噬是否来自真实交通流机制？ | capacity-smoothness summary、edgeData production-accumulation proxy、lane-level queue-front、FCD patient-zero vehicle traces、capacity loss 追踪 | Fig. 5 |
| 5. 建设性解决方案 | 如何避免低碳驾驶反噬？ | 对比 ordinary eco-driving、aggressive smoothing、discharge-protected eco-driving | Fig. 6-7 |

主文实验应优先使用 `E01-E10`、`E18-E20` 和 `E09/E17`。其中：

- `E01-E04` 证明耦合方式改变结论。
- `E05-E10` 识别低饱和、临界和过饱和状态下的有效域与分叉。
- `E18-E20` 分解行为反馈来源。
- `E09` 和 `E17` 证明 discharge-protected 策略能缓解反噬。

补充材料用于证明稳健性和政策外延，不在主文中平均展开：

- `E11-E12`：公交服务水平和方式转移缓冲。
- `E13-E14`：汽车依赖城市和低替代性条件。
- `E15-E17`：自适应信号与 eco-driving 的组合效应。
- `E21-E24`：拥堵收费、停车政策和路侧摩擦等系统环境变量。
- 低碳/生态驾驶策略扩展：signal-aware eco-driving、queue-aware eco-driving、V2I / connected eco-driving、ACC/CACC eco-driving、eco-routing、platooning。
- 渗透率敏感性：不同 eco/AV/CAV penetration rates。
- 排放模型敏感性：VSP proxy、HBEFA、PHEMlight、MOVES、VT-Micro。
- 真实路网外部有效性：不同瓶颈类型、多瓶颈 weighted panel、full-background traffic sensitivity。
- 多城市、多排放模型、多微观区域选择策略均作为补充敏感性分析。

主文证据链的逻辑顺序是：

```text
耦合必要性 -> 有效域发现 -> 行为反馈分解 -> 物理机制证明 -> 策略修复
```

这个顺序比“展示所有实验变量”更符合 Nature 风格：每个实验只回答一个必要问题，所有证据共同支撑一个机制发现。
### 4.6 指标体系

微观指标：

- 交叉口 CO2/NOx/PM2.5
- 怠速时间
- 急加速和急刹次数
- 平均速度与速度波动
- 排队长度
- 溢出持续时间
- 饱和流率
- TTC/PET

城市级指标：

- 总 CO2/NOx/PM2.5
- VKT/VHT
- 平均旅行时间
- 总延误
- mode share
- departure time shift
- route entropy
- agent 平均 score
- 不同收入/区域/通勤距离群体的福利变化
- induced car demand

机制指标：

- MFD flow-density 曲线
- MFD hysteresis area
- bottleneck activation frequency
- spillback cascade size
- capacity loss ratio
- micro-to-macro amplification factor

定义一个关键指标：

```text
Micro-to-macro amplification factor
AMF = citywide emission change under closed-loop coupling
      / local micro emission change under isolated SUMO evaluation
```

解释：

- `0 < AMF < 1`：微观收益被城市反馈削弱。
- `AMF > 1`：微观收益被城市反馈放大。
- `AMF < 0`：微观减排在城市级反噬为增排。

这个指标有潜力成为论文的核心概念。

## 5. 理论机制

理论机制不应等实验完成后再临时挖掘，而应作为实验设计的先验骨架。本文的机制是一个三层闭环：**车辆层的排放收益、瓶颈层的容量代价、城市层的行为反馈** 共同决定最终城市级排放。

### 5.1 三层闭环机制

第一层是车辆层低碳收益。eco-driving、AV 平滑控制和信号感知速度引导降低速度波动、急加速、急刹和怠速，使单车排放下降：

```text
smoothing -> lower acceleration variance / less idling -> lower vehicle-level emissions
```

第二层是瓶颈层容量代价。过度平滑，尤其是在绿灯起步和瓶颈放行区，可能增加饱和车头时距，降低有效放行能力：

```text
smoothing near bottleneck -> headway expansion -> lower saturation flow -> queue growth / spillback
```

第三层是城市层行为反馈。局部旅行时间、可靠性和成本变化会进入 MATSim agent 的学习过程，改变路径、出发时间和交通方式，进而改变 VKT、VHT 和总排放：

```text
micro delay/cost changes -> route / departure-time / mode replanning -> citywide emission change
```

因此，微观低碳控制的城市级结果不是单车排放收益的加总，而是：

```text
citywide effect = vehicle-level emission benefit
                + bottleneck capacity penalty
                + adaptive behavior feedback
```

这也是 MATSim-SUMO 双向耦合的科学必要性：SUMO 提供车辆层和瓶颈层机制，MATSim 提供城市层行为适应。

### 5.2 最小解析模型

设平滑强度为 `S`，瓶颈车头时距为：

```text
tau(S) = tau_0 + f(S),  f'(S) > 0
```

瓶颈容量为：

```text
C(S) = 1 / tau(S)
```

容量损失为：

```text
Delta C approximately equals - Delta tau / tau_0^2
```

车辆层微观排放收益为：

```text
Delta E_vehicle(S) < 0
```

瓶颈排队惩罚为：

```text
P_queue = g(max(0, D - C(S)))
```

其中 `g` 在需求 `D` 接近容量 `C(S)` 后快速非线性增长。城市层行为反馈为：

```text
P_behavior = h(route choice, departure-time choice, mode choice, induced car demand)
```

总排放变化可以写成：

```text
Delta E_total = Delta E_vehicle(S)
              + P_queue(D, C(S))
              + P_behavior
```

临界条件近似为：

```text
|Delta E_vehicle(S)| = P_queue(D, C(S)) + P_behavior
```

当左侧大于右侧时，系统减排；当右侧超过左侧时，微观低碳控制会被削弱甚至反转为城市级增排。

### 5.3 三个交通状态区

低饱和区：

- 没有明显排队和激波。
- 平滑控制可改善舒适性，但减排很小。
- 预期城市级收益接近 0。

临界区：

- 微观平滑收益和容量损失竞争。
- seed、拓扑、公交替代性和信号协调会导致强烈差异。
- 最容易出现非单调、分叉和不稳定结果。

过饱和区：

- 容量轻微下降会触发排队外溢。
- 城市级排放可能大幅增加。
- discharge protection 最有价值。

### 5.4 可检验预测

理论机制导出四个可检验预测：

1. 孤立 SUMO 交叉口评估会系统高估或误判城市级收益，因为它缺少城市层行为反馈。
2. 随 demand scale 或 smoothing level 增大，城市级 CO2 变化应呈非单调曲线，并出现临界边界。
3. 增排案例应伴随 saturation flow 下降、MFD 过早坍塌、spillback cascade 或 patient-zero link，而不是仅表现为随机波动。
4. discharge-protected eco-driving 应能在临界和过饱和状态下保留部分车辆层收益，同时显著降低瓶颈层容量代价。

这些预测分别对应主文五条证据链，而不是事后解释实验结果。
## 6. 论文故事线

### 6.1 摘要骨架

城市交通低碳技术通常在微观场景中被评估，并默认其收益可以扩展到城市尺度。然而，城市交通系统是自适应的：局部控制改变延误和容量后，旅行者会重新选择路线、时间和方式。我们构建 MATSim-SUMO 中观-微观双向耦合框架，将 agent-based 城市行为学习与车道级微观排放仿真相连接。结果显示，生态驾驶和自适应信号的微观减排收益存在明确有效域；在临界和过饱和状态下，平滑驾驶可能因瓶颈容量损失和行为反馈而反转为城市级增排。我们提出 micro-to-macro amplification factor 和 discharge-protected eco-driving，揭示并缓解低碳控制的反噬机制。该研究为自动驾驶、生态驾驶和城市智能交通的减排部署提供跨尺度判据。

### 6.2 主图设计

Figure 1：研究问题和框架  
展示传统松耦合与本文闭环耦合差异：MATSim 行为学习、SUMO 微观排放、双向反馈。

Figure 2：微观收益不能线性外推  
展示孤立 SUMO 交叉口减排与闭环城市级减排之间的偏差，突出 AMF。

Figure 3：capacity-smoothness trade-off  
展示平滑强度、车头时距、容量损失、排队惩罚和总排放的非单调关系。

Figure 4：相变边界  
横轴需求强度，纵轴 AV/eco-driving 渗透率或平滑强度，颜色表示 CO2 变化；标出减排区、临界区、反噬区。

Figure 5：物理取证机制  
展示 V5 panel 的 capacity-smoothness summary、edgeData production-accumulation / queue-pressure 时间序列、V5 full-panel lane-level queue-front 和 FCD patient-zero vehicle traces。当前最重要的机制信号是：加权 high-VSP 暴露可以下降，同时部分瓶颈的 lane-level queue-front 负担上升，因此微观强度收益不能线性外推为城市级收益。

Figure 6：discharge-protected eco-driving  
展示新策略如何在瓶颈保护容量，在路段中段保持平滑，最终消除增排分叉。

Figure 7：跨城市泛化  
比较高密网格、公交通达、汽车依赖城市的临界边界差异，形成城市类型规律。

## 7. 第二研究主题备选

题目：

**Carbon-resilience trade-offs of adaptive traffic control under urban disruptions**

核心问题：

一个在常态下减排的交通控制系统，在洪水、施工、事故、大型活动或应急疏散下，是否仍然低碳且韧性更强？

适合在主主题之后作为第二篇或扩展方向。

主线：

- MATSim 负责扰动下的 mode shift、route switching、departure rescheduling。
- SUMO 负责医院、枢纽、桥隧、场馆、收费边界等关键区域排队、外溢和应急车辆延误。
- 输出“减排-韧性相容区”和“绿色脆弱区”。

该主题更贴近 Nature Sustainability 的韧性叙事，但机制锋利程度略弱于主题一。

## 8. 最小可行实施路线

### Phase 1：单城市 proof-of-concept

目标：证明双向耦合会改变结论。

- 选择一个真实或半真实城市核心区；当前真实路网路线以 Open Berlin 为城市行为母体，以 Berlin-Mitte SUMO cutout 作为第一批可微观仿真的覆盖区。
- 构建 MATSim 基准人口、路网、活动计划和 mode choice。
- 先完成一个高质量单瓶颈机制验证，再用 Open Berlin full-network events 做城市瓶颈 census，最后选择代表性多瓶颈面板导入或生成 SUMO。
- 实现外循环耦合，优先于一开始做完整在线同步。
- 输出 A/B/C 三类框架结果：MATSim-only、MATSim->SUMO、MATSim<->SUMO。

### Phase 2：在线边界耦合

目标：证明 spillback 和车辆级状态转换的价值。

- 定义微观区边界。
- 实现车辆进入和离开微观区的 ownership transfer。
- SUMO 回写边界排队和容量压力。
- 与外循环耦合比较，识别在线耦合的增量贡献。

### Phase 3：机制实验

目标：找出 capacity-smoothness trade-off。

- 扫描需求强度、平滑强度、渗透率。
- 绘制相变边界。
- 追踪 MFD、spillback cascade、patient-zero link。

### Phase 4：策略实验

目标：提出建设性方案。

- 实现 discharge-protected eco-driving。
- 比较普通 eco-driving、自适应信号和组合策略。
- 证明新策略能避免增排反噬。

### Phase 5：跨城市泛化

目标：形成 Nature 级规律。

- 加入 2-3 类城市原型。
- 用统一指标 AMF 和临界边界比较。
- 归纳城市类型规律。

## 9. 主要风险与补救

风险 1：完整在线耦合工程量太大  
补救：先发表级实验可用外循环耦合证明主要机制，在线耦合作为增强验证。

风险 2：真实城市 MATSim 人口数据不足  
补救：使用公开 MATSim 场景、OSM + synthetic population、手机 OD 或交通调查校准；重点是机制发现，不必一开始追求完美数字。

风险 3：SUMO 微观排放模型可信度被质疑  
补救：采用 VSP/MOVES 逻辑，与 Hu et al. 的高分辨率输入重要性呼应；做速度、加速度、怠速和车头时距的敏感性分析。

风险 4：反噬现象只在极端拥堵出现  
补救：这仍是重要发现；将其定义为“低碳控制有效域”，强调临界城市和高峰时段的政策风险。

风险 5：结果过于仿真化  
补救：使用真实速度、摄像头流量、信号数据或政策前后数据做校准；将实证验证集中在方向性和机制，而不是绝对排放值。

## 10. 参考链接

- Wu et al. 2025, Big-data empowered traffic signal control could reduce urban carbon emission, Nature Communications: https://www.nature.com/articles/s41467-025-56701-4
- Hu et al. 2026, Ubiquitous data-driven framework for traffic emission estimation and policy evaluation, Nature Sustainability: https://www.nature.com/articles/s41893-026-01797-9
- Li et al. 2025, Adaptive capacity for multimodal transport network resilience to extreme floods, Nature Sustainability: https://www.nature.com/articles/s41893-025-01575-z
- Jayawardana et al. 2025, Mitigating Metropolitan Carbon Emissions with Dynamic Eco-driving at Scale: https://arxiv.org/abs/2408.05609
- HLA-based MATSim-SUMO coupling: https://cris.fau.de/publications/208996026/
- hybridPy MATSim/SUMO simulation suite: https://www.tib-op.org/ojs/index.php/scp/article/view/1030
- SUMO traffic simulation granularity documentation: https://sumo.sourceforge.net/docs/Theory/Traffic_Simulations.html

## 2026-06-30 Citywide Execution Clarification

The citywide external-validity plan should be read as a tiered census-to-panel
pipeline, not as a hand-picked set of SUMO edges.

```text
Open Berlin full-network MATSim events
    -> bottleneck census
    -> grouped corridor/junction/area bottleneck units
    -> representative weighted panel
    -> high-coverage weighted panel
    -> optional all-major-bottleneck sensitivity
```

Berlin-Mitte is the current reusable SUMO cutout and therefore a practical
first coverage area. It is not the universe of city bottlenecks. The final
claim should be anchored in the Open Berlin census, with SUMO used to replace
selected micro-regions and MATSim used to propagate city behavior and outside
exposure.

The manuscript should avoid the over-simple claim:

```text
micro eco-driving benefit -> city emissions benefit
```

and use:

```text
city benefit is preserved only if
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

This makes the paper's blueprinted experiments coherent:

- single bottleneck: prove mechanism and interface;
- representative panel: test bottleneck-type transferability;
- high-coverage panel: test whether enough city bottleneck exposure is covered;
- hybrid accounting: avoid double counting between SUMO micro-regions and
  MATSim outside regions;
- policy-cost and demand-management tests: quantify `G_policy`, not force a
  positive result.

Random-seed policy-cost experiments are currently sufficient for a main-text
transition-band claim. More seeds should be reserved for precise threshold
estimation. Fig. 5 temporal loops should be called production-accumulation or
MFD-style proxies unless a calibrated full-city MFD is computed.
