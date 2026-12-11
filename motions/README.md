# 参考运动

| 文件 | 来源 | 用途 |
|------|------|------|
| `g1/lafan_dance1_subject1.npz` | mjlab 官方 demo（GCS `lafan_dance1_subject1`） | G1 Tracking 训练 / 回放 |

NPZ 需含：`joint_pos/vel`、`body_pos_w/quat_w`、`body_lin_vel_w/ang_vel_w`；**须用 mjlab `csv_to_npz` 生成**，勿直接用 Isaac 导出。
