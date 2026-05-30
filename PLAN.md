# Carto — 本地城市地图海报生成器 实现计划

> **日期:** 2026-05-29
> **总目标:** 将 Cartographix 的核心渲染能力重构为纯本地 CLI 工具，支持 YAML 配置驱动、批量处理、自定义主题、SVG/PDF/PNG 多格式输出

---

## 一、项目结构

```
carto/
├── pyproject.toml              # 项目元信息 + 入口点
├── README.md                   # 使用说明
├── config.yaml                 # 全局默认配置
├── themes/                     # 主题目录（每个 .yaml 一个主题）
│   ├── 00-default.yaml
│   ├── 01-midnight.yaml
│   └── ...  (17 个内置主题)
├── output/                     # 输出目录
│
└── src/
    ├── __init__.py
    ├── __main__.py             # python -m carto 入口
    ├── cli.py                  # Click CLI（generate / batch / themes / config 子命令）
    ├── config.py               # YAML 配置加载 + 合并优先级
    ├── themes.py               # 主题加载器（从内置 dict 或 YAML 文件）
    ├── generator.py            # 核心渲染引擎（纯函数，返回 bytes）
    ├── cache.py                # OSM 数据磁盘缓存（pickle）
    └── batch.py                # CSV/JSON 批量处理
```

---

## 二、模块职责与接口

### 模块 1: `config.py` — 配置层

**职责:**
- 加载 `config.yaml`（用户可放在当前目录或 `~/.carto/config.yaml`）
- 提供全局默认值
- 支持 CLI 参数覆盖配置

**核心函数:**
```python
def load_config(path: str | None = None) -> dict
    # 优先级: CLI 参数 > 当前目录 config.yaml > ~/.carto/config.yaml > 内置默认值
    # 返回合并后的配置 dict
```

### 模块 2: `themes.py` — 主题系统

**职责:**
- 加载 `themes/` 目录下所有 YAML 主题文件
- 合并 17 个内置主题（硬编码保证开箱即用）
- 用户自定义主题自动发现
- 每个主题 12 个渲染色键 + 可选的线宽覆写 + 可选的水体/公园颜色

**核心函数:**
```python
def list_themes() -> list[dict]       # 返回所有可用主题
def get_theme(name: str) -> dict       # 按名称获取主题配置
def get_render_colors(theme: dict) -> dict  # 展开渲染色键
```

### 模块 3: `generator.py` — 渲染引擎（核心）

**职责:**
- 地理编码（OSMnx Nominatim）
- 并行抓取街道/水体/公园数据（ThreadPoolExecutor）
- Overpass 多镜像 fallback
- matplotlib 分层渲染：水体 → 公园 → 道路（分级颜色/线宽）→ 渐层 → 地标 → 文字
- 返回 bytes（不写文件），调用方决定输出

**核心函数:**
```python
def generate(
    city: str,
    country: str = "",
    theme: str | dict = "midnight",
    distance: int = 3000,
    format: str = "png",          # png / svg / pdf
    dpi: int = 300,
    figsize: tuple[float, float] = (12, 12),
    landmarks: list[dict] | None = None,
    font_path: str | None = None,
    template: str = "bottom-title",
    show_water: bool = True,
    show_parks: bool = True,
    line_widths: dict | None = None,
    cache: bool = True,
    bbox: tuple[float, float, float, float] | None = None,
    custom_title: str = "",
    on_stage: Callable | None = None,
) -> bytes
```

### 模块 4: `cache.py` — OSM 数据缓存

**职责:**
- 对抓取的 OSMnx graph + GeoDataFrames 做磁盘缓存
- Key: `{city}_{country}_{distance}_{figsize}` 的 SHA256
- Value: pickle 序列化的路网数据
- 缓存目录: `~/.carto/cache/` 或自定义

**核心函数:**
```python
def get_cache_key(city, country, distance, figsize) -> str
def load_from_cache(key: str) -> tuple | None
def save_to_cache(key: str, graph, water_gdf, parks_gdf) -> None
def clear_cache() -> int   # 返回删除的文件数
```

### 模块 5: `cli.py` — 命令行接口

**子命令:**
```
carto generate "北京"            # 单张生成
carto batch cities.csv          # 批量生成
carto themes list               # 列出所有主题
carto themes show midnight      # 查看主题详情
carto config show               # 查看当前配置
carto config set key value      # 修改配置
carto cache clear               # 清除 OSM 缓存
carto cache info                # 查看缓存状态
```

### 模块 6: `batch.py` — 批量处理

**职责:**
- 读取 CSV/JSON 中的城市列表
- 逐张调用 generator.generate()
- 按 `城市_主题_尺寸.{ext}` 命名输出
- 可选并行处理（ThreadPoolExecutor）

**CSV 格式:**
```csv
city,country,theme,distance,landmarks
北京,中国,midnight,3000,"故宫:39.9163,116.3972|天安门:39.9054,116.3976"
Shanghai,,neon,5000,
Paris,France,watercolor,2000,
```

---

## 三、数据流

```
用户输入 (CLI / API)
    │
    ▼
config.py ──── 加载配置 + 合并参数
themes.py ──── 解析主题
cache.py ───── 检查缓存（命中则跳过抓取）
    │
    ▼
generator.py
    ├── geocode() → (lat, lng)   [Nominatim]
    ├── fetch_streets() → graph  [OSMnx + Overpass]
    ├── fetch_water() → gdf      [可选、非致命]
    ├── fetch_parks() → gdf      [可选、非致命]
    ├── render() → figure        [matplotlib 分层渲染]
    └── save() → bytes           [PNG/SVG/PDF via BytesIO]
    │
    ▼
bytes ───→ 写文件 / 返回给调用方
```

---

## 四、18 个内置主题

沿用 Cartographix 的全部 17 个主题 + 新增 1 个"极光"主题:

1. default      — 白底珊瑚红高亮
2. classic      — 暖米色大地色
3. midnight     — 深蓝夜空感
4. ocean        — 深海蓝配青绿
5. forest       — 浓密森林绿
6. sunset       — 紫橙日落
7. neon         — 电光霓虹
8. pastel       — 柔和粉彩
9. monochrome   — 黑白灰经典
10. vintage     — 旧纸张棕调
11. arctic      — 冰蓝冷钢
12. desert      — 沙色陶土
13. cyberpunk   — 赛博紫粉青
14. watercolor  — 水彩柔和绿
15. blueprint   — 蓝底白线技术风
16. autumn      — 秋日金黄
17. minimal     — 极简灰调
18. aurora      — 暗底青绿荧光（新增）

---

## 五、文件清单与行数预算

| 文件 | 预计行数 | 说明 |
|------|---------|------|
| `src/__init__.py` | ~20 | 包初始化，暴露主要函数 |
| `src/__main__.py` | ~10 | `python -m carto` 入口 |
| `src/cli.py` | ~300 | Click CLI，5 个子命令 |
| `src/config.py` | ~120 | YAML 加载 + 合并 |
| `src/themes.py` | ~500 | 17 + 1 主题定义 + YAML 加载 |
| `src/generator.py` | ~550 | 渲染引擎（最大文件，含 fetch + render + save） |
| `src/cache.py` | ~100 | OSM 缓存 |
| `src/batch.py` | ~150 | 批量处理 |
| `config.yaml` | ~50 | 默认配置 |
| 17 个主题 YAML | ~30/个 | 每个主题一个文件 |
| `pyproject.toml` | ~30 | 项目元数据 |
| `README.md` | ~200 | 使用文档 |
| **总计** | **~2,500** | |

---

## 六、可能的难点

### 难点 1: OSMnx 多版本兼容
- **风险:** OSMnx 在不同版本间 API 差异大（`graph_from_point` 参数名变了）
- **对策:** 在 `generator.py` 顶部用 `try/except` + `hasattr` 做版本检测；锁定 `requirements.txt` 中的 osmnx 版本

### 难点 2: SVG 输出的地图细节
- **风险:** matplotlib 的 SVG 后端对复杂路网图会产生巨大文件（>50MB），浏览器可能卡顿
- **对策:** 层次化简化策略——SVG 模式下减少道路等级数（只保留 motorway/primary/secondary），降低坐标精度到 2 位小数；同时保留 PNG/PDF 作为高质量输出

### 难点 3: 大型城市的渲染内存
- **风险:** 东京/纽约这种大城市的 OSMnx graph 可能吃掉数 GB 内存
- **对策:** 从 Cartographix 继承 `max_query_area_size = 50km²`；在 fetch 前检查 distance 参数，>20km 给出警告；使用 `generation_semaphore` 的简化版——单进程串行渲染（本地工具不需要并发）

### 难点 4: 中文城市名称的处理
- **风险:** Nominatim 对中文的城市名支持良好，但 OSMnx 渲染时 matplotlib 需要中文字体
- **对策:** 检测城市名是否包含非拉丁字符 → 自动切换到 NotoSansSC 后备字体；在 config.yaml 中提供 `fallback_font` 配置项

### 难点 5: Overpass API 限流
- **风险:** 频繁请求会被 Overpass 限流（每个 IP 约 1 req/秒）
- **对策:** 利用磁盘缓存避免重复请求；批量模式下加入 `time.sleep(1)` 间隔；从 Cartographix 继承多镜像 fallback

### 难点 6: 道路分级颜色透明度
- **风险:** 深色主题中道路颜色如果太亮或线宽过大，会盖住水体/公园
- **对策:** 严格遵循 zorder 分层顺序：水体(0.5) < 公园(0.8) < 道路(1-5) < 渐层(10) < 地标(10) < 文字(11)

---

## 七、实现步骤

### 步骤 1: 项目骨架
- 创建 `pyproject.toml`，声明依赖和 CLI 入口
- 创建 `src/__init__.py` 和 `src/__main__.py`
- 创建 `config.yaml`

### 步骤 2: 主题系统
- 在 `src/themes.py` 中硬编码 18 个主题的渲染色键
- 创建 `src/__init__.py` 暴露 `list_themes()` 和 `get_theme()`

### 步骤 3: 配置加载
- 实现 `src/config.py`，支持多优先级合并
- 集成到 CLI 中（`carto config show`）

### 步骤 4: 渲染引擎（核心）
- 从 Cartographix 移植 `generate_poster()` 逻辑
- 改为纯函数，返回 bytes
- 支持 format 参数（png/svg/pdf）
- 支持模板布局参数

### 步骤 5: OSM 缓存
- 实现 `src/cache.py`，pickle 序列化
- 在 generator 中集成：命中跳过抓取

### 步骤 6: CLI 接口
- 实现 `src/cli.py` 全部 5 个子命令
- 参数校验 + 友好的错误提示

### 步骤 7: 批量处理
- 实现 `src/batch.py`，支持 CSV/JSON
- 支持并行（ThreadPoolExecutor）
- 输出命名规则 + 错误隔离（单张失败不影响其他）

### 步骤 8: 主题 YAML 文件
- 为 17 个主题生成独立的 YAML 文件放到 `themes/`
- 用户可随意增删改

### 步骤 9: README + 示例
- 完整的 README.md（中文）
- 示例 CSV 文件
- 运行截图或效果图

---

## 八、依赖

```toml
[project]
dependencies = [
    "osmnx>=2.0",
    "matplotlib>=3.8",
    "shapely>=2.0",
    "numpy>=1.24",
    "pyyaml>=6.0",
    "click>=8.0",
]
```

---


