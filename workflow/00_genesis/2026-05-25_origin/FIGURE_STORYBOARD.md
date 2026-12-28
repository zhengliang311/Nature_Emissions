# Nature 论文图表故事线

## Figure 1. Cross-scale problem and model

目的：让读者立刻明白本文不是普通 SUMO 微观仿真，也不是普通 MATSim 城市仿真。

面板：

- a. 传统线性外推假设：单交叉口微观减排 -> 城市级减排。
- b. 本文机制：局部平滑改变容量和延误，居民重新选择路线、时间和方式。
- c. MATSim-SUMO 双向耦合架构。
- d. 四种对照框架：MATSim-only、后处理、外循环、在线边界耦合。

核心信息：

**低碳控制是跨尺度问题，必须闭环。**

## Figure 2. Micro benefits do not linearly scale to city benefits

目的：证明松耦合后处理会给出不同结论。

面板：

- a. SUMO 孤立交叉口显示 eco-driving 减排。
- b. MATSim->SUMO 后处理估计的局部总减排。
- c. MATSim-SUMO 闭环后的城市级排放变化。
- d. AMF 分布，突出 AMF < 0 的反噬案例。

核心信息：

**微观减排收益在城市级可能被削弱、放大或反转。**

## Figure 3. Capacity-smoothness trade-off

目的：打开机制黑箱。

面板：

- a. 平滑强度与急加速/怠速下降关系。
- b. 平滑强度与车头时距、饱和流率关系。
- c. 需求接近容量时，轻微容量损失导致排队非线性增长。
- d. 总排放呈 U 型或分段非单调。

核心信息：

**平滑不是免费午餐；它可能用容量换排放。**

## Figure 4. Phase diagram of eco-driving effectiveness

目的：形成 Nature 级规律图。

面板：

- a. demand scale × smoothing level 的 CO2 变化热图。
- b. demand scale × AV penetration 的 CO2 变化热图。
- c. 不同城市类型的临界边界对比。
- d. 低饱和无效区、临界随机区、过饱和反噬区示意。

核心信息：

**低碳驾驶存在有效域，超过临界边界会反噬。**

## Figure 5. Forensic evidence of backfire

目的：防止审稿人认为增排只是仿真噪声。

面板：

- a. 成功减排案例的 MFD 滞回环。
- b. 增排反噬案例的 MFD 过早坍塌。
- c. patient-zero link 的排队外溢时间线。
- d. spillback cascade 从微观瓶颈传播到城市网络。

核心信息：

**反噬来自可解释的交通流物理，不是随机波动。**

## Figure 6. Discharge-protected eco-driving

目的：从发现走向解决方案。

面板：

- a. 普通 eco-driving 在瓶颈放行区损失容量。
- b. discharge-protected 策略：mid-link smoothing + node discharge protection。
- c. 对比普通策略和保护策略的 CO2、capacity、queue、VHT。
- d. 新策略把反噬区推迟或消除。

核心信息：

**低碳控制要保护瓶颈容量，不能只追求轨迹平滑。**

## Figure 7. Policy deployment map

目的：给出政策和工程含义。

面板：

- a. 按微观减排潜力选择交叉口 vs 按城市级边际收益选择交叉口。
- b. 高影响交叉口集合随渗透率变化，复现并推进 Jayawardana et al. 的发现。
- c. 不同城市类型的推荐部署策略。
- d. 低碳控制技术路线图：数据需求、部署顺序、风险边界。

核心信息：

**城市级最优部署不是微观收益排序；需要跨尺度闭环评估。**

