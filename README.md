# ROS 2 Turtlesim Multi-Simulator Demo

Two keyboard-controlled ROS 2 Humble demos:

1. Three turtles in one `turtlesim` process and canvas.
2. Three independent `turtlesim` processes, with SIM2 and SIM3 projected into
   SIM1 by periodic pose alignment.

The second demo adds red/green/blue trails, terminal timing diagnostics, and a
live visualization of projection latency and residual error.

## 两种多智能体仿真架构的比较（客观对照）

| 维度 | 三仿真器强制对齐 | 单仿真器三只乌龟 |
|---|---|---|
| 环境结构 | 三只乌龟分别运行在 SIM1、SIM2 和 SIM3 三个独立进程中 | 三只乌龟运行在同一个 turtlesim 进程和画布中 |
| 组合画面 | SIM2、SIM3 的最新位姿通过 ROS 传输，并以约 20Hz 周期投影到 SIM1 | 三只乌龟的状态由同一个仿真器直接生成并显示 |
| 时间关系 | 三个仿真器具有独立更新循环，接收到的位姿可能来自略有差异的时刻 | 三只乌龟由同一个仿真器更新循环推进，不需要跨进程重建画面 |
| 状态一致性 | SIM1 展示的是根据最新接收数据重建的组合状态，不保证是严格的同时快照 | 组合状态直接来自同一个仿真环境，不需要额外的位姿对齐 |
| 运动表现 | 投影龟通过周期性 teleport 更新位置，快速运动或调度抖动时可能出现延迟或跳变 | 乌龟根据速度命令在同一个仿真器中连续更新 |
| 环境交互 | SIM1 中的投影龟是单向显示副本，不会反向影响 SIM2 或 SIM3 | 三只乌龟共享同一个画布、服务和仿真进程，但 turtlesim 本身不提供真实碰撞物理 |
| 系统组成 | 需要多个仿真器、ROS 位姿通信、投影节点和 teleport 服务 | 结构较简单，不需要跨仿真器传输和重建状态 |
| 可观测指标 | 可以观察 `err`、`skew` 和 `age`，用于分析投影误差、接收时差和数据新鲜度 | 组合显示不依赖投影，因此通常不需要这些重建指标 |
| 适用观察内容 | 独立进程、异步状态传输、投影更新和分布式时序现象 | 共享环境中的多乌龟控制和直接状态显示 |
| 噪声与真实环境影响 | turtlesim 是未加入物理与传感器噪声的理想环境，因此静止或充分对齐时的 `err` 通常为零或接近零；在真实系统中，即使为三个仿真器设置相同的噪声模型，独立采样、进程调度、通信和投影过程仍可能产生难以完全消除的额外偏差 | turtlesim 默认同样不包含真实噪声；如果引入噪声，同一仿真器可以在共同时间基准和统一模型下处理三只乌龟，并且不需要承担跨仿真器投影造成的额外损失 |

## Comparison of Two Multi-Agent Simulation Architectures

| Dimension | Three Simulators with Forced Alignment | Three Turtles in One Simulator |
|---|---|---|
| Environment structure | The turtles run in three independent processes: SIM1, SIM2, and SIM3 | All three turtles run in one turtlesim process and canvas |
| Combined view | The latest SIM2 and SIM3 poses are transferred through ROS and projected into SIM1 at approximately 20Hz | The states of all three turtles are generated and displayed directly by one simulator |
| Time relationship | Each simulator has an independent update loop, so received poses may represent slightly different moments | All turtles are advanced by one simulator update loop, with no cross-process scene reconstruction |
| State consistency | SIM1 displays a combined state reconstructed from the latest received data; it is not guaranteed to be an atomic snapshot | The combined state comes directly from one simulation environment and requires no additional pose alignment |
| Motion representation | Proxy turtles are periodically updated using teleportation, which may produce delay or visible jumps during fast motion or scheduling jitter | Turtles are continuously updated from velocity commands within the same simulator |
| Environment interaction | The SIM1 proxies are one-way visual copies and do not affect SIM2 or SIM3 | The turtles share one canvas, service set, and simulator process, although turtlesim does not provide physical collision dynamics |
| System components | Requires multiple simulators, ROS pose communication, a projection node, and teleport services | Uses a simpler structure without cross-simulator state transfer or reconstruction |
| Observable metrics | `err`, `skew`, and `age` expose projection error, receive-time difference, and data freshness | These reconstruction metrics are generally unnecessary because the combined view does not depend on projection |
| Suitable observations | Independent processes, asynchronous state transfer, projection updates, and distributed timing behavior | Multi-turtle control and direct state presentation within a shared environment |
| Noise and real-world effects | Turtlesim is an ideal environment without physical or sensor noise, so `err` is typically zero or close to zero while stationary or fully aligned. In a real system, even if identical noise models are configured for all three simulators, independent sampling, process scheduling, communication, and projection can still introduce additional differences that are difficult to eliminate completely | Turtlesim also excludes real-world noise by default. If noise is introduced, one simulator can apply it to all three turtles under a common time base and model, without the additional loss associated with cross-simulator projection |

Diagnostic metrics:

- `err`: position difference between a source turtle and its projected proxy.
- `skew`: difference between the local receive times of the two pose samples.
- `age`: elapsed time since the projected pose was received.

## Requirements

- Ubuntu 22.04
- ROS 2 Humble
- `turtlesim`, `colcon`, and `python3-matplotlib`
- A graphical desktop session

## Build

```bash
git clone https://github.com/Yongying-Zhu/turtlesim-multi-sim.git
cd turtlesim-multi-sim
chmod +x build.sh run_three_turtles.sh run_three_sims.sh
./build.sh
```

## Run

```bash
# One simulator containing three turtles
./run_three_turtles.sh

# Three simulators with SIM2/SIM3 projected into SIM1
./run_three_sims.sh
```

Disable the extra alignment visualization window if needed:

```bash
./run_three_sims.sh visualization:=false
```

## Controls

| Turtle | Forward | Backward | Left | Right |
|---|---|---|---|---|
| 1 | `1` | `2` | `3` | `4` |
| 2 | `W` | `S` | `A` | `D` |
| 3 | `7` | `8` | `9` | `0` |

Hold a key for continuous motion. Press `Q` or `Ctrl-C` to stop.

## Reading the visualization

- The top diagram contrasts a shared process/canvas with three independent
  simulators connected by forced pose alignment.
- Solid dots are turtles displayed in SIM1.
- `x` markers are source poses from SIM2 or SIM3.
- Dashed segments show residual projection error.
- `err`, `skew`, and `age` report position error, receive-time difference, and
  projection data age.

`turtlesim/Pose` has no message header, so timing values use local ROS receive
timestamps rather than source-provided sample timestamps.

The original figure-eight demo remains available through `./run.sh`.
