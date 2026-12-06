# Slugcat Creator

A visual editor for custom Rain World campaigns using SlugBase 2 and the optional Creature Runtime.

[Download 0.7.9 ZIP](https://github.com/Adalrich-create/slugcat-creator/raw/main/downloads/Slugcat-Creator-0.7.9.zip) · [Инструкция для GOG](docs/INSTALL.ru.md) · [Changelog](CHANGELOG.md)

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

## Slugcat appearance

Select **Класс существа** and **Подвид**. The Slugcat subtypes include Monk and Spearmaster. The runtime applies the selected native player class while the exported campaign keeps its own ID, rooms and Story menu entry. The built-in campaigns keep their own story-specific scripts. For Slugcats, choose colors and **Пушистая шерсть**. **Крылья-листья** are available for each supported creature. The editor and generated Story portrait show the appearance choices. Imported Story PNG artwork takes priority over the generated portrait.

Install `runtime-mod/sccreator.creature-runtime` into Rain World's `mods` directory with the game closed, then export the campaign and enable it, SlugBase and Creature Runtime in Remix. Existing campaigns exported with leaf wings gain flight after updating Creature Runtime. With wings, press **Pickup + Jump** to take off, hold **Up** to climb or slow a fall, and hold **Jump + Down** to hover. Land to recharge stamina. Water stops flight. These controls are based on Wingcat. The separate Wingcat add-on has its own campaign and menu.

## Scope

The campaign inherits Survivor's world state and uses the game's standard in-game character model with your colors. Custom PNGs apply to the Story selection scene. The editor does not check actual room availability, whether Remix has enabled SlugBase, or whether the installed SlugBase DLL matches the game version. Runtime verification in Rain World is pending.

## Tests

```sh
python -m unittest -v
```

## Playable creatures

The **Класс существа** and **Подвид** selectors offer Slugcat and 61 native creatures. The catalog is based on the creature templates and native Safari input and shortcut handling in Rain World 1.11.8. It includes all registered lizard variants from the base game, Downpour and The Watcher, plus compatible Scavengers, bugs, spiders, fish, flyers and other creatures. The Watcher entries require that DLC. The catalog excludes creatures whose available exits are limited to dens or sky nodes and creatures that would need a custom movement controller. Water-dependent species need a suitable route. Native control and shortcut support do not guarantee that each creature can finish each campaign.

The preview and generated Story portrait change with the selected species. Creature portraits use schematic silhouettes and species palettes. Player-selected body and eye colors apply to Slugcats. An imported PNG overrides the generated portrait.

Install the included `runtime-mod/sccreator.creature-runtime` folder in `RainWorld_Data/StreamingAssets/mods`. Replace the previous runtime files while the game is closed. Run `main.py` from the extracted editor folder. Enable Downpour, SlugBase, Creature Runtime and the exported campaign in Remix, apply, and restart. Existing campaigns can use the updated runtime directly. Re-export a campaign with the same project ID to update its generated Story portrait.

Stop moving and hold the regular pickup/eat button with a berry in reach or in the creature's grasp. The runtime forwards bites to the Story player's food meter and uses the campaign's diet. A controlled lizard also gains a quarter pip when its bite successfully grabs live prey, once per prey.

The optional runtime uses Downpour's Safari controls. The underlying Story player handles the HUD, saves and transitions. Creature bodies are recreated with a repeatable seed when a room is ready. Held objects travel through ordinary room shortcuts up to the number of free Story player grasps and return to the creature where its grasp slots allow. NPC den entrances, controller behavior in each species, and shelter saving need live checks.

### Creature Runtime controls and shortcuts

- **Throw** attacks, using the game's own Safari action. Scavenger throws, harpoons and other original throw attacks stay on their native button. Attacks that Safari exposes as pickup or jump use Throw as an additional input. A native release or secondary action can still use **Down + Throw**.
- **Lizards:** **Throw** bites. **Up + Throw** requests the native tongue action on lizards that have it. **Down + Throw** uses the species' original throw action, such as a spit or a beam. The original Jump action remains available.
- **Secondary attacks:** Hold **Pickup** and press **Throw** to spit as a Caramel or Red Lizard, fire a beam as a Blizzard Lizard, or shoot as a Spitter Spider. Aim with the directional controls. This combination also selects other species' secondary Safari actions where supported.
- **Slugpup:** Select the Slugcat family and Slugpup subtype. This requires Downpour and Creature Runtime 0.7.0. The campaign uses the pup's body and physics with the normal player controls.
- **Food:** hold **Pickup/Eat** while standing near food or holding it. Attack remapping uses a separate copy of the input so the food gesture still works.
- Normal tunnels and room exits use the Story player's native transition. On arrival, the runtime passes the exit tile to the creature's native exit routine. Linked NPC passages keep the creature's native transition. Dens, dead ends and NPC entrances without a valid endpoint cancel entry.
- The game handles the exit delay. The runtime has no input-release requirement or extra entrance timer.
- Contact behaviors stay tied to contact, speed and other native conditions. Creatures without a manually triggered Safari attack retain their normal actions. Species and controller combinations still need in-game verification.

Build against a local Windows copy of Rain World with SlugBase 2 installed:

```powershell
./runtime/build.ps1 -GameDirectory 'C:/GOG Games/Rain World' -OutputDirectory "$env:TEMP/slugcat-runtime-build"
```

Use `SU_S01` to test a new start inside an Outskirts shelter. The earlier **Scavenger Developer Test** campaign deliberately starts in the neighboring room `SU_A22`.

## Dependency licenses

- SlugBase 2 is MIT-licensed. It supplies the character and scene format and is installed separately. Retain the copyright and license notice if redistributing its code. [SlugBase 2 license](https://github.com/SlimeCubed/SlugBaseRemix/blob/master/LICENSE.txt)
- The tested Rain World installation ships BepInEx 5.4.17. Its upstream tag uses MIT. Creature Runtime is a BepInEx plugin built against the local game and Harmony assemblies. Keep dependencies external and check their exact version before any redistribution. [BepInEx v5.4.17 license](https://raw.githubusercontent.com/BepInEx/BepInEx/v5.4.17/LICENSE) · [HarmonyX license](https://github.com/BepInEx/HarmonyX/blob/master/LICENSE)
- Dress My Slugcat's public repository does not show a reuse license. Optional interoperability can use a separate user installation and original or appropriately licensed artwork. Obtain the author's permission before incorporating its code, binaries or assets. Creature Runtime uses native game graphics for Scavengers. [Dress My Slugcat repository](https://github.com/MatheusVigaro/DressMySlugcat)

## Leaf Wings for Wingcat

Install the mods separately in `RainWorld_Data/StreamingAssets/mods`: [Dress My Slugcat for Rain World with The Watcher](https://andrew.fm/rainworld/raindb/watcher/Dress_My_Slugcat.zip), [Wingcat Rising](https://andrew.fm/rainworld/raindb/Wingcat_Rising.zip) and SlugBase 2.

Copy the `sccreator.leaf-wings` folder from the skin archive to the same mods directory. To choose another color, run `main.py` from the editor folder and select **Установить отдельный скин Wingcat (DMS)**. Enable **Leaf Wings for Wingcat** and its dependencies in Remix, apply, and restart. In **Get Fancy**, choose Wingcat, assign **Leaf Wings** to all three wing parts, and apply. The three layers each contain leaf artwork, so the DMS gallery can crop the thumbnails to each layer.

The add-on provides original art for all nine Wingcat poses. Wingcat Rising handles animation and flight in its own campaign. The current integration does not grant wings or flight to unrelated creatures and does not change installed dependency files. Wingcat's author and cosmetic creators document visual compatibility issues with DMS, including flickering with some setups. [Wingcat Rising](https://steamcommunity.com/sharedfiles/filedetails/?id=3021911328) · [Wing cosmetic guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3301101875) · [Flickering notes](https://steamcommunity.com/sharedfiles/filedetails/?id=3301093284)

[SlugBase 2 features](https://slimecubed.github.io/slugbase/articles/features.html) · [Character and scene format](https://slimecubed.github.io/slugbase/articles/gettingstarted.html) · [SlugBase 2 source](https://github.com/SlimeCubed/SlugBaseRemix)
