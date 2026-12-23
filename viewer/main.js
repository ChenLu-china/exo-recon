import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { PLYLoader } from "three/addons/loaders/PLYLoader.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import {
  createIcons,
  FolderOpen,
  Camera,
  Orbit,
  Hand,
  ZoomIn,
  ZoomOut,
  Scan,
  Maximize,
  Mouse,
  Video,
  ChevronLeft,
  ChevronRight,
  SlidersHorizontal,
  RotateCcw,
  Grid3x3,
  Axis3d,
  RefreshCw,
  Box,
  Image,
  ArrowUpRight,
  Download,
  X,
} from "lucide";
const $ = (id) => document.getElementById(id);
createIcons({
  icons: {
    FolderOpen,
    Camera,
    Orbit,
    Hand,
    ZoomIn,
    ZoomOut,
    Scan,
    Maximize,
    Mouse,
    Video,
    ChevronLeft,
    ChevronRight,
    SlidersHorizontal,
    RotateCcw,
    Grid3x3,
    Axis3d,
    RefreshCw,
    Box,
    Image,
    ArrowUpRight,
    Download,
    X,
  },
});
const stage = $("stage"),
  scene = new T.Scene(),
  camera = new T.PerspectiveCamera(45, 1, 0.01, 200);
if (!document.createElement("canvas").getContext("webgl2")) {
  $("notice").textContent = "需要 WebGL 2，请开启浏览器硬件加速后刷新";
  throw Error("WebGL 2 unavailable");
}
const renderer = new T.WebGLRenderer({
  antialias: true,
  alpha: true,
  preserveDrawingBuffer: true,
});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
stage.prepend(renderer.domElement);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.autoRotateSpeed = 1.2;
const light = new T.DirectionalLight(0xffffff, 2.1);
light.position.set(3, 6, 5);
scene.add(new T.HemisphereLight(0xffffff, 0xaab3d4, 2.1), light);
const grid = new T.GridHelper(28, 56, 0x515c71, 0x394256);
grid.material.transparent = true;
grid.material.opacity = 0.48;
scene.add(grid);
const axes = [
  ["X", "#fc787d"],
  ["Y", "#8be6ac"],
  ["Z", "#69adff"],
].map(([name, color]) => {
  const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
  g.innerHTML =
    '<line x1="45" y1="45" stroke="' +
    color +
    '" stroke-width="2"/><circle r="9" fill="' +
    color +
    '"/><text text-anchor="middle" dy="3.5" font-size="10" font-weight="bold" fill="#141821">' +
    name +
    "</text>";
  $("directions").append(g);
  return g;
});
function drawAxes() {
  const inv = camera.quaternion.clone().invert();
  axes.forEach((g, i) => {
    const v = new T.Vector3().setComponent(i, 1).applyQuaternion(inv);
    const x = 45 + 32 * v.x,
      y = 45 - 32 * v.y;
    for (const [el, a, b] of [
      [g.children[0], "x2", "y2"],
      [g.children[1], "cx", "cy"],
      [g.children[2], "x", "y"],
    ]) {
      el.setAttribute(a, x);
      el.setAttribute(b, y);
    }
  });
}
let dirty = true;
controls.addEventListener("change", () => (dirty = true));
new ResizeObserver(() => {
  camera.aspect = stage.clientWidth / stage.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(stage.clientWidth, stage.clientHeight);
  if (root) fit();
  dirty = true;
}).observe(stage);
renderer.setAnimationLoop(() => {
  controls.update();
  if (dirty) {
    renderer.render(scene, camera);
    drawAxes();
    dirty = false;
  }
});
let views = [],
  index = -1,
  root,
  cloud,
  original,
  mode = "depth",
  span,
  serial = 0,
  sceneName,
  provider;
const embedded = window.embeddedScene;
const base =
  embedded?.name ||
  new URLSearchParams(location.search).get("scene") ||
  "scene_001";
const palettes = {
  depth: [0xff8961, 0xffe270, 0x68f99b, 0x13e4e5, 0x377afe, 0x9a54f6],
  height: [0x5648d4, 0xff62bb, 0xffb569, 0xfff1a5],
};
function colorize() {
  if (!cloud) return;
  const geo = cloud.geometry,
    pos = geo.attributes.position;
  const box = geo.boundingBox;
  if (mode === "rgb") geo.setAttribute("color", original);
  else {
    const stops = palettes[mode].map((c) => new T.Color(c)),
      color = new T.Color(),
      data = new Float32Array(pos.count * 3);
    const depth = mode === "depth",
      axis = depth ? "z" : "y";
    const range = box.max[axis] - box.min[axis] || 1;
    for (let i = 0; i < pos.count; i++) {
      const value = depth ? box.max.z - pos.getZ(i) : pos.getY(i) - box.min.y;
      const t =
          T.MathUtils.clamp(value / range, 0, 0.99999) * (stops.length - 1),
        k = Math.floor(t);
      color.lerpColors(stops[k], stops[k + 1], t - k);
      if (original)
        color.multiplyScalar(0.2 + 1.04 * Math.sqrt(original.getY(i)));
      color.toArray(data, 3 * i);
    }
    geo.setAttribute("color", new T.BufferAttribute(data, 3));
  }
  document
    .querySelectorAll("[data-mode]")
    .forEach((el) => el.classList.toggle("active", el.dataset.mode === mode));
  $("legend").hidden = mode === "rgb";
  $("legend").firstElementChild.textContent = mode === "depth" ? "近" : "低";
  $("legend").lastElementChild.textContent = mode === "depth" ? "远" : "高";
  $("legend").querySelector("div").style.background = "var(--" + mode + ")";
  dirty = true;
}
function update() {
  for (const key of ["size", "density"]) {
    const el = $(key);
    el.style.setProperty(
      "--fill",
      (100 * (el.value - el.min)) / (el.max - el.min) + "%",
    );
    $(key + "Val").textContent =
      key === "size" ? Number(el.value).toFixed(1) + " px" : el.value + " %";
  }
  if (cloud) {
    cloud.material.size = Number($("size").value);
    const count = Math.round(
      (cloud.geometry.attributes.position.count * $("density").value) / 100,
    );
    cloud.geometry.setDrawRange(0, count);
    $("count").textContent = count.toLocaleString("en-US");
  }
  grid.visible = $("grid").checked;
  $("axis").hidden = !$("axes").checked;
  controls.autoRotate = $("auto").checked;
  dirty = true;
}
function fit() {
  if (!root) return;
  controls.reset();
  controls.target.set(0, 0, 0);
  if (views[index]?.glb) camera.position.set(1, 0.16, 0.03);
  else camera.position.set(0.2, 0.14, 1);
  camera.position.normalize().multiplyScalar(12);
  controls.update();
  // Fit the projected points, including the nearer edges of the camera frustum.
  root.updateMatrixWorld(true);
  for (let iter = 0; iter < 4; iter++) {
    camera.updateMatrixWorld();
    const projected = new T.Box3(),
      v = new T.Vector3();
    root.traverse((o) => {
      const pos = o.geometry?.attributes.position;
      if (!pos) return;
      const matrix = new T.Matrix4()
        .multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
        .multiply(o.matrixWorld);
      for (let i = 0; i < pos.count; i++)
        projected.expandByPoint(
          v.fromBufferAttribute(pos, i).applyMatrix4(matrix),
        );
    });
    const center = projected.getCenter(new T.Vector3()),
      extent = projected.getSize(new T.Vector3());
    const distance = camera.position.distanceTo(controls.target);
    const shift = new T.Vector3(center.x * camera.aspect, center.y, 0)
      .multiplyScalar(distance * Math.tan((camera.fov * Math.PI) / 360))
      .applyQuaternion(camera.quaternion);
    controls.target.add(shift);
    const correction = Math.max(
      extent.x / 1.82,
      extent.y / (stage.clientHeight < 500 ? 1.34 : 1.52),
    );
    if (!Number.isFinite(correction) || correction <= 0) break;
    camera.position
      .add(shift)
      .sub(controls.target)
      .multiplyScalar(Math.pow(correction, 0.73))
      .add(controls.target);
    controls.update();
  }
  dirty = true;
}
function dispose(obj) {
  obj?.traverse((o) => {
    o.geometry?.dispose();
    for (const m of [o.material].flat().filter(Boolean)) {
      for (const t of Object.values(m)) if (t?.isTexture) t.dispose();
      m.dispose();
    }
  });
}
function show(obj, idx, label, source) {
  const box = new T.Box3().setFromObject(obj);
  const extent = box.getSize(new T.Vector3()),
    scale = 6 / Math.max(...extent.toArray());
  if (box.isEmpty() || !Number.isFinite(scale) || scale <= 0) {
    dispose(obj);
    throw Error("模型没有有效几何数据");
  }
  if (root) {
    scene.remove(root);
    dispose(root);
  }
  root = new T.Group();
  root.add(obj);
  scene.add(root);
  root.scale.setScalar(scale);
  root.position.copy(box.getCenter(new T.Vector3())).multiplyScalar(-scale);
  span = extent.multiplyScalar(scale);
  grid.position.y = -span.y / 2 - 0.06;
  cloud = obj.isPoints ? obj : null;
  original = cloud?.geometry.attributes.color;
  $("cloudsettings").hidden = !cloud;
  $("legend").hidden = !cloud;
  document.querySelector("[data-mode=rgb]").disabled = !original;
  if (mode === "rgb" && !original) mode = "depth";
  if (cloud) {
    const geo = cloud.geometry;
    geo.computeBoundingBox();
    const sequence = Uint32Array.from(
      { length: geo.attributes.position.count },
      (_, i) => i,
    );
    for (let i = sequence.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const a = sequence[i];
      sequence[i] = sequence[j];
      sequence[j] = a;
    }
    geo.setIndex(new T.BufferAttribute(sequence, 1));
    colorize();
  }
  let n = 0;
  obj.traverse((o) => (n += o.geometry?.attributes.position?.count || 0));
  index = idx;
  sceneName = label;
  $("scene").textContent = idx < 0 ? label : base;
  $("tag").textContent = idx < 0 ? "本地模型" : "单视角预览";
  const mesh = views[idx]?.glb;
  $("comparison").hidden = !mesh;
  if (mesh) {
    $("scene").textContent = label;
    $("tag").textContent = "单图生成 · SDF 网格";
    $("inputView").querySelector("img").src = views[idx].image;
    $("maskView").querySelector("img").src = views[idx].mask;
    $("quality").textContent = views[idx].faces.toLocaleString("en-US") +
      " 个三角面 · 各机位独立生成，未融合" +
      (views[idx].note ? "。" + views[idx].note : "");
  }
  $("download").lastChild.textContent = mesh ? "下载 GLB" : "下载点云";
  $("current").textContent = label;
  $("model").textContent = source;
  $("countLabel").textContent = cloud ? "可见点数" : "顶点数";
  $("count").textContent = n.toLocaleString("en-US");
  $("resolution").textContent =
    idx < 0 ? "—" : views[idx].width + " × " + views[idx].height;
  $("reference").hidden = $("download").hidden = idx < 0;
  Array.from($("views").children).forEach((b, i) =>
    b.classList.toggle("active", i === idx),
  );
  $("views").children[idx]?.scrollIntoView({
    block: "nearest",
    inline: "nearest",
  });
  $("notice").hidden = true;
  $("shot").disabled = false;
  update();
  fit();
}
function parsePLY(bytes) {
  const geo = new PLYLoader().parse(bytes);
  if (geo.index) {
    if (!geo.attributes.normal) geo.computeVertexNormals();
    return new T.Mesh(
      geo,
      new T.MeshStandardMaterial({
        side: T.DoubleSide,
        vertexColors: !!geo.attributes.color,
      }),
    );
  }
  return new T.Points(
    geo,
    new T.PointsMaterial({ sizeAttenuation: false, vertexColors: true }),
  );
}
function status(msg) {
  $("notice").hidden = false;
  $("notice").textContent = msg;
}
async function load(idx, file) {
  const id = ++serial;
  status("正在载入场景…");
  try {
    let obj, bytes;
    if (file) {
      if (!/\.(ply|glb)$/i.test(file.name))
        throw Error("请选择 PLY 或 GLB 文件");
      bytes = await file.arrayBuffer();
    } else {
      const res = await fetch(views[idx].glb || views[idx].ply);
      if (!res.ok) throw Error();
      bytes = await res.arrayBuffer();
    }
    if (file ? /\.glb$/i.test(file.name) : views[idx].glb) {
      const manager = new T.LoadingManager();
      manager.setURLModifier((url) => {
        if (!/^(blob:|data:)/.test(url)) throw Error("仅支持内嵌资源的 GLB");
        return url;
      });
      obj = (await new GLTFLoader(manager).parseAsync(bytes, "")).scene;
      // Match the official FLiTo viewer. The downloaded GLB stays in LiTo coordinates.
      if (!file) obj.rotateX(-Math.PI / 2);
    } else obj = parsePLY(bytes);
    if (id !== serial) {
      dispose(obj);
      return;
    }
    show(obj, idx, file?.name || views[idx].id, file ? "本地文件" : provider);
  } catch (e) {
    if (id === serial) status("加载失败，请检查 PLY / GLB 文件或重新选择机位");
  }
}
function save(url, name) {
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
}
$("open").onclick = () => $("file").click();
$("file").onchange = (e) => {
  if (e.target.files.length) load(-1, e.target.files[0]);
  e.target.value = "";
};
stage.ondragover = (e) => e.preventDefault();
stage.ondrop = (e) => {
  e.preventDefault();
  if (e.dataTransfer.files.length) load(-1, e.dataTransfer.files[0]);
};
$("shot").disabled = true;
$("shot").onclick = () => {
  scene.background = new T.Color(0x10141c);
  renderer.render(scene, camera);
  save(renderer.domElement.toDataURL(), sceneName + ".png");
  scene.background = null;
  dirty = true;
};
$("download").onclick = () => views[index].glb
  ? save(views[index].glb, sceneName + ".glb")
  : save(views[index].ply, sceneName + ".ply");
$("inputView").onclick = () => $("reference").click();
$("maskView").onclick = () => {
  $("photo").querySelector("img").src = views[index].mask;
  $("phototitle").textContent = sceneName + " · 自动抠图";
  $("photo").showModal();
};
$("reference").onclick = () => {
  $("photo").querySelector("img").src = views[index].image;
  $("phototitle").textContent = sceneName + " · 去人输入图";
  $("photo").showModal();
};
$("close").onclick = () => $("photo").close();
$("reset").onclick = fit;
$("fullscreen").onclick = () =>
  document.fullscreenElement
    ? document.exitFullscreen()
    : stage.requestFullscreen();
for (const name of ["rotate", "pan"])
  $(name).onclick = () => {
    controls.mouseButtons.LEFT =
      name === "rotate" ? T.MOUSE.ROTATE : T.MOUSE.PAN;
    controls.touches.ONE = name === "rotate" ? T.TOUCH.ROTATE : T.TOUCH.PAN;
    $("rotate").classList.toggle("active", name === "rotate");
    $("pan").classList.toggle("active", name === "pan");
    $("gesture").textContent =
      name === "rotate" ? "左键旋转" : "左键平移";
  };
for (const key of ["plus", "minus"])
  $(key).onclick = () => {
    camera.position
      .sub(controls.target)
      .multiplyScalar(key === "plus" ? 0.8 : 1.25)
      .add(controls.target);
    controls.update();
  };
for (const el of document.querySelectorAll("aside input")) el.oninput = update;
for (const el of document.querySelectorAll("[data-mode]"))
  el.onclick = () => {
    mode = el.dataset.mode;
    colorize();
  };
$("defaults").onclick = () => {
  for (const el of document.querySelectorAll("aside input")) {
    el.value = el.defaultValue;
    el.checked = el.defaultChecked;
  }
  mode = "depth";
  colorize();
  update();
};
$("next").onclick = () => load((index + 1) % views.length);
$("prev").onclick = () => load(index <= 0 ? views.length - 1 : index - 1);
window.onkeydown = (e) => {
  if ($("photo").open || e.target.tagName === "INPUT" || e.ctrlKey || e.metaKey)
    return;
  const cmd = {
    ArrowRight: "next",
    ArrowLeft: "prev",
    f: "reset",
    r: "rotate",
    h: "pan",
  }[e.key];
  if (cmd) $(cmd).click();
};
async function init() {
  update();
  $("next").disabled = $("prev").disabled = true;
  $("download").hidden = true;
  try {
    if (!/^[\w-]+$/.test(base)) throw Error();
    const manifest =
      embedded || (await (await fetch("./" + base + "/index.json")).json());
    if (![1, 2].includes(manifest.schema) || !manifest.views.length) throw Error();
    if (manifest.schema === 2 && manifest.axes !== "lito-z-up") throw Error();
    provider = manifest.model;
    views = manifest.views.map((v) => {
      const path = "./" + base + "/" + encodeURIComponent(v.id);
      return {
        ...v,
        image: v.image || path + ".jpg",
        ...(manifest.schema === 2
          ? { glb: v.glb || path + ".glb", mask: v.mask || path + ".png" }
          : { ply: v.ply || path + ".ply" }),
      };
    });
    $("counter").textContent = views.length;
    views.forEach((v, i) => {
      const button = document.createElement("button"),
        img = document.createElement("img"),
        caption = document.createElement("span");
      img.src = v.image;
      img.alt = "";
      caption.textContent = v.id;
      button.append(img, caption);
      button.onclick = () => load(i);
      $("views").append(button);
    });
    $("next").disabled = $("prev").disabled = false;
    if (!serial)
      load(
        Math.max(
          0,
          views.findIndex((v) => v.id === "GX010436"),
        ),
      );
  } catch {
    if (!serial) status("暂无场景预览，拖入 PLY 或 GLB 开始查看");
  }
}
init();
