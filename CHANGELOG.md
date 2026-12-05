# Changelog

## 0.6.1

- Fall back to the game's sprites when Dress My Slugcat has no preset for the player in a Slugcat Creator campaign. This addresses an exception logged during room loading.
- Existing campaigns can use the updated Creature Runtime without re-exporting. The 0.6.0 download was withdrawn.
- The DLL compiled against the GOG installation. In-game verification is pending.

## 0.6.0 (withdrawn)

- Grouped the creature catalog by class and subtype. The editor offers 62 creature profiles and nine native slugcat variants.
- Added leaf wings and Wingcat-style flight controls to all supported profiles. Fur remains available for slugcats.
- Kept the custom campaign ID, portrait and start when choosing a slugcat variant.
- Included the standalone Creature Runtime 0.6.0 in the Windows release archive.
- Verified 14 automated tests and the class and subtype selectors. Compiled against Rain World 1.11.8 from GOG. In-game verification is pending.

## Since 0.3.0

- Added 61 controllable creatures using native Safari actions, including lizards and scavengers.
- Added species portraits, berry nutrition, transport of held items, and native shortcut exit placement.
- Added independent fur and leaf-wing controls and an optional separate cosmetic exporter for Wingcat Rising.
- Moved custom graphics out of the PlayerGraphics hook targeted by Dress My Slugcat.
