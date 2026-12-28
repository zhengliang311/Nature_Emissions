# Phase 1 微观机制验证协议

## 1. 目标

在已有 SUMO 场景上先验证 capacity-smoothness trade-off 的微观基础：平滑驾驶能否降低速度波动和怠速，同时在高需求或瓶颈条件下损失放行能力并增加排队。

该阶段不声称完成城市级结论，只为后续 MATSim-SUMO 闭环提供可解释微观机制。

## 2. 推荐场景

优先使用：

`E:\papers\Nature_Emissions\04_simulation_assets\sumo\berlin_mitte_best\berlin-mitte.local.sumocfg`

备选：

- `berlin-charlottenburg.sumocfg`
- `berlin-reinickendorf.sumocfg`
- InTAS scenarios

选择 Berlin-Mitte 的原因：

- 城市核心区，信号和短路段较多。
- 更容易出现队列、spillback 和瓶颈放行问题。
- 与“高密网格/核心区”主线一致。

## 3. 实验组

### Baseline

人类驾驶默认参数，不做低碳控制。

### Ordinary eco-driving

温和平滑：限制急加速、急刹和速度波动，目标是降低 VSP 高排放区间。

### Aggressive smoothing

强平滑：更严格限制加速度和起步行为，用来暴露容量损失风险。

### Discharge-protected eco-driving

路段中段平滑；靠近 stop line、绿灯放行区、排队头车时切换 capacity-max 模式。

## 4. 需求强度

至少三档：

- low：0.7x
- near-critical：1.0x
- high：1.1x 或 1.2x

如果原始场景已经过饱和，则改为：0.5x、0.8x、1.0x。

## 5. 指标

微观排放代理：

- speed distribution
- acceleration distribution
- idle time
- hard acceleration count
- hard brake count
- VSP-bin distribution 或 fuel proxy

瓶颈与交通流指标：

- throughput
- mean travel time
- queue length
- lane occupancy
- stop count
- spillback duration
- discharge headway proxy

机制指标：

- smoothing benefit = baseline acceleration/idling reduction
- capacity penalty = throughput loss or headway increase
- backfire signal = emission proxy decreases locally but travel time/queue increases enough to offset

## 6. 成功判据

Phase 1 成功不要求发现完整城市级反噬，只要求至少满足两点：

1. ordinary/aggressive smoothing 相比 baseline 能减少急加减速或怠速。
2. aggressive smoothing 在 near-critical/high demand 下出现 throughput loss、queue growth 或 travel time increase。
3. discharge-protected 相比 aggressive smoothing 能减少容量损失。

## 7. 输出文件建议

所有 Phase 1 输出放入：

`E:\papers\Nature_Emissions\05_experiment_runs\phase1_sumo_micro_mechanism`

建议结构：

```text
05_experiment_runs/phase1_sumo_micro_mechanism/
  configs/
  runs/
  metrics/
  figures/
  notes/
```

## 8. 下一步动作

1. 读取本地 `berlin-mitte.local.sumocfg`，确认 net、route、additional 文件。
2. 非侵入式创建 Phase 1 运行目录，不改原始场景。
3. 先跑 baseline，确认 SUMO 可完成。
4. 再设计平滑策略实现方式：优先 TraCI；若先快速验证，可用 vType 参数近似。

## Asset isolation update

Berlin-Mitte SUMO candidate assets have been copied into E:\papers\Nature_Emissions\04_simulation_assets\sumo\berlin_mitte_best. Future work should use this local copy instead of directly referencing E:\papers\Nature_SignalControl. No further experiments should run until confirmed.

## Run design update

The non-experimental Phase 1 run design is recorded in:

`E:\papers\Nature_Emissions\05_experiment_runs\phase1_sumo_micro_mechanism\PHASE1_RUN_DESIGN.md`

It selects `57600-61200 s` as the first high-demand window and keeps all future run outputs under `05_experiment_runs/phase1_sumo_micro_mechanism`.
