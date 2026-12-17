#!/usr/bin/env python
r"""
build_steam_veil_tc.py -- the AoWTCPCK half of Steam Veil (id 141): the wall of steam in manual
combat.  AoWEPACK half (registration, values, the log line): build_steam_veil.py.  Data:
build_steam_veil_pfs.py.  Owner's design 2026-12-02 (05-spells-added.md, "Fire/Water: Steam Veil --
agreed design").

THE WALL  cast on a hex within 8.  The first row grows as Vafur Flames' wall does
  (build_vafur_flames_tc.py): from the target hex, up to 6 hexes, each a valid neighbour of the last
  that touches no earlier hex, picked by a synced draw; it stops early when no candidate is left.
  The second row is the first moved one hex directly away from the caster: of the six hex steps
  (pixel (32, -16), (32, 16), (0, 32), (-32, 16), (-32, -16), (0, -32)) the one whose dot product
  with HXtoHP(target) - HXtoHP(caster's hex) is largest, a synced draw among ties; each first-row
  hex moved by it is added when valid and not already in the wall.  Up to 12 hexes.  Valid = open
  ground, build_vafur_flames_tc.py's `valid` (pinned at 0x00449000; nothing forms while that script
  is not applied); a unit on the hex does not matter.  An invalid target hex forms nothing.
THE BATTLE OBJECT  TTacticalCombat's instance size 0xA0 (build_sulphur_haze_tc.py's) -> 0x160 (VMT
  0x00413314 - 0x1C); NewInstance zero-fills it.  Four wall records of 0x30 bytes from +0xA0:
      +0x00 byte  age: 0 free, 1 at the cast, +1 at each of the caster's turn starts
      +0x01 byte  the caster's combat player ([unit+0x45], the numbering of [map+0xED])
      +0x02 byte  display: 0 not drawn yet, 1 drawn          } written only by the drawing
      +0x03 byte  hex count (<= 12)
      +0x04 word  alive mask (bit i = hex i)
      +0x06 word  display: the alive mask last drawn           }
      +0x08 dword display: fade-in frame                       } the drawing's
      +0x0C dword display: fade-out frame                      }
      +0x10 word  display: hexes fading out                    }
      +0x14       12 x (x byte, y byte)
  A cast takes the first free record, or else the oldest.  Every reader tests [VMT-0x1C] >= 0x160.
THE TURNS  at the start of each of the caster's turns: age + 1; from age 4 (the caster's third turn
  after the cast) each live hex draws a synced Random(100) and under 25 clears.  A record with no
  hex left is freed.
SIGHT  (build_tactical_los.py) its bitmap builder calls E_FILL after the blockers: the live steam
  hexes go into its solid bitmap and into S_MAP (BSS 0x0046CE00, 512 bytes, one bit a hex), and into
  its hash, unless the call explores in a world battle (its [O_XPL]): steam blocks sight as a tree
  does and blocks exploration only where trees do.  Its line test then refuses a line longer than 1
  that starts or ends on an S_MAP hex: a unit in the steam is seen only from the hexes next to it
  and sees only those.  Display and exploration state only, rebuilt every call.
MISSILES  (build_sand_storm_tc.py's S, ahead of the storm) E_CATCH walks the straight line from the
  shooter's hex to the aimed hex (tactical_los's line: axial coordinates, nudge s (1, 2, -3) / 8N,
  integer cube rounding), the hexes between them (steps 1..N-1), and answers the first hex of a live
  wall on it.  S then aims the shot there as Sand Storm's deviation does: a unit there is struck,
  an empty hex loses the shot.  A shot whose own target stands in the steam with no steam before it
  lands as aimed.  Reads the records only (synchronised state); no draw.
THE LOOK  E_DRAW, called from build_sulphur_haze_cloud.py's DrawMoveRoute hook with its noise tile
  (so over the ground, units, fog and Sulphur Haze's clouds): every hex of a wall adds a field
  FIELD[h] (h = max(|dx|, |dy| + |dx| / 2), the hex metric, full to 4 px, a smoothstep to 0 at 36)
  scaled by its strength (fade in over FADE_IN frames from the first frame drawn, a cleared hex fades
  out over FADE_OUT); the row's sum plus noise n2 (two drifting layers of the tile, rising, halved)
  gives a = OPAC[clamp(sum + n2 / 2 - 64)] * DENS[n2] >> 8 (0..32), blended towards steam white as
  Sulphur Haze's cloud blends.  Display only.
ENTRIES  8-byte jmp stubs from 0x0045F000 (E_LAND +0, E_TICK +8, E_DRAW +0x10, E_FILL +0x18,
  E_CATCH +0x20); every caller tests the stub's first byte for E9 first:
      E_LAND   jmp from build_sulphur_haze_tc.py's landing for kind 0x34, class 0x1E, spell 141,
               after its HPtoHX replay, the call's return and argument dropped: host frame [ebp-4]
               the TE (+0x10 caster, +0x1C/+0x1E the caster's hex), [ebp-0x28]/[ebp-0x2C] the
               landing hex.  Leaves by jmp 0x0040CAF2 with EBX, ESI, EDI kept.
      E_TICK   call, EAX = the combat map ([map+0xED] the player whose turn begins).
      E_DRAW   call, EAX = the combat map, EDX = the surface descriptor, ECX = the noise tile.
      E_FILL   call, EAX = the solid bitmap, EDX = width, ECX = height, [esp+4] hash, [esp+8]
               O_XPL -> EAX = hash, EDX = cells newly set.  ret 8.
      E_CATCH  call, EAX = the TE -> EAX = x | y << 16 of the first wall hex between the shooter
               and the aimed hex, or -1.
THE CAST  SpellTypes[141] = 0x1E, Geyser's: the burst and the spray at the target hex, then the
  landing (above).  build_sulphur_haze_tc.py's N alias strikes no unit for 141 either.
AI  never cast: TCAI.CheckUnit sends ids above 128 to its default case and build_steam_veil.py's
  values are 0; auto-resolve queues nothing.
RNG: P1 SYNCED DRAW: TAoWHSMap.Random through the 0x0046E8D4 cell for the line's picks, the
  direction tie and the clearing rolls, gated on replicated state only (the TE, the records, the
  level's hexes).  Sites: RNG_SITES.
Slot 0x0045F000-0x0045FFFF, exclusive.  BSS 0x0046CE00-0x0046CFFF.  PIC.  Surgical --undo.

Couplings
  * build_sulphur_haze_tc.py owns 0x60 -> 0xA0; this script takes it 0xA0 -> 0x160.  Apply it after
    that script and undo it first (that script and build_sand_storm_tc.py accept 0x160 and refuse
    --undo while it is there).  Their blocks +0x50..+0x9F are untouched.
  * Callers of the entries: build_sulphur_haze_tc.py (E_LAND, E_TICK), build_sulphur_haze_cloud.py
    (E_DRAW), build_tactical_los.py (E_FILL, S_MAP), build_sand_storm_tc.py (E_CATCH).
  * build_vafur_flames_tc.py's `valid` decides open ground.

    python build_scripts/build_steam_veil_tc.py            dry run + state
    python build_scripts/build_steam_veil_tc.py --apply
    python build_scripts/build_steam_veil_tc.py --undo
    python build_scripts/build_steam_veil_tc.py --dis
    python build_scripts/build_steam_veil_tc.py --preview <out.gif>   the look, off-line
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run
from piccave import pic
import spelltypes                                  # noqa: E402
from build_sand_storm_haze import _smooth, _hash, expand

STEAM = 141
SLOT = (0x0045F000, 0x00460000)
ENTRY_NAMES = ("land", "tick", "draw", "fill", "catch")
E = {n: SLOT[0] + 8 * i for i, n in enumerate(ENTRY_NAMES)}
S_MAP, S_MAP_END = 0x0046CE00, 0x0046D000
SPELLTYPES, CLASS_GEYSER = spelltypes.table_va(), 0x1E
MAXLEN, OUT_AGE, OUT_PCT = 6, 4, 25
VAFUR_VALID = 0x00449000                   # build_vafur_flames_tc.py's pinned `valid` (push ebp)

# the battle object
TTC_VMT, SIZE_OLD, SIZE_NEW = 0x00413314, 0xA0, 0x160
VEILS, NREC, REC = 0xA0, 4, 0x30
AGE, PLAYER, DSTATE, COUNT, ALIVE, SHOWN, STIN, STOUT, FADING, HEX = \
    0x00, 0x01, 0x02, 0x03, 0x04, 0x06, 0x08, 0x0C, 0x10, 0x14

GETMAPLEVEL, GETFIELD, GETSPELL, SFXPLAY, RANDOM = 0x00401E64, 0x00401E54, 0x004029B4, 0x004022F4, 0x0040298C
DHXTORAD = 0x004022A4
VAR_CONTAINER, VAR_COMBATMAP, VAR_HSSET, VAR_MAP = 0x00469420, 0x0046C064, 0x0046E8D0, 0x0046E8D4
L_W, L_H = 0x0C, 0x10
LANDING_DONE = 0x0040CAF2
STEP_CAP = 64
FNVP = 0x01000193

# the look
FMT565, FMT555 = 0x56509310, 0x55509310
M565, M555 = 0x07E0F81F, 0x03E07C1F
COLOUR = (238, 242, 246)
R = 36                                     # field reach in the hex metric (px)
F_FULL = 4                                 # field full to here
E_LO, E_HI, AMAX = 70, 200, 25             # opacity smoothstep over the clamped sum, its maximum /32
D_LO, D_HI, D_MIN = 0.30, 0.70, 0.66       # density over the noise
E_SWING = 64                               # the edge moves by n2 / 2 - E_SWING
SH1, SH2 = 0, 1                            # noise layers: 1 and 2 px a texel
FADE_IN, FADE_OUT = 30, 45                 # frames (30 a second)
OFF_X, OFF_Y = 24, 24                      # hex centre - HXtoHP
V1X, V1Y, V2X, V2Y = 2, -6, -1, -3         # drift in 1/16 of a texel a frame: rising
ROWBUF = 512                               # px: the widest wall's box is about 300
KDX = (2, 2, 0, -2, -2, 0)                 # the six hex steps / 16 px
KDY = (-1, 1, 2, 1, -1, -2)
B = {}


def colour(fmt):
    r, g, b = COLOUR
    return ((r >> 3) << 11 | (g >> 2) << 5 | b >> 3) if fmt == 565 else ((r >> 3) << 10 | (g >> 3) << 5 | b >> 3)


TABLES = []


def tables():
    if not TABLES:
        field = bytes(255 if h <= F_FULL else int(round(255 * (1 - _smooth((h - F_FULL) / (R - F_FULL)))))
                      for h in range(R))
        opac = bytes(0 if e <= E_LO else AMAX if e >= E_HI else int(round(AMAX * _smooth((e - E_LO) / (E_HI - E_LO))))
                     for e in range(256))
        dens = bytearray()
        for n2 in range(256):
            t = n2 / 255
            s = 0.0 if t <= D_LO else 1.0 if t >= D_HI else _smooth((t - D_LO) / (D_HI - D_LO))
            dens.append(min(255, int(round(256 * (D_MIN + (1 - D_MIN) * s)))))
        kd = bytes(v & 0xFF for v in KDX) + bytes(v & 0xFF for v in KDY)
        TABLES.extend([field, opac, bytes(dens), kd])
    return TABLES


# ---------------------------------------------------------------- helpers

def h_field(va):
    """eax = x, edx = y -> eax = the combat map field, or 0 off the level.  Keeps ebx, esi, edi."""
    src = f"""
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        {{ANC}}
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        test eax, eax
        je   f_no
        mov  eax, dword ptr [eax]
        test eax, eax
        je   f_no
        mov  eax, dword ptr [eax + 0x10]
        test eax, eax
        je   f_no
        xor  edx, edx
        call {GETMAPLEVEL:#x}
        test eax, eax
        je   f_no
        cmp  esi, dword ptr [eax + {L_W:#x}]
        jae  f_no
        cmp  edi, dword ptr [eax + {L_H:#x}]
        jae  f_no
        mov  edx, esi
        mov  ecx, edi
        call {GETFIELD:#x}
        jmp  f_out
    f_no:
        xor  eax, eax
    f_out:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER})


def h_valid(va):
    """eax = x, edx = y -> eax 1 when the hex is open ground (build_vafur_flames_tc.py's `valid`)."""
    src = f"""
        push ebx
        call {B['field']:#x}
        test eax, eax
        je   v_no
        push eax
        {{ANC}}
        cmp  byte ptr [ebx + {{VALID}}], 0x55
        pop  eax
        jne  v_no
        call {VAFUR_VALID:#x}
        test al, al
        je   v_no
        mov  eax, 1
        pop  ebx
        ret
    v_no:
        xor  eax, eax
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"VALID": VAFUR_VALID})


def h_rand(va):
    """edx = n -> eax = synced TAoWHSMap.Random(n).  Clobbers ecx, edx."""
    src = f"""
        push ebx
        {{ANC}}
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax]
        call {RANDOM:#x}
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"MAP": VAR_MAP})


def h_nb(va):
    """eax = x, edx = y, ecx = step k (0..5, KDX/KDY's order) -> eax = x', edx = y'."""
    return asm("""
        push esi
        mov  esi, eax
        and  esi, 1
        cmp  ecx, 2
        je   n_k2
        cmp  ecx, 5
        je   n_k5
        cmp  ecx, 0
        je   n_k0
        cmp  ecx, 1
        je   n_k1
        cmp  ecx, 3
        je   n_k3
        dec  eax
        jmp  n_up
    n_k0:
        inc  eax
    n_up:
        dec  edx
        add  edx, esi
        jmp  n_out
    n_k3:
        dec  eax
        jmp  n_down
    n_k1:
        inc  eax
    n_down:
        add  edx, esi
        jmp  n_out
    n_k2:
        inc  edx
        jmp  n_out
    n_k5:
        dec  edx
    n_out:
        pop  esi
        ret
    """, va)


def h_battle(va):
    """-> eax = the battle (TTacticalCombat) when it carries the wall records, else 0."""
    src = f"""
        push ebx
        {{ANC}}
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        test eax, eax
        je   b_no
        mov  eax, dword ptr [eax]
        test eax, eax
        je   b_no
        mov  eax, dword ptr [eax + 0xe4]
        test eax, eax
        je   b_no
        mov  ecx, dword ptr [eax]
        cmp  dword ptr [ecx - 0x1c], {SIZE_NEW:#x}
        jb   b_no
        pop  ebx
        ret
    b_no:
        xor  eax, eax
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER})


def h_steamat(va):
    """eax = x, edx = y, ecx = the battle -> eax 1 when the hex is a live hex of a live wall."""
    return asm(f"""
        push ebx
        push esi
        push edi
        lea  esi, [ecx + {VEILS:#x}]
        mov  edi, {NREC}
        mov  ebx, eax
    s_rec:
        cmp  byte ptr [esi + {AGE}], 0
        je   s_next
        movzx ecx, byte ptr [esi + {COUNT}]
    s_hex:
        dec  ecx
        js   s_next
        bt   dword ptr [esi + {ALIVE}], ecx
        jae  s_hex
        movzx eax, byte ptr [esi + ecx*2 + {HEX}]
        cmp  eax, ebx
        jne  s_hex
        movzx eax, byte ptr [esi + ecx*2 + {HEX + 1}]
        cmp  eax, edx
        jne  s_hex
        mov  eax, 1
        jmp  s_out
    s_next:
        add  esi, {REC:#x}
        dec  edi
        jne  s_rec
        xor  eax, eax
    s_out:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


def h_lround(va):
    """eax = X, ecx = T (> 0, |X| < 128 T) -> eax = round(X / T) (halves up), edx = |eax T - X|.
    build_tactical_los.py's lround.  Keeps every other register."""
    return asm("""
        push esi
        push edi
        mov  esi, eax
        lea  edi, [ecx + ecx]
        lea  eax, [ecx + esi*2]
        mov  edx, ecx
        shl  edx, 8
        add  eax, edx
        xor  edx, edx
        div  edi
        sub  eax, 128
        mov  edx, eax
        imul edx, ecx
        sub  edx, esi
        mov  esi, edx
        sar  esi, 31
        xor  edx, esi
        sub  edx, esi
        pop  edi
        pop  esi
        ret
    """, va)


# ---------------------------------------------------------------- the cast

def c_land(va):
    """jmp from build_sulphur_haze_tc.py's landing (see E_LAND).  Locals: [ebp-4] TE, -8 tx, -0xC ty,
    -0x10 n, -0x14 m, -0x18 the step, -0x1C a count, -0x20 the battle, -0x28 i, -0x2C k, -0x30 x',
    -0x34 y', -0x38 the best dot, -0x3C vx, -0x40 vy; first row at -0x60, second at -0x80,
    candidates at -0xA0 (6 dwords each, x | y << 16)."""
    src = f"""
        push ebx
        push esi
        push edi
        mov  eax, dword ptr [ebp - 4]
        mov  ecx, dword ptr [ebp - 0x28]
        mov  edx, dword ptr [ebp - 0x2c]
        push ebp
        mov  ebp, esp
        sub  esp, 0xa0
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], ecx
        mov  dword ptr [ebp - 0xc], edx
        {{ANC}}
        call {B['battle']:#x}
        test eax, eax
        je   l_out
        mov  dword ptr [ebp - 0x20], eax
        mov  eax, dword ptr [ebp - 8]
        mov  edx, dword ptr [ebp - 0xc]
        call {B['valid']:#x}
        test eax, eax
        je   l_out
        mov  eax, dword ptr [ebp - 0xc]
        shl  eax, 16
        mov  ax, word ptr [ebp - 8]
        mov  dword ptr [ebp - 0x60], eax
        mov  dword ptr [ebp - 0x10], 1

    g_grow:
        cmp  dword ptr [ebp - 0x10], {MAXLEN}
        jae  g_done
        mov  dword ptr [ebp - 0x1c], 0
        mov  dword ptr [ebp - 0x2c], 0
    g_k:
        mov  ecx, dword ptr [ebp - 0x10]
        mov  eax, dword ptr [ebp + ecx*4 - 0x64]
        mov  edx, eax
        shr  edx, 16
        movzx eax, ax
        mov  ecx, dword ptr [ebp - 0x2c]
        call {B['nb']:#x}
        mov  dword ptr [ebp - 0x30], eax
        mov  dword ptr [ebp - 0x34], edx
        call {B['valid']:#x}
        test eax, eax
        je   g_knext
        mov  dword ptr [ebp - 0x28], 0
    g_j:
        mov  ecx, dword ptr [ebp - 0x10]
        dec  ecx
        cmp  dword ptr [ebp - 0x28], ecx
        jae  g_add
        mov  ecx, dword ptr [ebp - 0x28]
        mov  eax, dword ptr [ebp + ecx*4 - 0x60]
        mov  edx, eax
        shr  edx, 16
        push edx
        movzx ecx, ax
        mov  eax, dword ptr [ebp - 0x30]
        mov  edx, dword ptr [ebp - 0x34]
        call {DHXTORAD:#x}
        cmp  eax, 1
        jle  g_knext
        inc  dword ptr [ebp - 0x28]
        jmp  g_j
    g_add:
        mov  eax, dword ptr [ebp - 0x34]
        shl  eax, 16
        mov  ax, word ptr [ebp - 0x30]
        mov  ecx, dword ptr [ebp - 0x1c]
        mov  dword ptr [ebp + ecx*4 - 0xa0], eax
        inc  dword ptr [ebp - 0x1c]
    g_knext:
        inc  dword ptr [ebp - 0x2c]
        cmp  dword ptr [ebp - 0x2c], 6
        jb   g_k
        mov  edx, dword ptr [ebp - 0x1c]
        test edx, edx
        je   g_done
        call {B['rand']:#x}
        mov  eax, dword ptr [ebp + eax*4 - 0xa0]
        mov  ecx, dword ptr [ebp - 0x10]
        mov  dword ptr [ebp + ecx*4 - 0x60], eax
        inc  dword ptr [ebp - 0x10]
        jmp  g_grow
    g_done:

        mov  eax, dword ptr [ebp - 4]
        movzx ecx, word ptr [eax + 0x1c]
        movzx edx, word ptr [eax + 0x1e]
        mov  eax, dword ptr [ebp - 8]
        sub  eax, ecx
        add  eax, eax
        mov  dword ptr [ebp - 0x3c], eax
        mov  eax, dword ptr [ebp - 0xc]
        sub  eax, edx
        add  eax, eax
        mov  edx, dword ptr [ebp - 8]
        and  edx, 1
        add  eax, edx
        and  ecx, 1
        sub  eax, ecx
        mov  dword ptr [ebp - 0x40], eax
        mov  dword ptr [ebp - 0x38], 0x80000000
        mov  dword ptr [ebp - 0x1c], 0
        xor  esi, esi
    d_k:
        movsx eax, byte ptr [ebx + esi + {{KDX}}]
        imul eax, dword ptr [ebp - 0x3c]
        movsx edx, byte ptr [ebx + esi + {{KDY}}]
        imul edx, dword ptr [ebp - 0x40]
        add  eax, edx
        cmp  eax, dword ptr [ebp - 0x38]
        jl   d_next
        jg   d_new
        mov  ecx, dword ptr [ebp - 0x1c]
        mov  dword ptr [ebp + ecx*4 - 0xa0], esi
        inc  dword ptr [ebp - 0x1c]
        jmp  d_next
    d_new:
        mov  dword ptr [ebp - 0x38], eax
        mov  dword ptr [ebp - 0xa0], esi
        mov  dword ptr [ebp - 0x1c], 1
    d_next:
        inc  esi
        cmp  esi, 6
        jb   d_k
        mov  eax, dword ptr [ebp - 0xa0]
        cmp  dword ptr [ebp - 0x1c], 1
        je   d_have
        mov  edx, dword ptr [ebp - 0x1c]
        call {B['rand']:#x}
        mov  eax, dword ptr [ebp + eax*4 - 0xa0]
    d_have:
        mov  dword ptr [ebp - 0x18], eax

        mov  dword ptr [ebp - 0x14], 0
        mov  dword ptr [ebp - 0x28], 0
    r_i:
        mov  ecx, dword ptr [ebp - 0x28]
        cmp  ecx, dword ptr [ebp - 0x10]
        jae  r_done
        mov  eax, dword ptr [ebp + ecx*4 - 0x60]
        mov  edx, eax
        shr  edx, 16
        movzx eax, ax
        mov  ecx, dword ptr [ebp - 0x18]
        call {B['nb']:#x}
        mov  dword ptr [ebp - 0x30], eax
        mov  dword ptr [ebp - 0x34], edx
        call {B['valid']:#x}
        test eax, eax
        je   r_next
        mov  eax, dword ptr [ebp - 0x34]
        shl  eax, 16
        mov  ax, word ptr [ebp - 0x30]
        mov  ecx, dword ptr [ebp - 0x10]
    r_s:
        dec  ecx
        js   r_s_ok
        cmp  eax, dword ptr [ebp + ecx*4 - 0x60]
        je   r_next
        jmp  r_s
    r_s_ok:
        mov  ecx, dword ptr [ebp - 0x14]
    r_r:
        dec  ecx
        js   r_r_ok
        cmp  eax, dword ptr [ebp + ecx*4 - 0x80]
        je   r_next
        jmp  r_r
    r_r_ok:
        mov  ecx, dword ptr [ebp - 0x14]
        mov  dword ptr [ebp + ecx*4 - 0x80], eax
        inc  dword ptr [ebp - 0x14]
    r_next:
        inc  dword ptr [ebp - 0x28]
        jmp  r_i
    r_done:

        mov  esi, dword ptr [ebp - 0x20]
        lea  edi, [esi + {VEILS:#x}]
        xor  ecx, ecx
        xor  edx, edx
    f_find:
        lea  eax, [esi + ecx + {VEILS:#x}]
        cmp  byte ptr [eax + {AGE}], 0
        je   f_take
        mov  al, byte ptr [eax + {AGE}]
        cmp  al, dl
        jbe  f_older
        mov  dl, al
        lea  edi, [esi + ecx + {VEILS:#x}]
    f_older:
        add  ecx, {REC:#x}
        cmp  ecx, {NREC * REC:#x}
        jne  f_find
        jmp  f_fill
    f_take:
        mov  edi, eax
    f_fill:
        push edi
        xor  eax, eax
        mov  ecx, {REC // 4}
        cld
        rep stosd
        pop  edi
        mov  byte ptr [edi + {AGE}], 1
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x10]
        test eax, eax
        je   f_noc
        mov  dl, byte ptr [eax + 0x45]
        mov  byte ptr [edi + {PLAYER}], dl
    f_noc:
        mov  eax, dword ptr [ebp - 0x10]
        add  eax, dword ptr [ebp - 0x14]
        mov  byte ptr [edi + {COUNT}], al
        mov  ecx, eax
        mov  edx, 1
        shl  edx, cl
        dec  edx
        mov  word ptr [edi + {ALIVE}], dx
        xor  ecx, ecx
    h_sp:
        cmp  ecx, dword ptr [ebp - 0x10]
        jae  h_r2
        mov  eax, dword ptr [ebp + ecx*4 - 0x60]
        mov  byte ptr [edi + ecx*2 + {HEX}], al
        shr  eax, 16
        mov  byte ptr [edi + ecx*2 + {HEX + 1}], al
        inc  ecx
        jmp  h_sp
    h_r2:
        xor  edx, edx
    h_r2l:
        cmp  edx, dword ptr [ebp - 0x14]
        jae  h_done
        mov  eax, dword ptr [ebp + edx*4 - 0x80]
        mov  byte ptr [edi + ecx*2 + {HEX}], al
        shr  eax, 16
        mov  byte ptr [edi + ecx*2 + {HEX + 1}], al
        inc  ecx
        inc  edx
        jmp  h_r2l
    h_done:

        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x84]
        mov  edx, {STEAM}
        call {GETSPELL:#x}
        test eax, eax
        je   l_out
        mov  edx, dword ptr [ebx + {{COMBATMAP}}]
        cmp  byte ptr [edx + 0x129], 0
        je   l_out
        mov  eax, dword ptr [eax + 0x28]
        mov  edx, 1
        call {SFXPLAY:#x}
    l_out:
        mov  esp, ebp
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        jmp  {LANDING_DONE:#x}
    """
    field, opac, dens, kd = tables()
    return pic(src, va, "ebx", {"HSSET": VAR_HSSET, "COMBATMAP": VAR_COMBATMAP,
                                "KDX": ("TAIL", 0), "KDY": ("TAIL", 6)}, kd)


def c_tick(va):
    """call, eax = the combat map: the clearing rolls of the walls of the player whose turn begins."""
    return asm(f"""
        push ebx
        push esi
        push edi
        push ebp
        mov  ebp, eax
        mov  esi, dword ptr [ebp + 0xe4]
        test esi, esi
        je   t_out
        mov  eax, dword ptr [esi]
        cmp  dword ptr [eax - 0x1c], {SIZE_NEW:#x}
        jb   t_out
        add  esi, {VEILS:#x}
        mov  edi, {NREC}
    t_rec:
        cmp  byte ptr [esi + {AGE}], 0
        je   t_next
        mov  al, byte ptr [ebp + 0xed]
        cmp  byte ptr [esi + {PLAYER}], al
        jne  t_next
        cmp  byte ptr [esi + {AGE}], 250
        jae  t_aged
        inc  byte ptr [esi + {AGE}]
    t_aged:
        cmp  byte ptr [esi + {AGE}], {OUT_AGE}
        jb   t_next
        xor  ebx, ebx
    t_hex:
        movzx eax, byte ptr [esi + {COUNT}]
        cmp  ebx, eax
        jae  t_hexdone
        bt   dword ptr [esi + {ALIVE}], ebx
        jae  t_hexnext
        mov  edx, 100
        call {B['rand']:#x}
        cmp  eax, {OUT_PCT}
        jae  t_hexnext
        btr  dword ptr [esi + {ALIVE}], ebx
    t_hexnext:
        inc  ebx
        jmp  t_hex
    t_hexdone:
        cmp  word ptr [esi + {ALIVE}], 0
        jne  t_next
        mov  byte ptr [esi + {AGE}], 0
    t_next:
        add  esi, {REC:#x}
        dec  edi
        jne  t_rec
    t_out:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


# ---------------------------------------------------------------- sight and missiles

def c_fill(va):
    """call (see E_FILL).  Locals [esp] bitmap, +4 W, +8 H, +0xC count; hash [esp+0x24], O_XPL +0x28."""
    src = f"""
        push ebx
        push esi
        push edi
        push ebp
        sub  esp, 0x10
        mov  dword ptr [esp], eax
        mov  dword ptr [esp + 4], edx
        mov  dword ptr [esp + 8], ecx
        mov  dword ptr [esp + 0xc], 0
        {{ANC}}
        lea  edi, [ebx + {{SMAP}}]
        xor  eax, eax
        mov  ecx, {(S_MAP_END - S_MAP) // 4}
        cld
        rep stosd
        cmp  dword ptr [esp + 0x28], 0
        jne  f_out
        call {B['battle']:#x}
        test eax, eax
        je   f_out
        lea  esi, [eax + {VEILS:#x}]
        mov  ebp, {NREC}
    f_rec:
        cmp  byte ptr [esi + {AGE}], 0
        je   f_next
        xor  edi, edi
    f_hex:
        movzx eax, byte ptr [esi + {COUNT}]
        cmp  edi, eax
        jae  f_next
        bt   dword ptr [esi + {ALIVE}], edi
        jae  f_hexnext
        movzx eax, byte ptr [esi + edi*2 + {HEX}]
        movzx edx, byte ptr [esi + edi*2 + {HEX + 1}]
        cmp  eax, dword ptr [esp + 4]
        jae  f_hexnext
        cmp  edx, dword ptr [esp + 8]
        jae  f_hexnext
        imul edx, dword ptr [esp + 4]
        add  eax, edx
        cmp  eax, {(S_MAP_END - S_MAP) * 8}
        jae  f_hexnext
        bt   dword ptr [ebx + {{SMAP}}], eax
        jb   f_hexnext
        bts  dword ptr [ebx + {{SMAP}}], eax
        mov  ecx, dword ptr [esp]
        bts  dword ptr [ecx], eax
        jb   f_hash
        inc  dword ptr [esp + 0xc]
    f_hash:
        or   eax, 0x30000
        xor  dword ptr [esp + 0x24], eax
        mov  eax, dword ptr [esp + 0x24]
        imul eax, eax, {FNVP:#x}
        mov  dword ptr [esp + 0x24], eax
    f_hexnext:
        inc  edi
        jmp  f_hex
    f_next:
        add  esi, {REC:#x}
        dec  ebp
        jne  f_rec
    f_out:
        mov  eax, dword ptr [esp + 0x24]
        mov  edx, dword ptr [esp + 0xc]
        add  esp, 0x10
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret  8
    """
    return pic(src, va, "ebx", {"SMAP": S_MAP})


def c_catch(va):
    """call, eax = a missile's TE (+0x1C/+0x1E the shooter's hex, +0x20/+0x22 the aimed hex) -> eax =
    the first live wall hex on the straight line, x | y << 16, or -1.  Locals as build_tactical_los.py's
    los: [esp+4] i, +8 N, +0xC T, +0x10 8dq, +0x14 8dr, +0x18 cq, +0x1C cr, +0x20 Xq, +0x24 Xr,
    +0x28 |err q|, +0x2C |err r|, +0x38 the battle, +0x3C the TE."""
    return asm(f"""
        push ebx
        push esi
        push edi
        push ebp
        sub  esp, 0x40
        mov  dword ptr [esp + 0x3c], eax
        call {B['battle']:#x}
        test eax, eax
        je   c_none
        mov  dword ptr [esp + 0x38], eax
        lea  ecx, [eax + {VEILS:#x}]
        mov  edx, {NREC}
    c_any:
        cmp  byte ptr [ecx + {AGE}], 0
        jne  c_go
        add  ecx, {REC:#x}
        dec  edx
        jne  c_any
        jmp  c_none
    c_go:
        mov  esi, dword ptr [esp + 0x3c]
        movzx eax, word ptr [esi + 0x1c]
        mov  dword ptr [esp + 0x18], eax
        mov  ecx, eax
        and  ecx, 1
        sub  eax, ecx
        sar  eax, 1
        movzx edx, word ptr [esi + 0x1e]
        sub  edx, eax
        mov  dword ptr [esp + 0x1c], edx
        movzx eax, word ptr [esi + 0x20]
        mov  ecx, eax
        and  ecx, 1
        mov  edi, eax
        sub  edi, ecx
        sar  edi, 1
        movzx edx, word ptr [esi + 0x22]
        sub  edx, edi
        sub  eax, dword ptr [esp + 0x18]
        sub  edx, dword ptr [esp + 0x1c]
        mov  dword ptr [esp + 0x10], eax
        mov  dword ptr [esp + 0x14], edx
        lea  ecx, [eax + edx]
        mov  esi, eax
        sar  esi, 31
        xor  eax, esi
        sub  eax, esi
        mov  esi, edx
        sar  esi, 31
        xor  edx, esi
        sub  edx, esi
        mov  esi, ecx
        sar  esi, 31
        xor  ecx, esi
        sub  ecx, esi
        lea  edi, [eax + edx]
        add  edi, ecx
        shr  edi, 1
        test edi, edi
        je   c_none
        cmp  edi, {STEP_CAP}
        jg   c_none
        mov  dword ptr [esp + 8], edi
        shl  edi, 3
        mov  dword ptr [esp + 0xc], edi
        shl  dword ptr [esp + 0x10], 3
        shl  dword ptr [esp + 0x14], 3
        mov  dword ptr [esp + 0x20], 1
        mov  dword ptr [esp + 0x24], 2
        mov  dword ptr [esp + 4], 0
    c_step:
        mov  eax, dword ptr [esp + 4]
        inc  eax
        cmp  eax, dword ptr [esp + 8]
        jge  c_none
        inc  dword ptr [esp + 4]
        mov  eax, dword ptr [esp + 0x10]
        add  dword ptr [esp + 0x20], eax
        mov  eax, dword ptr [esp + 0x14]
        add  dword ptr [esp + 0x24], eax
        mov  ecx, dword ptr [esp + 0xc]
        mov  eax, dword ptr [esp + 0x20]
        call {B['lround']:#x}
        mov  esi, eax
        mov  dword ptr [esp + 0x28], edx
        mov  eax, dword ptr [esp + 0x24]
        call {B['lround']:#x}
        mov  edi, eax
        mov  dword ptr [esp + 0x2c], edx
        mov  eax, dword ptr [esp + 0x20]
        add  eax, dword ptr [esp + 0x24]
        neg  eax
        call {B['lround']:#x}
        mov  ecx, dword ptr [esp + 0x28]
        cmp  ecx, dword ptr [esp + 0x2c]
        jle  c_r2
        cmp  ecx, edx
        jle  c_r2
        mov  esi, edi
        add  esi, eax
        neg  esi
        jmp  c_hx
    c_r2:
        cmp  dword ptr [esp + 0x2c], edx
        jle  c_hx
        mov  edi, esi
        add  edi, eax
        neg  edi
    c_hx:
        add  esi, dword ptr [esp + 0x18]
        add  edi, dword ptr [esp + 0x1c]
        mov  eax, esi
        and  eax, 1
        mov  ecx, esi
        sub  ecx, eax
        sar  ecx, 1
        add  edi, ecx
        test esi, esi
        js   c_step
        test edi, edi
        js   c_step
        mov  eax, esi
        mov  edx, edi
        mov  ecx, dword ptr [esp + 0x38]
        call {B['steamat']:#x}
        test eax, eax
        je   c_step
        mov  eax, edi
        shl  eax, 16
        mov  ax, si
        jmp  c_out
    c_none:
        or   eax, -1
    c_out:
        add  esp, 0x40
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


# ---------------------------------------------------------------- the look

def c_draw(va):
    """call (see E_DRAW).  Locals: [ebp-4] map, -8 the descriptor, -0xC battle, -0x10 mask, -0x14
    colour, -0x18 pitch, -0x1C pixels, -0x20..-0x2C the clip, -0x30 frame, -0x34 tile, -0x38..-0x44
    drift, -0x48/-0x4C scroll, -0x50 record index, -0x54 record, -0x58 hexes drawn, -0x5C..-0x68
    the box (x0, y0, x1, y1), -0x6C row, -0x70 a hex's x, -0x74 its span end, -0x78 i, -0x7C its
    strength, -0x80 fade-in, -0x84 fade-out, -0x88 width, -0x8C/-0x90 the noise rows; hex x at
    -0x170, y at -0x140, strength at -0x110 (12 dwords each); C x a at -0x200 (33 dwords); the row
    sums at -0x600 (512 words)."""
    field, opac, dens, kd = tables()
    tail = field + opac + dens
    sar = lambda r, n: "sar  %s, %d" % (r, n) if n else ""
    ec565, ec555 = expand(colour(565), M565), expand(colour(555), M555)
    src = f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x600
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], edx
        mov  dword ptr [ebp - 0x34], ecx
        {{ANC}}
        mov  eax, dword ptr [eax + 0xe4]
        test eax, eax
        je   d_done
        mov  ecx, dword ptr [eax]
        cmp  dword ptr [ecx - 0x1c], {SIZE_NEW:#x}
        jb   d_done
        mov  dword ptr [ebp - 0xc], eax
        mov  ecx, dword ptr [edx + 0x28]
        cmp  ecx, {FMT565:#x}
        jne  d_555
        mov  dword ptr [ebp - 0x10], {M565:#x}
        mov  dword ptr [ebp - 0x14], {ec565:#x}
        jmp  d_fmt
    d_555:
        cmp  ecx, {FMT555:#x}
        jne  d_done
        mov  dword ptr [ebp - 0x10], {M555:#x}
        mov  dword ptr [ebp - 0x14], {ec555:#x}
    d_fmt:
        mov  eax, dword ptr [edx + 0x20]
        test eax, eax
        je   d_done
        mov  dword ptr [ebp - 0x1c], eax
        mov  eax, dword ptr [edx + 0xc]
        mov  dword ptr [ebp - 0x18], eax
        mov  eax, dword ptr [edx + 0x10]
        mov  dword ptr [ebp - 0x20], eax
        mov  eax, dword ptr [edx + 0x14]
        mov  dword ptr [ebp - 0x24], eax
        mov  eax, dword ptr [edx + 0x18]
        mov  dword ptr [ebp - 0x28], eax
        mov  eax, dword ptr [edx + 0x1c]
        mov  dword ptr [ebp - 0x2c], eax
        mov  esi, dword ptr [ebp - 4]
        mov  eax, dword ptr [esi + 0x40]
        mov  dword ptr [ebp - 0x30], eax
        mov  eax, dword ptr [esi + 0x80]
        mov  dword ptr [ebp - 0x48], eax
        mov  eax, dword ptr [esi + 0x84]
        mov  dword ptr [ebp - 0x4c], eax
        mov  eax, dword ptr [ebp - 0x30]
        imul eax, eax, {V1X}
        sar  eax, 4
        neg  eax
        mov  dword ptr [ebp - 0x38], eax
        mov  eax, dword ptr [ebp - 0x30]
        imul eax, eax, {V1Y}
        sar  eax, 4
        neg  eax
        mov  dword ptr [ebp - 0x3c], eax
        mov  eax, dword ptr [ebp - 0x30]
        imul eax, eax, {V2X}
        sar  eax, 4
        neg  eax
        mov  dword ptr [ebp - 0x40], eax
        mov  eax, dword ptr [ebp - 0x30]
        imul eax, eax, {V2Y}
        sar  eax, 4
        neg  eax
        mov  dword ptr [ebp - 0x44], eax
        xor  ecx, ecx
    d_ca:
        mov  eax, dword ptr [ebp - 0x14]
        imul eax, ecx
        mov  dword ptr [ebp + ecx*4 - 0x200], eax
        inc  ecx
        cmp  ecx, 32
        jbe  d_ca
        mov  dword ptr [ebp - 0x50], 0

    d_rec:
        mov  edi, dword ptr [ebp - 0x50]
        imul edi, edi, {REC:#x}
        add  edi, dword ptr [ebp - 0xc]
        add  edi, {VEILS:#x}
        mov  dword ptr [ebp - 0x54], edi
        movzx eax, word ptr [edi + {ALIVE}]
        cmp  byte ptr [edi + {AGE}], 0
        jne  u_a
        xor  eax, eax
    u_a:
        mov  esi, eax
        mov  ecx, dword ptr [ebp - 0x30]
        inc  ecx
        cmp  byte ptr [edi + {DSTATE}], 0
        jne  u_shown
        test esi, esi
        je   d_recnext
        mov  byte ptr [edi + {DSTATE}], 1
        mov  dword ptr [edi + {STIN}], ecx
        mov  word ptr [edi + {SHOWN}], si
        mov  word ptr [edi + {FADING}], 0
    u_shown:
        movzx eax, word ptr [edi + {SHOWN}]
        mov  edx, esi
        not  edx
        and  eax, edx
        je   u_nogone
        or   word ptr [edi + {FADING}], ax
        mov  dword ptr [edi + {STOUT}], ecx
        mov  word ptr [edi + {SHOWN}], si
    u_nogone:
        mov  eax, ecx
        sub  eax, dword ptr [edi + {STIN}]
        js   u_infull
        cmp  eax, {FADE_IN}
        jae  u_infull
        shl  eax, 6
        xor  edx, edx
        push ecx
        mov  ecx, {FADE_IN}
        div  ecx
        pop  ecx
        jmp  u_inhave
    u_infull:
        mov  eax, 64
    u_inhave:
        mov  dword ptr [ebp - 0x80], eax
        mov  dword ptr [ebp - 0x84], 0
        cmp  word ptr [edi + {FADING}], 0
        je   u_outdone
        mov  eax, ecx
        sub  eax, dword ptr [edi + {STOUT}]
        js   u_outend
        cmp  eax, {FADE_OUT}
        jae  u_outend
        shl  eax, 6
        xor  edx, edx
        push ecx
        mov  ecx, {FADE_OUT}
        div  ecx
        pop  ecx
        neg  eax
        add  eax, 64
        imul eax, dword ptr [ebp - 0x80]
        shr  eax, 6
        mov  dword ptr [ebp - 0x84], eax
        jmp  u_outdone
    u_outend:
        mov  word ptr [edi + {FADING}], 0
    u_outdone:
        test esi, esi
        jne  u_live
        cmp  word ptr [edi + {FADING}], 0
        jne  u_live
        mov  byte ptr [edi + {DSTATE}], 0
        jmp  d_recnext
    u_live:
        mov  dword ptr [ebp - 0x58], 0
        mov  dword ptr [ebp - 0x5c], 0x7fffffff
        mov  dword ptr [ebp - 0x60], 0x7fffffff
        mov  dword ptr [ebp - 0x64], 0x80000000
        mov  dword ptr [ebp - 0x68], 0x80000000
        mov  dword ptr [ebp - 0x78], 0
    p_hex:
        mov  ecx, dword ptr [ebp - 0x78]
        movzx eax, byte ptr [edi + {COUNT}]
        cmp  ecx, eax
        jae  p_done
        bt   esi, ecx
        jae  p_fade
        mov  edx, dword ptr [ebp - 0x80]
        jmp  p_st
    p_fade:
        movzx eax, word ptr [edi + {FADING}]
        bt   eax, ecx
        jae  p_next
        mov  edx, dword ptr [ebp - 0x84]
    p_st:
        test edx, edx
        je   p_next
        mov  eax, dword ptr [ebp - 0x58]
        mov  dword ptr [ebp + eax*4 - 0x110], edx
        movzx edx, byte ptr [edi + ecx*2 + {HEX}]
        push edx
        shl  edx, 5
        add  edx, {8 + OFF_X}
        sub  edx, dword ptr [ebp - 0x48]
        mov  dword ptr [ebp + eax*4 - 0x170], edx
        cmp  edx, dword ptr [ebp - 0x5c]
        jge  p1
        mov  dword ptr [ebp - 0x5c], edx
    p1:
        cmp  edx, dword ptr [ebp - 0x64]
        jle  p2
        mov  dword ptr [ebp - 0x64], edx
    p2:
        pop  edx
        and  edx, 1
        shl  edx, 4
        push eax
        movzx eax, byte ptr [edi + ecx*2 + {HEX + 1}]
        shl  eax, 5
        add  edx, eax
        pop  eax
        add  edx, {OFF_Y}
        sub  edx, dword ptr [ebp - 0x4c]
        mov  dword ptr [ebp + eax*4 - 0x140], edx
        cmp  edx, dword ptr [ebp - 0x60]
        jge  p3
        mov  dword ptr [ebp - 0x60], edx
    p3:
        cmp  edx, dword ptr [ebp - 0x68]
        jle  p4
        mov  dword ptr [ebp - 0x68], edx
    p4:
        inc  dword ptr [ebp - 0x58]
    p_next:
        inc  dword ptr [ebp - 0x78]
        jmp  p_hex
    p_done:
        cmp  dword ptr [ebp - 0x58], 0
        je   d_recnext
        mov  eax, dword ptr [ebp - 0x5c]
        sub  eax, {R - 1}
        cmp  eax, dword ptr [ebp - 0x20]
        jge  b_x0
        mov  eax, dword ptr [ebp - 0x20]
    b_x0:
        mov  dword ptr [ebp - 0x5c], eax
        mov  eax, dword ptr [ebp - 0x64]
        add  eax, {R}
        cmp  eax, dword ptr [ebp - 0x28]
        jle  b_x1
        mov  eax, dword ptr [ebp - 0x28]
    b_x1:
        mov  edx, dword ptr [ebp - 0x5c]
        add  edx, {ROWBUF}
        cmp  eax, edx
        jle  b_x1w
        mov  eax, edx
    b_x1w:
        mov  dword ptr [ebp - 0x64], eax
        sub  eax, dword ptr [ebp - 0x5c]
        jle  d_recnext
        mov  dword ptr [ebp - 0x88], eax
        mov  eax, dword ptr [ebp - 0x60]
        sub  eax, {R - 1}
        cmp  eax, dword ptr [ebp - 0x24]
        jge  b_y0
        mov  eax, dword ptr [ebp - 0x24]
    b_y0:
        mov  dword ptr [ebp - 0x6c], eax
        mov  eax, dword ptr [ebp - 0x68]
        add  eax, {R}
        cmp  eax, dword ptr [ebp - 0x2c]
        jle  b_y1
        mov  eax, dword ptr [ebp - 0x2c]
    b_y1:
        mov  dword ptr [ebp - 0x68], eax

    r_row:
        mov  ecx, dword ptr [ebp - 0x6c]
        cmp  ecx, dword ptr [ebp - 0x68]
        jge  d_recnext
        lea  edi, [ebp - 0x600]
        mov  ecx, dword ptr [ebp - 0x88]
        inc  ecx
        shr  ecx, 1
        xor  eax, eax
        cld
        rep stosd
        mov  dword ptr [ebp - 0x78], 0
    a_hex:
        mov  ecx, dword ptr [ebp - 0x78]
        cmp  ecx, dword ptr [ebp - 0x58]
        jae  a_done
        mov  eax, dword ptr [ebp - 0x6c]
        sub  eax, dword ptr [ebp + ecx*4 - 0x140]
        cdq
        xor  eax, edx
        sub  eax, edx
        cmp  eax, {R}
        jge  a_next
        mov  esi, eax
        mov  eax, dword ptr [ebp + ecx*4 - 0x110]
        mov  dword ptr [ebp - 0x7c], eax
        mov  eax, dword ptr [ebp + ecx*4 - 0x170]
        mov  dword ptr [ebp - 0x70], eax
        lea  edx, [eax - {R - 1}]
        cmp  edx, dword ptr [ebp - 0x5c]
        jge  s0
        mov  edx, dword ptr [ebp - 0x5c]
    s0:
        add  eax, {R}
        cmp  eax, dword ptr [ebp - 0x64]
        jle  s1
        mov  eax, dword ptr [ebp - 0x64]
    s1:
        mov  dword ptr [ebp - 0x74], eax
    a_px:
        cmp  edx, dword ptr [ebp - 0x74]
        jge  a_next
        mov  eax, edx
        sub  eax, dword ptr [ebp - 0x70]
        mov  ecx, eax
        sar  ecx, 31
        xor  eax, ecx
        sub  eax, ecx
        mov  ecx, eax
        shr  ecx, 1
        add  ecx, esi
        cmp  ecx, eax
        jge  a_hm
        mov  ecx, eax
    a_hm:
        cmp  ecx, {R}
        jge  a_pnext
        movzx eax, byte ptr [ebx + ecx + {{FIELD}}]
        imul eax, dword ptr [ebp - 0x7c]
        shr  eax, 6
        mov  ecx, edx
        sub  ecx, dword ptr [ebp - 0x5c]
        add  word ptr [ebp + ecx*2 - 0x600], ax
    a_pnext:
        inc  edx
        jmp  a_px
    a_next:
        inc  dword ptr [ebp - 0x78]
        jmp  a_hex
    a_done:
        mov  eax, dword ptr [ebp - 0x6c]
        add  eax, dword ptr [ebp - 0x4c]
        {sar('eax', SH1)}
        add  eax, dword ptr [ebp - 0x3c]
        and  eax, 127
        shl  eax, 7
        mov  dword ptr [ebp - 0x8c], eax
        mov  eax, dword ptr [ebp - 0x6c]
        add  eax, dword ptr [ebp - 0x4c]
        {sar('eax', SH2)}
        add  eax, dword ptr [ebp - 0x44]
        and  eax, 127
        shl  eax, 7
        mov  dword ptr [ebp - 0x90], eax
        mov  esi, dword ptr [ebp - 0x6c]
        imul esi, dword ptr [ebp - 0x18]
        add  esi, dword ptr [ebp - 0x1c]
        mov  ecx, dword ptr [ebp - 0x5c]
        lea  esi, [esi + ecx*2]
        xor  edi, edi
    b_px:
        cmp  edi, dword ptr [ebp - 0x88]
        jge  b_rownext
        movzx eax, word ptr [ebp + edi*2 - 0x600]
        test eax, eax
        je   b_next
        cmp  eax, 255
        jbe  b_c
        mov  eax, 255
    b_c:
        mov  ecx, edi
        add  ecx, dword ptr [ebp - 0x5c]
        add  ecx, dword ptr [ebp - 0x48]
        mov  edx, ecx
        {sar('edx', SH1)}
        add  edx, dword ptr [ebp - 0x38]
        and  edx, 127
        add  edx, dword ptr [ebp - 0x8c]
        add  edx, dword ptr [ebp - 0x34]
        movzx edx, byte ptr [edx]
        {sar('ecx', SH2)}
        add  ecx, dword ptr [ebp - 0x40]
        and  ecx, 127
        add  ecx, dword ptr [ebp - 0x90]
        add  ecx, dword ptr [ebp - 0x34]
        movzx ecx, byte ptr [ecx]
        add  edx, ecx
        shr  edx, 1
        mov  ecx, edx
        shr  ecx, 1
        add  eax, ecx
        sub  eax, {E_SWING}
        jns  b_e1
        xor  eax, eax
    b_e1:
        cmp  eax, 255
        jbe  b_e2
        mov  eax, 255
    b_e2:
        movzx eax, byte ptr [ebx + eax + {{OPAC}}]
        test eax, eax
        je   b_next
        movzx ecx, byte ptr [ebx + edx + {{DENS}}]
        imul eax, ecx
        shr  eax, 8
        test eax, eax
        je   b_next
        movzx ecx, word ptr [esi]
        mov  edx, ecx
        shl  edx, 16
        or   edx, ecx
        and  edx, dword ptr [ebp - 0x10]
        mov  ecx, 32
        sub  ecx, eax
        imul edx, ecx
        add  edx, dword ptr [ebp + eax*4 - 0x200]
        shr  edx, 5
        and  edx, dword ptr [ebp - 0x10]
        mov  eax, edx
        shr  eax, 16
        or   eax, edx
        mov  word ptr [esi], ax
    b_next:
        add  esi, 2
        inc  edi
        jmp  b_px
    b_rownext:
        inc  dword ptr [ebp - 0x6c]
        jmp  r_row
    d_recnext:
        inc  dword ptr [ebp - 0x50]
        cmp  dword ptr [ebp - 0x50], {NREC}
        jne  d_rec
    d_done:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """
    return pic(src, va, "ebx", {"FIELD": ("TAIL", 0), "OPAC": ("TAIL", len(field)),
                                "DENS": ("TAIL", len(field) + len(opac))}, tail)


def c_stubs(va):
    out = b""
    for n in ENTRY_NAMES:
        out += jmp_to(va + len(out), B[n], 5) + b"\xCC" * 3
    return out


BUILDERS = [("field", h_field), ("valid", h_valid), ("rand", h_rand), ("nb", h_nb),
            ("battle", h_battle), ("steamat", h_steamat), ("lround", h_lround),
            ("land", c_land), ("tick", c_tick), ("fill", c_fill), ("catch", c_catch), ("draw", c_draw)]
FIRST = SLOT[0] + 0x40


def layout():
    for n, _b in BUILDERS:
        B.setdefault(n, FIRST + 0x400)
    for _ in range(3):
        va, blobs = FIRST, []
        for n, b in BUILDERS:
            B[n] = va
            blob = b(va)
            blobs.append(("cave_" + n, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow (%08X)" % va
    stubs = c_stubs(SLOT[0])
    assert len(stubs) <= FIRST - SLOT[0]
    return [("stubs", SLOT[0], stubs)] + blobs


def rng_sites(blobs):
    found = []
    for _n, va, blob in blobs:
        for i in range(len(blob) - 4):
            if blob[i] == 0xE8 and va + i + 5 + struct.unpack_from("<i", blob, i + 1)[0] == RANDOM:
                found.append(va + i)
    return tuple(found)


RNG_SITES = (0x0045F0CF,)                  # the synced Random in h_rand


def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    u32 = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    if d[P.va2off(d, SPELLTYPES + STEAM)] not in (0, CLASS_GEYSER):
        sys.exit("ABORT: SpellTypes[%d] is taken" % STEAM)
    if u32(TTC_VMT - 0x1C) not in (SIZE_OLD, SIZE_NEW):
        sys.exit("ABORT: TTacticalCombat's instance size is %#x: build_sulphur_haze_tc.py first" % u32(TTC_VMT - 0x1C))
    if P.relocs_in(d, TTC_VMT - 0x1C, TTC_VMT - 0x18):
        sys.exit("ABORT: a .reloc entry sits on TTacticalCombat's instance size")
    if rb(VAFUR_VALID, 1) != b"\x55":
        sys.exit("ABORT: build_vafur_flames_tc.py's `valid` is not at %08X" % VAFUR_VALID)


def render(pixels, W, H, recs, now, scroll, tile):
    """The cave's integer maths on an RGB565 list `pixels` (W x H, the clip = the whole image).
    recs: dicts with age, alive, hexes [(x, y)] and the display fields, updated as the cave does."""
    field, opac, dens, _kd = tables()
    C = expand(colour(565), M565)
    sx, sy = scroll
    d1x, d1y = -((now * V1X) >> 4), -((now * V1Y) >> 4)
    d2x, d2y = -((now * V2X) >> 4), -((now * V2Y) >> 4)
    for r in recs:
        alive = r["alive"] if r["age"] else 0
        t = now + 1
        if r["state"] == 0:
            if not alive:
                continue
            r.update(state=1, stin=t, shown=alive, fading=0)
        gone = r["shown"] & ~alive
        if gone:
            r["fading"] |= gone
            r["stout"] = t
            r["shown"] = alive
        e = t - r["stin"]
        sin = 64 if e < 0 or e >= FADE_IN else (e << 6) // FADE_IN
        sout = 0
        if r["fading"]:
            e = t - r["stout"]
            if e < 0 or e >= FADE_OUT:
                r["fading"] = 0
            else:
                sout = ((64 - (e << 6) // FADE_OUT) * sin) >> 6
        if not alive and not r["fading"]:
            r["state"] = 0
            continue
        hx = []
        for i, (x, y) in enumerate(r["hexes"]):
            st = sin if alive >> i & 1 else sout if r["fading"] >> i & 1 else 0
            if st:
                hx.append((x * 32 + 8 + OFF_X - sx, y * 32 + 16 * (x & 1) + OFF_Y - sy, st))
        if not hx:
            continue
        x0 = max(min(h[0] for h in hx) - (R - 1), 0)
        x1 = min(max(h[0] for h in hx) + R, W, x0 + ROWBUF)
        y0 = max(min(h[1] for h in hx) - (R - 1), 0)
        y1 = min(max(h[1] for h in hx) + R, H)
        for y in range(y0, y1):
            acc = [0] * (x1 - x0)
            for cx, cy, st in hx:
                ay = abs(y - cy)
                if ay >= R:
                    continue
                for x in range(max(cx - (R - 1), x0), min(cx + R, x1)):
                    ax = abs(x - cx)
                    h = max(ax, ay + (ax >> 1))
                    if h < R:
                        acc[x - x0] += (field[h] * st) >> 6
            r1 = (((((y + sy) >> SH1) + d1y) & 127) << 7)
            r2 = (((((y + sy) >> SH2) + d2y) & 127) << 7)
            for x in range(x0, x1):
                a = min(acc[x - x0], 255)
                if not a:
                    continue
                X = x + sx
                n = tile[r1 + (((X >> SH1) + d1x) & 127)] + tile[r2 + (((X >> SH2) + d2x) & 127)]
                n2 = n >> 1
                e = min(255, max(0, a + (n2 >> 1) - E_SWING))
                al = (opac[e] * dens[n2]) >> 8
                if not al:
                    continue
                q = expand(pixels[y * W + x], M565)
                q = ((q * (32 - al) + C * al) >> 5) & M565
                pixels[y * W + x] = (q | (q >> 16)) & 0xFFFF


def preview(path, seconds=10, step=3):
    """A wall over a mock battlefield: the cast fade-in, the hold, three hexes clearing at 5 s."""
    from PIL import Image, ImageDraw
    import build_sulphur_haze_cloud as CLOUD
    tile = CLOUD.tables()[0]
    W, H = 640, 420
    base = Image.new("RGB", (W, H), (78, 104, 52))
    dr = ImageDraw.Draw(base)
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            hh = _hash(x, y, 5) & 31
            dr.rectangle([x, y, x + 1, y + 1], fill=(70 + hh, 96 + hh, 46 + hh // 2))
    wall = [(10, 4), (10, 5), (9, 6), (9, 7), (10, 7), (10, 8),
            (11, 4), (11, 5), (10, 6), (11, 8), (11, 9)]                    # a wall the spread can make
    for hx in range(0, 20):
        for hy in range(0, 13):
            cx = hx * 32 + 8 + OFF_X
            cy = hy * 32 + 16 * (hx & 1) + OFF_Y
            pts = [(cx - 21, cy), (cx - 11, cy - 16), (cx + 11, cy - 16), (cx + 21, cy), (cx + 11, cy + 16), (cx - 11, cy + 16)]
            dr.line(pts + [pts[0]], fill=(110, 130, 70) if (hx, hy) in wall else (60, 82, 40))
    for (ux, uy, c) in ((5, 6, (40, 40, 140)), (6, 4, (40, 40, 140)), (10, 7, (40, 40, 140)), (15, 6, (150, 30, 30)), (14, 9, (150, 30, 30))):
        x0 = ux * 32 + 8 + OFF_X
        y0 = uy * 32 + 16 * (ux & 1) + OFF_Y
        dr.ellipse([x0 - 10, y0 - 18, x0 + 10, y0 + 10], fill=c)
        dr.ellipse([x0 - 6, y0 - 26, x0 + 6, y0 - 14], fill=(220, 190, 160))
    src = [(r >> 3) << 11 | (g >> 2) << 5 | b >> 3 for (r, g, b) in base.getdata()]
    rec = {"age": 1, "alive": (1 << len(wall)) - 1, "hexes": wall, "state": 0, "shown": 0,
           "stin": 0, "stout": 0, "fading": 0}
    frames = []
    for e in range(0, seconds * 30, step):
        now = 5000 + e
        if e >= 5 * 30:
            rec["alive"] &= ~((1 << 1) | (1 << 5) | (1 << 9))
        px = list(src)
        render(px, W, H, [rec], now, (0, 0), tile)
        im = Image.new("RGB", (W, H + 14), (20, 20, 20))
        frame = Image.new("RGB", (W, H))
        frame.putdata([((p >> 11) << 3, ((p >> 5) & 63) << 2, (p & 31) << 3) for p in px])
        im.paste(frame, (0, 0))
        ImageDraw.Draw(im).text((W - 60, H + 1), "%4.1f s" % (e / 30), fill=(200, 200, 200))
        frames.append(im)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=100, loop=0)
    print("wrote %s (%d frames, %d s at real speed)" % (path, len(frames), seconds))


def main():
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1])
        return
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    found = rng_sites(blobs)
    if found != RNG_SITES:
        sys.exit("ABORT: RNG_SITES are stale: %s" % " ".join("%08X" % a for a in found))
    hooks = [(TTC_VMT - 0x1C, struct.pack("<I", SIZE_OLD), struct.pack("<I", SIZE_NEW)),
             (SPELLTYPES + STEAM, b"\x00", bytes([CLASS_GEYSER]))]
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in B.items()))
    print("  entries: " + ", ".join("%s %08X" % (n, v) for n, v in E.items()))
    print("  used to %08X of %08X" % (max(va + len(b) for _n, va, b in blobs), SLOT[1]))
    run("build_steam_veil_tc -- Steam Veil (AoWTCPCK)", hooks, blobs, SLOT, [])


if __name__ == "__main__":
    main()
