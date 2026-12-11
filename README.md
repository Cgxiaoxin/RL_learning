# 机器人运动控制强化学习

用 **uv + mjlab**（MuJoCo Warp / RSL-RL）做机器人运动控制强化学习：笔记、可复现实验、锁定依赖。

## Clone 后装环境

见 **[uv + mjlab 安装](notes/03-uv-mjlab-setup.md)**。摘要：

```bash
cd RL_learning
export UV_DEFAULT_INDEX="https://mirrors.cloud.tencent.com/pypi/simple"  # 可选；NVIDIA 大 wheel 若 616 改 pypi.org
uv python pin 3.11
uv sync
uv run python -c "import mjlab, torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)"
```

`.venv/`、`logs/`、`*.pt` 已在 `.gitignore`。

## 工程要素（面试清单）

1. 观测有没有 base 线速度？真机怎么来？  
2. 动作是位置目标还是力矩？scale / offset？  
3. PD + decimation + episode 时长？  
4. DR / 推扰开了哪些？  
5. 评价看 **跟踪误差 + 摔倒/早停**，不只看 total reward  

## 文档索引

- [入门与硬件](notes/01-rl-locomotion-getting-started.md)
- [进度清单](notes/02-learning-roadmap.md)
- [安装复现](notes/03-uv-mjlab-setup.md)
- [G1 中层 / Velocity 版块](notes/04-g1-rl-midlevel-controller.md)
- [MDP + PPO 研读](notes/05-mdp-ppo-reading-guide.md)
- [G1 Tracking 跳舞](notes/06-g1-tracking-dance.md)
- [SuperMimic 对照](notes/07-supermimic-research.md)
- [仿真 · 部署 · 多技能](notes/08-sim-deploy-multiskill.md)
- [实验记录](experiments/README.md) · [Tracking 10k 主实验](experiments/2026-12-11-g1-tracking-dance-10k.md)

## 当前进度（摘要）

- Cartpole 冒烟已过；**G1 Tracking 10k @ 4096 envs 已验收**（能跟、少摔）  
- 本栈 = **MuJoCo + Warp + mjlab + PPO**（viser 可视化）  
- **下一阶段**：自建场景（URDF→仿真）→ 抗扰站立/起身 → 再谈抓取与真机 ONNX；多技能见 [08](notes/08-sim-deploy-multiskill.md)  
- SuperMimic 旁路：`../supermimic_ws`（Python 3.13；CUDA 包用官方源）
