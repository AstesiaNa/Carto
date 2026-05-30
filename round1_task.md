# Round 1：项目骨架

任务：创建 carto 项目初始文件。

所有 Python 文件要求：
- 中文注释
- 类型注解
- 每个文件 ≤ 600 行

### 文件清单

**1. pyproject.toml**
包名 carto，CLI 入口 carto=carto.cli:main
依赖：osmnx>=2.0, matplotlib>=3.8, shapely>=2.0, numpy>=1.24, pyyaml>=6.0, click>=8.0

**2. src/__init__.py**
暴露 generate, list_themes, get_theme, clear_cache

**3. src/__main__.py**
python -m carto 入口

**4. src/themes.py**
18 个主题（default, classic, midnight, ocean, forest, sunset, neon, pastel, monochrome, vintage, arctic, desert, cyberpunk, watercolor, blueprint, autumn, minimal, aurora）
每个主题 12 个 render_colors 键
函数：list_themes(), get_theme(name), get_render_colors(theme_id)

**5. src/config.py**
load_config(config_path=None) → 合并 YAML + 默认值
get_defaults() → 返回内置默认

**6. config.yaml**
与内置默认一致

**7. src/cli.py**
Click CLI：generate, list_themes 子命令

创建后运行：python -m src.carto --help
