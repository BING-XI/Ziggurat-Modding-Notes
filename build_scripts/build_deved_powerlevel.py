#!/usr/bin/env python3
r"""
A "POWERLEVEL" READOUT ON THE HEROIC TABS OF UNIT PROPERTIES   (AoWDevEd.exe -> AoWzEd.exe)

Owner's request 2026-12-13: the ratings of Zig notes/14-ability-ratings.md "for each hero option
which you've cooked up, displayed on their tabs.  Not an actual game mechanic at all, just a UI
readout in the editor."  Unit Properties > Statistics > Rank Abilities, on each of the three Heroic
tabs: one label under the six stat spinners, "Powerlevel: 4.25".  It is worked out again each time
the tab is filled, a spinner changes or the Ability Editor has re-listed the option, so it follows
the owner's edits.  Nothing is saved with the unit, and the game does not read it.

2026-12-15, THE ALWAYS SET RETIRED (owner): held and maxheld walk the four rank owners only, where
they walked five.  Re-applied after build_deved_heroicchoice.py's own re-apply (old --undo, that
script's --apply, this --apply, build_zigeditor.py --apply; rehearsed on a copy): AoWDevEd.exe
b11dee7c1f621c78f5be827631f92ccf, AoWzEd.exe e6c7432209c7e44638278670b99da068.  What an option shows
did not move with the data: the 41 Marksmanship options build_heroic_always_off.py took down one
level stand as far above gold as they stood above the Always level.  Tested by launch only.

THE NUMBER is the option's worth by the ratings file, in twenty-fourths of a point, so that every
rating in that file is a whole number: each ability at its rating (a levelled one at its rating a
level, for the levels it stands above what the type reaches on its four rank tabs; the Always tab
was counted with them until the owner ruled it out, 2026-12-15), plus the six deltas at ATK/DEF/DAM
1, RES 0.5 and HP/MV 0.125 a point.  The file's special cases are carried:
- Marksmanship 2.5 a level on a type that holds a weak ranged attack (Archery, Hurl Stones, Poison
  Darts) or has one in the same option, else 2; and nothing when the option brings the type's first
  ranged attack, which is worth its own rating alone.
- Thaumaturgy 0.5 a level on a type holding at most one other ability (Strike, Marksmanship, Vision
  and Spell Casting not counted), else 1.  Channeling 1 a level only on a type holding Spell
  Casting.  Mental Discipline 4 on an Undead type (its name starts "Undead "), else 1.5.  Mirror
  Image 3.5 at III: 28 a level.
Shown as a whole number and the twenty-fourths rounded to two decimals (".125", ".375", ".625" and
".875" exact); an option that is a net loss shows a minus.

FLAT and PER below are the file's figures.  Every run reads the file back and lists any ability
the two weigh differently; --apply refuses while they differ.  When a rating moves there, move it
here and re-apply.

    target   Ziggurat\AoWDevEd.exe          (then build_zigeditor.py --apply -> AoWzEd.exe)
    code     0x00510800 .. 0x005111FF       `.mtb`, inside the DEAD TMAINFORM DFM master
             (file 0x10BE00), directly above build_deved_spellgroups.py's window; 2445 B of
             it.  The window holds no `TPF0` and no `\x08MaxValue\x02`; its original bytes are
             embedded below and --undo restores them.
    data     none -- no global.  The label is a field of the form, and the spinners' handler is
             bound at run time.
    roll     NONE -- no random number is drawn or inherited.

THE FORM GROWS BY ONE FIELD
    TUnitResourceEditForm instance size (VMT-0x1C, 0x004107D4) 0x30C -> 0x310: +0x30C the label.
    In the instance, not a global, as build_deved_heroicchoice.py keeps its twelve controls, so
    that a new form can never see a freed one's control.  THAT SITE IS THAT SCRIPT'S H1: with this
    installed its dry run reads H1 as foreign, and it refuses --apply and --undo.  Undo this first.

HOOKS                                          (ImageBase 0x400000, fixed; absolute operands)
    P1 0x004107D4  the instance size, 0x30C -> 0x310.
    P2 0x00410F75  the tab fill's `call ListAbilities` (5 B) -> `call cave_tail`: the list as
                   before, then cave_power, back in the fill, whose own pops and ret stay.  Reached
                   from FormCreate and from every tab change (build_deved_heroicchoice.py's H2, H3).
                   (The first build took the fill's last nine bytes, pops and ret included, into
                   the cave and left the call's return address on the stack: it returned into the
                   form object and the editor raised "External exception C000001D" on opening a
                   unit, the owner's report of 2026-12-14.  Five bytes, nothing moved.)
    P4 0x00411035  AbilityBtnClick's re-list (`call ListAbilities`, once the Ability Editor has
                   returned, on OK and on Cancel alike) -> `call cave_relist`.
    At run time cave_power points the six spinners' OnChange (+0x128), once per form, from that
    script's cave_spin (its address is taken from its module at build time and the live window is
    checked against it) to cave_spin2, which calls cave_spin and then cave_power.  No byte of that
    script's cave is touched.
    Audited by the script on every run: no .reloc entry in a hook window or the code window, no
    branch anywhere in CODE landing strictly inside P2 or P4, and nothing in CODE pointing into the
    code window but P2 and P4.

HOW IT READS AN OPTION   (all through what the editor imports already; nothing added to .idata)
    where      the resource [form + F_RES]; option k's owner [res + 0x54 + 4k], its six deltas as
               signed bytes at res + 0x60 + 6k; the four rank owners at res + 0x38..+0x44
               (heroicchoice.py; the Always owner at +0x74 was a fifth until 2026-12-15).
    holds      the owner's bitset: [owner + 8], its size [owner + 0xC] (highest id + 1), as that
               script's cave_add reads it.
    a level    TAbilityControl.GetAbility (thunk 0x00401C18; the control is
               [[IAT 0x00432898 AoWE.AoWHSSet] + 0x80]), then the ability's virtual +0x70 with
               EDX = the owner: TAbilityOwner.GetAbLevel's own two steps (AoWEPACK.dpl
               0x5574FD44).  The level gained is the option's level less the highest the type
               already holds.
    the name   TUnitResource.GetUnitName (thunk 0x00401D98; EAX = the resource, EDX = @result).
    a caption  SysUtils.IntToStr (EAX = value, EDX = @result: VCL30.dpl 0x4130B144), then
               System.@LStrCat3, @LStrCat and @LStrClr through the IAT, and TControl.SetText
               (thunk 0x00401568).  The label is a TLabel (IAT 0x00432654), made as that script
               makes its six, at (192,110) 130x13 and hidden until a value is in it.

Couplings: requires build_deved_heroicchoice.py and needs `.mtb` executable
(build_deved_listarrows.py).  Its module is imported, never run.  Undo this before it.

    python build_scripts/build_deved_powerlevel.py            dry run + state
    python build_scripts/build_deved_powerlevel.py --apply    then: build_zigeditor.py --apply
    python build_scripts/build_deved_powerlevel.py --undo     then: build_zigeditor.py --apply
    python build_scripts/build_deved_powerlevel.py --dis
"""
import argparse, base64, hashlib, os, re, struct, subprocess, sys, zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zigexe                       # noqa: E402
import heroicchoice as G            # noqa: E402
import build_deved_heroicchoice as HC  # noqa: E402  (constants and helpers; its main() is not run)

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
TARGET = os.path.join(GAME, zigexe.SRC_EDITOR)
LIVE = os.path.join(GAME, zigexe.LIVE_EDITOR)
RATINGS = os.path.join(HERE, "..", "Zig notes", "14-ability-ratings.md")
BASE = HC.BASE
PE, lstr = HC.PE, HC.lstr

CAVE, CAVE_END, CAVE_FILE = 0x00510800, 0x00511200, 0x0010BE00
WIN_SHA = "4a3ff22d5f6377a3"
WIN_ORIG_B64 = (
    "eNq1VdtvHFcZd01o1SgCgajEW3lJ1RdKVaSq0JjGGzdxErtOcUJ4QcjCbu3EtS3YqPDCA6pUBCoPoDaKg9fZy+zOzM7tzJk5c58zl52ZvXjjXcfeTdep"
    "6J/CZwWkIFWigfSn8x2dueic7/L7fqdCJDm1fI0TQ2wKBWYnarT9RuoGpY83xSJjK1pouoaoVAt3mm6o8fJOlB72D7pZK3b8QDMjYtsyFoqMh3QLFqVq"
    "rVjWZcQVivx2USrVJIZt+uFu0vQwga1Cy3GwthPFsxen6b9x8+O/JYaHqrxYroamY0hI4wRTUFKXJg5tWK4jamqZ1WqCJaq6KEeubyNN50SKDR8brTBx"
    "MDFlFBArc6hc4SCWQDebXmBJGIsy8/dtcEMXZFNSXKzvNTuR48H/nRAipbFHZy+co/+Jj/78oVJhe1nbRFrD8n3NkCq11PIyl0bYUsqsgzQX6a6EwStV"
    "lFphIyQ2YUWlwolMzUC4YXtUN+E3o64ghoOIHKzD+9B2ylvbiOVsTHxieTCw4WE984PIdEwFX5q9SL8If/zwA8iGZxhEVDEr1AolT9ERw5ZvbpZubRmC"
    "3PZDW0IhIlQjvaxjq0bD9B1Fiyy3n3USl4oMu5u2EC/aSOdLFQeC4uoWwq5mYF6wZESJmVheZNqdOIHEdqPk7be+2JmH+MtHf/IMB/OSKWOouM4KzK0t"
    "mal6KvFVAzO8XGLvBule2kls77C/5yiEGnZoe5BzrsJAemWurqu41+0ammYhDQsyV6x4SGM2t1tQGZVYEhIrLCStRcOr82/T/4YP/vB7S8GJG9QKZU+z"
    "On4E26q8QFXCbRbbJgWq97ImqcttL86cYNDtmZgQRSWQB8P0DAsJkiop3VZHl5XAcFxVlxkWOCkzfNsNVZYHzruqMT83S78cbuQ3IpfyZQaOhmbJvACK"
    "5WMC6bJ4OdRtIEZsuDt+o5e0LKQaSMWi1PBCalhEUhKfUssNTBs6KPVoAB7WOCKrTT/KHN8UFY2TfvrWDH0cLC8v2go2RfVumN3LunKFjS3XFhV+qwxV"
    "A95+1h94mvHZ/hCKBc3VimPgxhHhVS31/DaN1brk6GZgWlCy1AvFGrvf2sU10dfMuUda+8tjbe3a3TiBXoC2zWikCQquCS0vDPCRyESm+/lgFNtBJ067"
    "cbrX6XLbJcLL4FLqB4VPbqlVHrH1XtLstzs7cTrq3YPZUcnczEX6v2J94xoQ1ZBx7FIIFmQNzkK1uiujxPRcRZNKrF6XLeALw5qSGugGyGlxsyCUQTl1"
    "IiCQBSjZvWwnsFwQruk3z9D/DyvXlgLTaTeyVpr2WztHOqZoDmgvJ2//9ZPizdugotXb23ZdYTYLmBMaLkWiLFU56PrdZrsZQWNHmUd3Gun02Sn6JHD9"
    "+juR7ZuymgVh4gcNh4Ke1ApFqcxyxbJwp6JVQQdqvqIxW3cCy0mCSOHqjqpBILutTjtJ+2nrwrk36ZPD+sYq4oXR3gE1HSKpDiJwf5G6xG6XUY0HabIE"
    "pLN1W1HhusF1KTLsJo1BKIb9/U8PBjPnp+mTxnvvXReYGhAyNFwfm5XbBZWtA9tdleh1MbO9UAOKWERUYmLDxfpgb+DpduQHF86fpV8Nfrnwi5/9/MqV"
    "y/OXLs3NzlycnZk5cyaXy00+HJOTp0+ffmNi4vU3fjIB64mJU7nJ01NTucc64pm5tTOrK7+6/syJ+bX193P5h09jYycuz28sLS3mbuTz62snHlm/dmxm"
    "6Z38+PjXLq9vjL/w9asri/nl8amnp5dW3l3Oj588Nr2yln/62asLv8kvrS6sLR6fXF1dfx+mKxvPHj/36/UbG+fXFpd+O/7UsbOrC3l4tfq7jeWXphby"
    "C8d//O2xsVfBcrNH8xFeBXsR7GWw74E9Nfbdhx/+9f1RPFbUB8Ph/dHhcDR68I/Ph4eH+wcHB/c/vf/gwf5gcH80GoxG+4Phbq/f37vX7fXv9np7w6Hl"
    "ul9RleHolydzL72ee+XUqedfePH57//gW9957uRrPzr5yg9PfOOb/wRkbaNF"
)

# ---- the form (build_deved_heroicchoice.py) ---------------------------------------------------
F_RES, F_TABS, F_CURTAB, F_SPINS = HC.F_RES, HC.F_TABS, HC.F_CURTAB, HC.F_SPINS
INSTSIZE_VA = HC.INSTSIZE_VA
INST_OLD, INST_NEW = HC.INST_NEW, HC.INST_NEW + 4      # 0x30C -> 0x310
F_POWER = HC.INST_NEW                                 # this feature's one field: the TLabel
OWNER0, STATS_OFF, NSTATS = G.OWNER_OFFS[0], G.STATS_OFF, G.NSTATS
RANK_OFFS = (0x38, 0x3C, 0x40, 0x44)                   # the None, Copper, Silver and Gold owners
SPIN_ONCHANGE = 0x128                                 # TSpin.OnChange.Code (Data at +0x12C is the form)

# ---- VCL and AoWEPACK, all imported by the editor already ------------------------------------
IAT_TLABEL, IAT_SETVISIBLE, TH_SETTEXT = HC.IAT_TLABEL, HC.IAT_SETVISIBLE, HC.TH_SETTEXT
IAT_LSTRCAT, IAT_LSTRCAT3, IAT_LSTRCLR, IAT_INTTOSTR = 0x004320DC, 0x004320D8, 0x004320F4, 0x00432464
TH_GETABILITY, TH_GETUNITNAME, TH_LISTABILITIES, IAT_HSSSET = 0x00401C18, 0x00401D98, 0x00401C08, 0x00432898
LBL_LEFT, LBL_TOP, LBL_W, LBL_H = 192, 110, 130, 13   # under the third spinner row (it ends at 104; the list at 133)

# ---- the ratings, in points: Zig notes/14-ability-ratings.md, checked against it every run ----
FLAT = {   # Wayfaring
    0x01: 5, 0x3B: 4, 0x36: 4, 0x42: 2, 0x1A: 2, 0x02: 1.5, 0x05: 1.5, 0x24: 1.5, 0x27: 1.5,
    0x29: 1.5, 0x03: 1, 0x04: 1, 0x2A: 1, 0x2B: 1, 0x7D: 1, 0xC0: 0.5, 0x44: 0.5, 0x45: 0.5,
    0x6D: 0.5, 0x9F: 0.5,
    # Resistances
    0x0D: 5, 0x4D: 5, 0xBA: 5, 0x06: 4, 0xB1: 4, 0x52: 3.5, 0x07: 2.5, 0x08: 2.5, 0x43: 2.5,
    0x31: 2.5, 0x0B: 2, 0x0A: 2, 0x09: 2, 0x0C: 2, 0x4B: 2, 0xC9: 2, 0xC7: 1.5, 0xB0: 1.5,
    # Melee
    0x73: 4, 0xC8: 4, 0xCF: 4, 0x0F: 4, 0x6F: 3.5, 0x76: 3.5, 0x77: 3, 0x10: 3, 0x12: 3, 0x33: 3,
    0x72: 3, 0x74: 2.5, 0x71: 2.5, 0x70: 2.5, 0x92: 2.5, 0x93: 2.5, 0x0E: 2.5, 0x13: 2.5, 0xBD: 2.5,
    0xC5: 2.5, 0x69: 2, 0xCA: 2, 0x11: 2, 0x38: 2, 0x14: 1.5, 0x75: 1.5,
    # Ranged
    0x2C: 4, 0x2D: 4, 0xBE: 4, 0xD0: 4, 0x39: 3.5, 0x16: 3.5, 0x18: 3.5, 0x79: 3.5, 0xBF: 3.5,
    0xC1: 3.5, 0x78: 3, 0x7A: 3, 0x7B: 3, 0x7C: 3, 0x21: 3, 0x37: 3, 0x1F: 3, 0x3E: 3, 0x1E: 3,
    0x19: 2.5, 0x3D: 2.5, 0x3A: 2.5, 0xC4: 2.5,
    # Magic
    0xCB: 5, 0x23: 4.5, 0x1C: 3.5, 0x28: 3, 0x1B: 3, 0x6A: 3, 0x25: 2, 0x2F: 2, 0x1D: 2, 0x94: 2,
    0xC2: 1, 0xAB: 1.5, 0xAA: 1.5}
for _a in range(0x56, 0x5B):                     # the five Breaths
    FLAT[_a] = 4
for _a in range(0x8A, 0x92):                     # Concealment (0x91) and the seven terrain concealments
    FLAT[_a] = 0.5
for _a in (0x46, 0x47, 0x48, 0x49, 0x4A, 0x4C):  # six of `46`-`4C`: the Protections; Magic Protection (4B) is 2
    FLAT[_a] = 1.5
for _a in range(0xAC, 0xB0):                     # Evoker, Conjurer, Enchanter, Ritualist
    FLAT[_a] = 1.5
for _a in range(0xB3, 0xBA):                     # the seven Weaknesses
    FLAT[_a] = -1.5
PER = {0xC6: 28, 0x26: 48, 0x2E: 72, 0x34: 60, 0x40: 12, 0x3C: 36}         # a level, n24
MARKS_WEAK, MARKS_NORMAL = 60, 48                # Marksmanship (0x20) a level, n24
THAUM_FEW, THAUM_MANY = 12, 24                   # Thaumaturgy (0xCD) a level
CHANNEL = 24                                     # Channeling (0xCE) a level, with Spell Casting held
MD_UNDEAD = 96                                   # Mental Discipline (0xC7) on an Undead type
LEVELLED = (0x20, 0x26, 0x2E, 0x34, 0x3C, 0x40, 0xC6, 0xCD, 0xCE)   # only classes with a level getter
RANGED = tuple(range(0x56, 0x5B)) + (0x2C, 0x2D, 0xBE, 0xD0, 0x39, 0x16, 0x18, 0x79, 0xBF, 0x78, 0x7A,
                                     0x7B, 0x7C, 0x21, 0x37, 0x1F, 0x3E, 0x1E, 0x19, 0x3D, 0x3A)
W24 = (24, 24, 24, 3, 3, 12)          # Attack, Defense, Damage, Hits, Moves, Resistance: a point, in n24
SUFFIX = (".0", ".04", ".08", ".125", ".17", ".21", ".25", ".29", ".33", ".375", ".42", ".46", ".5",
          ".54", ".58", ".625", ".67", ".71", ".75", ".79", ".83", ".875", ".92", ".96")

VAL = [0] * 256                      # n24: an ability's rating, or its rating a level
for _a, _v in FLAT.items():
    assert _a not in PER and _v * 24 == int(_v * 24), hex(_a)
    VAL[_a] = int(_v * 24)
for _a, _v in PER.items():
    VAL[_a] = _v
assert not set(PER) & set(FLAT) and set(LEVELLED) == set(PER) | {0x20, 0xCD, 0xCE}

HOOKS = {   # name: (va, the bytes as they stand with build_deved_heroicchoice.py installed)
    "P1": (INSTSIZE_VA, struct.pack("<I", INST_OLD)),
    "P2": (0x00410F75, bytes.fromhex("e88e0cffff")),
    "P4": (0x00411035, bytes.fromhex("e8ce0bffff")),
}
INTERIOR = ("P2", "P4")
CODE = ("has", "lvl", "held", "maxheld", "gain", "score", "show", "makelabel", "power", "spin2",
        "tail", "relist")


def mask(ids):
    m = bytearray(32)
    for a in ids:
        m[a >> 3] |= 1 << (a & 7)
    return bytes(m)


def asm(src, va):
    """Keystone, strict.  Keystone leaves out a line it cannot assemble and says so only in its
    statement count, so that count (a blank line is a statement, a label is a statement, and a
    label with an instruction behind it is two) and a second read of the bytes with capstone are
    each checked against the source."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    lines = src.splitlines()
    want = sum(1 for s in lines if s.strip() and not s.strip().endswith(":"))
    both = sum(1 for s in lines if re.match(r"\s*\w+:\s*\S", s))
    enc, n = Ks(KS_ARCH_X86, KS_MODE_32).asm(src, va)
    got = len(list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(bytes(enc or b""), va)))
    assert enc is not None and n == len(lines) + both and got == want, \
        "a line did not assemble (%d statements for %d lines, %d read back of %d):\n%s" % (
            n, len(lines) + both, got, want, src)
    return bytes(enc)


class Layout(HC.Layout):
    """build_deved_heroicchoice.py's, starting in this script's window."""

    def __init__(self):
        HC.Layout.__init__(self)
        self.va = CAVE

    def blob(self):
        out = bytearray()
        for _n, va, b in self.parts:
            out += b"\xcc" * (va - CAVE - len(out)) + b
        assert CAVE + len(out) <= CAVE_END, "cave overflows its window"
        return bytes(out)


def build():
    L = Layout()
    lit = {}
    for s in ("Powerlevel: ", "Powerlevel: -"):
        b, k = lstr(s)
        L.add("lit:" + s, b)
        lit[s] = L.sym["lit:" + s] + k
    suf = []
    for s in SUFFIX:
        b, k = lstr(s)
        L.add("suf:" + s, b)
        suf.append(L.sym["suf:" + s] + k)
    L.add("t_suffix", struct.pack("<%dI" % len(suf), *suf))
    L.add("t_val", struct.pack("<256h", *VAL))
    L.add("t_lev", mask(LEVELLED))
    L.add("t_ranged", mask(RANGED))
    L.add("t_ranks", struct.pack("<4I", *RANK_OFFS))
    L.add("t_w", struct.pack("<6I", *W24))
    S = L.sym
    PRE, PRE_NEG = lit["Powerlevel: "], lit["Powerlevel: -"]
    UNDEAD = struct.unpack("<I", b"Unde")[0]
    t_suffix, t_val, t_lev, t_ranged, t_ranks, t_w = (S["t_suffix"], S["t_val"], S["t_lev"],
                                                       S["t_ranged"], S["t_ranks"], S["t_w"])

    # has: EAX = an ability owner, EDX = an id -> AL = the owner holds it
    L.add("has", asm("""
        test eax, eax
        je   none
        mov  ecx, dword ptr [eax + 8]
        test ecx, ecx
        je   none
        cmp  edx, dword ptr [eax + 0xc]
        jae  none
        bt   dword ptr [ecx], edx
        setb al
        movzx eax, al
        ret
    none:
        xor  eax, eax
        ret
    """, L.va))
    # lvl: EAX = an ability owner, EDX = an id -> EAX = the ability's level there
    L.add("lvl", asm(f"""
        push eax
        push edx
        mov  eax, dword ptr [{IAT_HSSSET:#x}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x80]
        pop  edx
        call {TH_GETABILITY:#x}
        pop  edx
        test eax, eax
        je   none
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x70]
        ret
    none:
        xor  eax, eax
        ret
    """, L.va))
    has, lvl = S["has"], S["lvl"]

    # held: EBX = the resource, EDX = an id -> AL = one of its four rank owners holds it
    L.add("held", asm(f"""
        push esi
        xor  esi, esi
    again:
        mov  eax, dword ptr [{t_ranks:#x} + esi*4]
        mov  eax, dword ptr [ebx + eax]
        test eax, eax
        je   next
        call {has:#x}
        test al, al
        jne  yes
    next:
        inc  esi
        cmp  esi, 4
        jb   again
        xor  eax, eax
        pop  esi
        ret
    yes:
        mov  eax, 1
        pop  esi
        ret
    """, L.va))
    # maxheld: EBX = the resource, EDX = an id -> EAX = the highest level the four rank owners reach
    L.add("maxheld", asm(f"""
        push esi
        push edi
        mov  esi, edx
        xor  edi, edi
        push 0
    again:
        mov  ecx, dword ptr [esp]
        mov  eax, dword ptr [{t_ranks:#x} + ecx*4]
        mov  eax, dword ptr [ebx + eax]
        test eax, eax
        je   next
        mov  edx, esi
        call {lvl:#x}
        cmp  eax, edi
        jle  next
        mov  edi, eax
    next:
        inc  dword ptr [esp]
        cmp  dword ptr [esp], 4
        jb   again
        add  esp, 4
        mov  eax, edi
        pop  edi
        pop  esi
        ret
    """, L.va))
    held, maxheld = S["held"], S["maxheld"]

    # gain: ESI = the option's owner, EDI = an id, EBX = the resource -> EAX = the levels it adds
    L.add("gain", asm(f"""
        mov  eax, esi
        mov  edx, edi
        call {lvl:#x}
        push eax
        mov  edx, edi
        call {maxheld:#x}
        pop  edx
        sub  edx, eax
        mov  eax, edx
        ret
    """, L.va))
    gain = S["gain"]

    # score: EAX = the form -> EAX = the shown option's power, in twenty-fourths of a point.
    #   locals: -4 option k; -8 the unit's name (an AnsiString, cleared before leaving); -0xC flags
    #   (1 the option brings a first ranged attack, 2 a weak ranged attack is held or in the option,
    #   4 Spell Casting is held, 8 an Undead type); -0x10 the power; -0x14 how many ids the option
    #   spans; -0x18 how many other abilities the type holds.  A weak ranged attack is Archery,
    #   Hurl Stones or Poison Darts (0x16, 0x19, 0x3D).  The count leaves out Strike, Marksmanship,
    #   Vision and Spell Casting (0x15, 0x20, 0x40, 0x34)
    L.add("score", asm(f"""
        push ebp
        mov  ebp, esp
        add  esp, -0x18
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 8], 0
        mov  dword ptr [ebp - 0xc], 0
        mov  dword ptr [ebp - 0x10], 0
        mov  ebx, dword ptr [eax + {F_RES:#x}]
        test ebx, ebx
        je   out
        movzx ecx, byte ptr [eax + {F_CURTAB:#x}]
        and  ecx, 0x7f
        sub  ecx, 4
        cmp  ecx, 3
        jae  out
        mov  dword ptr [ebp - 4], ecx
        imul esi, ecx, {NSTATS}
        lea  esi, dword ptr [ebx + esi + {STATS_OFF:#x}]
        xor  edi, edi
    delta:
        movsx eax, byte ptr [esi + edi]
        imul eax, dword ptr [{t_w:#x} + edi*4]
        add  dword ptr [ebp - 0x10], eax
        inc  edi
        cmp  edi, {NSTATS}
        jb   delta
        mov  edx, 0x16
        call {held:#x}
        test al, al
        je   w1
        or   dword ptr [ebp - 0xc], 2
    w1: mov  edx, 0x19
        call {held:#x}
        test al, al
        je   w2
        or   dword ptr [ebp - 0xc], 2
    w2: mov  edx, 0x3d
        call {held:#x}
        test al, al
        je   w3
        or   dword ptr [ebp - 0xc], 2
    w3: mov  edx, 0x34
        call {held:#x}
        test al, al
        je   w4
        or   dword ptr [ebp - 0xc], 4
    w4: xor  edi, edi
        xor  esi, esi
    tally:
        mov  edx, esi
        call {held:#x}
        test al, al
        je   tallied
        cmp  esi, 0x15
        je   tallied
        cmp  esi, 0x20
        je   tallied
        cmp  esi, 0x40
        je   tallied
        cmp  esi, 0x34
        je   tallied
        inc  edi
    tallied:
        inc  esi
        cmp  esi, 256
        jb   tally
        mov  dword ptr [ebp - 0x18], edi
        lea  edx, dword ptr [ebp - 8]
        mov  eax, ebx
        call {TH_GETUNITNAME:#x}
        mov  eax, dword ptr [ebp - 8]
        test eax, eax
        je   named
        cmp  dword ptr [eax - 4], 7
        jb   named
        cmp  dword ptr [eax], {UNDEAD:#x}
        jne  named
        cmp  word ptr [eax + 4], 0x6461
        jne  named
        cmp  byte ptr [eax + 6], 0x20
        jne  named
        or   dword ptr [ebp - 0xc], 8
    named:
        lea  eax, dword ptr [ebp - 8]
        call dword ptr [{IAT_LSTRCLR:#x}]
        mov  ecx, dword ptr [ebp - 4]
        mov  esi, dword ptr [ebx + ecx*4 + {OWNER0:#x}]
        test esi, esi
        je   out
        mov  eax, dword ptr [esi + 0xc]
        cmp  eax, 256
        jbe  span
        mov  eax, 256
    span:
        mov  dword ptr [ebp - 0x14], eax
        xor  edi, edi
    first:
        cmp  edi, dword ptr [ebp - 0x14]
        jae  second
        mov  eax, esi
        mov  edx, edi
        call {has:#x}
        test al, al
        je   seen
        mov  eax, edi
        shr  eax, 3
        movzx eax, byte ptr [{t_ranged:#x} + eax]
        bt   eax, edi
        jnc  weak
        mov  edx, edi
        call {held:#x}
        test al, al
        jne  seen
        or   dword ptr [ebp - 0xc], 1
        jmp  seen
    weak:
        cmp  edi, 0x16
        je   weakyes
        cmp  edi, 0x19
        je   weakyes
        cmp  edi, 0x3d
        jne  seen
    weakyes:
        or   dword ptr [ebp - 0xc], 2
    seen:
        inc  edi
        jmp  first
    second:
        xor  edi, edi
    value:
        cmp  edi, dword ptr [ebp - 0x14]
        jae  out
        mov  eax, esi
        mov  edx, edi
        call {has:#x}
        test al, al
        je   valued
        mov  eax, edi
        shr  eax, 3
        movzx eax, byte ptr [{t_lev:#x} + eax]
        bt   eax, edi
        jc   levelled
        movsx eax, word ptr [{t_val:#x} + edi*2]
        cmp  edi, 0xc7
        jne  addflat
        test dword ptr [ebp - 0xc], 8
        je   addflat
        mov  eax, {MD_UNDEAD}
    addflat:
        add  dword ptr [ebp - 0x10], eax
        jmp  valued
    levelled:
        cmp  edi, 0x20
        je   marks
        cmp  edi, 0xcd
        je   thaum
        cmp  edi, 0xce
        je   channel
        movsx ecx, word ptr [{t_val:#x} + edi*2]
        jmp  gained
    marks:
        test dword ptr [ebp - 0xc], 1
        jne  valued
        mov  ecx, {MARKS_NORMAL}
        test dword ptr [ebp - 0xc], 2
        je   gained
        mov  ecx, {MARKS_WEAK}
        jmp  gained
    thaum:
        mov  ecx, {THAUM_MANY}
        cmp  dword ptr [ebp - 0x18], 1
        ja   gained
        mov  ecx, {THAUM_FEW}
        jmp  gained
    channel:
        test dword ptr [ebp - 0xc], 4
        je   valued
        mov  ecx, {CHANNEL}
    gained:
        push ecx
        call {gain:#x}
        pop  ecx
        imul eax, ecx
        add  dword ptr [ebp - 0x10], eax
    valued:
        inc  edi
        jmp  value
    out:
        mov  eax, dword ptr [ebp - 0x10]
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """, L.va))
    score = S["score"]

    # show: EBX = the form, EAX = the power (n24) -> the label's caption, "Powerlevel: 4.25"
    #   locals: -4 the caption, -8 IntToStr's result, -0xC the twenty-fourths past the whole number
    L.add("show", asm(f"""
        push ebp
        mov  ebp, esp
        add  esp, -0xc
        push esi
        push edi
        mov  dword ptr [ebp - 4], 0
        mov  dword ptr [ebp - 8], 0
        mov  esi, eax
        mov  edi, {PRE:#x}
        test esi, esi
        jge  positive
        neg  esi
        mov  edi, {PRE_NEG:#x}
    positive:
        mov  eax, esi
        xor  edx, edx
        mov  ecx, 24
        div  ecx
        mov  dword ptr [ebp - 0xc], edx
        lea  edx, dword ptr [ebp - 8]
        call dword ptr [{IAT_INTTOSTR:#x}]
        lea  eax, dword ptr [ebp - 4]
        mov  edx, edi
        mov  ecx, dword ptr [ebp - 8]
        call dword ptr [{IAT_LSTRCAT3:#x}]
        lea  eax, dword ptr [ebp - 8]
        call dword ptr [{IAT_LSTRCLR:#x}]
        mov  edx, dword ptr [ebp - 0xc]
        test edx, edx
        je   whole
        lea  eax, dword ptr [ebp - 4]
        mov  edx, dword ptr [{t_suffix:#x} + edx*4]
        call dword ptr [{IAT_LSTRCAT:#x}]
    whole:
        mov  eax, dword ptr [ebx + {F_POWER:#x}]
        test eax, eax
        je   clear
        mov  edx, dword ptr [ebp - 4]
        call {TH_SETTEXT:#x}
    clear:
        lea  eax, dword ptr [ebp - 4]
        call dword ptr [{IAT_LSTRCLR:#x}]
        pop  edi
        pop  esi
        mov  esp, ebp
        pop  ebp
        ret
    """, L.va))
    show = S["show"]

    # makelabel: EBX = the form -> the form's label is made, placed and hidden (EBX, ESI, EDI kept)
    L.add("makelabel", asm(f"""
        push esi
        push edi
        mov  edx, dword ptr [ebx + {F_TABS:#x}]
        test edx, edx
        je   out
        mov  eax, dword ptr [{IAT_TLABEL:#x}]
        mov  dl, 1
        xor  ecx, ecx
        call dword ptr [eax + 0x24]
        mov  esi, eax
        mov  dword ptr [ebx + {F_POWER:#x}], eax
        mov  edx, dword ptr [ebx + {F_TABS:#x}]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x3c]
        mov  eax, esi
        push {LBL_W}
        push {LBL_H}
        mov  edx, {LBL_LEFT}
        mov  ecx, {LBL_TOP}
        mov  edi, dword ptr [esi]
        call dword ptr [edi + 0x4c]
        mov  eax, esi
        mov  edx, {PRE:#x}
        call {TH_SETTEXT:#x}
        mov  eax, esi
        xor  edx, edx
        call dword ptr [{IAT_SETVISIBLE:#x}]
    out:
        pop  edi
        pop  esi
        ret
    """, L.va))
    makelabel = S["makelabel"]

    # power: EAX = the form -> the label shows the current Heroic tab's power, or hides on another
    # tab.  On the way the six spinners' OnChange are pointed at spin2 (once per form).
    def power_asm(va, spin2_va):
        return asm(f"""
        push ebx
        push esi
        push edi
        mov  ebx, eax
        xor  ecx, ecx
    spin:
        cmp  ecx, 6
        jae  spun
        mov  eax, dword ptr [ebx + {F_SPINS:#x} + ecx*4]
        test eax, eax
        je   next
        mov  edx, dword ptr [eax + {SPIN_ONCHANGE:#x}]
        cmp  edx, {HC_SPIN:#x}
        je   retime
        cmp  edx, {spin2_va:#x}
        jne  next
    retime:
        mov  dword ptr [eax + {SPIN_ONCHANGE:#x}], {spin2_va:#x}
    next:
        inc  ecx
        jmp  spin
    spun:
        movzx esi, byte ptr [ebx + {F_CURTAB:#x}]
        and  esi, 0x7f
        sub  esi, 4
        cmp  esi, 3
        jae  hide
        cmp  dword ptr [ebx + {F_POWER:#x}], 0
        jne  have
        call {makelabel:#x}
        cmp  dword ptr [ebx + {F_POWER:#x}], 0
        je   done
    have:
        mov  eax, dword ptr [ebx + {F_POWER:#x}]
        mov  edx, 1
        call dword ptr [{IAT_SETVISIBLE:#x}]
        mov  eax, ebx
        call {score:#x}
        call {show:#x}
        jmp  done
    hide:
        cmp  dword ptr [ebx + {F_POWER:#x}], 0
        je   done
        mov  eax, dword ptr [ebx + {F_POWER:#x}]
        xor  edx, edx
        call dword ptr [{IAT_SETVISIBLE:#x}]
    done:
        pop  edi
        pop  esi
        pop  ebx
        ret
        """, va)

    va = L.va                                  # power names spin2, placed right after it
    L.add("power", power_asm(va, va + ((len(power_asm(va, 0)) + 15) & ~15)))
    L.add("spin2", asm(f"""
        push eax
        call {HC_SPIN:#x}
        pop  eax
        call {S["power"]:#x}
        ret
    """, L.va))
    L.add("tail", asm(f"""
        call {TH_LISTABILITIES:#x}
        mov  eax, esi
        call {S["power"]:#x}
        ret
    """, L.va))
    L.add("relist", asm(f"""
        call {TH_LISTABILITIES:#x}
        mov  eax, ebx
        call {S["power"]:#x}
        ret
    """, L.va))
    return L


HC_LAY = HC.build()                   # build_deved_heroicchoice.py's cave as it builds today
HC_SPIN = HC_LAY.sym["cave_spin"]     # its spinner OnChange


def hook_bytes(L):
    s = L.sym
    call = lambda va, dst, n: b"\xe8" + struct.pack("<i", dst - (va + 5)) + b"\x90" * (n - 5)
    v = {k: va for k, (va, _o) in HOOKS.items()}
    return {
        "P1": struct.pack("<I", INST_NEW),
        "P2": call(v["P2"], s["tail"], len(HOOKS["P2"][1])),
        "P4": call(v["P4"], s["relist"], len(HOOKS["P4"][1])),
    }


def state(pe, L, new):
    blob = L.blob()
    win = pe.read(CAVE, CAVE_END - CAVE)
    orig = zlib.decompress(base64.b64decode(WIN_ORIG_B64))
    assert hashlib.sha256(orig).hexdigest()[:16] == WIN_SHA and len(orig) == CAVE_END - CAVE, \
        "embedded window is corrupt"
    if win == orig:
        cave = "original"
    elif win[:len(blob)] == blob and win[len(blob):] == orig[len(blob):]:
        cave = "ours"
    else:
        cave = "FOREIGN"
    hooks = {}
    for k, (va, o) in HOOKS.items():
        cur = pe.read(va, len(o))
        hooks[k] = "vanilla" if cur == o else "installed" if cur == new[k] else "FOREIGN " + cur.hex(" ")
    return cave, hooks, orig


def heroic_installed(pe):
    """The live file holds build_deved_heroicchoice.py's cave exactly as it builds: so HC_SPIN is
    where its spinner handler is."""
    hb = HC_LAY.blob()
    return pe.read(HC.CAVE, len(hb)) == hb


def refs_into(pe, lo, hi):
    """Addresses in CODE that point into [lo, hi): rel32 call/jmp sources, absolute dwords."""
    base, code = pe.code()
    out = []
    for i in range(len(code) - 4):
        if code[i] in (0xE8, 0xE9):
            if lo < base + i + 5 + struct.unpack_from("<i", code, i + 1)[0] < hi:
                out.append(base + i)
        elif lo < struct.unpack_from("<I", code, i)[0] < hi:
            out.append(base + i)
    return out


def sec_flags(pe, va):
    """The section header's Characteristics of the section holding `va`."""
    opt = struct.unpack_from("<H", pe.d, pe.e + 20)[0]
    for i, (_nm, _vs, vaddr, rs, _raw) in enumerate(pe.secs):
        if vaddr <= va - BASE < vaddr + rs:
            return struct.unpack_from("<I", pe.d, pe.e + 24 + opt + 40 * i + 36)[0]
    return 0


def file_ratings():
    """{ability id: rating in twenty-fourths} as Zig notes/14-ability-ratings.md states it: the
    first figure of a table row's last cell, for every id its first two cells name (one row puts
    a range in the ability column).  A range (`46`-`4C`) fills an id only if no row of its own
    rates it."""
    solo, rng = {}, {}
    tok = re.compile(r"`([0-9A-Fa-f]{2})`(?:\s*[\u2013-]\s*`([0-9A-Fa-f]{2})`)?")
    for line in open(RATINGS, encoding="utf-8"):
        cells = line.split("|")
        if len(cells) < 6 or not tok.search(cells[1]):
            continue
        fig = re.search(r"-?\d+(?:\.\d+)?", cells[-2].replace("\u2212", "-"))
        if not fig:
            continue                                    # a "--" row: not rated
        v = int(round(float(fig.group(0)) * 24))
        for lo, hi in tok.findall(cells[1] + cells[2]):
            if hi:
                for a in range(int(lo, 16), int(hi, 16) + 1):
                    rng.setdefault(a, v)
            else:
                solo[int(lo, 16)] = v
    out = dict(rng)
    out.update(solo)
    return out


def ratings_drift():
    """[(id, the file's n24, the table's n24)] for every rated ability the two weigh differently."""
    if not os.path.exists(RATINGS):
        return None
    fr = file_ratings()
    out = []
    for a in sorted(set(fr) | {a for a, v in enumerate(VAL) if v}):
        mine = {0x20: MARKS_WEAK, 0xC6: PER[0xC6] * 3, 0xCD: THAUM_MANY, 0xCE: CHANNEL}.get(a, VAL[a])
        if fr.get(a, 0) != mine:
            out.append((a, fr.get(a, 0), mine))
    return out


def kill_aow():
    if os.environ.get("AOW_GAME_DIR"):
        return
    if os.name != "nt":             # Linux: by pid, leaving test copies under /tmp alone
        import aowepack_patch
        aowepack_patch.kill_aow()
        return
    for n in zigexe.LOCKING_PROCESSES:
        subprocess.run(["taskkill", "/F", "/IM", n + ".exe"], capture_output=True)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--dis", action="store_true")
    a = ap.parse_args()

    L = build()
    blob = L.blob()
    new = hook_bytes(L)
    pe = PE(TARGET)
    cave, hooks, orig = state(pe, L, new)
    print("build_deved_powerlevel -- %s" % TARGET)
    print("  code window %08X-%08X: %s (%d B of %d used)" % (CAVE, CAVE_END, cave, len(blob),
                                                          CAVE_END - CAVE))
    for k, st in hooks.items():
        print("  %-3s %08X  %s" % (k, HOOKS[k][0], st))
    windows = {k: (va, va + len(o)) for k, (va, o) in HOOKS.items()}
    rl = [v for k in HOOKS for v in pe.relocs_in(*windows[k])] + pe.relocs_in(CAVE, CAVE_END)
    inner = HC.interior_jumps(pe, [windows[k] for k in INTERIOR])
    refs = refs_into(pe, CAVE, CAVE_END)
    stray = [v for v in refs if v not in (windows["P2"][0], windows["P4"][0])]
    hc = heroic_installed(pe)
    drift = ratings_drift()
    mtb_x = bool(sec_flags(pe, CAVE) & 0x20000000)
    print("  .reloc under hooks/cave: %s" % (", ".join("%08X" % v for v in rl) or "none"))
    print("  jumps into a hook's interior: %s" % (", ".join("%08X" % v for v in inner) or "none"))
    print("  code pointing into the cave window: %s" % (", ".join("%08X" % v for v in refs) or "none"))
    print("  build_deved_heroicchoice.py: %s (its cave_spin %08X)" % ("installed" if hc else "MISSING",
                                                                     HC_SPIN))
    print("  ratings table against 14-ability-ratings.md: %s" % (
        "unchecked -- the notes file is not where this script looks" if drift is None else
        "agree on every rated ability" if not drift else
        "; ".join("%02X file %g, table %g" % (a, f / 24, t / 24) for a, f, t in drift)))
    print("  .mtb execute: %s" % mtb_x)
    if pe.off(CAVE) != CAVE_FILE or b"TPF0" in orig or b"\x08MaxValue\x02" in orig:
        sys.exit("ABORT: the code window is not where, or what, this script expects")
    if os.path.exists(LIVE):
        lc, lh, _ = state(PE(LIVE), L, new)
        print("  %s (read-only): code %s, hooks %s" % (zigexe.LIVE_EDITOR, lc,
              "installed" if all(s == "installed" for s in lh.values()) else
              "vanilla" if all(s == "vanilla" for s in lh.values()) else "MIXED"))
    if a.dis:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        for name, va, b in L.parts:
            if name.startswith(("lit:", "suf:")):
                print("\n  ---- %s @%08X  %s" % (name, va, b.hex(" ")))
                continue
            print("\n  ---- %s @%08X (%d B)" % (name, va, len(b)))
            if name not in CODE:
                print("    " + b.hex(" "))
                continue
            for ins in md.disasm(b, va):
                print("    %08X  %-24s %s %s" % (ins.address, ins.bytes.hex(" "), ins.mnemonic,
                                                 ins.op_str))
    st = "VANILLA" if cave == "original" and all(s == "vanilla" for s in hooks.values()) else \
        "INSTALLED" if cave == "ours" and all(s == "installed" for s in hooks.values()) else "MIXED"
    print("state: %s" % st)
    if cave == "FOREIGN" or any(s.startswith("FOREIGN") for s in hooks.values()):
        sys.exit("ABORT: foreign bytes at the cave or a hook site")
    if rl or inner or stray:
        sys.exit("ABORT: a .reloc entry, an interior jump or another pointer conflicts with a hook "
                 "or the cave")
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    if a.apply and not hc:
        sys.exit("ABORT: build_deved_heroicchoice.py is not installed -- the readout sits on its "
                 "Heroic tabs")
    if a.apply and not mtb_x:
        sys.exit("ABORT: .mtb is not executable -- build_deved_listarrows.py is not applied")
    if a.apply and drift:
        sys.exit("ABORT: the ratings table differs from 14-ability-ratings.md -- move those ratings "
                 "into FLAT and PER first")
    if a.apply and st == "INSTALLED":
        print("\nalready installed -- nothing to do")
        return
    if a.undo and st == "VANILLA":
        print("\nalready vanilla -- nothing to do")
        return
    kill_aow()
    with open(TARGET, "r+b") as f:
        f.seek(pe.off(CAVE))
        f.write(blob + orig[len(blob):] if a.apply else orig)
        for k, (va, o) in HOOKS.items():
            f.seek(pe.off(va))
            f.write(new[k] if a.apply else o)
    c2, h2, _ = state(PE(TARGET), L, new)
    want = "installed" if a.apply else "vanilla"
    assert c2 == ("ours" if a.apply else "original") and all(s == want for s in h2.values()), \
        "write did not stick"
    print("\n%s" % ("APPLIED" if a.apply else "UNDONE -- hooks vanilla, window restored"))
    print("    !! NOW RUN:  python build_zigeditor.py --apply   (rebuilds %s)" % zigexe.LIVE_EDITOR)


if __name__ == "__main__":
    main()
