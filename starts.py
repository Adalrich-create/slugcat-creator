"""Discover campaign start rooms from the installed region definitions."""

import re
from pathlib import Path
from typing import NamedTuple

from rain_world import DOWNPOUR_ID, WATCHER_ID, mods_directory


WINGCAT_START = "SI_C02"
REGION_STATES = {
    "CL": "Saint", "DM": "Spear", "HR": "Saint", "LC": "Artificer",
    "LM": "Spear", "OE": "Gourmand", "RM": "Rivulet", "UG": "Saint",
}
LABELS = {"SU": "Окраины", "SI": "Небесные острова", "LF": "Фермерские угодья"}
ROOM_LINE = re.compile(r"^(?P<room>[A-Z0-9]+_[A-Z0-9_]+)\s*:\s*[^:]+(?::\s*(?P<tags>.*))?$", re.I)
EXCLUSIVE = re.compile(r"^([^:]+)\s*:\s*EXCLUSIVEROOM\s*:\s*([A-Z0-9_]+)$", re.I)
STATES = ("White", "Yellow", "Red", "Gourmand", "Artificer", "Rivulet", "Spear", "Saint", "Watcher", "Inv")


class StartRoom(NamedTuple):
    shelter: bool
    state: str = "White"
    dlc: str = ""


def _read(path):
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _region_rooms(text, code):
    rooms, exclusive = {}, {}
    in_rooms = False
    for raw in text.splitlines():
        line = raw.partition("//")[0].strip()
        if line in {"ROOMS", "END ROOMS"}:
            in_rooms = line == "ROOMS"
        match = EXCLUSIVE.fullmatch(line)
        if match:
            names = {name.casefold() for name in re.findall(r"\w+", match[1])}
            valid = next((state for state in STATES if state.casefold() in names), None)
            if valid:
                exclusive[match[2].upper()] = valid
        match = ROOM_LINE.fullmatch(line) if in_rooms else None
        if match and match["room"].upper().startswith(code + "_"):
            rooms[match["room"].upper()] = "SHELTER" in (match["tags"] or "").upper().split()
    return rooms, exclusive


def read_starts(game_path):
    catalog = {}
    labels = LABELS.copy()
    if game_path:
        mods = mods_directory(game_path)
        assets = mods.parent
        roots = ((assets / "world", ""), (mods / DOWNPOUR_ID / "world", DOWNPOUR_ID),
                 (mods / DOWNPOUR_ID / "modify/world", DOWNPOUR_ID),
                 (mods / WATCHER_ID / "world", WATCHER_ID),
                 (mods / WATCHER_ID / "modify/world", WATCHER_ID))
        for root, dlc in roots:
            for path in sorted(root.glob("*/world_*.txt")):
                code = path.parent.name.upper()
                name = _read(path.parent / "displayname.txt").strip().splitlines()
                if name:
                    labels.setdefault(code, name[0])
                rooms, exclusive = _region_rooms(_read(path), code)
                region = catalog.setdefault(code, {})
                for room, shelter in rooms.items():
                    if room in region and room not in exclusive:
                        if shelter and not region[room].shelter:
                            region[room] = region[room]._replace(shelter=True)
                        continue
                    state = exclusive.get(room, "Watcher" if dlc == WATCHER_ID else REGION_STATES.get(code, "White"))
                    region[room] = StartRoom(shelter, state, dlc)
                for room, state in exclusive.items():
                    if room in region:
                        region[room] = region[room]._replace(state=state, dlc=dlc)

    for room in ("SU_S01", "SI_S04", "LF_H01", WINGCAT_START):
        catalog.setdefault(room.split("_", 1)[0], {}).setdefault(room, StartRoom(room != WINGCAT_START))
    return {code: (labels.get(code, code), rooms) for code, rooms in catalog.items() if rooms}
