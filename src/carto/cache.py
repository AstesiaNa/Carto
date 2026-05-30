"""
OSM 数据磁盘缓存模块

将抓取到的 OSMnx graph + 水体/公园 GeoDataFrame 序列化到磁盘，
避免同一城市的重复 Overpass API 请求。

缓存键: SHA256(city_country_distance_figsize)
缓存值: pickle 序列化后的 (graph, water_gdf, parks_gdf)
"""

import hashlib
import os
import pickle
import time
from pathlib import Path
from typing import Any

# 缓存文件后缀
CACHE_SUFFIX = ".carto_cache"


def _get_cache_dir() -> Path:
    """获取缓存目录，兼容 ~/.carto/cache 或环境变量 CARTO_CACHE_DIR"""
    env_dir = os.environ.get("CARTO_CACHE_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return Path.home() / ".carto" / "cache"


def _ensure_cache_dir() -> Path:
    """确保缓存目录存在并返回"""
    d = _get_cache_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d


def _build_key(city: str, country: str, distance: int, figsize: tuple) -> str:
    """根据城市信息生成缓存键（SHA256 哈希）"""
    raw = f"{city}|{country}|{distance}|{figsize[0]}|{figsize[1]}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _cache_path(key: str) -> Path:
    """缓存文件的完整路径"""
    return _ensure_cache_dir() / f"{key}{CACHE_SUFFIX}"


def save_to_cache(
    key: str,
    graph: Any,
    water_gdf: Any,
    parks_gdf: Any,
) -> None:
    """
    将 OSM 数据序列化到磁盘缓存

    参数:
        key: 缓存键（由 _build_key 生成）
        graph: OSMnx 路网图 (networkx.MultiDiGraph)
        water_gdf: 水体 GeoDataFrame
        parks_gdf: 公园 GeoDataFrame
    """
    path = _cache_path(key)
    try:
        with open(path, "wb") as f:
            pickle.dump({"graph": graph, "water": water_gdf, "parks": parks_gdf}, f)
    except (pickle.PickleError, OSError) as e:
        import warnings
        warnings.warn(f"OSM 缓存写入失败: {e}")


def load_from_cache(key: str) -> dict | None:
    """
    从磁盘缓存加载 OSM 数据

    返回:
        包含 graph, water, parks 的字典，缓存未命中时返回 None
    """
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        with open(path, "rb") as f:
            return pickle.load(f)
    except (pickle.PickleError, OSError, EOFError) as e:
        import warnings
        warnings.warn(f"OSM 缓存读取失败（已删除）: {e}")
        path.unlink(missing_ok=True)
        return None


def clear_cache() -> int:
    """清除所有 OSM 缓存文件，返回删除的文件数量"""
    cache_dir = _get_cache_dir()
    if not cache_dir.exists():
        return 0
    count = 0
    for f in cache_dir.iterdir():
        if f.name.endswith(CACHE_SUFFIX) and f.is_file():
            f.unlink()
            count += 1
    return count


def get_cache_info() -> dict:
    """获取缓存统计信息"""
    cache_dir = _get_cache_dir()
    if not cache_dir.exists():
        return {
            "cache_dir": str(cache_dir),
            "file_count": 0,
            "total_size_mb": 0.0,
            "oldest": "无",
            "newest": "无",
        }

    files = [f for f in cache_dir.iterdir() if f.name.endswith(CACHE_SUFFIX) and f.is_file()]
    if not files:
        return {
            "cache_dir": str(cache_dir),
            "file_count": 0,
            "total_size_mb": 0.0,
            "oldest": "无",
            "newest": "无",
        }

    total_bytes = sum(f.stat().st_size for f in files)
    mtimes = sorted(f.stat().st_mtime for f in files)

    return {
        "cache_dir": str(cache_dir),
        "file_count": len(files),
        "total_size_mb": total_bytes / (1024 * 1024),
        "oldest": time.strftime("%Y-%m-%d %H:%M", time.localtime(mtimes[0])),
        "newest": time.strftime("%Y-%m-%d %H:%M", time.localtime(mtimes[-1])),
    }
