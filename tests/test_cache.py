"""缓存键生成单元测试 — 覆盖 _build_key"""

from carto.cache import _build_key


class TestBuildKey:
    """_build_key 函数测试"""

    def test_returns_string(self):
        """返回字符串"""
        key = _build_key("北京", "", 3000, (16, 9))
        assert isinstance(key, str)

    def test_length_is_64(self):
        """返回 64 字符的 hex 字符串"""
        key = _build_key("北京", "", 3000, (16, 9))
        assert len(key) == 64

    def test_only_hex_chars(self):
        """只包含 0-9 和 a-f"""
        key = _build_key("北京", "", 3000, (16, 9))
        assert all(c in "0123456789abcdef" for c in key)

    def test_same_params_same_key(self):
        """相同参数返回相同 key"""
        k1 = _build_key("北京", "", 3000, (16, 9))
        k2 = _build_key("北京", "", 3000, (16, 9))
        assert k1 == k2

    def test_different_city_different_key(self):
        """不同城市返回不同 key"""
        k1 = _build_key("北京", "", 3000, (16, 9))
        k2 = _build_key("上海", "", 3000, (16, 9))
        assert k1 != k2

    def test_different_distance_different_key(self):
        """不同距离返回不同 key"""
        k1 = _build_key("北京", "", 3000, (16, 9))
        k2 = _build_key("北京", "", 5000, (16, 9))
        assert k1 != k2

    def test_different_figsize_different_key(self):
        """不同 figsize 返回不同 key"""
        k1 = _build_key("北京", "", 3000, (16, 9))
        k2 = _build_key("北京", "", 3000, (12, 12))
        assert k1 != k2

    def test_different_country_different_key(self):
        """不同国家返回不同 key"""
        k1 = _build_key("Beijing", "China", 3000, (16, 9))
        k2 = _build_key("Beijing", "", 3000, (16, 9))
        assert k1 != k2

    def test_english_and_chinese_same_city_different_key(self):
        """中英文城市名产生不同的 key"""
        k1 = _build_key("北京", "", 3000, (16, 9))
        k2 = _build_key("Beijing", "China", 3000, (16, 9))
        assert k1 != k2
