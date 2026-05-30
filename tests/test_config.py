"""配置加载单元测试 — 覆盖 load_config"""

from carto.config import load_config, DEFAULTS


class TestLoadConfig:
    """load_config 函数测试"""

    def test_no_path_returns_defaults(self):
        """不传 path 时返回默认配置 dict"""
        config = load_config()
        assert isinstance(config, dict)

    def test_default_contains_theme(self):
        """默认配置包含 theme 键"""
        config = load_config()
        assert "theme" in config

    def test_default_contains_distance(self):
        """默认配置包含 distance 键"""
        config = load_config()
        assert "distance" in config

    def test_default_contains_format(self):
        """默认配置包含 format 键"""
        config = load_config()
        assert "format" in config

    def test_default_contains_dpi(self):
        """默认配置包含 dpi 键"""
        config = load_config()
        assert "dpi" in config

    def test_default_contains_figsize(self):
        """默认配置包含 figsize 键"""
        config = load_config()
        assert "figsize" in config

    def test_default_contains_show_water(self):
        """默认配置包含 show_water 键"""
        config = load_config()
        assert "show_water" in config

    def test_default_contains_show_parks(self):
        """默认配置包含 show_parks 键"""
        config = load_config()
        assert "show_parks" in config

    def test_default_theme_is_midnight(self):
        """默认 theme 为 midnight"""
        config = load_config()
        assert config["theme"] == "midnight"

    def test_default_distance_is_3000(self):
        """默认 distance 为 3000"""
        config = load_config()
        assert config["distance"] == 3000

    def test_default_format_is_png(self):
        """默认 format 为 png"""
        config = load_config()
        assert config["format"] == "png"

    def test_default_dpi_is_200(self):
        """加载项目 config.yaml 后 dpi 为 200"""
        config = load_config()
        assert config["dpi"] == 200

    def test_default_figsize_is_12_12(self):
        """加载项目 config.yaml 后 figsize 为 [12, 12]"""
        config = load_config()
        assert config["figsize"] == [12, 12]

    def test_default_show_water_is_true(self):
        """默认 show_water 为 True"""
        config = load_config()
        assert config["show_water"] is True

    def test_default_show_parks_is_true(self):
        """默认 show_parks 为 True"""
        config = load_config()
        assert config["show_parks"] is True

    def test_config_not_same_object_as_DEFAULTS(self):
        """返回的配置是深拷贝，修改不影响 DEFAULTS"""
        config = load_config()
        config["theme"] = "ocean"
        assert DEFAULTS["theme"] == "midnight"
