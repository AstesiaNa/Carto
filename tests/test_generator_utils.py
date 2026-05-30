"""工具函数单元测试 — 覆盖 _is_latin 和 _make_result_cache_key"""

from carto.generator import _is_latin, _make_result_cache_key


class TestIsLatin:
    """_is_latin 函数测试"""

    def test_english_text(self):
        """纯英文 → True"""
        assert _is_latin("Hello") is True

    def test_numbers(self):
        """纯数字 → True"""
        assert _is_latin("12345") is True

    def test_chinese_text(self):
        """中文字符 → False"""
        assert _is_latin("你好") is False

    def test_empty_string(self):
        """空字符串 → True"""
        assert _is_latin("") is True

    def test_mixed_latin_and_numbers(self):
        """拉丁 + 数字混合 → True"""
        assert _is_latin("Road 66") is True

    def test_punctuation(self):
        """标点符号 → True"""
        assert _is_latin("Hello, world!") is True

    def test_japanese(self):
        """日文字符 → False"""
        assert _is_latin("東京") is False

    def test_special_chars(self):
        """特殊字符（空格、换行）→ True"""
        assert _is_latin("\n\t ") is True


class TestMakeResultCacheKey:
    """_make_result_cache_key 函数测试"""

    def test_returns_string(self):
        """返回字符串"""
        key = _make_result_cache_key(theme="midnight", distance=3000)
        assert isinstance(key, str)

    def test_length_is_64(self):
        """返回 64 字符的 hex 字符串"""
        key = _make_result_cache_key(theme="midnight", distance=3000)
        assert len(key) == 64

    def test_only_hex_chars(self):
        """只包含 0-9 和 a-f"""
        key = _make_result_cache_key(theme="midnight", distance=3000)
        assert all(c in "0123456789abcdef" for c in key)

    def test_same_params_same_key(self):
        """相同参数返回相同 key"""
        k1 = _make_result_cache_key(theme="midnight", distance=3000)
        k2 = _make_result_cache_key(theme="midnight", distance=3000)
        assert k1 == k2

    def test_different_params_different_key(self):
        """不同参数返回不同 key"""
        k1 = _make_result_cache_key(theme="midnight", distance=3000)
        k2 = _make_result_cache_key(theme="ocean", distance=3000)
        assert k1 != k2

    def test_excludes_on_stage(self):
        """排除 on_stage 参数（回调不可哈希）"""
        def cb():
            pass
        k1 = _make_result_cache_key(theme="midnight", distance=3000)
        k2 = _make_result_cache_key(theme="midnight", distance=3000, on_stage=cb)
        assert k1 == k2  # on_stage 被排除，所以 key 相同

    def test_extra_params_change_key(self):
        """额外参数改变缓存键"""
        k1 = _make_result_cache_key(theme="midnight")
        k2 = _make_result_cache_key(theme="midnight", extra="value")
        assert k1 != k2
