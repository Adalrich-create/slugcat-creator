"""Locate Rain World and check its locally installed Remix dependency."""

import os
import json
from pathlib import Path

SLUGBASE_ID = "slime-cubed.slugbase"
MODS_PATH = Path("RainWorld_Data/StreamingAssets/mods")


def mods_directory(path):
    path = Path(path)
    return path if path.name.lower() == "mods" else path / MODS_PATH


def gog_registry_paths():
    if os.name != "nt":
        return
    import winreg

    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\GOG.com\Games", 0,
                                    winreg.KEY_READ | view) as games:
                    for index in range(winreg.QueryInfoKey(games)[0]):
                        try:
                            with winreg.OpenKey(games, winreg.EnumKey(games, index)) as game:
                                path, _ = winreg.QueryValueEx(game, "path")
                                if isinstance(path, str) and path:
                                    yield Path(path)
                        except OSError:
                            continue
            except OSError:
                continue


def detect_gog():
    candidates = list(gog_registry_paths())
    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        if parent := os.environ.get(variable):
            candidates.append(Path(parent) / "GOG Galaxy/Games/Rain World")
    if drive := os.environ.get("SystemDrive"):
        candidates.append(Path(drive + "/GOG Games/Rain World"))
    return next((root for root in candidates if (root / "RainWorld.exe").is_file()
                 and mods_directory(root).is_dir()), None)


def require_slugbase(mods):
    for manifest in Path(mods).glob("*/modinfo.json"):
        try:
            info = json.loads(manifest.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(info, dict) or info.get("id") != SLUGBASE_ID:
            continue
        version = str(info.get("version", ""))
        if version.startswith("2.") and (
            (manifest.parent / "plugins/SlugBase.dll").is_file()
            or any(manifest.parent.glob("v*/plugins/SlugBase.dll"))
            or any(manifest.parent.glob("newest/plugins/SlugBase.dll"))
        ):
            return
    raise ValueError("SlugBase 2 не найден. Установи совместимую версию в папку mods.")
