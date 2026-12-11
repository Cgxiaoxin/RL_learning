# SuperMimic 研究备忘（对照当前 PPO Tracking）

更新日期：2026-12-11

旁路工程（勿与 `RL_learning` 的 3.11/PPO 混用）：

```text
/mnt/sdb/cgq/projects/supermimic_ws/
  supermimic/          # 算法仓（Python 3.13）
  mjlab_research/      # 官方旁挂 mjlab 研究分支
```

同动作对照文件（软链到本仓库）：

```text
supermimic_ws/supermimic/motions/g1/lafan_dance1_subject1.npz
→ RL_learning/motions/g1/lafan_dance1_subject1.npz
```

---

## 1. SuperMimic 到底是什么（不是「运控加速插件」）

**一句话：** 在 **人形全身运动跟踪（Motion Tracking）** 上，用「可微世界模型 + 短想象轨迹 BPTT」替代大规模 **model-free PPO**，把算力从「堆 GPU 刷 PPO」改成「一次学共享动力学、多动作摊销」。

| 层面 | 内容 |
|------|------|
| 任务 | G1 全身 **跟参考运动**（跳舞/跑/特技等），与 BeyondMimic / mjlab Tracking 同族 |
| 不是 | 不是专给四足速度跟踪的「PPO 加速器」；也不是在现有 `uv run train Mjlab-Tracking-...` 上加个 flag |
| 核心卖点 | **缩放多动作库时的样本/算力效率**；论文对比的是 SONIC 级大规模 PPO，而非「单条 clip 必快 10 倍」 |
| 运控关系 | 训出来的仍是中层全身跟踪策略；真机 G1 部署是论文结果之一，但你这边第一目标是 **同动作对照收敛速度** |

训练环（每步迭代大致）：

1. 策略在仿真里采数据 → replay（默认 `num_envs=4096`）  
2. 拟合世界模型（动力学 / 奖励 / 终止）  
3. 在模型里滚 H≈32 步，对回报反传更新策略（非 PPO likelihood-ratio）

官方任务：

- `SuperMimic-GenCoord-G1`（广义坐标，优先先用）  
- `SuperMimic-MaxCoord-G1`

---

## 2. 与当前 PPO 基线怎么对照

**路径 A（进行中）** — `RL_learning`：

```bash
uv run train Mjlab-Tracking-Flat-Unitree-G1 \
  --env.commands.motion.motion-file motions/g1/lafan_dance1_subject1.npz \
  --env.scene.num-envs 4096 \
  --agent.max-iterations 3000 \
  --agent.save-interval 200 \
  --gpu-ids '[0]' \
  --agent.logger tensorboard
```

日志：`logs/rsl_rl/g1_tracking/<时间戳>/`

**路径 B（旁路）** — `supermimic_ws/supermimic`（需 Python 3.13 + 独立 `.venv`）：

```bash
cd /mnt/sdb/cgq/projects/supermimic_ws/supermimic
# 首次：uv python pin 3.13 && uv sync
CUDA_VISIBLE_DEVICES=<空闲卡> uv run src/supermimic/scripts/train.py \
  SuperMimic-GenCoord-G1 \
  --motion-file motions/g1/lafan_dance1_subject1.npz \
  --num-envs 4096 \
  --runner.run-name dance1_vs_ppo \
  --runner.max-iterations 3000
```

注意：

- SuperMimic 默认依赖 WandB registry；**本地 `--motion-file` 可绕过**（与 PPO 同 npz）。  
- `max_iterations` 语义与 PPO **不完全等价**（一边是 PPO update，一边是「采集+训 WM+训策略」大循环），对照应报：**墙钟时间、归一化回报/跟踪误差、能否播完参考、摔倒/早停率**。  
- 默认 `max_iterations=1_000_000`；对照实验请显式截断，例如 3000 或按小时停。

---

## 3. 为什么先 4096×3000，而不是直接 3 万？

1. **4096**：与官方 SuperMimic / 常见 BeyondMimic 并行度对齐，对照公平；5090 显存一般吃得下。  
2. **3000**：你已有 1000 iter「能站几秒」的点；3000 是 **短基线**，用来：  
   - 估吞吐（iter/min、显存）  
   - 看曲线是否离开「只会站」进入「开始跟动作」  
   - 给 SuperMimic 定 **同墙钟** 的对照窗口  
3. **3 万**是 mjlab Tracking PPO 的「正式压满」默认量级；单条舞要好看往往需要这个量级，但应在短基线确认命令/显存/指标后再开，避免一次烧很久却配置错。  

PPO 基线节奏已跑完：`1k → 3k → 10k`（见实验文档）。SuperMimic 对照用 **同 motion + 同墙钟**，勿硬对齐 iteration。

---

## 4. 环境差异与安装踩坑

| | RL_learning PPO | SuperMimic |
|--|--|--|
| Python | 3.11 | **3.13** |
| mjlab | PyPI 锁定 | 本地 `../mjlab_research` |
| 入口 | `uv run train Mjlab-Tracking-...` | `uv run src/supermimic/scripts/train.py SuperMimic-GenCoord-G1` |

**腾讯云 PyPI**：普通包可加速；`nvidia-cublas` / `nvidia-cusparse` 等 CUDA wheel 常 **HTTP 616**。双 index 仍可能优先打腾讯并失败。

```bash
cd /mnt/sdb/cgq/projects/supermimic_ws/supermimic
rm -rf .venv
UV_DEFAULT_INDEX="https://pypi.org/simple" uv sync
uv run python -c "import supermimic, mjlab, torch; print(torch.__version__, torch.cuda.is_available())"
```

空闲卡对照（示例）：

```bash
CUDA_VISIBLE_DEVICES=1 uv run src/supermimic/scripts/train.py SuperMimic-GenCoord-G1 \
  --motion-file motions/g1/lafan_dance1_subject1.npz \
  --num-envs 4096 --runner.run-name dance1_vs_ppo --runner.max-iterations 3000
```
