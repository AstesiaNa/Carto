"""
批量处理模块 — 从 CSV/JSON 文件读取任务列表并批量生成海报

CSV 格式:
    city,country,theme,distance,landmarks,output_name
    北京,中国,midnight,3000,故宫:39.9163,116.3972|天安门:39.9054,116.3976,beijing
    Paris,France,ocean,2000,,paris

JSON 格式:
    [
        {"city": "北京", "country": "中国", "theme": "midnight", "distance": 3000},
        {"city": "Tokyo", "theme": "neon", "distance": 5000}
    ]
"""

import csv
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def load_tasks(file_path: str) -> list[dict[str, Any]]:
    """
    从 CSV 或 JSON 文件加载任务列表

    参数:
        file_path: 输入文件路径（.csv 或 .json）

    返回:
        任务字典列表
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    suffix = path.suffix.lower()

    if suffix == ".json":
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and "tasks" in data:
            return data["tasks"]
        if isinstance(data, list):
            return data
        raise ValueError("JSON 格式错误，应为任务数组或 {tasks: [...]}")

    if suffix == ".csv":
        tasks = []
        with open(path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            # 去除字段名首尾空格
            reader.fieldnames = [fn.strip() for fn in reader.fieldnames] if reader.fieldnames else []
            for row in reader:
                task = {}
                for key, value in row.items():
                    key = key.strip()
                    if value:
                        task[key] = value.strip()
                # 解析地标
                landmarks_str = task.pop("landmarks", "")
                if landmarks_str:
                    landmarks = []
                    for lm_part in landmarks_str.split("|"):
                        parts = lm_part.strip().split(":")
                        if len(parts) == 2:
                            name = parts[0]
                            coords = parts[1].split(",")
                            if len(coords) == 2:
                                try:
                                    landmarks.append({
                                        "name": name,
                                        "lat": float(coords[0].strip()),
                                        "lon": float(coords[1].strip()),
                                    })
                                except ValueError:
                                    pass
                    if landmarks:
                        task["landmarks"] = landmarks
                # 转换数字
                if "distance" in task:
                    task["distance"] = int(task["distance"])
                tasks.append(task)
        return tasks

    raise ValueError(f"不支持的文件格式: {suffix}，仅支持 .csv 和 .json")


def _process_one(task: dict, output_dir: str) -> dict:
    """
    处理单个生成任务

    返回:
        {"city": ..., "status": "ok"|"error", "output_path": ..., "error": ...}
    """
    from carto.generator import generate

    city = task.get("city", "")
    theme = task.get("theme", "midnight")
    distance = int(task.get("distance", 3000))
    output_name = task.get("output_name", city)

    try:
        result = generate(
            city=city,
            country=task.get("country", ""),
            theme=theme,
            distance=distance,
            format=task.get("format", "png"),
            dpi=int(task.get("dpi", 300)),
            figsize=(
                float(task.get("fig_width", 12)),
                float(task.get("fig_height", 12)),
            ),
            landmarks=task.get("landmarks"),
            show_water=task.get("show_water", "true").lower() != "false",
            show_parks=task.get("show_parks", "true").lower() != "false",
            custom_title=task.get("custom_title", ""),
        )

        out_path = Path(output_dir) / f"{output_name}_{theme}_{distance}m.png"
        # 避免覆盖
        if out_path.exists():
            stem = out_path.stem
            out_path = out_path.with_name(f"{stem}_{int(time.time())}.png")
        out_path.write_bytes(result)

        return {
            "city": city,
            "status": "ok",
            "output_path": str(out_path),
            "error": None,
        }
    except Exception as e:
        logger.error("批量任务失败: %s — %s", city, e)
        return {
            "city": city,
            "status": "error",
            "output_path": None,
            "error": str(e),
        }


def run_batch(
    tasks: list[dict[str, Any]],
    output_dir: str = "./output/batch",
    parallel: bool = False,
    max_workers: int = 3,
) -> list[dict]:
    """
    执行批量生成任务

    参数:
        tasks: 任务字典列表
        output_dir: 输出目录
        parallel: 是否并行生成
        max_workers: 并行数

    返回:
        每个任务的结果列表
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []

    if parallel:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(_process_one, t, output_dir): t
                for t in tasks
            }
            for future in as_completed(futures):
                results.append(future.result())
    else:
        for i, task in enumerate(tasks):
            logger.info("批量任务 [%d/%d]: %s", i + 1, len(tasks), task.get("city", "?"))
            results.append(_process_one(task, output_dir))

    return results
