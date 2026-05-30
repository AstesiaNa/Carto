# 代码效率审查报告 — Round 1 (2026-05-29)

## 审查方式
由于当前环境的 Claude Code（DeepSeek 代理）协议不兼容，由 Hermes 人工审查。

---

## 1. generator.py — 核心渲染引擎 ✅ 良好

### 内存管理 ✅
- `plt.close(fig)` + `plt.close("all")` 在 `finally` 中，确保 matplotlib 不泄漏
- 函数返回 `bytes`，不持有全局状态——纯函数设计
- 无全局 mutable 容器（除地理编码 LRU 缓存）

### 建议优化 ⚡
- **第 406 行**: `matplotlib.use()` 在每次 generate 调用时切换后端，效率低。建议在模块顶部一次性设置，或通过 context manager 切换
- **第 414 行**: `ox.project_graph(graph)` 对大图是 O(N) 操作，但未能缓存到磁盘。建议在 `cache.py` 中同时缓存投影后的图
- **字体加载**: 每次调用重新创建 `FontProperties` 对象，可缓存

## 2. cache.py — OSM 缓存 ✅ 良好

### 设计 ✅
- SHA256 哈希键值 = 无碰撞风险
- pickled 格式兼容大多数 Python 对象
- 异常处理完善（读失败自动删文件）

### 建议优化 ⚡
- pickled graph 文件可能很大（东京 >500MB）。建议添加 `max_size_mb` 配置，超限自动清理最旧缓存
- 未压缩。对大文件可考虑 `gzip` 压缩后再存（节省 30-50% 空间）

## 3. batch.py — 批量处理 ✅ 良好

### 设计 ✅
- CSV/JSON 双格式支持
- 单任务失败不影响整体
- 可选并行/串行模式

### 建议优化 ⚡
- **第 83 行**: 并行模式使用 `ThreadPoolExecutor`，但 OSMnx 调用了 `_overpass_lock`，实际是串行化的。建议并行时使用 `ProcessPoolExecutor`（每个进程独立 overpass_url）
- 缺少进度条（tqdm 可选依赖），建议添加以改善 UX

## 4. cli.py — CLI 设计 ✅ 良好

### 设计 ✅
- Click 命令层次清晰：generate / batch / themes / config / cache
- 参数校验完善（主题存在性检查、地标格式校验）
- 配置优先级正确（CLI > config.yaml > 内置）

### 建议优化 ⚡
- **第 85-102 行**: generator 调用部分被注释了。正式版需要取消注释并添加 `try/except`
- **config set 命令**: 对 `figsize: [12, 12]` 这类复合类型的 set 需要更完善的解析

## 5. themes.py — 主题系统 ✅ 良好

### 设计 ✅
- 18 个主题 12 色键完整
- 查询函数简单高效

### 建议优化 ⚡
- All 376 行是纯数据，可以把主题定义抽到 YAML 文件（放在 `themes/` 目录），themes.py 只做加载逻辑。这样用户可直接编辑 YAML 添加新主题
- 当前是硬编码 dict，内存约 30KB——可以忽略不计

## 6. 潜在 Bug 排查

| 位置 | 风险 | 严重度 |
|------|------|--------|
| generator.py:406 — `matplotlib.use()` 在渲染才设置 | SVG/PDF 输出必须在 figure 创建前设置后端才会生效 | 🔴 高 |
| generator.py:331 — cache_key 包含 query + distance + figsize，但不含 theme | 换主题会命中相同缓存，节省重复抓取——这是期望行为 | ✅ |
| cache.py:58 — `import warnings` 临时抑制 | 正确，仅用于异常日志 | ✅ |
| batch.py:83 — ThreadPoolExecutor with _overpass_lock | 并行退化为串行 | 🟡 中 |

## 7. 修复建议（优先级排序）

1. **🔴 紧急**: 把 `matplotlib.use()` 移到模块级别，或使用一次设置
2. **🟡 中等**: batch 并行改用 ProcessPoolExecutor 避免锁竞争
3. **🟡 中等**: 缓存文件添加 gzip 压缩 + 最大容量控制
4. **🟢 优化**: 添加 tqdm 进度条
5. **🟢 优化**: 主题 YAML 文件化
