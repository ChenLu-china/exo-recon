# 场景查看器

默认页面为 http://127.0.0.1:3000/ ，需使用支持 WebGL 2 的浏览器。选择机位后左键旋转、右键平移、滚轮缩放。快捷键 R、H、F 切换旋转、平移和重置，左右方向键切换机位。拖入本地 PLY 或内嵌资源的普通 GLB 可打开其他结果，文件仅在浏览器中处理。Blender 场景需先导出为 GLB。

在仓库根目录执行以下命令。使用 Node 22 和 npm。已有 viewer/public/scene_001 时跳过导出，该脚本拒绝覆盖已有目录。只查看本地模型可以省略 GPU 导出。

```bash
GPU_ID=0 ./viewer/export.sh scene_001
npm --prefix viewer ci
npm --prefix viewer run build
docker compose -p syna-exo-viewer -f viewer/compose.yaml up -d
python3 viewer/offline.py scene_001
```

- 导出使用已构建的 Mathes 断网容器，读取 data/prepared/gopro/场景名/no_people/images/ 下的 PNG。每隔两行两列取一个有效点，存储为二进制彩色 PLY。保留原图色彩和模型的估计尺度，坐标从相机右下前转为右上后。每路独立推理，未用标定外参配准。页面自动缩放居中，网格只供参考。深度按相机负 Z 着色，高度按相机 Y 着色，各视角独立归一化。
- 本次 scene_001 使用 RTX 5090、PyTorch 2.8.0+cu128、Mathes 的 MoGe-2 后端，6 张 1920×1080 去人图各得到 518400 点，最高 PyTorch 分配显存约 755 MiB。各路统计见 viewer/public/scene_001/index.json。权重含非商业限制，详见 [Mathes 文档](../docker/mathes/README.md)。
- 多个场景通过 /?scene=场景名 访问。重新构建后刷新浏览器。服务只挂载 viewer/dist，限制在回环地址。停止命令为 `docker compose -p syna-exo-viewer -f viewer/compose.yaml down`。
- 离线版在 runs/viewer/场景名.html，双击即可打开。它包含该场景的点云和缩略图，按实验数据管理。不要把原片、凭据或其他私有文件放进 viewer/public。上述目录均已排除 Git。

## FLiTo 单图网格

本机 [六机位验证](http://127.0.0.1:3000/?scene=flito_001) 使用 scene_001 的六张去人整帧，各自运行 Apple FLiTo 1-step 默认抠图与 SDF 解码。点击右侧缩略图可放大输入和抠图。各网格在独立的模型坐标系中，未使用标定、未对齐，也没有米制尺度。按官方查看器将 LiTo 的 Z 向上绕 X 轴旋转 −90° 到 Three.js 的 Y 向上，下载保留原轴序。

本地导出目录 viewer/public/flito_001/ 的 index.json 示例见下。每个 ID 对应去人预览 .jpg、官方预处理返回的 RGBA .png、原生网格 .glb。schema 1 点云仍沿用原格式。构建后用 `python3 viewer/offline.py flito_001` 导出离线页面。

```json
{"schema":2,"axes":"lito-z-up","model":"Apple FLiTo · 1-step","views":[{"id":"GX010436","width":1920,"height":1080,"faces":171200}]}
```
