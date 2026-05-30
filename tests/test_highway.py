"""道路分类单元测试 — 测试 _classify_highway 函数"""

from carto.generator import _classify_highway


def test_motorway():
    """motorway / motorway_link → 0"""
    assert _classify_highway("motorway") == 0
    assert _classify_highway("motorway_link") == 0


def test_trunk_primary():
    """trunk / trunk_link / primary / primary_link → 1"""
    assert _classify_highway("trunk") == 1
    assert _classify_highway("trunk_link") == 1
    assert _classify_highway("primary") == 1
    assert _classify_highway("primary_link") == 1


def test_secondary():
    """secondary / secondary_link → 2"""
    assert _classify_highway("secondary") == 2
    assert _classify_highway("secondary_link") == 2


def test_tertiary():
    """tertiary / tertiary_link → 3"""
    assert _classify_highway("tertiary") == 3
    assert _classify_highway("tertiary_link") == 3


def test_residential():
    """residential / living_street / unclassified → 4"""
    assert _classify_highway("residential") == 4
    assert _classify_highway("living_street") == 4
    assert _classify_highway("unclassified") == 4


def test_service():
    """service / parking_aisle / driveway / alley → 5"""
    assert _classify_highway("service") == 5
    assert _classify_highway("parking_aisle") == 5
    assert _classify_highway("driveway") == 5
    assert _classify_highway("alley") == 5


def test_track():
    """track / bridleway / path / footway / sidewalk / cycleway / pedestrian → 6"""
    assert _classify_highway("track") == 6
    assert _classify_highway("bridleway") == 6
    assert _classify_highway("path") == 6
    assert _classify_highway("footway") == 6
    assert _classify_highway("sidewalk") == 6
    assert _classify_highway("cycleway") == 6
    assert _classify_highway("pedestrian") == 6


def test_unknown_type():
    """未知类型 → 7（最高索引，fallback）"""
    assert _classify_highway("unknown_type") == 7


def test_empty_string():
    """空字符串 → 7（fallback）"""
    assert _classify_highway("") == 7


def test_list_input():
    """list 输入 → 取第一个元素"""
    assert _classify_highway(["motorway", "secondary"]) == 0
    assert _classify_highway(["residential"]) == 4


def test_empty_list():
    """空 list → unclassified → 4"""
    assert _classify_highway([]) == 4


def test_nonexistent_highway_type():
    """不存在的高速公路类型也走 fallback"""
    assert _classify_highway("magic_road") == 7
    assert _classify_highway("") == 7
