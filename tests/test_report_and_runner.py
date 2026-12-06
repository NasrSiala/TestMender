"""Contraste du rapport et analyse Surefire."""

from __future__ import annotations

from pathlib import Path

from testmender.report import THEME_PAIRS
from testmender.runner import _parse_surefire


def _channel(value: int) -> float:
    channel = value / 255
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def _ratio(foreground: str, background: str) -> float:
    def luminance(color: str) -> float:
        red, green, blue = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
        return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)

    light, dark = luminance(foreground), luminance(background)
    high, low = max(light, dark), min(light, dark)
    return (high + 0.05) / (low + 0.05)


def test_report_colors_meet_aa() -> None:
    for foreground, background in THEME_PAIRS:
        assert _ratio(foreground, background) >= 4.5


def test_surefire_parser_reads_assertion(tmp_path: Path) -> None:
    report = tmp_path / "TEST-com.shopcart.CartTest.xml"
    report.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="com.shopcart.CartTest" tests="2" failures="1">
  <testcase classname="com.shopcart.CartTest" name="itemCountSumsQuantities" time="0.01">
    <failure message="expected: &lt;3&gt; but was: &lt;2&gt;" type="AssertionFailedError">trace line
second</failure>
  </testcase>
  <testcase classname="com.shopcart.CartTest" name="clearEmptiesTheCart" time="0.01"/>
</testsuite>
""",
        encoding="utf-8",
    )
    tests, failures = _parse_surefire(tmp_path)
    assert tests == 2
    assert failures[0].test == "com.shopcart.CartTest#itemCountSumsQuantities"
    assert failures[0].kind == "ASSERTION"
    assert "expected:" in failures[0].message
