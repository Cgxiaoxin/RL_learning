# 实验记录

有意义的 run 另存独立 Markdown；`.pt` / `logs/` 不入库。曲线图可进 `experiments/<name>-curves/`。

## 目录

| 记录 | 说明 |
|------|------|
| [2026-11-26-cartpole-smoke.md](2026-11-26-cartpole-smoke.md) | Cartpole 冒烟 |
| [2026-12-11-g1-tracking-dance-10k.md](2026-12-11-g1-tracking-dance-10k.md) | **G1 跳舞 Tracking → 10k**（主表） |
| `2026-12-11-g1-tracking-3000-curves/` | 0–3k 曲线 |
| `2026-12-11-g1-tracking-10000-curves/` | 合并至 10k 曲线 |

## 模板

```markdown
# 实验名称

- 日期：
- 目标与假设：
- 机器、GPU、驱动：
- 代码版本、依赖版本：
- 任务、环境数量、随机种子：
- 运行命令及关键配置：
- 与基线的唯一主要变化：
- 耗时、吞吐、显存：
- 结果：奖励、跟踪误差、摔倒/早停、曲线路径：
- 结论、问题与下一步：
```
