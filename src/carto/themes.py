"""
主题系统 — 18 个内置城市地图海报配色主题

每个主题定义了 13 个渲染色键:
- bg: 背景色
- text: 文字色
- gradient_color: 渐变色（通常与背景一致）
- water: 水体填充色
- parks: 公园/绿地填充色
- road_motorway: 高速公路
- road_primary: 主干道
- road_secondary: 次干道
- road_tertiary: 三级道路
- road_residential: 居住区道路
- road_service: 服务性道路（停车场通道、小巷等）
- road_track: 小路（步道、自行车道等）
- road_default: 默认道路

主题按亮度递减设计: 背景最亮/暗 → 水体次之 → 公园再次 → 道路按等级递减
"""

from typing import Any

# ──────────────────────────────────────────────
# 18 个内置主题定义
# ──────────────────────────────────────────────

THEMES: dict[str, dict[str, Any]] = {
    "default": {
        "name": "Default",
        "description": "清洁现代风格，白色底配暗红高速公路高亮",
        "preview_colors": ["#FFFFFF", "#707070", "#303030", "#5E1A1A"],
        "render_colors": {
            "bg": "#FFFFFF",
            "text": "#222222",
            "gradient_color": "#FFFFFF",
            "water": "#D6EAF8",
            "parks": "#D5F5E3",
            "road_motorway": "#5E1A1A",
            "road_primary": "#303030",
            "road_secondary": "#505050",
            "road_tertiary": "#707070",
            "road_residential": "#909090",
            "road_service": "#A0A0A0",
            "road_track": "#B0B0B0",
            "road_default": "#B8B8B8",
        },
    },
    "classic": {
        "name": "Classic",
        "description": "暖米色底配深棕高速公路，大地色系道路层次分明",
        "preview_colors": ["#F5F0E8", "#8C7868", "#4C3828", "#3C2818"],
        "render_colors": {
            "bg": "#F5F0E8",
            "text": "#2F2F2F",
            "gradient_color": "#F5F0E8",
            "water": "#C4D6C8",
            "parks": "#D4C8A0",
            "road_motorway": "#3C2818",
            "road_primary": "#4C3828",
            "road_secondary": "#6C5848",
            "road_tertiary": "#8C7868",
            "road_residential": "#B0A598",
            "road_service": "#C0B8A8",
            "road_track": "#C8C0B2",
            "road_default": "#CDC6BA",
        },
    },
    "midnight": {
        "name": "Midnight",
        "description": "深蓝色夜空底，电光蓝高速公路如星河璀璨",
        "preview_colors": ["#0D1117", "#26589E", "#3A7BC8", "#5BA3E6"],
        "render_colors": {
            "bg": "#0D1117",
            "text": "#C8D6E5",
            "gradient_color": "#0D1117",
            "water": "#0C1A30",
            "parks": "#0F1E18",
            "road_motorway": "#5BA3E6",
            "road_primary": "#3A7BC8",
            "road_secondary": "#26589E",
            "road_tertiary": "#1A4078",
            "road_residential": "#152C55",
            "road_service": "#122645",
            "road_track": "#10223E",
            "road_default": "#0F1F38",
        },
    },
    "ocean": {
        "name": "Ocean",
        "description": "深海蓝底配青绿色道路，宛如海底世界",
        "preview_colors": ["#001429", "#006060", "#3DAAA0", "#7ECFC8"],
        "render_colors": {
            "bg": "#001429",
            "text": "#B8DCE0",
            "gradient_color": "#001429",
            "water": "#001020",
            "parks": "#002828",
            "road_motorway": "#7ECFC8",
            "road_primary": "#3DAAA0",
            "road_secondary": "#008078",
            "road_tertiary": "#006060",
            "road_residential": "#004548",
            "road_service": "#003A3D",
            "road_track": "#003338",
            "road_default": "#002D32",
        },
    },
    "forest": {
        "name": "Forest",
        "description": "墨绿底配浅翠绿道路，如从林冠俯瞰森林",
        "preview_colors": ["#1A1C16", "#3D7A3D", "#5E9A5E", "#8FC88F"],
        "render_colors": {
            "bg": "#1A1C16",
            "text": "#C5D5B5",
            "gradient_color": "#1A1C16",
            "water": "#1A2530",
            "parks": "#1F2A18",
            "road_motorway": "#8FC88F",
            "road_primary": "#5E9A5E",
            "road_secondary": "#3D7A3D",
            "road_tertiary": "#2D5A2D",
            "road_residential": "#1F3A1F",
            "road_service": "#1A321A",
            "road_track": "#182E18",
            "road_default": "#162A16",
        },
    },
    "sunset": {
        "name": "Sunset",
        "description": "深紫夜空底配金黄/橙红色道路，日落余晖",
        "preview_colors": ["#1A0A2E", "#E8751A", "#FFB02E", "#FCE762"],
        "render_colors": {
            "bg": "#1A0A2E",
            "text": "#FFE0B2",
            "gradient_color": "#1A0A2E",
            "water": "#150830",
            "parks": "#2A1530",
            "road_motorway": "#FCE762",
            "road_primary": "#FFB02E",
            "road_secondary": "#E8751A",
            "road_tertiary": "#B84A1E",
            "road_residential": "#6A2820",
            "road_service": "#50201A",
            "road_track": "#431C18",
            "road_default": "#391814",
        },
    },
    "neon": {
        "name": "Neon",
        "description": "纯黑底配粉红/青色霓虹道路，赛博城夜景",
        "preview_colors": ["#0A0A0A", "#00E5FF", "#39FF14", "#FF1493"],
        "render_colors": {
            "bg": "#0A0A0A",
            "text": "#EAEAEA",
            "gradient_color": "#0A0A0A",
            "water": "#001212",
            "parks": "#0A120A",
            "road_motorway": "#FF1493",
            "road_primary": "#00E5FF",
            "road_secondary": "#39FF14",
            "road_tertiary": "#FFD700",
            "road_residential": "#2A1540",
            "road_service": "#201035",
            "road_track": "#1C0E30",
            "road_default": "#180C2C",
        },
    },
    "pastel": {
        "name": "Pastel",
        "description": "柔粉底配玫瑰粉/淡紫色道路，温柔甜美",
        "preview_colors": ["#FFF5F7", "#C0B0C0", "#C8A0C8", "#D48A9A"],
        "render_colors": {
            "bg": "#FFF5F7",
            "text": "#6B4C5A",
            "gradient_color": "#FFF5F7",
            "water": "#D8ECF5",
            "parks": "#D8F0D8",
            "road_motorway": "#D48A9A",
            "road_primary": "#C8A0C8",
            "road_secondary": "#C0B0C0",
            "road_tertiary": "#C0B8C0",
            "road_residential": "#C8C0C8",
            "road_service": "#D0C8D0",
            "road_track": "#D5D0D5",
            "road_default": "#D8D4D8",
        },
    },
    "monochrome": {
        "name": "Monochrome",
        "description": "黑白灰经典配色，极简纯粹的黑白城市地图",
        "preview_colors": ["#FFFFFF", "#888888", "#444444", "#222222"],
        "render_colors": {
            "bg": "#FFFFFF",
            "text": "#111111",
            "gradient_color": "#FFFFFF",
            "water": "#E8E8E8",
            "parks": "#EEEEEE",
            "road_motorway": "#222222",
            "road_primary": "#444444",
            "road_secondary": "#666666",
            "road_tertiary": "#888888",
            "road_residential": "#A0A0A0",
            "road_service": "#B0B0B0",
            "road_track": "#B8B8B8",
            "road_default": "#C0C0C0",
        },
    },
    "vintage": {
        "name": "Vintage",
        "description": "羊皮纸底配古金色道路，古典优雅老地图风",
        "preview_colors": ["#F4E4C1", "#6A5540", "#4A3520", "#A06828"],
        "render_colors": {
            "bg": "#F4E4C1",
            "text": "#3C2A1A",
            "gradient_color": "#F4E4C1",
            "water": "#D0CAA8",
            "parks": "#D4D0A0",
            "road_motorway": "#A06828",
            "road_primary": "#4A3520",
            "road_secondary": "#5A4530",
            "road_tertiary": "#6A5540",
            "road_residential": "#8A7A6A",
            "road_service": "#9A8A7A",
            "road_track": "#A49484",
            "road_default": "#AA9A8A",
        },
    },
    "arctic": {
        "name": "Arctic",
        "description": "冰蓝底配钢蓝色系道路，清冷通透的极地风格",
        "preview_colors": ["#F0F8FF", "#8FC0E0", "#4682B4", "#2C5F8A"],
        "render_colors": {
            "bg": "#F0F8FF",
            "text": "#2C3E50",
            "gradient_color": "#F0F8FF",
            "water": "#D0E8F8",
            "parks": "#D8EAE0",
            "road_motorway": "#2C5F8A",
            "road_primary": "#4682B4",
            "road_secondary": "#6BA3D6",
            "road_tertiary": "#8FC0E0",
            "road_residential": "#B0D4F0",
            "road_service": "#C0DDF2",
            "road_track": "#C5E0F4",
            "road_default": "#CAE3F5",
        },
    },
    "desert": {
        "name": "Desert",
        "description": "沙色底配陶土/赭石色道路，热情沙漠风情",
        "preview_colors": ["#F5DEB3", "#A07040", "#C55A1A", "#C8D8B8"],
        "render_colors": {
            "bg": "#F5DEB3",
            "text": "#3C2415",
            "gradient_color": "#F5DEB3",
            "water": "#C8D8B8",
            "parks": "#D8D0A0",
            "road_motorway": "#C55A1A",
            "road_primary": "#A07040",
            "road_secondary": "#B89868",
            "road_tertiary": "#C8AE80",
            "road_residential": "#D0BE90",
            "road_service": "#D5C498",
            "road_track": "#D8C89E",
            "road_default": "#DACAA0",
        },
    },
    "cyberpunk": {
        "name": "Cyberpunk",
        "description": "深紫底配粉红/青色霓虹道路，赛博朋克风格",
        "preview_colors": ["#0D0221", "#B829DD", "#05D9E8", "#FF2A6D"],
        "render_colors": {
            "bg": "#0D0221",
            "text": "#D1F7FF",
            "gradient_color": "#0D0221",
            "water": "#08061A",
            "parks": "#100830",
            "road_motorway": "#FF2A6D",
            "road_primary": "#05D9E8",
            "road_secondary": "#B829DD",
            "road_tertiary": "#7B2D8E",
            "road_residential": "#2A1648",
            "road_service": "#22123E",
            "road_track": "#1E1039",
            "road_default": "#1A0E35",
        },
    },
    "watercolor": {
        "name": "Watercolor",
        "description": "亚麻底配灰蓝绿色道路，清透水彩画风格",
        "preview_colors": ["#FAF0E6", "#88A8A5", "#6B8E8E", "#4A7A7A"],
        "render_colors": {
            "bg": "#FAF0E6",
            "text": "#3A4A4A",
            "gradient_color": "#FAF0E6",
            "water": "#C8D8D8",
            "parks": "#D0E0D0",
            "road_motorway": "#4A7A7A",
            "road_primary": "#6B8E8E",
            "road_secondary": "#88A8A5",
            "road_tertiary": "#A0BBB8",
            "road_residential": "#B8CCC8",
            "road_service": "#C4D4D0",
            "road_track": "#CAD8D4",
            "road_default": "#CDDBD6",
        },
    },
    "blueprint": {
        "name": "Blueprint",
        "description": "深蓝底配白色/浅蓝道路，工程蓝图风格",
        "preview_colors": ["#003082", "#7EB0E0", "#D0E4F8", "#FFFFFF"],
        "render_colors": {
            "bg": "#003082",
            "text": "#FFFFFF",
            "gradient_color": "#003082",
            "water": "#002868",
            "parks": "#003870",
            "road_motorway": "#FFFFFF",
            "road_primary": "#D0E4F8",
            "road_secondary": "#A0C8F0",
            "road_tertiary": "#7EB0E0",
            "road_residential": "#5090D0",
            "road_service": "#4080C0",
            "road_track": "#3878B8",
            "road_default": "#3070B0",
        },
    },
    "autumn": {
        "name": "Autumn",
        "description": "深棕底配金色/橙红色道路，秋日暖意正浓",
        "preview_colors": ["#2D1B00", "#D2691E", "#FF8C00", "#FFD700"],
        "render_colors": {
            "bg": "#2D1B00",
            "text": "#FFE4B5",
            "gradient_color": "#2D1B00",
            "water": "#1A1510",
            "parks": "#2A2010",
            "road_motorway": "#FFD700",
            "road_primary": "#FF8C00",
            "road_secondary": "#D2691E",
            "road_tertiary": "#A0522D",
            "road_residential": "#5A3520",
            "road_service": "#4D2E1C",
            "road_track": "#462B1A",
            "road_default": "#402818",
        },
    },
    "minimal": {
        "name": "Minimal",
        "description": "浅灰底配深灰道路层次，极致简约北欧风",
        "preview_colors": ["#FAFAFA", "#9E9E9E", "#616161", "#424242"],
        "render_colors": {
            "bg": "#FAFAFA",
            "text": "#424242",
            "gradient_color": "#FAFAFA",
            "water": "#ECEFF1",
            "parks": "#F0F0F0",
            "road_motorway": "#424242",
            "road_primary": "#616161",
            "road_secondary": "#808080",
            "road_tertiary": "#9E9E9E",
            "road_residential": "#BCBCBC",
            "road_service": "#CECECE",
            "road_track": "#D6D6D6",
            "road_default": "#DCDCDC",
        },
    },
    "aurora": {
        "name": "Aurora",
        "description": "暗夜底配青绿荧光道路，极光主题绮丽梦幻",
        "preview_colors": ["#0A0E27", "#009980", "#00D4A0", "#00FFC8"],
        "render_colors": {
            "bg": "#0A0E27",
            "text": "#D0F0E0",
            "gradient_color": "#0A0E27",
            "water": "#0A1020",
            "parks": "#0E1A12",
            "road_motorway": "#00FFC8",
            "road_primary": "#00D4A0",
            "road_secondary": "#009980",
            "road_tertiary": "#006650",
            "road_residential": "#003A30",
            "road_service": "#002D25",
            "road_track": "#00261F",
            "road_default": "#00201A",
        },
    },
}


def list_themes() -> list[dict]:
    """返回所有可用主题的元信息列表（含 name, description, id, preview_colors）"""
    return [
        {
            "id": tid,
            "name": info["name"],
            "description": info["description"],
            "preview_colors": info["preview_colors"],
        }
        for tid, info in THEMES.items()
    ]


def get_theme(theme_id: str) -> dict:
    """按 ID 返回单个主题的完整定义，查不到时抛出 KeyError"""
    if theme_id not in THEMES:
        raise KeyError(f"未知主题: '{theme_id}'，可用主题: {', '.join(THEMES.keys())}")
    return {**THEMES[theme_id], "id": theme_id}


def get_render_colors(theme_id: str) -> dict:
    """获取指定主题的 13 色渲染色键，用于 generator 渲染"""
    return get_theme(theme_id)["render_colors"]
