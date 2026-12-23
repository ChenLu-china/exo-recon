"""Embed the static dual_001 viewer, including its two GLBs, for file:// use."""

import base64
import json
import sys
from pathlib import Path

site = Path(sys.argv[1])
page = (site / "index.html").read_text()
assets = [site / "round0.glb", site / "round1.glb", *sorted(site.glob("GX*.jpg"))]
if len(assets) != 8:
    raise ValueError("Expected both scenes and six comparison images")
files = {p.name: base64.b64encode(p.read_bytes()).decode() for p in assets}
loader = """
window.files={}
for(const [key,str] of Object.entries(DATA)){
 const raw=atob(str), bytes=new Uint8Array(raw.length)
 for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i)
 const type=key.endsWith('.jpg')?'image/jpeg':'model/gltf-binary'
 window.files[key]=URL.createObjectURL(new Blob([bytes],{type}))
}
"""
js = (site / "app.js").read_text().replace("</script", r"<\/script")
page = page.replace('<a href="GoPro-3D.html" download>下载离线网页</a>', "")
page = page.replace('<a href="../">早期模块实验</a>', "")
page = page.replace(
    '<script type="module" src="./app.js"></script>',
    '<script type="module">' + loader.replace("DATA", json.dumps(files)) + js + "</script>",
)
license_text = (site / "THREE-LICENSE.txt").read_text()
(site / "GoPro-3D.html").write_text(page + f"\n<!--{license_text}-->")
