"""Pure unit tests for sensor helpers — no HA fixtures."""

import pytest

from custom_components.giromilano.sensor import line_sensor_key, parse_wait_minutes


@pytest.mark.parametrize(
    ("wait_message", "expected"),
    [
        ("8 min", 8),
        ("3min", 3),
        ("12 MIN", 12),
        ("In arrivo", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_wait_minutes(wait_message, expected):
    """Numeric messages parse to minutes; prose returns None."""
    assert parse_wait_minutes(wait_message) is expected


def test_line_sensor_key_prefers_journey_pattern():
    """Journey pattern id wins when present; line+direction is the fallback."""
    assert line_sensor_key({"journey_pattern_id": "19_1"}) == "19_1"
    assert line_sensor_key({"line_code": "19", "direction": "2"}) == "19_2"


def test_direction_collision_gets_distinct_keys():
    """Two directions of one line do not collide."""
    key_1 = line_sensor_key({"line_code": "19", "direction": "1"})
    key_2 = line_sensor_key({"line_code": "19", "direction": "2"})
    assert key_1 != key_2
