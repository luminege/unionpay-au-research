import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from tagging import tag_text, is_overseas  # noqa: E402
import sizing  # noqa: E402


# ---------- 分类规则 ----------
def test_login_tag():
    assert "无法使用/注册登录不便" in tag_text("登陆还要发短信？")


def test_overseas_number_tags():
    tags = tag_text("Can't register using a bangladesh number")
    assert "境外用户与场景" in tags and "无法使用/注册登录不便" in tags


def test_pure_emotion_has_no_tag():
    assert tag_text("垃圾") == []


def test_download_is_not_load_failure():
    # 修过的误判："download" 不应被当成「加载失败」
    assert "闪退/卡顿/故障" not in tag_text("Do not download it")


def test_non_string_is_safe():
    assert tag_text(None) == [] and is_overseas(None) is False


def test_transit_tag_removed():
    assert "乘车码" not in tag_text("乘车码加载不出来")


def test_overseas_scene():
    assert is_overseas("在泰国根本用不了")
    assert not is_overseas("国补领不到")


# ---------- 规模测算 ----------
def test_scenarios_are_ordered():
    vals = [sizing.estimate(s)["可电子化支付(亿澳元)"] for s in sizing.SCENARIOS]
    assert vals[0] < vals[1] < vals[2]


def test_base_scenario_arithmetic():
    r = sizing.estimate(sizing.SCENARIOS[1])
    expected_pool = 11.2e9 * (1 - 0.12) + 196_957 * 29_710
    assert r["潜在消费规模(亿澳元)"] == round(expected_pool / 1e8, 1)


def test_invalid_ratio_raises():
    bad = sizing.Scenario("bad", 29_710, 1.5, 0.85, "")
    with pytest.raises(ValueError):
        sizing.estimate(bad)
