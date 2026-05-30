"""
核心渲染引擎 — 从 OSM 抓取路网数据并渲染为海报图片

数据流:
  geocode → 并行 fetch(街道+水体+公园) → matplotlib 分层渲染 → bytes

流程设计:
  - 纯函数: receive params → return bytes
  - 缓存: 通过 cache.py 避免重复抓取
  - 模板: 通过布局参数控制标题位置/字体/装饰
  - 格式: png/svg/pdf 通过 matplotlib 后端输出
"""

import io
import logging
import math
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

import matplotlib
import matplotlib.colors as mcolors
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import Point

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# matplotlib 配置: 使用 Agg 后端（无 GUI）
# 不依赖 matplotlib.use() 切换后端——直接使用对应 canvas 类
# 避免在 figure 创建后再切换后端时的静默失败
# ──────────────────────────────────────────────
matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.backends.backend_svg import FigureCanvasSVG as _SVGC
from matplotlib.backends.backend_pdf import FigureCanvasPdf as _PDFC

# 格式 → 对应 canvas 类的映射
_CANVAS_CLASSES = {
    "png": FigureCanvasAgg,
    "svg": _SVGC,
    "pdf": _PDFC,
}

# ──────────────────────────────────────────────
# OSMnx 全局设置（只在导入后生效）
# ──────────────────────────────────────────────
import osmnx as ox
ox.settings.timeout = 300
ox.settings.use_cache = True
ox.settings.max_query_area_size = 50 * 1000 * 50 * 1000  # 50km²
ox.settings.overpass_rate_limit = False
ox.settings.overpass_max_retries = 3

# Overpass 镜像列表（按优先级排序）
_OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

import threading
_overpass_lock = threading.Lock()

# 地理编码缓存（LRU）
_GEOCODE_CACHE: OrderedDict[str, tuple[float, float]] = OrderedDict()
_GEOCODE_CACHE_MAX = 1024

# 结果图片缓存（LRU，max 32）
_RESULT_CACHE: OrderedDict[str, bytes] = OrderedDict()
_RESULT_CACHE_MAX = 32


def _make_result_cache_key(**params_dict: Any) -> str:
    """生成结果缓存键：参数字典的 SHA256（排除 on_stage）"""
    import hashlib
    import json

    # 排除 on_stage（回调不可哈希）
    filtered = {k: v for k, v in params_dict.items() if k != "on_stage"}
    raw = json.dumps(filtered, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def _render_fig_to_bytes(fig: plt.Figure, fmt: str, dpi: int, facecolor: str) -> bytes:
    """将 matplotlib Figure 渲染为指定格式的 bytes"""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.backends.backend_svg import FigureCanvasSVG as _SVGC
    from matplotlib.backends.backend_pdf import FigureCanvasPdf as _PDFC

    _canvas_map = {
        "png": FigureCanvasAgg,
        "svg": _SVGC,
        "pdf": _PDFC,
    }
    buf = io.BytesIO()
    canvas_class = _canvas_map.get(fmt, FigureCanvasAgg)
    canvas = canvas_class(fig)
    canvas.print_figure(
        buf, dpi=dpi, facecolor=facecolor,
        bbox_inches="tight", pad_inches=0.05,
        format=fmt,
    )
    buf.seek(0)
    return buf.read()

# ──────────────────────────────────────────────
# Overpass 多镜像 fallback
# ──────────────────────────────────────────────

def _call_with_overpass_fallback(fn: Callable, *args: Any, **kwargs: Any) -> Any:
    """
    尝试多个 Overpass 镜像端点，全部失败则抛异常

    使用 _overpass_lock 保护 ox.settings.overpass_url 的线程安全
    """
    last_error = None
    for endpoint in _OVERPASS_ENDPOINTS:
        with _overpass_lock:
            ox.settings.overpass_url = endpoint
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                last_error = e
                logger.warning("Overpass %s 失败: %s — 切换下一个", endpoint, e)
    raise last_error  # type: ignore[misc]

# ──────────────────────────────────────────────
# 地理编码（带 LRU 缓存）
# ──────────────────────────────────────────────

def _geocode(query: str) -> tuple[float, float]:
    """地理编码，带 LRU 缓存"""
    if query in _GEOCODE_CACHE:
        _GEOCODE_CACHE.move_to_end(query)
        return _GEOCODE_CACHE[query]

    try:
        point = ox.geocode(query)
    except Exception as e:
        raise ValueError(f"未找到城市 '{query}' — 请检查拼写或添加国家") from e

    _GEOCODE_CACHE[query] = point
    if len(_GEOCODE_CACHE) > _GEOCODE_CACHE_MAX:
        _GEOCODE_CACHE.popitem(last=False)
    return point

# ──────────────────────────────────────────────
# 道路分级颜色与线宽
# ──────────────────────────────────────────────

# 道路等级映射（按从主到次排序）
_HIGHWAY_ORDER = [
    ("motorway", "motorway_link"),
    ("trunk", "trunk_link", "primary", "primary_link"),
    ("secondary", "secondary_link"),
    ("tertiary", "tertiary_link"),
    ("residential", "living_street", "unclassified"),
    ("service", "parking_aisle", "driveway", "alley"),
    ("track", "bridleway", "path", "footway", "sidewalk", "cycleway", "pedestrian"),
]


def _classify_highway(highway: str | list) -> int:
    """将道路分类到等级索引 (0=高速, ..., 7=小路)"""
    if isinstance(highway, list):
        highway = highway[0] if highway else "unclassified"
    for idx, group in enumerate(_HIGHWAY_ORDER):
        if highway in group:
            return idx
    return 7  # 未知 → 最高索引（最细小路）


def _get_edge_colors(graph: Any, theme_colors: dict) -> list:
    """根据道路等级返回每条边的渲染色（8级分级）"""
    road_keys = [
        "road_motorway", "road_primary", "road_secondary",
        "road_tertiary", "road_residential", "road_service",
        "road_track", "road_default",
    ]
    colors = []
    for _u, _v, data in graph.edges(data=True):
        highway = data.get("highway", "unclassified")
        idx = _classify_highway(highway)
        key = road_keys[min(idx, len(road_keys) - 1)]
        colors.append(theme_colors.get(key, theme_colors["road_default"]))
    return colors


def _get_edge_widths(graph: Any, overrides: dict | None = None, multiplier: float = 1.0) -> list:
    """根据道路等级返回每条边的线宽，支持配置覆写（8级分级，基础线宽已加大）"""
    default_widths = {
        "motorway": 1.8, "primary": 1.5, "secondary": 1.2,
        "tertiary": 0.9, "residential": 0.6, "service": 0.4,
        "track": 0.3, "default": 0.25,
    }
    if overrides:
        default_widths.update(overrides)

    road_keys = ["motorway", "primary", "secondary", "tertiary",
                 "residential", "service", "track", "default"]
    widths = []
    for _u, _v, data in graph.edges(data=True):
        highway = data.get("highway", "unclassified")
        idx = _classify_highway(highway)
        key = road_keys[min(idx, len(road_keys) - 1)]
        widths.append(default_widths.get(key, default_widths["default"]) * multiplier)
    return widths

# ──────────────────────────────────────────────
# 渐层渲染
# ──────────────────────────────────────────────

def _create_gradient_fade(
    ax: plt.Axes, color: str, location: str = "bottom", zorder: int = 10
) -> None:
    """在轴向的底部或顶部渲染透明度渐层"""
    vals = np.linspace(0, 1, 256).reshape(-1, 1)
    gradient = np.hstack((vals, vals))
    rgb = mcolors.to_rgb(color)

    my_colors = np.zeros((256, 4))
    my_colors[:, 0] = rgb[0]
    my_colors[:, 1] = rgb[1]
    my_colors[:, 2] = rgb[2]

    if location == "bottom":
        my_colors[:, 3] = np.linspace(1, 0, 256)
        extent_y_start = 0.0
        extent_y_end = 0.25
    else:
        my_colors[:, 3] = np.linspace(0, 1, 256)
        extent_y_start = 0.75
        extent_y_end = 1.0

    custom_cmap = mcolors.ListedColormap(my_colors)
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    y_range = ylim[1] - ylim[0]
    y_bottom = ylim[0] + y_range * extent_y_start
    y_top = ylim[0] + y_range * extent_y_end

    ax.imshow(
        gradient,
        extent=[xlim[0], xlim[1], y_bottom, y_top],
        aspect="auto",
        cmap=custom_cmap,
        zorder=zorder,
        origin="lower",
    )

# ──────────────────────────────────────────────
# 裁剪边界计算
# ──────────────────────────────────────────────

def _get_crop_limits(
    g_proj: Any, center_lat_lon: tuple, fig: plt.Figure, dist: int
) -> tuple:
    """计算投影坐标系下的裁剪边界，保持中心居中"""
    lat, lon = center_lat_lon
    center = ox.projection.project_geometry(
        Point(lon, lat), crs="EPSG:4326", to_crs=g_proj.graph["crs"],
    )[0]
    center_x, center_y = center.x, center.y

    fig_w, fig_h = fig.get_size_inches()
    aspect = fig_w / fig_h

    half_x = dist
    half_y = dist
    if aspect > 1:
        half_y = half_x / aspect
    else:
        half_x = half_y * aspect

    return (
        (center_x - half_x, center_x + half_x),
        (center_y - half_y, center_y + half_y),
    )

# ──────────────────────────────────────────────
# 文字检测（拉丁 vs CJK）
# ──────────────────────────────────────────────

def _is_latin(text: str) -> bool:
    """判断文本是否主要是拉丁字符"""
    if not text:
        return True
    return all(ord(c) < 0x250 or not c.isalpha() for c in text)

# ──────────────────────────────────────────────
# 字体加载
# ──────────────────────────────────────────────

def _load_font(path: str | Path, size: float = 12) -> fm.FontProperties | None:
    """从文件加载字体，失败返回 None"""
    try:
        return fm.FontProperties(fname=str(path), size=size)
    except Exception:
        return None

# ──────────────────────────────────────────────
# 核心生成函数
# ──────────────────────────────────────────────

def generate(
    city: str,
    country: str = "",
    theme: str = "midnight",
    distance: int = 3000,
    format: str = "png",
    dpi: int = 300,
    figsize: tuple[float, float] = (12, 12),
    landmarks: list[dict] | None = None,
    font_path: str | None = None,
    template: str = "pure",
    show_water: bool = True,
    show_parks: bool = True,
    line_widths: dict | None = None,
    line_width_multiplier: float = 1.0,
    layers: str = "composite",
    use_cache: bool = True,
    bbox: tuple[float, float, float, float] | None = None,
    custom_title: str = "",
    on_stage: Callable[[str], None] | None = None,
) -> dict:
    """
    生成一张城市地图艺术海报，返回图片 bytes 字典

    参数:
        city: 城市名称
        country: 国家（可选，辅助地理编码）
        theme: 配色主题 ID
        distance: 地图半径（米），最大 35000
        format: 输出格式 png/svg/pdf
        dpi: 输出分辨率
        figsize: 画布尺寸（英寸），默认 12×12
        landmarks: 地标列表 [{"name":..., "lat":..., "lon":...}]
        font_path: 自定义字体路径
        template: 布局模板（"pure"=纯路网无文字/无渐层, "minimal"=无文字有渐层, "bottom-title"/"top-title"=含标题文字）
        show_water: 是否渲染水体
        show_parks: 是否渲染公园
        line_widths: 道路线宽覆写
        line_width_multiplier: 整体线宽倍率（默认 1.0）
        layers: 输出模式 — "composite"=合成图, "separate"=分层输出
        use_cache: 是否使用磁盘缓存
        bbox: 手动边界框 (lat_min, lon_min, lat_max, lon_max)
        custom_title: 自定义标题（留空使用城市名）
        on_stage: 阶段回调，用于进度通知

    返回:
        图片 bytes 字典：layers="composite" 时 {"composite": bytes}；
               layers="separate" 时 {"composite": bytes, "water": bytes|None, ...}
    """
    # ── 导入（延迟到函数内，避免模块级导入失败） ──
    from carto.themes import get_render_colors
    from carto.cache import save_to_cache, load_from_cache, _build_key

    def _stage(s: str) -> None:
        if on_stage:
            on_stage(s)
        label = display_name if display_name else city
        logger.info("[%s] %s", label or "?", s)

    # ── 结果缓存检查（仅 composite 模式） ──
    if layers == "composite":
        cache_params = dict(
            city=city, country=country, theme=theme, distance=distance,
            format=format, dpi=dpi, figsize=figsize, template=template,
            show_water=show_water, show_parks=show_parks,
            line_widths=line_widths,
            line_width_multiplier=line_width_multiplier,
            bbox=bbox, custom_title=custom_title,
        )
        cache_key = _make_result_cache_key(**cache_params)
        if cache_key in _RESULT_CACHE:
            _RESULT_CACHE.move_to_end(cache_key)
            logger.info("结果缓存命中: %s...", cache_key[:12])
            return {"composite": _RESULT_CACHE[cache_key]}
    else:
        cache_key = None

    # 校验主题
    try:
        rc = get_render_colors(theme)
    except KeyError as e:
        raise ValueError(str(e)) from e

    # 当通过 bbox/坐标调用时，使用坐标作为标识
    display_name = ""

    # 地理解析
    query = f"{city}, {country}" if country else city
    if bbox:
        # bbox: (lat_min, lon_min, lat_max, lon_max)
        lat = (bbox[0] + bbox[2]) / 2
        lon = (bbox[1] + bbox[3]) / 2
        # 从 bbox 对角线估算距离（仅当未提供 distance 时）
        if not distance:
            lat_avg = math.radians((bbox[0] + bbox[2]) / 2)
            dlat = abs(bbox[2] - bbox[0]) * 111320
            dlon = abs(bbox[3] - bbox[1]) * 111320 * math.cos(lat_avg)
            distance = int((dlat + dlon) / 2)
        display_name = custom_title if custom_title else f"{lat:.2f}_{lon:.2f}"
        _stage("使用坐标定位")
    elif not city:
        raise ValueError("请提供城市名称或坐标边界框")
    else:
        _stage("地理编码")
        t0 = time.monotonic()
        lat, lon = _geocode(query)
        display_name = custom_title if custom_title else city
        logger.info("地理编码完成 (%s): %.4f, %.4f (%.1fs)", query, lat, lon, time.monotonic() - t0)

    # 计算补偿距离
    fig_w, fig_h = figsize
    effective_dist = min(distance, 35000)
    compensated_dist = int(effective_dist * (max(fig_h, fig_w) / min(fig_h, fig_w)) / 4)

    center_point = (lat, lon)

    # ── 检查缓存 ──
    cache_key = _build_key(display_name, "", distance, figsize)
    cached = load_from_cache(cache_key) if use_cache else None

    if cached:
        graph = cached["graph"]
        water_gdf = cached["water"] if show_water else None
        parks_gdf = cached["parks"] if show_parks else None
        logger.info("使用缓存数据: %s", cache_key[:12])
    else:
        # ── 并行抓取 OSM 数据 ──
        _stage("抓取路网")

        def _fetch_streets() -> Any:
            # 小城市（≤3km）高细节，大城市自动简化性能
            _simplify = distance <= 3000
            return _call_with_overpass_fallback(
                ox.graph_from_point, center_point,
                dist=compensated_dist, dist_type="bbox",
                network_type="all", truncate_by_edge=True,
                simplify=_simplify, retain_all=True,
            )

        def _fetch_water() -> Any:
            if not show_water:
                return None
            try:
                gdf = _call_with_overpass_fallback(
                    ox.features_from_point, center_point,
                    tags={"natural": ["water", "bay", "strait"], "waterway": "riverbank"},
                    dist=compensated_dist,
                )
                return gdf[gdf.geometry.type.isin(["Polygon", "MultiPolygon"])]
            except Exception as e:
                logger.warning("水体数据获取失败（非致命）: %s", e)
                return None

        def _fetch_parks() -> Any:
            if not show_parks:
                return None
            try:
                gdf = _call_with_overpass_fallback(
                    ox.features_from_point, center_point,
                    tags={"leisure": "park", "landuse": "grass"},
                    dist=compensated_dist,
                )
                return gdf[gdf.geometry.type.isin(["Polygon", "MultiPolygon"])]
            except Exception as e:
                logger.warning("公园数据获取失败（非致命）: %s", e)
                return None

        with ThreadPoolExecutor(max_workers=3) as pool:
            sf = pool.submit(_fetch_streets)
            wf = pool.submit(_fetch_water)
            pf = pool.submit(_fetch_parks)

            try:
                graph = sf.result()
            except MemoryError:
                raise ValueError("区域过大 — 请减小半径")
            except Exception as e:
                raise ValueError(f"路网数据获取失败: {e}") from e

            water_gdf = wf.result()
            parks_gdf = pf.result()

        # 写入缓存
        if use_cache and graph is not None:
            try:
                save_to_cache(cache_key, graph, water_gdf, parks_gdf)
            except Exception as e:
                logger.warning("缓存写入失败: %s", e)

    # ── 渲染 ──
    _stage("渲染中")
    t2 = time.monotonic()

    fig: plt.Figure | None = None
    try:
        fig, ax = plt.subplots(figsize=figsize, facecolor=rc["bg"])
        ax.set_facecolor(rc["bg"])
        ax.set_position((0.0, 0.0, 1.0, 1.0))

        g_proj = ox.project_graph(graph)

        # 提前计算裁剪边界 — 在所有图层渲染之前
        edge_colors = _get_edge_colors(g_proj, rc)
        edge_widths = _get_edge_widths(g_proj, line_widths, line_width_multiplier)
        crop_xlim, crop_ylim = _get_crop_limits(g_proj, center_point, fig, compensated_dist)

        # 分层输出暂存（仅 separate 模式使用）
        _layer_bytes: dict[str, None | bytes] = {
            "water": None, "parks": None, "roads": None,
            "gradient": None, "labels": None,
        }
        _need_layers = layers == "separate"

        # 统一设置裁剪和宽高比（所有图层共享同一可视范围）
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(crop_xlim)
        ax.set_ylim(crop_ylim)

        # 图层 1: 水体
        if water_gdf is not None and len(water_gdf) > 0:
            try:
                water_proj = ox.projection.project_gdf(water_gdf)
            except Exception:
                water_proj = water_gdf.to_crs(g_proj.graph["crs"])
            water_proj.plot(ax=ax, facecolor=rc["water"], edgecolor="none", zorder=0.5)
        if _need_layers:
            _layer_bytes["water"] = _render_fig_to_bytes(fig, format, dpi, rc["bg"])

        # 图层 2: 公园
        if parks_gdf is not None and len(parks_gdf) > 0:
            try:
                parks_proj = ox.projection.project_gdf(parks_gdf)
            except Exception:
                parks_proj = parks_gdf.to_crs(g_proj.graph["crs"])
            parks_proj.plot(ax=ax, facecolor=rc["parks"], edgecolor="none", zorder=0.8)
        if _need_layers:
            _layer_bytes["parks"] = _render_fig_to_bytes(fig, format, dpi, rc["bg"])

        # 图层 3: 道路
        ox.plot_graph(
            g_proj, ax=ax, bgcolor=rc["bg"],
            node_size=0, edge_color=edge_colors,
            edge_linewidth=edge_widths,
            show=False, close=False,
        )

        if _need_layers:
            _layer_bytes["roads"] = _render_fig_to_bytes(fig, format, dpi, rc["bg"])

        # 图层 4: 渐层（pure 模式下跳过）
        if template != "pure":
            _create_gradient_fade(ax, rc["gradient_color"], location="bottom", zorder=10)
            _create_gradient_fade(ax, rc["gradient_color"], location="top", zorder=10)
        if _need_layers:
            _layer_bytes["gradient"] = _render_fig_to_bytes(fig, format, dpi, rc["bg"])

        # 图层 5: 地标
        if landmarks:
            for lm in landmarks:
                proj_point = ox.projection.project_geometry(
                    Point(lm["lon"], lm["lat"]),
                    crs="EPSG:4326", to_crs=g_proj.graph["crs"],
                )[0]
                ax.plot(
                    proj_point.x, proj_point.y, "o",
                    color=rc["road_motorway"], markersize=8,
                    markeredgecolor=rc["bg"], markeredgewidth=1.5,
                    zorder=10, clip_on=True,
                )

        # ── 排版 ──
        # 字体
        if font_path:
            font_main = _load_font(font_path, 60)
            font_sub = _load_font(font_path, 22)
            font_coords = _load_font(font_path, 12)
        else:
            font_main = font_sub = font_coords = None

        scale_factor = min(fig_w, fig_h) / 12.0
        text_color = rc["text"]

        # 仅在需要时渲染文字（pure/minimal 模式跳过所有文字）
        if template not in ("pure", "minimal"):
            display_city = custom_title if custom_title else display_name
            if _is_latin(display_city):
                spaced_city = "  ".join(list(display_city.upper()))
            else:
                spaced_city = display_city

            # 标题字号自适应
            base_main = 60
            adjusted_main = base_main * scale_factor
            if len(display_city) > 10:
                adjusted_main = max(adjusted_main * 10 / len(display_city), 10 * scale_factor)

            if font_main:
                fp_main = fm.FontProperties(fname=font_main.get_file(), size=adjusted_main)
            else:
                fp_main = fm.FontProperties(family="sans-serif", size=adjusted_main)

            if font_sub:
                fp_sub = fm.FontProperties(fname=font_sub.get_file(), size=22 * scale_factor)
            else:
                fp_sub = fm.FontProperties(family="sans-serif", size=22 * scale_factor)

            if font_coords:
                fp_coords = fm.FontProperties(fname=font_coords.get_file(), size=12 * scale_factor)
            else:
                fp_coords = fm.FontProperties(family="sans-serif", size=12 * scale_factor)

            # 根据模板决定文字位置与字号缩放
            if template == "top-title":
                title_y, sep_y, sub_y, coord_y = 0.86, 0.875, 0.90, 0.93
                font_scale = 1.0
            elif template == "watermark":
                # 水印模式：右下角小字，不显示分隔线/国家/坐标
                title_y, sep_y, sub_y, coord_y = 0.05, 0, 0, 0
                font_scale = 1.0
            elif template == "compact":
                # 紧凑模式：所有字号缩小 40%
                title_y, sep_y, sub_y, coord_y = 0.10, 0.085, 0.065, 0.04
                font_scale = 0.6
            elif template == "hero":
                # 大字模式：所有字号放大 60%
                title_y, sep_y, sub_y, coord_y = 0.16, 0.12, 0.085, 0.05
                font_scale = 1.6
            else:  # bottom-title (默认)
                title_y, sep_y, sub_y, coord_y = 0.14, 0.125, 0.10, 0.07
                font_scale = 1.0

            # 紧凑/大字模式：按比例缩放字号
            if font_scale != 1.0:
                if font_main:
                    fp_main = fm.FontProperties(fname=font_main.get_file(), size=adjusted_main * font_scale)
                    fp_sub = fm.FontProperties(fname=font_sub.get_file(), size=22 * scale_factor * font_scale)
                    fp_coords = fm.FontProperties(fname=font_coords.get_file(), size=12 * scale_factor * font_scale)
                else:
                    fp_main = fm.FontProperties(family="sans-serif", size=adjusted_main * font_scale)
                    fp_sub = fm.FontProperties(family="sans-serif", size=22 * scale_factor * font_scale)
                    fp_coords = fm.FontProperties(family="sans-serif", size=12 * scale_factor * font_scale)

            if template == "watermark":
                # 水印：右下角小字，半透明
                fp_watermark = fm.FontProperties(
                    fname=font_main.get_file() if font_main else None,
                    size=(base_main * 0.25) * scale_factor,
                )
                ax.text(0.95, 0.05, spaced_city, transform=ax.transAxes,
                        color=text_color, ha="right", va="bottom",
                        alpha=0.5, fontproperties=fp_watermark, zorder=11)
            else:
                ax.text(0.5, title_y, spaced_city, transform=ax.transAxes,
                        color=text_color, ha="center",
                        fontproperties=fp_main, zorder=11)

            # 分隔线（watermark 跳过）
            if template != "watermark":
                ax.plot([0.4, 0.6], [sep_y, sep_y], transform=ax.transAxes,
                        color=text_color, linewidth=1 * scale_factor, zorder=11)

            # 国家名（watermark 跳过）
            if template != "watermark" and country:
                ax.text(0.5, sub_y, country.upper(), transform=ax.transAxes,
                        color=text_color, ha="center", fontproperties=fp_sub, zorder=11)

            # 坐标（watermark 跳过）
            if template != "watermark":
                lat_dir = "N" if lat >= 0 else "S"
                lon_dir = "E" if lon >= 0 else "W"
                coords_text = f"{abs(lat):.4f}° {lat_dir} / {abs(lon):.4f}° {lon_dir}"
                ax.text(0.5, coord_y, coords_text, transform=ax.transAxes,
                        color=text_color, alpha=0.7, ha="center",
                        fontproperties=fp_coords, zorder=11)

            # 署名
            if font_sub:
                fp_attr = fm.FontProperties(fname=font_sub.get_file(), size=8 * scale_factor)
            else:
                fp_attr = fm.FontProperties(family="sans-serif", size=8 * scale_factor)
            ax.text(0.98, 0.02, "© OpenStreetMap contributors",
                    transform=ax.transAxes, color=text_color, alpha=0.5,
                    ha="right", va="bottom", fontproperties=fp_attr, zorder=11)

        # 图层 6: 标签层（仅在非 pure/minimal 模式下有实际内容）
        if _need_layers and template not in ("pure", "minimal"):
            _layer_bytes["labels"] = _render_fig_to_bytes(fig, format, dpi, rc["bg"])

        # ── 输出 ──
        result_bytes = _render_fig_to_bytes(fig, format, dpi, rc["bg"])

        # ── 写入结果缓存（仅 composite） ──
        if layers == "composite" and cache_key is not None:
            if cache_key in _RESULT_CACHE:
                _RESULT_CACHE.move_to_end(cache_key)
            _RESULT_CACHE[cache_key] = result_bytes
            if len(_RESULT_CACHE) > _RESULT_CACHE_MAX:
                _RESULT_CACHE.popitem(last=False)

        # 构建返回字典
        if layers == "separate":
            result = {
                "composite": result_bytes,
                "water": _layer_bytes.get("water"),
                "parks": _layer_bytes.get("parks"),
                "roads": _layer_bytes["roads"],  # 始终存在
                "gradient": _layer_bytes.get("gradient"),
                "labels": _layer_bytes.get("labels"),
            }
        else:
            result = {"composite": result_bytes}

    except ValueError:
        raise
    except MemoryError:
        raise ValueError("区域过大 — 请减小半径")
    except Exception as e:
        logger.exception("渲染失败")
        raise ValueError(f"海报渲染失败: {e}") from e
    finally:
        if fig is not None:
            plt.close(fig)
        plt.close("all")

    total_size = sum(len(v) for v in result.values() if v is not None)
    logger.info("渲染完成 (%.1fs, %.1f KB)", time.monotonic() - t2, total_size / 1024)
    return result
