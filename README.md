# Slugcat Creator 0.3

A visual editor for data-only Rain World campaigns using SlugBase 2.

## Run

```sh
python -m pip install -r requirements.txt
python main.py
```

## Create and install a campaign

1. Set the Story campaign title, description, body and eye colors. The editor generates a menu illustration from those colors. You can also import a PNG, which is fitted to a 1366 × 768 canvas and embedded in the project when saved.
2. Select a starting region and shelter preset, or enter a room code such as `SU_S01`. The presets cover Outskirts, Sky Islands and Farm Arrays. Custom codes must be rooms available in the inherited Survivor world. Start room changes take effect when starting a new campaign.
3. Set food, diet, abilities and stats. The labels show the exported movement, weight, stealth and lung multipliers. Throwing has three levels, 0 (Monk), 1 (Survivor) and 2 (Hunter). While starving, throwing uses level 0 and the other stats use SlugBase's default starving behavior.
4. Save the project JSON. Close Rain World before installing or updating and click **Установить или обновить в Rain World**. On Windows the folder picker starts at the GOG installation when found via the GOG registry or standard installation folders. You can select the Rain World directory or the `RainWorld_Data/StreamingAssets/mods` directory manually.
5. Install SlugBase 2 for your game version in that `mods` directory. The editor checks the Remix mod ID, the declared 2.x version and the presence of the SlugBase plugin file. Enable both mods in Remix, apply, restart and select the new campaign in Story.

## Update a v0.2 character

Open the original v0.2 project JSON and install again into the same Rain World installation. The editor keeps the mod and character ID, migrates throwing to the equivalent level and adds menu art. Save the project to keep the new settings. Use **Новый персонаж** to give the current settings a separate ID.

## Scope

The campaign inherits Survivor's world state and uses the game's standard in-game character model with your colors. Custom PNGs apply to the Story selection scene. The editor does not check actual room availability, whether Remix has enabled SlugBase, or whether the installed SlugBase DLL matches the game version. Runtime verification in Rain World is pending.

## Tests

```sh
python -m unittest -v
```

[SlugBase 2 features](https://slimecubed.github.io/slugbase/articles/features.html) · [Character and scene format](https://slimecubed.github.io/slugbase/articles/gettingstarted.html) · [SlugBase 2 source](https://github.com/SlimeCubed/SlugBaseRemix)
