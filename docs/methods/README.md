# Harness 方法目录与实验优先级

**当前优先验证 AHA-3D 能否承担多视角 Harness。** 已检出并锁定 [1.1 分支的 5b42a1e](https://github.com/KevinXu02/aha-3d/tree/5b42a1e8c88b4256055da00b1c44d1dc8fff63d2)，已完成[模块试验](../../experiments/aha3d/README.md)，下一步验证官方自主修正。Mathes 和 FLiTo 已有初步结果，先保留作对照。

## 七个项目的排期

星级表示与六路已标定 GoPro 静态场景重建的相关性，未做统一质量评测。优先级决定投入顺序。P0 为当前主线，P1 在首轮 Harness 验证后按缺口评估，P2 按具体需求选用。代码公开情况按本轮调研记录，接入前复核版本和许可。

| 优先级 | 项目 | 相关性 | 输入 | 编排方式 | 场景或资产表示 | 代码与本地进度 |
|---|---|---|---|---|---|---|
| P0 | [AHA-3D](https://github.com/KevinXu02/aha-3d) | ★★★★★ | 多张照片或视频，可提供标定 | Codex | Blender Mesh | 已部署，已验证五路模块调用 |
| P1 | [ARC3D](https://github.com/nicolasugrinovic/ARC3D) | ★★★★★ | 多相机视频 + LiDAR | Codex | Blender Mesh | 代码已公开，优先研究跨视角选图和工具编排 |
| P1 · 等待发布 | [Splagent](https://github.com/XuqianRen/Splagent) | ★★★★★ | 多视角 RGB + 已有 3DGS | VLM Agent | 3DGS 空间参考 + 独立资产 | 完整代码待发布，需评估稀疏视角能否提供可靠空间参考 |
| P2 · 资产扩展 | [Apple FLiTo](https://github.com/apple-aiml-research/ml-flito) | ★★★★ | 单物体裁剪图 | 官方演示 LLM 调用，本地用 Codex 编排 | Gaussian / Mesh | 生成模型已开源，已验证 Gaussian 资产，待接入多视角 Harness |
| P2 · 仿真参考 | [LiteReality-Agent](https://github.com/LiteReality/LiteReality-Agent) | ★★★★ | RGB-D + RoomPlan | Agent | 可交互仿真场景 | 代码已公开，现有 GoPro 数据缺少对应深度和 RoomPlan |
| P2 · 反馈参考 | [BlenderAlchemy](https://github.com/ianhuang0630/BlenderAlchemyOfficial) | ★★★ | 参考图像 | VLM 迭代优化 | Blender | 已开源，按需参考渲染反馈和修改记录 |
| P2 · 已有对照 | [Mathes](https://github.com/adamcwan/mathes) | ★★★ | 单张参考图，未传入标定 | Codex 多智能体 | Blender Mesh | 已开源，已有单视角初步结果，暂停功能扩展 |

## 框架选型

以[项目路线图](../ROADMAP.md)为准。先验证固定相机、多视角自动修正和可复查性，再决定是否采用 AHA-3D。六路展示和资产扩展排在选型之后。

## 已有实验如何复用

- [Mathes 方法卡](mathes/overview.md)和[操作说明](../../experiments/mathes/README.md)用于回查单视角生成、场景组装和渲染修正。对比时注明本地替换的模型和服务。
- [FLiTo 推理环境](../../experiments/flito/README.md)用于单物体资产实验。后续在同一 Harness 中固定裁剪图、相机和评分区域，优先比较 Gaussian 资产的跨视角一致性、放置尺度、耗时和峰值显存。场景组装和位姿修正由 Harness 负责。
