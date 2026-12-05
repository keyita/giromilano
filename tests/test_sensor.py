"""Pure unit tests for sensor helpers — no HA fixtures."""

import pytest

from custom_components.giromilano.sensor import (
    BULLETIN_BODY_LIMIT,
    consolidate_bulletins,
    html_to_text,
    line_sensor_key,
    parse_wait_minutes,
    stop_summary,
    wait_display,
)


@pytest.mark.parametrize(
    ("wait_message", "expected"),
    [
        ("8 min", 8),
        ("3min", 3),
        ("12 MIN", 12),
        # The vendor's "arriving" answer is a countdown under two minutes.
        ("In arrivo", 0),
        ("in  ARRIVO", 0),
        # The opposite answer: the vehicle just passed, so there is no forecast.
        ("Ricalcolo", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_wait_minutes(wait_message, expected):
    """Numeric messages parse to minutes, "in arrivo" to 0, other prose to None."""
    assert parse_wait_minutes(wait_message) == expected


def test_line_sensor_key_prefers_journey_pattern():
    """Journey pattern id wins when present; line+direction is the fallback."""
    assert line_sensor_key({"journey_pattern_id": "19_1"}) == "19_1"
    assert line_sensor_key({"line_code": "19", "direction": "2"}) == "19_2"


def test_direction_collision_gets_distinct_keys():
    """Two directions of one line do not collide."""
    key_1 = line_sensor_key({"line_code": "19", "direction": "1"})
    key_2 = line_sensor_key({"line_code": "19", "direction": "2"})
    assert key_1 != key_2


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("plain text", "plain text"),
        ("<p>via <b>Varesina</b></p>", "via Varesina"),
        # Tags become spacing, not nothing, so words do not fuse together.
        ("via<b>Varesina</b>", "via Varesina"),
        ("prima<br>dopo", "prima dopo"),
        ("a &amp; b", "a & b"),
        ("caff&egrave;", "caffè"),
        ("it&#39;s", "it's"),
        # An image is markup only; it contributes no visible text.
        ("<img src='x.png' alt='y'>", ""),
        ("  collapsed \n  spaces  ", "collapsed spaces"),
        ("", ""),
        (None, ""),
    ],
)
def test_html_to_text(raw, expected):
    """Bulletin markup flattens to readable single-spaced text."""
    assert html_to_text(raw) == expected


def test_html_to_text_truncates_with_a_marker():
    """Long bodies are cut to the limit, marker included."""
    result = html_to_text("x" * 1000)
    assert len(result) == BULLETIN_BODY_LIMIT
    assert result.endswith("…")


@pytest.mark.parametrize(
    ("minutes", "wait_message", "expected"),
    [
        (8, "8 min", "8 min"),
        # The words say more than the 0 they are mapped to, so they win.
        (0, "In arrivo", "In arrivo"),
        (None, "In arrivo", "In arrivo"),
        (None, "Ricalcolo", "Ricalcolo"),
        (None, None, "—"),
        (None, "", "—"),
    ],
)
def test_wait_display(minutes, wait_message, expected):
    """A countdown wins, then the vendor's words; nothing at all renders a dash."""
    assert wait_display(minutes, wait_message) == expected


def test_stop_summary_orders_numeric_lines_first():
    """Numeric lines sort numerically, alphanumerics like Q78 come last."""
    lines = [
        {"line_code": "57", "wait_message": "In arrivo"},
        {"line_code": "Q78", "wait_message": None},
        {"line_code": "19", "wait_message": "5 min"},
        {"line_code": "3", "wait_message": "2 min"},
    ]
    assert stop_summary(lines) == "3: 2 min · 19: 5 min · 57: In arrivo · Q78: —"


def test_stop_summary_without_lines():
    """An empty payload produces an empty summary, not a stray separator."""
    assert stop_summary([]) == ""


def test_consolidate_bulletins_dedupes_strips_and_tags_lines():
    """One bulletin repeated on every affected line becomes one stripped entry."""
    bulletin = {
        "title": "Deviazione <b>linea 19</b>",
        "body": "<p>Dal 3 settembre</p><p>deviazione in via Varesina.</p>",
        "publication_date": "2026-09-03T00:00:00",
        "expiration_date": "2026-09-20T00:00:00",
    }
    other = dict(bulletin, title="Altra <b>notizia</b>")
    lines = [
        {"line_code": "19", "traffic_bulletins": [bulletin]},
        {"line_code": "57", "traffic_bulletins": [bulletin, other]},
    ]

    consolidated = consolidate_bulletins(lines)

    assert len(consolidated) == 2
    assert consolidated[0]["title"] == "Deviazione linea 19"
    assert consolidated[0]["body"] == "Dal 3 settembre deviazione in via Varesina."
    assert consolidated[0]["line_codes"] == ["19", "57"]
    assert consolidated[0]["publication_date"] == "2026-09-03T00:00:00"
    assert consolidated[1]["line_codes"] == ["57"]


def test_consolidate_bulletins_truncates_long_bodies():
    """A multi-kB body cannot reach the state machine at full length."""
    lines = [{"line_code": "19", "traffic_bulletins": [{"body": "<p>" + "y" * 900}]}]

    body = consolidate_bulletins(lines)[0]["body"]

    assert len(body) == BULLETIN_BODY_LIMIT
    assert "<" not in body


def test_consolidate_bulletins_without_bulletins():
    """Lines without bulletins contribute nothing."""
    assert consolidate_bulletins([{"line_code": "19"}]) == []
