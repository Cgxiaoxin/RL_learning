# 实验：G1 LAFAN Dance Tracking（PPO → 10k）

- 日期：2026-12-11
- 目标：单条舞蹈参考运动上复现 mjlab Tracking 闭环；验收「能跟、少摔」
- 机器：单卡 RTX 5090（约 32 GB）
- 任务：`Mjlab-Tracking-Flat-Unitree-G1`
- 参考运动：`motions/g1/lafan_dance1_subject1.npz`（6574 帧 × 29 关节）
- 算法：RSL-RL PPO；`num_envs=4096`，`num_steps_per_env=24`
- 代码 / 依赖：仓库 `uv.lock` + mjlab（Python 3.11）

## 命令与产物

**阶段 A（0→3000）**

```bash
uv run train Mjlab-Tracking-Flat-Unitree-G1 \
  --env.commands.motion.motion-file motions/g1/lafan_dance1_subject1.npz \
  --env.scene.num-envs 4096 \
  --agent.max-iterations 3000 \
  --agent.save-interval 200 \
  --gpu-ids '[0]' \
  --agent.logger tensorboard
```

- 日志：`logs/rsl_rl/g1_tracking/2026-12-11_10-35-50/`
- 墙钟 ≈ **29 min**；最终 `model_2999.pt`
- 曲线：`experiments/2026-12-11-g1-tracking-3000-curves/`

**阶段 B（续训 3000→≈10000）**  
注意：`max_iterations` 是**再训轮数**，不是总目标 → `7001`。

```bash
uv run train Mjlab-Tracking-Flat-Unitree-G1 \
  --env.commands.motion.motion-file motions/g1/lafan_dance1_subject1.npz \
  --env.scene.num-envs 4096 \
  --agent.resume True \
  --agent.load-run 2026-12-11_10-35-50 \
  --agent.load-checkpoint model_2999.pt \
  --agent.max-iterations 7001 \
  --agent.save-interval 1000 \
  --gpu-ids '[0]' \
  --agent.logger tensorboard
```

- 日志：`logs/rsl_rl/g1_tracking/2026-12-11_11-57-33/`（`model_3000.pt` … `model_9999.pt`）
- 续训墙钟 ≈ **68 min**；0→10k 合计 ≈ **2.5 h**
- 合并曲线：`experiments/2026-12-11-g1-tracking-10000-curves/`

**回放**

```bash
uv run play Mjlab-Tracking-Flat-Unitree-G1 \
  --checkpoint-file logs/rsl_rl/g1_tracking/2026-12-11_11-57-33/model_9999.pt \
  --motion-file motions/g1/lafan_dance1_subject1.npz \
  --viewer viser --num-envs 4
```

## 样本量澄清（面试易错）

| 量 | 值 | 含义 |
|----|-----|------|
| `num_envs` | 4096 | 并行环境数，不是迭代次数 |
| `max_iterations` | 3000 / +7001 | PPO **更新轮数** |
| 每轮每环境步数 | 24 | `num_steps_per_env` |
| 总交互（至 10k） | ≈ `4096×24×10000` ≈ **9.8e8** | 转移条数；≠ `4096×10000` |

## 关键指标表（TensorBoard 标量）

| iter | mean_reward | episode_len | joint_err↓ | body_err↓ | anchor_err | term_ee↓ | term_timeout | entropy | fps |
|------|-------------|-------------|------------|-----------|------------|----------|--------------|---------|-----|
| 0 | -2.48 | 15.7 | 2.15 | 2.15 | 0.12 | 200 | 5.3 | 41.1 | 5.7e4 |
| 1000 | 6.32 | 191 | 1.91 | 0.16 | 0.63 | 12.5 | 4.9 | 12.1 | 1.72e5 |
| 3000* | ~17→短暂掉 | ~370→掉 | ~1.4 | ~0.12 | — | ~4 | — | ~10 | ~1.76e5 |
| 5000 | 24.3 | 469 | 1.00 | 0.073 | 0.56 | 0.71 | 8.0 | 8.8 | 1.74e5 |
| 7000 | 25.6 | 460 | 0.97 | 0.073 | 0.40 | 0.83 | 7.0 | 8.0 | 1.75e5 |
| 9000 | 27.7 | 477 | 0.92 | 0.064 | 0.35 | 0.42 | 7.2 | 7.1 | 1.76e5 |
| **9999** | **28.6** | **484** | **0.87** | **0.059** | **0.28** | **0.38** | **7.9** | **7.1** | **1.74e5** |

\* 3k 为续训接缝：新 run 首点抖动，随后回升并超过阶段 A 终点。

**主要看：** `mean_reward↑`、`episode_length↑`、`error_joint/body_pos↓`、`Termination/ee_body_pos↓`；勿只盯 total reward。本栈 TB 无单独「梯度范数」曲线，辅看 `Loss/surrogate|value|entropy`。

## 现象与结论

1. **1k**：刚会「少倒」；**3k**：能站、开始跟动作；**10k**：跟踪明显，回放少摔，达到本阶段验收。
2. `save-interval=200` 权重偏多 → 续训改为 **1000** 更合适。
3. 再换一条舞重训，无真机/无部署闭环时边际收益有限；下一阶段应转向：**自建场景 / 平衡与恢复 / 操作**，并弄清 **`.pt`→真机**。
4. SuperMimic（世界模型+BPTT）作对照加速：旁路仓 `supermimic_ws`；NVIDIA wheel 勿走腾讯镜像（HTTP 616），用 `pypi.org`。

## 下一步

见 `notes/08-sim-deploy-multiskill.md`、`notes/02-learning-roadmap.md`。
