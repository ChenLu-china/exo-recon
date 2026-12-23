# Mathes 的本地图像服务

使用 Diffusers 0.36.0 和 Transformers 4.57.3，以 BF16 运行官方 [Qwen-Image](https://huggingface.co/Qwen/Qwen-Image/tree/75e0b4be04f60ec59a75f475837eced720f823b6) 和 [Qwen-Image-Edit-2509](https://huggingface.co/Qwen/Qwen-Image-Edit-2509/tree/d3968ef930e841f4c73640fb8afa3b306a78167e)，均为 Apache-2.0。两个模型共享相同的 Qwen2.5-VL 文本编码器和 VAE。版本、Git blob ID 和大文件 SHA-256 见 [weights.lock](weights.lock)。

## 部署

在仓库根目录执行。先按 [Mathes 说明](../mathes/README.md) 构建基础镜像。下载脚本需要 Python 3.10+、curl 和支持硬链接的文件系统。预留至少 110 GB 可用空间。权重只读挂载，不进入镜像。中断时重跑下载命令，哈希不符时移走报错文件再重试。

```bash
python3 docker/qwen/download.py
./docker/qwen/service.sh build
./docker/qwen/service.sh start
./docker/qwen/service.sh status
./docker/qwen/service.sh logs
```

首次启动会在被 Git 忽略的 docker/mathes/.env 末尾写入随机 QWEN_LOCAL_KEY。Mathes 容器将其作为 MATHES_GEN_KEY 使用。服务仅连接内部网络 images，无宿主端口、外部网络和 OpenAI 密钥。Mathes 的视觉语言模型仍使用原有 OpenAI 配置。重新编辑 server.py 后先 stop 再 start。服务空闲时权重仍占显存，执行 `./docker/qwen/service.sh stop` 释放。

[Compose 覆盖文件](compose.yaml) 指定物理 GPU 2、3、4、5。容器内第 0 张运行文本编码器、VAE 和输入输出投影，其余每张各放两个模型的 20 层 Transformer。保持 4 张卡，按需调整物理编号。没有自动 CPU 或云端回退。服务串行推理，两个请求共用一把锁。

## 验证

等待服务状态显示 healthy 后执行以下命令。测试使用 Mathes 原生图像客户端，清空外部 LLM 密钥和代理，生成一把黄色扶手椅，再将椅面改为深青色。每次创建独立目录 runs/mathes/runtime/qwen/，记录 PNG 和 Mathes 请求回执。运行日志包含管线名、耗时和每卡 PyTorch 分配显存峰值。

```bash
./docker/mathes/run.sh qwen-smoke
./docker/qwen/service.sh logs
```

仅实现 Mathes 所需的 OpenAI Images 请求子集，服务地址为 `http://qwen:8000/v1`，模型别名为 `qwen-image+edit-2509`。生成走 JSON 的 `/images/generations`，编辑走 multipart 的 `/images/edits`，接受 1 到 3 张 image[] 参考图。两者要求 Bearer 认证，返回 data[0].b64_json 内嵌 PNG。默认 1024×1024，也接受 512×512。文生图使用 50 步、CUDA 随机数种子 42，编辑使用 40 步、CPU 随机数种子 0。两条管线都在 GPU 推理，true_cfg_scale 为 4.0。单次请求最多 48 MiB，每张图至多 2400 万像素，长短边比不超过 12。超限应拆分实验或另行验证配置。
