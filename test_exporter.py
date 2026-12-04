import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtGui import QColor, QImage

from exporter import export_mod, migrate_project, new_id
from rain_world import SLUGBASE_ID, detect_gog, mods_directory
from selection_art import HEIGHT, WIDTH, encode_png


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
        self.assertEqual(manifest["version"], "0.3.0")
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
