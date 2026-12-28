# MATSim-SUMO Nature Research Package

本工作区实现了一个面向 Nature Sustainability / Nature Communications / Nature Cities 的 MATSim-SUMO 双向耦合交通减排研究设计包。

## 文件导航

- [RESEARCH_PACKAGE.md](./RESEARCH_PACKAGE.md)  
  主研究方案：文献提炼、研究空白、核心科学问题、预期发现、实验设计、理论机制和实施路线。

- [COUPLING_ARCHITECTURE.md](./COUPLING_ARCHITECTURE.md)  
  MATSim-SUMO 双向耦合架构：数据对象、外循环算法、在线边界耦合算法、反馈变量、车辆所有权规则和 eco-driving 控制策略。

- [EXPERIMENT_MATRIX.csv](./EXPERIMENT_MATRIX.csv)  
  可直接扩展为实验管理表的场景矩阵，覆盖耦合模式、需求强度、AV/eco-driving 渗透率、平滑强度、公交水平和行为弹性。

- [FIGURE_STORYBOARD.md](./FIGURE_STORYBOARD.md)  
  Nature 论文图表故事线，定义每张主图要证明什么机制。

## 推荐主线

优先推进主题：

**When eco-driving backfires: capacity-smoothness trade-offs in adaptive urban transport systems**

核心贡献：

- 提出 micro-to-macro amplification factor，衡量微观减排收益在城市行为反馈下的放大、削弱或反转。
- 用 MATSim-SUMO 双向耦合证明局部 eco-driving / AV 平滑控制存在有效域。
- 揭示 capacity-smoothness trade-off：平滑降低加减速排放，但可能通过增加车头时距削弱瓶颈放行能力。
- 提出 discharge-protected eco-driving，在路段中段平滑、在瓶颈放行区保护饱和流率。

## 下一步

建议下一阶段把该研究包拆成三个可执行任务：

1. 选择一个最小城市案例并整理 MATSim/SUMO 输入数据。
2. 先实现外循环耦合，验证闭环反馈是否改变排放结论。
3. 再实现在线边界耦合，聚焦 spillback、MFD 滞回和 capacity-smoothness 相变。

