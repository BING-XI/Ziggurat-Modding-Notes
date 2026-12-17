# Cut content in Age of Wonders 1

A catalogue of what Triumph Studios built or started and then cut, found by static investigation of
the vanilla game root on 2026-11-27. Nothing was patched, run or written in the game folders. When a
find is restored in Ziggurat, mark it here and link the feature's record.

Picture sheets, in `Modding Resources/Graphic_resources/cut_content/` (not part of the notes repo):

- `structures.png`: the Inn, the mage guilds, the Gate, the Filth Hole and other structure art.
- `units.png`: unit sprites and portraits.
- `valley-of-storms.png`: the unlisted Valley map beside the shipped one.
- `prerelease.png`: demo screens and unused campaign pictures.

## How it was checked

- **Source of truth.** The game root matches all 975 files in GOG's hash list (`goggame-1207658883.hashdb`).
  The root also holds 417 files that mods added (for example `Sfx/zzztbd/*`, `Images/_*.ILB`,
  `Release/*.ahl`, `Dict/*.txt`). They were left out of everything below.
- **Code.**
  - Exported resourcestrings (UI and game names) that no module loads or imports: 90 of 1106, all in
    `AoWEPACK.dpl`.
  - Classes nothing creates or tests.
  - Registered class ids with no resource in `Release.hss` and no instance in a map.
  - Imports of every module checked against what the shipped modules export.
  - Menu handlers whose menus are too short to reach them, and event handlers no form binds.
  - Registry and command-line switches.
- **Data.**
  - Every `Release/*.pfs` and `Release.hss` record against every code path and every decompressed
    vanilla map, including the battle maps.
  - Id gaps in units, spells, abilities and heroes.
- **Text.** Every entry of the eight `Dict/*.mld` dictionaries against the binaries, data and maps.
- **Assets.** Every vanilla ILB, sound, song and battle map by name. Entries inside libraries were
  checked against every numeric reference in the data.
- **Cross-checks.** Each find was checked against the Zig notes, `Inioch/AoWx_Feature_Gap.md`,
  Inioch's share notes and Ziggurat's own `Release/` data. Anything Ziggurat already restored or
  reused is in its own section near the end.

Effort is a rough guess: **S** means data or a few bytes, **M** means new data records plus small
caves, **L** means new code (a class, a dialog or a game rule).

---

## Ranked finds

### 1. Move-on map events: complete code and editor dialogs, no palette entry (effort S–M)

**Restored in Ziggurat on 2026-11-29** by `build_moveon_events_hss.py` (`08-editor.md` §23).

- **What it is.** Three map triggers a mapmaker places on a hex with a radius and a trigger-player
  mask. When an army comes within the radius, the trigger changes the music, shows a message or
  plays a sound.
- **Evidence.**
  - The `MoveOnEvents` unit in `AoWEPACK.dpl`: `TChangeSongMoveOnEvent` (ClassID `0x2054B`),
    `TShowMessageMoveOnEvent` (`0x2054D`) and `TPlaySampleMoveOnEvent` (`0x2055D`).
  - Each class has a resource class (`0x2054C`, `0x2054E`, `0x2055E`), `ReadWrite`, `SetRadius`,
    `Get/SetTriggerPlayer` and a `MovedOnTrigger` handler.
  - `RegisterMoveOnEvents` runs at start-up (called from `AoWEReg+0x1C2`).
  - The editor names "Change Song Event", "Show Message Event" and "Play Sample" are loaded.
  - Both editors, including the shipped vanilla `AoWEd.exe`, carry the property dialogs
    `TChangeSongEditForm`, `ShowMessageEditForm`, `PlaySampleEditForm` and `MoveOnEventForm`.
- **Why nobody has seen them.** `Release.hss` has no resource of any of the three classes, so no
  editor palette offers them. The flag and tutorial message events do have resources (two each), and
  no vanilla map contains a move-on event. Ziggurat's `Release.hss` has none either.
- **Completeness.** Code complete; data missing.
- **Restoring.** Add three resources to Ziggurat's `Release.hss` (`build_map_clouds_hss.py` is the
  precedent for adding resources), then check that the editor places them and opens their dialogs.
  Unproven risk: the trigger code has never run in a shipped game.

### 2. The Inn: finished art for a whole structure and screen, code removed (effort L)

- **What it is.** An overland Inn with its own full-screen interior: a barkeeper, two hooded rogues,
  a merchant, a sign board per drink, the visiting hero's portrait and an Exit button.
- **Art.**
  - `Images/Str_inn.ILB`: map sprite, 6 frames (normal, snow and dark, large and small).
  - `Int/Scenes/Inn.ILB` (32 entries):
    - `InnBg`, the 640×480 interior;
    - `Bar01` barkeeper, `Rogue01`, `Merch01` merchant, `MerchS` counter;
    - six `InnSigns`: one finished "Red Dragon" sign, four boards painted only with the digits 2–5,
      and one blank;
    - frame pieces and the `InnExit` button.
  - `BORDER.ILB` 141–143 `B_Inn`: the side panel, an innkeeper behind his bar.
- **Battle data.** `TCMaps/Innxx000.HSM` is a battle map with roads, trees and the Inn building.
  `comb_res.pfs` record 408 is the Inn building (`zs_inn.ILB`). The battle-map name builder
  (`AoWTCPCK` `0x4245EC`, table `0x4263A8`–`0x426614`) has no Inn entry, so the map never loads.
- **Names.** `AoWEPACK.dpl` holds unused strings at consecutive addresses `0x55707104`–`0x55707124`:
  "Red Dragon", "Slug Slime", "Divine Draft" and "Wraith's delight". "Fury" sits among them and is
  now used only by the Fury spell. That makes five drink names for five signs. "Drink" (`0x55706DEC`)
  sits among the action labels.
- **Code traces.**
  - The stale package `AbilityP.dpl` imports a unit `Inn` from an earlier `AoWEPACK` (see find 15).
  - `Merchant.TMerchant` and `TMerchantResource` survive as an empty `TStructure` stub. They are
    registered (`AoWEReg+0x11F`) under the editor name "Merchant", with no behaviour and no resource.
  - `THeroType` has `htMerchant`.
- **Completeness.** Art complete except four of the six signs. Strings remain; the code is gone.
  What the drinks did is not recorded anywhere.
- **Already in Ziggurat.** The Inn's map sprite is used for farm variants in `Release.hss`, and its
  battle building appears in battles.
- **Restoring.** Needs:
  - a structure class with an army-entered handler;
  - an Inn screen in `AoWz.exe`, built from `Inn.ILB`;
  - drink effects, designed from scratch (five temporary enchantments would fit the names);
  - an hss resource;
  - an `Innxx` entry in the battle-map name table.

  Hiring rogues or buying from the merchant would be new design too.

### 3. Valley of Storms: an unlisted draft of the final campaign map (effort S–M)

- **What it is.** `Scenario/Campaign/Valley01.CSM`, titled "Valley of Storms". Neither campaign file
  names it:
  - `Keepers.CAM` lists Valley Elf, Highman and Undead;
  - `Storm.CAM` lists Valley DarkElf, Highman and Undead.
- **Compared with the shipped Valley maps.**
  - It has the same river and lake skeleton and the same south half.
  - The central island, where the Elven Court stands in the final map, is an empty plain.
  - The north-east is a Frostling snowfield; the north-west is desert and wasteland.
  - Counts are 34 cities and 14 armies against 44 and 36, and there is no item library.
  - The Caverns level holds only five cave mouths.
  - A sign reads "Elven Court lies north across the Vally".
- **Supporting text.** The Lizardman chapter's text in `Campaign.mld` still says "bring these
  Lizardmen to her in the Valley of Storms": the final map's earlier name.
- **Completeness.** A playable-looking map with gaps. Its leaders Perathu, Hunam and Arturius use face
  ids 302, 273 and 211, which `FACERES.PFS` lacks.
- **Restoring.**
  - Open it in the editor, give the three leaders existing faces, set players and victory
    conditions, and save it as a custom scenario.
  - Ziggurat already ships the file (`Scenario/Campaign/Valley01.CSM`), still unlisted.
- **Picture.** `Graphic_resources/cut_content/valley-of-storms.png`.

### 4. Hidden in-game windows reached by one menu line each (effort S)

- **Debug window.**
  - `AoW.exe` `TPopupWindows.SettingsMenuSelect` (`0x42762C`) has six cases. Case 5 (`0x42769C`)
    shows `DWin.DebugWin`.
  - The window is titled 'Debug' and holds a frame-rate label, a message memo and Close.
  - `SettingsMenu` and `TCSettingsMenu` list only five items, so case 5 can never be chosen.
  - The window is still fed every frame (`TMainForm.DisplayUpdateFrame+0x271`) and by
    `TGeneral.ManagerDebugMessage`.
- **Campaign map during play.**
  - `OverViewsMenuSelect` (`0x4277DC`) item 1 opens the campaign chart (`0x41C760`) when a campaign
    is loaded.
  - The `OverViewsMenu` and `TCOVMenu` menus list only one item.
- **Restoring.** Add one string to each pair of menus in `AoWz.exe`'s `TPOPUPWINDOWS` form, using
  `dfm_edit.py`. Check first that Ziggurat's copy of the form still matches vanilla.

### 5. Lizard King and Stormlord: graphics records with no unit (effort S–M)

- **Evidence.**
  - `Unitgfx.pfs` record 64 "Lizard King" (`UNITS/LIZ/LIZCF.ILB`, 72 frames, a tall lizardman with
    blue gems; face is the shared Lizardman race face).
  - Record 223 "Stormlord" (`UNITS/MONSTERS/GHOST.ILB`, 72 frames, a crowned spectre; no face).
  - Unit ids 64 and 223 are holes in `Unitres.pfs`.
  - "Stormlord" is the Cult of Storms rank in both campaigns and in `TEXT.pfs`.
- **Completeness.** Sprites and graphics records complete. No stats, name text or description survive.
- **Status in Ziggurat.** Neither is used.
- **Restoring.** Add a `Unitres` record pointing at gfx 64 or 223, plus a production list, site
  roster or summon. The Stormlord needs a face.

### 6. Cut diplomacy: spell exchange, gifts between allies, answering threats (effort L)

- **Evidence.** `TEXT.pfs` holds fully translated message sets (DE, FR, IT, ES in `Release.mld`) that
  `RetrieveDefaultDiplomaticActionMessage` (`0x5572F960`) never asks for:
  - 169–174 "Accept/Decline Spell Exchange";
  - 175–180 "Accept/Decline Gift from Alliance";
  - 163–168 "Accept/Decline Threat";
  - 115–117 "Specific structure threat message, AI only".
- **Missing code.** `TDiplomaticActionType` has no spell-exchange or gift action.
- **Related unused strings.** 'Suggest split with %s', 'Accept alliance', 'Alliance accepted',
  'Decline', 'Diplomacy', 'Bribe'.
- **Completeness.** Text only.
- **Restoring.** New diplomatic actions in `AoWEPACK.dpl`, plus UI in the Relations window in
  `AoWz.exe`. Ziggurat's `build_ai_diplomacy.py` added tributes, but not these.

### 7. Mage guilds for five early schools of magic (effort L)

- **Art.**
  - `Images/MG_BLK`, `MG_CHA`, `MG_NAT`, `MG_SOR` and `MG_WHT.ILB`: Black, Chaos, Nature, Sorcery
    and White. In order, they show a dark spiked tower, a red flame spire, a green-topped tower, a
    white obelisk and a white cathedral spire.
  - `Str_mage.ILB`: a generic guild.
  - `BORDER.ILB` 117–119 `B_MGuild`: the side panel.
- **Names.** `AbilityP.dpl` imports units `MageGld`, `BlkMGld`, `ChaosGld`, `NatMGld`, `SorceGld`
  and `WhtMGld`. None exists in the shipped `AoWEPACK.dpl`. The five schools are not AoW's six
  spheres, which points to an earlier magic system.
- **Completeness.** Art only. No file names any of these images, in vanilla or in Ziggurat.
- **Restoring.** A new structure. One idea: a guild that sells or speeds research of one sphere's
  spells, with each tower reassigned to a sphere.

### 8. Other cut structures with finished art (effort M per structure)

`AbilityP.dpl` names units that were removed from `AoWEPACK.dpl`: `Gate`, `FilthH`, `DragonP`,
`NepTRock`, `Armagdon`, `Crevasse`, `Harbor`, `Gold`, `Grove`, `Fire`, `Constr`. No vanilla or
Ziggurat file names the art below.

| Structure | Art | Side panel |
|---|---|---|
| Gate | `PRO_GATE.ILB`: stone fangs round an animated blue flame, 33 frames, ruin frames 60–62 | `BORDER` 18–20 `B_gate`; underground 135–137 `BU_Gate` |
| Filth Hole (`FilthH`) | `FHOLE.ILB`: a green-glowing pit with a dead tree, 11 frames × 3 terrains | `BORDER` 51–53 `B_fhole` |
| Dragon Pit (`DragonP`) | `Pro_Drgn.ILB` (internal name `str_drgn`): a rock outcrop with a dragon nest | none |
| Neptune's Rock (`NepTRock`) | none | `BORDER` 30–32 `B_Neptn1`: a mermaid on rocks |
| unnamed | `Str_pod.ILB`: a rock-ringed dark pool, 20 frames plus 12 shadow overlays | none |
| unnamed, perhaps Armageddon | `Str_amgic.ILB`: one pastel dome | none |

The unused string "Armageddon" sits in `AoWEPACK.dpl`'s list of structure names (`0x5570675C`,
between the altars and Builders Guild).

Further unused side panels: `BORDER` 132–134 `BU_Ruin`, 138–140 `BU_MLair` (underground ruin and lair)
and 168–170 (a second air-node panel).

**Restoring.** Most of these can return without new code, as variants of existing structure classes.
- The Dragon Pit and the Filth Hole would work as exploration-site lairs (`TItemExplorationSite`, with
  site defenders).
- The dark pool would work as a healing spring.

Each needs an hss resource, which is data only. The Gate would need behaviour (a teleporter?).

### 9. The Pyramid that became the Ziggurat (effort S)

- **Evidence.**
  - `EPL_PMID.ILB` is a stepped pyramid in sand, snow and dark variants.
  - `Sfx/Places/Pyramid.WAV` lasts 4.78 s.
  - The structure class is still `TPyramidResource` (hss resource 363), but it points at
    `EPL_ZIG.ILB` and `ZIGGURAT.WAV`.
  - An older dungeon entrance, `EPL_DUNG.ILB` (a skull mound), is also unused.
- **Restoring.** A second `TPyramidResource` in `Release.hss` with the pyramid art and sound gives a
  desert variant of the site. Data only.

### 10. Developer switches that work today (effort S)

- **Debug Mode.**
  - Set REG_DWORD `General\Debug Mode` non-zero. Vanilla reads it from `Age of Wonders`; Ziggurat
    reads it from `Age of Wonders Z`.
  - Start-up effects: a separate "Engine Debugger" window opens (Enginep's `TDebugMessageDlg`, with
    Save, Clear and Stay On Top), and the intro is skipped.
  - Map keys:
    - **S** saves to `Save\autosave.asg` (`RunDefaultTest`);
    - **R** prints the random seed;
    - **I** shows allocated memory;
    - **F6** and **F7** toggle fog and exploration, outside network games;
    - **1–9** cycle player N through Human, CPU levels, Independent and Free.
  - Screen effects: city production shows each unit's AI priority, and the info window shows enemy
    city details.
  - **F11** and **F12** load `Scenario\Custom\Crap.hsm` and `demomap.hsm`, developer test maps that
    were never shipped.
  - Ziggurat's `AoWzSetup` leaves this setting out.
- **Developer flag.**
  - `GetDeveloper` (`AoWEPACK` `0x55704644`) is `xor eax,eax; ret`, so it is always false;
    Ziggurat's copy is still vanilla. Inioch's AoWx patches it to return true (`33 C0 40 C3`).
  - Behind it:
    - **A** hands the current player's turn to the AI;
    - **F8** ends a tactical combat at once;
    - the face picker shows faces flagged hidden (`FACERES` tag 7).
- **Cheats.** Ten words (gold, mana, explore, fog, spells, win, freemove, towns, lose, research),
  typed after Ctrl+Shift+C when the game was started with the argument `beatrix`. They are blocked in
  network, e-mail and demo games. This is Inioch's find, confirmed on vanilla.
- **Auto Debug Save.** `General\Auto Debug Save` saves every turn to `DEBUG\<map><day>_p<player>.asg`.
  Ziggurat's `AoWzSetup` already exposes it. The in-game toggle that showed "Debug save
  enabled/disabled" was removed; only its strings remain.

### 11. Heroes and portraits nothing uses (effort S)

- **Missing heroes.** Hero library numbers 6, 10 and 40 are missing from `HEROES.PFS`. They are one
  each from the Human, Azrac and Dark Elf blocks; every other race has four heroes. Nothing else of
  them survives.
- **Unused portraits.**
  - `Faces/UNITS.ILB` 17: a wyvern in flight.
  - `L_Faces.ILB` 21: a blonde elf woman.
  - `L_Faces.ILB` 26: a bald old halfling.
  - `H_Faces.ILB` 362: a spectral face with glowing eyes. Its `FACERES` record is flagged hidden, so
    it shows only in developer mode, and no hero or map uses it.
  - `FACERES` 3, 11–13, 22 and 360 are used by no hero, but players can pick them.
- **Restoring.** Hero records in Ziggurat's library, or new `FACERES` records for the three faces
  that have none.

### 12. Unused campaign pictures (effort S)

- **The pictures.**
  - `Int/Scenes/FSMap.ILB`: a Flowershire map.
  - `UCMap.ILB`: a United Cities map.
  - `Halfl01.ILB`: a Halfling intro portrait.
  - `CBPics1.ILB` 2: Meandor's intro portrait.
  - `CBPics1.ILB` 50: the Drill unit page.
- **The rest of the bundle.** The other `CBPics1` entries duplicate pictures the campaigns use.
  `LSetup.ILB` (a mossy-stone background) is unused too.
- **Restoring.** Name them in `.CAM` scene events, which is data only, if Ziggurat ever touches the
  campaigns.

### 13. Battle maps and combat buildings never placed (effort M)

- **Battle maps the name table cannot produce.**
  - `CiyW1.HSM`: a hand-made walled human city.
  - `FNode000.HSM`: an older Fire Node map without its building.
  - `base_struct.HSM`: a crypt-floor template.
  - `Innxx000.HSM`: see find 2.
- **Combat art no `comb_res.pfs` record uses.**
  - `zc_Evil`: a whole dark-stone townhouse, statue and plaza set; only 3 of 23 entries are used.
  - `zc_Half` 1, 2, 5, 6: cottages and a tower house.
  - `zc_Frost` 9, 10, 13, 14: igloos and an ice spire.
  - `zc_Orc` 8–10: mud huts.
  - `zc_DElf` 5, 6: a dark cathedral.
  - `zc_Gen`: a stockade, crates and a cart.
  - `zs_grove` 2: a dolmen.
  - `zig_obj` 17: a sarcophagus.
  - `zs_firpit`: a fire pit.
  - `zug_grave`: underground graves.
  - `c_Gen1`: huts, a statue, a fountain, a well and a flagpole.
- **Unplaced records.** Crypt, Ziggurat, Monster Lair and Castle Ruin have `comb_res` records that no
  battle map places. Whether the random battle generator places them was not checked.
- **Restoring.** New `comb_res` records and battle maps (data). The Dark Elf, Frostling, Orc and
  Halfling sets would give those races' city battles their own buildings.

### 14. Sounds no record plays (effort S)

| File | Length | Note |
|---|---|---|
| `Sfx/Events/Gems.wav` | 1.16 s | `TGems.ArmyEntered` (`0x557C5166`) plays `GOLD.WAV` instead. `Int/GemPile.ILB`, a 20-frame glittering gem heap, is also unused. |
| `Sfx/Places/WNod.wav` | 4.00 s | Water nodes use `NODE.WAV`. |
| `Sfx/Places/Pyramid.WAV` | 4.78 s | See find 9. |
| `Sfx/Attack/Windloop.WAV` | 8.00 s | |
| `Sfx/Attack/Monster1.WAV` | 1.18 s | |
| `Sfx/Attack/Monster2.WAV` | 0.75 s | |
| `Sfx/Attack/EnchP03.WAV` | 3.99 s | |
| `Sfx/Attack/Magic03.WAV` | 3.51 s | |
| `Sfx/Attack/Magic12.WAV` | 0.98 s | |
| `Sfx/Attack/MagicC02.WAV` | 1.55 s | |
| `Sfx/Hit_Death/BirdScr.WAV` | 0.89 s | |
| `Sfx/Hit_Death/D_ElfM2.WAV` | 0.48 s | |
| `Sfx/Int/Btn2.WAV` | 0.03 s | |
| `Sfx/Int/Btn4.WAV` | 0.20 s | |

The results screen of a demo build plays `Songs\Special\end2.s3m`, a song that never shipped.

### 15. Leftovers of an earlier engine build (no restoration value; explains the names)

- **`AbilityP.dpl`.** It ships at the root and nothing imports it. 116 of its imports are missing
  from the shipped `AoWEPACK.dpl`, including 19 removed units: Inn, Harbor, NepTRock, Gate, Gold,
  Grove, FilthH, Constr, Fire, PasswDlg, MageGld, NatMGld, ChaosGld, SorceGld, WhtMGld, BlkMGld,
  Crevasse, Armagdon and DragonP.
- **Its early ability table** (ids 1–76):
  - kept: Freeze as a ranged cold attack (id 34, beside Lightning and Ice Bolts); Curse and Bless as
    ranged abilities; Phase as a unit ability;
  - lost: Disguise, Petrification, Disintegration Ray, Call Woodland Creatures, Charm Humanoid and
    Charm Animal, Teleport, Explosive, Lava Crossing, Life Immunity, Life Strike, Stealth,
    Dark Seeing.
  - Full list: the table at the end of this file.
- **`AoWInterface.dpl`** is an older build of `aowInt.dpl`. **`Adcpack.dpl`** imports a `GFXE.DD`
  that no longer exists. Nothing imports either.
- **Plug-in folder.** `TAoWEngine.Create` (`0x557981B0`) loads every `*.DPL` under `<root>\PLUGINS\`
  through `Engine.LoadExternalPlugIns`. Nothing uses this working hook. It could matter to Ziggurat
  as a way to load new code without patching a shipped package; that was not tested.

### 16. Names with no code or data left (no restoration path beyond a new design)

- **Ability names.** "Call Lightning", "Freeze", "Phase", "Life Drain", "Curse" and "Black Curse"
  sit in `AoWEPACK.dpl`'s ability-name block (`0x5570988C`–`0x55709AE4`), with translations in
  `ResStr.mld`.
- **Spell names.**
  - "Heat Wave" (`0x55707F0C`) sits among the global-target spells, beside Healing Showers.
  - "Solar Blast" (`0x557078C4`) sits beside Solar Flare.
  - Spell id 109 is a clean hole: no record, no constructor, and tactical class 0.
- **Victory types.** "Kill enemy leaders" and "Destroy all enemies" have no enum value and no code.
  The gold, mana and location victories all work and can be chosen in the editor.
- **Item rarities.** "Unique", "Very Rare" and "Uncommon" are unused; Common, Rare, Frequent and
  Exceptional are used.
- **City states.** Idle, Migrating, Building, Razed and Warmode are unused labels.
- **Other unused strings.** "Training completed", "Commited Suicide", "Farm captured", "Wall Breach",
  "View all TC", "Not implemented (yet)".
- **Random Node.** `RandomNode.TRandomNode`, with the editor name "Random Node", is a
  `TProductionPlace` stub. `RegisterRandomNode` is never called.
- **Particle system.** `aowFXpck.dpl` exports `TfxParticleSystem`, `TfxParticleEffect` and
  `TfxParticle`, and nothing imports them.
- **Item icon.** `I_Body.ILB` entry 34 (red scale armour) has no `ITEMGFX` record; adding one
  (effort S) makes it choosable.
- **Earlier node texts.** Six earlier node descriptions ("Erupts power from …") and an earlier High
  Prayer text (+1 to all four stats) remain only in `Release.mld`.

### 17. Demo, press and licence leftovers (historical interest only)

- **Demo build.**
  - The flag `AoWEngine+0x6E` is always 0 (written at `0x55797D0D`). Behind it:
    - campaigns are locked, and maps without the editor's "Demo Map" flag are refused;
    - leaders get at most two picks per sphere;
    - the combat music is fixed and the CD check is skipped;
    - a demo end panel appears.
  - `Images/Demo.ILB` holds the "Beta Demo" splash and quit screens ("Available November 1999").
- **Press copy.**
  - `TTitleScene.WindowDrawSurfaceEx` (`0x41A030`) draws "CONFIDENTIAL … DO NOT DISTRIBUTE / This
    special demo version … has been internally marked for:" plus a name.
  - It does so when `Release/General.pfs` marks the copy; vanilla's file is five zero bytes.
  - `Int/TitleScr.ILB` is a "confidential demo" title screen.
  - `TRegistrationDlg` survives as a form only.
- **Licence dialog.** `LicenseF.TLicenseForm` reads `LICENSE.TXT` and carries Triumph and Epic
  MegaGames logos; nothing creates it.
- **Logos.** `Int/Scenes/Logo.ILB` holds a "DEVELOPMENT" strip, a 21-frame "Kolbitar" flaming-ring
  logo and the Epic MegaGames logo.
- **Dead handlers.** Handlers survive for removed buttons: Modem and Direct (serial) play in the
  multiplayer window, three toolbar buttons, and double-clicks on four Realm-window lists.

---

## Already restored or reused by Ziggurat or AoWx

| Cut content | Where it went |
|---|---|
| Scroll items (`itScroll`) | Ziggurat scrolls (`11-engine-internals.md`, Scrolls) |
| "Hurl Fire Skull" + `Combat.ILB` 116 | Ziggurat's Hurl Flaming Skull (`0xBF`); AoWx's Hurl Skull |
| Storm type 0, Blast Storm | Ziggurat's Meteor Storm (spell 92) |
| "Call Lightning" | Ziggurat's Thunderstrike fills the role, on vanilla gap id `0x21` right after Call Flames |
| Gas Breath (`0x5A`): complete ability, record 100, carried by no vanilla unit | Ziggurat's Poison Breath on the Leshy, Mercury Dragon and Filth Spreader |
| Underground wasteland, terrain `0xB` `ttReserved` (hex resources 83–96 and 104, `Hu_wl.BMP`, hidden `uWastelandSheet` tab) | Ziggurat's Chasm terrain |
| Silver Dragon (`Unitgfx` 7, `SDRGN.ILB`, face 80) | Ziggurat's Mercury Dragon (unit 230) |
| Werewolf (`UNDWW.ILB`, face 47) | Ziggurat's Werewolf (unit 190) |
| Necromancer (`Unitgfx` 199, `UNDPR.ILB`) | Ziggurat's Necromancer (unit 239) |
| Freezer (`FREZR.ILB`) | Ziggurat's Frost Blower (unit 252) |
| Inn map sprite and battle building | Ziggurat's farm variants and battle buildings (no Inn structure) |
| Editor Developer menu and mapset editor (hidden in vanilla `AoWEd.exe` by three `SetVisible(False)`/`SetTabVisible(False)` calls at file `0x27847`/`0x27854`/`0x27861`) | Ziggurat's editor is built from `AoWDevEd.exe`, which shows them |
| Developer flag | AoWx patches `GetDeveloper`; Ziggurat does not |

## Corrections to the project notes

- **SpellIcn entries.** `SpellIcn.ILB` entries 128, 129 and 155 are not vanilla cut content.
  - The GOG `SpellIcn.ILB` holds 108 icon ids, and all 108 are referenced by `Spells.pfs`.
  - 128, 129 and 155 exist only in `Images/_SpellIcn.ILB`, which GOG does not list. Their source
    names (`Dragon.png`, `SyronIcon.png`, `secret bmp.bmp`) are not Triumph's `.BMP` style.
  - `05-spells-added.md` (around line 357) calls 128 "cut content".
- **ITEMGFX scroll records.** In vanilla `ITEMGFX.PFS`, records 316–319 already carry tag 8 = 5
  (`itScroll`), not 6 as `11-engine-internals.md` (Scrolls) says. They point at `I_Scroll.ILB` 16, 17,
  18 and 18. The booby-trap note on `build_scroll_gfx.py` rests on the "6" premise.
- **Free ability ids.** The vanilla free-id list in `03-abilities-added.md` (around line 190) leaves
  out `0x88` and `0x89`, which have no record, no registration and no ability call in any of the four
  binaries.

## Not checked or uncertain

- Whether the move-on events, Debug window and campaign-map view work in Ziggurat's current build
  (not run, by rule).
- Whether any vanilla map uses the gold or mana victory.
- Whether the random battle generator places the unplaced `comb_res` records.
- What sets the demo flag in a demo build. The Inn-to-Merchant link is an inference from the shared
  art and names.
- Hidden invisible controls (`ConButton`, `StructButton`, `TCUnitBtn`) whose field offsets also occur
  in other classes, so "never shown" is unproven.

## The early ability table in `AbilityP.dpl`

The stale package's own `Register*Abilities` code registers these ids (see find 15). The scripts and
per-library renders of the 2026-11-27 investigation lived in a session scratchpad and are gone; the
methods are described under "How it was checked".

```
  id  name                     class (AbilityP.dpl)
   7  FireImmunity             TImmunityAbility
   8  ColdImmunity             TImmunityAbility
   9  LightningImmunity        TImmunityAbility
  10  PoisonImmunity           TImmunityAbility
  11  DeathImmunity            TImmunityAbility
  12  LifeImmunity             TImmunityAbility
  13  PhysicalImmunity         TImmunityAbility
  74  MagicImmunity            TImmunityAbility
None  Walking                  TMoveAbility
   1  Flying                   TMoveAbility
   2  Swimming                 TMoveAbility
   3  Forestry                 TMoveAbility
   4  CaveCrawling             TMoveAbility
   5  Mountaineering           TMoveAbility
   6  LavaCrossing             TMoveAbility
  22  ShootArrow               TShootAbility
  23  ShootFlamingArrow        TShootAbility
  24  HurlBoulder              TShootAbility
  25  HurlStone                TShootAbility
  26  MagicBolt                TShootAbility
  27  ShootWeb                 TShootAbility
  28  FireBall                 TShootAbility
  29  Seduce                   TShootAbility
  30  FlameThrowing            TShootAbility
  31  CallFlames               TShootAbility
  32  Lightning                TShootAbility
  33  IceBolts                 TShootAbility
  34  Freeze                   TShootAbility
  75  Bless                    TShootAbility
  76  Curse                    TShootAbility
  14  FireStrike               TStrikeAbility
  15  ColdStrike               TStrikeAbility
  16  LightningStrike          TStrikeAbility
  17  PoisonStrike             TStrikeAbility
  18  DeathStrike              TStrikeAbility
  19  LifeStrike               TStrikeAbility
  20  MagicStrike              TStrikeAbility
  21  PhysicalStrike           TStrikeAbility
  35  WallCrushing             TUnitAbility
  36  WallClimbing             TUnitAbility
  37  StealthForest            TUnitAbility
  38  Stealth                  TUnitAbility
  39  DarkSeeing               TUnitAbility
  40  StealthUnderground       TUnitAbility
  41  StealthWater             TUnitAbility
  42  Tunneling                TUnitAbility
  43  Ignition                 TUnitAbility
  44  DispelMagic              TUnitAbility
  45  FirstStrike              TUnitAbility
  46  Disguise                 TUnitAbility
  47  Healing                  TUnitAbility
  48  Command                  TUnitAbility
  49  Regeneration             TUnitAbility
  50  Phase                    TUnitAbility
  51  Fear                     TUnitAbility
  52  CharmHumanoid            TUnitAbility
  53  CharmAnimal              TUnitAbility
  54  Invisibility             TUnitAbility
  55  DisintegrationRay        TUnitAbility
  56  Petrification            TUnitAbility
  57  Teleport                 TUnitAbility
  58  CallWoodlandCreatures    TUnitAbility
  59  Explosive                TUnitAbility
  60  ColdBlast                TUnitAbility
  61  FireBolt                 TUnitAbility
  62  LightningBolt            TUnitAbility
  63  PoisonCloud              TUnitAbility
  64  DeathRay                 TUnitAbility
  65  LikeBeam                 TUnitAbility
  66  FireBreath               TUnitAbility
  67  FrostBreath              TUnitAbility
  70  WhiteBreath              TUnitAbility
  71  ExtraStrike              TUnitAbility
  72  LifeStealing             TUnitAbility
  73  TrailOfDarkness          TUnitAbility
```
