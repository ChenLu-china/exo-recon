# Mathes 单图实验

1. 可先使用 [Mathes GPU 容器](../../docker/mathes/README.md) 部署本地组件。手动部署时在独立环境打开 deps/mathes，遵循锁定版本的 [部署指南](https://github.com/adamcwan/mathes/blob/9aa7c23bbcd73d5ae2a0275d06a670c9ad18c06d/DEPLOYMENT.md) 配置 Blender、模型、服务、MCP 和 Skill。密钥留在本机。使用托管服务前确认素材允许外发。
2. 在管理仓库根目录运行 README 的实验准备命令。检查输出目录的 run.yaml、输入机位和 method.dirty。默认选择一张原图，外参保留在本地用于后续评估。
3. 在 Mathes 会话只附上本次 inputs/ 内的图片，使用本次 prompts/single_view.md。按官方方式执行。记录实际使用的 Prompt、模型、工具和运行环境。手工将状态改为 running。
4. 将上游输出完整复制到 native/，保留 Blender 引用的资产相对路径。在 artifacts/ 放预览图。将脱敏日志放入 logs/。填写 metrics.json、resources.json 和 notes.md，最终标记 completed 或 failed。

此流程不自动安装上游依赖、调度 GPU 或执行重建。当前配方只支持单视图。
