"""
配置加载模块 — 支持多优先级合并

配置优先级（从高到低）:
  1. 函数调用时传入的 config_path 参数
  2. 当前工作目录下的 config.yaml
  3. 用户 home 目录下的 ~/.carto/config.yaml
  4. 内置默认值 (DEFAULTS)
"""

import os
from pathlib import Path
from typing import Any

import yaml

# ──────────────────────────────────────────────
# 内置默认配置
# ──────────────────────────────────────────────

DEFAULTS: dict[str, Any] = {
    "theme": "midnight",
    "distance": 3000,         # 半径，单位米
    "format": "png",          # png / svg / pdf
    "dpi": 300,
    "figsize": [12, 12],      # 英寸
    "show_water": True,       # 是否渲染水体
    "show_parks": True,       # 是否渲染公园
    "cache_dir": "~/.carto/cache",  # OSM 数据缓存目录
}


def get_defaults() -> dict[str, Any]:
    """返回内置默认配置的深拷贝，避免调用方意外修改"""
    return dict(DEFAULTS)


def _load_yaml(path: Path) -> dict[str, Any]:
    """安全加载 YAML 文件，失败时返回空字典"""
    try:
        if path.exists():
            with open(path, encoding="utf-8") as f:
                data = yaml.safe_load(f)
                return data if isinstance(data, dict) else {}
    except (yaml.YAMLError, OSError) as e:
        import warnings
        warnings.warn(f"无法加载配置文件 {path}: {e}")
    return {}


def load_config(config_path: str | None = None) -> dict[str, Any]:
    """
    加载配置，按优先级合并

    参数:
        config_path: 可选的配置文件路径，优先级最高

    返回:
        合并后的配置字典
    """
    # 从最低优先级开始叠加
    merged = dict(DEFAULTS)

    # 用户级配置 ~/.carto/config.yaml
    user_config = Path.home() / ".carto" / "config.yaml"
    merged.update(_load_yaml(user_config))

    # 项目级配置（当前目录下的 config.yaml）
    local_config = Path.cwd() / "config.yaml"
    merged.update(_load_yaml(local_config))

    # 显式指定的配置文件
    if config_path:
        explicit = Path(config_path).expanduser().resolve()
        merged.update(_load_yaml(explicit))

    # 类型校验：figsize 必须是 [宽, 高] 两元素列表
    figsize = merged.get("figsize")
    if not isinstance(figsize, (list, tuple)) or len(figsize) != 2:
        merged["figsize"] = list(DEFAULTS["figsize"])

    return merged
