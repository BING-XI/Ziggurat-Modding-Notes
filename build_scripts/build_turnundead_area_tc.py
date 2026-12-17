#!/usr/bin/env python
r"""
build_turnundead_area_tc.py -- the AoWTCPCK half of the area Turn Undead spell (id 101): in manual
combat each strike lands on the target hex and its six neighbours, and the aim shows Mind Decay's
7-hex outline.  AoWEPACK half (damage 2 per strike, 3 auto-combat extra targets):
build_turnundead_area.py; mana 12: build_turnundead_area_pfs.py.  Owner's rework 2026-11-05: radius 1,
7 hexes; the outline the same day, "unless other spells like Mind Decay already have it" -- they do.

THE CLASS  is unchanged: SpellTypes[101] = 7, the single-unit class, so the spell keeps its own
  twinkle on the target unit, its sound, its targeting (an enemy unit; build_spell_unit_target.py
  lists 101, so an empty hex is refused) and its three strikes ([spell+0x38], one flight each).
  NextStrike's and TCAI.CheckUnit's per-id switches keep 101 on their defaults.
THE OUTLINE  TRangedPathHS.Show (0x00427EE4), for a cast ([hs+0x34] = 0x34), switches on the spell id
  (ids 0x68..0x82, byte table 0x00428296, jump table 0x004282B1): case 0x004283A4 draws the 7 hexes
  HN 0..6 around the path's last point (Disease Cloud, Mind Decay, Great Hail, Triple Fireball, Frost
  Beam, Recall Spirits, Animate Dead), case 0x004282BD the 19 (Ooze, Sacrificial Flame), the default
  0x0042848B one marker.  101 is below the range, so it reaches the default (through
  build_deathfire_tc.py's and build_lethe_tc.py's switch caves, whose out-of-range exit is the
  default).
  O  0x0042848B  the default's `mov eax,[ebp+8] / push eax / mov eax,[ebp-4]` (7 B) -> jmp
                 cave_outline + 2 nop: GetTCUnitHS of the selection control ([[ebp-4]+0x18]); casting
                 ([hs+0x34] = 0x34) spell 101 ([hs+0x38]) jumps to case 0x004283A4; otherwise the 7
                 bytes and 0x00428492.  ECX/EDX kept.  Display only.
THE LANDING  TCAbRangedTE.Execute, once per landed strike:
  K  0x0040C32C  `mov eax,[ebp-0x20] / cmp dword [eax+0x2C],0` (7 B) -> jmp cave_skip + 2 nop.
                 For a cast ([fx+0x14] = 0x34) of spell 101 ([fx+0x18]): jump to 0x0040C5A4, so
                 the single-target CA (and its synced reseed at 0x0040C351) is never built; the
                 landing hex is computed into [ebp-0x28]/[ebp-0x2C] as usual and, with no CA in
                 [fx+0x30], control reaches 0x0040C6DD.  Otherwise the 7 bytes, and the flags of
                 their cmp feed 0x0040C333's `je`.  build_satchels_tc.py's cave at 0x0040C31F
                 resumes here (its L1_NEXT).
  A  0x0040C6DD  `cmp dword [ebp-0x28],-1 / jle 0x0040CAF2` (10 B) -> jmp cave_area + 5 nop.  The
                 two instructions are replayed; for spell 101, every live, enabled unit on HN 0..6
                 around the landing hex (CenterHNtoHX, each checked against the level's width and
                 height, the field's 0x220104 HS, its object at +0x1C) that Turn Undead can affect
                 is struck as vanilla strikes a single target (0x0040C351..0x0040C59D,
                 0x0040C636): RandSeed := map Random($FFFFFF), the spell's CreateCA (VMT +0x78),
                 then for a TDamageCA the damage-type icons (MakeDEHSList 0x00407C30), on damage the
                 flinch and blood (SetAction 4, MakeHitBlood 0x0040992C); TCombat.
                 ExecuteCombatAction; the CA freed.  Then the effect is done (0x0040CAF2).
                 Otherwise jmp 0x0040C6E7 (build_satchels_tc.py's dispatch head).
  "Can affect" is the spell's own test (TTurnUndead.CreateCA 0x557F7C97..0x557F7CD5, with
  build_mentaldiscipline.py's holder test), copied here so a living unit in the area gets no CA and
  no "casts Turn Undead on X but misses" combat-log line: no Mental Discipline (0xC7, object VMT
  +0xA8); strategic unit [obj+0x4C] non-nil with GetUnitType (+0x114) < 2; GetRace (+0xA4) = 0x0B
  or GetAbilityEnabled (+0x148) 0x81.  CreateCA still makes its own test.  The unit comes from a
  field's unit HS, so the IsClass(TCombatUnit) half of the test is implied.
  Both sides alike, the caster included if it stands in the area: undead only.  The centre unit
  is struck like the other six, so a strike whose target has died still bursts on its hex.
THE AI  unchanged: TCAI.CheckUnit's default case values the target alone through tcGetDamageValueEx
  (build_ai_turnundead_target.py's wrapper: 0 for anything the spell cannot affect), so it does not
  count the other six hexes.
RNG  P1 SYNCED DRAW (AoWTCPCK, host TCAbRangedTE.Execute, replicated state): before each struck
  unit's CA, RandSeed := TAoWHSMap.Random(map, $FFFFFF) through the 0x0046E8D4 cell, vanilla's own
  landing reseed (0x0040C351), which K skips for this spell; the CA's raw draws are then P2 COMBAT
  RAW on that anchor.  The draw count depends only on which of the seven hexes hold a unit the
  spell can affect.  Sites: RNG_SITES.
Slot 0x0044F000-0x0044F3FF, exclusive.  PIC: rel32 to in-module code and thunks, one call/pop anchor
for the data cells (0x00469420 the combat container, 0x0046E8D0 AoWHSSet, 0x0046E8D4 AoWHSMap,
0x0046DC08 RandSeed, 0x0046E8F8 the TDamageCA class).  No .reloc under any hook.  Surgical --undo.

Couplings
  * build_satchels_tc.py: its cave_land1 (0x0040C31F) resumes at K and its cave_land2 is A's
    resume.  Either script can be undone alone; a later script on 0x0040C32C or 0x0040C6DD must
    chain.
  * build_deathfire_tc.py (0x0042827A) and build_lethe_tc.py (0x00428280) send out-of-range ids to O.
    A later script that gives 101 a case in that switch, or hooks 0x0042848B, must chain.
  * build_mentaldiscipline.py: its holder test is copied, not called.  If Mental Discipline's id
    moves from 0xC7, change DISCIPLINE here too (main() aborts when 0xC7 names another ability).
  * build_turnundead_area.py sets the damage and the auto-combat extras; this script does not
    depend on it.

    python build_scripts/build_turnundead_area_tc.py            dry run + state
    python build_scripts/build_turnundead_area_tc.py --apply
    python build_scripts/build_turnundead_area_tc.py --undo
    python build_scripts/build_turnundead_area_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, run
from piccave import pic

TURN_UNDEAD, AB_CAST, HEXES = 101, 0x34, 7
DISCIPLINE, UNDEAD_RACE, UNDEAD_ABIL = 0xC7, 0x0B, 0x81
SLOT = (0x0044F000, 0x0044F400)
import spelltypes                                  # noqa: E402
SPELLTYPES = spelltypes.table_va()

GETMAPLEVEL, GETFIELD, CENTERHN, HXTOHP = 0x00401E64, 0x00401E54, 0x004022AC, 0x004022BC
GETSPELL, RANDOM, EXEC_CA, ISCLASS = 0x004029B4, 0x0040298C, 0x0040259C, 0x00401058
DAMAGE_ICONS, SET_ACTION, HIT_BLOOD = 0x00407C30, 0x004236E0, 0x0040992C
VAR_CONTAINER, VAR_HSSET, VAR_MAP, VAR_SEED = 0x00469420, 0x0046E8D0, 0x0046E8D4, 0x0046DC08
VAR_DAMAGECA = 0x0046E8F8                          # import cell: AoWE..TDamageCA
UNIT_HS, L_W, L_H = 0x220104, 0x0C, 0x10
L1_LANDED, LANDING_DONE, DISPATCH = 0x0040C5A4, 0x0040C5A4 + 0x54E, 0x0040C6E7
GET_TCU = 0x0041D2E8                               # TCombatUnitSelectionControl.GetTCUnitHS (EAX = ctrl)
OUTLINE7, OUTLINE_RESUME = 0x004283A4, 0x00428492
SITES = {   # name: (va, vanilla bytes)
    "skip": (0x0040C32C, "8b45e083782c00"),
    "area": (0x0040C6DD, "837dd8ff0f8e0b040000"),
    "outline": (0x0042848B, "8b4508508b45fc"),
}
assert LANDING_DONE == 0x0040CAF2
A = {}


def c_skip(va):
    resume = SITES["skip"][0] + 7
    return asm(f"""
        mov  eax, dword ptr [ebp - 0x20]
        cmp  dword ptr [eax + 0x14], {AB_CAST:#x}
        jne  k_orig
        cmp  dword ptr [eax + 0x18], {TURN_UNDEAD}
        je   {L1_LANDED:#x}
    k_orig:
        cmp  dword ptr [eax + 0x2c], 0
        jmp  {resume:#x}
    """, va)


def c_area(va):
    """[ebp-4] the TE ([+0x10] the caster), [ebp-0x20] the effect, [ebp-0x28]/[ebp-0x2C] the landing
    hex.  Scratch as vanilla's own hit and build_satchels_tc.py's burst use it: [ebp-0x10] the damage,
    [ebp-0x14]/[ebp-0x18] the hex and then its pixel, [ebp-0x24] the CreateCA address and then the CA,
    [ebp-0x38] the struck object.  [ebp-0x1C], the effect loop, is not touched.  esi = the spell,
    edi = HN, ebx = the anchor."""
    src = f"""
        cmp  dword ptr [ebp - 0x28], -1
        jle  {LANDING_DONE:#x}
        mov  eax, dword ptr [ebp - 0x20]
        cmp  dword ptr [eax + 0x14], {AB_CAST:#x}
        jne  a_go
        cmp  dword ptr [eax + 0x18], {TURN_UNDEAD}
        je   a_area
    a_go:
        jmp  {DISPATCH:#x}
    a_area:
        push ebx
        push esi
        push edi
        {{ANC}}
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x84]
        mov  edx, {TURN_UNDEAD}
        call {GETSPELL:#x}
        mov  esi, eax
        test esi, esi
        je   a_out
        xor  edi, edi
    a_hex:
        lea  eax, [ebp - 0x14]
        push eax
        lea  eax, [ebp - 0x18]
        push eax
        mov  ecx, edi
        mov  edx, dword ptr [ebp - 0x2c]
        mov  eax, dword ptr [ebp - 0x28]
        call {CENTERHN:#x}
        mov  eax, dword ptr [ebp - 0x14]
        mov  edx, dword ptr [ebp - 0x18]
        call a_unit
        test eax, eax
        je   a_skip
        mov  dword ptr [ebp - 0x38], eax
        call a_undead
        test eax, eax
        je   a_skip
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax]
        mov  edx, 0xffffff
        call {RANDOM:#x}
        mov  edx, dword ptr [ebx + {{SEED}}]
        mov  dword ptr [edx], eax
        mov  eax, dword ptr [esi]
        mov  eax, dword ptr [eax + 0x78]
        mov  dword ptr [ebp - 0x24], eax
        push 0
        mov  ecx, dword ptr [ebp - 0x38]
        mov  edx, dword ptr [ebp - 4]
        mov  edx, dword ptr [edx + 0x10]
        mov  eax, esi
        call dword ptr [ebp - 0x24]
        mov  dword ptr [ebp - 0x24], eax
        mov  edx, dword ptr [ebx + {{DAMAGECA}}]
        call {ISCLASS:#x}
        test al, al
        je   a_exec
        mov  eax, dword ptr [ebp - 0x24]
        movzx eax, byte ptr [eax + 0x10]
        mov  dword ptr [ebp - 0x10], eax
        lea  eax, [ebp - 0x18]
        push eax
        mov  edx, dword ptr [ebp - 0x18]
        mov  eax, dword ptr [ebp - 0x14]
        lea  ecx, [ebp - 0x14]
        call {HXTOHP:#x}
        mov  eax, dword ptr [ebp - 0x24]
        mov  cx, word ptr [eax + 0x13]
        not  ecx
        and  cx, word ptr [eax + 0x11]
        test cx, cx
        je   a_types
        push 0
        mov  edx, dword ptr [ebp - 0x18]
        mov  eax, dword ptr [ebp - 0x14]
        call {DAMAGE_ICONS:#x}
    a_types:
        mov  eax, dword ptr [ebp - 0x24]
        mov  cx, word ptr [eax + 0x13]
        test cx, cx
        je   a_hurt
        push 1
        mov  edx, dword ptr [ebp - 0x18]
        mov  eax, dword ptr [ebp - 0x14]
        call {DAMAGE_ICONS:#x}
    a_hurt:
        cmp  dword ptr [ebp - 0x10], 0
        jle  a_exec
        mov  eax, dword ptr [ebp - 0x38]
        mov  eax, dword ptr [eax + 0x60]
        mov  dl, 4
        call {SET_ACTION:#x}
        mov  eax, dword ptr [ebp - 0x38]
        mov  edx, dword ptr [ebp - 0x10]
        call {HIT_BLOOD:#x}
    a_exec:
        mov  edx, dword ptr [ebp - 0x24]
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0xe4]
        call {EXEC_CA:#x}
        mov  eax, dword ptr [ebp - 0x24]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
    a_skip:
        inc  edi
        cmp  edi, {HEXES}
        jne  a_hex
    a_out:
        pop  edi
        pop  esi
        pop  ebx
        jmp  {LANDING_DONE:#x}

    a_unit:
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {GETMAPLEVEL:#x}
        test eax, eax
        je   u_no
        cmp  esi, dword ptr [eax + {L_W:#x}]
        jae  u_no
        cmp  edi, dword ptr [eax + {L_H:#x}]
        jae  u_no
        mov  edx, esi
        mov  ecx, edi
        call {GETFIELD:#x}
        test eax, eax
        je   u_no
        mov  edx, {UNIT_HS:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        je   u_no
        mov  eax, dword ptr [eax + 0x1c]
        test eax, eax
        je   u_no
        test byte ptr [eax + 0x47], 1
        jne  u_no
        push eax
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        pop  eax
        jne  u_out
    u_no:
        xor  eax, eax
    u_out:
        pop  edi
        pop  esi
        ret

    a_undead:
        push esi
        push edi
        mov  esi, eax
        mov  edx, {DISCIPLINE:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  d_no
        mov  edi, dword ptr [esi + 0x4c]
        test edi, edi
        je   d_no
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x114]
        cmp  al, 2
        jae  d_no
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xa4]
        cmp  al, {UNDEAD_RACE:#x}
        je   d_yes
        mov  eax, edi
        mov  edx, {UNDEAD_ABIL:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        jne  d_yes
    d_no:
        xor  eax, eax
        jmp  d_out
    d_yes:
        mov  eax, 1
    d_out:
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER, "HSSET": VAR_HSSET, "MAP": VAR_MAP,
                                "SEED": VAR_SEED, "DAMAGECA": VAR_DAMAGECA})


def c_outline(va):
    """At TRangedPathHS.Show's default case: [ebp-4] the path HS, [ebp+8] the image index."""
    return asm(f"""
        push ecx
        push edx
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x18]
        call {GET_TCU:#x}
        xor  ecx, ecx
        test eax, eax
        je   o_done
        cmp  dword ptr [eax + 0x34], {AB_CAST:#x}
        jne  o_done
        cmp  dword ptr [eax + 0x38], {TURN_UNDEAD}
        jne  o_done
        inc  ecx
    o_done:
        test ecx, ecx
        pop  edx
        pop  ecx
        jne  {OUTLINE7:#x}
        mov  eax, dword ptr [ebp + 8]
        push eax
        mov  eax, dword ptr [ebp - 4]
        jmp  {OUTLINE_RESUME:#x}
    """, va)


BUILDERS = [("skip", c_skip), ("area", c_area), ("outline", c_outline)]
# the caves the hooks jump to keep their addresses, so a re-tune applies over an install
PINNED = {"skip": 0x0044F000, "area": 0x0044F040, "outline": 0x0044F270}


def layout():
    blobs = []
    for name, b in BUILDERS:
        A[name] = PINNED[name]
        blobs.append(("cave_" + name, A[name], b(A[name])))
    spans = sorted((va, va + len(blob)) for _n, va, blob in blobs)
    assert all(a1 <= b0 for (_a0, a1), (b0, _b1) in zip(spans, spans[1:])), "caves overlap"
    assert spans[-1][1] <= SLOT[1], "slot overflow"
    return blobs


def rng_sites(blobs):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    out = []
    for _n, va, blob in blobs:
        out += [i.address for i in md.disasm(blob, va) if i.mnemonic == "call" and i.op_str == "%#x" % RANDOM]
    return out


RNG_SITES = (0x0044F0D0,)


def checks(d):
    o = P.va2off(bytearray(d), SPELLTYPES + TURN_UNDEAD)
    if d[o] != 0x07:
        sys.exit("ABORT: SpellTypes[%d] is %#x, not the single-unit class 7" % (TURN_UNDEAD, d[o]))
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    if ability_names.names().get(DISCIPLINE, "Mental Discipline") != "Mental Discipline":
        sys.exit("ABORT: ability_names gives %#x another name" % DISCIPLINE)


def main():
    blobs = layout()
    hooks = []
    for name, (va, orig) in SITES.items():
        orig = bytes.fromhex(orig)
        hooks.append((va, orig, b"\xE9" + struct.pack("<i", A[name] - (va + 5)) + b"\x90" * (len(orig) - 5)))
    d = open(P.TARGET, "rb").read()
    checks(d)
    from build_deathfire_tc import interior_jumps
    bad = interior_jumps(d, [(va, va + len(bytes.fromhex(o))) for va, o in SITES.values()])
    if bad:
        sys.exit("ABORT: jumps into a hook's interior: " + ", ".join("%08X->%08X" % x for x in bad))
    found = rng_sites(blobs)
    if tuple(found) != RNG_SITES:
        sys.exit("ABORT: RNG_SITES are stale: %s" % " ".join("%08X" % a for a in found))
    print("  interior sweep: no branch lands inside a displaced range")
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_turnundead_area_tc -- area Turn Undead (AoWTCPCK)", hooks, blobs, SLOT, [])


if __name__ == "__main__":
    main()
