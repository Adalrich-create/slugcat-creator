# Slugcat Creator 0.2

Visual Rain World character editor for SlugBase 2.

## Run

```sh
pip install -r requirements.txt
python main.py
```

Install SlugBase 2 compatible with your Rain World version. Close the game, create a character, click Install in Rain World and select the game root or StreamingAssets/mods directory. Enable SlugBase and the generated mod in Remix, restart, and select the character in Story. Save the project JSON to retain its unique ID for later updates. New Character creates a new ID while retaining current settings.

Supported: colors, walk/climb speed, weight, stealth, lung capacity, three throwing skill levels, diet, food, start room, back spear, glow. Jump and swim speed are not exported. Survivor world state. No custom art or C# runtime yet. In-game testing pending.

Documentation: https://slimecubed.github.io/slugbase/articles/features.html
