import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtGui import QColor, QImage

from exporter import export_mod, migrate_project, new_id
from rain_world import (
    CREATURE_RUNTIME_ID, DOWNPOUR_ID, SLUGBASE_ID, WATCHER_ID, detect_gog, mods_directory,
)
from selection_art import HEIGHT, WIDTH, encode_png, render_png
from species import SPECIES
from wing_skin import DMS_ID, LAYERS, MOD_ID, WINGCAT_ID, install_skin


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.mods = mods_directory(self.root)
        self.mods.mkdir(parents=True)
        self.dependency = self.mods / "slugbase-renamed"
        self.dependency.mkdir()
        (self.dependency / "modinfo.json").write_text(
            json.dumps({"id": SLUGBASE_ID, "version": "2.9.3"}), encoding="utf-8"
        )
        self.dll = self.dependency / "v1.9.15b/plugins/SlugBase.dll"
        self.dll.parent.mkdir(parents=True)
        self.dll.touch()
        self.data = {
            "version": 2, "id": new_id(), "name": "Лунный кот",
            "description": "First line\nSecond line", "body": "#b79be8", "eyes": "#222233",
            "stats": dict(speed=14, climb=7, mass=13, stealth=4, breath=19, throw=2),
            "food": 5, "capacity": 9, "diet": "herbivore", "room": " si_s04 ",
            "back_spear": True, "glow": True,
        }

    def read(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def test_campaign_schema_and_scene(self):
        folder = export_mod(self.mods, self.data)
        manifest = self.read(folder / "modinfo.json")
        self.assertEqual(manifest["version"], "0.7.9")
        self.assertEqual(manifest["requirements"], [SLUGBASE_ID])
        character = self.read(folder / "slugbase" / f"{folder.name}.json")
        self.assertEqual(character["id"], folder.name)
        self.assertEqual(character["name"], "Лунный кот")
        self.assertEqual(character["description"], "First line<LINE>Second line")
        features = character["features"]
        self.assertEqual(features, {
            "color": "b79be8",
            "custom_colors": [{"name": "Body", "story": "b79be8"},
                              {"name": "Eyes", "story": "222233"}],
            "food_min": 5, "food_max": 9, "world_state": "White",
            "start_room": ["SI_S04"], "select_menu_scene": f"{folder.name}_select",
            "back_spear": True, "the_glow": True, "throw_skill": [2, 0],
            "diet": {"base": "White", "plants": 1, "meat": 0, "corpses": 0},
            "walk_speed": [1.4], "climb_speed": [0.7], "weight": [1.3],
            "crouch_stealth": [0.4], "lung_capacity": [1.9],
        })
        scene = self.read(folder / "slugbase/scenes" / f'{features["select_menu_scene"]}.json')
        self.assertEqual(scene["id"], features["select_menu_scene"])
        self.assertEqual({layer.get("flatmode", False) for layer in scene["images"]}, {True, False})
        image = QImage(str(folder / scene["scene_folder"] / "portrait.png"))
        self.assertEqual((image.width(), image.height()), (WIDTH, HEIGHT))
        self.assertEqual(image.pixelColor(680, 340), QColor("#b79be8"))

    def test_imported_png_is_embedded_and_used(self):
        png = QImage(20, 20, QImage.Format.Format_ARGB32)
        png.fill(QColor("red"))
        self.data["artwork"] = base64.b64encode(encode_png(png)).decode("ascii")
        folder = export_mod(self.mods, self.data)
        art = QImage(str(next(folder.rglob("portrait.png"))))
        self.assertEqual(art.pixelColor(WIDTH // 2, HEIGHT // 2), QColor("red"))
        self.assertEqual(art.pixelColor(0, 0).alpha(), 0)

    def test_legacy_update_preserves_identity_and_existing_files(self):
        ident = self.data["id"]
        folder = self.mods / ident
        folder.mkdir()
        (folder / "modinfo.json").write_text(json.dumps({"id": ident, "version": "0.2.0"}))
        extra = folder / "keep.txt"
        extra.touch()
        legacy = {**self.data, "version": 1, "stats": {**self.data["stats"], "throw": 13}}
        self.assertEqual(migrate_project(legacy)["id"], ident)
        self.assertEqual(export_mod(self.mods, legacy), folder)
        self.assertEqual(export_mod(self.mods, self.data), folder)
        self.assertTrue(extra.exists())
        self.assertEqual(len(list((folder / "slugbase/scenes").glob("*.json"))), 1)
        self.assertEqual(migrate_project(legacy)["stats"]["throw"], 1)

    def test_validation_prevents_mutation(self):
        for changes in ({"food": 10}, {"id": "../other"}, {"room": "??"},
                        {"artwork": "broken"}, {"stats": {**self.data["stats"], "throw": 3}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                export_mod(self.mods, {**self.data, **changes})
        self.assertEqual(list(self.mods.iterdir()), [self.dependency])

    def test_missing_dependency_blocks_install(self):
        self.dll.unlink()
        with self.assertRaisesRegex(ValueError, "SlugBase 2"):
            export_mod(self.mods, self.data)
        self.assertFalse((self.mods / self.data["id"]).exists())

    def test_slugcat_cosmetics_are_independent_and_exported(self):
        data = {**self.data, "fluffy": True, "leaf_wings": True}
        with self.assertRaisesRegex(ValueError, "0.6.1"):
            export_mod(self.mods, data)
        runtime = self.mods / CREATURE_RUNTIME_ID
        (runtime / "plugins").mkdir(parents=True)
        (runtime / "plugins/SccCreatureRuntime.dll").touch()
        (runtime / "modinfo.json").write_text(
            json.dumps({"id": CREATURE_RUNTIME_ID, "version": "0.6.1"})
        )
        variants = ((False, False), (True, False), (False, True), (True, True))
        portraits = set()
        for fluffy, wings in variants:
            data.update(fluffy=fluffy, leaf_wings=wings)
            folder = export_mod(self.mods, data)
            character = self.read(folder / "slugbase" / f"{folder.name}.json")
            features = character["features"]
            self.assertEqual(features.get("sccreator/fluffy", False), fluffy)
            self.assertEqual(features.get("sccreator/leaf_wings", False), wings)
            manifest = self.read(folder / "modinfo.json")
            self.assertEqual(CREATURE_RUNTIME_ID in manifest["requirements"], fluffy or wings)
            portraits.add(render_png(data))
        self.assertEqual(len(portraits), len(variants))

    def test_wings_on_creatures_and_native_slugcat_variant(self):
        runtime = self.mods / CREATURE_RUNTIME_ID
        (runtime / "plugins").mkdir(parents=True)
        (runtime / "plugins/SccCreatureRuntime.dll").touch()
        (runtime / "modinfo.json").write_text(
            json.dumps({"id": CREATURE_RUNTIME_ID, "version": "0.6.1"})
        )
        data = {**self.data, "slugcat_variant": "Spear", "leaf_wings": True}
        with self.assertRaisesRegex(ValueError, "Downpour"):
            export_mod(self.mods, data)
        downpour = self.mods / DOWNPOUR_ID
        downpour.mkdir()
        (downpour / "modinfo.json").write_text(json.dumps({"id": DOWNPOUR_ID}))
        folder = export_mod(self.mods, data)
        path = folder / "slugbase" / f"{folder.name}.json"
        self.assertEqual(self.read(path)["features"]["sccreator/slugcat_variant"], "Spear")
        creature = {**data, "species": "blue_lizard"}
        export_mod(self.mods, creature)
        features = self.read(path)["features"]
        self.assertTrue(features["sccreator/leaf_wings"])
        self.assertNotIn("sccreator/slugcat_variant", features)
        self.assertNotEqual(render_png(creature), render_png({**creature, "leaf_wings": False}))
        with self.assertRaisesRegex(ValueError, "Шерсть"):
            export_mod(self.mods, {**creature, "fluffy": True})

        pup = {**data, "slugcat_variant": "Slugpup"}
        with self.assertRaisesRegex(ValueError, r"0\.7\.0"):
            export_mod(self.mods, pup)
        (runtime / "modinfo.json").write_text(
            json.dumps({"id": CREATURE_RUNTIME_ID, "version": "0.7.0"})
        )
        self.assertEqual(export_mod(self.mods, pup), folder)
        self.assertEqual(self.read(path)["features"]["sccreator/slugcat_variant"], "Slugpup")

    def test_start_catalog_uses_installed_rooms_and_world_state(self):
        from starts import WINGCAT_START, read_starts

        base = self.mods.parent / "world/si"
        base.mkdir(parents=True)
        (base / "world_si.txt").write_text(
            "ROOMS\nSI_C02 : SI_S04\nSI_S04 : SI_C02 : SHELTER\nEND ROOMS\n",
            encoding="utf-8",
        )
        watcher = self.mods / WATCHER_ID / "world/wara"
        watcher.mkdir(parents=True)
        (watcher / "world_wara.txt").write_text(
            "ROOMS\nWARA_S23 : WARA_P05 : SHELTER\nEND ROOMS\n", encoding="utf-8",
        )
        catalog = read_starts(self.mods)
        self.assertFalse(catalog["SI"][1][WINGCAT_START].shelter)
        self.assertTrue(catalog["SI"][1]["SI_S04"].shelter)
        folder = export_mod(self.mods, {**self.data, "room": "WARA_S23"})
        features = self.read(folder / "slugbase" / f"{folder.name}.json")["features"]
        self.assertEqual(features["start_room"], ["WARA_S23"])
        self.assertEqual(features["world_state"], "Watcher")
        self.assertIn(WATCHER_ID, self.read(folder / "modinfo.json")["requirements"])

    def test_leaf_wings_install_uses_external_dependencies_and_original_atlas(self):
        for ident, label in ((DMS_ID, "Dress My Slugcat"), (WINGCAT_ID, "Wingcat Rising")):
            with self.assertRaisesRegex(ValueError, label):
                install_skin(self.mods)
            mod = self.mods / ident
            mod.mkdir()
            (mod / "modinfo.json").write_text(json.dumps({"id": ident}))
        folder = install_skin(self.mods)
        self.assertEqual(folder.name, MOD_ID)
        self.assertEqual(self.read(folder / "modinfo.json")["requirements"], [DMS_ID, WINGCAT_ID])
        skin = folder / "dressmyslugcat/sccreator-leaf-wings"
        self.assertEqual(self.read(skin / "metadata.json")["name"], "Leaf Wings")
        atlas = self.read(skin / "leaf-wings.txt")
        image = QImage(str(skin / "leaf-wings.png"))
        self.assertEqual(len(atlas["frames"]), 27)
        for name, info in atlas["frames"].items():
            self.assertTrue(name.startswith(LAYERS))
            frame = info["frame"]
            tile = image.copy(frame["x"], frame["y"], frame["w"], frame["h"])
            self.assertEqual((tile.width(), tile.height()), (80, 80))
            # DMS trims gallery icons by finding the bounds of nontransparent pixels.
            opaque = [(x, y) for x in range(80) for y in range(80)
                      if tile.pixelColor(x, y).alpha()]
            self.assertTrue(opaque, name)
            self.assertTrue(all(0 < x < 79 and 0 < y < 79 for x, y in opaque), name)
            self.assertGreater(max(x for x, _ in opaque), min(x for x, _ in opaque))
            self.assertGreater(max(y for _, y in opaque), min(y for _, y in opaque))
        before = (skin / "leaf-wings.png").read_bytes()
        self.assertEqual(install_skin(self.mods, "#a02841"), folder)
        self.assertNotEqual((skin / "leaf-wings.png").read_bytes(), before)

    def test_scavenger_requires_runtime_and_downpour(self):
        data = {**self.data, "species": "scavenger"}
        with self.assertRaisesRegex(ValueError, "Downpour"):
            export_mod(self.mods, data)
        downpour = self.mods / "moreslugcats"
        downpour.mkdir()
        (downpour / "modinfo.json").write_text(json.dumps({"id": DOWNPOUR_ID}))
        runtime = self.mods / "creature-runtime"
        (runtime / "plugins").mkdir(parents=True)
        (runtime / "modinfo.json").write_text(
            json.dumps({"id": CREATURE_RUNTIME_ID, "version": "0.3.0"})
        )
        with self.assertRaisesRegex(ValueError, "Creature Runtime"):
            export_mod(self.mods, data)
        self.assertFalse((self.mods / data["id"]).exists())
        (runtime / "plugins/SccCreatureRuntime.dll").touch()
        folder = export_mod(self.mods, data)
        manifest = self.read(folder / "modinfo.json")
        character = self.read(folder / "slugbase" / f"{folder.name}.json")
        self.assertEqual(manifest["requirements"], [SLUGBASE_ID, DOWNPOUR_ID, CREATURE_RUNTIME_ID])
        self.assertIs(character["features"]["sccreator/play_scavenger"], True)

    def test_lizard_requires_multi_species_runtime(self):
        downpour = self.mods / "moreslugcats"
        downpour.mkdir()
        (downpour / "modinfo.json").write_text(json.dumps({"id": DOWNPOUR_ID}))
        runtime = self.mods / "creature-runtime"
        (runtime / "plugins").mkdir(parents=True)
        (runtime / "plugins/SccCreatureRuntime.dll").touch()
        manifest_path = runtime / "modinfo.json"
        manifest_path.write_text(json.dumps({"id": CREATURE_RUNTIME_ID, "version": "0.1.2"}))
        with self.assertRaisesRegex(ValueError, "0.3.0"):
            export_mod(self.mods, {**self.data, "species": "pink_lizard"})
        self.assertFalse((self.mods / self.data["id"]).exists())
        manifest_path.write_text(json.dumps({"id": CREATURE_RUNTIME_ID, "version": "0.3.0"}))
        for species in ("pink_lizard", "blue_lizard"):
            with self.subTest(species=species):
                folder = export_mod(self.mods, {**self.data, "species": species})
                character = self.read(folder / "slugbase" / f"{folder.name}.json")
                self.assertEqual(character["features"]["sccreator/species"], SPECIES[species].native)
                self.assertNotIn("sccreator/play_scavenger", character["features"])

    def test_watcher_species_requires_watcher(self):
        data = {**self.data, "species": "rat"}
        downpour = self.mods / "moreslugcats"
        downpour.mkdir()
        (downpour / "modinfo.json").write_text(json.dumps({"id": DOWNPOUR_ID}))
        runtime = self.mods / "creature-runtime"
        (runtime / "plugins").mkdir(parents=True)
        (runtime / "plugins/SccCreatureRuntime.dll").touch()
        (runtime / "modinfo.json").write_text(
            json.dumps({"id": CREATURE_RUNTIME_ID, "version": "0.3.0"})
        )
        with self.assertRaisesRegex(ValueError, "The Watcher"):
            export_mod(self.mods, data)
        watcher = self.mods / "watcher"
        watcher.mkdir()
        (watcher / "modinfo.json").write_text(json.dumps({"id": WATCHER_ID}))
        folder = export_mod(self.mods, data)
        self.assertIn(WATCHER_ID, self.read(folder / "modinfo.json")["requirements"])

    def test_species_portraits_are_distinct_and_use_species_palettes(self):
        for key in ("slugcat", "pink_lizard", "blue_lizard", "scavenger",
                    "snail", "big_spider", "cicada_a"):
            with self.subTest(key=key):
                image = QImage.fromData(render_png({**self.data, "species": key}), "PNG")
                self.assertEqual((image.width(), image.height()), (WIDTH, HEIGHT))
                if key != "slugcat":
                    self.assertNotEqual(image.pixelColor(680, 340), QColor(self.data["body"]))
        for key in ("pink_lizard", "blue_lizard"):
            image = QImage.fromData(render_png({**self.data, "species": key}), "PNG")
            self.assertEqual(image.pixelColor(500, 355), QColor(SPECIES[key].accent))

    def test_refuses_unrelated_mod(self):
        folder = self.mods / self.data["id"]
        folder.mkdir()
        original = '{"id":"someone-else"}'
        (folder / "modinfo.json").write_text(original)
        with self.assertRaises(ValueError):
            export_mod(self.mods, self.data)
        self.assertEqual((folder / "modinfo.json").read_text(), original)

    def test_gog_detection_skips_non_game_registry_entry(self):
        (self.root / "RainWorld.exe").touch()
        with patch("rain_world.gog_registry_paths", return_value=[self.root / "invalid", self.root]):
            self.assertEqual(detect_gog(), self.root)
        self.assertEqual(mods_directory(self.mods), self.mods)


if __name__ == "__main__":
    unittest.main()
