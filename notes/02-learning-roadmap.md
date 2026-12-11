# 机器人运动控制强化学习：学习进度与任务

更新日期：2026-12-11。以验收条件为准。

方向说明：Tracking 单条舞 **10k 已验收**（少摔、能跟）。无真机时少刷新舞；下一阶段转向 **自建仿真场景 + 平衡/起身/操作 + 部署与多技能概念**（[08](08-sim-deploy-multiskill.md)）。Velocity 中层 loco（[04](04-g1-rl-midlevel-controller.md)）保留为并行线。

## 当前进度

- [x] 概念闭环 + Cartpole 短训/回放（阶段 1–2）
- [x] mjlab + 5090；G1 Tracking（LAFAN dance）`4096 envs` → **10k iter**，回放少摔
- [x] 实验记录与曲线：`experiments/2026-12-11-g1-tracking-dance-10k.md`
- [x] SuperMimic 旁路仓已 clone；安装须 **官方 PyPI**（腾讯镜像对 `nvidia-*` 易 616）
- [ ] 最小自建 MuJoCo 场景（URDF/MJCF + 推扰站立）
- [ ] RL：抗扰站立 / 倒地起身
- [ ] （稍后）简单操作或 Velocity；真机 ONNX 部署

## 阶段摘要

| 阶段 | 状态 | 要点 |
|------|------|------|
| 1–2 概念 + Cartpole | 完成 | 训练≠回放；日志可复现 |
| 3 Tracking 基线 | **完成** | 3k→续训 10k；指标见表格式实验文档 |
| 4 鲁棒对照 | 可选 | 推扰/摩擦单变量（服务平衡线） |
| 5 自建场景与常驻技能 | **进行中** | 见 [08](08-sim-deploy-multiskill.md) |
| 6 部署 / 多技能 | 概念已写 | `.pt`→ONNX→真机；专家切换 vs 统一策略 |

详细勾选历史与 Cartpole/Go1 条目见 git 历史；本文件保持「当前真相」。

## 记录习惯

1. 有意义的 run → `experiments/*.md` + 必要曲线图  
2. 大文件（`.pt` / 日志）不进 Git  
3. 面试可讲：样本量公式、看哪些标量、续训语义、`motion_file` 与部署对齐清单  

## 下一个具体动作

- [x] Tracking 10k 验收 + 文档落盘  
- [ ] 读 [08](08-sim-deploy-multiskill.md)；列一版「推扰站立」最小 MDP 草稿  
- [ ] 选资产：G1 MJCF 或更简模型，先非 RL 推扰站立脚本  
- [ ] SuperMimic：官方源 `uv sync` 验收后，可选同 motion 短对照（非必须挡主线）
