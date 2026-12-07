"""The Rate band table: 3 Seasons × 7 start hours, plus the month boundaries."""

import datetime

import pytest

from app import bands, park

EXPECTED = {
    "summer": {
        8: "low", 10: "low", 12: "discount", 14: "discount",
        16: "mid", 18: "high", 20: "high",
    },
    "shoulder": {
        8: "low", 10: "mid", 12: "mid", 14: "mid",
        16: "mid", 18: "high", 20: "high",
    },
    "winter": {
        8: "low", 10: "mid", 12: "high", 14: "high",
        16: "mid", 18: "high", 20: "high",
    },
}


def month_day(year, month):
    return datetime.date(year, month, 15)


@pytest.mark.parametrize("season", bands.SEASONS)
@pytest.mark.parametrize("start_hour", park.SLOT_START_HOURS)
def test_every_season_and_start_hour_has_a_band(season, start_hour):
    months = [month for month, name in bands.SEASON_BY_MONTH.items() if name == season]
    assert month_day(2026, months[0])
    for month in months:
        assert bands.band_for(month_day(2026, month), start_hour) == (
            EXPECTED[season][start_hour]
        )


def test_the_table_covers_three_seasons_by_seven_hours():
    assert bands.SEASONS == ("summer", "shoulder", "winter")
    for season in bands.SEASONS:
        assert set(bands.BAND_BY_SEASON[season]) == set(park.SLOT_START_HOURS)


@pytest.mark.parametrize(
    "month, season",
    [
        (1, "winter"), (2, "winter"),
        (3, "shoulder"), (4, "shoulder"),
        (5, "summer"), (6, "summer"), (7, "summer"), (8, "summer"), (9, "summer"),
        (10, "shoulder"),
        (11, "winter"), (12, "winter"),
    ],
)
def test_month_maps_to_season(month, season):
    assert bands.season_of(month_day(2026, month)) == season


def test_summer_shoulder_edge_is_the_end_of_april_and_start_of_may():
    assert bands.season_of(datetime.date(2026, 4, 30)) == "shoulder"
    assert bands.season_of(datetime.date(2026, 5, 1)) == "summer"


def test_shoulder_winter_edge_is_the_end_of_october_and_start_of_november():
    assert bands.season_of(datetime.date(2026, 10, 31)) == "shoulder"
    assert bands.season_of(datetime.date(2026, 11, 1)) == "winter"


def test_winter_summer_edge_is_the_end_of_february_and_start_of_march():
    assert bands.season_of(datetime.date(2026, 2, 28)) == "winter"
    assert bands.season_of(datetime.date(2026, 3, 1)) == "shoulder"


def test_year_boundary_between_december_and_january():
    assert bands.season_of(datetime.date(2026, 12, 31)) == "winter"
    assert bands.season_of(datetime.date(2027, 1, 1)) == "winter"
    assert bands.band_for(datetime.date(2026, 12, 31), 12) == "high"
    assert bands.band_for(datetime.date(2027, 1, 1), 12) == "high"


def test_summer_midday_is_the_cheapest_band():
    for start_hour in (12, 14):
        assert bands.band_for(datetime.date(2026, 7, 1), start_hour) == "discount"


def test_winter_midday_is_the_dearest_band():
    for start_hour in (12, 14):
        assert bands.band_for(datetime.date(2026, 1, 1), start_hour) == "high"


def test_an_illegal_start_hour_is_rejected():
    with pytest.raises(ValueError):
        bands.band_for(datetime.date(2026, 7, 1), 9)
