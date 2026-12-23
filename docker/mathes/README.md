# Mathes 单卡运行环境

本目录用于 Linux x86_64、Docker BuildKit、Compose 与 NVIDIA Container Toolkit。容器内运行 Mathes、Blender、MoGe-2、SAM 2.1 和 TRELLIS.2。主智能体留在宿主端。默认只开放物理 GPU 0，可用 GPU_ID 指定其他卡，容器内使用 cuda:0。

## 从头构建

在仓库根目录执行。已检出锁定版本时跳过导入。构建脚本依赖 Git、curl、sha256sum，首次构建会下载数 GB 的 CUDA 依赖。镜像使用 Git 提交内的 Mathes 和 utils3d，MoGe 和 SAM 2 通过只读挂载加载。

```bash
./docker/run.sh vcs import --input repos.lock.yaml
./docker/mathes/build.sh
./docker/mathes/install-trellis.sh
```

可选用 `./docker/mathes/build.sh --build-arg DEBIAN_MIRROR=https://mirrors.tuna.tsinghua.edu.cn`。权重及 Blender 文件在构建前校验 SHA-256。损坏文件需先移走再重试。上游 SHA 见 [repos.lock.yaml](../../repos.lock.yaml)。更新镜像时重新执行构建脚本。

| 依赖 | 版本与来源 | 许可 |
|---|---|---|
| Mathes、MoGe 源码、utils3d | repos.lock.yaml | MIT |
| SAM 2 源码 | repos.lock.yaml | Apache-2.0，附属代码见上游许可 |
| [MoGe-2 ViT-S](https://huggingface.co/microsoft/moge-2-vits-normal/tree/3e105a1bb4e1b8e432f7533703854b9397fd8905) | 3e105a1，model.pt | CC BY-NC-SA 4.0，含非商业限制 |
| [SAM 2.1 Hiera Tiny](https://huggingface.co/facebook/sam2.1-hiera-tiny/tree/de431c4043854a71d8101e17995dfe596bf101a5) | de431c4，sam2.1_hiera_tiny.pt | Apache-2.0 |
| [Blender](https://download.blender.org/release/Blender5.2/) | 5.2.6 Linux x64 | GPL，附带组件见发行包 |

## 检查和使用

```bash
export GPU_ID=0
image=/inputs/gopro/scene_001/no_people/images/GX010436.png
./docker/mathes/run.sh nvidia-smi -L
./docker/mathes/run.sh smoke "$image"
./docker/mathes/run.sh check --reference "$image"
./docker/mathes/run.sh doctor
./docker/mathes/run.sh bash
```

- data/prepared/ 只读映射到 /inputs，runs/mathes/runtime/ 映射到 /runtime，退出后保留结果。上面的图片来自本地实验，其他机器请替换成实际存在的文件。
- smoke 和 check 强制断网、清空服务密钥，并给上游配置解析器提供本机回环地址。smoke 调用两个官方 GPU 推理函数，用图像中央矩形测试分割，输出 PyTorch 分阶段已分配显存峰值。check 检查 MCP 握手，带图片时初始化 Blender。两项均不依赖付费生成。
- doctor 检查真实服务配置。未配置凭据时会报错并返回非零状态。默认使用 OpenAI Responses、[本地 Qwen 图像服务](../qwen/README.md) 和本地 TRELLIS.2 网格，关闭云端网格与回退。未启用 SAM 3 或细粒度分解。
- 在线 VLM 使用 [ModelGo Responses](https://modelgo.ai/zh/docs/quickstart/quickstart)，地址固定为 `https://api.modelgo.ai/v1`。所有语言与视觉角色含 taxonomy 明确使用 [gpt-6.1-sol](https://modelgo.ai/models/gpt-6.1-sol)。在本目录未跟踪的 `.env` 中设置 `MODELGO_API_KEY`，文件权限设为 600。Compose 仅将此变量映射为容器的 MATHES_LLM_KEY，宿主原 OpenAI 密钥和地址不会传给 ModelGo。请勿分享 Compose 展开配置。
- 从仓库根目录执行 `./docker/mathes/run.sh modelgo-smoke` 可发起一次计费的合成图颜色识别，测试流式 Responses、图像输入、推理与 JSON 返回。真实重建会向 ModelGo 发送参考图、裁剪、渲染和描述，运行前确认数据授权与额度。测试不验证工具调用或完整重建。
- 图像服务继续使用本地 QWEN_LOCAL_KEY，由 Compose 注入 MATHES_GEN_KEY。容器透传 HTTPS_PROXY 和 NO_PROXY，代理需从容器可达。离线检查清空代理与密钥。
- `./docker/mathes/run.sh serve` 为 stdio MCP 入口，供宿主客户端按需启动。容器内文件路径与宿主不同，提示词里的图片应使用 /inputs 路径。可执行 `./docker/mathes/run.sh deploy-skills --destination /runtime/host/.agents/skills --agents-destination /runtime/host/.codex/agents` 生成容器路径版技能。生成文件不自动注册到宿主 Codex。

## 本地 TRELLIS.2 单图测试

已有 Mathes 镜像时只需执行安装脚本，无需重建镜像。脚本校验 [trellis.sha256](trellis.sha256)，安装 [trellis.cpp v0.8.1 Linux CUDA 12](https://github.com/pwilkin/trellis.cpp/releases/tag/v0.8.1)（MIT）和 [Q8 GGUF 七个文件](https://huggingface.co/ilintar/trellis2-gguf/tree/b351a711f70feb136c98297c501a69b28586e594/q8) 到 weights/mathes/trellis_cpp。GGUF 标记为 other，沿用各源模型许可，参见[权重说明](https://huggingface.co/ilintar/trellis2-gguf/blob/b351a711f70feb136c98297c501a69b28586e594/README.md)。校验失败时只移走报错的文件或 .part 再重试。

使用微软示例或将单物体透明背景图片放到 data/prepared/ 下，传入对应的容器路径。

```bash
mkdir -p data/prepared/trellis
curl -fL https://raw.githubusercontent.com/microsoft/TRELLIS.2/main/assets/example_image/1c359e94f2d699055c78487c90626cf5f1d7460c8fc04e60a286507e5286a28d.webp -o data/prepared/trellis/5.webp
echo '789396f34fccf83aad2ee59012bb10fb444c4f7ee9e996727dfa2824536dde52  data/prepared/trellis/5.webp' | sha256sum -c -
GPU_ID=1 ./docker/mathes/run.sh trellis /inputs/trellis/5.webp
```

该命令强制断网、清空密钥，通过 Mathes 的 LocalImageMeshProvider 调用 GPU 后端，使用上游默认 512 分辨率、12 步、seed 42、1024 纹理。输出 glb_path 中的 /runtime 对应宿主 runs/mathes/runtime，旁边的 result.json 和日志记录本次生成。相同输入和配置可能命中缓存，计时前检查 cache_hit。CUDA 编译缓存单独保存在宿主机 .cache/mathes/cuda-cache，容器内路径为 /cuda-cache。可将 mesh.glb 拖入[查看器](../../viewer/README.md)。GLB 为 Y 向上、无物理单位，未估计正面朝向或执行多机位标定配准。
