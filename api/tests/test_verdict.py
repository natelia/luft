import pytest

from app.verdict import THRESHOLDS, sentence, verdict_level


def test_thresholds_match_spec():
    # µg/m³, rolling 24 h PM2.5 mean — verbatim from the design spec.
    assert THRESHOLDS == {"child": 10, "run": 15, "bike": 20, "vent": 20, "walk": 25}


@pytest.mark.parametrize(
    ("pm25_24h", "expected"),
    [
        (11.9, "ok"),  # ratio 0.793 — below 0.8
        (12.0, "caution"),  # ratio 0.8 — caution boundary is >=
        (13.5, "caution"),  # ratio 0.9
        (15.0, "bad"),  # ratio 1.0 — bad boundary is >=
        (15.1, "bad"),
    ],
)
def test_levels_boundary_run(pm25_24h, expected):
    assert verdict_level("run", pm25_24h) == expected


def test_levels_boundary_child():
    assert verdict_level("child", 10.0) == "bad"  # 10/10: boundary is >=


def test_sentence_ok_run():
    assert sentence("run", "ok", None, None) == "Biegaj śmiało."


def test_sentence_caution_with_window():
    assert sentence("run", "caution", (15, 17), None) == (
        "Możesz pobiegać, ale po 15:00 będzie lepiej."
    )


def test_sentence_bad_run():
    assert sentence("run", "bad", None, None) == "Dziś odpuść bieg — powietrze nie sprzyja."


def test_sentence_bad_with_window():
    # Even at a bad level, a clean future window is a forecast worth telling.
    assert sentence("run", "bad", (16, 18), None) == (
        "Dziś jeszcze odpuść bieg — po 16:00 zrobi się lepiej."
    )


def test_sentence_table_complete():
    # Every activity x level must render, with and without a window.
    for activity in THRESHOLDS:
        for level in ("ok", "caution", "bad"):
            assert sentence(activity, level, None, None)
            assert sentence(activity, level, (6, 8), None)
