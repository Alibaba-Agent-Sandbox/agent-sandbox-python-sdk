import json

import pytest

from agent_sandbox_sdk._template_sizes import Size, physical_names, profile_sizes, selected_size


def test_profile_env_replaces_builtin_sizes_and_keeps_the_preferred_size(monkeypatch):
    rows = [{"cpu": 4, "memory_size": 12288}, {"memory_size": 4096, "cpu": 2}, {"cpu": 1, "memory_size": 2048}]
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", json.dumps(rows))
    sizes = profile_sizes(1, 2048)
    assert list(sizes) == [(1, 2048), (2, 4096), (4, 12288)]
    assert physical_names("my_reports", sizes) == (
        "abx_my_reports_1_2048_d", "abx_my_reports_2_4096", "abx_my_reports_4_12288",
    )
    assert selected_size(sizes, None) == (1, 2048)
    assert selected_size(sizes, Size(4, 12288)) == (4, 12288)
    with pytest.raises(ValueError, match="no matching"):
        selected_size(sizes, Size(4, 8192))
    assert profile_sizes(4, 8192) == ((4, 8192), (1, 2048), (2, 4096), (4, 12288))


@pytest.mark.parametrize(("row", "error"), [
    ({"cpu": True, "memory_size": 1024}, TypeError), ({"cpu": "0.5", "memory_size": 1024}, TypeError),
    ({"cpu": 1, "memory_size": 1024.0}, TypeError), ({"cpu": 0, "memory_size": -2**31 - 1}, ValueError),
    ({"cpu": 1, "memory_size": 2**31}, ValueError), ({"cpu": 2, "wrong": 3}, ValueError),
])
def test_invalid_size_in_profile_env(monkeypatch, row, error):
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", json.dumps([row]))
    with pytest.raises(error):
        profile_sizes(2, 4096)


def test_physical_name_preserves_full_public_name():
    name = "r" * 29
    assert physical_names(name, [Size(2, 4096)]) == (f"abx_{name}_2_4096_d",)


@pytest.mark.parametrize(("value", "expected"), [
    (None, ((4, 8192), (2, 4096), (8, 16384))),
    ("", ((4, 8192), (2, 4096), (8, 16384))),
    ("[]", ((4, 8192),)),
])
def test_builtin_sizes_and_explicit_empty_list(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("AGENT_SANDBOX_TEMPLATE_PROFILES", raising=False)
    else:
        monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", value)
    assert profile_sizes(4, 8192) == expected


@pytest.mark.parametrize("payload", [
    '[{"cpu": 4.00000000000000001, "memory_size": 8192}]',
    '[{"cpu": 9007199254740993, "memory_size": 8192}]',
    '[{"cpu": 4, "cpu": 8, "memory_size": 8192}]',
    '[{"cpu": NaN, "memory_size": 8192}]',
])
def test_reject_duplicate_keys_and_nonrepresentable_cpu(monkeypatch, payload):
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", payload)
    with pytest.raises(ValueError):
        profile_sizes(2, 4096)


def test_additional_sizes_use_decimal_labels_without_float32_rounding(monkeypatch):
    rows = [{"cpu": cpu, "memory_size": 8192} for cpu in (1e-7, 4.00000001, 16777217, -0.0, 0, 2.0)]
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", json.dumps(rows))
    sizes = profile_sizes(2, 8192)
    assert [s.cpu for s in sizes] == [2, 0, 1e-7, 4.00000001, 16777217]
    assert physical_names("x", sizes) == (
        "abx_x_2_8192_d", "abx_x_0_8192", "abx_x_0p0000001_8192", "abx_x_4p00000001_8192",
        "abx_x_16777217_8192",
    )
