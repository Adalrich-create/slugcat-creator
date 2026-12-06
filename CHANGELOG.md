# Changelog

## 0.7.9

- Corrected the orientation of Wingcat Original wings and moved the attachment toward the back. Playable slugpups use a smaller wingspan.

## 0.7.8

- Split Get Fancy wings into lower, upper and frame layers with independent styles and colors.
- Added Wingcat Original using the three layers from the separately enabled Wingcat Rising mod.

## 0.7.7

- Added a Wings slot in Get Fancy for Creator campaigns with wings enabled, including playable slugpups and creature campaigns.
- Added Leaf, Feather, Bat, Dragonfly and Moth styles with Dress My Slugcat color customization and a live menu preview.

## 0.7.6

- Select the Wingcat start room SI_C02 from the regular room list.

## 0.7.5

- Read start rooms from the installed base game, Downpour and The Watcher, with shelters listed first.
- Added the Wingcat Rising start preset (Sky Islands, SI_C02) and manual game-folder selection.

## 0.7.4

- Scale food from a lizard bite from one to three quarters using the prey's size and meat value.
- Down + Throw drops whatever a playable lizard is holding. Pickup + Throw remains available for special attacks.

## 0.7.3

- Playable lizards can climb beams, lodged spears and solid walls, and jump from the ground or from a grip.
- Added a directional entrance fallback for connected story shortcuts that native lizard movement can miss.

## 0.7.2

- Protect the hidden campaign slugcat from damage, spears and enemy grabs while the controlled creature is present. The controlled creature retains its native damage and armor rules.

## 0.7.1

- Playable slugpups can vocalize with Up + Map using a built-in Rain World sound.

## 0.7.0

- Added Pickup + Throw for native secondary creature actions, including lizard spit, the Blizzard beam and Spitter Spider darts.
- Award a quarter food pip when a controlled lizard successfully bites and grabs live prey, once per prey.
- Added a playable Slugpup subtype for Downpour using the game's pup body and player controls.
- Guarded Wingcat Rising's player update against a missing room after the original update. BeastMaster input exceptions were also present in the local log.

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
