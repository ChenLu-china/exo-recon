import * as T from '../../../viewer/node_modules/three/build/three.module.js'
import {OrbitControls} from '../../../viewer/node_modules/three/examples/jsm/controls/OrbitControls.js'
import {GLTFLoader} from '../../../viewer/node_modules/three/examples/jsm/loaders/GLTFLoader.js'

const asset=name=>window.files?.[name]||name
const el=id=>document.getElementById(id)
const ids=['GX018087','GX010429','GX010436','GX010505','GX011465','GX018036']
const canvas=document.querySelector('canvas'),scene=new T.Scene(),camera=new T.PerspectiveCamera(38,1,.02,80)
let renderer,controls,current=1,selected=ids[0],request=0
const models=[]
function draw(){if(renderer&&!el('model').hidden)renderer.render(scene,camera)}
function resize(){
  if(!renderer||el('model').hidden)return
  camera.aspect=canvas.clientWidth/canvas.clientHeight
  camera.updateProjectionMatrix()
  renderer.setSize(canvas.clientWidth,canvas.clientHeight,false)
  draw()
}
function reset(){
  if(!controls)return
  controls.target.set(0,-.36,0)
  camera.position.set(-4.7,5.5,5.7).multiplyScalar(Math.max(1.22,1.24/camera.aspect)).add(controls.target)
  controls.update()
}
function init(){
  renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  controls=new OrbitControls(camera,canvas)
  controls.minDistance=.15
  controls.maxDistance=28
  controls.maxPolarAngle=Math.PI*.52
  controls.addEventListener('change',draw)
  scene.add(new T.HemisphereLight(0xffffff,0xbbc6d3,2))
  const light=new T.DirectionalLight(0xfff7ed,2.3)
  light.position.set(-3,6,4)
  scene.add(light)
  resize();reset()
}
const pressed=(button,value)=>button.setAttribute('aria-pressed',String(value))
function switchMode(photo){
  for(const id of ['model','rounds','download'])el(id).hidden=photo
  for(const id of ['photos','cameras','full'])el(id).hidden=!photo
  pressed(el('compare'),photo);pressed(el('orbit'),!photo)
  history.replaceState(null,'',photo?'?view='+selected:'?round='+(current+1))
}
async function orbit(index){
  const version=++request
  current=index
  switchMode(false)
  for(let i=0;i<2;i++)pressed(el('rounds').children[i],i===index)
  el('note').textContent='拖动旋转 · 滚轮缩放 · 右键平移。预览已隐藏外围墙体和天花板，材质以 Blender 渲染为准。'
  el('counter').textContent=index?'第二轮　251 个实例（完整场景）':'第一轮　155 个实例（完整场景）'
  const file=asset("round"+index+".glb")
  el('download').href=file
  el('status').textContent='正在加载场景…'
  try{
    if(!renderer)init()
    for(const obj of models)if(obj)obj.visible=false
    resize()
    if(!models[index]){
      const obj=(await new GLTFLoader().loadAsync(file)).scene
      obj.position.sub(new T.Box3().setFromObject(obj).getCenter(new T.Vector3()))
      if(version!==request)return
      models[index]=obj;scene.add(obj)
    }
    models[index].visible=true;draw()
    el('status').textContent=''
  }catch(err){
    if(version===request)el('status').textContent='3D 加载失败，请切换到六机位对比或下载 GLB。'
    console.error(err)
  }
}
function photos(id){
  request++;selected=id;switchMode(true)
  ids.forEach((key,i)=>pressed(el('cameras').children[i],id===key))
  el("full").href=asset(id+".jpg")
  el('photos').replaceChildren()
  for(const text of ['去人修复图','第一轮渲染','第二轮渲染']){
    const fig=document.createElement('figure')
    fig.innerHTML='<figcaption>'+text+'</figcaption><div><img alt="'+id+' '+text+'" src="'+asset(id+".jpg")+'"></div>'
    el('photos').append(fig)
  }
  el('note').textContent=id===ids[0]?'独立验证 · 该机位未参与建模。有效区域 RGB 平均绝对误差由 20.66 降至 20.12（满量程 255）。':'建模机位 · 两轮均使用相同标定和 Cycles 渲染设置。'
}
ids.forEach((id,i)=>{
  const button=document.createElement('button')
  button.textContent=(i?'':'留出 · ')+id;button.onclick=()=>photos(id);el('cameras').append(button)
})
for(let i=0;i<2;i++)el('rounds').children[i].onclick=()=>orbit(i)
el('compare').onclick=()=>photos(selected)
el('orbit').onclick=()=>orbit(current)
el('reset').onclick=reset
addEventListener('resize',resize)
const query=new URLSearchParams(location.search)
if(ids.includes(query.get('view')))photos(query.get('view'))
else orbit(query.get('round')==='1'?0:1)
