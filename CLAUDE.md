# Carto — 本地城市地图海报生成器

## 语言与注释规则
- 所有注释使用中文
- 每个文件不超过 600 行
- 公共函数必须写 docstring（中文）
- 变量名使用英文，注释用中文

## 项目结构
```
/mnt/e/HermesCodingProjects/2026-05-29/Carto/
├── src/              # Python 模块
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py        # Click CLI
│   ├── config.py     # YAML 配置
│   ├── themes.py     # 主题定义
│   ├── generator.py  # 渲染引擎
│   ├── cache.py      # OSM 缓存
│   └── batch.py      # 批量处理
├── themes/           # YAML 主题文件
├── output/           # 输出目录
├── 修改日志/          # 每次修改的总结
├── examples/         # 示例文件
├── config.yaml       # 默认配置
├── pyproject.toml    # 项目元数据
└── PLAN.md           # 完整计划
```

## 依赖
- osmnx>=2.0 — OSM 数据
- matplotlib>=3.8 — 渲染
- shapely>=2.0 — 几何
- numpy>=1.24 — 渐层计算
- pyyaml>=6.0 — 配置
- click>=8.0 — CLI

## 输出规则
- 所有生成的 PNG/SVG/PDF 写到 output/ 目录
- 相同参数二次运行覆盖同名文件（自动加时间戳后缀不覆盖）
- 文件命名: `{城市}_{主题}_{距离}m_{宽}x{高}.{ext}`

## 代码规范
- Python 类型注解
- 函数/方法 4 空格缩进
- 类 2 个空行间隔
- 异常捕获要精确，不要裸 `except:`
- 使用 f-string 格式化
- generator.py 是核心，务必仔细实现
