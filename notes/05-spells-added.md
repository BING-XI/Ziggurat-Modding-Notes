# Spells added from scratch

This file covers the two tactical-combat spells built in the 2026-09-01/03 session that stand as the
project's worked examples for adding spell-like content: **Embrittle** (spell id 109, a genuinely new
tier-3 Earth combat spell, with its own **Embrittled** status ability `0xB2`) and **Grip of Winter**
(spell id `0xA`, formerly *Freeze Water* — not new content, but a ground-up rebuild of an existing
spell using the identical "clone-and-relabel a vanilla class instance" recipe, and the second half of a
cave-space-and-coupling story that runs through both features). Both are `🔨 APPLIED, UNTESTED` —
nobody has played either yet — so both feature sections end in a full in-game checklist that must not
be dropped.

Out of scope, covered elsewhere: the general ability-id budget and the ceiling-ladder mechanism itself
(only the one re-run Embrittle forced is covered here); the raise-terrain / underground-earth side of
the Grip of Winter coupling, which belongs to `09-terrain-movement.md`; and general `.pfs`/`.mld`
container-format documentation beyond the splicing rules both features actually exercise.

## Status table

| feature | status | owning script | binary / file |
|---|---|---|---|
| Regeneration spell (id 79, Water tier 1) + its enchantment (ability `0x53`) | applied 2026-10-22, launch-proved | `build_regen_spell.py`, `build_regen_spell_pfs.py`, `build_regen_spell_icon.py` | `AoWEPACK.dpl`, `Release\Spells.pfs` record 89, `Release\Ability.pfs` record 93, `Images\SpellIcn.ILB` entry 129 |
| Cracks Call (id 99, Death/Earth tier 3) | applied 2026-11-03, launch-proved (game and editor), read live | `build_cracks_call.py`, `build_cracks_call_tc.py`, `build_cracks_call_pfs.py`, `build_cracks_fx.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release\Spells.pfs` record 109, `Images\Effects\CRACKS.ILB`, `SpellIcn.ILB` entry 179 |
| Insult Jormungandr (id 131, Earth/Water tier 3) | applied 2026-11-07, launch-proved (game and editor), read live | `build_insult_jormungandr.py`, `build_insult_jormungandr_pfs.py` | `AoWEPACK.dpl`, `Release\Spells.pfs` record 141, `SpellIcn.ILB` entry 181 |
| Inspiration (id 132, Life/Air tier 1) + its enchantment (ability `0x85`) | applied 2026-11-09, launch-proved (game and editor), read live | `build_inspiration.py`, `build_inspiration_pfs.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release\Spells.pfs` record 142, `Release\Ability.pfs` record 143, `SpellIcn.ILB` entry 182 |
| Thousand Threads (id 133, Death/Earth tier 1) | applied 2026-11-16, launch-proved (game and editor), read live | `build_threads.py`, `build_threads_tc.py`, `build_threads_pfs.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release\Spells.pfs` record 143, `SpellIcn.ILB` entry 183 |
| Acid Storm (id 134, Fire/Water tier 2) | applied 2026-11-16, launch-proved (game and editor), read live | `build_acid_storm.py`, `build_acid_storm_pfs.py`, `build_acid_storm_fx.py` | `AoWEPACK.dpl`, `Release\Spells.pfs` record 144, `Images\Effects\STORMACD.ILB` (new), `SpellIcn.ILB` entry 184 |
| Spontaneous Combustion (id 135, Air/Fire tier 1) | applied 2026-11-16, launch-proved (game and editor), read live | `build_combustion.py`, `build_combustion_tc.py`, `build_combustion_pfs.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release\Spells.pfs` record 145, `SpellIcn.ILB` entry 185 |
| Martyr's Flame (id 136, Life/Fire tier 1) | applied 2026-11-17, launch-proved (game and editor), read live | `build_martyrs_flame.py`, `build_martyrs_flame_pfs.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl` (SpellTypes), `Release\Spells.pfs` record 146, `Release\Ability.pfs` record 145, `SpellIcn.ILB` entry 186 |
| Sand Storm (id 137, Earth/Air tier 1) | applied 2026-11-19, launch-proved (game and editor), read live; its caves run in an x86 emulator against stubbed engine calls | `build_sand_storm.py`, `build_sand_storm_tc.py`, `build_sand_storm_haze.py`, `build_sand_storm_pfs.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release\Spells.pfs` record 147, `SpellIcn.ILB` entry 187 |
| Essence Shift (id 138, Cosmos tier 4), ported from AoWx | applied 2026-11-21, launch-proved in a hidden game copy (casts, save and reload, editor start) | `build_essence_shift.py`, `build_essence_shift_pfs.py`, the dispatch rows in `build_surtrs_chasm.py`, icon in `build_dual_spell_icons.py` | `AoWEPACK.dpl`, `Release\Spells.pfs` record 148, `SpellIcn.ILB` entry 188 |
| Magic Missile (id 139, Cosmos tier 2), ported from AoWx to the owner's spec | applied 2026-11-21; launched to the main menu and read live in a hidden game copy; not tested in game | `build_magic_missile.py`, `build_magic_missile_tc.py`, `build_magic_missile_pfs.py`, `build_magic_missile_fx.py`, `build_magic_missile_sound.py`, icon in `build_dual_spell_icons.py`; tests `magic_missile_emulate.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release\Spells.pfs` record 149, `Images\Effects\MMISSILE.ILB` (new), `Sfx\Zatk\MMLaunch.wav` + `MMHit.wav` (new), `SpellIcn.ILB` entry 189 |
| Sulphur Haze (id 140, Air/Fire tier 2) | applied 2026-11-25; launched to the main menu in a hidden game copy; not tested in game | `build_sulphur_haze.py`, `build_sulphur_haze_tc.py`, `build_sulphur_haze_cloud.py`, `build_sulphur_haze_pfs.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release\Spells.pfs` record 150, `SpellIcn.ILB` entry 190 |
| Steam Veil (id 141, Fire/Water tier 1) | applied 2026-12-02; launched to the main menu in a hidden game copy; not tested in game | `build_steam_veil.py`, `build_steam_veil_tc.py`, `build_steam_veil_pfs.py`, hooks in `build_sulphur_haze_tc.py`, `build_sulphur_haze_cloud.py`, `build_sand_storm_tc.py`, `build_tactical_los.py`, `build_spell_unit_target.py` | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release\Spells.pfs` record 151, `SpellIcn.ILB` entry 191 |
| Reborn Dragon spell (id 98, Cosmos tier 4) + 26 Reborn chassis clones | applied 2026-11-03, launch-proved, read live | `build_reborn_dragon.py`, `build_reborn_dragon_pfs.py`, `build_reborn_chassis.py` | `AoWEPACK.dpl`, `Release\Spells.pfs` record 108, `Release\HERORES.PFS` records 57–82 |
| Embrittle spell (id 109) + Embrittled status (ability `0xB2`) — mechanics | 🔨 APPLIED, UNTESTED (2026-09-01) | `build_embrittle.py` | `AoWEPACK.dpl` (7 hooks + 1 cave), `AoWTCPCK.dpl` (1 byte) |
| Embrittle spellbook icon (cracked-bone stamp, reuses dead entry 128) | 🔨 APPLIED, UNTESTED (2026-09-01; v3 art and the half-res twin 2026-10-27) | `build_embrittle_icon.py` | `Images/SpellIcn.ILB`, `Images/_SpellIcn.ILB` |
| Embrittle `Spells.pfs` record 119 + `Ability.pfs` record 188 | 🔨 APPLIED, UNTESTED (2026-09-01) | `build_embrittle_pfs.py` | `Release/Spells.pfs`, `Release/Ability.pfs` |
| Ability-id ceiling ladders extended `0xB2`→`0xB3` (forced by Embrittled's new id) | 🔨 APPLIED, UNTESTED (2026-09-01) | `build_abilityid_ceilings.py`, `build_tcablist_ceiling.py` | `AoWTCPCK.dpl`, `AoWz.exe` |
| Grip of Winter binary rework (cooling ladder, land targeting, temporary-terrain marker) | 🔨 APPLIED, UNTESTED (2026-09-01) | `build_gripofwinter.py` | `AoWEPACK.dpl` |
| Grip of Winter rename ("Freeze Water" → "Grip of Winter") | 🔨 APPLIED, UNTESTED (2026-09-01)\* | `build_resstr_names.py` | `Dict/ResStr.mld` + `.txt` |
| Grip of Winter spellbook description | 🔨 APPLIED, UNTESTED (2026-09-01)\* | `build_pfs_typos.py` | `Release/Spells.pfs` record 20 tag 10 |
| Grip of Winter manual prose (shipyard-income section) | 🔨 APPLIED, UNTESTED (2026-09-01) | `build_ziggurat_manual.py:2720` | generated Ziggurat Manual |

`Release/Spells.pfs` was saved whole by the editor on 2026-11-18 (unit edits that shipped in v2026.11.20). Every record's image-sequence timing values (f20) and record 146's upkeep-0 tag are as the editor wrote them, so `build_martyrs_flame_pfs.py` and `build_combustion_pfs.py` read "PRESENT, differs"; the next editor save (2026-11-20) did the same to record 147's aura slot (f20 0 -> 6; Sand Storm never draws that slot), so `build_sand_storm_pfs.py` reads it too; upkeep is 0 either way (the registration sets it) and the timing values are display only.

\* `build_resstr_names.py` and `build_pfs_typos.py` are shared, multi-feature batch scripts — dozens of
other renames/descriptions live in the same row lists. Their `--undo` reverts *every* row they currently
own, surgically and in reverse order, not only Grip of Winter's row. See "The data half" under Grip of
Winter.

All eight rows were re-verified live against the install on 2026-09-03 while writing this file (dry-run
of all three Embrittle scripts: `AoWEPACK state: APPLIED`, cave zone 357/768 B, `.reloc` coverage clean,
both `.pfs` records present and matching; dry-run of `build_gripofwinter.py`: `state: MIXED` — six caves
`PATCHED`, `C_SHOW` reads `*** FOREIGN ***`, which is the coupling described below, not a defect).

## The recipe: clone the instance, not the class

Both features avoid the expensive path for adding spell-like content — a brand-new `TObject` descendant
needs a unique save/network `ClassID` through `RegisterEClasses`, because a combat action or an ability
is a serialised object. Neither script does that. The recipe, in the order you actually apply it:

1. **Find a vanilla class that already does the mechanic you want.** Check whether what makes it "that
   specific spell" is structural (a genuinely different code path) or just a handful of hard-coded
   constants. `TSlow` qualifies for Embrittle: every method is generic except three sites that assume
   ability id `0x84`. `TFreezeWater` qualifies even more directly for Grip of Winter — not cloned at
   all; six of its methods simply gain a few extra bytes of behaviour.
2. **⭐ Clone the INSTANCE, not the class.** Call the vanilla constructor, then overwrite the id, the
   name and the tunables on the resulting object. Embrittle *is* a `CombatSpells.TSlow` instance with a
   different `[+0x10]` id — no VMT clone, no new class, no `RegisterEClasses` call, and
   serialisation/network identity/replay are untouched because the class itself never changed.
3. **The hard-coded constant almost always has its replacement already sitting in a register** at every
   site that reads it. `TSlow.CreateCA`/`TSlowCA.Execute` already hold the spell id, or the combat
   action's own `[+0x18]` field, exactly where they compare against `0x84` — so the "new archetype"
   collapses into three or four small caves that recompute the comparison against the object's *own* id.
4. **If the clone needs a bit of state the vanilla class doesn't expose**, check what the class's
   declared instance size covers versus what its methods actually reference — Delphi alignment padding
   is frequently free storage, with no resize and no save-format change. See "A class's spare alignment
   padding is free instance storage" under Grip of Winter.
5. **A spell that can be aimed has at least two gates**, not one: whether a cast at a given target is
   *valid*, and what the cursor is willing to *highlight*. See "Two gates" under Grip of Winter.
6. **Registering the new id must chain onto the LAST still-direct call in the registration loop**, never
   an address another feature already repointed — re-measure at build time, don't trust a comment (see
   "Registration sites" under Embrittle).
7. **Anything a cave does at package/DLL init — before any exception handler exists — must be proved by
   launching the executable, not by static verification.** The headline lesson of this file; see the
   callout under Embrittle.
8. **The spell/ability's tunables live in a `.pfs` record keyed off the id**, not in the cave. Clone an
   existing record of the same class/tactical-type and re-key it; see "The `.pfs` / `.ail`
   record-splicing rules" near the end of this file.
9. **The auto-combat overrides take different EDX objects.** `+0x90 fcPrefetchCombatCommands` gets a
   `TFastCombatCommandList` (`TFastCombatCommandList.Create @0x5574390C`: `+4` caster, `+8` own side,
   `+0xC` enemy side, `+0x10` TFastCombat). `+0x94 fcExecuteCombatCommand` and `+0x98
   fcGetDamageValueEx` get the acting combat object, whose `+8` is the TFastCombat; `+0x98`'s out
   record is `[esp+4]`, the wall situation `[esp+8]`. Reading the list's `+8` as the TFastCombat
   crashed every auto-resolved battle with Taint the Flame in the hero's book (fixed 2026-10-28).

Both features below instantiate this recipe end to end; read them for the byte-level version.

## Embrittle — new tactical spell (id 109) + Embrittled status (ability `0xB2`)

**🔨 APPLIED, UNTESTED (2026-09-01).** Mechanics, icon and `.pfs` records are all written; the game
launches cleanly with all of it installed (see "Checks already done"). Nothing beyond that is confirmed.

Backups `.pre-embrittle` exist for both binaries. **Revert with `--undo`, never by copying them** — the
`AoWTCPCK.dpl.pre-embrittle` snapshot predates the ability-id ceiling bump this feature also forced, so
restoring it would silently undo that too.

```
python build_scripts/build_embrittle.py            # dry run + verify + disassembly
python build_scripts/build_embrittle.py --apply     # write it
python build_scripts/build_embrittle.py --undo      # restore all 7 hooks, zero the cave
python build_scripts/build_embrittle_icon.py --apply    Images/(_)SpellIcn.ILB ) run icon
python build_scripts/build_embrittle_pfs.py  --apply    Release/Spells.pfs    ) BEFORE pfs
```

⚠ Apply order matters (icon before pfs — the record's icon field points at the ILB entry the icon
script rewrites). **`--undo` order does not**: each of the three scripts targets an independent
file/byte-range and none of them byte-compares another's output, unlike the Grip of Winter coupling
below — run any of the three `--undo`s in any order, or just the one you need.

### What it does

Cast in tactical combat at a single enemy unit, opposed by the target's Resistance exactly like Slow. On
a hit the target gains the **Embrittled** passive for the rest of that combat; while it holds, every
incoming damage roll whose damage-type mask includes the physical bit does **×1.5, rounded up**, as the
Weakness abilities do (owner, 2026-10-27; it was ×2):

| target has | result |
|---|---|
| Embrittled only | `(3·dmg + 1) >> 1` |
| Embrittled **+ Physical Protection** (the halve fires) | doubled, then `(2·dmg + 1) >> 1` = **dmg**, exact cancellation |
| Physical Protection only | `(dmg + 1) >> 1` (vanilla, unchanged) |
| Physical **Immunity** | 0, as vanilla — and the cast fizzles rather than applying (below) |

The cave reads the protection mask itself to choose: doubling when the halve will fire (every type in
the hit protected), ×1.5 otherwise. Spectral Wings (`0x97`) answers the Embrittled query, so winged
units take the same in battle. ⚠ Forward hazard — the same ×1.5 lives in other caves, so a re-tune
here needs them too: `build_razorplate.py`'s AI estimate (`dv_body`'s E[cut] of 48; the cut itself
goes through this routine since 2026-10-29, after its copy trailed at ×2 for a day), and `build_airwater_ench.py`'s
`cave_pw` is Spectral Wings' own world-map ×1.5 (in battle it borrows this cave through the
Embrittled query). `build_weakness.py`'s seven Weaknesses use the same factor in both engines.

Design decisions were the user's (2026-09-01): Earth sphere, tier 3 research, a physical weakness on any
hit carrying a physical component, cancels exactly against Physical Protection, refused (fizzles) on Physical Immunity
targets, resisted the same way as Slow. `SPELL_POWER` (`[spell+0x34]`) is the one-line tuning
knob if it lands too often or too rarely, on the live doubled scale. It is **15** (owner, 2026-11-21,
the same as Lethargy's); it was 9, meant as Slow's value, but `build_statdouble.py` had already made
Slow's 18. Raised in place as zone v6 (`PRIOR_ZONES` keeps v5's 9), launch-proved in a hidden copy.
The manual card shows `15/0`, range `1/12`. Every hook re-derives Slow's own ability id `0x84` for any spell id that is not
Embrittle's. (Slow is now Lethargy, `build_lethargy.py`, `04-spells-modded.md`; that script also gives
both spells an AI value through `TSlow`'s VMT slots `+0x98` (auto-resolve) and `+0x84` (manual combat),
so the zero-value `TSlow.GetCombatDamageValueEx` below is no longer on either path.)

### The effect site — one function, every combat system

```
AoWE.TCombatObject.ExecuteDamageRole    @0x557269F0   VMT +0x110   mask at [ebp+0x08]
AoWE.TCombatObject.ExecuteDamageRoleEx  @0x55726A6C   VMT +0x114   mask at [ebp+0x0C]
```

These are the **only** damage roll in the game; `Ex` differs solely in picking Resistance (VMT `+0x74`)
over Defence (`+0x70`). Neither is overridden anywhere — `TCombatObject` and `TCombatUnit` both carry
`0x557269F0` at `+0x110` (`12-re-toolchain.md`), and `AoWTCPCK`'s `TTacticalCombatUnit` reaches them
through an import thunk — so **one patch covers manual tactical combat, auto-resolve and the strategic
map alike**. Hooking the shared implementation instead of a VMT slot is the same reasoning
`build_reformingflesh.py` uses for the round-tick dispatch.

Vanilla tail, with the hooked 10 bytes marked (`mov eax,ebx` / `mov edx,[eax]` / `call [edx+0x80]`):

```
55726A38  mov  edi, eax                ; EDI = the rolled damage
55726A3A  mov  eax, ebx                 } HOOKED at 0x55726A3A (Role) / 0x55726ACF (RoleEx)
55726A3C  mov  edx, [eax]               }
55726A3E  call [edx+0x80]              ; TCombatObject.GetProtectionTypes -> AX
55726A44  not  eax
55726A46  and  ax, si                  ; ESI = ~immunity & damage-type mask (already live)
55726A49  mov  dx, [0x55726A68]        ; a zero word constant
55726A50  cmp  dx, ax
55726A53  jne  0x55726A5D              ; not every bit covered -> no halve
55726A55  inc edi / sar edi,1 / ...    ; (dmg+1)>>1 = Physical Protection's halve
```

Both hook sites replace the same 10 bytes (`8b c3 8b 10 ff 92 80 00 00 00`) with `mov ax,[ebp+disp]`
(4 B) + `call cave_dmg` (5 B) + `nop`, `disp` = `0x08` for `ExecuteDamageRole` and `0x0C` for
`ExecuteDamageRoleEx` — the only per-site difference; the cave itself (53 B, live-disassembled and
verified 2026-09-03) is shared.

⚠ **The doubling goes BEFORE the halve, and that ordering is the feature.** `cave_dmg` doubles EDI and
then tail-jumps into the vanilla `GetProtectionTypes` call, so the halve — if it fires — sees the
already-doubled figure and cancels it exactly. Doubling *after* would give `((dmg+1)>>1)×2`: 5 damage
would come back as 6, not 5. Do not "simplify" the add below the call.

⚠ The halve is an **all-bits** test (`(~prot & ~imm & mask) == 0`, every damage type in the mask must be
covered); the doubling is an **any-bit** test (`mask & 0x80`), by design. A fire+physical strike on a
unit with Physical Protection alone is therefore doubled and *not* halved — correct, because that
protection genuinely does not apply to that hit in vanilla either.

⚠ `TCombatWall` is also a `TCombatObject`. It answers the ability query through
`TCombatObject.GetAbilityEnabled @0x557268D4` (`xor eax,eax; ret`), so walls can never be embrittled and
need no type test — the same free type-gate `build_reformingflesh.py` relies on.

**The damage-type bit order**, fixed by `TAbilityOwner.GetAbProtectionTypesAll @0x5574F97C` and
`GetAbImmunityTypesAll @0x5574FADC` (the two functions that build these masks):

| bit | type | | bit | type |
|---|---|---|---|---|
| `0x01` | Fire | | `0x10` | Poison |
| `0x02` | Cold | | `0x20` | Death |
| `0x04` | Lightning | | `0x40` | Holy |
| `0x08` | Magic | | `0x80` | **Physical** |

Physical Protection = ability `0x4D` or `0xA6` → bit `0x80`; Physical Immunity = ability `0x0D` → bit
`0x80`.

**The damage clamp is 126, not 49.** `TCombatObject.ExecuteDamage @0x55726C58` asserts `damage < 0x7F`
("Invalid Damage Value"). Vanilla was `0x31` (49); Ziggurat already raised it to `0x7F` as part of the
general DAM/HP doubling pass — easy to get backwards if this function is read from a Ghidra decompile,
whose image is pristine vanilla. `cave_dmg` clamps at 126 so a doubling can never turn a big hit into an
assert dialog; reachable only in absurd cases, it is insurance, not a live constraint.

### The spell — no new class, no new save/network ClassID

`TSlow` hard-codes ability id `0x84` in exactly three places, every one of which already has the spell
id or the combat action's own id field in a register:

| site | vanilla | hooked as | discriminator |
|---|---|---|---|
| `TSlow.CreateCA @0x557F89B3` | `mov edx, 0x84` | left alone — the next site's cave recomputes EDX | — |
| `TSlow.CreateCA @0x557F89BC` | `call [ecx+0xA8]` (6 B) | `call cave_createca` + `nop` | `[esi+0x10]` = spell id |
| `TSlowCA.Execute @0x557F884F` | `mov edx, 0x84` (5 B) | `call cave_absel` | `[ebx+0x18]` = spell id |
| `TSlowCA.Execute @0x557F8863` | `mov edx, 0x84` (5 B) | `call cave_absel` | `[ebx+0x18]` = spell id |

`[CA+0x18]` is stamped by `TSlow.CreateCA @0x557F89A1`, copying `[spell+0x10]`. Serialisation, network
identity and replay are untouched: **every Embrittle combat action is a bit-for-bit ordinary `TSlowCA`**
— simply built from a spell object whose id is 109 instead of `0x84`'s own spell, 110.

Registration hooks chain onto the **last still-direct call** in each loop, re-measured rather than
trusted from a comment:

| what | registers as | hook site | vanilla instruction |
|---|---|---|---|
| ability `0xB2` | `PassiveAb.TAbilityControl.RegisterAbility @0x55750238` | `0x557BCE65` | `call RegisterAbility` (5 B) |
| spell 109 | `AoWE.TSpellControl.RegisterSpell @0x55779B40` | `0x557FA83F` | `call RegisterSpell` (5 B) |

Fields poked on the cloned `TSlow` instance after calling its vanilla constructor (everything else is
inherited): `[+0x10]` id `109`, `[+0x14]` mana `14`, `[+0x18]` research cost `80`, `[+0x20]` sphere `3`
(`msEarth`), `[+0x21]` tier `3`, `[+0x34]` power `9`. `TMagicSphere`: `0` Cosmos, `1` Life, `2` Death,
`3` Earth, `4` Air, `5` Fire, `6` Water. Mana and research were calibrated against **Tremors**, the other
Earth tier-3 combat spell (also mana 14, research 80). **No safe spell id is free since 2026-11-03**
(Cracks Call took 99, the last of 79–99), and `0xB2` was
the first free ability id at the time (`0xB1` Reforming Flesh was the prior top).

#### Registration sites — chain, never re-use

Measured live 2026-09-01 inside `PassiveAb.RegisterPassiveAbilities @0x557BC1CC` (length `0xE00`): 83 of
87 calls were still direct; the four already repointed were `0x557BCE9A` (→ reformingflesh's cave),
`0x557BCECF` (→ shield's), `0x557BCF04` (→ caster_cost's), `0x557BCF39` (→ drillmaster's). `0x557BCE65`
was the last still-direct one and is what this feature took. The equivalent scan of
`CombatSpells.RegisterCombatSpells @0x557FA50C` found `0x557FA83F` still vanilla.

⚠ **Taking a site another feature already repointed is the documented silent-unlink failure** — the
earlier feature's cave simply stops being called, and nothing reports it (the Magebane/Shield chain
trap). The script's `assert_sites()` re-measures both loops at build time rather than trusting the table
above; keep that pattern when a third ability/spell is added. At both sites EBX holds the control object
for the whole enclosing function, and the instruction immediately before the call is `mov eax,ebx` —
which is what each cave's own `mov eax,ebx` relies on.

### The ability — instantiate `TSlowEnchantmentAbility`, do not build a class

`PassiveAb.TSlowEnchantmentAbility` (classref ptr `0x557B96B8`, `Create @0x557B9E78`) overrides only
`Create`, `CreateEnchantment` and `CombatDone`, and every one is driven by the ability's **own id
field**, not a constant:

```
CombatDone @0x557B9F24   owner := combatUnit.GetAbilityOwner()   ; VMT +0xB8
                         owner.RemoveAbility([self+0x0C])        ; VMT +0x98
```

so a second instance with `[self+0x0C] = 0xB2` removes `0xB2` at the end of combat entirely on its own —
no VMT clone, no new class, no `RegisterEClasses`. The cave calls the vanilla constructor, overwrites the
id and the name literal, and registers it.

⚠⚠ **NOT `CreateEnhancementAbility` — the trap that makes the "just clone Path of Sand" instinct wrong
here; don't retry it as-is.** A plain `TEnhancementAbility` has the wrong `AbilityDataClass`:
`TSlowCA.Execute @0x557F8863` does `GetAbilityData(unit, id)` and then calls `+0x54`/`+0x58` on
`[data+0x10]`, which only *exists* because `TUnitEnchantmentAbility`'s data class carries a
`TUnitEnchantment` there. Registering `0xB2` as a plain enhancement would fault, or silently no-op, the
moment `TSlowCA.Execute` ran.

The constructor leaves `[self+0x20]` (the `TAbilitySelectionType` mask) at 0, so Embrittled is never
offered in the editor, on items, or at hero level-up — exactly like Slow's `0x84`. That is also why no
`FExpandCost` store is emitted here (unlike `build_reformingflesh.py`): an ability nobody can select
cannot be bought.

### Physical Immunity — a fizzle, not a UI gate

**Manual tactical combat has no damage-based target gate at all.** Proof: `TSlow.GetCombatDamageValueEx
@0x557F8948` returns an all-zero struct and Slow is still freely castable; `TSpell.tcGetDamageValueEx`
(`+0x88`) just forwards to it and nothing consults the result for validity. Only **fast** combat (auto
resolve) gates on a value — `TCombatSpell.fcPrefetchCombatCommands @0x557F76BC` skips a target whose
`fcGetDamageValueEx` first dword is 0. Since `build_lethargy.py` that value is `cave_fcval`, which
returns 0 for a Physical Immunity target, so auto-resolve never picks one.

So the engine's own idiom for "this spell does not apply to that target" is a fizzle inside `CreateCA`,
not a target-selection gate, and `CombatSpells.TTurnUndead` is the vanilla worked example:
`TTurnUndead.CreateCA @0x557F7C50` builds the combat action and only wires up the hit-roll if the target
is undead — casting Turn Undead at a living unit is permitted and simply does nothing.

`cave_createca` copies that idiom exactly: on a Physical Immunity target it returns `AL=1` — "already has
the ability", the existing vanilla path for re-casting Slow on an already-slowed unit. The caller skips
`HitRole`, `[CA+0x14]` stays 0, and `TSlowCA.Execute` does nothing.

⚠ **The cast is still spent** — mana and casting points go, consistent with re-casting Slow on a slowed
unit in vanilla, but it is a fizzle, not a greyed-out target. A hard UI gate would need surgery on
`AoWTCPCK`'s targeting (`TTacticalCombatUnitHS.SelectSpell` and friends) and was descoped as a separate
feature — see "Open items." Physical Immunity already makes the ability inert on its own
(`ExecuteDamageRole` returns 0 before reaching the cave whenever `~immunity & mask` is empty), so the
fizzle exists to avoid wasting the cast, not for correctness.

### AoWTCPCK — `SpellTypes[109]`, Embrittle's tactical class

`AoWTC.SpellTypes` (`AoWTCPCK.dpl`) holds one tactical-combat class per spell; since 2026-11-03 it is
the 512-entry table at `0x00460000` (`build_spelltypes_relocate.py`, `04-spells-modded.md`, "The real
constraint"), so index 109 is `0x0046006D`. 109 was the vanilla registry hole, so its byte was 0, and
until the move the book deleted an id ≥ 100 spell whose byte is 0; that filter is gone.

Set to `0x07` — measured, not guessed: `SpellTypes[110]` (Slow) and `SpellTypes[111]` (Entangle) are
both `0x07`, the single-enemy-unit-target tactical class, exactly what Embrittle is. A file byte; no
cave.

### Ability-id ceiling — two other scripts had to move, and their failure mode is silence

Vanilla's highest ability id was `0xA9`, so nine `cmp <counter>, 0xAA` loop terminators exist across
`AoWTCPCK.dpl`, `AoWz.exe`. Registering `0xB2` made both ceiling ladders one short.
Extended and re-applied 2026-09-01:

```
build_abilityid_ceilings.py   LADDER = (0xAA, 0xB1, 0xB2, 0xB3)   6 sites
build_tcablist_ceiling.py     LADDER = (0xAA, 0xB1, 0xB2, 0xB3)   1 site
```

Both derive their target list from `re_tools/ability_names.py`, so `0xB2: "Embrittled"` was added to its
`MODDED` map as part of this feature — **a registration cave is invisible to that module's own
constructor scan** (it only sees Slow's hard-coded `0x84`), so without the map entry the ability prints
as `?` and neither ladder script would know to move. **Shield shipped four days before anyone noticed
this exact omission for its own ability id** — a standing trap for every future ability, not a one-off.
Left unraised, the ability still works but is invisible to the tactical AI's battle scoring, the item
banner popup, the unit hover popup, and `CreateTCAbList`.

### The data half — icon and `.pfs` records

Two more scripts, both data-only. **Apply order matters — icon before `.pfs`** — the record's icon field
points at the ILB entry the icon script rewrites.

#### The icon — a cracked-bone stamp, reusing a dead entry, no format surgery

The shipped `SpellIcn.ILB` held 111 entries (ids 0–155), of which only 108 were referenced by any spell;
**128, 129 and 155 were dead.** Entry 128 (a Dragon on a Cosmos-purple disc, cut content) is reused
rather than appended, in `SpellIcn.ILB` and in its half-resolution twin `_SpellIcn.ILB` (since
2026-10-27; the twin had kept the Dragon). All three writes per twin are exact-size:

| write | length (full / half twin) |
|---|---|
| frame pixels ← the same twin's icon 52 (Slow), the real `SI-Earth.BMP` disc, read live | 2800 B / 720 B |
| frame `transparent` field (directory record, `clip_off + 16` = `0x4FFD` in both): `0x00000000` → `0x00004148` | 4 B |
| sub-entry pixels (34×29 at (2, 3), the same size in both twins) ← the cracked-bone artwork | 1972 B |

⚠ The pixel offsets are found by walking the file on every run. `build_dual_spell_icons.py` inserts
directory records, which moves all pixel data; the first version stored offsets (`0x8B4C5`, `0x8BFB5`)
and read FOREIGN by 2026-10-27.

⚠ **The `transparent` write is not cosmetic.** Entry 128's frame declares `0x0000` (pure black) while
the real Earth frame contains 113 pure-black pixels; any blitter honouring the colour key would punch
113 holes through the disc. Every genuine Earth icon declares `0x4148` — a value absent from its own
pixels, i.e. "key nothing" — so matching it makes the new entry behave byte-for-byte like a known-good
Earth icon instead of resting on an assumption about whether the engine even honours the field.

The art is stored in the script as a literal 34×29 character grid over a 6-level grey ramp — reviewable
in a diff, hand-editable, and immune to a PIL version silently changing its resampling.

⚠⚠ **v1 of the icon shipped 1-bit art and that was wrong — read the measurement before "cleaning up" any
future icon's edges.** The mistake was reading a prior tool's note that "25 pixels in the entire file
are off-grey" as *not black or white*, when it actually means *off-neutral* (off the r=g=b axis). A
measurement across all 110 vanilla spell overlays (133,984 px) found black/mid-tone/white shares of
17.3% / 14.1% / 68.6%, with the mid-tone band running 8–17% per icon (Slow 8.1%, Entangle 7.9%, Tremors
10.1%, Stone Skin 11.9%) — those mid-tones are the soft anti-aliased outline every vanilla icon has, so a
hard-edged 1-bit stamp reads as visibly foreign next to them. v3 (2026-10-27, the owner's pick, draft C
of four, after v2 ran edge to edge with a break that was hard to see) is a whole bone at about 80 % of
v2's span with a white branching crack along the shaft: 16.0% black / 10.9% mid-tone. The background
stays exactly `0xFFFF`, the sub-entry's own declared transparent value.

`--undo` restores the vanilla Dragon/Cosmos entry: `SpellIcn.ILB`'s from a zlib+base64 blob embedded in
the script (the GOG root's `SpellIcn.ILB` has no entry 128), `_SpellIcn.ILB`'s from the root's
`_SpellIcn.ILB`.

#### `Spells.pfs` record 119 and `Ability.pfs` record 188

Both cloned from Slow's own records rather than hand-authored — see "The `.pfs` / `.ail`
record-splicing rules" near the end of this file for the shared mechanism. Specifics, verified live
2026-09-03:

**Spell record 119** (= spell id 109 + 10), cloned from **record 120 (Slow)**: same class, sphere,
tactical class and targeting; six fields patched — description, `SPELLICN.ILB` icon index `52 → 128`,
mana `14`, research `80`, sphere `3`, tier `3`. The 1008-byte nested `TImageSequenceList` (cast
animation) and the `TSFXLibrary` node are inherited from Slow wholesale. Installed description:

> *"Makes a target's body brittle, causing it to suffer double damage from physical attacks for the
> duration of combat."*

**Ability record 188** (= ability id `0xB2` + 10), cloned from **Slow's own ability record 142**, the
deliberate mirror of vanilla Physical Protection's wording:

> Physical Protection — *"Reduces the damage inflicted upon the unit by physically-based attacks by
> 50%."*
> **Embrittled** — *"Doubles the damage inflicted upon the unit by physically-based attacks, for the
> duration of combat."*

⚠⚠ **Slow is the donor specifically because its tag 9 is `00 00`.** Tag 9 is the `TAbilitySelectionType`
mask, and `Ability.pfs` **overwrites the registration cave's value with it** once the record exists.
Cloning Physical Protection's record instead would have shipped tag 9 = `0x03FF` and made Embrittled
selectable in the editor, on items and at hero level-up — a status ability offered as a purchasable
perk. Slow's `0` keeps it status-only, matching what the constructor sets. **This is a general rule for
any status-only ability clone: check the donor's tag 9, not just its class.**

Once record 119 exists, **the data file wins** for tags `0x0A`–`0x11`: `build_embrittle.py`'s
mana/research/sphere/tier constants become decorative, and the spell is re-tuned in the `.pfs` (or in
AoWDevEd) from now on, exactly like any vanilla spell.

Verified: 108 → 109 `Spells.pfs` records, every other record byte-identical field-by-field, CRC residue
correct, `--undo` restores both files byte-identically, and an independent reader (`re_tools/pfs.py`)
re-parses the result the same way. (In passing, this work found and fixed a silent path bug in
`re_tools/spell_icons.py` — it looked for `spell_names.json` in the wrong directory, guarded by an
`os.path.exists` check, so the contact sheet rebuilt cleanly and simply captioned every icon "no spell
with this id"; also use `grep -o | wc -l`, not `grep -c`, on that tool's one-line HTML output.)

### ⚠⚠ v1 broke STARTUP — "Runtime error 216 at 00003924" — and every static check had passed

**This is the most important lesson in this file.** Fixed 2026-09-01, roughly an hour after the first
apply. Read it before writing any cave that assigns a string.

**The bug.** A Delphi `AnsiString` variable holds a pointer to the string's **first character**: the
refcount lives at `pointer − 8` and the length at `pointer − 4`. The literal blob this cave writes into
its zone is laid out `[refcount = −1][length][chars][NUL]`, so the value that must be handed to
`System.@LStrAsg` is **blob address + 8**, not the blob's own address.

v1 passed the blob address itself. `@LStrAsg` therefore read "the refcount" from the 8 bytes *before*
the literal — the zero padding at the front of the cave zone — saw `0`, and because `0 ≥ 0` means "a
live string, not a compile-time literal" to `@LStrAsg`, it performed an `InterlockedIncrement` on that
location. That is a **write into the read+execute CODE section**, executed during package init at DLL
load, before any exception handler exists. Access violation ⇒ **"Runtime error 216 at 00003924"** on
startup, from both `AoW.exe` and the editor — the game never reached its main menu.

⚠ **216 is a GPF. 217 is the separate duplicate-ability-id error** (`RegisterAbility` raising before a
handler exists — see `03-abilities-added.md`). The two are easy to confuse when diagnosing a startup failure;
this one had nothing to do with ids, and chasing the id ceiling instead would have wasted the session.
`build_reformingflesh.py` had the `+8` right all along, and even says so in an inline comment — the cave
*shape* was copied from that precedent, but the `+8` was not carried across with it.

**⭐⭐ The real lesson: every static check passed anyway.** Byte-level verify-before-write, the `.reloc`
coverage scan, the PIC audit, the `--undo` round-trip proving byte-identical restoration,
`rng_audit.py --owners`, the profile-path scan — **all green, on a build that could not start the
game.** None of them can see a pointer that looks correct but is 8 bytes early.

**So: a cave that runs at package/DLL init must be proved by LAUNCHING THE EXECUTABLE, and that is not
an "in-game test" to hand to the owner — it is a build-time check the author owes.** Launch, wait about
ten seconds, assert the process is alive, responding, and that no window titled "Error" exists. It is a
few seconds of work and it is the only check that would have caught this.

**The guard now in the script.** `build_zone()` decodes the address the assembled cave actually resolves
for each name literal and asserts it equals `header + 8`, and that the dword at `ptr − 8` is the `−1`
literal refcount. The broken v1 layout is kept as `PRIOR_ZONES[0]` so verify-before-write recognises it
as one of the script's own legitimate pre-states and **rewrites the cave in place** — never a revert, per
the project's layering rule (a `.pre-*` restore would wipe every feature layered on afterwards). Nothing
needed migrating: v1 never ran long enough to reach a save, so no save can contain spell 109 or ability
`0xB2` in the broken layout.

### Version history (cave layout)

| version | name | header bias | outcome |
|---|---|---|---|
| v1 (2026-09-01, ~1 h) | Embrittlement | `0` (header address passed directly — the bug) | GPF at startup, "Runtime error 216." Never worked; no save can reference it. |
| v2 | Embrittlement | `8` (correct) | Launches. Superseded for the name only. |
| v3 (to 2026-10-21) | **Embrittle** | `8` (correct) | `cave_reg_abil` called `TSlowEnchantmentAbility.Create` with ECX = the classref cell, which `TEObject.Create` stores as the owner. No symptom (the owner callbacks it reaches do nothing); Inioch's Slow clone died of the same garbage owner with "Runtime error 216" (share9). |
| v4 — current, shipped | **Embrittle** | `8` (correct) | `xor ecx,ecx` before the constructor, as vanilla does at `0x557BCAD4` and as `cave_reg_spell` already did. Fits the same 16-byte slot; no other cave moved. The owner launched the game successfully the same day. |

**Why "Embrittle", not "Embrittlement"** (decided 2026-09-01, after checking vanilla rather than
assuming): vanilla inflects a status name away from its spell's — `PassiveAb.TBlessedEnchantment.Create`
loads `BlessedRStr`, not `BlessRStr` (spell *Bless*, status *Blessed*), and abilities `0x28`/`0x5E` ship
as separate "Entangle"/"Entangled" resourcestrings. Entangle is Embrittle's closest sibling in every
respect that matters for naming — Earth sphere, tactical combat, single enemy target, applies a status —
and it is an imperative verb; 27 of 109 vanilla spell names are one word, verbs well represented (Bless,
Desiccate, Entangle, Slow, Stoning, Vaporize). "Embrittlement" would have been the only `-ment` abstract
process-noun in the list, so the spell became **Embrittle** and the status stayed **Embrittled** — the
Entangle/Entangled shape. (`re_tools/ability_names.py` prints names like "Blessed Enchantment" — those
are class-derived artefacts of its constructor scan, not the in-game names, and not evidence of a
convention.)

⚠ Renaming was an **in-place cave rewrite, not a revert**: a name is a variable-length literal, so
changing it moves every cave placed after it in the zone. `build_zone()` takes `spell_name`/`abil_name`
parameters precisely so `PRIOR_ZONES` can reproduce the older layouts byte-for-byte and
verify-before-write recognises them as legitimate history rather than "foreign" bytes. Names are not
serialised — the id is — so the rename itself has no save or multiplayer consequence.

### Addresses

| what | address |
|---|---|
| cave zone | `0x5582D000..0x5582D300` (357 B used of 768 reserved) |
| ↳ `Embrittled` / `Embrittle` name literals | `0x5582D000` / `0x5582D014` |
| ↳ `cave_reg_abil` / `cave_reg_spell` | `0x5582D030` / `0x5582D070` |
| ↳ `cave_createca` / `cave_absel` / `cave_dmg` | `0x5582D0D0` / `0x5582D110` / `0x5582D130` |
| ability registration hook | `0x557BCE65` |
| spell registration hook | `0x557FA83F` |
| `TSlowEnchantmentAbility.Create` / classref | `0x557B9E78` / `0x557B96B8` |
| `TSlow.Create` / classref | `0x557F8890` / `0x557F4DC0` |
| `TAbilityControl.RegisterAbility` / `TSpellControl.RegisterSpell` | `0x55750238` / `0x55779B40` |
| `System.@LStrAsg` thunk | `0x55701150` |
| `AoWTC.SpellTypes` base (AoWTCPCK DATA) | VA `0x004672F4`, file offset `0x662F4` (index 109 element: `0x00467361`) |
| `ExecuteDamageRole` hook / `ExecuteDamageRoleEx` hook | `0x55726A3A` / `0x55726ACF` |
| damage clamp assert | `TCombatObject.ExecuteDamage @0x55726C58` |

Cave placement: `0x5582D000` is page-aligned, above every address any build script claimed as of
2026-09-01 (highest prior claim `0x5582C080`), with 764,416 zero bytes ahead of it and no `.reloc` entry
in the zone. ⚠ **Do not "reclaim" the apparent gap below it** — `build_rng_lockstep.py`'s rng_sync stub
and `build_panic_nomelee.py` sit inside what looks like one enormous free run; a zero run is not proof a
zone is unclaimed, it is usually another feature's growth reservation (on record three times in this
folder). Don't quote either script's raw address in a new comment either: `rng_audit.py --owners`
attributes an RNG site to every build script whose *text* contains the address, so naming another
feature's cave here previously made the audit misreport this feature as owning a synced draw.

### Checks already done (static, 2026-09-01; re-verified live 2026-09-03)

- All 7 `AoWEPACK.dpl` sites plus the `AoWTCPCK.dpl` byte read back `applied` (`AoWEPACK state: APPLIED`);
  every displaced run and the cave zone are `.reloc`-clean; caves are position-independent (register-only,
  `call`/`jmp rel32`, `call <addr>; pop ecx` delta anchors for the two literal/classref addresses); the
  zone holds no absolute address and no drive-letter path, only the two name literals.
- `--undo` round-trip: `AoWEPACK.dpl` comes back byte-identical (SHA-256) to its pre-patch state;
  `AoWTCPCK.dpl` differs by exactly the 5 ceiling bytes applied afterwards, nothing else.
- `rng_audit.py --owners`: owns **no** RNG site, adds no draw (`HitRole` is called by the untouched
  host); no profile-path leak in any binary or edited script (`grep -laF`, with `-a`).
- **The game launches**: `AoW.exe` ran 71 s (68 s CPU), `Responding=True`, main window titled "Age of
  Wonders", no window titled "Error" anywhere. (Window rect reads 0×0 — DirectDraw exclusive fullscreen,
  so a screen-grab tool can't capture it; process health is the usable signal.)
- `Spells.pfs`/`Ability.pfs`: 109 and 159 records respectively, both CRC OK, both target records present
  and matching this build.

### In-game checklist — nothing below is checkable from the files

1. **Embrittle** appears in the Earth sphere, tier 3, of the research list; its spellbook page shows the
   broken-bone icon, the description above, and a cost of 14 mana.
2. Every *other* spell still shows its own icon and text (the `.pfs` byte audit proves the bytes are
   untouched, not that the game agrees).
3. Once researched, it is castable in tactical combat at a single enemy unit for 14 mana, and lands or
   is resisted the way Slow is.
4. A unit it hits shows **Embrittled** in its ability list for the rest of that combat, and the status is
   gone at the start of the next battle.
5. A melee hit on that unit does roughly double its normal damage.
6. On a unit that also has Physical Protection, damage is back to normal.
7. Casting it at a Physical Immunity unit does nothing (mana is still spent — the documented fizzle, not
   a bug).
8. Lethargy (ex Slow) works on its own spell and its own status — its checklist is in
   `04-spells-modded.md`.
9. Auto-resolving a battle involving an embrittled unit raises no assert dialog.
10. Ranged and elemental-strike weapons against an embrittled unit are doubled too (the mask test is
    any-bit, so a physical+elemental strike should double as well).

## Grip of Winter (ex–Freeze Water) — terrain-cooling rebuild

**🔨 APPLIED, UNTESTED (2026-09-01).** All four pieces (binary, rename, description, manual prose) are
installed and byte-verified; nothing is confirmed until it is played. Every address below was read out
of the **live** `AoWEPACK.dpl`; the design decisions are the user's (2026-08-31). Part of the terrain
system — see `09-terrain-movement.md` for the raise-terrain / underground-earth side this feature is
coupled to.

```
python build_scripts/build_gripofwinter.py            # verify only
python build_scripts/build_gripofwinter.py --dis      # + cave disassembly
python build_scripts/build_gripofwinter.py --apply
python build_scripts/build_gripofwinter.py --undo     # surgical, no backup touched
```

Revert is `--undo` — surgical, verified byte-exact, touches no backup. **⚠⚠ But see "Coupling with
`build_raiseterrain_ug_earth.py`" below: while that script is installed, this one can neither `--apply`
nor `--undo`.** Live-verified 2026-09-03: a dry run of this script currently reports `state: MIXED` —
six caves `PATCHED`, `C_SHOW` reads `*** FOREIGN ***` — which is exactly that coupling, not a defect.

### What is being built

Freeze Water becomes **Grip of Winter**: it keeps its ice, gains a temperature-cooling ladder, and
becomes castable on any hex rather than water only. The cooling is temporary and reverts, the same way
the ice already melts back.

| | |
|---|---|
| Ladder (one step per cast) | Desert(2) → Steppe(4) → Grass(1) → Snow(3) |
| Water arm (unchanged) | Water(0) → Ice(6); CaveWater(A) → CaveIce(D) |
| Footprint | unchanged — radius 1, the target hex and its six neighbours |
| Duration | temporary, same timer and melt path as the ice |
| Target gate | widened from water-only to any explored hex with no structure and no army |
| Binaries touched | `AoWEPACK.dpl` only, plus `Dict/ResStr.*` and `Release/Spells.pfs` |

Snow is the floor — nothing cools past it, and Wasteland/Lava/Dirt/Ice are deliberately not on the
ladder (a wider "cool lava and wasteland too" variant was offered and declined by the user).

### Baseline — one pre-existing orphan byte that `--undo` must not touch

Every Freeze Water function is byte-identical to `AoWEPACK_original_backup.dpl` except one byte:
`0x5579E96B`, `mov edx,0xB` in the pristine DLL vs. `mov edx,0x20` in the live one — the **initial
freeze countdown range**: pristine `Random(0xB)` gives 1–4 turns, live `Random(0x20)` gives 2–8 turns.
It is a **pre-convention orphan edit with no owning build script**; nothing re-derives it if it is ever
lost, and `build_gripofwinter.py` restores *that* byte on `--undo`, not the pristine one. The hook this
feature adds sits `0x19` bytes past it and does not displace it. Verified still `0x20` after every
apply/undo round-trip.

### The five vanilla functions involved

```
GlobalTargetSpells.TFreezeWater.Create                    0x5579EAE8   name + id 0xA + cost 5
GlobalTargetSpells.TFreezeWater.ValidTargetMapF            0x5579EB8C   water-only gate #1
GlobalTargetSpells.TFreezeWater.ValidTargetSelectionMapF   0x5579EBDC   water-only gate #2
GlobalTargetSpells.TFreezeWaterTE.ChangeTerrain            0x5579E884   per-hex mutate callback
GlobalTargetSpells.TFreezeWaterTE.TerrainChanged           0x5579E900   per-hex commit callback
AoWE.TFrozenWaterHS.*                                      0x55764AA0+  the temporary-terrain marker
```

`TFreezeWaterTE.Process @0x5579E994` drives it all: map VMT `+0xD4` (`ChangeTerrainEx`, area form),
`push 1` (radius 1) at `0x5579EA99`, with the two callbacks above.

### The cooling ladder

`TFreezeWaterTE.ChangeTerrain @0x5579E884` (`EAX` = TE, `EDX` = map field, `ECX` = → terrain byte,
`RET 4`). Vanilla only ever branches on 0/6/A/D and falls through to nothing for every other terrain —
that fall-through is the gap the ladder fills:

```
5579E890  call GetArmyHS(field)     ; an army on the hex -> nothing happens at all
5579E899  jne  0x5579E8F7           ;   (epilogue)
5579E89B  movsx eax,[ebx]           ; <-- HOOK, 6 bytes (0F BE 03 66 85 C0)
5579E89E  test ax,ax                ;     0 Water     -> 6 Ice
5579E8A8  cmp  ax,0xA               ;     A CaveWater -> D CaveIce
5579E8B3  sub al,6 / sub al,7       ;     already 6/D -> refresh the melt timer
5579E8BB  jne  0x5579E8F7           ;     EVERYTHING ELSE -> nothing        <-- the gap
```

Hooked at `0x5579E89B` with `E9 rel32` + `NOP` — the identical 6-byte `movsx`/`test` idiom
`build_icestorm_lava.py` already uses on `TIceStorm.ChangeStormTerrain`. The cave (`C_COOL`, 47 B) tests
Desert→Steppe, Steppe→Grass, Grass→Snow in turn, writes through ECX and jumps to the epilogue on a hit,
or replays the original `movsx`/`test` pair and resumes vanilla on a miss. Register-only + rel32, so
position-independent, as every cave in a rebasing `.dpl` must be.

Placing the hook *after* the `GetArmyHS` gate makes cooling inherit the spell's existing "not under an
army" rule for free. No RNG is added — note this function already draws from the **synced** generator
(`TAoWHSMap.Random @0x5577827C`, called at `0x5579E8DC` for the water arm's variant roll), so a roll
could safely be added to the ladder later if ever wanted.

**One step per cast, no cascade.** `ChangeTerrainEx` makes a single pass per cast (unlike storms, which
pass over their centre four times via `TBlastStorm.UpdateStorm`), and the callback reads the original
terrain byte once. Desert → Snow therefore takes three separate casts — the same pacing as Healing
Showers and Desiccate.

### ⚠ A targetable spell has TWO gates, and they must move together

The base `TGlobalTargetSpell.ValidTargetMapF @0x5579E4A8` is just `mov al,1; ret` — the water
restriction lives entirely in two identical 15-byte fragments on `TFreezeWater` itself:

```
ValidTargetMapF           0x5579EBA0   movsx edi,[ebx+0x14]; test di,di; je ok; cmp di,0xA; jne reject
ValidTargetSelectionMapF  0x5579EBF0   the same test, on [esi+0x14]
```

**`ValidTargetMapF` decides whether a cast is valid at all; `ValidTargetSelectionMapF` decides what the
cursor is willing to highlight.** Both were widened so any terrain passes — patch only one and the spell
becomes either uncastable (cursor allows it, engine rejects it) or untargetable (cursor never offers it,
regardless of engine validity). This is the general shape for widening *any* targetable spell's terrain
gate, not just this one.

The surviving gates need no change and are worth keeping: `FindNoneTransparentHS(TStructure)` must be
null (no structure on the hex), `GetArmyHS` must be null (no army on the hex), and
`ValidTargetSelectionMapF`'s base call additionally requires the hex be explored.

### The temporary-terrain marker, and how the cooling reverts

`AoWE.TFrozenWaterHS` (ClassID `0x2016C`, VMT `0x557147B4`, classref slot `0x55714774`) is the existing
"this terrain change reverts" marker, and it already does all the hard work — a per-turn countdown, an
owner, save/load, and a melt that goes through `ChangeTerrainEx` so transitions, roads and bridges update
correctly. Measured layout:

| field | offset | meaning |
|---|---|---|
| instance size `[VMT−0x1C]` | — | `0x10` |
| map field | `+0x04` | the hex this marker sits on |
| countdown | `+0x0C` | decremented on the owner's turn |
| owner | `+0x0D` | caster's player tag |
| **restore terrain** | **`+0x0E`** | new field — see below |
| **set terrain** | **`+0x0F`** | new field — see below |

#### ⭐ A class's spare alignment padding is free instance storage

Every one of `TFrozenWaterHS`'s eight methods (`ClassID`, `GetLevel`, `ReadWrite`, `MeltIce`,
`TerrainChanged`, `NewTurn`, `MsgProc`, `Show`) was disassembled, and **none references `+0x0E` or
`+0x0F`** — Delphi's own alignment padding, sitting unused inside an instance size the class already
declares. (The only `+8` displacement anywhere in the family is `[ebx+8]` inside `TerrainChanged`, and
that is the incoming notification struct in `EDX`, not `Self`.) So the whole feature needed **no class
resize, no allocation change, and no new save-format version**: two bytes of storage the class was
already carrying, doing nothing, became `+0x0E` = "the terrain to restore" and `+0x0F` = "the terrain
this marker set." `0` at `+0x0E` means "a plain vanilla ice marker" — which is also vanilla's own restore
value for Ice(6), so the sentinel is semantically free, `InitInstance` zero-fills it, and every marker
that exists in a save from before this feature reads 0 and behaves exactly as it always did.

**This generalises past Grip of Winter**: before adding a field to any engine class, disassemble every
method and check what the declared instance size covers versus what is referenced. Alignment padding is
common in Delphi 3's default record layout and is often free storage with zero migration cost — an old
save never wrote it, and an id-indexed property table (below) loads it back as its zero default.

#### The four edits that add and consume the two new fields

**a. `TFreezeWaterTE.TerrainChanged @0x5579E900`** (`C_TCCLS` + `C_TCFIN`, hooks at `0x5579E90E`,
11 B, and `0x5579E984`, 6 B) — the commit-pass callback that creates markers. It is already handed the
**old terrain in CL** (`mov [ebp-1],cl` at `0x5579E907`) and the field carries the new terrain at
`[esi+0x14]`, so both new fields are available with no extra plumbing. Vanilla creates a marker only when
the new terrain is 6/D and the old one was not; widened to also create one when the cooling ladder
fired, stamping `+0x0E` = old terrain and `+0x0F` = new. The existing countdown (`Random(0x20)` → 2–8
turns, synced RNG, correct for this context) and owner assignment are reused as-is.

**b. `TFrozenWaterHS.MeltIce @0x55764AE0`** (`C_MELT`, hook 6 B) — vanilla restores Water(0) from Ice(6)
and CaveWater(A) from CaveIce(D), then frees itself. Given a land arm that pushes `[self+0x0E]` instead
of the hard-coded `0`/`0xA` into the same `ChangeTerrainEx` call (map VMT `+0xD0`, single-hex form). Note
vanilla does *not* explicitly destroy the marker after restoring — the terrain write itself fires
`TerrainChanged`, which sees the hex is no longer its terrain and destroys the marker there; the land arm
inherits that behaviour for free.

**c. `TFrozenWaterHS.TerrainChanged @0x55764B6C`** (`C_HSTC`, hook 9 B) — currently destroys the marker
whenever the hex is no longer 6/D. Left alone, this fires on the feature's *own* cooling and kills the
marker instantly, making the change permanent. Widened to also survive when `+0x0E != 0` and the new
terrain equals `+0x0F`. **This is the load-bearing edit for re-casting** — see the wrinkle below.

**d. `TFrozenWaterHS.Show @0x55764BD0`** (`C_SHOW`, hook 6 B) — see "C_SHOW" as its own subsection below;
it gates the shimmer, not a separate ice sprite.

#### Known wrinkle: re-casting on an already-cooled hex

Cast twice on the same hex (desert → steppe → grass) and there is only ever **one** marker. The commit
order inside `ChangeTerrainEx`'s pass 3 is: write the terrain bytes → `TMapField.TerrainChanged` (which
notifies the marker, i.e. edit (c) above) → the spell's own commit callback (edit (a)). So on the second
cast the marker sees grass ≠ its own `+0x0F` (steppe) and, unless edit (c) is written correctly, destroys
itself *before* the spell's callback runs — a fresh marker would then be created recording "restore
steppe," and one step of cooling would silently become permanent.

**Decided (user, 2026-08-31): the marker remembers the ORIGINAL terrain.** Edit (c) therefore does more
than survive: when `+0x0E != 0` and the new terrain is the next step down the same ladder, it **keeps
`+0x0E` unchanged**, updates `+0x0F` to the new terrain, and does not destroy the marker. A hex cooled
desert → steppe → grass then reverts straight back to **desert** in one hop, however many times it is
re-cast — it can never be terraformed permanently by repeated casting.

⚠ Because `TerrainChanged` notifies the marker *before* the spell's own commit callback runs, edit (c) is
the *only* place that ever sees a second cast while `+0x0E` still holds the original value — getting it
wrong there means the marker is already gone by the time edit (a) could have preserved anything.

### C_SHOW — an all-or-nothing gate on the sparkle, not a separable ice sprite

`TFrozenWaterHS.Show` makes exactly **one** outbound call: `ImageLib.TImageSequenceList.ShowLoopedEx`
(via thunk `0x5570291C`) — a looped animation driven by the global animation tick with a per-hex phase of
`hexX + 3·hexY`, so adjacent hexes don't pulse in step. That call is the Freeze Water **shimmer**, and it
is the *only* thing `Show` draws: there is no separate ice sprite anywhere in the class. The ice *look*
itself comes from the terrain byte (6 / `0xD`) painted by the terrain renderer, not from `Show`. Because
the shimmer is the whole of what `Show` draws, gating it (`C_SHOW`, 20 B: `[eax+0x0E] != 0` → `ret 4`
immediately, i.e. draw nothing) is necessarily all-or-nothing — there is nothing narrower to suppress.
That is the correct behaviour for cooled land (desert/steppe/grass/snow should not shimmer like ice), and
cooled land plus water/ice are the only two marker states this feature itself can ever produce.

⚠ **Coupling this created**: `build_raiseterrain_ug_earth.py` (applied 2026-09-03) also stamps
`TFrozenWaterHS` markers, for temporary underground-Earth hexes, and wants *its* markers to shimmer too.
Because `C_SHOW`'s gate is genuinely all-or-nothing on `+0x0E != 0`, that feature could not just reuse it
— it rewrites `C_SHOW`'s first six bytes to add one more clause (`+0x0F == Earth(7)` also shimmers). See
"Coupling with `build_raiseterrain_ug_earth.py`" below for the mechanics and the resulting apply/undo
ordering rule; the terrain side of that feature is documented in `09-terrain-movement.md`.

⚠ **If Earth is ever added to *this* feature's own cooling ladder**, the `+0x0F == Earth(7)`
discriminator the other feature relies on breaks, because Grip of Winter would then legitimately write
`+0x0F = 7` too — a cooled land hex would start shimmering like ice. Fixing it would need the
discriminator to also test `+0x0E == Dirt`, i.e. distinguish "cooled all the way to Earth" (impossible
today) from "raised Earth over Dirt" by what the marker promises to restore, not just what it currently
holds.

### ⚠⚠ Coupling with `build_raiseterrain_ug_earth.py` — apply/undo order is fixed

**Direction 1 (raise-terrain depends on Grip of Winter):** the underground-earth feature reuses the
`+0x0E`/`+0x0F` scheme, `C_RW`, `C_MELT` and `C_HSTC` wholesale, and its own script **refuses to apply**
if this script's four `TFrozenWaterHS` hooks are not already present — without them, its raised earth
would be permanent (no save/load, no melt, no survive-own-change logic).

**Direction 2 (raise-terrain rewrites a Grip of Winter cave):** it also rewrites the first six bytes of
this script's `C_SHOW` cave at `0x5582A4E0` (`jmp C_SHOWGATE` + `nop`, replacing the `cmp`/`jne` pair),
adding the Earth-marker clause described above. `build_gripofwinter.py` byte-compares the *whole* 20-byte
`C_SHOW` blob before it will touch anything, so **while `build_raiseterrain_ug_earth.py` is installed,
`build_gripofwinter.py` can neither `--apply` nor `--undo`** — both abort before writing, with "cave
`0x5582A4E0` is foreign." Nothing is corrupted by the abort; it is the safe failure, and it is exactly
what the live dry run shows today (`state: MIXED`, `C_SHOW *** FOREIGN ***`). The remaining 14 bytes of
`C_SHOW` are untouched and still the code that executes; both of this feature's own marker states still
end on its own bytes at `0x5582A4E6` (vanilla replay) and `0x5582A4F1` (`ret 4`).

**The required order, stated plainly:**

> **Undo `build_raiseterrain_ug_earth.py` BEFORE `build_gripofwinter.py`.** Once that is done, this
> script's own `--undo` comes straight back.

There is no way to avoid this coupling short of editing `build_raiseterrain_ug_earth.py` itself — every
insertion point available to it (this cave, or the `E9` at the `Show` hook `0x55764BD0`) is a run this
script byte-compares. Owning the change on the raise-terrain side rather than duplicating
`TFrozenWaterHS` a second time was the deliberate choice; this fixed ordering is the cost of it. Full
derivation of the raise-terrain half — why it needed the shimmer at all, the marker-state proof that Grip
of Winter's own appearance is provably unchanged, and the rest of that feature's mechanics — is in
`09-terrain-movement.md`.

### ⚠ Coupling with `build_firestorm_lava.py` (2026-11-05)

Fire Storm's temporary lava is a `TFrozenWaterHS` marker stamped `+0x0E` Desert / `+0x0F` Lava. Its
revert is `C_MELT`'s land arm, its free on any other change is `C_HSTC`, and its save is `C_RW`. Undo
`build_firestorm_lava.py` before this script, or temporary lava already on the map stays for good.

### Cave-space neighbour: `0x5582A200` is a deliberate abutment with `build_terror_oncepercombat.py`, not a clash

Both scripts' own cave-placement constants name the literal `0x5582A200`, which could read as a
collision:

```
build_terror_oncepercombat.py:   CAVE_BASE = 0x5582A000   CAVE_END = 0x5582A200
build_gripofwinter.py:           CAVE_BASE = 0x5582A200   CAVE_END = 0x5582A600
```

**It is not a clash.** Both scripts use `CAVE_END` as an exclusive, Python-slice-style upper bound —
`build_terror_oncepercombat.py` reads its own span as `d[off(CAVE_BASE):off(CAVE_END)]`, which in Python
includes byte `0x5582A1FF` and stops *before* `0x5582A200`. `build_gripofwinter.py`'s span then begins
exactly at `0x5582A200` inclusive. The two reservations partition the address range with no byte in
common, and `build_gripofwinter.py`'s own docstring says so explicitly: its span starts "above the
preceding span `0x5582A000..0x5582A200`, reserved by `build_terror_oncepercombat.py`." Terror's own
actual highest occupied byte is `0x5582A16D` — well inside its `[0x5582A000, 0x5582A200)` reservation, so
there is slack on both sides of the boundary as well as at it. **Verdict: deliberate abutment, correctly
handled by both scripts' own verify-before-write (each asserts its own span is "zero-or-ours" before
writing) — no action needed, and nothing to fix.** (The cross-feature cave-ownership table belongs in
`12-re-toolchain.md`; this entry is the source material for its `0x5582A000..0x5582A600` row.)

### Save/load

`TFrozenWaterHS.ReadWrite @0x55764ACB` (`C_RW`, hook 15 B) persists `+0x0C` as property id `0x1E` and
`+0x0D` as `0x1F` (`EDX` = field address, `ECX` = property id, `EAX` = archive, through
`[archive_vmt+0x3C]`). Add `+0x0E` as `0x20` and `+0x0F` as `0x21`.

⭐ **Property ids are a per-class running counter, not a global namespace.** A survey of all 223
`ReadWrite` methods in the module found every class numbering its own fields upward from `0x0A`;
`TFrozenWaterHS`'s ancestors consume `0x0A..0x1D`, so its own two new fields are simply next in its own
sequence, regardless of what any other class uses. Because the property table is **id-indexed, not
positional**, an old save that lacks ids `0x20`/`0x21` loads both bytes as their zero default — a plain
vanilla ice marker — with no format-version bump anywhere.

⚠ `C_RW` re-assembles the displaced run using **EDI**, not EBX, as the archive-vtable scratch register.
Vanilla's own last field does `mov ebx,[eax]`, destroying `Self`, and gets away with it only because
nothing follows; two more fields do here, so the register choice had to change.

### The data half — rename and description

Neither is in `build_gripofwinter.py`; both are rows in shared, multi-feature batch scripts.

**The rename** is a pure data-row change, no binary surgery. Spell names are Delphi resourcestrings, but
every one is routed through a translation dictionary before display: `TFreezeWater.Create` loads
`FreezeWaterRStr`, calls `System.LoadResString`, then `AoWE.TranslateRStr @0x557249FC → Dict/ResStr.mld`.
`Dict/ResStr.mld`/`.txt` row: NATIVE `"Freeze Water"`, `[US]` slot changed from empty to `"Grip of
Winter"`. Applied by `build_resstr_names.py` (already a confirmed mechanism from earlier renames; this is
one more row in its list), whose own `--undo` is surgical, per-row, reverse order, across both `.mld` and
`.txt`, touching no backup — but it reverts **every row the script currently owns**, not only this one,
because rename rows all live in one shared list. ⚠ Do not touch the `.rsrc` resourcestring directly — the
UTF-16 block has no slack, and growing one entry shifts every entry after it.

**The description** — `Release/Spells.pfs` record 20, tag 10 (record id = spell id `0xA` + 10) — is one
row in `build_pfs_typos.py`, changed from:

> *"Freezes a small area of water, rendering it solid enough to walk over."*

to:

> *"Brings winter to the land, and temporarily freezes water to ice."*

(2026-10-03.) The 2026-09-01 text (189 characters) was clipped by the spellbook, which shows three
word-wrapped lines: 146 characters fitted, ending at "…grass to snow. The ice". The row keeps that
text as a second accepted `old`, so `--undo` still restores vanilla.

Same caveat as the rename: `build_pfs_typos.py --undo` is surgical and per-fix but reverts every fix it
owns, in reverse order, not just this row.

**The manual** — `build_ziggurat_manual.py:2720`, one line in the shipyard-income section, already
updated to name "Grip of Winter" instead of "Freeze Water."

### Addresses

| what | address |
|---|---|
| `TFreezeWaterTE.ChangeTerrain` / hook | `0x5579E884` / `0x5579E89B` (6 B) |
| `TFreezeWaterTE.TerrainChanged` / hooks | `0x5579E900` / `0x5579E90E` (11 B), `0x5579E984` (6 B) |
| `TFrozenWaterHS.ReadWrite` / hook | `0x55764ACB` (15 B) |
| `TFrozenWaterHS.MeltIce` / hook | `0x55764AE0` (6 B) |
| `TFrozenWaterHS.TerrainChanged` / hook | `0x55764B6C` / `0x55764B8B` (9 B) |
| `TFrozenWaterHS.Show` / hook | `0x55764BD0` (6 B) |
| `TFreezeWater.ValidTargetMapF` | `0x5579EBA0` (15 B) |
| `TFreezeWater.ValidTargetSelectionMapF` | `0x5579EBF0` (15 B) |
| `TFrozenWaterHS` VMT / classref slot | `0x557147B4` / `0x55714774` |
| `AoWE.AoWHSMap` (map object pointer) | `0x558FA040` — **not** `0x558E9494`, which needs one more dereference |
| orphan freeze-duration byte | `0x5579E96B` (`0x20` live, `0x0B` pristine — leave alone) |
| cave span | `0x5582A200..0x5582A600` (7 caves, **418 B** used — see cave table) |

Cave table (sizes live-verified 2026-09-03 by dry-running the script; they sum to 418 B, not the 394 B a
stale summary line elsewhere once claimed — trust this table and the script's own `--dis` output):

| cave | address | bytes | role |
|---|---|---|---|
| C_COOL | `0x5582A200` | 47 | the cooling ladder |
| C_TCCLS | `0x5582A260` | 73 | does this hex earn a marker? |
| C_TCFIN | `0x5582A2C0` | 47 | stamp `+0x0E`/`+0x0F` once the marker exists |
| C_RW | `0x5582A320` | 50 | persist `+0x0E`/`+0x0F` |
| C_MELT | `0x5582A3A0` | 110 | restore `[self+0x0E]` for a land marker |
| C_HSTC | `0x5582A460` | 71 | survive re-cooling; remember the original terrain |
| C_SHOW | `0x5582A4E0` | 20 | gate the shimmer (first 6 B now owned by `build_raiseterrain_ug_earth.py`) |

### Checks that passed (static, 2026-09-01)

- `--undo` is byte-exact against the pre-apply snapshot (SHA-256 match); `--apply` is idempotent; the
  orphan freeze-duration byte at `0x5579E96B` still reads `0x20`, not the pristine `0x0B`.
- No `.reloc` entry falls inside any displaced run and no branch in CODE targets the middle of one; the
  only absolute dword pointing at a run start is `0x55764BD0` (`Show`'s own VMT slot, `+0xA8`), and calls
  through it land on the `E9` and take the hook.
- `rng_audit.py --owners`: still 23 modded sites, none inside the new cave span — the caves add no draw.
  No profile-path leak anywhere in the game-root binaries or in any file this feature touched; the cave
  span holds no drive-letter path and no printable string at all.
- `build_pfs_typos.py` collateral check: 108 records parse, every one but the edited row byte-identical,
  CRC residue `0x2144DF1C` intact.

### In-game checklist — nothing below is checkable from the files

1. **The ladder.** Cast on desert → steppe; on steppe → grass; on grass → snow. Snow must not cool
   further.
2. **Castable on land** — the cursor highlights land hexes, and the cast goes through. Structures and
   occupied hexes must still refuse it.
3. **The water arm is unchanged** — water still freezes, the ice still looks like ice, and it still melts
   back on its own timer.
4. **The cooling reverts** after a few turns, with no shimmer over cooled land (see C_SHOW above — there
   is no separate ice sprite to check). Water/ice hexes must still shimmer as they always did.
5. **Re-cast on an already-cooled hex**: desert → steppe → grass, then wait. It must revert straight back
   to desert, not stop at steppe.
6. **Load an existing save** made before this patch: old `TFrozenWaterHS` markers must melt normally
   (their `+0x0E` reads 0 by default). A save made *after* the patch must reload with its land markers
   intact — the only exercise of the new property ids `0x20`/`0x21`.
7. **The AI.** Both target gates are what AI spell targeting consults, and they are now much wider —
   watch an AI wizard that has the spell for casts on arbitrary land.
8. **Forested / decorated hexes.** `ChangeTerrainEx`'s validate pass polls `CanChangeTerrain` (virtual
   `+0x98`), which `TILTerrainMO`/`TFixedILTerrainMO` override — a forested grass hex may simply refuse to
   cool. Confirm whether it does, and whether that reads as a bug or as scenery (see "Open items").
9. **The name and description** — the spellbook should read "Grip of Winter" with the new text.

## The `.pfs` / `.ail` record-splicing rules

Both features add records to a `.pfs` container (`Release/Spells.pfs`, `Release/Ability.pfs`), and both
do it the same way — written once here rather than twice above.

**Why a record has to exist at all.** A spell or ability registered by a cave exists in memory the moment
`RegisterAbility`/`RegisterSpell` runs at package init, which is *before* the `.pfs` loader pass. Until a
record exists for it: its `TImageSequenceList` (book icon, cast animation) is empty, and `ImageLib.Get`
has **no bounds check** — asking an empty list for an icon is a real fault risk, not a cosmetic gap; it
has no spellbook/status description at all; and it runs on whatever cost/sphere/tier constants the cave
itself hard-codes. **The moment a record exists, the data file wins** for every tag the record defines —
the cave's own constants become decorative, and the content is tuned like any vanilla spell/ability from
then on (in the `.pfs` directly, or from AoWDevEd).

**Record id = the registered id + 10.** `TSpellControl.ReadWrite @0x55779A6C` streams every spell under
property tag `spell id + 10` (Embrittle 109 → record 119; Freeze Water/Grip of Winter `0xA` → record 20).
The same `+10` offset applies to `Ability.pfs` (Embrittled `0xB2` → record 188). The id itself is **not**
stored in the record body — it is the index key, so re-keying a cloned record to the target id is what
makes it "belong" to the new spell/ability; nothing inside the bytes says so.

**Clone a donor record of the same shape; never hand-author one.** Pick a vanilla record of the same
class, sphere/tactical-type and targeting, and patch only the fields that must differ (description, icon
index, mana, research, sphere, tier for a spell; just the description for a status-only ability). A
donor's nested `TImageSequenceList`/`TSFXLibrary` structures are hundreds of bytes of format that would be
a project to hand-author and cannot be structurally wrong when copied wholesale. Embrittle's spell record
clones Slow's (120); its ability record deliberately clones Slow's *ability* record (142) rather than
Physical Protection's, specifically because Slow's tag 9 (the `TAbilitySelectionType` selection mask) is
`00 00` — cloning a selectable donor would silently make a status-only ability purchasable, because
`Ability.pfs` **overwrites whatever the registration cave set for tag 9**. Check a donor's tag 9 before
trusting its shape for any status-only ability.

**Full-text fields use a different encoding than names.** A description (`Spells.pfs` tag `0x0A`,
`Ability.pfs` tag 5) is **u32-length-prefixed**, not the u8 Pascal-string form the NAME fields use — using
the wrong reader/writer silently misparses or truncates. Every vanilla description also ends `CRLF`;
match it, because it is what keeps the in-game memo control's line handling identical to a stock entry
(the first cut of Embrittle's record 119 omitted it and had to be corrected).

**⭐⚠ A `.pfs` record directory cannot be re-derived — it is append-only in practice.** The index is
`<u8 small_count>[<u32 wide_count>] small(u8 key,u8 off)* wide(u32 key,u32 off)*`, and **every offset is
relative to the END of the directory**, which is what makes an insertion tractable at all: growing the
index by one wide entry moves the payload base by exactly 8, so records before the insertion point keep
their offsets unchanged, records after it gain `len(new body)`, the wide count goes up by one, and the
trailing CRC-32 is recomputed to the fixed residue `0x2144DF1C`. **The directory's own widths and
ordering are not derivable from a rule and must never be regenerated from scratch** — the same lesson
`build_item_hpmv_data.py` recorded for the `.ail` item library. The only safe operation is a *splice*
into the existing directory: read it, find the correct insertion point, patch offsets and counts, write
it back. Never rebuild one from a fresh model of "what the format should look like."

**Records are sorted by id AND by offset, and both orders must agree.** The index-locating probe both
scripts use depends on this invariant to even find the directory in the first place, so a splice that
breaks it makes the file unreadable to the tooling and, presumably, the game. The insertion point is
therefore **the first record with a larger id**, not the donor's own position and not the end of the
file — Embrittle's spell record 119 lands *between* 118 and 120 (mid-file); its ability record 188 lands
at the *end*, because 186 was the prior maximum. One code path serves both, because the splice point is
derived purely from id order.

**`AoWDevEd` rewrites a `.pfs` whole whenever its author saves the set.** None of this machinery is
hard-coded to a file offset — the index, the donor record and the icon field are all re-derived on every
run, so a build script still works after an editor save. But a save *after* applying one of these scripts
bakes the new record in permanently from the editor's point of view; `--undo` afterwards removes what is,
mechanically, the editor's own record rather than the script's — which is fine, because both are keyed on
the same id.

## Regeneration — a Water enchantment that heals fully each turn (spell 79, 2026-10-22)

Owner's design: Water, tier 1, 20 mana, upkeep 2; the enchanted unit heals as a unit with the
Regeneration ability (`0x31`) does — fully, at the start of each turn. World map only: id 79 is a
strategic id, `SpellTypes[79]` = 0, and Regeneration acts at `TAbstractUnit.NewTurn` anyway.

The recipe of this file, twice over (`build_regen_spell.py`):
- **The spell is a `TStoneSkin` instance** (class cell `0x557E5624`) with id 79, name, mana, upkeep
  (`[+0x1C]`), research, sphere and tier poked; registered at `0x557E8E3A`. Stone Skin hard-codes
  its enchantment `0x99` in `ExecuteSpell` (two `mov edx,0x99`, EBX = the spell) and in
  `ValidTargetUnit`, whose spell pointer is lost before its test — so that one is hooked at entry:
  for id 79 it runs `TUnitSpell.ValidTargetUnit`, then refuses a unit holding `0x31` or `0x53`.
- **The enchantment `0x53` is a `TUnitEnchantmentAbility` instance** built by the base constructor
  (class pointer = VMT `0x55722364`, reached by delta) with name and id poked — no subclass, so no
  `Remove` override; registered at `0x557BCC6D`. Id from the verified gaps (`03-abilities-added.md`).
- **The effect** is one hook on `NewTurn`'s Regeneration query (`0x55780DA6`): `0x31` or `0x53`
  takes the full-heal branch.
- Data: `Spells.pfs` record 89 cloned from Stone Skin's 27 (so the cast animation is Stone Skin's)
  and `Ability.pfs` record 93 from Stone Skin's enchantment 163 (tag 9 `00 00`). Book icon: dead
  `SpellIcn.ILB` entry 129 repainted — Water disc from icon 100, heart in a circular arrow, 24×29
  (`build_regen_spell_icon.py`, original bytes embedded for `--undo`).
- No RNG. Unproven: that the AI casts it (Stone Skin's inherited AI, weight 5).

## Reborn Dragon — a hero remakes itself as a dragon, once (spell 98, 2026-11-03)

Owner's design: Cosmos IV, 500 mana, research 300 (which only prices Wizard's Tower offers; tier
research grants Cosmos IV whole). A hero — not a leader, not a unit — casts it on itself, with no
targeting. It moves onto its Reborn Dragon chassis: Walking goes; Flying, Witchfire (`0x1E`, engine
name Flame Throwing) and Monster (`0x3F`, engine name Dragon) come; the chassis's ATK/DEF/DAM/RES 10,
HP 35, MV 32 become its free base attributes. Race, alignment, XP, bought stats and every other
ability stay. The portrait becomes the template's (398); current HP and MV move by the change in
their maxima. Then the level-up event fires, so refunded points can be spent, at level 30 too.

Three scripts:
- `build_reborn_chassis.py` (`HERORES.PFS`): 26 clones of the owner's record 56, one per non-leader
  chassis, ids 57–82 — 56's stats, sprite and portrait, the source's race, alignment and abilities
  without Walking, plus 56's three. **Why clones and not 56 itself:** race is read off the chassis
  (and inlined by `build_heroskill_race.py`'s offer gate), and a hero's starting abilities are free
  only while the chassis owns them — `THero.UsedSkillPoints` credits the current chassis, and the
  level-up dialog lets a player strip anything the chassis does not own for a refund. Mounted and
  infantry blocks carry different sets, hence 26. Each clone gets a fresh guid (tag 1) and its own
  grid slot (tag 3 = its id). Re-tune 56 in the editor, then re-run this script and the next.
- `build_reborn_dragon_pfs.py`: `Spells.pfs` record 108, Fire Aura's record 50 re-keyed; book icon 31
  is Summon Black Dragon's (shared).
- `build_reborn_dragon.py` (`AoWEPACK.dpl`): a `TFireAura` instance, five of its VMT cells id-branched
  (CanActivate, Activate, ValidTargetUnit, ExecuteSpell, AI prefetch), the swap, and the level-up by
  a jump into `ValidateHeroUpgrade`'s max-level branch (`0x55787F23`), which skips the per-turn XP.
  The AI never casts it. No RNG.

⭐ `[hero+0x44]` is a chassis **id**: `THeroResourceList` is sparse, indexed by record id with nil
gaps — measured live, 83 entries for 65 records. The first build keyed its table by list position,
as the notes then said, and would have sent an Elf infantry hero to the Elf mounted clone; the live
read caught it before any game ran.

⚠ Fire Aura's flags byte `[+0x0C]` is 3, with the combat bit `0x02`, and `TSpell.CanActivateCombat` is
only "a battle is on". A `TFireAura` clone left at 3 is castable in battle as Fire Aura's combat
action; this one is poked to 1.

Unproven: whether the level-up window opens at once mid-turn or waits in the event log; whether the
world-map figure redraws at once. ⚠ Campaigns: `THero.Activate` re-syncs library heroes from the hero
library at map setup, so a reborn library hero may revert in the next scenario.

Couplings: undo `build_reborn_dragon.py` before `build_reborn_chassis.py`. `build_combatlog_actions.py`
and `build_combatlog_replays.py` read through `cave_exec`'s id-branch head and list spell 98 in
`UNITSPELL_BYSPELL`: keep the head's shape, and update that list after changing or undoing the spell.
`build_hero_chassis_atkdam.py` refuses any record count but 38.

## Dual-sphere spells — the owner's tier rule (planned, 2026-10-22, revised 2026-10-24)

Death/Fire was the first pair (2026-10-25, below), and the other pairs were built in the as-built
sections that follow. Most started as Inioch's AoWx 1.37.420 pair spells
(`Inioch/Inioch_Share9_Catalogue.md` §2.5, his plumbing in §4.3), under a rule that differs from his:

- **Dual-sphere tiers are 1–3, and they are never researched.** A pair's tier N is granted
  automatically once the player has researched **tier N of both** spheres: Water 2 and Life 2 grant
  Life/Water 2 (owner, 2026-10-24). Researching tier N needs N picks in that sphere (the picks gate
  in `ValidResearchSpell`), so tier N in effect needs N+N picks. (His: picks(A) + picks(B) − 1,
  researched, tiers 1–4.)
- For Spellcasting a dual tier N counts as single tier N+1 (owner, 2026-10-25).
- 20 pairs: Life and Death each with Earth, Air, Fire and Water, plus the six element pairs, plus
  each of the six spheres with Cosmos (2026-12-15). Life and Death never pair. **Earth+Air and
  Fire+Water share at most 4 picks** (`TLeader.CanAddSphere
  0x5578B1F8`, read from the live dll 2026-10-22), so under this rule those two pairs stop at tier 2.
- 2026-12-15: the six Cosmos pairs are code-enabled. `build_dual_sphere.py`'s grant grid counts all
  seven spheres (Cosmos is 0) and its `TABLE` accepts sphere bytes 0-6; the Mastery step gives
  Cosmos no opposite. `build_ziggurat_manual.py`'s pair list has 20. `TABLE`'s first Cosmos row is
  `(143, LIFE, 0)` (Spirit Sight, below).

**The planning document is the manual's Planned Spells tab** (Single sphere and Dual sphere), written
by the owner in the page (Edit text) and stored in `manual_text.json` as
`PLAN.DUAL.<a>_<b>.t<N>.extra.<n>.0/.1` and `PLAN.<sphere>.t<N>.extra.<n>.0/.1` (name, notes; N =
the tier shown). It is the owner's alone: renames and builds are not carried into it (owner,
2026-10-25). Nothing in the game or the build writes the `PLAN.*` keys (`12-re-toolchain.md` §14.4b).
Spells → Dual sphere shows only what the game has: the pair grid, then each built pair's cards
(icon, caster, stats; the tier row names the two tiers that grant it) and `DUAL_SPELL_NOTES`. A
built spell needs:
- a pair block in `manual_data.json`;
- its record in `Zig notes/spell_names.json`, which supplies the card's icon and caster;
- its note in `DUAL_SPELL_NOTES`. On 2026-10-24 the 35 dual
entries were moved from `DUAL.<a>_<b>.t<N+1>` to these keys as plain text. Copy of the file before
the move: `Ziggurat/backups/manual_text.pre-plannedspells.2026-10-24.json`.

**Review page for Inioch's set:** `Inioch/dual_sphere_review.html`, built by `Inioch/build_dual_review.py`
from `share9/changelog_1.37.420.txt` (54 spells, 14 pairs). There is one card per spell with his level,
costs and effects, the owner's current plan entries beside each pair, and the Ziggurat equivalents
from the catalogue. Each card is marked T1 / T2 / T3 / Maybe / Drop and takes a note; T3 is disabled
for the two opposed pairs. Verdicts stay in the browser's localStorage (`zig-dual-review-v2`). Export
and Import move them as JSON (format 2 wraps them with `"version": 2`). Format 1, a bare object with
tiers `t2`–`t4`, is migrated on load and on Import. Copy gives a plain-text summary to paste into a
session. The page reads `manual_text.json` at build time and never writes it.

**The owner's verdicts:** `Inioch/dual_sphere_review.json` (format 2, 2026-10-22) holds 25 of the
54 spells: 6 at tier 1, 6 at tier 2, 9 at tier 3 and 4 dropped. Several carry rework notes, such as
Ice Age renamed Fimbulwinter and Arms Race made to duplicate machine productions.

### Death/Fire — the first pair: agreed design (owner, 2026-10-25; built the same day)

Built in two stages: the owner rules on the design, then it is implemented. In-game testing is ad hoc.
Death/Fire also carries the groundwork every pair will use.

**Every dual-sphere spell**
- Granted with no research when tier N of both spheres is known. The event log names the spells
  gained. The check runs at every turn start, so saves and scenarios that already hold both tiers
  get them too.
- Unit Spellcasting gate (units only; heroes are ungated): a dual tier-N spell needs Spellcasting N+1.
- Mastery costs: both spheres' modifiers apply and multiply (opposed ×1.5, own ×0.75).
- Caster family follows the class rule (combat Evoker, summon Conjurer, unit Enchanter, global Ritualist).
- Spellbook icon: a new glyph per spell over a glow. A dual spell's glow is a yin-yang of its two
  spheres' colours, the first-named sphere on the left, without the two dots (owner, 2026-10-26:
  they distracted from the glyph). Glyphs,
  glows and effects are previewed to the owner before they are written.
- Combat effects are data: `Spells.pfs` tag `0xC` lists frame sequences from effect libraries with
  anchor offsets, and the spell's combat class decides which slot plays where. Geyser (id 118, class
  30) is sparkles at the caster, then frames 0–4 and 2–4 of `Effects\Storm1.ILB` (320×480) over a
  single target. Call Flames is `Effects\ExplTC.ILB` (27 frames of a rising fire column); High Prayer
  draws `Effects\Magic.ILB` 89–109 on every unit it affects. Green-purple flame is made by recolouring
  the game's own flame frames at native size, in palette B (owner, 2026-10-25): purple flame, green
  edge, for both spells.

**Wizard's Towers** (the only random-spell source)
- Price stays at 3/8 of the spell's research cost (the owner's own hand-edit). A dual tier-N spell
  takes the research figure of a typical single tier N+1 spell (80 / 160 / 240), so 30 / 60 / 90 gold.
- A dual spell is eligible when both its spheres are ticked; it counts as level N+1.
- Offers are drawn only from spells whose own enabled test passes (Bird's View and Conceal Area need
  fog of war), never Warp Party on a map with "Disable Warp Party" (`map+0x193`, build_warpban.py).
  The two offers may share a sphere; they only have to be different spells.
- A Custom tower (one hand-picked spell) offers that one spell. Every other tower offers two spells,
  rolled once on day 1, and each player may buy each once. The map's terrain is kept. A Random tower
  in an older save rolls its second spell on the next turn. (The periodic re-roll every d20 days,
  with a terrain change, was removed 2026-11-07: owner, a mistake.)
- A random tower sells a re-roll of both offers for 200 gold (owner, 2026-11-07): a Reroll button
  in the tower window. The new offers are drawn from the settings the tower started with (spheres,
  levels, dual spells), with the same draw as day 1; terrain is untouched. The button shows only
  while a re-roll can change something (more eligible spells than offers) and never on a tower with
  a hand-picked spell. See "The paid re-roll — as built" below.
- Editor: levels become checkboxes (any mix of 1–4); Life and Death can never both be ticked. Towers
  already on maps keep their spheres as they are (Life and Death together included). A newly placed
  tower starts with a random set of spheres, never Life and Death together.
- The tower dialog keeps one panel and switches between the two offers (a toggle).
- The AI buys the cheaper offer, then the other if it can still afford it.

**Taint the Flame** (tier 1, battle, Evoker): no target, 8 mana. Every Burning (`0x7F`) or Living
Flame (`0x52` / `0xA3`) unit on the field, on both sides, takes a Death attack, 12/12 against RES,
with Death damage's usual Cursed roll. Fire Mastery's granted Living Flame counts (it is the counter
to Fire Mastery, and those units also heal from fire). No other side effect. Small flames recoloured
green-purple play on each unit hit, drawn the way High Prayer draws its aura. The AI casts it only when the enemy has more targets than its own side.
In auto-combat it hits every unit that qualifies. Spellbook text: "Strikes every unit that's burning
or has Living Flame ability with Death damage."

**Pillar of Banefire** (tier 2, battle, Evoker): range 8, AoE radius 2 (19 hexes), everyone inside.
Death + Fire + Wall (the Wall bit as in Triple Fireball), 10/15 × 2 against RES, the normal fire
chance to set Burning. 16 mana. Animation: Geyser's burst in green-purple, reordered so it descends
rather than rises, and without Geyser's knock-back: no unit is moved. One burst; each unit in the
area is struck twice. No burning ground. 4 targets in auto-combat. The AI casts it as it casts
Fireball. Spellbook text:
"The flame of the underworld burns the essence and can even destroy stone walls."

**Enmity of Nine Hells** (named Demon Curse until 2026-10-25; tier 3, world map, Enchanter): 40 mana, upkeep 10, range 12. Curses a unit owned
by another player (never an independent: the engine will not let a hunt chase one), one curse per
unit; heroes and leaders may be targets. Dispel Magic makes its normal roll against it. Demons may
appear on water (they fly). A party on the Hunt behaviour can never be recruited by anyone. Rolled at the start of the caster's turn while the
upkeep is paid: the curse's first turn has no chance; then 1/32, 1/16, 1/8, 1/4, and 1/2 every turn
after, with no reset after a wave. Each time
it succeeds, d(X/2) Demons (rounded down, capped at d6, X = the turns the curse has been active)
appear on a random valid hex 8–16 hexes from the victim on its map level (none that turn if there
is no such hex), and the curse goes on rolling. They are
independent and stay independent, with a hunt behaviour that chases cursed units (any curse, so one
pack may be drawn off to another victim) and turns to Raid once none is left; it attacks whatever
the odds. Any Demon unit on the map, players' own included, strikes any unit under Enmity of Nine Hells at +5/+5
ATK/DAM, attacking or defending. Demons get no ability for this: the party AI and the unit-type
check against the curse do it. Dispel Magic or
the death of the unit that cast it lifts the curse. No overhead marker: it shows in the unit's
ability list. The event log reports the cast to both players and says nothing when demons appear.
The AI casts it at the enemy's strongest unit. Spellbook text (proposed): "Curses an enemy unit.
Sooner or later demons manifest to hunt it down, striking it with +5 attack and damage."

### Death/Fire — as built (2026-10-25)

Every script's docstring carries its sites, caves, RNG sites and `--undo`. Apply order is the list
order; undo in reverse.

| Script | Binary | What |
|---|---|---|
| `build_dual_sphere.py` | AoWEPACK `0x558B6000` | side table + `dual_find` (pinned), turn-start grant, unit tier gate, two-sphere Mastery |
| `build_dual_sphere_exe.py` | AoWz.exe `0x0062BC00` | "Death/Fire" sphere name in the book, research and tower windows; book tier |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icons 156–158 (both twins); revised by the owner: Taint as the skull of AoW2's Death Storm icon with two swaying flames on each side (2026-10-26), Pillar without its top bar, Enmity as the face of AoW2's Damnation icon at 90 % (2026-10-26; halo and drops removed) |
| `build_banefire_fx.py` | `Images/Effects/BANEFIRE.ILB` | palette-B flame, sparkle, spray and burst frames |
| `build_deathfire_pfs.py` | `Spells.pfs` 90, 91 | Taint (High Prayer's record), Pillar (Geyser's) |
| `build_deathfire_combat.py` | AoWEPACK `0x558B6800` | spells 80 and 81 registered from TDeathRay / TFireBall instances |
| `build_deathfire_tc.py` | AoWTCPCK `0x0043E800` | class aliases, AI, targeting, Pillar's landing and descending spray |
| `build_demon_curse.py` | AoWEPACK `0x558B7000` | spell 82 + enchantment `0x5B`, roll, spawn, hunt AI, +5/+5, AI casting |
| `build_demon_curse_pfs.py` | `Spells.pfs` 92, `Ability.pfs` 101 | Dark Gift's records, re-numbered |
| `build_wizardtower_dual.py` | AoWEPACK `0x558B8000` | two offers, eligibility, slot-aware buy, AI (periodic re-roll + terrain removed 2026-11-07) |
| `build_wizardtower_dual_exe.py` | AoWz.exe `0x0062D400` + the tower form | Next button (length-neutral DFM rewrite), slot-aware display and Buy |
| `build_wizardtower_dual_editor.py` | AoWDevEd.exe `0x0050F000` (then `build_zigeditor.py`) | level checkboxes, Life/Death exclusive |
| `build_tower_reroll.py` | AoWEPACK `0x558DA000` | the paid re-roll's event, checks and draw (2026-11-07) |
| `build_tower_reroll_exe.py` | AoWz.exe `0x0062DC00` + the tower form | the Reroll button (2026-11-07) |

`build_spellcast_herotier.py`, `build_mastery_cost.py` and `build_scroll_spellbook.py` accept the
dual-sphere retargets as their applied state and refuse `--undo` while they are in place.

Choices made in the build, not in the design:
- Enmity of Nine Hells' enchantment level is 4 (a dual tier 3 counts as a single tier 4), which sets Dispel's
  roll. Its caster's unit id lives in the enchantment's alignment padding (24 bits); its turn count in
  the ability data's spare byte.
- A demon pack is marked in its AI group's padding byte (`+0x4F` = `0xDC`, saved). The mark moves to
  the Raid group; recruitment is refused for any Hunt party and any marked party.
- Tower text and price come from the swapped-in offer; the token carries the bought spell, so a buy
  that crosses a re-roll is refused instead of buying the wrong spell.

Unproven: whether the hunt finder's 200-point search reaches a victim 16 hexes away over hard
terrain; a Raid pack split by the AI loses its mark (and its recruitment block). The Next button has
no alignment props (DFM budget), so it relies on `awNone` keeping its stored position.

### The paid re-roll — as built (2026-11-07)

The scripts' docstrings carry the sites, caves and `--undo`. The click posts a `TStructureTE` the
way Buy does, with its own action code (`0x5A52` in TE+0x18), so it reaches every peer as a token
event; each peer re-checks the tower, the player and the gold, draws with
`build_wizardtower_dual.py`'s `cave_roll` (P1, inside `TWizardsTower.ExecuteTE`), and charges 200.
The machine whose player clicked reopens the window through `TWizardsTower.Enter` once the event
has run; the click hides it first. Button row: Buy, Next, Reroll, Cancel, 62 px each. Tooltip:
"Draws new offers for 200 gold." Below 200 gold the click shows the game's not-enough-gold
warning.

Unproven without play: the reopen after the event (`Enter` called from inside `ExecuteTE`, which
vanilla never does; a window that does not reopen can be opened again by double-clicking the
tower), and how the 62-px buttons and the tooltip look. Hiding the window runs its event's
done-callback, as Cancel does, before the event executes.

Fixed 2026-10-28: an auto-resolved battle crashed ("Exception occured during TArmyCombatMoveTE",
`AoWEPACK.dpl at 001B68D9`, read of `0x26`; reported by a player on an AI turn under hidden
movement) whenever a hero's player knew Taint the Flame and had the mana for it. Its `+0x90`
override took the caster's side from the command list's `+8` as if it were the TFastCombat
(`build_deathfire_combat.py`, one byte at `0x558B6941`). Releases 2026.10.25 and 2026.10.27 carry the
bug.

Changed after the build (owner, 2026-10-25): Regeneration (79) and Enmity of Nine Hells (82) are
castable in battle, as every vanilla unit enchantment but Cosmagic Scrying is; Dwarven Satchels (84)
was built that way. Built the same day:
- `build_battlecast_unitspells.py` sets `SpellTypes[79]`, `[82]` and `[84]` to 7 (`AoWTCPCK.dpl`
  data). The spells already carry the combat flag (`[spell+0xC] = 3` from their class constructors).
- A battle cast ends in the spell's own `ExecuteSpell` (`TUnitSpell.ExecuteCA` → VMT `+0xB4`) on the
  units behind the combat units, and its first step is `ValidTargetUnit` (VMT `+0x9C`). So every
  hook of both spells works in battle, and a refused target fizzles.
- Battle targeting takes its side from GetCombatInfo byte 7 (1 friendly, 2 enemy;
  `MouseDownEvent` `0x0041F5C3`). Every unit spell reports 1, so `build_demon_curse.py`'s
  `cave_info` makes Enmity report 2. Enmity cast in battle curses an enemy unit; its demons still
  appear on the world map.
- `build_spell_unit_target.py`'s `UNIT_ONLY` lists all three, so an empty hex refuses the cast. It
  now tests a 128-bit set; its two other caves are pinned so the list can grow in place.
- The tactical AI casts none of them in battle. Its spell loop (`0x00418740`) skips a spell whose
  combat info byte 7 lacks bit 2. Enmity passes that test and is then valued at 0 by
  `tcGetDamageValueEx`.

### Earth/Fire — agreed design (owner, 2026-10-25; partly built, see "as built so far")

The general rules above apply (grant, Spellcasting N+1, both Masteries, class caster families,
tower research figures 80 / 160 / 240, yin-yang glow icons previewed before writing). None of the
three is from AoWx. Inioch's Pyroclasm (AoWx Fire tier 4; `Inioch/share9/patch scripts/
patch_pyroclasm_v1.py`, `_pyroclasm*_integration.txt`, `patch_terrain_armyhooks_v1.py`) is prior
art for the volcano. It swaps medium and large mountains for the volcano art. It found that
`TArmyHS.CanChangeTerrain` vetoes a terrain change under an army, and that once that veto is lifted,
`ValidateTerrainEx 0x5578CC9C` kills units that cannot stand on the new terrain.

**Dwarven Satchels** (tier 1, unit enchantment, Enchanter): 16 mana, no upkeep, castable on one of
your units on the world map or in battle; one per unit, kept across battles until thrown.
- In battle the unit throws it by clicking Dwarven Satchels in its ability list, then a hex within
  4 (12 if the thrower also has Hurl Boulder; build_flask_range.py, 2026-12-15). A unit that
  already shoots keeps its own ranged attack.
- The throw costs what a ranged attack costs, and using it ends the enchantment.
- Throw Explosive Flask flies a steep lob like Hurl Boulders. Units in its path occasionally catch
  it, and then it bursts on them instead: the game's own interception at a lob's arc.
- Blast radius 1 (7 hexes). Every unit there is struck once, own units included: 10 ATK against
  DEF, 15 fire damage, the normal fire chance to set Burning. Walls are unharmed.
- The flask is unwieldy, after Myth's satchel charges (owner, after the build): it lands on the
  aimed hex 4 times in 10 and on each of its six neighbours once in 10. Aiming shows those chances
  as numbers on the seven hexes (40, 10, …). Both ability texts say "unwieldy"; the enchantment
  gives the damage (10/15 fire) and the flask's generated card line shows it, while the spell text
  does not.
- AI: it casts it on its strongest units that have no ranged attack and no satchel. AI units and
  auto-combat throw where the blast hits the most enemies.
- Spellbook: "Gives a unit one expendable alchemical flask which can be thrown in battle."

**Surtr's Chasm** (tier 2, world map, Ritualist): 35 mana, one-off, permanent, range 12.
- It opens a jagged line of up to 6 Chasm hexes from the cast hex. Each new hex grows from the
  last one, in a semi-random direction, and touches no other hex of this cast. The line stops early
  when no valid next hex is left.
- A valid hex is land with no unit or structure; forests, hills and roads are swallowed and lava
  counts. Water, mountains and Sky are skipped.
- Beneath each new chasm hex, Rock becomes Earth; other terrain stays.
- Castable on the Surface and the three cave levels, never the Firmament. Faery, once it exists, is
  to be allowed too. On the lowest enabled level the chasm is a bottomless pit: nothing climbs or
  flies down through it.
- The AI never casts it.
- Spellbook: "Tears a jagged chasm into the ground. Climbers can scale its edges between map levels."
- Added after the first cast (owner): water next to the new chasm drains to Dirt; a ship there is
  either destroyed or stranded (the build strands it); the cast sounds as Tremors does, louder; the
  hexes open one at a time, about 0.4 s apart.

**Mountaineering climbs chasm edges** (any Chasm hex, map-placed ones included). In the path search
these are links, as caves, teleporters and one-hex bridges are (`TMoveControl.ProcessHexagon
0x557456F8` → `TMapField.MoveExclusive` → `ExecuteExternalMove 0x55745928`). In this list C is a
chasm hex, C′ the hex beneath it, and A a land hex beside C.
- Down from A to C′, and up from C′ to A.
- Up the wall from X′ to X, where X is land beside a chasm and X′ the hex beneath X, and back down.
- The landing hex is priced with the party's own movement table, so it needs Tunneling for Earth,
  Swimming for water, and so on. It must be empty or hold the party's own side, as at a cave.
- A climb needs at least 4 movement points and uses all of them; a longer path continues next turn.
- Every moving unit needs Mountaineering, and the landing hex must suit them all. A transport carries
  its passengers, as with flying.
- The party is never shown on the chasm: it vanishes at the edge and reappears.
- The AI climbs, since it routes with the same search.
- The move is executed as cave travel; `build_fly_levels.py` already widened `ValidPath` for
  two-node vertical paths. This replaces the click-Mountaineering idea.

**Awaken Volcano** (tier 3, world map ritual, Ritualist): 40 mana, upkeep 5 from the cast until the
spreading ends, range 12 from the caster. The AI never casts it.
- Targets a 4-hex mountain, which becomes the small volcano (`Mountain\WL_VOLCS.ILB`, 140×96, 10
  frames), or a 9-hex one, which becomes the large (`WL_VOLCL.ILB`, 186×134). The game has only
  1-, 4- and 9-hex mountains; 1-hex ones are refused. The mountain's hexes turn to Wasteland.
- Lava starts after d3 turns (rolled at the cast). Then for 10 turns it spills d2 lava hexes a
  turn. Each new hex touches the volcano or this volcano's earlier lava, with a preference, less
  strict than the chasm's, for linear flow lines over a rounded pool.
- Lava forms on any land without a city or structure. Forests, hills and roads burn away and units
  are no barrier; water, ice, mountains and Sky are skipped. Snow next to new lava becomes Steppe,
  and Ice next to it becomes Water, permanently.
- Units on a hex that turns to lava:
  - Units that can stand on lava (Fire Immune, flying, floating) stay, unharmed.
  - Each other unit takes d20 fire damage, rolled per unit, through the map damage routine with
    the roll forced (`build_flight_fall.py`'s `FORCE`, 2026-10-29), so Fire Immunity, Protection
    (rounded up), Weakness, Living Flame and Mistform apply as to any fire hit; until then the cave
    halved rounding down and applied Weakness itself. It is moved to an adjacent hex it can enter. That hex is
    never lava, and must be empty or hold its own side's party with room; a friendly ship there
    takes it aboard. A party may split across several hexes.
  - A unit with no such hex dies.
- The volcano and the spell's lava carry Grip of Winter's glitter while the ritual runs. When the
  spreading ends, or the upkeep goes unpaid, the ritual ends: the lava and the volcano stay for
  good, the glitter goes and the upkeep stops.
- Spellbook: "Wakes a mountain into a volcano that spills lava over the land around it."

Left to the build, unless the owner rules otherwise:
- The order in which a shunted unit's hexes are tried (random).
- Whether "touches no other hex" in Surtr's Chasm also counts chasm hexes that were already there
  (read as: only this cast's).
- The flask's projectile and blast art, previewed first.

### Earth/Fire — as built so far (2026-10-25)

All four are built.

| script | where | what |
|---|---|---|
| `build_chasm_climb.py` | AoWEPACK `0x558B9000` | climb links at the path search's three link points, the per-unit walk's climb rule, the drain after a climb |
| `build_surtrs_chasm.py` | AoWEPACK `0x558B9800` | spell 83 (a TLevelTerrain instance): registration, validity, one-hex cursor, the chasm line |
| `build_surtrs_chasm_pfs.py` | `Spells.pfs` 93 | Level Terrain's record 28, re-numbered; book icon 159 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 159: Tremors' glyph mirrored (owner, 2026-10-25; it replaced draft D); icon 160: a satchel with a flask cut out of it (draft B, the owner's pick, redrawn at 65 % of its first size: the first was oversized); icon 161: a volcano cone with a glowing crater, one lava stream and embers (draft A, the owner's pick) |
| `build_satchels.py` | AoWEPACK `0x558BA800` | spell 84 (a TEnchantWeapon instance), the enchantment `0x4E` and the attack `0x4F` (run-time VMT copies), the AI's choice of target unit, the auto-combat throw |
| `build_satchels_tc.py` | AoWTCPCK `0x0043F000` | manual combat: the attack's category, the lob, the scatter, the 7-hex burst, the satchel used up, the AI's aim, the landing chances drawn while aiming |
| `build_satchels_pfs.py` | `Spells.pfs` 94, `Ability.pfs` 88/89 | Enchant Weapon's records 26 and 164 and Hurl Flaming Skull's 201, re-numbered, with the owner's texts; book icon 160; Hurl Boulder's sprite slots; the impact sound |
| `build_flask_sound.py` | `Sfx\Zatk\FlaskBurst.wav` | the impact sound, mixed from `Ice.WAV` and `Explod1.wav` |
| `build_battlecast_unitspells.py` | AoWTCPCK data | `SpellTypes[84] = 7` |
| `build_awaken_volcano.py` | AoWEPACK `0x558BB000` | spell 85 (a TLevelTerrain instance): target test, the mountain-to-volcano swap, the ritual record (a re-typed `TSpellWardEnchantment`) with its turn hook, save block and end hook, the lava, the units' shunts, the glitter; Surtr's Chasm's TLevelTerrain caves dispatch id 85 to it |
| `build_awaken_volcano_pfs.py` | `Spells.pfs` 95 | Level Terrain's record 28, re-numbered; Surtr's Chasm's sound; book icon 161 |
| `build_dual_sphere.py` | its `TABLE` | rows `(83, EARTH, FIRE)`, `(84, EARTH, FIRE)`, `(85, EARTH, FIRE)` |

Choices made in the build, not in the design:
- "Touches no other hex of this cast" counts only this cast's hexes, so a new line may meet a chasm
  that was already there. Each new hex is picked uniformly among the valid neighbours of the last
  one that touch no earlier hex of the line. That rule alone keeps the line from curling back.
- The cast hex must itself be valid; the cursor marks only that hex. The click gate: until 2026-11-21 a world-map click asked only TLevelTerrain's always-true VMT `+0xAC`, so a
  click on a hex the cursor marked red cast the spell anyway (and spent the mana); since then
  `build_essence_shift.py`'s gate asks the spell's own cursor test for ids 83, 85, 93, 94 and 138
  (owner's "Yes, fix it"), so such a click casts nothing.
- Climbing is a property of any Chasm hex, map-placed ones included. A climb is priced in the
  path search as the rest of the current turn (or the rest plus a whole turn when fewer than 4
  points would be left), so the path's turn markers after a climb fall where the party really
  stops. The search only considers climbing for a party whose cost table lets it onto a mountain
  (Mountaineering or Flying), then checks every mover for Mountaineering.
- The drain after a climb lives in the move transaction (`TMoveArmyTE.ExecuteMove`), not in
  `TAbstractUnit.MovedTo`: Warp Party moves armies through `MovedTo` too, and must keep its
  movement.
- The cast plays Level Terrain's effect (its `Spells.pfs` slots are copied unchanged) with Tremors'
  sound made louder (`Sfx\Zsp\SurtrQk.wav`, a soft-limited copy of `Tremors.wav`, +4.7 dB RMS;
  `build_chasm_sound.py`). Level Terrain's own sound list is empty.
- The opening is paced by the event itself: the line is planned in `Process` and stored in the
  event (its instance grown from 0x24 to 0x40 bytes), and the event's `Execute` keeps returning
  "running" while it opens one hex every 12 map frames (0.4 s at the game's 30), as an army's move
  event does. The token queue waits for it, so every peer ends in the same state.
- The drain takes Water and underground Water alike. A water hex holding an army, a structure or a
  bridge keeps its water, so a ship is stranded in a one-hex pool: `TArmyHS.CanChangeTerrain` vetoes
  a change its army cannot stand on, and the engine has no ship-on-land state to fall back to.
- The owner's first cast looked as if the chasm spread over the sea. The line refuses water by the
  hex's terrain byte at every step (`cave_vt`, then Level Terrain's own test), so what showed was
  most likely shore art next to new chasm hexes; the drain removes those shores.
- The satchel is two abilities: the enchantment E (`0x4E`, "Dwarven Satchels") and the attack F
  (`0x4F`, "Throw Explosive Flask"). E's Expand and Remove set and clear F, so F lasts exactly as
  long as E, through saves, dispel and the throw.
- Since 2026-12-15 the same `cave_sel` (the two `mov edx,0x9A` call sites in
  TEnchantWeapon.ExecuteSpell) also maps spell 143 (Spirit Sight) to enchantment 0xD1.
  `build_satchels.py` owns that shared selection; `build_spirit_sight.py` owns the spell.
- Auto-combat has no hexes: the throw strikes its target and up to two other units of the target's
  side, picked at random (P2 combat raw).
- In manual combat every standing unit on the 7 hexes is struck the way vanilla strikes a missile's
  target, with its damage icons, flinch and blood. The ground is not set alight. The satchel is
  removed when the flask lands, if the thrower still stands. The first build sent Flame Throwing's
  message `0x31012` to the seven fields instead: in the owner's first throw only the target was
  hurt, and its strikes showed nothing but a flinch.
- The AI aims as vanilla's Triple Fireball AI does: at the target unit or one of its six neighbours,
  whichever blast is worth more, own units counting against.
- With the flask armed, a click on one of your own units selects that unit (the attack's combat
  info says "enemy"); any other hex in range, empty or not, is a target.
- Extra Shots never gives the flask a second throw (`build_extrashots.py` excludes `0x4F`).
- The scatter is one synced draw (P1) in `NextStrike`, before the path is built, so a unit in the
  path can still catch the flask on its way to a scattered hex. A neighbour off the level, in
  column 0, on Border terrain or under the thrower keeps the flask on the aimed hex, and the
  numbers count that tenth on the aimed hex. Auto-combat does not scatter: a flask that lands beside
  its target still bursts on it.
- The numbers appear with the ranged path, after the first click on a hex, on the same round sign
  and in the same font as vanilla's interception chances; on a hex that also shows an interception
  sign, ours sits 12 px further right and down.
- The flask is a category-2 missile (`AbilTypes` 2, Hurl Boulder's). The category picks the flight
  sprite: category 1 (arrows, bolts, javelins) draws image slot [fx+0x20], the flight direction,
  and category 2 draws slot 0. As category 1 the flask, which has only slot 0, flew unseen (the
  owner's first test).
- The flask flies Hurl Boulder's tumbling boulder (the owner: Fire Cannon's ball read as a
  cannonball) and lands with `Sfx\Zatk\FlaskBurst.wav`: Ice Shards' shatter (`Ice.WAV`) over a
  quieter `Explod1.wav`, mixed by `build_flask_sound.py`. The throw keeps Hurl Boulder's catapult
  sound.

- The volcano is the mountain object itself with the volcano resource swapped in, as
  `TTerrainMO.ChangeTerrain` swaps resources; the object saves its resource id, so it reloads as
  a volcano. The volcano resource is the one whose covered slots match the mountain's.
- The ritual is a global-magic record, so the Magic window lists it, upkeep is charged by the
  engine's own sum, unpaid upkeep, Disjunction and the Magic window's remove end it, and saves keep
  it. It is a `TSpellWardEnchantment` re-typed to `0x56`: no vanilla code indexes anything by a
  record's type, and type 8 or above is never refused as "already active". Its state (delay, spill
  turns, every hex it owns) lives in the instance, grown from 0x24 to 0xA8 bytes, and is saved as
  one block.
- It spills on the turn the d3 delay reaches 0 and on the 9 turns after, so upkeep is paid for
  delay + 9 turns.
- "Linear flows": a land hex beside the ritual's hexes weighs 3 where it continues a lava hex in
  the direction that hex was reached, otherwise 1. The volcano's own hexes count as sources with no
  direction.
- A hex the map refuses to turn to lava (an army there still unable to stand on it) is flagged and
  spreads nothing.
- Shunted units: a joining unit needs a friendly party that is not moving, with room, on a hex the
  unit can stand on or with a transporter; a new party needs an empty hex with no owner and no
  structure that the unit can stand on. The six neighbours are tried in a synced shuffled order.
  Units leave by the engine's unit-selection transfer, as the vanilla split does, not by a move.
- Fire Weakness is tested by ability `0xB3` (`build_weakness.py`); Fire Protection and Fire
  Weakness together cancel, as in that script.
- The glitter is Freeze Water's shimmer marker (`TFrozenWaterHS`) on every hex of the ritual, owned
  by no player (`0xFF`), so it never melts; Grip of Winter's Show gate is bypassed for those
  markers only. Ending the ritual removes them. `build_firestorm_lava.py` (2026-11-05) chains its own
  Show entry in front of this one for its Desert/Lava markers; this script's `--undo` refuses until
  that one is undone.
- The cast plays Level Terrain's effect with Surtr's Chasm's louder Tremors sound.

Unproven:
- In game: neither climbing, the chasm line, a flask throw nor a volcano has run yet.
- Awaken Volcano: the swap's redraw, where the shimmer draws against the volcano sprite, shunts
  onto hexes `PlaceEx` refuses, and new parties of AI players (no AI group).
- How the AI weighs a throw against walking up to melee; its scoring ignores the scatter.
- Where the numbers sit on screen.
- What the player's view does when a pathed climb takes the selected army to another level.
- Road graphics next to a freed road hex.

#### Throw Explosive Flask takes Hurl Boulder's range (2026-12-15)

Player suggestion: "any way to make the achemical flask get hurl bolder range on units with hurl
boulder?" A unit with Hurl Boulder (0x18) throws the flask with Hurl Boulder's range instead of
the flask's own: band 3 (12 hexes) in place of band 1 (4). Everything else about the flask is
unchanged, and a unit without Hurl Boulder keeps 4. Hurl Flaming Skull (0xBF) is not included.
- `build_flask_range.py` (AoWEPACK, slot `0x558C3800`): hooks two call sites of
  `TRangedAttackAbility.GetRangeRA` (`0x5576E6C4` in `GetCombatMode`, `0x5576ED14` in
  `fcValidRoundDistance`). The cave answers for ability 0x4F when the owner is a TAbstractUnit
  whose item-aware `GetAbilityEnabled(0x18)` is true: it takes Hurl Boulder's own band through the
  registry (`TAbilityControl.GetAbility`) and its VMT +0x10C, reading the live object, so a retune
  moves the flask with it. Otherwise it tail-jumps the original getter. `GetCombatMode` is what all
  four manual-combat range gates read (CalculateRangedPath, TCAI.CheckUnit, TCAI.EvalBattle,
  SelectAbility); the second is auto-combat's closing distance. PIC, no RNG.
- Card text: `build_satchels_pfs.py` (`Ability.pfs` record 89) now says "up to 4 hexes (12 if the thrower has Hurl Boulder)". The spell and enchantment texts
  are unchanged.
- The AI satchels only units with no ranged attack, so an AI caster never gives the flask to a
  Hurl Boulder unit; a human caster can. A flask an AI already holds uses the long range too.
Launch-proved 2026-12-15 (hidden copy, fresh Wine prefix, the main window up). Unproven: neither
hooked range read, the unit's `GetAbilityEnabled` test, nor the four manual gates have been
exercised in a battle; the longer card text's fit has not been seen on screen.

### Death/Water — agreed design (owner, 2026-10-25; Lethe and Stygia built the same day)

From the owner's plan (Planned Spells: Curse of Lethe t1, Blessing of Stygia t2, Plague t3 "as
AoWx"); the rulings below are for the first two. The general rules above apply. Proposed figures
the owner did not change are marked (proposed).

**Curse of Lethe** (tier 1, battle, Evoker): range 8, radius 2 (19 hexes; radius 1 until the owner
asked for a larger area, 2026-11-03), 12 mana (proposed).
- Every unit in the area makes a Resistance check against sleep, at power 10 as against any
  elemental status. Elves and Dark Elves get +4 on it. Own units in the area are affected too.
- Never affected: Magic Immunity, Undead, war machines.
- Asleep: a new status, a copy of Stunned (as Petrified is): the unit cannot act or retaliate and
  has Stunned's −4 Defence. It lasts 4 of the unit's own combat turns (duration mode 2), and any
  damage that lands wakes it.
- Auto-combat: the target and up to two other units (proposed). The AI casts it when at least two
  more enemies than own units would be caught (proposed). Sleepers show Stunned's overhead
  animation (proposed).

**Blessing of Stygia** (tier 2, world-map global enchantment, Ritualist): 30 mana, upkeep 5
(proposed).
- At the start of each turn of the caster or an ally, each of that player's units that stands on
  Water or underground Water, or beside it, on the world map gains the status Blessing of Stygia:
  Physical Protection until that unit's next turn starts (duration mode 1, one day). Ice does not
  count. Water on battle maps plays no part (owner, 2026-10-25). A unit that already has Physical
  Protection gains nothing from it.
- While it lasts, every water hex on the map has a purple-black tint, seen by every player.
- It ends when its upkeep goes unpaid or Disjunction takes it; statuses already given run out.
- The tint: water only slightly darker and purpler than normal, surface and cave water alike (owner,
  2026-10-25, after rejecting three stronger and three medium drafts).

### Death/Water — as built (2026-10-25)

| script | where | what |
|---|---|---|
| `build_lethe.py` | AoWEPACK `0x558BD000` | spell 86 (a TEntangle instance: its single-target status CA and Resistance roll) with a VMT copy for the sleep filter, roll, AI values and auto-combat gate; the status Asleep `0x50` (a TStunnedAbility instance, VMT copy: 5 ticks); its grant in `TEntangleSpellCA.Execute`, being locked, the unit-panel icon, waking on damage, and its removal by Remedy and Dispel Magic |
| `build_lethe_tc.py` | AoWTCPCK `0x0043D000` | the battle map: Geyser's class (`SpellTypes[86]=0x1E`), the class aliases, the 19-hex preview and AI area search (Sacrificial Flame's cases), the AI gate, the landing that applies the spell's CA to each unit on the 19 hexes |
| `build_lethe_pfs.py` | `Spells.pfs` 96, `Ability.pfs` 90 | Geyser's record 128 re-numbered (its burst and sounds), icon 162; Asleep from Stunned's record 102 (its dazed-stars frames) |
| `build_ankh_battlefield.py` | AoWTCPCK `0x0043C400` | the battlefield status-icon list gains `0x50` (16 entries) |
| `build_blessing_stygia.py` | AoWEPACK `0x558BD800` | spell 87 (a TSpellWard instance) whose record is a re-typed `TSpellWardEnchantment` (type `0x57`), one per caster; the day status `0x51`; the turn grant in `TAbstractUnit.NewTurnDone`; Physical Protection through `GetAbProtectionTypesAll` |
| `build_blessing_stygia_pfs.py` | `Spells.pfs` 97, `Ability.pfs` 91 | Astral Ward's record 75 re-numbered, icon 163; the status from Nature's Blessing's record 109 |
| `build_stygia_tint.py` | `Waterhex.ILB` + `_Waterhex.ILB` ids 224–307, AoWEPACK `0x558BE000` | the tinted twins and the entry exchange around the world map's two scene draws |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icons 162 (a crescent moon over waves, mirrored 2026-10-26 so the moon sits off the glow's yin-yang border) and 163 (a goblet over waves), the owner's picks; the Water disc is icon 115's |
| `build_dual_sphere.py` | its `TABLE` | rows `(86, DEATH, WATER)`, `(87, DEATH, WATER)` |

Choices made in the build, not in the design:
- Curse of Lethe rides Geyser's battle class as Pillar of Banefire does: Geyser's burst and spray at
  the target hex, no target unit, so no knock-back. Its landing applies the spell's own action to
  each unit on the 19 hexes, both sides; walls, terrain and structures are never touched.
- Radius 2 (2026-11-03) follows vanilla Sacrificial Flame, the only original 19-hex spell the battle
  AI casts: the preview is its 19-hex outline (Ooze's too), and the AI scores 19 hexes around the
  target and around each centre within 2 of it, as for Sacrificial Flame. Auto-combat keeps 2 extra
  targets: vanilla does not tie that count to the area (Mind Decay at 7 hexes and Sacrificial Flame
  at 19 both have 3, Ooze at 19 has 1).
- Each sleeper counts its 4 turns on its own side's turns, whichever side cast it.
- The roll is HitRole(10 − (RES + 4 for Elves and Dark Elves)) = 100 − 5·RES' %, clamped 10–90.
  Undead means Turn Undead's test: the Undead race or the Animated ability.
- The AI rule "at least two more enemies than own units" counts units that can sleep on the 19 hexes
  around its chosen centre. Auto-combat casts it only when at least two enemies can sleep; its two
  extra targets come from the target's side, and an immune pick fizzles.
- The blow that wakes a sleeper gets no retaliation that round: who can retaliate is fixed when the
  round starts.
- Remedy and Dispel Magic remove Asleep, Dispel Magic without a roll, as for Petrified (owner,
  2026-10-25, after the build).
- Blessing of Stygia: one per caster ("is already active" otherwise). The AI never casts it.
- The status lasts until the unit's own next turn start and is renewed then while the unit is by
  water. It is not an enchantment, so Dispel Magic and Remedy do not remove it. A unit with
  Physical Protection already gets no status.
- The tint keeps no state of its own: every frame reads whether a Blessing of Stygia record is
  active, so loads and endings need nothing. The minimap stays blue; the animated glints and the
  ice and cave-water edges against Sky or Chasm are not tinted.

- Fixed 2026-10-26: Curse of Lethe's auto-combat value override (VMT +0x98) read its out record from
  the wall-situation argument, a write to address 0 or 1 once auto-combat weighed it against a unit that
  cannot sleep; it now reads [esp+4] (Taint the Flame and Mist had the same slip, fixed with it).

Unproven:
- In game: neither spell has been cast yet; the tint has not been seen.
- Whether the half-size image files ever draw the map.

### Air/Water — agreed design (owner, 2026-10-26; built the same day)

From the owner's plan (Planned Spells: Mistform t1, Mist t2, Static Shield t3). The general rules
above apply. Figures marked (proposed) are mine.

**Mistform** (tier 1, unit enchantment, Enchanter): 12 mana, upkeep 1, research 80. Cast on your
unit on the world map or in battle.
- The unit has Floating while enchanted.
- The next damage that lands on it, in battle or on the world map (storms, map fire, holy ground and
  the like), does nothing to it and ends Mistform instead. A miss, or a hit absorbed to nothing,
  does not use it up. The absorbed blow carries no effects either (poison, burning, freezing,
  stuns).
- A unit that loses Mistform that way over water, chasm or sky falls as when Wind Walking is
  dispelled there.

**Mist** (tier 2, battle, Evoker): 15 mana, research 160. For the rest of the battle (proposed),
every enemy unit without True Seeing sees 3 hexes less in combat, at least 1. It is line of sight
only: the battle AI sees everything and auto-resolve has no sight, so against the AI it changes
nothing (owner's ruling).

**Static Shield** (tier 3, unit enchantment, Enchanter): 45 mana, upkeep 5, research 240. Cast on
your unit on the world map or in battle.
- The unit has Lightning Immunity while enchanted.
- Each melee strike that lands on it, retaliation included, lets it stun the striker: the striker
  resists at power 10, as against a lightning stun (Lightning Protection +4, Lightning Weakness −4,
  Lightning Immunity never stunned). Ranged attacks and spells do not trigger it.
- The stun lasts as a lightning stun does: a striker stunned in its own turn loses its remaining
  strikes and its retaliations until its next turn; one stunned in the holder's turn (a retaliation)
  also loses its next turn.

### Air/Water — as built (2026-10-26)

| script | where | what |
|---|---|---|
| `build_airwater_ench.py` | AoWEPACK `0x558BE400`, BSS `0x558FAD24`–`0x558FAD3F` | spells 88 and 90 (TWindWalking instances) and their enchantments `0x54` (a TWindWalkingEnchantment instance) and `0x55` (a TUnitEnchantmentAbility instance); Floating and Lightning Immunity through the move and immunity aggregators and `GetAbilityEnabled`; Mistform's absorb in combat damage, self-destruct and world-map damage; the absorbed blow's effects dropped; the terrain check deferred to the army's next validation |
| `build_staticshield.py` | AoWEPACK `0x558BEC00` | the stun: `TStrikeCA`'s Generate, Execute and ReadWrite VMT slots |
| `build_mist.py` | AoWEPACK `0x558BF400` | spell 89 (a TDeathRay instance, Taint the Flame's recipe) with a VMT copy worth nothing to either AI and never queued by auto-resolve |
| `build_mist_tc.py` | AoWTCPCK `0x0043CC40` (entry pinned) | High Prayer's instant class (`SpellTypes[89]=0x25`); the cast marks the enemy side in `TTacticalCombat+0x4D`; the sparkle loop keeps misted units, the aura loop none; the sight cut |
| `build_tactical_los.py` | its `csight` routine | calls Mist's entry while it starts with E9 |
| `build_airwater_pfs.py` | `Spells.pfs` 98–100, `Ability.pfs` 94–95 | Wind Walking's record 53 (Mistform, Static Shield) and High Prayer's record 112 (Mist) re-numbered, icons 164–166; the enchantments from Wind Walking's enchantment record 175 |
| `build_battlecast_unitspells.py`, `build_spell_unit_target.py` | AoWTCPCK | 88 and 90 castable in battle on a unit |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icons 164 (the Holy Champion knight with five curls), 165 (five mist lines), 166 (AoW2's Static Shield flipped), the owner's picks; the Air disc is icon 0's |
| `build_dual_sphere.py` | its `TABLE` | rows `(88, AIR, WATER)`, `(89, AIR, WATER)`, `(90, AIR, WATER)` |

Choices made in the build, not in the design:
- Enchantment levels: Mistform 2, Static Shield 4. Every dual enchantment's level is its equivalent
  single tier, dual tier + 1, as Dwarven Satchels (2) and Enmity of Nine Hells (4) (owner,
  2026-10-26). Dispel's chance is strength + 50 − 10 × level, clamped 10–90 %.
- The world-map AI casts Static Shield (owner, 2026-10-26): AI weight 225, Bless's and Dark Gift's,
  on the highest-level unit of the caster's army that is no war machine. It never casts Mistform or
  Mist, and the battle AI casts no friendly unit spell.
- A unit already holding the enchantment cannot be given it again. Wind Walking and Mistform can be
  cast on each other's units (owner, 2026-10-26), so a unit can float on after Mistform absorbs a
  hit: Wind Walking's own test asks for native Floating only.
- Static Shield: a war machine that strikes the holder catches fire instead of being stunned, as
  with any lightning stun (`build_lightning_ignites.py`). A killing blow on the holder still
  stuns. A striker already stunned is not rolled again. A Round Attack sweep goes on after the
  stun, as with a lightning stun. A blow Mistform absorbs still counts as landed.
- Mist: a second cast in the same battle changes nothing but costs its mana. Its sparkles on the
  misted units are Particle.ILB's pale glows.
- The fall after an absorb over water happens at the army's next validation: right after the
  damage on the world map; after a battle, at the first army move or map damage anywhere once the
  battle is gone. Since 2026-12-07 nothing drains during `DestroyCombat` (`cave_hold`), and
  `build_flight_fall.py` no longer re-checks an attacker that won, so a winner is judged on the hex
  it moves into. Before, <git-name>'s Queen Tulthera (2026-12-07, Seshedut) won from a water hex with
  Mistform spent and drowned on that hex instead of standing on the shipyard she took.

Unproven:
- In game: none of the three has been cast yet.
- Mist's instant effect with no auras to land; the misted view in a multiplayer battle.
- The fall's timing after a battle fought over water.

### Entangle to Life/Earth, Weight of the World — agreed design (owner, 2026-10-26; built the same day)

**Entangle** leaves Earth (tier 2) for Life/Earth dual tier 1, its behaviour and numbers unchanged
(the owner's plan: "as present"). As a dual spell it is granted, never researched; research 80 only
prices Wizard's Tower offers.

**Weight of the World** (Earth tier 2, battle; AoWx's Gravity Well, an Earth/Air tier-3 spell, made a
pure Earth spell and renamed by the owner): 10 mana, research 80. It takes Entangle's place in Earth.
- Cast at a hex within 8. Every unit within 6 hexes of it (AoE 6, up to 127 hexes), friend and foe
  alike, takes one strike: 14 ATK / 4 DMG Physical, +50 % damage against Flying, Floating (Mistform
  included) and Wind Walking units. Walls, gates and structures are untouched.
- The area stays for the rest of the battle. Inside it every unit's movement costs double, and
  Flying, Floating and Wind Walking units are grounded while they are in it: they walk, and ground
  units and Tremors can hit them. Overlapping areas do not stack.
- An animation of slow-moving force lines, moving inwards and fading, marks the area.
- The battle AI casts it when the enemy units in the area outweigh its own; auto-combat strikes
  enemy units only.
- The cast itself is a faint glow, no debris: it is energy manipulation (owner).

### Entangle to Life/Earth, Weight of the World — as built (2026-10-26)

| script | where | what |
|---|---|---|
| `build_entangle_dual_pfs.py` | `Spells.pfs` 121 | Entangle: sphere 7, tier 1, research 80, icon 167 (its own glyph on the Life/Earth glow) |
| `build_wotw.py` | AoWEPACK `0x558C0000` | spell 91 (a TTremors instance) with a VMT copy: DMG 6 instead of 4 against natural flyers in the roll and both AI values |
| `build_wotw_tc.py` | AoWTCPCK `0x00444000` | Geyser's battle class, the landing (one strike per unit within 6, the caster last; then the field mark), the AI (EvalArea to radius 6), the 127-hex preview, no spray |
| `build_wotw_field.py` | AoWEPACK `0x558C1000` | doubled field-hex costs in every route search; the walker-table flag |
| `build_wotw_field_tc.py` | AoWTCPCK `0x00445000` | doubled step costs in player and AI paths; grounding (flyer tests, the movement table, Tremors) |
| `build_wotw_anim.py` | AoWTCPCK `0x00446000` | the amber contour animation |
| `build_wotw_pfs.py` | `Spells.pfs` 101 | Geyser's record 128 re-numbered, Particle.ILB glows for the cast, MAGICC01 + TREMORS sounds, icon 168 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icons 167 (Entangle, Life/Earth) and 168 (wings pressed down to the ground, Earth) |
| `build_dual_sphere.py` | its `TABLE` | row `(111, LIFE, EARTH)` |

Choices made in the build, not in the design:
- +50 % is DMG 4 -> 6 for the roll (damage is rolled up to DMG). Airborne means the unit's own
  Flying, Floating (Mistform counts) or Wind Walking, so a flyer already grounded by a field still
  takes it.
- Auto-combat: vanilla's extra-target rule with 0x7F extras -- the target and every eligible unit on
  its side.
- The field is marked after every strike has landed. Grounding is decided where a unit stands when it
  moves: a grounded flyer walks its whole move (terrain costs, walls, zone of control, free swings,
  melee from ground units, Tremors); a flyer starting outside flies and pays double on field hexes. A
  flyer over water, chasm or lava inside a field is not grounded there, so it is never stranded.
- Doubling applies to a hex's terrain cost, not to the zone-of-control surcharge; Skirmisher's flat
  attack cost is not a hex and stays.
- The animation: four contours per field, 4 s from edge to centre, phase from the centre so fields
  drift apart; drawn under units and covered by the fog of war.

Unproven:
- In game: nothing cast yet; the AI's cost of 7 x 127 hex evaluations per aimed unit; the cast's
  glow placement; the sound list's layout (copied from Geyser's two-cue list).

### Earth/Air: Meteor Storm — agreed design (owner, 2026-10-26; built the same day)

From the owner's plan ("2-turn delay to its arrival, strategic storm spell, physical damage").
**Meteor Storm** (Earth/Air tier 2, world map): 60 mana, research 160.
- Cast like the storms: a target hex, the storms' range and their map-level rule (surface and
  Firmament).
- The meteors land at the start of the caster's second turn after the cast: one strike of 16 ATK /
  20 DMG Physical on every unit within 4 hexes, as every storm strikes.
- Nothing shows on the map until then. When it is cast, every player's event log reads "A Meteor
  Storm has been summoned!".
- Only the caster's defeat stops it: it is no global spell, so Disjunction and the Magic window cannot
  reach it.
- The AI casts it as it casts the other storms, at armies inside the area now.
- At impact: twelve meteors fall from the upper left and burst across the area, then a large one near
  the centre.

### Earth/Air: Meteor Storm — as built (2026-10-26)

| script | where | what |
|---|---|---|
| `build_meteor_storm.py` | AoWEPACK `0x558C2000`, BSS `0x558FAED4` | spell 92 (a TFireStormSpell instance) on storm type 0, vanilla's unused Blast Storm slot (physical, 16/20; AI estimate 8/10; "Meteor Storm" in the army event log); the cast through a bare TBlastStorm, whose own VMT is free; the marker: a TFrozenWaterHS VMT copy registered as ClassID `0x2E001`, which counts down at its owner's turn start, strikes and draws the impact |
| `build_meteor_storm_pfs.py` | `Spells.pfs` 102 | Fire Storm's record 13 re-numbered; MAGICC01 (cast, the caster's seat only) + BLAST (impact) sounds; slot 0 the impact chain; icon 169 |
| `build_meteor_fx.py` | `Images\Effects\METEOR.ILB` (new) | the falling meteors, 8 frames each at two sizes, additive like the bursts (Destr, ExplBig) |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 169, three meteors falling (the owner's pick, B of three) |
| `build_dual_sphere.py` | its `TABLE` | row `(92, EARTH, AIR)` |

Choices made in the build, not in the design:
- The storm tail is vanilla's: the x4 damage rule for a unit with Sailing or a swimmer on a hex its
  other movement types cannot enter (flyers are not tested; `04-spells-modded.md`), half
  damage under Physical Protection, no strike on an army under a magic shield.
- The marker sits on the target hex; terrain changes there do not remove it. It is freed at the
  owner's turn after the impact, once the animation has played. A defeated caster's marker stays,
  unseen and inert.
- The impact animation is drawn by the marker itself (TImageSequenceList.Show at the frame counted
  from the impact), so it plays wherever the target hex is on screen, under the fog of war. It runs
  69 map frames.

Unproven:
- In game: nothing cast yet; the animation's speed (the map's frame rate was not measured); loading a
  save with a pending storm.

### Imbue Altar and Imbue Spring — agreed design (owner, 2026-10-26; built the same day)

From the owner's plan: Death/Earth tier 2 "Ritual: places a Bloodlust Altar on the map" and
Life/Earth tier 2 "Ritual: places a Sacred Spring on the map" -- the game's own Blood Shrine and
Spring of Life (the spring that gives Nature's Blessing).
- Both: 60 mana, Ritualist, cast at a hex as Surtr's Chasm is; the structure is placed there.
- The structure is neutral and works as a map-placed one: every army that enters it is blessed,
  enemies included.
- The Spring of Life is never placed on Snow or Wasteland, where it would not bless.

### Imbue Altar and Imbue Spring — as built (2026-10-26)

| script | where | what |
|---|---|---|
| `build_imbue.py` | AoWEPACK `0x558C3000` (entries pinned) | spells 93 and 94 (TLevelTerrain instances), registered on Watcher's `call RegisterSpell`; the target test (construction's site rules over the structure's footprint) and the cast (clear the footprint, then the resource's PlaceResourceUser) |
| `build_surtrs_chasm.py` | its TLevelTerrain caves | ids 93 and 94 sent to `build_imbue.py`'s entries, with the one-hex cursor |
| `build_imbue_pfs.py` | `Spells.pfs` 103–104 | Level Terrain's record 28 re-numbered; Magic.ILB's red burst (altar) and green sparkle (spring) for the cast; ENCHP02, the structures' own blessing sound; icons 170 and 171 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icons 170 (the horned Blood Shrine, Death/Earth) and 171 (a willow over a pool, Life/Earth), the owner's picks |
| `build_dual_sphere.py` | its `TABLE` | rows `(93, DEATH, EARTH)`, `(94, LIFE, EARTH)` |

Choices made in the build, not in the design:
- The click gate: until 2026-11-21 a world-map click asked only TLevelTerrain's always-true VMT `+0xAC`, so a
  click on a hex the cursor marked red cast the spell anyway (and spent the mana); since then
  `build_essence_shift.py`'s gate asks the spell's own cursor test for ids 83, 85, 93, 94 and 138
  (owner's "Yes, fix it"), so such a click casts nothing.
- The structures are found at cast time in the set's resource list by class (TBloodShrineResource
  `0x20131`, TSpringOfLifeResource `0x20101`); the Release set holds one of each.
- The site follows engineers' construction rules on every footprint hex (Grass, Desert, Snow, Steppe,
  Wasteland or Dirt; no mountain, no structure, nobody's hex) and Level Terrain's own (no army, no
  structure on the target). Forests and decorations on the footprint are cleared, as construction
  clears them.

Unproven:
- In game: nothing cast yet; the cast effect's position (Magic.ILB's canvas offsets measured, not
  seen); that an army stepping onto a ritual-placed structure is blessed as on a map-placed one.

### Air/Fire: Blazing Moon — agreed design (owner, 2026-10-27)

From the owner's plan (Air/Fire tier 3: "Causes the Moon to shine almost as brightly as the sun,
gradually turning the lands to desert and granting females +4 Dam"; AoWx's Drought).
**Blazing Moon** (Air/Fire tier 3, world-map global enchantment): 80 mana, upkeep 20.
- Each turn while it lasts, on the Surface and the Firmament, every hex rolls on its own: Snow 10 %
  to Grass; Grass and Dirt 10 % to Steppe; Steppe 10 % to Desert; Wasteland 5 % to Desert; Ice 25 %
  to Water. Water, lava and the other levels are untouched. The land stays changed after the spell
  ends.
- Every female unit and hero on the map, every player's, has +4 DAM.
- While it lasts the Surface and Firmament views have a warm light, seen by every player: red ×1.11,
  green ×0.98, blue ×0.78 (option F of six).
- It ends when its upkeep goes unpaid, Disjunction takes it or its caster removes it in the Magic
  window.
- Proposed: Ritualist; one per caster; the hexes roll once a day however many Blazing Moons are
  active; a hex the map refuses (an army that cannot stand on the new terrain) keeps its terrain that
  turn; the AI never casts it.

### Air/Fire: Blazing Moon — as built (2026-10-27)

| script | where | what |
|---|---|---|
| `build_blazing_moon.py` | AoWEPACK `0x558C5000`, BSS `0x558FAED8`–`0x558FAEDF` | spell 95 (a TSpellWard instance, registered on Water Mastery's `call RegisterSpell`) whose record is a re-typed `TSpellWardEnchantment` (type `0x58`), one per caster; the daily drying in the record's MsgProc; +4 DAM in `TUnit.GetDamage` and `THero.GetDamage` before their clamps; the warm light over the drawn map frame |
| `build_blazing_moon_pfs.py` | `Spells.pfs` 105 | Astral Ward's record 75 re-numbered (its cast effect and sound), Ritualist, icon 172 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 172, a full moon with three craters ringed by twelve sun rays (the owner's pick, A of three) |
| `build_dual_sphere.py` | its `TABLE` | row `(95, AIR, FIRE)` |

Choices made in the build, not in the design:
- The day's rolls run at the turn start of the caster of the first active Blazing Moon in the global
  magic list, after upkeep, field by field in row order (one synced roll per eligible hex). A level
  the map lacks is skipped.
- Forests and other terrain objects on a changed hex re-skin to the new terrain or remove themselves,
  as under any terrain change; roads and rivers stay.
- The +4 is added when DAM is read, not cached, so it starts and ends with the spell with nothing to
  refresh. It still meets each getter's clamp (units 2–60, heroes 2–40).
- The light is applied to the finished map frame after armies are drawn and before fog, the grid
  and the selection markers, through a 64K colour table built on first use (RGB565 or RGB555; other
  screen formats are left alone).
- Chained in front of Blessing of Stygia's create and CanActivate caves and Awaken Volcano's message
  cave; those scripts accept the chain as their applied state and refuse `--apply`/`--undo` while it
  is in place.

Unproven:
- In game: nothing cast yet; how the light looks; how long a day's drying takes on a large map;
  forests' re-skins.

### Life/Air: Spectral Wings — agreed design (owner, 2026-10-27)

From the owner's plan (Life/Air tier 3: "Enchantment: Physical Weakness and Flying"; AoWx's Angel
Wings, which the owner's version strips to these two; the plan's "Size-cost" note is dropped).
**Spectral Wings** (Life/Air tier 3, unit enchantment): 50 mana, upkeep 5, cast on the world map or
in battle on one of your own units that cannot fly.
- The unit has Flying while enchanted.
- It has Physical Weakness: physical hits on it do ×1.5, rounded up, as the other Weaknesses do;
  Physical Protection cancels it.
- The AI never casts it.
- With it, Embrittled is cut from ×2 to ×1.5 (owner, 2026-10-27).

### Life/Air: Spectral Wings — as built (2026-10-27)

| script | where | what |
|---|---|---|
| `build_airwater_ench.py` | AoWEPACK `0x558BE400` (re-laid out) | spell 96 (a TWindWalking instance) and enchantment `0x97` (a TWindWalkingEnchantment instance), beside Mistform and Static Shield; the target test; Flying through `GetAbMoveTypesAll`'s Wind Walking query; the query widening (Flying and Embrittled answer for `0x97`); the world-map physical ×1.5 |
| `build_embrittle.py` | its `cave_dmg` | ×1.5 instead of ×2; Physical Protection still cancels exactly |
| `build_airwater_pfs.py` | `Spells.pfs` 106, `Ability.pfs` 161 | Wind Walking's records re-numbered; Enchanter; icon 173 |
| `build_battlecast_unitspells.py`, `build_spell_unit_target.py` | AoWTCPCK | castable in battle, on a unit only |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 173, spread wings with a pale quill down each feather (the owner's pick, B of three) |
| `build_dual_sphere.py` | its `TABLE` | row `(96, LIFE, AIR)` |

Choices made in the build, not in the design:
- "Cannot fly" refuses Flying (natural, or these wings) and Wind Walking; a floater (Mistform included)
  may take the wings.
- A winged unit counts as a flyer for every Flying test (Weight of the World's +50 % and its grounding
  included) and as Embrittled for damage; Embrittle cast on it is refused as already applied.
- The physical ×1.5 also applies on the world map (Meteor Storm and other physical map damage), where
  Embrittled never lasts.
- Ability `0x97` was a nil registry slot no binary used as a constant; the launch proved it free.
- Embrittle's texts in `Spells.pfs` 119 and `Ability.pfs` 188 were edited in place for ×1.5.

Unproven:
- In game: nothing cast yet; flight gained and lost mid-battle; the fall when the wings end over water.

### Healing Showers, Ooze, Disease Cloud, Pestilence to dual tiers — as built (owner, 2026-10-29)

Owner: "They're just being reassigned": each keeps its behaviour, numbers and mana, and its tier.

| spell | was | now |
|---|---|---|
| Healing Showers (73) | Water tier 1 | Life/Water tier 1 |
| Ooze (124) | Water tier 1 | Earth/Water tier 1 |
| Disease Cloud (104) | Death tier 2 | Death/Air tier 2 |
| Pestilence (9) | Death tier 3 | Death/Air tier 3 |
| Healing Water (55), 2026-11-03 | Water tier 3 | Life/Water tier 3 |

| script | where | what |
|---|---|---|
| `build_dual_moves_pfs.py` | `Spells.pfs` 83, 134, 114, 19, 65 | sphere 7, the tier kept, research 80 / 80 / 160 / 240 / 240 (the dual tier figures), icons 175-178, 180 |
| `build_dual_sphere.py` | its `TABLE` and `MOVED` | rows `(73, LIFE, WATER)`, `(124, EARTH, WATER)`, `(104, DEATH, AIR)`, `(9, DEATH, AIR)`, `(55, LIFE, WATER)`; research already aimed at one moves to Water I, Death II, Death III or Water III |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icons 175-178 and 180: each spell's vanilla glyph cut to the glyph box (Entangle's recipe) on its pair's glow |
| `manual_data.json` | the `Water` and `Life/Water` blocks | the manual's card, moved with `"state": "moved"` |

⚠ `spell_icons.walk` returns entries in FILE order, and icon ids are not dense (the live file has 135
entries): key them by id (`{t["id"]: …}`) before looking one up, as `apply_twin` does. Indexing the list
by icon id reads another icon.

Consequences of the dual rule, not choices of this build: the four are granted at turn start once tier
N of both spheres is known, never researched; units need Spellcasting tier + 1 to cast them; both
spheres' Mastery prices apply. Players who already know a spell keep it. Water tier 1, Death tier 2
and Death tier 3 each keep three or more spells.
Unproven: in game, nothing checked beyond the launch.

### Vafur Flames — agreed design (owner, 2026-10-29)

Named for the flickering fire of the Norse sagas that rings the Valkyrie's mountaintop.
**Vafur Flames** (Fire tier 2, battle): 7 mana.
- A wall of fire one hex thick: a jagged line of up to 6 hexes from the target hex, spreading as
  Surtr's Chasm does (each new hex a valid neighbour of the last that touches no other hex of the
  cast; it stops early). Fire, not a terrain change, drawn with the flames Fire Barrier shows on the
  world map.
- Valid hexes: open ground, with or without units on them.
- The flames strike 10/5 fire (ATK 10, DMG 5) through the generic damage handlers, so Fire Immunity
  and Fire Protection apply, with the fire strike's chance to set Burning. Struck: units in a hex
  when it ignites, any unit that steps in, units standing in it at turn start.
- After 2 rounds each flame has a 25 % chance to go out, each round.
- Units cross normally, at the cost of the strike (vanilla fire adds no movement cost).
- Not cast in auto-combat; the battle AI never casts it.

### Vafur Flames — as built (2026-10-29)

| script | where | what |
|---|---|---|
| `build_vafur_flames.py` | AoWEPACK `0x558C8800` | spell 97 (a TDeathRay instance): mana 7, research 80, sphere 5, tier 2, Evoker, ATK 10 / DMG 5 fire, range 8; a VMT copy with both AI values 0 and no auto-combat command (Mist's recipe) |
| `build_vafur_flames_tc.py` | AoWTCPCK `0x00449000` | Geyser's battle class with no target and no spray; the landing plans the line, places the flames (TCombatFire objects marked in their padding) and strikes the units on them; the flames' turn start (extinguish roll, strike); the strike on entry; FIRESM / FIRELG drawing |
| `build_vafur_flames_pfs.py` | `Spells.pfs` 107 | Geyser's record 128 re-numbered, FIRELG frames for the cast, FIRESTRT for both sound cues, icon 174 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 174: Call Flames' flame (icon 72's glyph without the figure) at 62 %, three times, each 3 rows lower than the one on its left, on the Fire disc (the owner's pick of nine drafts) |
| `build_spell_unit_target.py` | its `pred` | the cursor and the click refuse an empty target hex that is not open ground |

Choices made in the build, not in the design:
- Open ground: the Walking move table allows the hex's terrain and overlay, and the hex holds no
  fire, standing wall, gate, structure or obstacle. The line starts at the target hex; a cast at an
  enemy standing where a walker could not (a flyer over water) forms nothing.
- Turn start is the start of the caster's side's turn, as vanilla fire acts on its lighter's turn, so
  every unit gets a turn to leave a flame before it burns again.
- After 2 rounds: from the caster's third turn after the cast each flame rolls 25 % before it strikes;
  one that goes out does not strike.
- Friend and foe alike, the caster last, as Weight of the World does. A unit stepping into a flame is
  struck after the step, without the hurt pose; one killed by it ends its move, as a free swing's
  victim does.
- Range 8, the project's battle-spell range. Ooze puts the flames out. The battle AI's paths avoid
  them as they avoid vanilla fire (+20; +10 with Fire Protection, 0 with Fire Immunity).
- The flames alternate small and large fire by hex parity; Fire Barrier picks at random.
- The combat image list ([HSSet+0x94]) is the 71-sequence list at the end of `Release.hss`, indexed
  from 0: 23 is `EFFECTS\FIRESM.ILB`, 24 `FIRELG.ILB`, 60 (vanilla fire's) `FIRESM2.ILB`. Ooze's
  25-27 and THouse's 50 confirm the numbering.

Unproven:
- In game: nothing cast yet; where the fire frames and the cast's flare sit on a combat hex (anchored
  by reasoning from the combat list's offsets); a flame's strike killing a unit mid-walk.

### Death/Earth: Cracks Call — agreed design (owner, 2026-11-03)

From the owner's plan (Death/Earth tier 3: "Combat: Irresistible attack except vs
flying/floating/physimm units"), with the damage re-set to 15 + d15 (the plan said 2d20).
**Cracks Call** (Death/Earth tier 3, battle): 9 mana, range 8, one enemy unit, 15 + d15 physical
damage with no roll to hit. Flying, floating and physically immune units are unaffected. Icon: draft
A of three (two heaved slabs, the glow through the gap, rocks thrown up); cast effect: the drafted
fissure (crack opens, brown dust and clods burst out, crack fades).

### Death/Earth: Cracks Call — as built (2026-11-03)

| script | where | what |
|---|---|---|
| `build_cracks_call.py` | AoWEPACK `0x558D3000`, BSS `0x558FAEF6` | spell 99 (a TDeathRay instance, registered at Ooze's `call RegisterSpell` `0x557FA7B5`) with a VMT copy: CreateCA sets FORCE_X around the strike; GetCombatDamageValue, its Ex and fcGetDamageValueEx are 0 for a refused target; `0x55726AC8`, ExecuteDamageRoleEx's core roll, returns 16 + RandInt(15) while FORCE_X is set (0 for a refused target) |
| `build_cracks_call_tc.py` | AoWTCPCK `0x0044E000` | `SpellTypes[99] = 7` (Vaporize's class); the click (`0x41F648`) and the cursor (`0x41F9EC`) refuse a flying, floating, wind-walking or physically immune unit |
| `build_cracks_call_pfs.py` | `Spells.pfs` 109 | Vaporize's record 131 re-numbered: Evoker, icon 179, the CRACKS.ILB chain in slot 0, `SFX\ATTACK\EARTH.WAV` |
| `build_cracks_fx.py` | `Images\Effects\CRACKS.ILB` (new) | the fissure 0-5 and its fades 6-9, earth-brown dust 20-29 (SMOKE.ILB 40-49 recoloured), thrown clods 40-49 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 179 |
| `build_dual_sphere.py` | its `TABLE` | row `(99, DEATH, EARTH)` |
| `build_spell_unit_target.py` | its `UNIT_ONLY` | 99: an empty hex refuses the cast |

Choices made in the build, not in the design:
- "Irresistible" is the generic damage path with the core roll forced: Physical Protection halves
  (rounding up), Physical Weakness, Embrittled and Spectral Wings give x1.5, full Physical Immunity
  gives 0 without a draw. Mirror Image lets spells through; Mistform's absorb and Lucky apply.
- Refused targets answer Flying, Floating or Wind Walking through the combat object's VMT `+0xA8`,
  or carry Physical in their immunity types. In manual combat `+0xA8` is
  `build_wotw_field_tc.py`'s g_air, so a flyer grounded by Weight of the World is a valid target;
  Spectral Wings answer Flying and Mistform answers Floating (`build_airwater_ench.py`'s Q).
- ATK 100 / DMG 26 in the spell object feed only the AI's estimators (22-24 against DEF 0-60, the
  true mean 23). The combat log line reads "hits ... (90%, atk 100 vs def N)": the forced roll sets
  `build_combatlog_dll.py`'s recorded roll to -1, so it never says "CRITS" or "fumble".
- The battle AI and auto-combat cast it, at valid targets only (a refused target is valued 0).
- RNG P2 COMBAT RAW: the one draw replaces the core roll's own, after the tactical re-anchor or
  inside auto-resolve; `rng_audit.py --owners` lists it at `0x558D309A`.
- Spell ids 79-99 and 109 are now all taken; new spells take 131-511 since `SpellTypes` moved
  (`04-spells-modded.md`, "The real constraint").

Unproven:
- In game: nothing cast yet; where the fissure, dust and clods sit on the target (anchored by
  reasoning from Entangle's tentacle base, `anchor + (0, 20)`).

### Earth/Water: Insult Jormungandr — agreed design (owner, 2026-11-07)

From the owner's plan (Earth/Water tier 3: "Ritual: Disturb the slumber of the World Serpent. Its
spawn will spawn in the waters, attacking indiscriminately."), with the owner's rulings of 2026-11-07.
**Insult Jormungandr** (Earth/Water tier 3, world map, Ritualist): 200 mana, no target, no upkeep.
- Cast once: at the cast, every water hex on every map level has a 1/20 chance of raising one Sea
  Serpent. No cap.
- The serpents belong to no player and take the engine's Raid order as it is.
- The AI never casts it.

### Earth/Water: Insult Jormungandr — as built (2026-11-07)

| script | where | what |
|---|---|---|
| `build_insult_jormungandr.py` | AoWEPACK `0x558D7000` | spell 131, a TCrusade instance registered after Crusade; TCrusade's ExecuteTE slot sends id 131 to the walk: one synced Random(20) per water hex of every enabled level, and a Sea Serpent (unit 219) on each free hex that rolls 0, given the Raid order (`TArmy.SetBehavior` kind 6) |
| `build_insult_jormungandr_pfs.py` | `Spells.pfs` 141 | Crusade's record 85 re-numbered: Ritualist, icon 181, Water Mastery's cast sound `SFX\ATTACK\M_WATER.WAV` |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 181: two coils and a rearing head over waves (draft A of three, the owner's pick) |
| `build_dual_sphere.py` | its `TABLE` | row `(131, EARTH, WATER)` |

Choices made in the build, not in the design:
- Water is terrain Water (0) and underground Water (`0x0A`); bridge hexes and ice are not. Levels
  switched off in the Map Levels popup are skipped.
- A hex that rolls 0 but holds an army or a structure, or on which the serpent cannot be placed,
  raises nothing; its roll is spent.
- The cast plays Crusade's cast effect at the caster and Water Mastery's cast sound on every
  machine. Every player's event log reads "Jormungandr has been insulted!". Where the local player
  sees a serpent rise, Warp Party's flash plays on its hex, as Crusade's parties appear.
- Spellbook: "Disturbs the slumber of the World Serpent. Sea serpents rise from the waters of every
  map level and attack indiscriminately."
- The AI never casts it because TCrusade has no AI cast routine (it inherits TSpell's empty
  `AIPrefetchCastSpellActions`); vanilla's AI never casts Crusade either.
- Raid, as the engine has it: `10-ai-and-structures.md` §18. In short, a
  serpent goes each turn after the best target within 100 movement points (2½ turns of its 40) that
  the combat predictor says it beats, any player's army or city, diplomacy ignored; with none it
  stays put. A Raid party can be recruited as any independent can.
- RNG P1: the host, TCrusade.ExecuteTE, is in the SYNC list; `rng_audit.py --owners` lists the one
  site at `0x558D71B2`.

Unproven:
- In game: nothing cast yet; whether a serpent can attack a party on the shore (the engine's move
  rule, the same for every order); the independents' turn length with many Raid groups; the flash
  on water.

### Life/Air: Inspiration — agreed design (owner, 2026-11-09)

From the owner's plan (Life/Air tier 1: "Enchantment: gain +4 XP per turn, +8 for heroes").
**Inspiration** (Life/Air tier 1, unit enchantment): 10 mana, upkeep 3. The enchanted unit gains
experience at the start of each turn, as Drillmaster trickles it, but on the unit that holds it: 4
XP, 8 for a hero. Icon: draft B of three, a star in a laurel wreath.

### Life/Air: Inspiration — as built (2026-11-09)

| script | where | what |
|---|---|---|
| `build_inspiration.py` | AoWEPACK `0x558DC000` | spell 132 (a TStoneSkin instance) and enchantment `0x85` (a TUnitEnchantmentAbility instance), each with a run-time VMT copy: the spell's target test and cast, the enchantment's NewTurn (`+0xAC`) granting the XP on the owner's turn |
| `build_inspiration_pfs.py` | `Spells.pfs` 142, `Ability.pfs` 143 | Stone Skin's records 27 and 163 re-numbered: Enchanter, icon 182; spell description since 2026-11-25, and the enchantment's since 2026-11-26, the owner's "Provides the unit with +4 experience trickle, +8 on heroes." |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 182 |
| `build_dual_sphere.py` | its `TABLE` | row `(132, LIFE, AIR)` |
| `build_battlecast_unitspells.py`, `build_spell_unit_target.py` | AoWTCPCK | castable in battle, on a unit only; `UNIT_ONLY` takes ids above 127 through a compare ladder after its 128-bit set |

No hook in shared code: Stone Skin's methods (where `build_regen_spell.py`'s hooks sit) are never
reached, because the instance's VMT copy has its own `ValidTargetUnit` and `ExecuteSpell`.
`TPlayerControl.NewTurn` sends the turn message for every player and `TAbstractUnit.MsgProc` runs
each held ability's NewTurn before the unit's own, so the grant tests `CL == [unit+0x24]` and a
hero's level-up check sees the XP the same turn.

Choices made in the build, not in the design:
- Enchantment level 2 (dual tier + 1), which sets Dispel's roll; research 80 prices Wizard's Tower
  offers.
- The target test refuses a unit already holding Inspiration, a unit at the 200 XP cap and a hero
  at the map's maximum level; nothing is granted to those, as vanilla's hero trickle stops at the
  maximum level. Only `TUnit` and `THero` (`TLeader` included) gain XP.
- The world-map AI casts it through Stone Skin's AI (target score 200): the highest-level unit of
  the army that is no war machine and can still gain XP. The battle AI casts no friendly unit spell.
- Castable in battle, as every unit enchantment since 2026-10-25; the XP still arrives on the world
  map.
- Ability `0x85`: a nil registry slot, no record, no query in any of the three modules
  (`abquery.py`); the launch proved the id.

Proved: both registrations, by launching the game and the editor and reading the live registry
(name, numbers, VMT copies and their parents). No RNG.

Unproven:
- In game: nothing cast yet; the medal and level-up events from the XP.

### Death/Earth: Thousand Threads — agreed design (owner, 2026-11-15)

From the owner's plan (Death/Earth tier 1: "Combat: AoE 3 Web"), with the owner's rulings of
2026-11-15: AoE 3 is radius 3, 37 hexes; the roll is 10 against Resistance; 20 mana; the Web touch's
own graphic on the caught units. **Thousand Threads** (Death/Earth tier 1, battle, Evoker): range 8,
research 80. Every unit within 3 hexes of the target hex, on both sides, rolls 10 against Resistance
and on a failure is Webbed exactly as the Web touch leaves it (cannot act, Defence −4). Units with
Magic Immunity and units already Webbed are skipped. The computer casts it when at least two more
enemy units than its own would be caught; in auto-combat it reaches the target and up to two other
units. Same day, the owner: the Web touch's card corrected to Defence −4 (it said −2 since the
doubling; live is −4).

### Death/Earth: Thousand Threads — as built (2026-11-16)

| script | where | what |
|---|---|---|
| `build_threads.py` | AoWEPACK `0x558DD000` | spell 133, a TEntangle instance with a run-time VMT copy (Curse of Lethe's recipe): its CreateCA filters and rolls `HitRole(10 − RES)` into a TEntangleSpellCA; the hook at `0x557F8A0A` (where Lethe's hook resumes in `TEntangleSpellCA.Execute`) grants Webbed `0x61` as `TWebCA.Execute` does |
| `build_threads_tc.py` | AoWTCPCK `0x00450000` | Geyser's battle class (`SpellTypes[133] = 0x1E`) at radius 3, Weight of the World's shape: the landing over HN 0..36, the Web touch's effect on each caught unit, the AI search and the net-2 gate, the 37-hex preview, no spray |
| `build_threads_pfs.py` | `Spells.pfs` 143 | Geyser's record 128 re-numbered: Evoker, icon 183, the three cast slots on the Web touch's frames, cues ARBLOW01 (the Web touch's throw) and MAGIC02 (Entangle's cast) |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 183: an orb web (draft A of three, the owner's pick 2026-11-16) |
| `build_dual_sphere.py` | its `TABLE` | row `(133, DEATH, EARTH)` |
| `build_thaumaturgy.py`, `thaum_chain.py` | AoWEPACK `0x558DD0B1` | the caster's Thaumaturgy level adds to the 10, as for Curse of Lethe |
| `build_pfs_typos.py` | `Ability.pfs` 37 | the Web touch's card: Defense (−4) |

Choices made in the build, not in the design:
- No hook in AoWTCPCK sits on an instruction another script holds: the five are each ahead of the
  hooks `build_wotw_tc.py`, `build_lethe_tc.py`, `build_deathfire_tc.py` and
  `build_vafur_flames_tc.py` hold on the same paths, so each of those scripts can still be undone
  alone. The free instructions on these paths are nearly gone: the next Geyser-class spell will have
  to chain onto a cave.
- The look: the Geyser class draws the cast from the record's three slots at the target hex (the
  web forming, three times the throw sound), then each unit whose roll caught it gets the Web touch's
  own effect (`TAoWCombatMap.AddEffect` kind 4, ability `0x1B`, built as `TCAbTouchMoveTE.LastMove`
  builds it), and Webbed's overhead web stays while the status lasts. A unit that resists shows
  nothing. No spray particles.
- The caster is caught too when it stands in the area, as Curse of Lethe's.
- Webbed comes without a tick player of its own, as from the Web touch.
- The AI's search is Weight of the World's (the aimed unit's hex and its in-range neighbours, scored
  by EvalPath and EvalArea over 37 hexes); the owner's net-2 rule is counted at the chosen centre.

Proved: the registration, by launching the game and the editor from a copy in a throwaway Wine
prefix on a hidden display and reading the live registry from the process (name, numbers, the VMT
copy's five slots on the caves, parent TEntangle, `SpellTypes[133]`); the game loaded AoWEPACK
rebased at `0x00810000`, the editor AoWTCPCK at `0x00810000`. RNG: `rng_audit.py --owners` lists the
one synced site, `ok`.

Unproven:
- In game: nothing cast yet; the look of the web frames at the target hex and their anchor (−16,
  −32, derived from Weight of the World's measured glow anchor); the AI's casts.

### Fire/Water: Acid Storm — agreed design (owner, 2026-11-16)

From the owner's plan (Fire/Water tier 2: "Strategic storm spell with double damage against
machines"), the first spell of the pair. **Acid Storm** (Fire/Water tier 2, world map): cast at a
target as the storms are, 60 mana, research 160. Every unit in the area takes one Physical strike,
war machines double damage. No terrain change. The computer casts it as it casts the other storms.
The look: a storm's animation recoloured acid green. Icon: draft B2 (four acid drops over a gear eaten
through from the rim to the hub), its drops moved 2 px left and 1 px down (owner).

### Fire/Water: Acid Storm — as built (2026-11-16)

| script | where | what |
|---|---|---|
| `build_acid_storm.py` | AoWEPACK `0x558DE000` | spell 134, a TIceStormSpell instance with a run-time VMT copy whose CreateStorm makes a TIceStorm and swaps in a copy of its VMT: storm type 7 (new), name "Acid Storm", `EFFECTS\STORMACD.ILB`, TBlastStorm's empty terrain step. Type 7 in the type-indexed code: `StormDamageType[7]` = Physical (the alignment byte), the strike 16/10 (16/20 on a unit whose GetUnitType is 2), the AI estimate 8/5, the army event log's name |
| `build_acid_storm_fx.py` | `Images\Effects\STORMACD.ILB` (new) | Ice Storm's `Storm1.ILB` byte for byte with every pixel set to an acid yellow-green hue (saturation raised by 30 % of what is missing, value kept); additive, as Ice Storm draws |
| `build_acid_storm_pfs.py` | `Spells.pfs` 144 | Ice Storm's record 14 re-numbered: Evoker, mana 60, icon 184 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 184 |
| `build_dual_sphere.py` | its `TABLE` | row `(134, FIRE, WATER)` |

Choices made in the build, not in the design:
- The strike is Fire and Ice Storm's live 16 / 10 (20 on war machines). The storms' tail applies as
  to every storm: four times the damage for a unit with Sailing or a swimmer on a hex its other
  movement types cannot enter (flyers are not tested; `04-spells-modded.md`), half under
  Physical Protection, none under Physical Immunity, no strike on an army under a magic shield, no
  status effect.
- The area and timing are the TBlastStorm family's (Ice, Death and Divine Storm): one strike over
  radius 4 at a single frame of the animation, Ice Storm's STORMBIG.WAV; the four terrain frames
  (radius 1 to 4) do nothing.
- The AI estimate (8 / 5, half the strike, as that table holds every storm's undoubled estimate) does
  not double for machines.
- The storm keeps TIceStorm's ClassID: a storm exists only while it animates and is built by each
  peer from the cast's token event, so it is never streamed.
- No hook sits on another script's bytes: build_meteor_storm.py's type-0 retargets lie beside these.

Proved: the registration, by launching the game (AoWEPACK rebased at `0x00810000`) and the editor from a
copy in a throwaway Wine prefix on a hidden display and reading the live registry: spell 134's numbers,
its VMT copy's CreateStorm, the storm VMT copy (parent TBlastStorm, the five slots), `StormDamageType`.
No RNG of its own: TArmy.IncommingStorm's synced reseed serves it, as every storm.

Unproven:
- In game: nothing cast yet; the animation's colours over terrain; the army event log line; the AI's
  casts.

### Air/Fire: Spontaneous Combustion — agreed design (owner, 2026-11-16)

From the owner's plan (Air/Fire tier 1: "Sets all units on fire in the battle, friend or foe"), the
owner's ruling of 2026-11-16: every unit that can burn catches fire, with no roll. **Spontaneous
Combustion** (Air/Fire tier 1, battle, Evoker): no target, 12 mana, research 80. Every unit on the
field, on both sides, is set Burning as a fire hit sets it (two turns, each a roll for damage), and a
Frozen unit thaws. Not affected: units fire cannot set burning (Fire Immunity, Liquid Body), Magic
Immunity, units already Burning. The computer casts it, in battle and in auto-combat, only when more
enemy units than its own would catch fire (Taint the Flame's rule). The look: ordinary small flames
on each unit set alight. Spellbook text: "Sets every unit on the battlefield alight, friend and foe
alike." Icon: draft C of three (two soldiers cut out of a wall of flame).

### Air/Fire: Spontaneous Combustion — as built (2026-11-16)

| script | where | what |
|---|---|---|
| `build_combustion.py` | AoWEPACK `0x558DF000` | spell 135, a TEntangle instance with a run-time VMT copy (Thousand Threads' recipe): its CreateCA makes a TEntangleSpellCA flagged for each unit that can catch fire, with no roll; the hook at `0x557F8A12` (TEntangleSpellCA.Execute's `call FindID`, after Lethe's and Threads' hooks) runs `TAbstractUnit.ExecuteCombatDamageEffects` with the fire bit on the target's unit; auto-combat casts on every such unit; the value overrides and the enemy-more-than-own gate |
| `build_combustion_tc.py` | AoWTCPCK `0x00451000` | High Prayer's battle class (`SpellTypes[135] = 0x25`), as Taint the Flame: NextStrike's kind test sends 135 to High Prayer's case; the sparkle and aura loops keep every unit, either side, that can catch fire; the battle AI sends 135 to Sacred Wrath's EvalAll |
| `build_combustion_pfs.py` | `Spells.pfs` 145 | High Prayer's record 112 re-numbered: Evoker, mana 12, icon 185, the sparkles on High Prayer's own frames, the aura on `Effects\FireSm2.ILB` 0–13 (the flame Taint's was recoloured from), Call Flames' sound (FIRESTRT.WAV) |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 185: two soldiers, arms flung up, cut out of a wall of five flame tongues (draft C of three, the owner's pick 2026-11-16) |
| `build_dual_sphere.py` | its `TABLE` | row `(135, AIR, FIRE)` |

Choices made in the build, not in the design:
- "Can catch fire" is the engine's own test for a fire hit (the unit's immunity mask without the
  fire bit, and `build_liquidbody.py`'s skip), plus Magic Immunity and Burning already, the same
  test in all four places: the CA, auto-combat's loop, the two tactical loops (sparkles and flames
  play only on those units) and the AI's values.
- Burning lands through the engine's fire path (`ExpandAbility`, so the unit's stat cache is
  rebuilt), not through Mistform's absorbed-blow gate: no blow is struck. A Burning unit cast on
  again is skipped, so the two turns do not restart.
- The AI values each unit by the spell object's fields ATK 20, DMG 8, Fire, 1 shot, against
  Resistance: Burning's two ticks of 4 at power 20. The fields do nothing else (no attack is made).
- The caster is set alight too, unless it cannot burn.
- No RNG: the CA rolls nothing; Burning's own ticks roll as from any fire.
- No hook sits on another script's bytes: the five are each ahead of the hooks `build_wotw_tc.py`,
  `build_deathfire_tc.py`, `build_lethe_tc.py`, `build_mist_tc.py`, `build_vafur_flames_tc.py`
  hold on the same paths. NextStrike's spell path and CheckUnit's id switch have no hookable
  instruction left: the next spell on them chains onto a cave.
- The sparkle and flame timing fields (f20 0 and 12) are Taint's live record's; its builder,
  `build_deathfire_pfs.py`, still writes High Prayer's 3 and 5, so its dry run reads "PRESENT,
  differs" (not changed here).

Proved: the registration, by launching the game (AoWEPACK at `0x00810000`, AoWTCPCK at `0x00B50000`)
and the editor from a copy in a throwaway Wine prefix on a hidden display and reading the live
registry: spell 135's numbers and fields, its VMT copy's six slots on the caves (parent TEntangle's),
`SpellTypes[135] = 0x25`, the hook bytes.

Unproven:
- In game: nothing cast yet; the flames' anchor on each unit (Taint's); the AI's casts.

### Life/Fire: Martyr's Flame — agreed design (owner, 2026-11-17)

Named Soul Flame, then Last Ember, until the owner settled on Martyr's Flame the same day ("soul" is
overused in games).
From the owner's plan (Life/Fire tier 1: "Enchantment: Death-Summon Fire Sprite"), with the owner's
rulings of 2026-11-17: the sprite appears in battle at once and stays until the battle ends; 8 mana,
upkeep 0. **Martyr's Flame** (Life/Fire tier 1, unit enchantment, Enchanter): research 80, the tier-1
dual figure (the owner gave none). When the enchanted unit dies in a battle, it rises at once on its
hex as a Fire Sprite that fights for the same side; the sprite vanishes when the battle ends.
Spellbook text: "Enchants a unit: when it dies in battle, it rises as a Fire Sprite that
fights on until the battle ends." Icon (owner, 2026-11-17, after two rounds of drafts): one large black
flame with two eyes cut out of it and three tongues licking up each side.

### Life/Fire: Martyr's Flame — as built (2026-11-17)

| script | where | what |
|---|---|---|
| `build_martyrs_flame.py` | AoWEPACK `0x558E1000` | spell 136, a TStoneSkin instance with a VMT copy (Inspiration's recipe): ValidTargetUnit refuses a unit that already holds `0x87`, ExecuteSpell grants it; enchantment `0x87`, a TUnitEnchantmentAbility instance. The rise: `TCombatUnit.DestroyObject`'s KillUnit call `0x557257A5` -> `cave_death`, which after the death runs Recall Spirit's raise on the same object with Unitres 228 (Fire Sprite) and `0x82` Combat Resurrected, and logs "<unit> rises as a Fire Sprite (Martyr's Flame)" |
| `build_martyrs_flame_pfs.py` | `Spells.pfs` 146, `Ability.pfs` 145 | Living Flame's record 50 re-numbered (its red twinkles and fire sounds on the cast): mana 8, upkeep 0, research 80, sphere 7, tier 1, Enchanter, icon 186; the enchantment's card from Stone Skin's record 163 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 186: one large black flame with two eyes cut out and three tongues up each side (the owner's design) |
| `build_dual_sphere.py` | its `TABLE` | row `(136, LIFE, FIRE)` |
| `build_battlecast_unitspells.py` | AoWTCPCK `SpellTypes[136] = 7` | castable in battle as a single-unit spell |
| `build_spell_unit_target.py` | its `UNIT_ONLY` | an empty hex refuses the battle cast |

Choices made in the build, not in the design:
- Every unit death funnels through DestroyObject, so the rise works in manual combat, auto-combat and
  replays, on every peer, with no RNG. Nothing rises on a surrender (Surrender sets the dead bit
  itself) or from a possessor's old body (its unit is already unlinked).
- Nothing rises when the death decided the battle: ObjectDestroyed runs CheckTerminate first, and
  `cave_death` skips the raise once Terminate has set `[combat+0x34]`, so the result stands.
- The dead unit dies as usual first (a hero is lost, its enchantments go); the sprite is a new Fire
  Sprite at full HP, owned by the dead unit's player.
- In manual combat the killing blow then plays as a hit on a living unit: no corpse, and the
  unit's picture changes to the sprite.
- The dead unit stays allocated (one extra reference) so callers above DestroyObject that still hold
  it read it safely; each Martyr's Flame death leaves one killed TUnit in memory until the game exits.
- The tactical AI casts no unit spell in battle (`build_battlecast_unitspells.py`); on the world map
  the AI casts Martyr's Flame as Stone Skin, on its highest-level unit.
- The combat log prints "<unit> is slain" (`build_combatlog_endings.py`), then the rise line. The
  cast reads "spends 8 mana on Martyr's Flame" and "<unit> receives Martyr's Flame".

Proved: the registration, by launching the game (AoWEPACK at `0x00810000`, AoWTCPCK at `0x00B50000`;
main menu reached) and the editor (AoWEPACK at its link base) from a copy in a throwaway Wine prefix
on a hidden display and reading the live registry: spell 136's name and numbers, its VMT copy's two
slots on the caves (parent as Inspiration's), ability `0x87` "Martyr's Flame" with no registration
collision, the three hook sites, `SpellTypes[136] = 7`. `rng_audit.py --owners`: no new site.

Unproven:
- In game: nothing cast yet, and no enchanted unit has died. The rise in manual combat (the hit
  path after the death, the picture change), the sprite acting in the same round, and a sprite left
  as the last unit of its side.
- Replays print neither the death nor the rise of a Martyr's Flame unit.

### Earth/Air: Sand Storm — agreed design (owner, 2026-11-19; built the same day)

From the owner's plan (Earth/Air tier 1: "40% missile deviation chance"), with the owner's rulings of
2026-11-19. Details marked (proposed) are mine. **Sand Storm** (Earth/Air tier 1, battle, Evoker):
20 mana, research 80, no target. For the rest of the battle every missile on the battlefield, on
both sides, has a 40% chance to deviate. A second cast changes nothing (proposed).
- Missiles: every unit ranged attack except Doom Gaze, the breaths and Flame Throwing (archery,
  bolts, javelins, boulders, darts, spit and the like), and the spells Flaming Arrow, Stoning, Ice
  Shards, Triple Fireball and Solar Flare. Every other spell is unaffected, Call Flames and
  Sacrificial Flame included.
- A deviated missile comes down on a random hex next to its target and hits whatever unit stands
  there, friend or foe, as a normal shot; on an empty hex it is lost. Each shot of a multi-shot
  attack rolls on its own (proposed); the roll comes before the flight, so a blown shot can still
  be intercepted on its new path (proposed); only hexes on the battlefield count, and with none
  the shot keeps its aim (proposed).
- Swarm fails outright 15% of the time while the storm blows (once per cast; the cost is spent,
  proposed).
- Auto-combat too: a shot there that deviates is lost (auto-combat has no positions for shots), and
  Swarm's 15% applies. The computer casts it, in battle and in auto-combat, when its enemy relies
  more on missiles than it does (proposed: more enemy units with a ranged attack than its own).
- The look: a sandy haze drifts over the battlefield for as long as the storm lasts; owner's revision
  the same day: "less intense and more intermittent after the initial cast"; the revised preview
  approved ("Looks right").
- The combat log names a deviated shot and a failed Swarm (proposed).
- Being a combat-only spell, its 20 is paid in casting points (`build_combatspell_nomana.py`).

### Earth/Air: Sand Storm — as built (2026-11-19)

| script | where | what |
|---|---|---|
| `build_sand_storm.py` | AoWEPACK `0x558E3000` | spell 137, a TDeathRay instance with a VMT copy (Mist's recipe): AI values only for units with a missile attack while no storm blows; auto-combat queues it when the enemy has more such units; its cast sets the storm and charges the cost through a target-less TMultiTargetCombatSpellCA (High Prayer's). Auto-combat: a lost shot skips its action (`0x5576EBCA`); Swarm's 15% and the five spells' 40% turn actions into misses at `TCombatSpell.CreateCA`'s tail (`0x557F7317`), with the mode set around the spell's `fcExecuteCombatCommand` (`0x5576DEE1`). `ss_log` (pinned `0x558E3000`) writes the log lines. TFastCombat grows 0x50 → 0x60 |
| `build_sand_storm_tc.py` | AoWTCPCK `0x00452000` | High Prayer's class (`SpellTypes[137] = 0x25`) with its sparkle and aura loops skipped; the cast sets the storm (`0x40B42F`); the deviation in NextStrike's missile branch (`0x40ED51`, aim restored at `0x40EE37`); Swarm's 15% (`0x40B630`); the AI sends 137 to Sacred Wrath's case (`0x415C05`). TTacticalCombat grows 0x50 → 0x60 |
| `build_sand_storm_haze.py` | AoWTCPCK `0x00453000` | the haze, drawn after the fog (`0x41BFE4`): two drifting tiles of value noise blended towards sand, 6 % to 50 % at full strength. A strength envelope from the first frame drawn: up over 2 s, full to 5 s, gone by 9 s; then four gusts (2.5 to 5 s long, 53 % to 80 % of full) repeating every 32 s, clear 55 % of the time, when nothing is drawn |
| `build_sand_storm_pfs.py` | `Spells.pfs` 147 | High Prayer's record 112 re-numbered: mana 20, research 80, sphere 7, tier 1, Evoker, icon 187, Winds of Fury's `WIND.WAV` |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 187: a dust-devil funnel with grains blown off both sides |
| `build_dual_sphere.py` | its `TABLE` | row `(137, EARTH, AIR)` |

The storm is one byte per battle (`+0x50`) in a block both battle classes gained, so it starts clear
in every battle and every peer sets it in the same code (phase 0 of the cast, or the auto-combat cast).
Missiles are the unit attacks of AbilTypes kinds 1-3 (Archery, Shoot Bolt, Throw Javelin, Poison
Darts, Shoot Bane Javelin, Hurl Boulder, Hurl Stones, Fire Cannon, Fire Musket, Throw Explosive
Flask, Hurl Flaming Skull, Poison Spit, the five bolts), which is exactly the auto-combat missile
factories' list minus Call Flames and Doom Gaze; both scripts assert that.

Choices made in the build, not in the design:
- The roll comes before the flight path is made, not after its interception: the shot then flies to
  the new hex and the game's own interception applies to that path. Rolling after interception would
  need a second path and a redrawn flight.
- With no usable neighbour (all off the field, Border terrain, column 0, or the shooter's own hex) the
  shot keeps its aim instead of being lost.
- In auto-combat a lost unit shot simply does not happen; a lost missile spell and a failed Swarm
  become misses, so the cost is still charged and replays show a miss.
- The cast draws nothing on the units: High Prayer's sparkles and auras are skipped, and the haze
  fades in during the cast's 100 frames instead.
- A second cast changes nothing; the AI values every unit at 0 once the storm blows, so it casts once.
- The flask (Throw Explosive Flask) scatters first, then may deviate as well.

Proved: the registration, by launching the game (AoWEPACK at `0x00810000`, AoWTCPCK at `0x00B50000`;
main window up) and the editor (AoWEPACK at its link base) from a copy in a throwaway Wine prefix on
a hidden display and reading the live registry: spell 137's name and numbers, its VMT copy's five
slots on the caves (parent TCombatSpell), both battle classes at 0x60, the twelve hook sites,
`SpellTypes[137] = 0x25`, the dual-sphere row. `rng_audit.py --owners`: three new P2 sites in
AoWEPACK (shots, dispatcher, CreateCA) and one P1 site in AoWTCPCK. Every cave was also run from the
patched modules in an x86 emulator (unicorn) against stubbed engine calls: the haze matches the
preview's arithmetic pixel for pixel; the deviation picks only valid neighbours, restores the aim,
logs the right line and draws only for the listed kinds; Swarm, the cast, the sparkle skip, the AI
route, the values, the prefetch gate, the lost shot and the misses all behave as designed.

Unproven:
- In game: nothing cast yet. How a blown shot looks landing on an empty hex, the haze's look and cost
  on a real battlefield, and whether the computer's choice to cast it is sensible.
- The emulator stubs assume the engine calls behave as their callers in vanilla use them.

### Cosmos: Essence Shift — agreed design (owner, 2026-11-21)

AoWx's spell 231 (Inioch, 1.37.420; unchanged through 1.37.434): a node or an altar becomes the element of
the caster's most-picked sphere. The owner's rulings, asked in the porting session:
- Cosmos tier 4, world map, 100 mana, research 250; the AI never casts it.
- Nodes only ("let's only port the mana part of it"); no altars.
- The caster's own nodes, not razed, on every map level.
- The new sphere is the one with the most picks on the caster's leader; a tie is settled at random
  (AoWx), the node's own sphere left out.
- Only where the node's mana would rise ("refuse if no gain").
- Water node art stands only on water hexes and the other six only on land: "toggle the terrain to
  water or dirt as needed".

### Cosmos: Essence Shift — as built (2026-11-21)

| script | where | what |
|---|---|---|
| `build_essence_shift.py` | AoWEPACK `0x558A6000` (entries pinned) | spell 138, a TLevelTerrain instance registered on Smoke Cloud's `call RegisterSpell`; the target test, the click gate (also for 83, 85, 93, 94), the cast |
| `build_surtrs_chasm.py` | its TLevelTerrain caves | id 138 sent to the pinned VT / EXEC entries, with the one-hex cursor |
| `build_essence_shift_pfs.py` | `Spells.pfs` 148 | Level Terrain's record 28 re-numbered; Warp Party's blue Teleport flash for the cast; `SFX\PLACES\NODE.WAV`; caster family 4 (Ritualist) kept from the donor |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 188: Inioch's four-elements star as a grey glyph on the Cosmos glow (disc of icon 124), the owner's pick of three drafts |

Mechanics, measured in the running game, that shaped the build:
- A Power node (TPowerNode, 0x44, a TPlayerStructure child) gives a flat 12; the six elemental nodes
  (TProductionPlace children, 0x4C, one layout) give `6 + 6 × the owner's picks` in their sphere. The
  gain test compares that with the node's own GetPower. Power Leech's node test matches Power nodes
  only, so a shifted Power node stops being leechable.
- Footprints differ: Power and Life art covers 1 hex, Water and Air 2, Earth 7, Death and Fire 8.
  Fire and Earth art stands on a pad (a TPad child of the field) and the others not. A freshly
  created structure hides its owner's flag until `TStructure.FogChanged` clears its in-fog byte.
- Water art exists for terrains 0, 6, 10, 13, 14; the rest for land (1–5, 12; Fire also 11).
- TLevelTerrain's own target tests refuse any structure or army, so the target test answers their
  caller itself; the event (`TSpellTE.Validate`) never re-tests the target, so the cast re-tests with the
  event's player byte and every peer decides alike; the click asked only the always-true VMT `+0xAC`.
  The gate on that slot also covers Surtr's Chasm 83, Awaken Volcano 85, Imbue Altar 93 and Imbue
  Spring 94 since 2026-11-21 (`CLK_IDS`, read from `build_surtrs_chasm.py`'s dispatch); vanilla Level
  Terrain 18 still casts on any clicked hex in range.

Choices made in the build, not in the design:
- An elemental node changes class in place (Deactivate, off the map, VMT and resource swapped,
  terrain, pad, back on the map, Activate): same object, no owner change, no capture event.
- A Power node is replaced: the new node gets the old one's owner byte and seen-by list before it
  is activated; the old one is detached as `TStructure.Destroy` would, without the free (Inioch's
  third version freed it and hung the game). Neither placement asks CanPlace, which would refuse a
  node with its guard standing on it.
- The terrain change is the map's ChangeTerrain (Surtr's Chasm's): Water on the surface and the
  Firmament, underground Water on the cave levels, else Dirt; a road on a hex turning to water is
  freed first. With an army on the node, a sphere that needs a terrain change is left out of the
  draw (AoW's ChangeTerrain would be vetoed by a land army on water).

Unproven: the cast by clicks from the spellbook (the cursor and click gates were called directly,
the cast through the engine's TargetSelected); the Firmament's water choice; multiplayer.

### Cosmos: Magic Missile — agreed design (owner, 2026-11-21)

AoWx's spell 228 (Inioch: tier 1, 4 mana, 3 bolts of 7/1 Magic, blocked like arrows), rebuilt to the owner's
spec and rulings (`side-session-notes/local_09e6d281-…/magic-missile-rulings-2026-11-21.md`):
- Cosmos tier 2, battle, 9 mana (casting points), research 100, range 12; the AI casts it.
- One missile per 3 points of the caster's Resistance, rounded down, at least 1; no cap. Each missile 15
  attack against Defence, 3 Magic damage.
- Flight like Baldur's Gate's Magic Missile (the motion only): each missile swings out to the side and
  curves back into the target on a near-semicircle; first left, then right, alternating.
- The curve is the real path: the first unit, wall or obstacle on it stops that missile; a unit there,
  friend or foe (the caster's own neighbours included), takes the hit.
- Look: small white orbs with a purple-pink glow; the owner's own launch and electric-sizzle hit sounds;
  the aiming preview shows both curves.

### Cosmos: Magic Missile — as built (2026-11-21)

| script | where | what |
|---|---|---|
| `build_magic_missile.py` | AoWEPACK `0x558D9000` | spell 139, a TFlamingArrow instance registered at `0x557FA759`; its VMT copy wraps `+0x7C/+0x80/+0x84/+0x94/+0x98` (every reader of the shot byte) to set `[spell+0x38]` = max(1, caster Resistance div 3) for the call |
| `build_magic_missile_tc.py` | AoWTCPCK `0x0045E800` | `SpellTypes[139]` = 6 (Flaming Arrow's class); `MakeAbilPath`'s spell branch (`0x42737D`) builds the curve and its block records for NextStrike (one curve, side by strike parity, chance 100), the preview (both curves, 100) and the AI (both curves, 50); the launch cue per missile (`0x42A027`) and none at the cast (`0x421D87`) |
| `build_magic_missile_pfs.py` | `Spells.pfs` 149 | Flaming Arrow's record 123 re-numbered: mana 9, research 100, sphere 0, tier 2, slots 0/1 on `MMISSILE.ILB`, two sound cues, icon 189 |
| `build_magic_missile_fx.py` | `Images\Effects\MMISSILE.ILB` (new) | head 0–7 (white core, pink rim, violet edge), trail 10–17; additive (draw mode 0x202) |
| `build_magic_missile_sound.py` | `Sfx\Zatk\MMLaunch.wav`, `MMHit.wav` (new) | the owner's two files (24-bit 96 kHz) filtered and resampled to 16-bit 44.1 kHz, peak 0.9 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 189: three orbs on curved comet tails (draft B; the owner did not pick before the build) |

The curve, integers only so every machine computes the same path: S, T = the caster's and aimed hex
centres (HXtoHP + 13), d = T − S, N = 4 × the ring distance (at least 4); point i at θ = πi/N from a
257-entry quarter-wave sine table: P = (S + T + ((−cos·d + s·sin·(dy, −dx)) + 2^13) sar 14) sar 1,
s = +1 left; z = 16·sin. The apex is |d|/2 off the line: about 6 hexes at range 12 (the battlefield is a
disc about 50 hexes across). A hex blocks when its terrain is Border or EarthWall, its overlay Obstacle,
or it holds a unit, or a wall or combat structure with HP > 0; the caster's and the aimed hex are
skipped; the scan of a curve stops off the level. NextStrike's own interception loop then stops at the
first such record (one synced `Random(100)` per record, vanilla's, always under 100), truncates the
flight there and retargets a unit; a missile stopped by anything else is lost. Hex counts per curve
at range 12: 22–27.

Proved: `magic_missile_emulate.py` — 576 strikes in 12 directions at ranges 1–12, every point as the
Python model, ends on both hex centres; 3000 random battlefields (edges included), every record as the
model, no field read off the level; the preview and AI rings; the count for Resistance −10..60 through
combat objects and strategic units, and the five wrappers' registers, stack arguments and restore.
The registration read live in a hidden game copy (AoWEPACK at `0x00810000`, AoWTCPCK at `0x00B50000`):
name, mana 9, research 100, sphere 0, tier 2, ATK 15, DMG 3, Magic, range 12, the five slots,
`SpellTypes[139]` = 6. `build_relocfix.py --audit` 0; `rng_audit.py --owners`: no new site.

Not tested in game (owner's rule, 2026-11-22): the cast, the count, the alternation, the blocking, the
damage, the replay, the art and sounds, the log line for a stopped missile and the AI's choices.

### Air/Fire: Sulphur Haze — agreed design (owner, 2026-11-25; built the same day)

From the owner's plan (Air/Fire tier 2: "Combat cloud effect, chance to inflict Poisoned"), with the
owner's ruling of 2026-11-25 ("in an area of the combat rather than the whole combat", radius 4).
Details marked (proposed) are mine; the owner accepted them all ("Build it"). **Sulphur Haze**
(Air/Fire tier 2, battle, Evoker): 20 mana, research 160 (proposed).
- Cast on any hex within 8; the cloud covers every hex within 4 of it (61 hexes), whatever is on them.
- Every unit in the cloud, on either side, makes Poison Strike's roll when the spell is cast and again
  at the start of each of the caster's turns (proposed); a failed roll leaves it Poisoned (-3
  Attack, -3 Damage). Poison Immunity is never poisoned.
- The cloud lasts for 3 of the caster's turns after the cast, then clears; a unit in two clouds rolls
  once a turn (proposed).
- The look: Sand Storm's drifting haze in sulphur yellow, drawn only over the cloud's hexes (proposed).
- Auto-combat: the target and up to four other enemy units roll once (proposed).
- The computer casts it where the cloud would hold at least 3 more enemy units than its own, counting
  only units that can be poisoned (proposed).

### Air/Fire: Sulphur Haze — as built (2026-11-25)

| script | where | what |
|---|---|---|
| `build_sulphur_haze.py` | AoWEPACK `0x558E7000` | spell 140, a TEntangle instance (Spontaneous Combustion's recipe) with a VMT copy: CreateCA rolls Poison Strike's roll (the target's `ExecuteDamageEffectsRole`, mask `0x10`) into `[CA+0x14]`; AI values 0 for a unit that cannot be poisoned; auto-combat queues it when at least 3 enemy units can be; TEntangle's own auto-combat execution (target + 4 extras). `TEntangleSpellCA.Execute`'s target `FindID` (`0x557F8A21`) gives Poisoned through `ExecuteCombatDamageEffects`, as a poison hit does |
| `build_sulphur_haze_tc.py` | AoWTCPCK `0x00461000` | Geyser's class (`SpellTypes[140] = 0x1E`) aimed at no unit (`0x40F0A8`), no spray (`0x42E207`); the landing (`0x40C604`) writes a cloud record into the battle object and rolls; the turn start (`0x41BEE2`) ages the caster's clouds and rolls; the 61-hex preview (`0x428258`); the AI (`0x415BFD`): Thousand Threads' search at radius 4 and the net-3 gate. TTacticalCombat grows 0x60 → 0xA0 (four 16-byte cloud records from `+0x60`) |
| `build_sulphur_haze_cloud.py` | AoWTCPCK `0x00461C00` | the clouds, drawn after the grid (`0x41C001`, `call DrawMoveRoute`): one drifting value-noise tile at two scales blended towards sulphur (235, 212, 78), 16 % to 60 % at full strength, over the hexagon of hexes within 4 with a billowing rim; 1.5 s fade in from the first frame drawn, 1.5 s fade out when the cloud clears |
| `build_sulphur_haze_pfs.py` | `Spells.pfs` 150 | Geyser's record 128 re-numbered: mana 20, research 160, sphere 7, tier 2, Evoker, icon 190, the burst on Acid Storm's `STORMACD.ILB`, Disease Cloud's `HPOISONCLOUD.WAV` for both cues |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 190: a billowing cloud with three fumes rising into it and four specks |
| `build_dual_sphere.py` | its `TABLE` | row `(140, AIR, FIRE)` |
| `build_combatlog_actions.py`, `build_combatlog_replays.py` | their `ENTSPELL_STATUS` / literals | "Orc is poisoned (Sulphur Haze)", live and in replays |

A cloud record is age (0 free, 1 at the cast, freed at 4), the caster's combat player and id, the
centre, and two display bytes the drawing keeps. Each roll is one recorded TEntangleSpellCA, so a
battle's replay shows the same poisonings; the drawing changes no game state.

Choices made in the build, not in the design:
- Magic Immunity also protects, as for the project's other area spells; a unit already Poisoned does
  not roll, so the log never reports a poisoning that changed nothing.
- Rolls at turn start happen before vanilla's turn-start broadcast (Vafur Flames' flames strike in
  it), in the same synced stream as Vafur Flames' strikes.
- A fifth cloud while four are up replaces the oldest.
- The AI gate counts only units under no cloud yet, so it does not stack clouds on one group; the
  search scores the same 61 hexes the cloud covers.
- The cast's burst is Geyser's on Acid Storm's acid-yellow recolour of its frames.
- The cloud's centre on screen is HXtoHP + (24, 24), the hex-centre offset the battle-test recipe
  measured; the haze is a hexagon in screen space with h = max(|dx|, |dy| + |dx|/2).

Proved: the game launched from a copy in a throwaway Wine prefix on a hidden display; its main window
was up at 1.8 s and it still ran 0.5 s later. `rng_audit.py --owners`: one new P1 site in AoWTCPCK
(`0x004610C5`); the spray's RandInt is vanilla's display draw, moved into the cave.

Unproven:
- In game: nothing cast yet. The haze's alignment with the hexes and its drawing cost; the AI's casts.
- Whether the turn-start rolls fall where the owner expects in a turn with several players.

### Fire/Water: Steam Veil — agreed design (owner, 2026-12-02; built the same day)

The owner chose Steam Veil from six concepts and set the shape: "with a similar spread logic as Vafur
Flames, except it can be 2 hexes deep instead of 1". The rest is my proposal, which the owner accepted
("Build it"). **Steam Veil** (Fire/Water tier 1, battle, Evoker): 10 mana, research 80, range 8.
- The first row forms as Vafur Flames' line does: up to 6 hexes from the target hex, each a random
  neighbour of the last that touches no earlier hex; it can stop early. The second row is the first
  moved one hex further from the caster, so the wall is 2 deep, up to 12 hexes. Steam forms only where
  Vafur Flames can: open ground, with or without a unit on it.
- No one sees through steam: it blocks Tactical vision's line as a tree does. A unit in steam is seen
  only from the hexes next to it and sees only those. Explored ground behind the wall stays explored.
- The computer ignores battle fog, so steam also stops missiles: a missile whose straight path enters
  steam comes down in the first steam hex on that path and strikes the unit there, or is lost on an
  empty hex. Every shooter, the computer included. Spells aim as before.
- Steam does no harm and costs nothing to cross. From the caster's third turn after the cast each
  steam hex has a 25 % chance to clear at the start of each of the caster's turns (Vafur Flames'
  timing).
- Not cast in auto-combat; the computer never casts it.
- The look: dense white steam drifting over the wall, drawn the way Sulphur Haze's haze is; the cast
  uses Geyser's water burst. Steam and icon previewed before writing (the owner chose icon draft B,
  flipped upside down).

### Fire/Water: Steam Veil — as built (2026-12-02)

| script | where | what |
|---|---|---|
| `build_steam_veil.py` | AoWEPACK `0x558D6000` | spell 141, a TDeathRay instance (Vafur Flames' recipe) registered at `0x557FA72B`, with a VMT copy whose values and auto-combat commands are nil; `sv_log` (pinned at the slot's start) writes the two log lines |
| `build_steam_veil_tc.py` | AoWTCPCK `0x0045F000`, BSS `0x0046CE00` | the wall: planning, four 0x30-byte records in the battle object (TTacticalCombat 0xA0 → 0x160), the turn-start clearing, the steam bitmap for sight, the missile catch, the look; `SpellTypes[141] = 0x1E` (Geyser's class). Five pinned `jmp` entries at `0x0045F000` + 8 n, each tested for `E9` by its caller |
| `build_sulphur_haze_tc.py` | its slot | the landing sends spell 141 to E_LAND, the turn start calls E_TICK, the alias strikes no unit for 141 |
| `build_sulphur_haze_cloud.py` | its slot | the draw hook calls E_DRAW with its noise tile |
| `build_sand_storm_tc.py` | its slot | every missile asks E_CATCH before the storm's roll; a caught shot takes the deviation's path and logs through `sv_log` |
| `build_tactical_los.py` | its slot | the bitmap builder calls E_FILL (steam into the solid bitmap, `S_MAP` and the hash, except an exploration build in a world battle); the line test refuses a line longer than 1 that starts or ends on an `S_MAP` hex |
| `build_spell_unit_target.py` | its slot | spell 141 uses Vafur Flames' target test (open ground) |
| `build_steam_veil_pfs.py` | `Spells.pfs` 151 | Geyser's record 128 re-numbered: mana 10, research 80, sphere 7, tier 1, Evoker, icon 191, cue 0 Geyser's `WATERLG.WAV`, cue 1 (the wall forms) Vaporize's `VAPOR.WAV` |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 191: four wavering plumes hanging from a double wave |
| `build_dual_sphere.py` | its `TABLE` | row `(141, FIRE, WATER)` |

Choices made in the build, not in the design:
- The second row's direction is the hex step whose pixel vector has the largest dot product with
  HXtoHP(target) − HXtoHP(caster), a synced draw among ties. Where the first row bends back, the moved
  row lands partly on it, so some walls get only 3 to 5 extra hexes.
- An invalid target hex forms nothing; the targeting test refuses it first.
- A shot whose own target stands at the front of the steam lands as aimed: only steam strictly between
  the shooter and the aimed hex catches it. A caught shot does not roll for Sand Storm, and a shot the
  storm blows off course is not tested for steam again.
- **Open, for the owner (2026-12-17):** the agreed design says "Spells aim as before", and the build
  catches five missile spells as it catches missiles: `build_sand_storm_tc.py`'s `MISSILE_SPELLS`
  (100 Solar Flare, 117 Triple Fireball, 119 Ice Shards, 122 Stoning, 123 Flaming Arrow) go through
  E_CATCH, and the Flaming Arrow log line below is such a catch. The manual states what the game does.
  Keep the catch for these five spells, or let spells through as the design said?
- A fifth wall while four stand replaces the oldest; walls may overlap, and overlapping steam looks
  denser.
- The look: a metaball field per hex (full to 4 px from the centre, smoothstep to 0 at 36) plus Sulphur
  Haze's noise tile at two scales rising, blended towards (238, 242, 246) at up to 25/32; 1 s fade in, a
  cleared hex fades out over 1.5 s.
- Log lines (live manual battles): "Archer's shot at Orc flies into the steam and hits Goblin (Steam
  Veil)" and "Wizard's Flaming Arrow at Orc is lost in the steam (Steam Veil)".
- The hook targets of Sulphur Haze's and Sand Storm's grown caves keep their addresses; the hooks now
  `jmp` to bodies placed later in the same slot.

Proved: the game launched from a copy in a throwaway Wine prefix on a hidden display; its main window
was up at 1.8 s and it still ran 0.5 s later. `rng_audit.py --owners`: one new P1 site in AoWTCPCK
(`0x0045F0CF`); none in AoWEPACK.

Unproven:
- In game: nothing cast yet. The wall's shape and placement, the steam's alignment and drawing cost,
  the sight rule and the missile catch, and the log lines.

### Life/Water: Sanctify Rivers — as built (2026-12-15)

Owner's rulings: a global enchantment on the Undead race (no ability, shown or hidden); bridges only,
since the game cannot tell a river from a lake or the open sea; any carrier (boat, Supply Wagon,
airship) still carries the undead across; tier 2, 70 mana, no upkeep; the computer casts it only
while it has bad relations with the Undead race.

| script | where | what |
|---|---|---|
| `build_sanctify_rivers.py` | AoWEPACK `0x558D1600`; hooks `0x557F3AC0`, `0x5577FFC5`, `0x55780035` | spell 142, a TSpellWard instance with its own copy of the method table (record type 0x59), so the shared slots stay Stygia's and Blazing Moon's; the bridge rule in `CreateMovePointTable`'s epilogue and in `TAbstractUnit.ValidTerrain`; the relation gate and one per caster; `--emulate` |
| `build_sanctify_rivers_pfs.py` | `Spells.pfs` 152 | Astral Ward's record 75: mana 70, no upkeep (no tag 0x0E), research 160, sphere 7, tier 2, Ritualist, icon 192 |
| `build_dual_spell_icons.py` | `SpellIcn.ILB` + `_SpellIcn.ILB` | icon 192: an ankh above a river |
| `build_dual_sphere.py` | its `TABLE` | row `(142, LIFE, WATER)` |

- While an active 0x59 record is in the global magic list, the Bridge cell of the Water and Cave Water
  rows of an Undead unit's table (race 0x0B) takes its bare cell: impassable for a walker, the water
  cost for a swimmer, a flyer or a water-walker. One player's record binds every undead, every
  player's. Movement (`09-terrain-movement.md`, "a bridge over water is bare water to the Undead").
- A stack with a carrier moves, and may be placed, on the carrier's table alone, so the carrier
  carries the undead across; a stack without one moves on the worst cell of its units.
- One per caster: a second cast by the same player is refused with the engine's own "%s is already
  active".
- The computer: the spell's weight stays −1, so nothing keyed on a global's weight sees it (the
  savings target of `build_ai_end_enchant.py` among it). It casts when the caster's wizard race stands
  at 40 or less with the Undead race (`TRace.GetRelationValue`: the two bands below neutral), a hero
  of its can cast, and it has none standing. The action's priority is 750, the lowest vanilla
  global's figure.
- The record's text: "While this spell stands, the Undead cannot enter a bridge over water unless
  they swim, fly or walk on water.  Carried by a boat, wagon or airship, they cross as before."

Proved: `--emulate`, 49 checks (the table, `ValidTerrain`, the gate's bands, the refusal's frame and
message, the method-table copy with `is TSpellWard`, the record, the cast action); the game and the
editor launched from a copy in a throwaway prefix (main windows up at 1.6 s). `rng_audit.py
--owners`: no site. `build_relocfix.py --audit`: 0.

Unproven:
- In game: nothing cast yet. The record in the Magic window, a save and reload with the spell
  standing, the computer's cast, and an undead already on a bridge when the spell is cast.

## Open items

- **Does a forested/decorated grass hex actually refuse to cool under Grip of Winter?**
  `ChangeTerrainEx`'s validate pass polls `CanChangeTerrain` (virtual `+0x98`), overridden by
  `TILTerrainMO`/`TFixedILTerrainMO` (forests, decorations); the design doc flags this as plausible but
  unconfirmed, and even its *interpretation* is open — a refusal could read as a deliberate scenery
  exception or as a bug. **Check:** cast Grip of Winter at a forested/decorated grass hex in-game and
  observe whether it cools; if it silently no-ops, decide with the owner whether that is acceptable or
  whether the spell should message the caster.
- **Is a vetoed melt retry visible to the player?** If `CanChangeTerrain` vetoes a restore,
  `TFrozenWaterHS.NewTurn` keeps decrementing the countdown past zero and calling `MeltIce` again every
  subsequent turn — vanilla ice has the same property, so this is not a regression, but nobody has
  confirmed it produces no visible symptom (a message, a stall, a repeated sound). **Check:** engineer a
  veto (place something that survives on a cooled hex before its timer expires, or simply watch a cooled
  hex for many turns past its expected reversion) and confirm nothing untoward is visible.
- **Whether Physical Immunity should eventually get a hard UI target gate** instead of a spend-and-fizzle
  for Embrittle. Currently a deliberate descope, not a defect — surgery on `AoWTCPCK`'s
  `TTacticalCombatUnitHS.SelectSpell` and friends would be required, and nobody has scoped that as its own
  feature. **Check (if ever prioritised):** whether the same targeting surgery already exists for any
  other immunity-gated spell, which would make this a re-use rather than from-scratch UI work.

### Life/Cosmos: Spirit Sight — as built (2026-12-15)

Owner's design: **Spirit Sight**, Life/Cosmos, tier 2, 20 mana, 5 upkeep; a unit enchantment:
True Seeing and +2 Vision range. The +2 is two Vision levels in the sight calculation
(`sight = 3 + Vision + 2`) before the underground/no-Night-Vision halving, so it stacks with the
unit's own Vision and extends TrueVisionRange; the owner chose this over a flat +2 after the
halving (2026-12-15).

| script | where | what |
|---|---|---|
| `build_spirit_sight.py` | AoWEPACK `0x558C9000`, exclusive `0x800` (`VTU` `0x558C9080`, `reg_spell` `0x558C9100`, `reg_ench` `0x558C9300`, `setab` `0x558C9400`, `sight` `0x558C9700`; the first `0x80` unused) | spell 143, a TEnchantWeapon instance (name "Spirit Sight"; id 143, mana 20, research 160, upkeep 5, sphere 7, tier 2, level 3) with a per-instance VMT copy overriding only `+0x9C` ValidTargetUnit; the shared ExecuteSpell's sel cave (below) selects E 0xD1 for it. Enchantment ability 0xD1 (base TUnitEnchantmentAbility) at `0x557BC214`; name registration at `0x557E8CB3`; SetAbSet projection at `0x5574E0BC`; the two Vision-level read hooks `0x55780F06` / `0x55724AE2` |
| `build_spirit_sight_pfs.py` | `Spells.pfs` record 153, `Ability.pfs` record 219, `Images/Effects/MSight.ILB` | Enchant Weapon's records 26/164: description, the costs, sphere 7, tier 2, family 3 (Enchanter), tag 9 = 00 00. Book icon 193; the cast overlay is the AoWx Magic Sight 16-frame MSight.ILB (7 blank delays + ids 0..15; the sidecar `spirit_sight_castfx.ilb`); the side image is still Enchant Weapon's |
| `build_dual_spell_icons.py` + `build_scripts/spirit_sight_icon.json` | `Images/SpellIcn.ILB` + `Images/_SpellIcn.ILB` | icon 193: the AoWx Magic Sight **eye** (its 35x20 sub-frame) over Ziggurat's normal **Life/Cosmos yin-yang glow** (Life left, Cosmos right, generated by the same `glow()` as the other dual icons). The owner asked for the steal, then corrected the background to the norm. The sidecar holds only the eye; no glow exception |
| `build_satchels.py` | its `cave_sel` | the shared TEnchantWeapon.ExecuteSpell `mov edx,0x9A` cave now maps spell 143 to 0xD1 as well as spell 84 to 0x4E. ⚠ Undo `build_satchels.py` only after `build_spirit_sight.py` |
| `build_dual_sphere.py` | its `TABLE` | row `(143, LIFE, 0)`; with the 2026-12-15 seven-sphere grant grid and Cosmos-no-opposite Mastery |
| `build_battlecast_unitspells.py`, `build_spell_unit_target.py`, `build_combatlog_actions.py`, `build_combatlog_replays.py` | SpellTypes[143]=7, UNIT_ONLY, `UNITSPELL_BYSPELL` | the battle class and target gate; the combat log's per-spell table has 143 -> 0xD1 (its `sel_cave` reader sees the build_satchels branch); the replays script imports the same table and was re-applied |
| `build_abilityid_ceilings.py`, `build_tcablist_ceiling.py` | LADDER `0xD1` -> `0xD2` | ability 0xD1; its name is in `re_tools/ability_names.py` as "Spirit Sight" |
| `build_ziggurat_manual.py`, `manual_data.json`, `Zig notes/spell_names.json` | the manual | Life/Cosmos pair block, record 153, the DUAL_SPELL_NOTES entry; the local manual was rebuilt (143 spells) |

- The spell is never researched. It is granted at turn start once Life 2 and Cosmos 2 are known
  (`cave_grant`), as all dual tiers are; the 20 mana / 5 upkeep are its cast/upkeep figures and
  research 160 is the Wizard's Tower pricing figure (60 gold). A unit needs Spellcasting 3; heroes
  are exempt; the caster family is Enchanter; the enchantment's level is 3 (a dual tier-2
  enchantment resists Dispel as a single tier-3 one).
- True Seeing (0x29) is projected while E 0xD1 is on by the SetAbSet cave; on clearing E it is
  cleared only when `GetAbilityData(0x29)` is nil (innate or other real data kept). No Night Vision.
- The sight cave adds 2 to the Vision level only inside `TAbstractUnit.VisibilityRange` and
  `TCombatUnit.GetVisibilityRange`; the displayed Vision ability is unchanged, and
  TrueVisionRange (which returns VisibilityRange for a True Seeing holder) gets the +2 too.
- ValidTargetUnit refuses a unit that already has E 0xD1. It deliberately does not use
  TEnchantWeapon's base check, so Strike / Enchanted Weapon do not block Spirit Sight.
- Castable on the world map and in battle (class 7; unit-only). The battle AI skips friendly unit
  spells as it does the other friendly enchantments; no separate AI rule was written.
- The book icon is 193: the AoWx Magic Sight eye on Ziggurat's normal Life/Cosmos yin-yang glow
  (Life left, Cosmos right). The cast overlay is the AoWx Magic Sight cast FX, `Images/Effects/
  MSight.ILB` (16 frames; 7 blank delays then ids 0..15); the side image is still Enchant Weapon's.

Proved: static checks (verify-before-write, reloc audit 0, RNG count unchanged at 93), and the
game launched to its main window from a hidden copy (2026-12-15, and the final 2026-12-16 run with
the Life/Cosmos icon 193 and the cast FX, 640x480). Not tested in game.
Unproven: nothing has been cast; the cast, the True Seeing projection, the +2 sight on the map and
in battle, and the VMT-copied target check have not run. Ability 0xD1 is the first above-0xCD
enchantment with ability data; no save holding it has been loaded back. The clear-if-no-data guard
also treats an item-granted True Seeing as projected (items recalc, but that is unproven).

## Failed approaches — do not retry

- **Embrittle v1 (2026-09-01): passed the cave's name-literal blob's HEADER address to `@LStrAsg`
  instead of `header + 8`.** A Delphi `AnsiString` points at its first character, with the refcount at
  `ptr−8`; `@LStrAsg` read the refcount from the zero padding ahead of the cave, treated it as a live
  string, and wrote an `InterlockedIncrement` into the read-only CODE section during package init — a GPF
  before any handler exists ("Runtime error 216 at 00003924"), on both `AoW.exe` and the editor. **Every
  static check passed** (byte-verify, `.reloc` scan, PIC audit, `--undo` round-trip, `rng_audit`,
  profile-path scan) — none of them can see a pointer that is correct-looking but 8 bytes early. Never
  worked; no save can reference it. Full mechanism and the guard now in the script: see "v1 broke
  STARTUP" under Embrittle above.
- **Registering `Embrittled` as a plain `TEnhancementAbility`** (the "just clone Path of Sand" instinct).
  Wrong `AbilityDataClass`: `TSlowCA.Execute` reads `[data+0x10]`, a field that only exists because
  `TUnitEnchantmentAbility`'s data class carries a `TUnitEnchantment` there — a plain enhancement would
  fault or silently no-op the first time the ability actually applied. Use `TSlowEnchantmentAbility` (or
  any `TUnitEnchantmentAbility` descendant that already does what is needed) instead.
- **Icon v1 (2026-09-01): 1-bit (hard-edged) broken-bone art**, on a misreading of an existing tool's "25
  pixels are off-grey" note as "not black or white" rather than its actual meaning, "off-neutral."
  Produced an icon that visibly did not match vanilla's anti-aliased overlays (measured 17.3% black /
  14.1% mid-tone / 68.6% white across all 110 vanilla spell icons). Re-rendered anti-aliased at 16% black
  / 8.0% mid-tone before shipping; any future hand-drawn icon should measure against that same baseline
  rather than eyeballing "looks dark enough."
