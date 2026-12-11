# G1 Tracking：跳舞 / 特技动作 RL

更新日期：2026-12-11

本阶段任务： **Motion Tracking**（BeyondMimic 风格）跟踪参考全身运动。  
**状态：10k @ 4096 envs 已验收** → 指标与思考见 [`experiments/2026-12-11-g1-tracking-dance-10k.md`](../experiments/2026-12-11-g1-tracking-dance-10k.md)。

## 任务

| 项 | 值 |
|----|-----|
| Env | `Mjlab-Tracking-Flat-Unitree-G1` |
| 变体 | `...-No-State-Estimation`（更接近真机观测，后期再用） |
| 首条参考动作 | `motions/g1/lafan_dance1_subject1.npz`（官方 demo：LAFAN dance） |
| 动作空间 | 关节位置目标（`G1_ACTION_SCALE`） |
| 控制链路 | 参考 motion 帧 → 跟踪奖励 → PD 关节目标 |

## 立刻能看见效果

```bash
# 官方预训练：G1 跟舞（viser）
uv run demo
# 浏览器 http://localhost:8080
```

本地 motion 已拷贝到仓库（便于训练命令写死路径）：

```text
motions/g1/lafan_dance1_subject1.npz
# 形状：joint_pos (6574, 29)，约 50 Hz 量级长序列
```

## 本机冒烟（4060，小并行）

```bash
uv run train Mjlab-Tracking-Flat-Unitree-G1 \
  --env.commands.motion.motion-file motions/g1/lafan_dance1_subject1.npz \
  --env.scene.num-envs 64 \
  --agent.max-iterations 100 \
  --agent.save-interval 50 \
  --env.seed 0 \
  --gpu-ids '[0]' \
  --agent.logger tensorboard
```

回放：

```bash
uv run play Mjlab-Tracking-Flat-Unitree-G1 \
  --checkpoint-file logs/rsl_rl/g1_tracking/<时间戳>/model_99.pt \
  --motion-file motions/g1/lafan_dance1_subject1.npz \
  --viewer viser \
  --num-envs 4
```

## 5090 正式基线（单卡）

```bash
uv run train Mjlab-Tracking-Flat-Unitree-G1 \
  --env.commands.motion.motion-file motions/g1/lafan_dance1_subject1.npz \
  --env.scene.num-envs 4096 \
  --agent.max-iterations 30000 \
  --agent.save-interval 500 \
  --gpu-ids '[0]' \
  --agent.logger tensorboard
```

OOM 时把 `num-envs` 降到 2048 / 1024。官方 PPO 默认约 30k iter。

## 验收口径（Tracking）

- 回放时身体大致贴 ghost/参考轨迹，不是站桩抽搐
- 看 `error_joint_pos` / `error_body_pos` / 提前终止率，不只看 total reward
- 能讲清：motion 命令、跟踪奖励、终止（末端偏离等）、PD + decimation

## 换动作 / 跳舞 / 特技

1. 拿到 Unitree 约定 CSV（root xyz + quat xyzw + 29 关节）
2. **必须用 mjlab 转换器**（身体索引顺序与 PhysX/Isaac 不兼容）：

```bash
MUJOCO_GL=egl uv run -m mjlab.scripts.csv_to_npz \
  --input-file path/to/clip.csv \
  --output-name my_clip \
  --input-fps 30 \
  --output-fps 50 \
  --render True
```

3. 若不想用 WandB registry：把生成的 `motion.npz` 拷到 `motions/g1/`，训练时继续传 `--env.commands.motion.motion-file`
4. 公开素材参考：Hugging Face `exptech/g1-moves`（dance / karate 等已 retarget 片段）

**选动作建议（由易到难）：** 平地舞蹈/走路式 → 踢腿/武术 → 侧空翻等大动态。首训先用已缓存的 `lafan_dance1_subject1`。

## 已完成实验（摘要）

| 项 | 结果 |
|----|------|
| 配置 | 4096 envs，续训至 ≈10k iter，单卡 5090，合计约 2.5 h |
| 终点 | reward≈28.6，episode_len≈484，joint_err≈0.87，body_err≈0.059；回放少摔 |
| 权重 | `logs/.../2026-12-11_11-57-33/model_9999.pt`（不入库） |
| 曲线 | `experiments/2026-12-11-g1-tracking-{3000,10000}-curves/` |

无真机时不宜反复换 clip 刷分；下一阶段见 [08-sim-deploy-multiskill.md](08-sim-deploy-multiskill.md)。

## 与 Velocity 主路径关系

- Tracking 本阶段已收口；理解全身跟踪 MDP 的目的已达到  
- Velocity 指令条件 loco 仍可作并行线；常驻平衡/起身优先于再刷一条舞
