"""Rate bands: a pure function of the booking date's Season and the Slot's hour.

The band is a 3×7 table, not a formula (ADR 0004). It never reads the database;
the band's Price comes from the rates table at the edge that renders the grid.
"""

# Season by month. Summer May–Sep, Shoulder Mar/Apr/Oct, Winter Nov–Feb.
SUMMER = "summer"
SHOULDER = "shoulder"
WINTER = "winter"

SEASON_BY_MONTH = {
    1: WINTER, 2: WINTER,
    3: SHOULDER, 4: SHOULDER,
    5: SUMMER, 6: SUMMER, 7: SUMMER, 8: SUMMER, 9: SUMMER,
    10: SHOULDER,
    11: WINTER, 12: WINTER,
}

BAND_BY_SEASON = {
    SUMMER: {
        8: "low", 10: "low", 12: "discount", 14: "discount",
        16: "mid", 18: "high", 20: "high",
    },
    SHOULDER: {
        8: "low", 10: "mid", 12: "mid", 14: "mid",
        16: "mid", 18: "high", 20: "high",
    },
    WINTER: {
        8: "low", 10: "mid", 12: "high", 14: "high",
        16: "mid", 18: "high", 20: "high",
    },
}

# Order for display and for exhaustive tests.
SEASONS = (SUMMER, SHOULDER, WINTER)
BANDS = ("discount", "low", "mid", "high")


def season_of(day):
    return SEASON_BY_MONTH[day.month]


def band_for(day, start_hour):
    """The Rate band for a date and a Slot start hour."""
    try:
        return BAND_BY_SEASON[season_of(day)][start_hour]
    except KeyError:
        raise ValueError(
            f"no rate band for {day.isoformat()} at start hour {start_hour!r}"
        ) from None
