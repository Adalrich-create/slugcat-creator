"""Generate data-only SlugBase 2 mods."""

from contextlib import nullcontext
import json
import re
import uuid
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from rain_world import (
    CREATURE_RUNTIME_ID, DOWNPOUR_ID, SLUGBASE_ID, WATCHER_ID, require_creature_runtime,
    require_slugbase,
)
from species import SLUGCAT_VARIANTS, SPECIES
from starts import StartRoom, read_starts

STAT_FEATURES = {
    "speed": "walk_speed", "climb": "climb_speed", "mass": "weight",
    "stealth": "crouch_stealth", "breath": "lung_capacity",
}
DIETS = {
    "omnivore": dict(plants=1, meat=1, corpses=1),
    "herbivore": dict(plants=1, meat=0, corpses=0),
    "carnivore": dict(plants=0, meat=1, corpses=1),
}
DEFAULT_DESCRIPTION = "Created with Slugcat Creator"
DEFAULT_ROOM = "SU_S01"
VERSION = "0.7.9"


def new_id():
    return "sccreator_" + uuid.uuid4().hex


def migrate_project(data):
    version = data.get("version", 1)
    if version == 2:
        return data
    if version != 1:
        raise ValueError("Неподдерживаемая версия проекта.")
    stats = dict(data["stats"])
    old_throw = int(stats["throw"])
    stats["throw"] = min(2, max(0, (old_throw - 1) // 7))
    return {**data, "version": 2, "stats": stats,
            "description": DEFAULT_DESCRIPTION}


def validate_project(data):
    ident = data["id"]
    if not re.fullmatch(r"sccreator_[a-f0-9]{32}", ident):
        raise ValueError("Некорректный ID персонажа.")
    if not data["name"].strip():
        raise ValueError("Введи название кампании.")
    food, capacity = data["food"], data["capacity"]
    if type(food) is not int or type(capacity) is not int or not 1 <= food <= capacity <= 20:
        raise ValueError("Проверь количество еды и вместимость.")
    if any(not re.fullmatch(r"#?[a-fA-F0-9]{6}", data[key]) for key in ("body", "eyes")):
        raise ValueError("Некорректный цвет.")
    stats = data["stats"]
    for key in (*STAT_FEATURES, "throw"):
        value = stats[key]
        low, high = (0, 2) if key == "throw" else (1, 20)
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"Некорректная характеристика: {key}")
    room = data.get("room", "").strip().upper() or DEFAULT_ROOM
    if not re.fullmatch(r"[A-Z0-9]+_[A-Z0-9_]+", room):
        raise ValueError("Введи код комнаты, например SU_S01.")
    if data["diet"] not in DIETS:
        raise ValueError("Некорректный тип питания.")
    if not isinstance(data.get("description", ""), str):
        raise ValueError("Некорректное описание кампании.")
    if data.get("species", "slugcat") not in SPECIES:
        raise ValueError("Этот вид персонажа пока не поддерживается.")
    if any(type(data.get(key, False)) is not bool for key in ("fluffy", "leaf_wings")):
        raise ValueError("Некорректные настройки внешности.")
    if data.get("slugcat_variant", "White") not in SLUGCAT_VARIANTS:
        raise ValueError("Неизвестный подвид слагкэта.")
    if data.get("species", "slugcat") != "slugcat" and data.get("fluffy"):
        raise ValueError("Шерсть доступна для слагкэта.")
    return room


def write_file(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp_path = Path(temp.name)
        try:
            temp.write(content)
            temp.close()
            temp_path.replace(path)
        finally:
            temp.close()
            temp_path.unlink(missing_ok=True)


def write_json(path, content):
    write_file(path, (json.dumps(content, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def export_mod(mods, data):
    from selection_art import render_png

    mods = Path(mods)
    if not mods.is_dir():
        raise ValueError("Папка mods не найдена.")
    data = migrate_project(data)
    room = validate_project(data)
    require_slugbase(mods)
    species_key = data.get("species", "slugcat")
    species = SPECIES[species_key]
    variant = data.get("slugcat_variant", "White") if species_key == "slugcat" else "White"
    region = room.split("_", 1)[0]
    start = read_starts(mods).get(region, ("", {}))[1].get(room, StartRoom(False))
    wings = data.get("leaf_wings", False)
    needs_watcher = species.watcher or variant == "Watcher"
    needs_downpour = bool(species.native) or variant in {"Gourmand", "Artificer", "Rivulet", "Spear", "Saint", "Slugpup"}
    requirements = [SLUGBASE_ID]
    requirement_names = ["SlugBase"]
    needs_runtime = species.native or data.get("fluffy") or wings or variant != "White"
    if needs_runtime:
        require_creature_runtime(mods, watcher=needs_watcher, downpour=needs_downpour,
                                 appearance=bool(data.get("fluffy") or wings or variant != "White"),
                                 slugpup=variant == "Slugpup")
    if needs_downpour or start.dlc == DOWNPOUR_ID:
        requirements.append(DOWNPOUR_ID)
        requirement_names.append("More Slugcats Expansion")
    if needs_runtime:
        requirements.append(CREATURE_RUNTIME_ID)
        requirement_names.append("Slugcat Creator Creature Runtime")
    if needs_watcher or start.dlc == WATCHER_ID:
        requirements.append(WATCHER_ID)
        requirement_names.append("The Watcher")

    ident = data["id"]
    folder = mods / ident
    manifest = folder / "modinfo.json"
    updating = folder.exists()
    if updating:
        if not manifest.is_file():
            raise ValueError("В папке персонажа отсутствует modinfo.json.")
        existing = json.loads(manifest.read_text(encoding="utf-8-sig"))
        if not isinstance(existing, dict) or existing.get("id") != ident:
            raise ValueError("Папка уже занята другим модом.")

    name = data["name"].strip()
    description = data.get("description", "").strip() or DEFAULT_DESCRIPTION
    description = "<LINE>".join(description.splitlines())
    body, eyes = (data[key].lstrip("#") for key in ("body", "eyes"))
    scene_id = ident + "_select"
    scene_folder = f"slugbase/scenes/{scene_id}"
    art = render_png(data)
    features = {
        "color": body,
        "custom_colors": [{"name": "Body", "story": body}, {"name": "Eyes", "story": eyes}],
        "food_min": data["food"],
        "food_max": data["capacity"],
        "world_state": start.state,
        "start_room": [room],
        "select_menu_scene": scene_id,
        "back_spear": bool(data.get("back_spear")),
        "the_glow": bool(data.get("glow")),
        "throw_skill": [data["stats"]["throw"], 0],
        "diet": {"base": "White", **DIETS[data["diet"]]},
    }
    features.update({feature: [data["stats"][key] / 10]
                     for key, feature in STAT_FEATURES.items()})
    if species_key == "scavenger":
        features["sccreator/play_scavenger"] = True
    elif species.native:
        features["sccreator/species"] = species.native
    for cosmetic in ("fluffy", "leaf_wings"):
        if data.get(cosmetic):
            features[f"sccreator/{cosmetic}"] = True
    if variant != "White":
        features["sccreator/slugcat_variant"] = variant
    scene = {
        "id": scene_id,
        "scene_folder": scene_folder,
        "images": [
            {"name": "portrait", "pos": [0, 0], "depth": -1},
            {"name": "portrait", "pos": [0, 0], "depth": -1, "flatmode": True},
        ],
        "idle_depths": [2.8],
        "mark_pos": [683, 605],
        "glow_pos": [683, 435],
        "slugcat_depth": 2.8,
    }
    staging = nullcontext(folder) if updating else TemporaryDirectory(dir=mods)
    with staging as destination:
        target = Path(destination)
        if not updating:
            target /= ident
        write_file(target / scene_folder / "portrait.png", art)
        write_json(target / "slugbase/scenes" / f"{scene_id}.json", scene)
        write_json(target / "slugbase" / f"{ident}.json", {
            "id": ident, "name": name, "description": description, "features": features,
        })
        write_json(target / "modinfo.json", {
            "id": ident, "name": name, "version": VERSION, "authors": "Slugcat Creator",
            "description": description, "requirements": requirements,
            "requirements_names": requirement_names,
        })
        if not updating:
            target.rename(folder)
    return folder
