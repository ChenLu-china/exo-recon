# Apple FLiTo 单物体资产生成

这是 Harness 的备选工具。输入为单物体图片，导出 3D Gaussian PLY 和带顶点色的 SDF 网格 GLB。输出位于模型自身的物体坐标系，没有 GoPro 相机 ID、世界位姿或米制尺度。Mathes 仍使用原来的生成服务。当前仅部署官方 infer，未启用训练或实验性 PBR。

[上游代码](https://github.com/apple-aiml-research/ml-flito/tree/8eb704e8fc34c09b86e939cfe105ced95a1cb78c) 和子模块通过 repos.lock.yaml 固定。部署前阅读上游 [代码许可](../../deps/ml-flito/LICENSE)、[模型许可](../../deps/ml-flito/LICENSE_MODEL) 和 [第三方说明](../../deps/ml-flito/ACKNOWLEDGEMENTS)。Apple 权重限非商业科学研究，默认抠图 BRIA RMBG-2.0 也限非商业用途。DINOv2 ViT-L/14 reg4 使用 Apache-2.0，TRELLIS-image-large 的稀疏 VAE 使用 MIT，VGG16 权重遵循 torchvision 的来源条款。

## 启动

在仓库根目录执行。已部署的机器直接从 start 开始。需要 Linux x86_64、Docker 和 NVIDIA Container Toolkit。本机为 RTX 5090 的计算能力 12.0 编译。启动时为 TRELLIS 显式指定 xFormers，与 FLiTo Demo 的首选后端一致。

```bash
GPU_ID=6 ./docker/flito/setup.sh
GPU_ID=6 ./docker/flito/run.sh start
./docker/flito/run.sh logs
./docker/flito/run.sh check
./docker/flito/run.sh stop
```

start 只负责后台启动。初次预热会编译内核，等日志出现 Uvicorn 后访问 [本机界面](http://127.0.0.1:8016/)。按 Ctrl+C 退出日志不影响服务。远程访问可使用 `ssh -L 8016:127.0.0.1:8016 用户@服务器`。如需改端口，在 start 和 check 时设置相同的 FLITO_PORT。GPU_ID 是宿主机物理卡号，容器只暴露该卡，内部编号为 cuda:0。停止前下载所需资产至 runs/flito/，页面会话缓存不作归档。

## 环境和模型

- 宿主机的 deps/ml-flito 保持独立检出。脚本导出源码到 .cache/flito/work，只在副本中设置 TORCH_CUDA_ARCH_LIST。Pixi 0.82.0 按上游锁文件创建 Python 3.11、PyTorch 2.9.1 和 CUDA 12.8 环境，然后执行官方 post-install。缓存包含绝对路径，迁移目录后需要重建。
- [Apple FLiTo](https://huggingface.co/apple/FLiTo/tree/71f2c7acec78052066baf44b5d54f5b305ed76d7) 使用 flito_1step.ckpt 和 lito_new_ft_voxel.ckpt。共九个模型及配置文件放在 weights/flito/，按 [SHA-256 清单](../../docker/flito/weights.sha256) 核验后只读挂载。无需 OpenAI API Key。
- 本机首次安装时 Pixi 下载较慢，已用同一 infer 锁文件中经 SHA-256 校验的 PyPI 包和对应 Git 提交在 Pixi 环境内安装，并按上游版本分别构建扩展。启动时使用 pixi run --as-is，避免重新解析依赖。

## 单图验证

服务就绪后使用 Python 3 和 curl，指定一张本地图片和一个尚不存在的输出目录。脚本调用官方预处理、生成和 SDF 解码接口，检查返回状态及文件头，保存 object.ply、object.glb 和 results.json。

```bash
python docker/flito/smoke.py runs/qwen/teapot.png runs/flito/trial_001
```

本机验证使用物理 GPU 6（RTX 5090，驱动 580.178.04）、xFormers 0.0.33.post2、默认 518 像素条件输入和 BRIA 自动抠图。用同一张本地 Qwen 茶壶图做两次独立推理，未指定随机种子。预热后包含上传、抠图、生成和两次下载的用时分别为 2.42 秒和 2.38 秒。首轮 PLY 有 511,744 个高斯，GLB 含 274,460 个顶点和 548,770 个三角面。用 trimesh 重新读取两份文件，坐标有限，GLB 索引在范围内，未经修补的网格未完全闭合。第二轮产生 549,072 个三角面。

首轮从服务启动至文件下载结束，每 200 毫秒采样一次 nvidia-smi，整卡占用峰值为 28,886 MiB，包含模型常驻和缓存。数据仅代表当前样例。原始记录在本机 runs/flito/ 下的 gpu6.csv、server.log、results.json 和 recheck_001/。
