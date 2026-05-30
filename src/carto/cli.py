"""
命令行接口 — Click CLI

子命令:
  generate   生成单张城市海报
  batch      从 CSV/JSON 批量生成海报
  themes     列出/查看主题
  config     查看/修改配置
  cache      管理 OSM 缓存
"""

import json
import sys
from pathlib import Path

import click

from carto import config as config_module
from carto import themes as themes_module


# ──────────────────────────────────────────────
# 主入口
# ──────────────────────────────────────────────

@click.group()
@click.option("--config", "-c", "config_path", help="配置文件路径，覆盖默认")
@click.pass_context
def main(ctx: click.Context, config_path: str | None) -> None:
    """Carto — 把任何城市变成艺术海报"""
    # 将配置挂到上下文中，子命令可直接使用
    ctx.ensure_object(dict)
    ctx.obj["config"] = config_module.load_config(config_path)


# ──────────────────────────────────────────────
# generate — 单张生成
# ──────────────────────────────────────────────

@main.command()
@click.argument("city")
@click.option("--country", "-c", help="国家（可选，辅助地理编码）")
@click.option("--theme", "-t", help="配色主题（默认读取配置）")
@click.option("--distance", "-d", type=int, help="地图半径（米）")
@click.option("--format", "-f", "fmt", type=click.Choice(["png", "svg", "pdf"]), help="输出格式")
@click.option("--dpi", type=int, help="输出分辨率")
@click.option("--width", type=float, help="画布宽度（英寸）")
@click.option("--height", type=float, help="画布高度（英寸）")
@click.option("--output", "-o", help="输出路径（默认 output/ 目录）")
@click.option("--title", help="自定义海报标题")
@click.option("--template", type=click.Choice(["pure", "minimal", "watermark", "compact", "bottom-title", "top-title", "hero"]),
              help="布局模板（pure=纯路网, minimal=无文字, watermark=角标水印, compact=紧凑, hero=大字等）")
@click.option("--landmark", "-l", multiple=True, help="地标，格式: 名称:纬度,经度")
@click.option("--no-water", is_flag=True, help="不渲染水体")
@click.option("--no-parks", is_flag=True, help="不渲染公园")
@click.option("--line-width-mult", type=float, default=1.0, help="线宽倍率 (0.3~3.0)")
@click.option("--layers", type=click.Choice(["composite", "separate"]), default="composite",
              help="输出模式：composite=合成图, separate=分离图层")
@click.pass_context
def generate(
    ctx: click.Context,
    city: str,
    country: str | None,
    theme: str | None,
    distance: int | None,
    fmt: str | None,
    dpi: int | None,
    width: float | None,
    height: float | None,
    output: str | None,
    title: str | None,
    template: str | None,
    landmark: tuple[str, ...],
    no_water: bool,
    no_parks: bool,
    line_width_mult: float,
    layers: str,
) -> None:
    """生成一张城市的艺术地图海报"""
    cfg = ctx.obj["config"]

    # 合并 CLI 参数与配置
    theme_name = theme or cfg["theme"]
    dist = distance or cfg["distance"]
    out_fmt = fmt or cfg["format"]
    out_dpi = dpi or cfg["dpi"]
    fig_w = width or cfg["figsize"][0]
    fig_h = height or cfg["figsize"][1]
    show_water = not no_water and cfg["show_water"]
    show_parks = not no_parks and cfg["show_parks"]
    tmpl = template or cfg.get("template", "pure")

    # 解析地标
    landmarks = []
    for lm in landmark:
        try:
            name, coords = lm.split(":", 1)
            lat_str, lon_str = coords.split(",", 1)
            landmarks.append({
                "name": name,
                "lat": float(lat_str.strip()),
                "lon": float(lon_str.strip()),
            })
        except (ValueError, IndexError):
            click.echo(f"⚠ 地标格式错误: {lm}（应为 名称:纬度,经度）", err=True)

    # 确认主题存在
    try:
        themes_module.get_render_colors(theme_name)
    except KeyError as e:
        click.echo(f"✗ {e}", err=True)
        sys.exit(1)

    click.echo(
        f"🎨 生成 {city} 的海报...\n"
        f"   主题: {theme_name}  |  半径: {dist}m  |  格式: {out_fmt}\n"
        f"   尺寸: {fig_w}×{fig_h}英寸 @ {out_dpi}dpi"
    )
    if landmarks:
        click.echo(f"   地标: {', '.join(lm['name'] for lm in landmarks)}")
    click.echo(f"   模板: {tmpl}")

    # 调用生成器
    try:
        from carto.generator import generate as gen_func
        result = gen_func(
            city=city, country=country or "",
            theme=theme_name, distance=dist,
            format=out_fmt, dpi=out_dpi,
            figsize=(fig_w, fig_h),
            landmarks=landmarks or None,
            custom_title=title or "",
            show_water=show_water, show_parks=show_parks,
            template=tmpl,
            line_width_multiplier=line_width_mult,
            layers=layers,
        )
        # 从 dict 结果中提取合成图
        composite = result.get("composite") or next(iter(result.values()))
        out_path = output or Path.cwd() / "output" / f"{city}_{theme_name}_{dist}m_{fig_w}x{fig_h}.{out_fmt}"
        out_path = Path(out_path).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(composite)
        click.echo(f"✓ 已保存: {out_path}")
    except Exception as e:
        click.echo(f"✗ 生成失败: {e}", err=True)
        sys.exit(1)


# ──────────────────────────────────────────────
# themes — 主题管理
# ──────────────────────────────────────────────

@main.group()
def themes() -> None:
    """查看和管理配色主题"""
    pass


@themes.command("list")
def themes_list() -> None:
    """列出所有可用主题"""
    items = themes_module.list_themes()
    click.echo(f"可用主题 ({len(items)} 个):\n")
    for t in items:
        colors = " · ".join(t["preview_colors"][:3])
        click.echo(f"  {t['id']:<15}  {t['name']:<12}  {t['description']}")
        click.echo(f"  {'':15}  {'':12}  🎨 {colors}")
        click.echo()


@themes.command("show")
@click.argument("theme_id")
def themes_show(theme_id: str) -> None:
    """查看单个主题的详细配色"""
    try:
        t = themes_module.get_theme(theme_id)
    except KeyError as e:
        click.echo(f"✗ {e}", err=True)
        sys.exit(1)

    click.echo(f"主题: {t['name']} ({t['id']})")
    click.echo(f"描述: {t['description']}")
    click.echo("\n渲染色键:")
    for key, color in t["render_colors"].items():
        click.echo(f"  {key:<20} {color}")


# ──────────────────────────────────────────────
# config — 配置管理
# ──────────────────────────────────────────────

@main.group()
def config() -> None:
    """查看和修改配置"""
    pass


@config.command("show")
@click.pass_context
def config_show(ctx: click.Context) -> None:
    """显示当前生效的配置"""
    cfg = ctx.obj["config"]
    click.echo("当前配置:")
    for key, value in cfg.items():
        click.echo(f"  {key}: {value}")


@config.command("set")
@click.argument("key")
@click.argument("value")
def config_set(key: str, value: str) -> None:
    """修改配置项（保存到当前目录 config.yaml）"""
    # 尝试解析值类型
    parsed: str | int | float | bool | list
    if value.lower() in ("true", "false"):
        parsed = value.lower() == "true"
    else:
        try:
            parsed = int(value)
        except ValueError:
            try:
                parsed = float(value)
            except ValueError:
                parsed = value

    config_path = Path.cwd() / "config.yaml"
    if config_path.exists():
        import yaml
        with open(config_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
    else:
        cfg = {}

    cfg[key] = parsed

    import yaml
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(cfg, f, default_flow_style=False, allow_unicode=True)
    click.echo(f"✓ 已设置 {key}={parsed} → {config_path}")


# ──────────────────────────────────────────────
# cache — 缓存管理
# ──────────────────────────────────────────────

@main.group()
def cache() -> None:
    """管理 OSM 数据缓存"""
    pass


@cache.command("info")
@click.pass_context
def cache_info(ctx: click.Context) -> None:
    """查看缓存状态"""
    from carto.cache import get_cache_info
    info = get_cache_info()
    click.echo(f"缓存目录: {info['cache_dir']}")
    click.echo(f"缓存条目: {info['file_count']} 个")
    click.echo(f"总大小: {info['total_size_mb']:.1f} MB")
    if info["file_count"] > 0:
        click.echo(f"最旧缓存: {info['oldest']}")
        click.echo(f"最新缓存: {info['newest']}")


@cache.command("clear")
@click.pass_context
def cache_clear(ctx: click.Context) -> None:
    """清除所有 OSM 缓存"""
    from carto.cache import clear_cache
    count = clear_cache()
    click.echo(f"✓ 已清除 {count} 个缓存文件")


# ──────────────────────────────────────────────
# batch — 批量处理
# ──────────────────────────────────────────────

@main.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option("--output-dir", "-o", default="./output/batch", help="批量输出目录")
@click.option("--parallel", "-p", is_flag=True, help="并行生成")
@click.option("--dry-run", is_flag=True, help="仅显示任务列表，不实际生成")
@click.pass_context
def batch(
    ctx: click.Context,
    input_file: str,
    output_dir: str,
    parallel: bool,
    dry_run: bool,
) -> None:
    """从 CSV 或 JSON 文件批量生成海报"""
    from carto.batch import load_tasks, run_batch

    tasks = load_tasks(input_file)
    if not tasks:
        click.echo("✗ 未找到有效任务", err=True)
        sys.exit(1)

    click.echo(f"📋 共 {len(tasks)} 个任务:")
    for t in tasks:
        click.echo(f"   {t['city']:<15}  {t.get('theme', '?')}  {t.get('distance', 3000)}m")

    if dry_run:
        return

    out_dir = Path(output_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    results = run_batch(tasks, output_dir=str(out_dir), parallel=parallel)

    success = sum(1 for r in results if r["status"] == "ok")
    failed = sum(1 for r in results if r["status"] == "error")
    click.echo(f"✓ 完成: {success} 成功, {failed} 失败")


if __name__ == "__main__":
    main()
