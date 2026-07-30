# 基于自适应PID的可重复使用火箭垂直返回段推进控制算法设计与仿真

> Adaptive PID-Based Propulsion Control Algorithm Design and Simulation for Reusable Rocket Vertical Landing Phase

## 📋 项目简介

本项目是本科毕业设计作品，研究可重复使用火箭在垂直返回着陆段的推进控制算法。基于 MATLAB/Simulink 平台，构建了包含非惯性效应的火箭垂直着陆动力学模型，并设计自适应 PID 控制器实现燃料消耗条件下的精准软着陆。

### 核心特性

- **非线性动力学模型**：考虑时变质量（燃料消耗）、气动阻力、Dryden 风场扰动
- **自适应 PID 控制**：参数在线调节，适应火箭质量大幅变化
- **6 工况仿真验证**：覆盖不同初始条件和扰动组合
- **推力调节与燃料管理**：燃油下降 1500kg 条件下的着陆控制

## 📁 项目结构

```
rocket-landing/
├── src/                    # 源代码
│   ├── *.slx / *.slxc      # Simulink 模型文件
│   ├── *_params.m          # 模型参数配置
│   ├── build_rl_*.m        # 模型构建脚本
│   ├── run_rl_*.m          # 仿真运行脚本（单工况 / 批量）
│   ├── plot_rl_*.m         # 结果可视化脚本
│   └── create_*.py         # Python 文档生成脚本
├── data/                   # 仿真数据
│   ├── *case[1-6]_state.csv    # 状态量（位置、速度、姿态）
│   ├── *case[1-6]_ctrl.csv     # 控制量（推力、舵偏等）
│   ├── *case[1-6]_env.csv      # 环境量（风速、密度等）
│   ├── *case[1-6]_propulsion.csv # 推进系统数据
│   ├── *case[1-6].mat          # MATLAB 完整数据
│   └── *all_cases_summary.*    # 全部工况汇总
├── images/                 # 仿真结果图
│   ├── *annotated.png      # 标注轨迹图
│   ├── *pil.png            # PIL（Processor-in-the-Loop）结果
│   └── *report.png         # 综合报告图
└── docs/                   # 文档
    ├── *model_report.docx      # 模型报告
    ├── *software_manual.docx   # 软件使用手册
    └── 归档程序说明.pdf         # 程序归档说明
```

## 🚀 快速开始

### 环境要求

- **MATLAB R2020b 或更高版本**（含 Simulink）
- Python 3.8+（仅文档生成脚本需要）
- 推荐系统：Windows 10 / macOS

### 运行仿真

1. 打开 MATLAB，将项目根目录添加到路径：
   ```matlab
   addpath(genpath('src'));
   addpath(genpath('data'));
   ```

2. 打开 Simulink 模型：
   ```matlab
   open_system('src/rocket_landing_fueldown1500_noninertial.slx');
   ```

3. 运行所有工况（Case 1~6）：
   ```matlab
   run('src/run_rl_drymass30000_dryden_fueldown1500_noninertial_cases.m');
   ```

4. 可视化结果：
   ```matlab
   run('src/plot_rl_drymass30000_dryden_fueldown1500_noninertial_case.m');
   ```

## 📊 仿真工况说明

| 工况 | 初始质量 | Dryden风场 | 初始偏差 | 说明 |
|------|----------|-----------|----------|------|
| Case 1 | 30000 kg | 开启 | 标称 | 基准工况 |
| Case 2 | 30000 kg | 开启 | 有偏差 | 初始偏差扰动 |
| Case 3 | 30000 kg | 开启 | 有偏差 | 加大扰动 |
| Case 4 | 30000 kg | 开启 | 有偏差 | 极端条件 |
| Case 5 | 30000 kg | 开启 | 有偏差 | 对比验证 |
| Case 6 | 30000 kg | 开启 | 有偏差 | 鲁棒性测试 |

每个工况输出：
- `state.csv` — 位置、速度、姿态角等状态量时间序列
- `ctrl.csv` — 推力指令、栅格舵偏角等控制量
- `env.csv` — 风场速度、空气密度等环境参数
- `propulsion.csv` — 推力、比冲、燃料流量等推进数据

## 📝 许可证

本项目仅用于学术展示与学习交流。

---

**作者**: sxmoon000  
**学校**: 西安电子科技大学  
**时间**: 2025-2026
