# 研读指南：MDP + PPO（精简版）

更新日期：2026-12-10

目标：用约 100 分钟把「任务怎么定义」和「策略怎么更新」串起来。只认流程，不啃证明。

相关：[进度](02-learning-roadmap.md) · [G1 主路径](04-g1-rl-midlevel-controller.md)

---

## 0. 一句话总览

```text
MDP（环境/任务）定义：看见什么、做什么、什么算好、何时结束
PPO（算法）定义：怎么用采到的数据改策略网络
```

奖励只是 MDP 的一块，不是全部。

---

## 1. PPO 源码路径（问题 1）

**绝对路径：**

```text
/mnt/sdb/cgq/projects/RL_learning/.venv/lib/python3.11/site-packages/rsl_rl/algorithms/ppo.py
```

仓库内相对路径（在项目根执行）：

```text
.venv/lib/python3.11/site-packages/rsl_rl/algorithms/ppo.py
```

只看三个函数：

| 函数 | 大致行号 | 一句话 |
|------|----------|--------|
| `act` | ~115 | 根据 obs 采样动作，顺便记 log_prob / value |
| `compute_returns` | ~163 | 用奖励反推「这步有多好」(advantage / return) |
| `update` | ~190 | 用裁剪后的策略梯度改网络；盯 `clip` 那几行 (~262–267) |

训练循环直觉：

```text
反复：act（采）→ 环境 step → 存 buffer
一轮采满后：compute_returns → update
```

---

## 2. 其他必读文件路径

前缀一律：

```text
/mnt/sdb/cgq/projects/RL_learning/.venv/lib/python3.11/site-packages/mjlab/
```

| 用途 | 路径 |
|------|------|
| Cartpole 全任务 | `tasks/cartpole/cartpole_env_cfg.py` |
| Velocity 通用 MDP | `tasks/velocity/velocity_env_cfg.py` |
| G1 特化 | `tasks/velocity/config/g1/env_cfgs.py` |
| G1 任务注册 | `tasks/velocity/config/g1/__init__.py` |
| 奖励公式 | `tasks/velocity/mdp/rewards.py` |
| 速度指令 | `tasks/velocity/mdp/velocity_command.py` |
| G1 PD / action scale | `asset_zoo/robots/unitree_g1/g1_constants.py` |
| PPO | `../rsl_rl/algorithms/ppo.py`（相对 mjlab 的同级包） |

---

## 3. 四段研读清单（按顺序）

### ① 20 min — Cartpole：口述闭环

文件：`tasks/cartpole/cartpole_env_cfg.py`

读完后自己说清四句：

1. **obs** 是什么？  
2. **action** 是什么？  
3. **reward** 鼓励什么？  
4. **terminate** 何时结束？

对照模板：

```text
obs → 策略出 action → 物理更新 → reward / 是否终止 → PPO 更新参数
```

### ② 40 min — Velocity 通用 MDP 五段

文件：`tasks/velocity/velocity_env_cfg.py`  
函数：`make_velocity_env_cfg()`

只扫这五段标题（不要一次抠完所有公式）：

| 段 | 看什么 |
|----|--------|
| `observations` | actor / critic 各有哪些项 |
| `actions` | 是否关节位置目标、`scale` |
| `commands` | `twist` = (vx, vy, ωz) |
| `rewards` | 跟踪速度 + 直立 + 脚滑等 |
| `events` / `terminations` | 推扰、摩擦随机；摔倒 / 超时 |

频率（同文件底部）：`timestep=0.005`，`decimation=4` → **控制 50 Hz**。

### ③ 20 min — G1 flat 相对 rough 改了什么

文件：`tasks/velocity/config/g1/env_cfgs.py`

| | Rough | Flat（你的基线） |
|--|-------|------------------|
| 地形 | 生成崎岖地形 | `plane` |
| 高度扫描 | 有 `height_scan` | **删掉** |
| 地形课程 | 有 | **关掉** |
| 出界终止 | 有 | **去掉** |

结论：flat = 在 rough 配置上做减法，专门练平地速度跟踪。

### ④ 20 min — PPO 三函数

文件：见 §1。

认三件事即可：

1. `act`：采样动作  
2. `compute_returns`：算 advantage（γ、λ 在这里用）  
3. `update`：`ratio` 被夹在 `[1-clip, 1+clip]`，`clip=0.2`

超参先当旋钮：

| 项 | 值 | 直觉 |
|----|-----|------|
| clip | 0.2 | 一次别改太猛 |
| γ | 0.99 | 在乎稍远的未来 |
| λ | 0.95 | advantage 估计平滑 |
| entropy_coef | 0.01 | 留一点探索 |

Actor / Critic：都是 `512-256-128`；critic 训练时看得更多（特权观测），真机只用 actor → **非对称 actor-critic**。

---

## 4. MDP 对照速查（G1 Velocity）

| 要素 | 内容 |
|------|------|
| 观测 (actor) | 线/角速度、投影重力、关节、上步动作、指令；（flat 无 height_scan） |
| 动作 | 关节位置目标 + PD |
| 指令 | twist 速度命令 |
| 奖励主项 | track_lin / track_ang / upright / pose / 脚相关惩罚 |
| 终止 | 倾角过大摔倒；超时 20s |
| 随机化 | 摩擦、COM、编码器 bias、间歇推扰 |

---

## 5. 读完自检（3 题）

1. Cartpole 的 action 和 G1 的 action 有何不同？（力 vs 位置目标）  
2. actor 观测里有没有 `command`？没有的话策略怎么知道要走多快？  
3. `clip=0.2` 限制的是什么？（新旧策略选同一动作的概率比）

---

## 6. 读完下一步

1. `uv run play` 回放 `model_4999.pt`，肉眼看效果  
2. 写一页实验记录：跟踪误差 / 摔倒相关现象  
3. 再进阶段 4：单变量鲁棒对照  

回放命令：

```bash
cd /mnt/sdb/cgq/projects/RL_learning
uv run play Mjlab-Velocity-Flat-Unitree-G1 \
  --checkpoint-file logs/rsl_rl/g1_velocity/2026-11-26_17-23-51/model_4999.pt \
  --viewer viser \
  --num-envs 16
```
