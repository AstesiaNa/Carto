"""主题系统单元测试 — 覆盖 list_themes, get_theme, get_render_colors"""

import pytest
from carto.themes import list_themes, get_theme, get_render_colors, THEMES


class TestListThemes:
    """list_themes 函数测试"""

    def test_returns_18_themes(self):
        """list_themes() 返回 18 个主题"""
        themes = list_themes()
        assert len(themes) == 18

    def test_each_theme_has_required_keys(self):
        """每个主题包含 id, name, description, preview_colors"""
        for theme in list_themes():
            assert "id" in theme
            assert "name" in theme
            assert "description" in theme
            assert "preview_colors" in theme

    def test_preview_colors_is_list_of_strings(self):
        """preview_colors 是字符串列表"""
        for theme in list_themes():
            colors = theme["preview_colors"]
            assert isinstance(colors, list)
            for c in colors:
                assert isinstance(c, str)
                assert c.startswith("#")

    def test_ids_match_THEMES_keys(self):
        """主题 id 列表与 THEMES 的键一致"""
        theme_ids = {t["id"] for t in list_themes()}
        assert theme_ids == set(THEMES.keys())


class TestGetTheme:
    """get_theme 函数测试"""

    def test_midnight_returns_full_definition(self):
        """get_theme('midnight') 返回完整定义"""
        theme = get_theme("midnight")
        assert theme["id"] == "midnight"
        assert theme["name"] == "Midnight"
        assert theme["description"] == "深蓝色夜空底，电光蓝高速公路如星河璀璨"
        assert "render_colors" in theme
        assert "preview_colors" in theme
        assert isinstance(theme["render_colors"], dict)

    def test_ocean_has_render_colors(self):
        """get_theme('ocean') 渲染颜色齐全"""
        theme = get_theme("ocean")
        render = theme["render_colors"]
        assert "#" in render["bg"] and len(render["bg"]) == 7
        assert "#" in render["road_motorway"] and len(render["road_motorway"]) == 7

    def test_nonexistent_raises_KeyError(self):
        """不存在的主题抛出 KeyError"""
        with pytest.raises(KeyError):
            get_theme("nonexistent")
        with pytest.raises(KeyError):
            get_theme("")

    def test_all_themes_have_render_colors(self):
        """所有 18 个主题的 render_colors 结构一致"""
        expected_keys = {
            "bg", "text", "gradient_color", "water", "parks",
            "road_motorway", "road_primary", "road_secondary",
            "road_tertiary", "road_residential", "road_service",
            "road_track", "road_default",
        }
        for tid in THEMES:
            colors = get_theme(tid)["render_colors"]
            assert set(colors.keys()) == expected_keys, f"{tid} 缺少颜色键"


class TestGetRenderColors:
    """get_render_colors 函数测试"""

    def test_ocean_returns_13_color_dict(self):
        """get_render_colors('ocean') 返回 13 个颜色键"""
        colors = get_render_colors("ocean")
        assert len(colors) == 13

    def test_contains_road_keys(self):
        """包含 road_motorway, road_primary 等道路颜色键"""
        colors = get_render_colors("ocean")
        for key in [
            "road_motorway",
            "road_primary",
            "road_secondary",
            "road_tertiary",
            "road_residential",
            "road_service",
            "road_track",
            "road_default",
        ]:
            assert key in colors

    def test_all_colors_start_with_hash_and_length_7(self):
        """每个颜色值以 # 开头，长度为 7"""
        for tid in THEMES:
            colors = get_render_colors(tid)
            for key, value in colors.items():
                assert value.startswith("#"), f"{tid}/{key}: {value} 不以 # 开头"
                assert len(value) == 7, f"{tid}/{key}: {value} 长度不为 7"

    def test_water_parks_bg_also_valid(self):
        """水体、公园、背景等颜色也符合格式"""
        colors = get_render_colors("midnight")
        assert colors["water"].startswith("#") and len(colors["water"]) == 7
        assert colors["parks"].startswith("#") and len(colors["parks"]) == 7
        assert colors["bg"].startswith("#") and len(colors["bg"]) == 7
        assert colors["text"].startswith("#") and len(colors["text"]) == 7
