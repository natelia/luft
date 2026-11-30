"""Verdict engine: thresholds and Polish sentences.

The heart of luft: turns a 24 h PM2.5 mean into one human sentence per
activity. Data lives elsewhere (models, ingest); opinions live here.
Pure functions only — no HTTP, no database.
"""

from dataclasses import dataclass
from typing import Literal

Level = Literal["ok", "caution", "bad"]

# µg/m³, rolling 24 h PM2.5 mean — verbatim from the design spec (WHO-based).
THRESHOLDS: dict[str, int] = {
    "child": 10,
    "run": 15,
    "bike": 20,
    "vent": 20,
    "walk": 25,
}


def verdict_level(activity: str, pm25_24h: float) -> Level:
    """Level for one activity: ok below 0.8x threshold, caution to 1.0x, bad from 1.0x."""
    ratio = pm25_24h / THRESHOLDS[activity]
    if ratio >= 1.0:
        return "bad"
    if ratio >= 0.8:
        return "caution"
    return "ok"


@dataclass(frozen=True)
class Sentence:
    """Copy for one activity: three levels, plus window/no-window variants."""

    ok: str
    caution: str  # {h} = start hour of the best window (Europe/Warsaw)
    caution_now: str  # used when there is no best window today
    bad: str
    bad_window: str  # forecast variant when a clean window exists later today


# Product voice: Polish, warm, concrete — the app answers, it does not inform.
SENTENCES: dict[str, Sentence] = {
    "run": Sentence(
        ok="Biegaj śmiało.",
        caution="Możesz pobiegać, ale po {h}:00 będzie lepiej.",
        caution_now="Możesz pobiegać — dziś powietrze tak sobie.",
        bad="Dziś odpuść bieg — powietrze nie sprzyja.",
        bad_window="Dziś jeszcze odpuść bieg — po {h}:00 zrobi się lepiej.",
    ),
    "walk": Sentence(
        ok="Na spacer — powietrze sprzyja.",
        caution="Możesz się przejść, ale po {h}:00 będzie lepiej.",
        caution_now="Możesz się przejść — dziś powietrze tak sobie.",
        bad="Spacer dziś odpuść — powietrze nie sprzyja.",
        bad_window="Spacer jeszcze odpuść — po {h}:00 zrobi się lepiej.",
    ),
    "bike": Sentence(
        ok="Jedź rowerem — powietrze sprzyja.",
        caution="Możesz się przejechać, ale po {h}:00 będzie lepiej.",
        caution_now="Możesz się przejechać — dziś powietrze tak sobie.",
        bad="Rower dziś odpuść — powietrze nie sprzyja.",
        bad_window="Rower dziś jeszcze odpuść — po {h}:00 zrobi się lepiej.",
    ),
    "child": Sentence(
        ok="Z dzieckiem możecie wyjść — powietrze jest w porządku.",
        caution="Z dzieckiem lepiej wyjść po {h}:00.",
        caution_now="Z dzieckiem lepiej krótko — dziś powietrze tak sobie.",
        bad="Z dzieckiem lepiej zostań w domu dziś.",
        bad_window="Zostań z dzieckiem w domu — po {h}:00 zrobi się lepiej.",
    ),
    "vent": Sentence(
        ok="Możesz wietrzyć — powietrze jest w porządku.",
        caution="Możesz wietrzyć, ale po {h}:00 będzie lepiej.",
        caution_now="Wietrz krótko — dziś powietrze tak sobie.",
        bad="Z wietrzeniem dziś poczekaj — powietrze nie sprzyja.",
        bad_window="Nie wietrz jeszcze — po {h}:00 zrobi się lepiej.",
    ),
}


def sentence(
    activity: str,
    level: Level,
    best_window: tuple[int, int] | None,
    weather_note: str | None,
) -> str:
    """Render the human sentence for one activity.

    `best_window` hours are Europe/Warsaw (rendering concern, Task 8 finds them).
    `weather_note` (Task 10: wind/rain) is appended as a trailing clause.
    """
    copy = SENTENCES[activity]
    if level == "ok":
        text = copy.ok
    elif level == "caution":
        if best_window is not None:
            text = copy.caution.format(h=best_window[0])
        else:
            text = copy.caution_now
    else:
        if best_window is not None:
            text = copy.bad_window.format(h=best_window[0])
        else:
            text = copy.bad
    if weather_note:
        text = f"{text} {weather_note[0].upper()}{weather_note[1:]}."
    return text
