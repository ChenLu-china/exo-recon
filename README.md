# Syna Exo Recon

管理开源 Harness 在已标定 GoPro 静态场景上的重建实验。各项目使用官方环境和入口，本仓库管理源码版本、输入、Prompt、实验记录与结果。当前主线为 AHA-3D 多视角重建，同时保留 Mathes 单图实验与 FLiTo 资产生成工具。

## AHA-3D 多视角重建

从 [实验说明](experiments/aha3d/README.md) 查看 Docker 构建、Pi3X 几何参考、SAM3 物体分割和 Codex CLI 双轮修正步骤。参见 [项目架构](docs/architecture.md) 和 [实验路线图](docs/ROADMAP.md)。

`dual_001` 使用五路去人修复图建模，第六路仅用于独立验证。第一轮达到一小时上限后，使用官方验证器检查已保存的 Blender 场景，再从独立副本完成第二轮。留出视角有效区域的 RGB 平均绝对误差由 20.66 降至 20.12（满量程 255）。这是单个场景的图像对比，几何精度仍需独立测量。

仓库保存代码、配置、版本锁、实验说明和可视化工具。原始数据、相机标定、模型权重、密钥、第三方检出及 `runs/` 下的场景和渲染结果保留在本地。使用外部模型时请遵守各自许可，调用 ModelGo 会产生费用。

## Mathes GPU 容器

独立的 [Mathes 部署与运行说明](docker/mathes/README.md) 包含模型来源、许可和 API 配置。构建后运行 `./docker/mathes/run.sh bash`，或直接执行 `./docker/mathes/run.sh check` 离线检查 MCP。
本地生成和编辑图片需另外启动 [Qwen 图像服务](docker/qwen/README.md)。两个接口可通过 `./docker/mathes/run.sh qwen-smoke` 连续验证。

## 公共开发容器

在 Linux 上使用 Docker Engine 和 Compose 插件。从仓库根目录执行，首次构建需要联网。

```bash
./docker/run.sh build
./docker/run.sh test
./docker/run.sh                       # 进入交互式 Bash，exit 后删除容器
```

如果 Debian 官方源下载缓慢，可使用 `./docker/run.sh build --build-arg DEBIAN_MIRROR=https://mirrors.tuna.tsinghua.edu.cn`。构建脚本会传入宿主机已有的 HTTPS 代理及其例外设置。

也可以直接执行单条命令。已有 deps/mathes 或 data/demo 时分别跳过相应步骤。

```bash
./docker/run.sh vcs import --input repos.lock.yaml
./docker/run.sh python tools/demo.py data/demo
./docker/run.sh syna-exo-recon mathes_demo docker_trial_001
```

实验文件保存在宿主机 runs/。准备真实数据后，执行 `./docker/run.sh syna-exo-recon mathes_gopro trial_001`。修改 Python 代码、配置或 Prompt 后直接重跑，修改依赖或 Dockerfile 后重新构建。

默认不分配 GPU。宿主机已安装 NVIDIA Container Toolkit 时，使用 `GPU_ID=2 ./docker/run.sh gpu nvidia-smi -L` 检查指定物理卡，或用 `GPU_ID=2 ./docker/run.sh gpu` 进入单卡容器。省略 GPU_ID 时 gpu 命令选第 0 卡。实验配方中的 gpu_ids 是记录字段，不控制容器。

镜像包含 Python 3.10、Git、vcstool、OpenCV、项目及测试依赖。Mathes、Blender、PyTorch 和模型权重仍按各自官方环境管理。容器运行时以宿主用户身份读写整个项目目录，未挂载宿主用户主目录。容器内临时安装的包在退出后丢失。

### 外部存储

可将仓库根目录的 `weights` 和 `runs` 分别设为指向外部目录的绝对符号链接。用 `./docker/run.sh` 启动公共开发容器时，脚本会一并挂载链接目标。用 `df -h weights/ runs/` 核对实际存储盘。迁移后应重启仍挂载旧目录的服务，验证读写后再释放旧副本。

## 本地 Python 环境（可选）

从仓库根目录执行。已有本地环境可直接激活，已检出的依赖无需重复导入。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,repos]'
vcs import --input repos.lock.yaml
```

使用合成场景检查目录和归档流程。已有 data/demo 时跳过生成步骤。每次指定新运行 ID，旧目录不会覆盖。

```bash
python tools/demo.py data/demo
syna-exo-recon mathes_demo trial_001
```

打开 runs/mathes/demo/trial_001/run.yaml 查看实验计划。此命令仅在本地准备文件，不启动智能体、调用 API 或占用 GPU。

## 第一次真实实验

1. 按 [GoPro 输入约定](docs/datasets/gopro.md) 整理 data/gopro/scene_001/scene.json 和图像。
2. 在 [实验配方](configs/experiments/mathes_gopro.yaml) 中填写实际场景名和一个相机 ID。默认 cam0 仅为示例。
3. 执行 `syna-exo-recon mathes_gopro trial_001`，按 [Mathes 操作说明](experiments/mathes/README.md) 运行官方项目并保存结果。

## 导航

- [项目路线图与 Harness 选型记录](docs/ROADMAP.md)

- [三维场景查看器与离线导出](viewer/README.md) · [打开本机网页](http://127.0.0.1:3000/)

- [仓库架构、归档格式和网页计划](docs/architecture.md)
- [七个项目的实验优先级](docs/methods/README.md) · [Mathes 介绍](docs/methods/mathes/overview.md)
- [8 卡 5090 容量评估](docs/hardware.md) · [开发约定](AGENTS.md) · [变更记录](CHANGELOG.md)

## 验证

```bash
python -m pytest -q
ruff check .
ruff format --check .
```
