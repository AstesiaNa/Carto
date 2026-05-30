# 🗺️ Carto — 本地城市地图海报生成器

将任何城市变成纯路网艺术海报。纯本地运行，无需 API Key，支持 CLI 和 Web UI。

## 特性

### 🎨 输出控制
| 功能 | 说明 |
|------|------|
| **7 种模板** | pure(纯路网) / minimal(渐层) / watermark(水印) / compact(紧凑) / bottom-title / top-title / hero(大字) |
| **3 种格式** | PNG / SVG(矢量) / PDF |
| **DPI** | 150 / 200 / 300 / 600 |
| **线宽倍率** | 0.3× ~ 3.0× 滑块调节 |
| **宽高比** | 1:1 / 4:3 / 16:9 / 21:9 + 自定义 |
| **18 个主题** | midnight / cyberpunk / neon / sunset 等 + 自定义 11 色调色板 |

### 🗺️ 地图数据
- **数据源**: OpenStreetMap (Overpass API)
- **瓦片地图**: 高德(中国) / OSM / Carto(暗色) / Esri(卫星)，坐标自动切换
- **缓存**: OSM 数据磁盘缓存 + 渲染结果内存缓存

### 🖼️ 图层系统
- 水体 / 绿地 独立开关
- 分离图层模式：同时下载水体 / 绿地 / 道路 / 渐层 / 标签 各层 PNG

### 🔍 城市搜索
- 212 个城市中英文实时搜索 + 自动补全
- 直接输入坐标 `39.9, 116.4`
- 快速定位下拉菜单

### 🖥️ 界面
- 主题悬停预览 + 点击大预览
- 灯箱放大查看
- 后台任务 + 实时进度轮询

## 快速开始

### 方式一：一键启动 (Windows)

双击 `start.bat`，自动：
1. 检测 WSL 环境
2. 创建 Python 虚拟环境
3. 安装依赖
4. 启动服务器并打开浏览器

### 方式二：命令行启动

```bash
cd /mnt/e/HermesCodingProjects/2026-05-29/Carto

# 创建虚拟环境（首次）
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

# 启动 Web UI
python3 -m uvicorn frontend.app:app --host 0.0.0.0 --port 8000
# 打开 http://localhost:8000
```

### 方式三：CLI 直接生成

```bash
# 激活环境后
carto generate "北京" --theme midnight --distance 3000
carto generate "Shanghai" --theme cyberpunk --format svg
carto generate "Helsinki" --template pure --width 16 --height 9 -o output/my.png

# 列出主题
carto themes list

# 批量生成
carto batch cities.csv --parallel
```

## 项目结构

```
Carto/
├── frontend/app.py       # Web UI (FastAPI + Leaflet)
├── src/carto/
│   ├── generator.py      # 核心渲染引擎
│   ├── themes.py         # 18 个主题配色
│   ├── cli.py            # CLI 接口
│   ├── cache.py          # OSM 磁盘缓存
│   ├── config.py         # 配置加载
│   └── batch.py          # 批量处理
├── themes/               # 主题 YAML 文件
├── output/               # 输出目录
│   └── previews/         # 主题预览缩略图
├── config.yaml           # 默认配置
├── start.bat             # Windows 一键启动
├── tests/                # 64 个单元测试
└── PLAN.md               # 原始设计文档
```

## 依赖

- Python ≥ 3.11
- osmnx — OSM 数据获取
- matplotlib — 路网渲染
- shapely / numpy — 几何计算
- fastapi / uvicorn — Web 服务
- click — CLI 框架

## 测试

```bash
python3 -m pytest tests/ -v
# 64 passed
```

## 配置

编辑 `config.yaml` 或通过 CLI:

```bash
carto config set theme ocean
carto config set distance 5000
carto config show
```

## 技术说明

### 路网渲染流程

```
用户输入 → 地理编码 → 并行抓取 OSM 数据 → matplotlib 分层渲染 → bytes → 存盘 / 返回
```

### 8 级道路分类

| 等级 | 道路类型 | 线宽 |
|------|---------|------|
| 0 | motorway (高速) | 1.8 |
| 1 | trunk / primary (主干道) | 1.5 |
| 2 | secondary (次干道) | 1.2 |
| 3 | tertiary (三级道路) | 0.9 |
| 4 | residential (居住区) | 0.6 |
| 5 | service (服务道路) | 0.4 |
| 6 | track / footway (小路) | 0.3 |
| 7 | default (默认) | 0.25 |

### 国内网络说明

- **高德地图瓦片**: 国内可访问，无需 API Key
- **Overpass API**: 国内可能较慢，设置了 300s 超时 + 多镜像 fallback
- **Nominatim 地理编码**: 国内不可用时请用坐标输入或下拉菜单

## License

MIT
