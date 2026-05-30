"""
Carto Web UI v4 — 交互式地图海报 + 后处理编辑器

特性:
  - 纯路网模式 / 7种标题模板
  - 图层分离系统（各层独立下载）
  - 后处理编辑器（添加文字、字体/大小/颜色/旋转/拖拽）
"""

import io
import json
import logging
import sys
from pathlib import Path

_src = Path(__file__).resolve().parent.parent / "Carto" / "src"
if not _src.exists():
    _src = Path(__file__).resolve().parent.parent / "src"
if _src.exists():
    sys.path.insert(0, str(_src))

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from carto.themes import THEMES as ALL_THEMES

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Carto Map", description="交互式城市地图海报生成器")

# ── 内嵌 HTML ═══════════════════════════════════════════════════════

INDEX_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Carto — 地图海报</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<style>
  :root {
    --bg: #0D1117; --surface: #161B22; --border: #30363D;
    --text: #E6EDF3; --text-muted: #8B949E;
    --accent: #58A6FF; --accent-hover: #79C0FF;
    --radius: 8px;
    --font: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    --sidebar-w: 360px;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: var(--font); background: var(--bg); color: var(--text);
    height: 100vh; overflow: hidden; display: flex;
  }
  .sidebar {
    width: var(--sidebar-w); background: var(--surface);
    border-right: 1px solid var(--border); padding: 16px;
    display: flex; flex-direction: column; gap: 12px;
    overflow-y: auto; flex-shrink: 0;
  }
  .sidebar h1 { font-size: 18px; font-weight: 700; letter-spacing: 2px; }
  .sidebar h1 span { color: var(--accent); }
  .group { }
  .group-label { font-size: 10px; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 6px; }
  select, input[type="text"], input[type="number"] {
    width: 100%; padding: 6px 8px; background: var(--bg); color: var(--text);
    border: 1px solid var(--border); border-radius: 6px; font-size: 12px; font-family: var(--font);
  }
  select:focus, input:focus { outline: none; border-color: var(--accent); }

  .theme-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(68px, 1fr)); gap: 4px; }
  .theme-item { padding: 5px 3px; border: 2px solid var(--border); border-radius: 5px; text-align: center; cursor: pointer; transition: all 0.12s; font-size: 10px; background: var(--bg); line-height: 1.2; }
  .theme-item:hover { border-color: var(--text-muted); }
  .theme-item.active { border-color: var(--accent); background: rgba(88,166,255,0.1); }
  .theme-swatches { display: flex; gap: 2px; justify-content: center; margin-bottom: 3px; }
  .theme-swatch { width: 12px; height: 12px; border-radius: 2px; border: 1px solid rgba(255,255,255,0.08); }

  .range-wrap { display: flex; align-items: center; gap: 8px; }
  input[type="range"] { flex: 1; height: 4px; -webkit-appearance: none; appearance: none; background: var(--border); border-radius: 2px; cursor: pointer; }
  input[type="range"]::-webkit-slider-thumb { -webkit-appearance: none; width: 14px; height: 14px; border-radius: 50%; background: var(--accent); cursor: pointer; }
  .range-value { font-size: 12px; font-weight: 600; min-width: 45px; text-align: right; color: var(--accent); }

  .toggle-row { display: flex; align-items: center; justify-content: space-between; padding: 4px 0; }
  .toggle-row label { font-size: 11px; cursor: pointer; }
  .switch { position: relative; width: 36px; height: 20px; flex-shrink: 0; }
  .switch input { opacity: 0; width: 0; height: 0; }
  .slider { position: absolute; cursor: pointer; inset: 0; background: var(--border); border-radius: 20px; transition: 0.2s; }
  .slider::before { content: ""; position: absolute; height: 14px; width: 14px; left: 3px; bottom: 3px; background: white; border-radius: 50%; transition: 0.2s; }
  .switch input:checked + .slider { background: var(--accent); }
  .switch input:checked + .slider::before { transform: translateX(16px); }

  .aspect-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px; }
  .aspect-btn { padding: 5px; border: 1px solid var(--border); border-radius: 4px; text-align: center; cursor: pointer; font-size: 10px; background: var(--bg); transition: all 0.1s; }
  .aspect-btn:hover { border-color: var(--text-muted); }
  .aspect-btn.active { border-color: var(--accent); background: rgba(88,166,255,0.1); font-weight: 600; }
  .dims-row { display: flex; gap: 6px; }
  .dims-row input { width: 50%; }

  .collapse-header { display: flex; justify-content: space-between; align-items: center; cursor: pointer; padding: 4px 0; user-select: none; }
  .collapse-header:hover { color: var(--accent); }
  .collapse-body { display: none; padding: 6px 0; }
  .collapse-body.open { display: block; }
  .color-row { display: flex; align-items: center; gap: 6px; padding: 3px 0; }
  .color-row label { font-size: 11px; min-width: 85px; flex-shrink: 0; }
  .color-row input[type="color"] { width: 32px; height: 24px; padding: 0; border: 1px solid var(--border); border-radius: 3px; cursor: pointer; background: none; }
  .color-row .hex-label { font-size: 10px; font-family: monospace; color: var(--text-muted); margin-left: auto; }

  .coord-info { font-size: 11px; color: var(--text-muted); background: var(--bg); border-radius: 6px; padding: 6px 8px; font-family: monospace; word-break: break-all; }
  .btn { width: 100%; padding: 10px; background: var(--accent); color: #fff; border: none; border-radius: var(--radius); font-size: 13px; font-weight: 600; cursor: pointer; transition: all 0.12s; font-family: var(--font); }
  .btn:hover { background: var(--accent-hover); }
  .btn:disabled { opacity: 0.35; cursor: not-allowed; background: var(--border); }
  .btn-outline { background: transparent; border: 1px solid var(--border); color: var(--text); font-size: 11px; padding: 6px; }
  .btn-outline:hover { border-color: var(--accent); color: var(--accent); }
  .btn-sm { font-size: 11px; padding: 6px 10px; width: auto; }

  #status { font-size: 11px; color: var(--text-muted); text-align: center; min-height: 30px; display: flex; align-items: center; justify-content: center; gap: 6px; }
  #status .spinner { width: 12px; height: 12px; border: 2px solid var(--border); border-top-color: var(--accent); border-radius: 50%; animation: spin .8s linear infinite; display: inline-block; }
  @keyframes spin { to { transform: rotate(360deg); } }
  #status .err { color: #F85149; }
  #status .ok { color: #3FB950; }

  .result-wrap { display: none; }
  .result-wrap img { max-width: 100%; height: auto !important; border-radius: 6px; border: 1px solid var(--border); margin-top: 6px; cursor: zoom-in; display: block; object-fit: contain; }
  .result-actions { display: flex; gap: 4px; margin-top: 6px; flex-wrap: wrap; }
  .result-actions .btn-outline { flex: 1; min-width: 60px; text-align: center; }

  .map-area { flex: 1; position: relative; }
  #map { width: 100%; height: 100%; }
  .leaflet-container { background: #0D1117 !important; }
  .leaflet-popup-content-wrapper { background: var(--surface) !important; color: var(--text) !important; border-radius: 6px !important; }
  .leaflet-popup-tip { background: var(--surface) !important; }

  .toast { position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%); background: var(--surface); border: 1px solid var(--border); padding: 10px 20px; border-radius: 8px; font-size: 12px; z-index: 9999; display: none; white-space: nowrap; }
  .toast.show { display: block; animation: fadeIn .2s; }
  @keyframes fadeIn { from { opacity: 0; transform: translateX(-50%) translateY(10px); } to { opacity: 1; transform: translateX(-50%) translateY(0); } }

  /* ── 放大预览灯箱 ── */
  .lightbox {
    display: none; position: fixed; inset: 0; z-index: 20000;
    background: rgba(0,0,0,0.85); justify-content: center; align-items: center;
    cursor: zoom-out;
  }
  .lightbox.open { display: flex; }
  .lightbox-img { max-width: 95vw; max-height: 95vh; object-fit: contain; border-radius: 4px; box-shadow: 0 0 40px rgba(0,0,0,0.6); }
  .lightbox-close {
    position: absolute; top: 16px; right: 20px; color: #fff; font-size: 28px;
    cursor: pointer; opacity: 0.7; transition: 0.15s; z-index: 20001;
  }
  .lightbox-close:hover { opacity: 1; }

  @media (max-width: 720px) {
    body { flex-direction: column; }
    .sidebar { width: 100%; height: 48vh; border-right: none; border-bottom: 1px solid var(--border); }
    .map-area { height: 52vh; }
  }
</style>
</head>
<body>
<div class="sidebar">
  <div><h1><span>C</span>arto</h1></div>

  <div class="group">
    <div class="group-label">搜索地点</div>
    <div style="position:relative">
      <input type="text" id="search-input" placeholder="输入城市名..." style="width:100%" autocomplete="off">
      <div id="search-suggestions" style="display:none;position:absolute;top:100%;left:0;right:0;z-index:100;background:var(--surface);border:1px solid var(--border);border-radius:0 0 6px 6px;max-height:240px;overflow-y:auto"></div>
    </div>
  </div>

  <div class="group">
    <div class="group-label">输出格式</div>
    <div style="display:flex;gap:4px">
      <select id="output-format" style="flex:1"><option value="png">PNG</option><option value="svg">SVG</option><option value="pdf">PDF</option></select>
      <select id="output-dpi" style="width:70px"><option value="150">150</option><option value="200" selected>200</option><option value="300">300</option><option value="600">600</option></select>
      <span style="font-size:10px;line-height:30px">DPI</span>
    </div>
  </div>

  <div class="group">
    <div class="group-label">输出模式</div>
    <select id="template" style="margin-bottom:4px">
      <option value="pure">纯路网</option><option value="minimal">无文字+渐层</option>
      <option value="watermark">角标水印</option><option value="compact">紧凑标题</option>
      <option value="bottom-title">底部标题</option><option value="top-title">顶部标题</option>
      <option value="hero">大字标题</option>
    </select>
    <div class="toggle-row"><label>显示水体</label><label class="switch"><input type="checkbox" id="sw-water" checked><span class="slider"></span></label></div>
    <div class="toggle-row"><label>显示绿地</label><label class="switch"><input type="checkbox" id="sw-parks" checked><span class="slider"></span></label></div>
    <div class="toggle-row"><label>分离图层</label><label class="switch"><input type="checkbox" id="sw-layers"><span class="slider"></span></label></div>
  </div>

  <div class="group">
    <div class="group-label">道路线宽</div>
    <div class="range-wrap">
      <input type="range" id="line-width" min="0.3" max="3.0" value="1.0" step="0.1">
      <span class="range-value" id="line-width-label">1.0×</span>
    </div>
  </div>

  <div class="group">
    <div class="group-label">宽高比</div>
    <div class="aspect-grid" id="aspect-grid">
      <div class="aspect-btn active" onclick="selAspect(1,1,this)">1:1</div>
      <div class="aspect-btn" onclick="selAspect(4,3,this)">4:3</div>
      <div class="aspect-btn" onclick="selAspect(16,9,this)">16:9</div>
      <div class="aspect-btn" onclick="selAspect(21,9,this)">21:9</div>
    </div>
    <div class="dims-row" style="margin-top:4px">
      <input type="number" id="fig-w" value="12" min="4" max="40" step="1"> <span style="font-size:11px;line-height:30px">×</span>
      <input type="number" id="fig-h" value="12" min="3" max="40" step="1">
    </div>
  </div>

  <div class="group">
    <div class="group-label">地图半径</div>
    <div class="range-wrap">
      <input type="range" id="radius" min="500" max="15000" value="3000" step="100">
      <span class="range-value" id="radius-label">3 km</span>
    </div>
  </div>

  <div class="group">
    <div class="group-label">主题</div>
    <div class="theme-grid" id="theme-grid"></div>
    <div id="theme-preview-large" style="display:none;margin-top:6px;text-align:center">
      <img id="theme-preview-large-img" style="max-width:100%;border-radius:6px;border:1px solid var(--border)">
    </div>
  </div>

  <div class="group">
    <div class="collapse-header" onclick="toggleCustomTheme()">
      <span class="group-label" style="margin:0">自定义主题</span><span id="ct-arrow">▶</span>
    </div>
    <div class="collapse-body" id="ct-body">
      <div class="color-row"><label>背景</label><input type="color" id="c-bg" value="#0D1117"><span class="hex-label" id="h-bg">#0D1117</span></div>
      <div class="color-row"><label>水体</label><input type="color" id="c-water" value="#0C1A30"><span class="hex-label" id="h-water">#0C1A30</span></div>
      <div class="color-row"><label>绿地</label><input type="color" id="c-parks" value="#0F1E18"><span class="hex-label" id="h-parks">#0F1E18</span></div>
      <div class="color-row"><label>高速公路</label><input type="color" id="c-motorway" value="#4A90D9"><span class="hex-label" id="h-motorway">#4A90D9</span></div>
      <div class="color-row"><label>主干道</label><input type="color" id="c-primary" value="#2E5090"><span class="hex-label" id="h-primary">#2E5090</span></div>
      <div class="color-row"><label>次干道</label><input type="color" id="c-secondary" value="#1E3A6E"><span class="hex-label" id="h-secondary">#1E3A6E</span></div>
      <div class="color-row"><label>三级道路</label><input type="color" id="c-tertiary" value="#1A2D55"><span class="hex-label" id="h-tertiary">#1A2D55</span></div>
      <div class="color-row"><label>居住区</label><input type="color" id="c-residential" value="#15243F"><span class="hex-label" id="h-residential">#15243F</span></div>
      <div class="color-row"><label>服务道路</label><input type="color" id="c-service" value="#121E35"><span class="hex-label" id="h-service">#121E35</span></div>
      <div class="color-row"><label>小路/步道</label><input type="color" id="c-track" value="#0F1828"><span class="hex-label" id="h-track">#0F1828</span></div>
      <div class="color-row"><label>默认道路</label><input type="color" id="c-default" value="#111C30"><span class="hex-label" id="h-default">#111C30</span></div>
      <button class="btn-outline btn-sm" style="margin-top:4px;width:100%" onclick="applyThemeToCustom()">从当前主题导入</button>
    </div>
  </div>

  <div class="coord-info" id="coord-info">点击地图选择位置</div>
  <button class="btn" id="gen-btn" onclick="generate()">生成路网图</button>
  <div id="status"></div>
  <div class="result-wrap" id="result-wrap">
    <div class="group-label">预览</div>
    <img id="preview-img" onclick="openLightbox(this)">
    <div class="result-actions">
      <button class="btn-outline" onclick="downloadPoster()">⬇ 下载</button>
    </div>
    <div id="layer-downloads" style="display:none;margin-top:6px">
      <div class="group-label">图层单独下载</div>
      <div id="layer-buttons" style="display:flex;flex-wrap:wrap;gap:4px"></div>
    </div>
  </div>
</div>
<div class="map-area"><div id="map"></div></div>
<div class="toast" id="toast"></div>

<div id="theme-preview"></div>

<!-- 放大预览灯箱 -->
<div class="lightbox" id="lightbox" onclick="closeLightbox()">
  <span class="lightbox-close">✕</span>
  <img class="lightbox-img" id="lightbox-img">
</div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const THEMES = THEMES_DATA;
let selectedTheme = "midnight", usingCustom = false, map, circle, marker;
let centerLat = 60.1699, centerLng = 24.9384;
let currentTaskId = null;

// ── 主题 ──
function renderThemes() { const g=document.getElementById("theme-grid");
  g.innerHTML=THEMES.map(t=>`<div class="theme-item ${t.id===selectedTheme?'active':''}" onclick="selTheme('${t.id}')" onmouseenter="showPreview('${t.id}',this)" onmouseleave="hidePreview()"><div class="theme-swatches">${t.cs.slice(0,3).map(c=>`<div class="theme-swatch" style="background:${c}"></div>`).join('')}</div>${t.name}</div>`).join(""); }
function selTheme(id) { selectedTheme=id; usingCustom=false; document.querySelectorAll(".theme-item").forEach(e=>e.classList.remove("active")); document.querySelector(`.theme-item[onclick*="'${id}'"]`)?.classList.add("active");
  // 显示大预览图
  const pl=document.getElementById("theme-preview-large"),pi=document.getElementById("theme-preview-large-img");
  pi.src="/api/preview-large/"+id;pl.style.display="block"; }
function showPreview(id,el){const p=document.getElementById("theme-preview");p.innerHTML=`<img src="/api/preview/${id}" style="width:160px;height:120px;border-radius:4px;border:1px solid var(--border);display:block">`;const r=el.getBoundingClientRect();p.style.cssText=`display:block;position:fixed;left:${r.right+8}px;top:${Math.max(8,r.top-40)}px;z-index:9999;`;}
function hidePreview(){document.getElementById("theme-preview").style.display="none";}

// ── 宽高比 ──
function selAspect(w,h,el) { document.getElementById("fig-w").value=w; document.getElementById("fig-h").value=h; document.querySelectorAll(".aspect-btn").forEach(e=>e.classList.remove("active")); el.classList.add("active"); }

// ── 自定义主题 ──
function toggleCustomTheme() { const b=document.getElementById("ct-body"),a=document.getElementById("ct-arrow"); b.classList.toggle("open"); a.textContent=b.classList.contains("open")?"▼":"▶"; }
document.querySelectorAll("#ct-body input[type='color']").forEach(i=>i.addEventListener("input",function(){const l=document.getElementById("h-"+this.id.slice(2));if(l)l.textContent=this.value;usingCustom=true;}));
function applyThemeToCustom(){const t=THEMES.find(t=>t.id===selectedTheme)||THEMES[0];if(!t.rc)return;const m={bg:"bg",water:"water",parks:"parks",motorway:"road_motorway",primary:"road_primary",secondary:"road_secondary",tertiary:"road_tertiary",residential:"road_residential",service:"road_service",track:"road_track",default:"road_default"};for(const[id,key]of Object.entries(m)){const v=t.rc[key],input=document.getElementById("c-"+id);if(input&&v){input.value=v;const l=document.getElementById("h-"+id);if(l)l.textContent=v;}}}
function getCustomColors(){if(!usingCustom)return null;const m={};for(const k of["bg","water","parks","motorway","primary","secondary","tertiary","residential","service","track","default"]){const i=document.getElementById("c-"+k);if(i)m[k]=i.value;}return m;}

// ── 半径 + 线宽 ──
document.getElementById("radius").addEventListener("input",function(){const v=+this.value;document.getElementById("radius-label").textContent=v>=1000?(v/1000).toFixed(1)+" km":v+" m";if(circle)circle.setRadius(v);});
document.getElementById("line-width").addEventListener("input",function(){document.getElementById("line-width-label").textContent=(+this.value).toFixed(1)+"×";});

// ── 城市搜索（智能提示 + 中英文） ──
let citiesData = [];
function goToCoords(lat,lon){centerLat=lat;centerLng=lon;marker.setLatLng([centerLat,centerLng]);map.setView([centerLat,centerLng],12);updateCircle();updateCoord();}

document.getElementById("search-input").addEventListener("input", function() {
  const q = this.value.trim().toLowerCase();
  const sg = document.getElementById("search-suggestions");
  if (!q || !citiesData.length) { sg.style.display = "none"; return; }

  // 检查是否是坐标格式
  const cm = q.match(/^([-+]?\d+\.?\d*)\s*[,，]\s*([-+]?\d+\.?\d*)$/);
  if (cm) { sg.style.display = "none"; return; }

  // 搜索匹配的城市（中英文）
  const matches = citiesData.filter(c =>
    c.city.toLowerCase().includes(q) ||
    (c.city_zh && c.city_zh.includes(q)) ||
    (c.country && c.country.toLowerCase().includes(q)) ||
    (c.country_zh && c.country_zh.includes(q))
  ).slice(0, 10);

  if (!matches.length) { sg.style.display = "none"; return; }
  sg.innerHTML = matches.map(c =>
    `<div style="padding:6px 10px;cursor:pointer;font-size:12px;border-bottom:1px solid var(--border)" onmousedown="selectCity('${c.lat}','${c.lng}','${(c.city_zh||c.city).replace(/'/g,"\\'")}')">${c.city_zh||c.city} <span style="color:var(--text-muted)">${c.country_zh||c.country||''}</span></div>`
  ).join("");
  sg.style.display = "block";
});

function selectCity(lat, lng, name) {
  goToCoords(parseFloat(lat), parseFloat(lng));
  document.getElementById("search-input").value = name;
  document.getElementById("search-suggestions").style.display = "none";
  toast("已定位到 " + name);
}

document.getElementById("search-input").addEventListener("blur", function() {
  setTimeout(() => document.getElementById("search-suggestions").style.display = "none", 200);
});

document.getElementById("search-input").addEventListener("keydown", function(e) {
  if (e.key === "Enter") {
    const q = this.value.trim().toLowerCase();
    // 坐标格式
    const cm = q.match(/^([-+]?\d+\.?\d*)\s*[,，]\s*([-+]?\d+\.?\d*)$/);
    if (cm) { const l=parseFloat(cm[1]),n=parseFloat(cm[2]); if(l>=-90&&l<=90&&n>=-180&&n<=180){goToCoords(l,n);toast("已定位");return} }
    // 搜索第一个匹配
    if (citiesData.length) {
      const match = citiesData.find(c => c.city.toLowerCase()===q || (c.city_zh&&c.city_zh===q));
      if (match) { selectCity(match.lat, match.lng, match.city_zh||match.city); return; }
    }
    toast("未找到城市", true);
  }
});

// ── 地图（智能瓦片选择：中国→高德，国外→OSM） ──
function isChinaLon(lon) { return lon > 73 && lon < 135; }
function makeTileLayers() {
  return {
    gaode: L.tileLayer("https://webrd{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}",{maxZoom:18,attribution:"© 高德",subdomains:["01","02","03","04"]}),
    osm: L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:"© OSM"}),
    carto: L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",{maxZoom:19,attribution:"© CARTO"}),
    esri: L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",{maxZoom:19,attribution:"© Esri"}),
  };
}
function initMap(){
  const tiles = makeTileLayers();
  map = L.map("map",{center:[centerLat,centerLng],zoom:12,layers:[isChinaLon(centerLng)?tiles.gaode:tiles.osm],zoomControl:true});
  L.control.layers({"🗺️ 高德(中国)":tiles.gaode,"🌐 OSM":tiles.osm,"🌙 Carto(暗)":tiles.carto,"🛰️ Esri(卫星)":tiles.esri}).addTo(map);
  marker = L.marker([centerLat,centerLng],{draggable:true}).addTo(map);
  marker.on("dragend",e=>{const p=e.target.getLatLng();centerLat=p.lat;centerLng=p.lng;updateCircle();updateCoord();});
  circle = L.circle([centerLat,centerLng],{radius:3000,color:"#58A6FF",fillColor:"#58A6FF",fillOpacity:0.08,weight:2,dashArray:"4 6"}).addTo(map);
  map.on("click",e=>{centerLat=e.latlng.lat;centerLng=e.latlng.lng;marker.setLatLng([centerLat,centerLng]);updateCircle();updateCoord();});
  updateCoord();
}
function updateCircle(){const r=+document.getElementById("radius").value;circle.setLatLng([centerLat,centerLng]).setRadius(r);}
function updateCoord(){document.getElementById("coord-info").textContent=`${centerLat.toFixed(4)}, ${centerLng.toFixed(4)}  ·  半径 ${(+document.getElementById("radius").value)>=1000?((+document.getElementById("radius").value)/1000).toFixed(1)+"km":(+document.getElementById("radius").value)+"m"}`;}
function toast(msg,isErr){const e=document.getElementById("toast");e.textContent=msg;e.style.color=isErr?"#F85149":"#3FB950";e.classList.add("show");setTimeout(()=>e.classList.remove("show"),4000);}

// ── 生成 ──
async function generate() {
  const btn=document.getElementById("gen-btn"),status=document.getElementById("status"),rw=document.getElementById("result-wrap");
  btn.disabled=true;status.innerHTML='<span class="spinner"></span> 启动...';rw.style.display="none";
  try {
    const p=new URLSearchParams({lat:centerLat.toFixed(6),lon:centerLng.toFixed(6),theme:selectedTheme,distance:document.getElementById("radius").value,template:document.getElementById("template").value,width:document.getElementById("fig-w").value,height:document.getElementById("fig-h").value,show_water:document.getElementById("sw-water").checked?"1":"0",show_parks:document.getElementById("sw-parks").checked?"1":"0",output_format:document.getElementById("output-format").value,output_dpi:document.getElementById("output-dpi").value,line_width_mult:document.getElementById("line-width").value,layers_mode:document.getElementById("sw-layers").checked?"separate":"composite"});
    const cc=getCustomColors();if(cc){p.set("theme","custom");p.set("custom_colors",JSON.stringify(cc));}
    const sr=await fetch("/api/start-generate?"+p.toString());if(!sr.ok){const e=await sr.json().catch(()=>({detail:sr.statusText}));throw new Error(e.detail||"启动失败");}
    const{task_id}=await sr.json();currentTaskId=task_id;status.innerHTML='<span class="spinner"></span> 排队中...';
    const POLL=1200;let done=false;
    while(!done){await new Promise(r=>setTimeout(r,POLL));const pr=await fetch("/api/task-status/"+task_id);
      if(!pr.ok){const e=await pr.json().catch(()=>({detail:pr.statusText}));throw new Error(e.detail||"生成失败");}
      const ct=pr.headers.get("content-type")||"";
      if(ct.startsWith("image/")){
        const blob=await pr.blob(),url=URL.createObjectURL(blob);
        document.getElementById("preview-img").src=url;rw.style.display="block";
        status.innerHTML='<span class="ok">✓ 完成</span>';toast("路网图已生成");
        try{const lr=await fetch("/api/task-layers/"+taskId);if(lr.ok){const li=await lr.json(),lk=Object.keys(li.layers||{});if(lk.length>0){const lb=document.getElementById("layer-buttons");lb.innerHTML=lk.map(n=>`<button class="btn-outline btn-sm" onclick="downloadLayer('${taskId}','${n}')">${({water:"💧水体",parks:"🌿绿地",roads:"🛣️道路",gradient:"🌫️渐层",labels:"📝标签"})[n]||n}</button>`).join("");document.getElementById("layer-downloads").style.display="block";}}}catch(e){}
        done=true;break;
      }
      const d=await pr.json();if(d.status==="error")throw new Error(d.error||"失败");if(d.status==="done"){done=true;break;}
      status.innerHTML=`<span class="spinner"></span> ${d.stage||"处理中..."}`;
    }
  }catch(e){status.innerHTML='<span class="err">✗ '+e.message+'</span>';toast(e.message,true);}finally{btn.disabled=false;}
}
function downloadPoster(){const img=document.getElementById("preview-img");if(!img.src)return;const a=document.createElement("a");a.href=img.src;const f=document.getElementById("output-format").value;a.download=`carto_${centerLat.toFixed(2)}_${centerLng.toFixed(2)}.${f==="svg"?"svg":f==="pdf"?"pdf":"png"}`;a.click();}
function downloadLayer(tid,name){const lb={water:"水体",parks:"绿地",roads:"道路",gradient:"渐层",labels:"标签"};const a=document.createElement("a");a.href="/api/task-layer/"+tid+"/"+name;a.download=`carto_${centerLat.toFixed(2)}_${centerLng.toFixed(2)}_${lb[name]||name}.png`;a.click();}

// ── 放大预览 ──
function openLightbox(img) {
  if (!img || !img.src) return;
  document.getElementById("lightbox-img").src = img.src;
  document.getElementById("lightbox").classList.add("open");
}
function closeLightbox() {
  document.getElementById("lightbox").classList.remove("open");
}
document.addEventListener("keydown", function(e) {
  if (e.key === "Escape") closeLightbox();
});

// ── 启动 ──
async function loadCities(){try{const r=await fetch("/api/cities");if(!r.ok)return;citiesData=await r.json();}catch(e){}}
renderThemes();initMap();loadCities();
</script>
</body>
</html>"""  # traling comment to close raw string

# ── 将 Python 主题数据注入前端 ──
_THEMES_JS = json.dumps([
    {"id": tid, "name": info["name"], "cs": info.get("preview_colors", ["#000","#333","#666","#999"]), "rc": info.get("render_colors", {})}
    for tid, info in ALL_THEMES.items()
])
INDEX_HTML = INDEX_HTML.replace("THEMES_DATA", _THEMES_JS)

# ── 任务管理 ════════════════════════════════════════════════════════
import asyncio
import uuid
from concurrent.futures import ThreadPoolExecutor

_tasks: dict[str, dict] = {}
_executor = ThreadPoolExecutor(max_workers=1)


def _make_params(lat, lon, theme, distance, template, width, height, show_water, show_parks, custom_colors,
                 format="png", dpi=200, line_width_multiplier=1.0, layers="composite"):
    effective_theme = theme
    if custom_colors:
        try:
            colors = json.loads(custom_colors)
            effective_theme = {
                "bg": colors.get("bg", "#0D1117"), "water": colors.get("water", "#0C1A30"),
                "parks": colors.get("parks", "#0F1E18"), "gradient_color": colors.get("bg", "#0D1117"),
                "text": "#E6EDF3",
                "road_motorway": colors.get("motorway", "#4A90D9"), "road_primary": colors.get("primary", "#2E5090"),
                "road_secondary": colors.get("secondary", "#1E3A6E"), "road_tertiary": colors.get("tertiary", "#1A2D55"),
                "road_residential": colors.get("residential", "#15243F"), "road_service": colors.get("service", "#121E35"),
                "road_track": colors.get("track", "#0F1828"), "road_default": colors.get("default", "#111C30"),
            }
        except (json.JSONDecodeError, TypeError):
            pass
    deg = distance / 111320
    return {"city": "", "theme": effective_theme, "distance": distance, "format": format, "dpi": dpi,
            "figsize": (width, height), "template": template, "show_water": show_water, "show_parks": show_parks,
            "bbox": (lat - deg, lon - deg, lat + deg, lon + deg), "line_widths": None,
            "line_width_multiplier": line_width_multiplier, "layers": layers}


def _run_task(task_id: str, params: dict) -> None:
    from carto.generator import generate as gen_func
    task = _tasks[task_id]
    theme_label = params["theme"]
    if isinstance(theme_label, dict): theme_label = "custom"
    elif isinstance(theme_label, str): theme_label = theme_label

    def on_stage(s: str) -> None: task["stage"] = s

    try:
        task["stage"] = "获取路网数据..."
        result = gen_func(**params, on_stage=on_stage)
        from datetime import datetime
        out_dir = Path(__file__).resolve().parent.parent / "output"
        out_dir.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        base = f"{theme_label}_{params['distance']}m_{params['figsize'][0]}x{params['figsize'][1]}_{ts}"
        composite = result.get("composite")
        if composite:
            fmt = params.get("format", "png")
            save_path = out_dir / f"{base}.{fmt}"
            save_path.write_bytes(composite)
            logger.info("已存盘: %s (%d KB)", save_path, len(composite) / 1024)
        layer_data = {}
        for ln in ["water", "parks", "roads", "gradient", "labels"]:
            lb = result.get(ln)
            if lb:
                (out_dir / f"{base}_{ln}.png").write_bytes(lb)
                layer_data[ln] = lb
        task["status"] = "done"
        task["result_data"] = composite
        task["result_path"] = str(save_path) if composite else None
        task["layer_data"] = layer_data
        logger.info("任务 %s 完成: %s", task_id, save_path)
    except Exception as e:
        task["status"] = "error"
        task["error"] = str(e)
        logger.exception("任务 %s 失败", task_id)


# ── 路由 ════════════════════════════════════════════════════════════

@app.get("/", response_class=HTMLResponse)
async def index(): return INDEX_HTML


@app.get("/api/start-generate")
async def api_start_generate(lat: float = Query(...), lon: float = Query(...), theme: str = "midnight",
                              distance: int = 3000, template: str = "pure", width: int = 16, height: int = 9,
                              show_water: int = 1, show_parks: int = 1, custom_colors: str | None = None,
                              output_format: str = "png", output_dpi: int = 200,
                              line_width_mult: float = 1.0, layers_mode: str = "composite"):
    if not (-90 <= lat <= 90): return JSONResponse(status_code=422, content={"detail": "纬度越界"})
    if not (-180 <= lon <= 180): return JSONResponse(status_code=422, content={"detail": "经度越界"})
    tid = uuid.uuid4().hex[:8]
    params = _make_params(lat, lon, theme, distance, template, width, height, bool(show_water), bool(show_parks),
                          custom_colors, format=output_format, dpi=output_dpi,
                          line_width_multiplier=line_width_mult, layers=layers_mode)
    _tasks[tid] = {"status": "running", "stage": "排队中", "result_path": None, "result_data": None, "error": None}
    asyncio.get_event_loop().run_in_executor(_executor, _run_task, tid, params)
    return {"task_id": tid}


@app.get("/api/task-status/{task_id}")
async def api_task_status(task_id: str):
    task = _tasks.get(task_id)
    if not task: return JSONResponse(status_code=404, content={"detail": "任务不存在"})
    if task["status"] == "done" and task.get("result_data"):
        return Response(content=task["result_data"], media_type="image/png")
    return {"status": task["status"], "stage": task.get("stage", ""), "error": task.get("error")}


@app.get("/api/task-layers/{task_id}")
async def api_task_layers(task_id: str):
    task = _tasks.get(task_id)
    if not task: return JSONResponse(status_code=404, content={"detail": "任务不存在"})
    layers = {}
    for name, data in (task.get("layer_data") or {}).items():
        if data: layers[name] = f"/api/task-layer/{task_id}/{name}"
    return {"task_id": task_id, "layers": layers}


@app.get("/api/task-layer/{task_id}/{layer_name}")
async def api_task_layer(task_id: str, layer_name: str):
    task = _tasks.get(task_id)
    if not task: return JSONResponse(status_code=404, content={"detail": "任务不存在"})
    data = (task.get("layer_data") or {}).get(layer_name)
    if not data: return JSONResponse(status_code=404, content={"detail": f"图层不存在: {layer_name}"})
    return Response(content=data, media_type="image/png")


@app.get("/api/geocode")
async def api_geocode(query: str = Query(..., min_length=1)):
    import asyncio
    try:
        from carto.generator import _geocode
        async def _try() -> tuple: loop = asyncio.get_event_loop(); return await asyncio.wait_for(loop.run_in_executor(None, _geocode, query), timeout=12.0)
        lat, lon = await _try()
        return {"lat": lat, "lon": lon, "query": query, "display": query}
    except asyncio.TimeoutError:
        return JSONResponse(status_code=504, content={"detail": "地理编码超时"})
    except Exception as e:
        return JSONResponse(status_code=404, content={"detail": f"未找到: {query}"})


PREVIEW_DIR = Path(__file__).resolve().parent.parent / "output" / "previews"

@app.get("/api/preview/{theme_id}")
async def api_preview(theme_id: str):
    """返回指定主题的预览缩略图"""
    from carto.themes import THEMES
    if theme_id not in THEMES:
        return JSONResponse(status_code=404, content={"detail": "主题不存在"})
    # 优先用大尺寸预览，fallback 到小尺寸
    path = PREVIEW_DIR / f"{theme_id}_large.png"
    if not path.exists():
        path = PREVIEW_DIR / f"{theme_id}.png"
    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "预览图未生成"})
    return Response(content=path.read_bytes(), media_type="image/png")


@app.get("/api/preview-large/{theme_id}")
async def api_preview_large(theme_id: str):
    """返回指定主题的大尺寸预览图"""
    from carto.themes import THEMES
    if theme_id not in THEMES:
        return JSONResponse(status_code=404, content={"detail": "主题不存在"})
    path = PREVIEW_DIR / f"{theme_id}_large.png"
    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "大预览图未生成"})
    return Response(content=path.read_bytes(), media_type="image/png")


CITIES_PATH = Path(__file__).resolve().parent.parent / "src" / "carto" / "cities.json"

@app.get("/api/cities")
async def api_cities():
    """返回全球城市坐标数据集"""
    if not CITIES_PATH.exists():
        return JSONResponse(status_code=404, content={"detail": "城市数据集未找到"})
    return Response(content=CITIES_PATH.read_bytes(), media_type="application/json")


@app.get("/api/generate-map")
async def api_generate_map(lat: float = Query(...), lon: float = Query(...), theme: str = "midnight",
                            distance: int = 3000, template: str = "pure", width: int = 16, height: int = 9,
                            show_water: int = 1, show_parks: int = 1, custom_colors: str | None = None):
    from carto.generator import generate as gen_func
    if not (-90 <= lat <= 90): return JSONResponse(status_code=422, content={"detail": "纬度越界"})
    if not (-180 <= lon <= 180): return JSONResponse(status_code=422, content={"detail": "经度越界"})
    params = _make_params(lat, lon, theme, distance, template, width, height, bool(show_water), bool(show_parks), custom_colors)
    try:
        result = gen_func(**params)
        composite = result.get("composite") or next(iter(result.values()))
        return Response(content=composite, media_type="image/png")
    except ValueError as e:
        return JSONResponse(status_code=422, content={"detail": str(e)})
    except Exception as e:
        logger.exception("生成失败")
        return JSONResponse(status_code=500, content={"detail": f"生成失败: {e}"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
