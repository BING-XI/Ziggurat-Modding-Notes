#!/usr/bin/env python
r"""
build_magic_missile_tc.py -- the AoWTCPCK half of Magic Missile (spell 139): the curved flight and its
blocking in manual combat.  AoWEPACK half (registration, the missile count, auto-combat):
build_magic_missile.py.  Owner's design 2026-11-21 (05-spells-added.md, "Cosmos: Magic Missile").

THE CLASS  SpellTypes[139] = 6, Flaming Arrow's: TCAbRangedTE fires one strike per missile (the count
  comes from GetCombatInfo, build_magic_missile.py), paced by Execute's synced Random(3)+4 ticks
  (0x0040CBAC); NextStrike's default case (0x0040ED2D) builds each strike's path with MakeAbilPath,
  runs the interception loop (0x0040EE37..0x0040F0A2: one synced Random(100) per record, the first
  record whose hex holds a unit, wall, structure or obstacle -- or Border / EarthWall terrain or the
  Obstacle overlay -- truncates the path there and becomes the target if it is a unit, else the
  missile is lost) and flies a kind-6 projectile (TfxHS, one path point per tick) whose landing
  strikes [fx+0x2C] with the spell's CreateCA (TCAbRangedTE.Execute's landing, synced reseed first).
THE CURVE (owner: "like Baldur's Gate's Magic Missile: each missile swings out to the side and curves
  back into the target, close to a semicircle; the first goes left, the second right, alternating;
  the curved path is the real path")
  M  0x0042737D  MakeAbilPath's spell branch head `movsx eax,word [ebp-6] / add eax,-0x64` (7 B) ->
                 jmp cave_abil: spell 139 -> cave_build, then MakeAbilPath's epilogue 0x00427620;
                 any other spell replays the two instructions and resumes at 0x00427384.
  cave_build fills MakeAbilPath's two out-lists itself (the path TXYZList, the obstruction TList)
  for all three callers, told apart by MakeAbilPath's return address:
    NextStrike (0x0040EDA0)  one curve, left for an even strike index [TE+0x34] (TE = NextStrike's
                             [ebp-4]), right for an odd one; records at chance 100.
    the aiming preview (0x0041DFCD, TCombatUnitSelectionControl.CalculateRangedPath) and the AI
    (0x00414EC1, TCAI.EvalPath): both curves, the right one from the target back to the caster
    and then the left one out again, so the dots draw a ring and the path ends on the target;
    records at 100 for the preview, at 50 for the AI (half the missiles fly each way).
  Geometry, integers only so every machine computes the same path: S, T = the caster's and aimed
  hexes' centres (HXtoHP + 13, as MakeRangedPath), d = T - S, N = 4 x the ring distance (dHXtoRad,
  at least 4).  Point i of N, theta = pi i / N, sampled from a 257-entry quarter-wave sine table
  (x 16384) at j = (512 i + N/2) div N:
      P = ( S + T + (( -cos d + s sin n ) + 2^13) sar 14 ) sar 1,   n = (dy, -dx),  s = +1 left
      z = (ZLIFT sin + 2^13) sar 14
  which is the semicircle on the segment S-T, apex |d|/2 off the line.  Left is the caster's left
  facing the target (screen y grows downwards).
  Blocking: each point's hex (HPtoHX) other than the caster's, the aimed hex and the hex of the
  point before is tested; the first point in a new blocking hex gets a record.  A hex blocks when
  its terrain is Border (0xF) or EarthWall (7), its overlay is Obstacle (8), or it holds a unit
  (field ClassID 0x220104, either side, at any distance -- the caster's own neighbours included,
  owner 2026-11-21), a TCityWall (0x220504) or a combat structure (0x220506) with HP [+0x20] > 0.
  Off the level (or in column 0) the scan of that curve stops: a curve leaving the battlefield
  crosses Border hexes first, and the first of them stops the missile.
THE SOUNDS  The spell's cue 0 (build_magic_missile_sound.py's launch) plays once per missile as it
  leaves, as vanilla does for one spell only, Ice Shards (0x7A); cue 1 (the hit) plays at each
  missile's landing as for every spell projectile (TfxHS.NewFrame 0x0042A0A2).
  S  0x0042A027  TfxHS.NewFrame's first-frame cue test `cmp dword [eax+0x18],0x7A / jne 0x0042A04F`
                 (6 B) -> jmp cave_snd: 0x7A or 139 -> 0x0042A02D (play cue 0), else 0x0042A04F.
  C  0x00421D87  the caster's cast animation `cmp dword [eax+0x38],0x7A / je 0x00421ECC` (10 B) ->
                 jmp cave_cast: 0x7A or 139 -> 0x00421ECC (no cue 0 at the cast), else 0x00421D91.
  Sound only: no state, no draw.
NO RNG of its own: the interception loop's synced Random(100) per record is vanilla's (TE code).
Records at 100 always intercept.  The number of draws depends only on replicated state.
Zone 0x0045E800-0x0045EFFF, exclusive.  PIC.  Surgical --undo.

    python build_scripts/build_magic_missile_tc.py            dry run + state
    python build_scripts/build_magic_missile_tc.py --apply
    python build_scripts/build_magic_missile_tc.py --undo
    python build_scripts/build_magic_missile_tc.py --dis
"""
import math, os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run
from piccave import pic
import spelltypes

SPELL_ID = 139
SPELL_CLASS = 6                                  # Flaming Arrow's
FLAMING_ARROW = 123
SLOT = (0x0045E800, 0x0045F000)
ZLIFT = 16                                       # the missile's height at the apex, pixels
PTS_PER_RING = 4
CHANCE_STRIKE, CHANCE_PREVIEW, CHANCE_AI = 100, 100, 50

# AoWTCPCK code, thunks and cells
HXTOHP, HPTOHX, DHXTORAD = 0x004022BC, 0x004022C4, 0x004022A4
GETMAPLEVEL, GETFIELD = 0x00401E64, 0x00401E54
TOBJ_CREATE, TLIST_ADD, TLIST_CLEAR = 0x00401040, 0x0040151C, 0x00401524
XYZ_ADD, XYZ_CLEAR, XYZ_COUNT = 0x00402DE4, 0x00402DDC, 0x00402DFC
VAR_CMAP = 0x0046C064                            # the combat map (MakeRangedPath's)
CELL_REC = 0x00411A90                            # the obstruction record class
CELL_XYZ = 0x0046EB24                            # aowFX.TXYZ (import)
L_W, L_H = 0x0C, 0x10
UNIT_HS, WALL, STRUCT = 0x220104, 0x220504, 0x220506
RET_STRIKE, RET_PREVIEW, RET_AI = 0x0040EDA0, 0x0041DFCD, 0x00414EC1

SITES = {"M": (0x0042737D, bytes.fromhex("0fbf45fa83c09c"), 0x004271EC, 0x00427626),
         "S": (0x0042A027, bytes.fromhex("8378187a7522"), 0x00429E78, 0x0042F978),
         "C": (0x00421D87, bytes.fromhex("8378387a0f843b010000"), 0x0042178C, 0x00423860)}
M_RESUME, M_EPILOGUE = 0x00427384, 0x00427620
ICE_SHARDS = 0x7A
S_PLAY, S_SKIP = 0x0042A02D, 0x0042A04F
C_SKIP, C_NEXT = 0x00421ECC, 0x00421D91
A = {}


def sine_table():
    return [int(round(16384 * math.sin(k * math.pi / 512))) for k in range(257)]


def c_abil(va):
    """MakeAbilPath's spell branch; ebp = its frame."""
    return asm(f"""
        movsx eax, word ptr [ebp - 6]
        cmp  eax, {SPELL_ID}
        je   a_mine
        add  eax, -0x64
        jmp  {M_RESUME:#x}
    a_mine:
        mov  eax, ebp
        call {A['cave_build']:#x}
        jmp  {M_EPILOGUE:#x}
    """, va)


def c_snd(va):
    """TfxHS.NewFrame, first frame of a spell projectile; eax = the effect."""
    return asm(f"""
        cmp  dword ptr [eax + 0x18], {ICE_SHARDS:#x}
        je   {S_PLAY:#x}
        cmp  dword ptr [eax + 0x18], {SPELL_ID}
        je   {S_PLAY:#x}
        jmp  {S_SKIP:#x}
    """, va)


def c_cast(va):
    """The cast animation's cue 0; eax = the caster's HS."""
    return asm(f"""
        cmp  dword ptr [eax + 0x38], {ICE_SHARDS:#x}
        je   {C_SKIP:#x}
        cmp  dword ptr [eax + 0x38], {SPELL_ID}
        je   {C_SKIP:#x}
        jmp  {C_NEXT:#x}
    """, va)


# cave_build's frame
F_, MODE, SIDE, CHANCE = -4, -8, -0xC, -0x10
SX, SY, TX, TY, DX, DY, N_ = -0x14, -0x18, -0x1C, -0x20, -0x24, -0x28, -0x2C
SHX, SHY, AHX, AHY = -0x30, -0x34, -0x38, -0x3C
LEVEL, LW, LH = -0x40, -0x44, -0x48
SGN, KK, REV, FIRST = -0x4C, -0x50, -0x54, -0x58
LHX, LHY, SCAN = -0x5C, -0x60, -0x64
PX, PY, PZ, HX, HY, TMP = -0x68, -0x6C, -0x70, -0x74, -0x78, -0x7C
FRAME = 0x80


def c_build(va):
    """eax = MakeAbilPath's frame.  ebx = the anchor throughout (engine calls preserve it)."""
    src = f"""
        push ebp
        mov  ebp, esp
        sub  esp, {FRAME:#x}
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  dword ptr [ebp {F_:+#x}], esi
        {{ANC}}
        mov  ecx, dword ptr [esi + 4]
        lea  edx, [ebx + {{RSTRIKE}}]
        cmp  ecx, edx
        jne  b_other
        mov  eax, dword ptr [esi]
        mov  eax, dword ptr [eax - 4]
        mov  eax, dword ptr [eax + 0x34]
        and  eax, 1
        mov  dword ptr [ebp {SIDE:+#x}], eax
        mov  dword ptr [ebp {MODE:+#x}], 1
        mov  dword ptr [ebp {CHANCE:+#x}], {CHANCE_STRIKE}
        jmp  b_go
    b_other:
        mov  dword ptr [ebp {MODE:+#x}], 2
        mov  dword ptr [ebp {CHANCE:+#x}], {CHANCE_AI}
        lea  edx, [ebx + {{RPREVIEW}}]
        cmp  ecx, edx
        jne  b_go
        mov  dword ptr [ebp {CHANCE:+#x}], {CHANCE_PREVIEW}
    b_go:
        mov  eax, dword ptr [esi + 0xc]
        mov  eax, dword ptr [eax]
        call {XYZ_CLEAR:#x}
        mov  eax, dword ptr [esi + 8]
        mov  eax, dword ptr [eax]
        call {TLIST_CLEAR:#x}
        movsx eax, word ptr [esi + 0x1c]
        mov  dword ptr [ebp {SHX:+#x}], eax
        movsx eax, word ptr [esi + 0x18]
        mov  dword ptr [ebp {SHY:+#x}], eax
        movsx eax, word ptr [esi + 0x14]
        mov  dword ptr [ebp {AHX:+#x}], eax
        movsx eax, word ptr [esi + 0x10]
        mov  dword ptr [ebp {AHY:+#x}], eax
        lea  eax, [ebp {SY:+#x}]
        push eax
        lea  ecx, [ebp {SX:+#x}]
        mov  edx, dword ptr [ebp {SHY:+#x}]
        mov  eax, dword ptr [ebp {SHX:+#x}]
        call {HXTOHP:#x}
        lea  eax, [ebp {TY:+#x}]
        push eax
        lea  ecx, [ebp {TX:+#x}]
        mov  edx, dword ptr [ebp {AHY:+#x}]
        mov  eax, dword ptr [ebp {AHX:+#x}]
        call {HXTOHP:#x}
        add  dword ptr [ebp {SX:+#x}], 13
        add  dword ptr [ebp {SY:+#x}], 13
        add  dword ptr [ebp {TX:+#x}], 13
        add  dword ptr [ebp {TY:+#x}], 13
        mov  eax, dword ptr [ebp {TX:+#x}]
        sub  eax, dword ptr [ebp {SX:+#x}]
        mov  dword ptr [ebp {DX:+#x}], eax
        mov  eax, dword ptr [ebp {TY:+#x}]
        sub  eax, dword ptr [ebp {SY:+#x}]
        mov  dword ptr [ebp {DY:+#x}], eax
        push dword ptr [ebp {AHY:+#x}]
        mov  ecx, dword ptr [ebp {AHX:+#x}]
        mov  edx, dword ptr [ebp {SHY:+#x}]
        mov  eax, dword ptr [ebp {SHX:+#x}]
        call {DHXTORAD:#x}
        shl  eax, 2
        cmp  eax, 4
        jge  b_n
        mov  eax, 4
    b_n:
        mov  dword ptr [ebp {N_:+#x}], eax
        mov  eax, dword ptr [ebx + {{CMAP}}]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {GETMAPLEVEL:#x}
        mov  dword ptr [ebp {LEVEL:+#x}], eax
        mov  edx, dword ptr [eax + {L_W:#x}]
        mov  dword ptr [ebp {LW:+#x}], edx
        mov  edx, dword ptr [eax + {L_H:#x}]
        mov  dword ptr [ebp {LH:+#x}], edx
        cmp  dword ptr [ebp {MODE:+#x}], 1
        jne  b_two
        mov  eax, 1
        cmp  dword ptr [ebp {SIDE:+#x}], 0
        je   b_one
        neg  eax
    b_one:
        xor  edx, edx
        xor  ecx, ecx
        call c_curve
        jmp  b_done
    b_two:
        mov  eax, -1
        mov  edx, 1
        xor  ecx, ecx
        call c_curve
        mov  eax, 1
        xor  edx, edx
        mov  ecx, 1
        call c_curve
    b_done:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret

    c_curve:
        mov  dword ptr [ebp {SGN:+#x}], eax
        mov  dword ptr [ebp {REV:+#x}], edx
        mov  dword ptr [ebp {FIRST:+#x}], ecx
        mov  dword ptr [ebp {SCAN:+#x}], 1
        mov  dword ptr [ebp {LHX:+#x}], -1000
        mov  dword ptr [ebp {LHY:+#x}], -1000
        mov  eax, dword ptr [ebp {FIRST:+#x}]
        mov  dword ptr [ebp {KK:+#x}], eax
    k_loop:
        mov  eax, dword ptr [ebp {KK:+#x}]
        cmp  eax, dword ptr [ebp {N_:+#x}]
        jg   k_done
        cmp  dword ptr [ebp {REV:+#x}], 0
        je   k_fwd
        neg  eax
        add  eax, dword ptr [ebp {N_:+#x}]
    k_fwd:
        shl  eax, 9
        mov  ecx, dword ptr [ebp {N_:+#x}]
        mov  edx, ecx
        shr  edx, 1
        add  eax, edx
        xor  edx, edx
        div  ecx
        cmp  eax, 256
        ja   k_hi
        movsx esi, word ptr [ebx + eax*2 + {{SINE}}]
        neg  eax
        movsx edi, word ptr [ebx + eax*2 + {{SINE256}}]
        jmp  k_sc
    k_hi:
        mov  edx, 512
        sub  edx, eax
        movsx esi, word ptr [ebx + edx*2 + {{SINE}}]
        sub  eax, 256
        movsx edi, word ptr [ebx + eax*2 + {{SINE}}]
        neg  edi
    k_sc:
        mov  eax, edi
        imul eax, dword ptr [ebp {DX:+#x}]
        neg  eax
        mov  edx, esi
        imul edx, dword ptr [ebp {DY:+#x}]
        imul edx, dword ptr [ebp {SGN:+#x}]
        add  eax, edx
        add  eax, 0x2000
        sar  eax, 14
        add  eax, dword ptr [ebp {SX:+#x}]
        add  eax, dword ptr [ebp {TX:+#x}]
        sar  eax, 1
        mov  dword ptr [ebp {PX:+#x}], eax
        mov  eax, edi
        imul eax, dword ptr [ebp {DY:+#x}]
        neg  eax
        mov  edx, esi
        imul edx, dword ptr [ebp {DX:+#x}]
        imul edx, dword ptr [ebp {SGN:+#x}]
        sub  eax, edx
        add  eax, 0x2000
        sar  eax, 14
        add  eax, dword ptr [ebp {SY:+#x}]
        add  eax, dword ptr [ebp {TY:+#x}]
        sar  eax, 1
        mov  dword ptr [ebp {PY:+#x}], eax
        mov  eax, esi
        imul eax, eax, {ZLIFT}
        add  eax, 0x2000
        sar  eax, 14
        mov  dword ptr [ebp {PZ:+#x}], eax
        mov  dl, 1
        mov  eax, dword ptr [ebx + {{CXYZ}}]
        call {TOBJ_CREATE:#x}
        mov  edx, dword ptr [ebp {PX:+#x}]
        mov  dword ptr [eax + 4], edx
        mov  edx, dword ptr [ebp {PY:+#x}]
        mov  dword ptr [eax + 8], edx
        mov  edx, dword ptr [ebp {PZ:+#x}]
        mov  dword ptr [eax + 0xc], edx
        mov  edx, eax
        mov  eax, dword ptr [ebp {F_:+#x}]
        mov  eax, dword ptr [eax + 0xc]
        mov  eax, dword ptr [eax]
        call {XYZ_ADD:#x}
        cmp  dword ptr [ebp {SCAN:+#x}], 0
        je   k_next
        lea  eax, [ebp {HY:+#x}]
        push eax
        lea  ecx, [ebp {HX:+#x}]
        mov  edx, dword ptr [ebp {PY:+#x}]
        mov  eax, dword ptr [ebp {PX:+#x}]
        call {HPTOHX:#x}
        mov  eax, dword ptr [ebp {HX:+#x}]
        mov  edx, dword ptr [ebp {HY:+#x}]
        cmp  eax, dword ptr [ebp {LHX:+#x}]
        jne  k_new
        cmp  edx, dword ptr [ebp {LHY:+#x}]
        je   k_next
    k_new:
        mov  dword ptr [ebp {LHX:+#x}], eax
        mov  dword ptr [ebp {LHY:+#x}], edx
        cmp  eax, dword ptr [ebp {SHX:+#x}]
        jne  k_ns
        cmp  edx, dword ptr [ebp {SHY:+#x}]
        je   k_next
    k_ns:
        cmp  eax, dword ptr [ebp {AHX:+#x}]
        jne  k_na
        cmp  edx, dword ptr [ebp {AHY:+#x}]
        je   k_next
    k_na:
        test eax, eax
        jle  k_off
        cmp  eax, dword ptr [ebp {LW:+#x}]
        jge  k_off
        test edx, edx
        js   k_off
        cmp  edx, dword ptr [ebp {LH:+#x}]
        jge  k_off
        mov  ecx, edx
        mov  edx, eax
        mov  eax, dword ptr [ebp {LEVEL:+#x}]
        call {GETFIELD:#x}
        test eax, eax
        je   k_off
        call c_blocks
        test al, al
        je   k_next
        mov  dl, 1
        mov  eax, dword ptr [ebx + {{CREC}}]
        call {TOBJ_CREATE:#x}
        mov  esi, eax
        mov  eax, dword ptr [ebp {F_:+#x}]
        mov  eax, dword ptr [eax + 0xc]
        mov  eax, dword ptr [eax]
        call {XYZ_COUNT:#x}
        dec  eax
        mov  dword ptr [esi + 4], eax
        mov  eax, dword ptr [ebp {CHANCE:+#x}]
        mov  dword ptr [esi + 8], eax
        mov  edx, esi
        mov  eax, dword ptr [ebp {F_:+#x}]
        mov  eax, dword ptr [eax + 8]
        mov  eax, dword ptr [eax]
        call {TLIST_ADD:#x}
        jmp  k_next
    k_off:
        mov  dword ptr [ebp {SCAN:+#x}], 0
    k_next:
        inc  dword ptr [ebp {KK:+#x}]
        jmp  k_loop
    k_done:
        ret

    c_blocks:
        push esi
        mov  esi, eax
        movsx eax, byte ptr [esi + 0x14]
        cmp  eax, 0xf
        je   x_yes
        cmp  eax, 7
        je   x_yes
        cmp  byte ptr [esi + 0x15], 8
        je   x_yes
        mov  eax, esi
        mov  edx, {UNIT_HS:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        jne  x_yes
        mov  eax, esi
        mov  edx, {WALL:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        je   x_struct
        cmp  dword ptr [eax + 0x20], 0
        jg   x_yes
    x_struct:
        mov  eax, esi
        mov  edx, {STRUCT:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        je   x_no
        cmp  dword ptr [eax + 0x20], 0
        jg   x_yes
    x_no:
        xor  eax, eax
        pop  esi
        ret
    x_yes:
        mov  eax, 1
        pop  esi
        ret
    """
    table = b"".join(struct.pack("<h", v) for v in sine_table())
    return pic(src, va, "ebx", {"RSTRIKE": RET_STRIKE, "RPREVIEW": RET_PREVIEW, "CMAP": VAR_CMAP,
                                "CXYZ": CELL_XYZ, "CREC": CELL_REC, "SINE": ("TAIL", 0),
                                "SINE256": ("TAIL", 512)}, table)


BUILDERS = [("cave_abil", c_abil), ("cave_snd", c_snd), ("cave_cast", c_cast), ("cave_build", c_build)]
TARGET = {"M": "cave_abil", "S": "cave_snd", "C": "cave_cast"}


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0] + 0x40)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            A[name] = va
            blob = b(va)
            blobs.append((name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "layout"
    return blobs


def self_checks(d, blobs):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for name, va, blob in blobs:
        code = blob if name != "cave_build" else blob[:len(blob) - 514]
        code = code.rstrip(b"\x90")
        ins = list(md.disasm(code, va))
        assert sum(i.size for i in ins) == len(code), "%s does not disassemble cleanly" % name
        for i in ins:
            if i.mnemonic == "push" and i.op_str.startswith("0x"):
                assert int(i.op_str, 16) < 0x80, "%s %08X: push %s" % (name, i.address, i.op_str)
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    # the three callers: a `call MakeAbilPath` right before each return address
    for ret in (RET_STRIKE, RET_PREVIEW, RET_AI):
        o = P.va2off(d, ret - 5)
        if d[o] != 0xE8 or ret + struct.unpack_from("<i", d, o + 1)[0] != 0x004271EC:
            sys.exit("ABORT: %08X is not the return address of a `call MakeAbilPath`" % ret)
    if rb(M_EPILOGUE, 6) != bytes.fromhex("8be55dc21800"):
        sys.exit("ABORT: MakeAbilPath's epilogue moved")
    if rb(0x00427206, 2) != b"\x0f\x84" or 0x0042720C + struct.unpack_from("<i", d, P.va2off(d, 0x00427208))[0] != SITES["M"][0]:
        sys.exit("ABORT: MakeAbilPath's spell `je` no longer lands on %08X" % SITES["M"][0])
    # the record and point classes are what MakeRangedPath creates
    if rb(0x00427CFD, 5) != b"\xa1" + struct.pack("<I", CELL_REC):
        sys.exit("ABORT: MakeRangedPath's record class cell moved")
    if rb(0x00427743, 5) != b"\xa1" + struct.pack("<I", CELL_XYZ):
        sys.exit("ABORT: MakeRangedPath's point class cell moved")
    if rb(0x0042796F, 5) != b"\xa1" + struct.pack("<I", VAR_CMAP):
        sys.exit("ABORT: MakeRangedPath's combat map variable moved")


def main():
    d = open(P.TARGET, "rb").read()
    table = spelltypes.table_va()
    if spelltypes.table_len() <= SPELL_ID:
        sys.exit("ABORT: SpellTypes holds %d ids" % spelltypes.table_len())
    fa = d[P.va2off(d, table + FLAMING_ARROW)]
    if fa != SPELL_CLASS:
        sys.exit("ABORT: Flaming Arrow's class is %d, not %d" % (fa, SPELL_CLASS))
    blobs = layout()
    self_checks(d, blobs)
    hooks = [(table + SPELL_ID, b"\x00", bytes([SPELL_CLASS]))]
    interior = []
    for name, (va, van, flo, fhi) in SITES.items():
        hooks.append((va, van, jmp_to(va, A[TARGET[name]], len(van))))
        interior.append((va, va + len(van), flo, fhi))
    run("build_magic_missile_tc -- Magic Missile 139 in manual combat (AoWTCPCK)", hooks, blobs,
        SLOT, interior)


if __name__ == "__main__":
    main()
