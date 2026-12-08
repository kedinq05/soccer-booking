"""The availability grid for one date.

Assembled from three sources — the seven Slots × all active Fields, the
confirmed Bookings for the date, and the Blocks for the date — and each cell
resolves to exactly one of: available (with Price), taken, blocked, or past.
"""

import datetime

from app import bands, park, tables

AVAILABLE = "available"
TAKEN = "taken"
BLOCKED = "blocked"
PAST = "past"


def build_grid(connection, day, now=None):
    """
    Return the grid for a date as a list of Slot rows.

    Each row is a dict with the Slot's label and start hour, plus one cell per
    active Field. A cell is a dict with field_id, status, price (None unless
    available) and note (the Block's note when blocked). Past wins over the
    other states: a Slot that has begun is never offered, even if a Booking or
    a Block also covers it.
    """
    now = now or datetime.datetime.now()

    fields = tables.active_fields(connection)
    prices = tables.rates_by_band(connection)
    taken = tables.confirmed_slots_on(connection, day)
    blocked = {
        (row["field_id"], row["slot_start_hour"]): row
        for row in tables.blocks_on(connection, day)
    }

    rows = []
    for start_hour in park.SLOT_START_HOURS:
        cells = []
        for field in fields:
            cells.append(
                _cell(
                    field["id"], day, start_hour, now, prices, taken, blocked
                )
            )
        rows.append(
            {
                "start_hour": start_hour,
                "label": park.slot_label(start_hour),
                "cells": cells,
            }
        )

    return {"date": day, "fields": fields, "slots": rows}


def _cell(field_id, day, start_hour, now, prices, taken, blocked):
    key = (field_id, start_hour)

    if park.slot_start(day, start_hour) <= now:
        return {"field_id": field_id, "status": PAST, "price": None}

    if key in blocked:
        return {
            "field_id": field_id,
            "status": BLOCKED,
            "price": None,
            "note": blocked[key]["note"],
            "block_id": blocked[key]["id"],
        }

    if key in taken:
        return {"field_id": field_id, "status": TAKEN, "price": None}

    band = bands.band_for(day, start_hour)
    return {"field_id": field_id, "status": AVAILABLE, "price": prices[band]}
