"""Generate data-only SlugBase 2 mods."""
import json
import re
import uuid
from pathlib import Path

def new_id():
    return "sccreator_" + uuid.uuid4().hex

def export_mod(mods, data):
    mods = Path(mods)
    if not mods.is_dir():
        raise ValueError("Mods directory does not exist")
    ident = data["id"]
    if not re.fullmatch(r"sccreator_[a-f0-9]{32}", ident):
        raise ValueError("Invalid character ID")
    name = data["name"].strip()
    if not name or not 1 <= data["food"] <= data["capacity"] <= 20:
        raise ValueError("Check name and food settings")
    colors = [data[k].lstrip("#") for k in ("body", "eyes")]
    if any(not re.fullmatch(r"[a-fA-F0-9]{6}", c) for c in colors):
        raise ValueError("Invalid color")
    stats = data["stats"]
    features = {"color": colors[0], "custom_colors": [
        {"name":"Body","story":colors[0]}, {"name":"Eyes","story":colors[1]}],
        "food_min":data["food"], "food_max":data["capacity"],
        "world_state":"White", "start_room":data.get("room") or "SU_S01",
        "back_spear":bool(data.get("back_spear")), "the_glow":bool(data.get("glow"))}
    for key, target in {"speed":"walk_speed","climb":"climb_speed","mass":"weight",
                        "stealth":"crouch_stealth","breath":"lung_capacity"}.items():
        value = int(stats[key])
        if not 1 <= value <= 20:
            raise ValueError("Invalid stat")
        features[target] = value / 10
    features["throw_skill"] = min(2, max(0, (int(stats["throw"])-1)//7))
    features["diet"] = {"base":"White", **{
        "omnivore":{"plants":1,"meat":1,"corpses":1},
        "herbivore":{"plants":1,"meat":0,"corpses":0},
        "carnivore":{"plants":0,"meat":1,"corpses":1}}[data["diet"]]}
    folder = mods / ident
    if folder.exists():
        existing = json.loads((folder/"modinfo.json").read_text(encoding="utf-8"))
        if existing.get("id") != ident:
            raise ValueError("Existing unrelated mod")
    (folder/"slugbase").mkdir(parents=True,exist_ok=True)
    def write(path,obj):
        temp=path.with_suffix(".tmp")
        temp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")
        temp.replace(path)
    write(folder/"modinfo.json",{"id":ident,"name":name,"version":"0.2.0",
        "authors":"Slugcat Creator","description":"Custom Slugcat",
        "requirements":["slime-cubed.slugbase"],"requirements_names":["SlugBase"]})
    write(folder/"slugbase"/(ident+".json"),{"id":ident,"name":name,
        "description":"Created with Slugcat Creator","features":features})
    return folder
