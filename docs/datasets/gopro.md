# GoPro 相机输入约定

执行 `python tools/demo.py data/demo` 后，复制生成的 data/demo/scene.json 作为模板。每台相机选同一静态场景的一张清晰图片，按原始像素方向提供，路径相对 JSON。五帧暂按五机各一帧理解。若是每机五帧，先按时刻分组跑五次，固定机位重复采样可降噪，但不会增加基线。

- 顶层固定为 schema 1、unit 为 m、convention 为 opencv_w2c，views 至少两项。每项有唯一 id、image、size（宽、高）、K（零倾斜 3×3 像素内参）、model、distortion 和 world_to_camera（4×4）。
- 使用列向量，X_cam = R X_world + t，相机右、下、前为正。相机中心为 −Rᵀt。若源数据为相机到世界，先取逆。毫米平移除以 1000。用标定板角点回投和卷尺基线核实方向及尺度。
- 已去畸变图用 pinhole、空数组和对应的新 K。原片按标定模型选择 fisheye 的 [k1,k2,k3,k4] 或 opencv 的 [k1,k2,p1,p2]，可追加 k3 或 k3,k4,k5,k6。勿按品牌猜模型。读取忽略 EXIF 旋转。检查 GoPro 视场、分辨率、裁剪和电子防抖与标定一致。动态裁切可能导致固定 K 失效。
