# AHA-3D 多机位模块试验

[论文第 4 节](https://arxiv.org/pdf/2612.15487)将语义决策、几何反馈、参数拟合分工。首轮由当前 Codex 会话直接调用 [上游 1.1 工具](https://github.com/KevinXu02/aha-3d/tree/5b42a1e8c88b4256055da00b1c44d1dc8fff63d2/docs/minimum_tools)。未启动官方自主会话。Minimum Mode 的模型名只用于检查配置。上游代码和 Skills 采用 Apache-2.0，本轮未引入额外权重。

新实验默认使用完整去人修复图，人物区域不填灰。独立的有效掩码只约束测量和验证。仅复查历史 modules_001 时使用 `--legacy-gray`。

## modules_001

归档位于 `runs/aha3d/scene_001/modules_001/`。输入是 1920 × 1080 同步去畸变图像，按 GX010429、GX010436、GX010505、GX011465、GX018036 顺序映射到 0–4。米制 OpenCV W2C 求逆为 C2W，每台相机保留独立 K。有效掩码为 255 且人物排除掩码为 0 的像素才可取点，其他区域填灰。录像与标定的对应仍待独立核验。

1. `start.py` 调用官方 load_inputs、Survey 和 prepare_starter_scene。check-config 和 dry-run 通过，缺少 SAM3 及深度的警告见 config-check.log。
2. 会话在 640 × 360 预览上选语义角点，`measure.py` 映射回原分辨率，过滤无效点和两处不可靠匹配后调用 Survey.triangulate。`layout.py` 使用长桌方向、近似竖直方向和 0.75 m 桌高假设建立局部坐标，保存到 geometry.json。Survey.rectify 提取海报和窗帘贴图。
3. `model.py` 按测量和观察编写 Blender 场景，货架内容、三脚架、柜体等含估计和重复的简化结构。第二张桌子的初值来自选点后的粗估，SciPy 以五个二维观测拟合桌面两端、深度方向位置和高度。未使用论文的 Pi3X、SAM3、深度驱动的位姿解算器或光照优化。初始和最终场景都在拟合后生成，随后分别调用官方 preview_compare。此过程没有证明自主发现和修正错误的能力。
4. 官方 verify_scene 检查五个相机关键帧、外部依赖和贴图。初次检查发现重复语义根，分组修复后 Workbench 在 GPU 0 上通过 Vulkan 完成渲染。另用 OptiX Cycles 渲染材质图。采样峰值见 resources.json。GLB 为去外围墙展示版，完整相机和墙体见 final.blend。
5. 冻结模型后才读取 GX018087 进行评测。其五处可见标记由会话在缩小图上粗选，原分辨率中位误差 11.8 px，范围 1.7–30.7 px。训练侧另一张桌子的五个角点观测平均误差从 19.9 降至 5.5 px，四处改善，一处从 1.5 增至 4.0 px。两组观测对象不同。门、椅子、线缆和小件缺失，灯光偏亮。暂不据此定版 Harness。

## 复查

复用本地 Mathes 镜像的 Blender，在独立 Python 3.11 venv 中安装 AHA-3D。下列命令从仓库根目录执行。使用新工作目录，避免将已有评测结果带入新的建模过程。

```bash
DOCKER_CONFIG="$PWD/.cache/aha3d/docker" docker/aha3d/build.sh --network host
export AHA_WORK="$(mktemp -d)"
python experiments/aha3d/prepare.py data/prepared/gopro/scene_001/rectified_001 "$AHA_WORK/input" --legacy-gray
origin=runs/aha3d/scene_001/modules_001/native
cp "$origin"/{start.py,layout.py,measure.py,model.py,build.sh,compare.sh,render.py} "$AHA_WORK/"
mkdir "$AHA_WORK/work"
cp "$origin/work/compare.json" "$AHA_WORK/work/"
docker/aha3d/run.sh python start.py
docker/aha3d/run.sh aha3d check-config --config /work/run.json
docker/aha3d/run.sh aha3d run --config /work/run.json --dry-run > "$AHA_WORK/dry.log"
docker/aha3d/run.sh python - <<'PY'
import json
c = json.load(open("context.json"))
c.update(json.load(open("dry.log"))["pipeline_config"])
c["workbench_device"] = "gpu"
json.dump(c, open("context.json", "w"))
PY
docker/aha3d/run.sh python layout.py
docker/aha3d/run.sh bash build.sh
docker/aha3d/run.sh blender -b -t 8 --python-exit-code 1 -P render.py -- 0 1 2 3 4
```

脚本只适合这一组机位和场景。归档 native/ 内的 held.json、evaluate.py 和 view5.png 仅供冻结后评测。查看器位于 [本机 8022](http://127.0.0.1:8022/)，归档的 native/site 可单独作为静态目录提供服务。

## 官方 Minimum Mode 双会话配置

`docker/aha3d/modelgo.sh` 只读挂载宿主 Codex 可执行文件。容器使用临时 CODEX_HOME 和独立的 Responses 配置，不读取宿主 ChatGPT 登录。显式选择 `gpt-6.2-astra`、`gpt-6.3-astra` 或 `gpt-6.1-sol`，同一次实验的两个会话使用同一模型。每个模型使用独立工作目录。

```bash
model=gpt-6.3-astra
export AHA_WORK="$(mktemp -d)"
python experiments/aha3d/prepare.py data/prepared/gopro/scene_001/rectified_001 "$AHA_WORK/input" --repaired
docker/aha3d/modelgo.sh check "$model"
```

`check` 断网运行官方配置检查和 dry-run。完整修复图与独立有效掩码一起保存，排除 GX018087。掩码使用和相机自身遮挡检查已写入任务要求，需复核 Agent 实际执行情况。

以下两条命令会使用 ModelGo 额度。密钥优先取环境变量 MODELGO_API_KEY，缺省时读取 docker/mathes/.env 同名项。smoke 只提交合成图片和随机文件测试。run 允许官方 Agent 读写专用目录、执行本地工具并向模型发送照片及工具输出。只挂载本次实验的独立目录，避免包含密钥或留出资料。两轮共用 3600 秒超时，费用上限依赖平台设置，开始前核对余额。日志保存在 output/minimum 下，分享前先脱敏。

```bash
docker/aha3d/modelgo.sh smoke "$model"
docker/aha3d/modelgo.sh run "$model"
```

## Pi3X 几何参考（B 组）

使用上面的构建命令，先按 repos.lock.yaml 检出 aha-3d、Pi3 和 sam3。沿用同一个 syna-exo-recon:aha3d 镜像，AHA 使用 Python 3.11，Pi3X 使用 /opt/pi3x-env 内的 Python 3.10，复用基础镜像的 PyTorch 2.8.0+cu128。未编译 RoPE2D 扩展，使用 PyTorch GPU 实现。无需额外服务。未设置 AHA_PI3X 时按原 A 组运行，不挂载权重。两组分开工作目录。

[Pi3 源码](https://github.com/yyfz/Pi3/tree/a65e87ee9fb84ee4fd7a15ff8d8a26d16119da99)采用 BSD-3-Clause，第三方组件另遵循各自许可。[Pi3X 多模态权重](https://huggingface.co/yyfz233/Pi3X/tree/bb1deea4d7423de5b30691739cb451a3f57dc1d5)采用 CC BY-NC 4.0，仅限非商业使用。fetch-pi3x.sh 固定版本和 SHA-256，仅首次下载，保存在 weights/pi3x，容器只读挂载。

```bash
docker/aha3d/fetch-pi3x.sh
export AHA_PI3X=1 GPU_ID=0 AHA_WORK="$(mktemp -d)"
.venv/bin/python experiments/aha3d/prepare.py data/prepared/gopro/scene_001/rectified_001 "$AHA_WORK/input" --repaired
docker/aha3d/run.sh /opt/pi3x-env/bin/python /scripts/pi3x_reference.py
docker/aha3d/modelgo.sh check gpt-6.3-astra
docker/aha3d/run.sh python /scripts/check_pi3x.py
```

以上 check 离线检查双轮配置，不调用 ModelGo。启动前核验输入文件摘要。使用五路修复 RGB，排除 GX018087。按 OpenCV 像素中心缩放 K 到 672×378，向模型传入内参和相机到世界的米制位姿。用十对相机基线长度比的中位数调整预测 Z，按原标定反投影。排除人物及无效区、边缘、非正深度和置信度不高于 0.5 的点。保留原始预测位姿供诊断。

实测归档在 runs/aha3d/scene_001/pi3x_002。GPU 0 为 RTX 5090，前向 2.51 秒，含共享盘加载和导出约 65 秒，峰值 PyTorch 分配 8504 MiB。Survey 读入 1,025,648 点，五路深度均有效。尺度系数 1.02474，校正后最大基线相对差 0.974%。在其他机位有效像素上比较投影 Z 与最近像素的预测 Z，含遮挡，1,416,722 次比较的绝对差中位数 1.39 cm，P90 为 19.0 cm。仅衡量预测间一致性，不能作为真实精度或留出视角评测。该次测试未启用 SAM3。

## 同镜像 SAM3 与 Pi3X 联测

使用 [Meta SAM3](https://github.com/facebookresearch/sam3/tree/8a0d491a3db545df8ef4a72893a01dbb5de8a33d) 静态图像接口及用户上传的 SAM3 原版 sam3.pt，权重上游提交未知。源码和权重适用 SAM License（2025-11-19）。镜像内 /opt/sam3-env 使用 Python 3.10、NumPy 1.26.4，复用 PyTorch 2.8.0+cu128。仅 AHA_SAM3=1 时只读挂载该文件并注册 runtime.sam3。SAM3.1 multiplex 未使用。旧工作目录绑定原配置，切换模型组合时另建目录。

从仓库根目录执行。以下步骤复用已验收的 Pi3X 结果，离线运行官方 sam3_measure，无需 API Key。若未保留归档，请按上节在新目录生成 pi3x 后启用 SAM3 再执行 check。

```bash
echo '9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e  weights/mathes/weights/sam3/sam3.pt' | sha256sum -c - || exit 1
export AHA_SAM3=1 AHA_PI3X=1 GPU_ID=0 AHA_WORK="$(mktemp -d)"
.venv/bin/python experiments/aha3d/prepare.py data/prepared/gopro/scene_001/rectified_001 "$AHA_WORK/input"
cp -r runs/aha3d/scene_001/pi3x_002/pi3x "$AHA_WORK/"
docker/aha3d/modelgo.sh check gpt-6.3-astra
docker/aha3d/run.sh python /scripts/check_sam3.py
```

归档 runs/aha3d/scene_001/sam3_001 复用 pi3x_002 标定和五张完整去人图，排除 GX018087。GPU 0 为 RTX 5090，整次验证 23.57 秒，nvidia-smi 每 200 ms 采样的整卡峰值 6112 MiB。置信阈值 0.3，按 desk、shelving unit、tripod 分别得到 65024、17148、9662 个有效观测点。脚本将原尺寸布尔掩码按最近邻缩至 Pi3X 网格，再与有效像素求交，逐点核对官方输出。sam3/summary.jpg 按机位和类别排列。各类可能合并多个实例，跨视角可重复观测，禁止直接把类别包围盒当成单件物体尺寸。

## 双轮结果可视化

[旋转查看](http://127.0.0.1:8022/dual/) 或 [留出视角对比](http://127.0.0.1:8022/dual/?view=GX018087)。已转发端口时在原站点根地址后追加 `dual/`。归档 `runs/aha3d/scene_001/dual_001/site/GoPro-3D.html` 可直接离线打开。GLB 为局部坐标的去墙预览，原始标定、光照和完整几何以 evaluation/ 下的 Blender 文件为准。
