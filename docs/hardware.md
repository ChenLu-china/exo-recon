# 8 × RTX 5090 的使用边界

本机 nvidia-smi 快照显示每卡 32607 MiB 总量、32108 MiB 空闲（31.36 GiB）。拓扑卡间为 PHB 或 SYS。普通单卡进程按所选卡的空闲显存预算，八卡适合独立任务并行。下表为官方条件与容量判断，文末另列本机双模型实测。

下表中的感知和生成模型均按 Harness 可调用的工具评估，实际显存取决于启用的工具、驻留时间与并发数。

| 工作负载 | 依据 | 判断 |
|---|---|---|
| [Mathes](https://github.com/adamcwan/mathes/tree/9aa7c23bbcd73d5ae2a0275d06a670c9ad18c06d) 本地感知 + 托管生成 | 官方参考 RTX 3090 24 GB，轻量组合 MoGe-2 ViT-S 和 SAM 2.1 Hiera Tiny 的约 300 MB 是权重体积 | 单卡有望满足参考路径。VLM、图像和三维服务另计，使用真实素材前确认外发范围 |
| [TRELLIS.2](https://github.com/microsoft/TRELLIS.2#installation) 原版推理 | 官方至少 24 GB，验证 A100/H100 | 具备试跑容量，独占单卡验证算子。Mathes 的 trellis.cpp GGUF 实测见文末 |
| [SAM 3D Objects](https://github.com/facebookresearch/sam-3d-objects/blob/main/doc/setup.md) | 官方至少 32 GB | 接近单卡标称上限，需独占实测，不能保证与其他模型共驻 |
| [VGGT](https://github.com/facebookresearch/vggt) 等多图模型 | 视图数、分辨率、注意力实现与精度影响峰值 | 先按模型预处理尺寸测五图，再测六图。不可按单图线性外推到原始 GoPro 分辨率 |
| 全本地 Harness | 还需指定 VLM、上下文、量化、并发、生成器及 Blender 渲染设备 | 目前无统一峰值。大模型跨卡需推理引擎显式支持分片 |

[部署说明](https://github.com/adamcwan/mathes/blob/9aa7c23bbcd73d5ae2a0275d06a670c9ad18c06d/DEPLOYMENT.md) 中 local_gpu 控制并发。首轮设 1，先单进程单卡。单图 Mathes 输出可编辑 Blender 场景，直接逐张独立生成会产生不同坐标和物体布局。计划在同一 Harness 内维护一个共享场景，用已标定的输入相机核验布局并指导修正。

## 上机记录

- 逐个验证实际 PyTorch、CUDA 扩展和渲染器支持 5090。先用合成或获准样本，固定模型版本和缓存状态。用 CUDA_VISIBLE_DEVICES 绑定进程，进程内首卡为 cuda:0。分别测冷启动、预热后连续三次和并发，包含加载、生成和验证。
- 另开终端执行下列采样，结束按 Ctrl-C。记录每卡空闲基线、最大已用、同时运行任务、图像尺寸、精度、耗时及 OOM。采样为整卡占用，可能漏短峰，PyTorch 阶段另在同步后记录 max_memory_allocated 和 max_memory_reserved，二者不能相加。
- 初始调度建议每张卡保留约 15% 余量，整卡峰值目标约 27 GiB，属于运行建议。先分开感知、资产生成与渲染，剩余卡跑不同场景或留一验证。超预算先减少并发、释放常驻模型或降低输入尺寸并更新 K，再考虑分片。

```bash
mkdir -p runs
nvidia-smi --query-gpu=timestamp,index,uuid,memory.used,memory.free --format=csv -lms 200 > "runs/gpu-$(date +%s).csv"
```

## Mathes 容器单卡离线实测

在物理 GPU 0（RTX 5090，驱动 580.178.04）上使用镜像 syna-exo-recon:mathes（8412c12bdcd8）、PyTorch 2.8.0+cu128，以去人后的 GX010436.png（1920 × 1080）执行 [smoke](../docker/mathes/README.md)。两个模型顺序执行，各测一次。MoGe-2 使用默认 1800 tokens，SAM 2.1 使用中央矩形框。测量来自上游函数的 torch.cuda.max_memory_allocated，不含 CUDA 上下文、其他进程、Blender 或整条重建流程的峰值。

| 工具 | 本次耗时 | PyTorch 峰值 | 结果 |
|---|---|---|---|
| MoGe-2 ViT-S | 1.945 s | 754 MiB | 输出原分辨率深度，有有效正深度 |
| SAM 2.1 Hiera Tiny | 0.957 s | 598 MiB | 输出原分辨率掩码，107389 个前景像素 |

MCP 工具检查返回 tools_ok，Blender 5.2.6 初始化成功。未请求外部推理和生成服务。记录位于 runs/mathes/runtime/vision_smoke.json 和 runs/mathes/runtime/runs/stdio_readiness.json。此检查只验证运行环境，不衡量几何准确度。

## Mathes 本地 TRELLIS.2 网格测试

物理 GPU 1（RTX 5090，驱动 580.178.04），Mathes 9aa7c23 断网容器，trellis.cpp v0.8.1 CUDA 12，TRELLIS.2-4B Q8，512 分辨率，12 步，seed 42，1024 纹理。[安装及运行](../docker/mathes/README.md#本地-trellis2-单图测试)。按顺序测试微软示例，均未命中资产缓存，第二次复用部分 CUDA 编译缓存。nvidia-smi 每 100 ms 采样整卡，基线 2 MiB，峰值可能漏掉瞬时分配。计时取 Mathes host_total_seconds，含 worker 启动，不含 Blender 渲染。

| 单张参考图 | 秒 | 峰值 MiB | 顶点 | 三角面 |
|---|---:|---:|---:|---:|
| [室内模型](https://github.com/microsoft/TRELLIS.2/blob/main/assets/example_image/1c359e94f2d699055c78487c90626cf5f1d7460c8fc04e60a286507e5286a28d.webp) | 142.59 | 4074 | 128982 | 140102 |
| [瓶架](https://github.com/microsoft/TRELLIS.2/blob/main/assets/example_image/25d412fe36aab9f33913bc9f5e2fb1ff6458bdb286bf14397162c672c95d3697.webp) | 62.43 | 3094 | 108236 | 140744 |

两个 GLB 均经 trimesh 回读与 Blender 四视角渲染。运行库警告当前 FlashAttention 内核使用 FP16 累加，长上下文可能产生偏差。室内背墙有推测生成的窗帘，瓶架的部分小物体被简化。结果仅验证从单图生成资产，未评测 GoPro 场景的几何误差或完整 Harness 显存。原始采样和预览位于本机 runs/mathes/trellis-test/。

## Qwen 图像生成与编辑

部署步骤见 [Qwen 服务](../docker/qwen/README.md)。以下为 RTX 5090、驱动 580.178.04、Mathes 派生 Docker 镜像、PyTorch 2.8.0+cu128、Diffusers 0.36.0、BF16 的单次测试。GPU 2 放共享编码器、VAE 和投影，GPU 3–5 各放 20 层。没有使用 GoPro 原图或外部推理服务。

先单独加载 Qwen-Image，生成白底深蓝茶壶，512×512、50 步、seed 42、true_cfg_scale 4.0。模型加载完成后推理 16.31 秒，按 GPU 2–5 排列的 PyTorch 分配峰值为 17266、13063、13064、13064 MiB。仅加载编码器的双参考图测试也通过。

将该图交给 GPU 1 上的 Mathes TRELLIS.2，保持上节的网格参数。直接使用白底图时生成了错误的背景平板，59.43 秒，整卡采样峰值 2670 MiB。另一次用 SAM 2.1 Hiera Tiny 的单框掩码作为 alpha，框为原图左上角起算的 [55,123,457,414] 像素，顺序 x1,y1,x2,y2，前景 58383 像素。此时在 Blender 的四视角预览中未见平板，壶身仍有分面。网格生成 39.25 秒、149426 个三角面，整卡采样峰值 2234 MiB，采样间隔 200 ms。该手工框仅用于诊断，未改变 Mathes 自动生成流程。原始日志和预览保存在本机 runs/qwen/。

### 两套 BF16 权重同时驻留

Mathes 原生 ImageAPI 经内部网络调用本地服务，1024×1024，true_cfg_scale 4.0。以下耗时为模型加载完成后的单次推理，不含容器启动和 HTTP 传输。PyTorch 分配峰值按物理 GPU 2、3、4、5 顺序列出，单位 MiB。

| 输入及目的 | 步数 | 随机数来源和 seed | 秒 | 每卡分配峰值 |
|---|---:|---|---:|---|
| 文本生成黄色扶手椅 | 50 | CUDA 42 | 44.73 | 20517 / 26299 / 26299 / 26299 |
| 扶手椅单图改深青色 | 40 | CPU 0 | 77.86 | 20531 / 26668 / 26668 / 26668 |

两项连续执行时，nvidia-smi 每 250 ms 采样得到整卡峰值 22482 / 27858 / 27860 / 27860 MiB。运行目录 runs/mathes/runtime/qwen/20261220T142435976564Z，采样见 runs/qwen/gpu-final.csv。两次文生图的 PNG 哈希一致，改色结果与独立编辑管线的对照输出也一致。椅子主体和木腿保留，布料纹理有变化。

早期对照 runs/mathes/runtime/qwen/20261220T141848948653Z 使用 50 步、CUDA seed 42 编辑。单参考图耗时 97.53 秒，白底出现彩斑。双图参考将蓝色茶壶放到椅面上，耗时 164.08 秒，仍有轻微背景色块。切换至上表的编辑参数后，单图案例白底恢复正常。此测试同时变更了步数和随机数设置，无法单独归因。未用新参数复测双图，也未评估真实场景或相机几何一致性。
