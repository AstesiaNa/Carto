# Carto 调试指南

项目地址: `E:\HermesCodingProjects\2026-05-29\`
已安装为可编辑包: `pip install -e .`

---

## 1. 快速验证 — CLI 是否正常

```bash
# 进入项目目录
cd /mnt/e/HermesCodingProjects/2026-05-29

# 查看所有命令
carto --help

# 列出 18 个主题
carto themes list

# 查看某个主题详情
carto themes show midnight

# 查看当前配置
carto config show

# 修改配置（会写入当前目录 config.yaml）
carto config set theme ocean
carto config set distance 5000
```

预期输出: 命令正常打印信息，无报错。

---

## 2. 核心测试 — 生成第一张海报

生成过程需要网络（从 OpenStreetMap 拉取数据），第一张会比较慢（~30-60 秒），后续走缓存会快很多。

### 2.1 命令行生成

```bash
# 最简单的用法
carto generate "北京"

# 完整参数
carto generate "Paris" --country France --theme midnight --distance 3000 --format png --output ./output/myposter.png

# 缩小半径快速测试
carto generate "Helsinki" --distance 1000 -o ./output/helsinki.png

# 带地标
carto generate "上海" --landmark "外滩:31.2400,121.4900" --landmark "东方明珠:31.2397,121.4997"
```

### 2.2 Python 直接调用（适合调试）

```bash
python3 -c "
from carto.generator import generate

# 生成一张很小范围的海报（快速测试）
data = generate(
    city='Helsinki',
    theme='midnight',
    distance=1000,
    format='png',
    dpi=150,
    figsize=(6, 6),
)

# 写文件
with open('output/test_helsinki.png', 'wb') as f:
    f.write(data)

print(f'生成成功: {len(data)} bytes → output/test_helsinki.png')
"
```

### 2.3 预期结果

成功时:
```
地理编码完成 (Helsinki): 60.1699, 24.9384 (0.8s)
渲染完成 (15.2s, 1250.5 KB)
✓ 已保存: output/helsinki_midnight_1000m_12x12.png
```

---

## 3. 调试模式 — 查看详细日志

### 3.1 启用 INFO 日志

默认 logging 级别是 WARNING。要看到详细进度，设置环境变量：

```bash
# 方案 A: 运行时设置
PYTHONLOG=INFO python3 -c "
import logging
logging.basicConfig(level=logging.INFO)
from carto.generator import generate
generate(city='Berlin', distance=1500)
" 2>&1

# 方案 B: 用简易包装脚本
debug() {
    cd /mnt/e/HermesCodingProjects/2026-05-29
    python3 -c "
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
from carto.generator import generate
data = generate($1)
with open('${2:-output/debug.png}', 'wb') as f:
    f.write(data)
print(f'Done: {len(data)} bytes')
" 2>&1
}
```

### 3.2 阶段回调调试

在代码里传入 `on_stage` 回调即可看到每个阶段的耗时：

```python
def on_stage(stage):
    print(f"▶ 阶段: {stage}")

data = generate(city='Tokyo', distance=2000, on_stage=on_stage)
```

---

## 4. 常见问题 & 排查

### 4.1 "未找到城市"

```
ValueError: 未找到城市 'xxx' — 请检查拼写或添加国家
```

**原因:** Nominatim 地理编码失败。中文城市名通常支持良好，但小城市可能需要加国家。

**排查:**
```bash
# 手动测试地理编码
python3 -c "
import osmnx as ox
try:
    point = ox.geocode('上海')
    print(f'成功: {point}')
except Exception as e:
    print(f'失败: {e}')
"
```

### 4.2 "区域过大"

```
ValueError: 区域过大 — 请减小半径
```

**原因:** 半径 > 35000 米 或 OSM 数据量太大（内存不足）。

**解决:** 减小 `--distance` 参数，或先试小城市。

### 4.3 "路网数据获取失败"

```
ValueError: 路网数据获取失败: ...
```

**可能原因:**
1. 网络不通 → 检查能否访问 `overpass-api.de`
2. Overpass API 限流 → 等 60 秒重试
3. 区域无路网数据 → 换大城市

**排查:**
```bash
# 测试 Overpass 连通性
curl -s "https://overpass-api.de/api/interpreter" -d "[out:json];node(51,13,52,14);out count;" | head
```

### 4.4 SSL 证书错误（WSL 常见）

```bash
# 更新 CA 证书
sudo apt-get install -y ca-certificates
```

### 4.5 "AttributeError: module 'osmnx' has no attribute 'graph_from_point'"

**原因:** OSMnx 版本不兼容。

**解决:** 检查版本并锁定：
```bash
python3 -c "import osmnx; print(osmnx.__version__)"
pip install osmnx==2.1.0  # 锁定已知兼容版本
```

---

## 5. 缓存调试

```bash
# 查看缓存状态
carto cache info

# 清除全部缓存
carto cache clear

# 手动检查缓存目录
ls -lh ~/.carto/cache/

# 看看缓存文件大小分布
du -sh ~/.carto/cache/*.carto_cache | sort -rh | head -10
```

正常情况: 缓存文件每个 ~1-50MB（取决于城市大小），命名是 SHA256 哈希。

---

## 6. Python 脚本完整测试

```python
#!/usr/bin/env python3
"""carto_debug.py — 完整调试脚本"""
import logging
import sys
from pathlib import Path

# 启用详细日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)

from carto.generator import generate

# 测试用例
tests = [
    {"city": "Helsinki", "theme": "midnight", "distance": 1500},
    {"city": "上海", "theme": "cyberpunk", "distance": 2000},
    {"city": "Berlin", "theme": "blueprint", "distance": 3000, "format": "svg"},
    {"city": "Tokyo", "theme": "neon", "distance": 2500, "show_water": False},
]

out_dir = Path("output")
out_dir.mkdir(exist_ok=True)

for i, params in enumerate(tests):
    city = params["city"]
    theme = params.get("theme", "midnight")
    fmt = params.get("format", "png")
    dist = params.get("distance", 2000)

    print(f"\n[{i+1}/{len(tests)}] {city} — {theme} — {fmt} — {dist}m")

    try:
        data = generate(**params)
        filename = f"{city}_{theme}_{dist}m.{fmt}"
        (out_dir / filename).write_bytes(data)
        print(f"  ✓ {filename} ({len(data)/1024:.0f} KB)")
    except Exception as e:
        print(f"  ✗ {e}")
```

运行: `python3 carto_debug.py`

---

## 7. 性能调优

### 7.1 首次生成太慢

- 首次需要下载 OSM 数据（30-60 秒）
- 同一城市第二次生成会走缓存（~5-10 秒）
- 减小 `--distance` 可大幅提速（半径减半 → 数据量减 ~4x）

### 7.2 海报文件太大

| 格式 | 典型大小 | 适合场景 |
|------|---------|---------|
| PNG 150dpi | ~500KB | 预览、分享 |
| PNG 300dpi | ~2-5MB | 打印 |
| SVG | ~1-10MB | 矢量编辑 |
| PDF | ~2-8MB | 专业打印 |

### 7.3 内存不足

大城市（东京/纽约）+ 大半径（>10km）可能有内存问题：
- 先用 `distance=2000` 测试
- 确认内存使用: `watch -n 2 free -m`
- 极限: 半径每翻倍，OSM 数据量约增 4 倍

---

## 8. 调试路线图

从简单到复杂依次排查：

```
1. carto --help                    → CLI 是否工作
2. carto themes show midnight      → 主题加载是否正常
3. carto generate "Helsinki" --distance 1000  → 核心流程
4. 检查 output/ 下是否生成了图片   → 成功
5. 换城市/换主题/换格式测试        → 功能完整性
6. 批量: 创建 CSV 然后 carto batch  → 批量流程
7. 缓存: carto cache info          → 缓存正常工作
```

如果第 3 步失败，直接问我就行，把完整错误输出贴过来。
