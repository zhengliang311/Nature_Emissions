# MATSim-SUMO 双向耦合架构说明

## 1. 设计目标

该架构的目的不是把 MATSim 的 demand 简单导入 SUMO，而是让 SUMO 的微观运行结果进入 MATSim 的行为学习闭环。

核心要求：

- 同一车辆同一时间只能由一个仿真器拥有。
- SUMO 微观区域的真实延误、排队、排放和容量损失必须反馈给 MATSim。
- MATSim agent 在下一轮迭代中能感知这些微观代价，并重新选择 route、departure time 或 mode。
- 能支持四种对照框架：MATSim-only、MATSim->SUMO 后处理、外循环耦合、在线边界耦合。

## 2. 数据对象

### 2.1 NetworkMapping

```text
matsim_link_id
sumo_edge_ids
sumo_lane_ids
micro_region_id
is_boundary_in
is_boundary_out
boundary_gate_id
length_ratio
capacity_ratio
```

用途：维护 MATSim link 与 SUMO edge/lane 的跨尺度对应关系。

### 2.2 VehicleTransfer

```text
agent_id
vehicle_id
mode
vehicle_type
enter_time
matsim_in_link
matsim_out_link
sumo_route_edges
planned_downstream_route
control_class
```

用途：车辆从 MATSim 进入 SUMO 时的移交包。

### 2.3 MicroFeedback

```text
time_window_start
time_window_end
micro_region_id
matsim_link_id
travel_time
queue_length
spillback_pressure
effective_capacity
capacity_loss_ratio
co2
nox
pm25
idle_time
hard_accel_count
hard_brake_count
ttc_min
pet_min
```

用途：SUMO 回写给 MATSim 的微观状态。

### 2.4 AgentScoreAugmentation

```text
agent_id
iteration
micro_delay
micro_emission
micro_reliability_penalty
policy_cost
```

用途：将微观区域经历转为 MATSim replanning 可感知的效用项。

## 3. 外循环耦合算法

外循环适合第一阶段实现，工程风险低。

```text
1. Run MATSim for N iterations under baseline config.
2. Extract trips crossing predefined micro regions from selected late iterations.
3. Convert trip slices to SUMO routes with departure times and vehicle types.
4. Run SUMO for each micro region and time window.
5. Estimate micro travel time, queue spillback, effective capacity and emissions.
6. Update MATSim link travel-time/capacity/emission-cost tables.
7. Continue MATSim replanning for K iterations.
8. Repeat until citywide metrics and micro feedback stabilize.
```

建议收敛判据：

- 最后 10 轮平均 score 变化小于 1%
- 城市级 VHT 变化小于 2%
- 微观区平均 travel time 变化小于 3%
- mode share 变化小于 1 个百分点

## 4. 在线边界耦合算法

在线耦合适合第二阶段和主创新展示。

```text
Initialize MATSim scenario.
Initialize SUMO micro regions.
Initialize network mapping and boundary gates.

For each MATSim iteration:
    For each simulation time step:
        MATSim advances vehicles outside micro regions.

        If a vehicle reaches a micro-region entry gate:
            Create VehicleTransfer.
            Remove/freeze the vehicle from MATSim micro-region traversal.
            Insert the vehicle into SUMO at the corresponding edge/lane.

        SUMO advances micro-region vehicles at 1-second resolution.

        If a SUMO vehicle reaches an exit gate:
            Create exit event with actual exit time and experienced metrics.
            Remove the vehicle from SUMO.
            Reinsert/release the vehicle in MATSim at the downstream link.

        Every feedback window:
            Aggregate MicroFeedback.
            Update MATSim link travel time and disutility memory.

    Score all plans.
    Replan selected agents.
```

时间步建议：

- SUMO simulation step：1 s
- MATSim event synchronization：1-5 s
- feedback aggregation window：60-300 s
- MATSim replanning iteration：整日或峰时窗口

## 5. 微观区边界规则

微观区域应满足：

- 内部包含关键交叉口、短 link、瓶颈或信号群。
- 边界尽量放在流量相对稳定的路段，而不是交叉口中心。
- 每个入口边界需要上游队列缓存，避免 SUMO 内部堵塞时 MATSim 继续无限注入。
- 每个出口边界需要保持 vehicle id 和 agent id，保证 MATSim 后续活动链不丢失。

边界 spillback 处理：

```text
If SUMO entry edge is blocked:
    MATSim upstream boundary stores vehicles in a holding queue.
    Holding queue delay is counted as MATSim-side boundary delay.
    The delay is fed into route scoring.
```

## 6. 排放计算

优先使用 VSP/MOVES 风格计算：

```text
VSP = (A*v + B*v^2 + C*v^3 + m*v*a) / m
E_i,t = f(vehicle_type, speed_bin, VSP_bin)
```

必要输出：

- CO2
- NOx
- PM2.5
- fuel consumption

必须同时保存速度、加速度、怠速、VSP 分布，方便解释排放变化来自哪里。

## 7. Eco-driving 控制策略

### 7.1 普通平滑策略

目标：

- 降低急加速
- 降低急刹
- 减少停车
- 尽量以平滑速度通过绿灯

风险：

- 增加车头时距
- 降低绿灯放行流率
- 在过饱和状态下触发 spillback

### 7.2 Discharge-protected eco-driving

核心规则：

```text
If vehicle is in mid-link cruising zone:
    apply smoothing / eco-driving.

If vehicle is near stop line during green discharge:
    switch to capacity-max mode.

If vehicle is queue leader or among first k queued vehicles:
    protect saturation headway.

If downstream spillback pressure exceeds threshold:
    disable aggressive smoothing near bottleneck.
```

关键参数：

- stop-line protection distance：50-150 m
- queue-leader index threshold：前 3-5 辆
- spillback threshold：下游 edge occupancy > 0.8
- hysteresis：进入阈值 0.8，退出阈值 0.6，避免频繁切换

## 8. 必须避免的实现错误

- 不要让 SUMO 只作为 MATSim 后处理器，否则无法证明双向耦合价值。
- 不要在 MATSim 和 SUMO 中重复计算同一微观区车辆行程。
- 不要只看总 CO2，必须同时看容量、队列、怠速和 MFD。
- 不要只展示平均收益，必须展示失败案例和分叉机制。
- 不要把 carbon cost 默认加入 agent 效用，除非情景明确是碳收费或低碳政策；否则排放先作为社会评价指标。

