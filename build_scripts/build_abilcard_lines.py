#!/usr/bin/env python3
r"""
build_abilcard_lines.py -- generated stat lines with icons on ability cards.  AoWz.exe + aowInt.dpl.

    python3 -B build_scripts/build_abilcard_lines.py            # dry run: state of both binaries
    python3 -B build_scripts/build_abilcard_lines.py --apply
    python3 -B build_scripts/build_abilcard_lines.py --undo     # surgical: both hooks, both slots
    python3 -B build_scripts/build_abilcard_lines.py --dis      # also disassemble the caves

Ported from Inioch's AoWx (1.37.426 "ranged ability descriptions (when right-clicked) now show base
ATK/DMG, damage type(s) and projectile count"; 1.37.434 "status effect ability descriptions updated
to show stat decreases").  Owner's rulings 2026-11-21: the lines state what is active in Ziggurat,
read from the live engine objects so a re-tune moves them; ranged lines show the clicked unit's
current values in the unit window and in battle, base values elsewhere; icons, as AoWx, plus the
base game's damage-type icons from the auto-combat view; the numbers the written texts carried are
trimmed (`build_pfs_typos.py` and the six feature `_pfs` scripts, see "Text" below).

WHAT THE CARD SHOWS (below the written text, after a blank line, one centred line)
  Ranged attack (any ability whose class chain holds TRangedAttackAbility: arrows, bolts, breaths,
  Flame Throwing, Thunderstrike, Explosive Flask, Bane Javelin, Flaming Skull, ...):
      [sword] ATK  [star] DAM  xN (shots, only when more than one)  [damage-type icons]
      ATK = VMT +0x114 GetAttackRA(unit), DAM = +0x110 GetDamageRA(unit), shots = +0x118
      GetAttackRepeatRA, types = +0x11C GetDamageTypesRA -- the calls CreateRangedAttackCA makes
      (0x5576EAE4), so Marksmanship (items included) and the underground malus are in a unit's
      values.  Target-dependent caves (slayers, Shield, Magebane, invisibility) are not.
      Type icons: Fire, Cold, Lightning, Magic, Poison, Death, Holy (bits 0..6, in that order).
      Physical (bit 7) is not drawn (owner, 2026-12-07: its splat beside the [star] read as a
      second damage icon), so a Physical-only line ends at DAM / xN.  Wall (bit 8) and None
      (bit 9) are not drawn: the Wall splat is the Physical one, and the texts already say
      "wall or unit".
  Status effect (an id in STATUS below):
      [sword] ATK  [shield] DEF  [star] DAM  [ankh] RES, each only when non-zero, signed
      -- the ability's own getters, VMT +0x5C/+0x60/+0x68/+0x64 (GetX(self, owner) -> signed
      byte), the values TAbilityOwner.GetAbAttackAll & co. sum into the unit's stats.  Asleep and
      Petrified are run-time VMT copies of Stunned (build_lethe.py, build_stonegaze.py); calling
      through the object's own VMT reads the copy.  Today: Asleep -4 DEF, Stunned -4 DEF, Cursed
      -4 DEF -4 RES, Entangled -4 DEF, Frozen +3 DEF, Poisoned -3 ATK -3 DAM, Webbed -4 DEF,
      Vertigo -3 ATK -3 DEF, Petrified +8 DEF.  Morale effects (Holy Fear, Panicked) and
      HP/move/damage-taken effects are not getters and keep their written numbers.
  The unit: unit window (return address 0x40ABB0) -> [[[0x45A420]]+0xC0], the unit the window
  shows; battle unit panel (0x434A11) -> [[[[0x45A420]]+0xC4]+0x1C]+0x4C, the panel's combat
  unit's TAbstractUnit (what TCombatUnit.GetAbilityOwner returns).  City, production, hero
  level-up and leader setup cards pass nil: base values.

THE CARD (AoWz.exe)
  0x0040701C (TInfoBanner card, 8 callers) reads the text with `TStrings.GetTextStr` at
  0x00407040 (7 B: mov eax,esi / mov ecx,[eax] / call [ecx+0x1C]) -> jmp cave_card + 2 nop.
  cave_card replays it, finds the ability whose +0x10 list is ESI in TAbilityControl's list
  ([[[0x45DF78]]+0x80]+8), picks the unit by the card's return address, writes the markup into a
  ShortString and LStrCat's it onto [ebp-4].  Icons come from two image libraries:
    IntGfxMod.UnitIcons ([[0x45A4A0]]+0x80, Int\Icons.ILB): 0 sword ATK, 1 shield DEF, 2 star DAM,
      3 ankh RES -- the unit window's own stat icons (AoWx uses 0 and 2 of the same library).
    AoWHSSet+0x50 (Images\Combat.ILB): type t's HitIcon is image t+10 (AoWE.ShowDamageIcon
      0x5575A8CC, the auto-combat damage splat).
  Caves in two .hcol free runs (12-re-toolchain.md §6.2): the routine at 0x0062DA00
  (0x0062DA00..0x0062DBFF), and at 0x0062DE00 (0x0062DE00..0x0062DFFF) a table of 5-byte jumps to
  the helpers (do_ranged, put_statval, put_num, put_dec, put_crlf, put_type, put_stat_icon,
  put_icon), the helpers and the STATUS id bytes.  Absolute addresses are fine: the exe never rebases.

THE MARKUP (one memo line; the memo never word-wraps it: it holds no space)
  \x01 HHHHHHHH II   an icon: image II (2 hex) of the TCustomImageLibrary at HHHHHHHH (8 hex)
  \x02 text          a text run, up to the next \x01/\x02 (7 characters kept)
  A line is markup only if its first character is \x01; every other line draws as before.

THE RENDERER (aowInt.dpl, PIC)
  TAOWMemo.Draw's centred-text call `call TImageLibraryFont.SetText` at 0x598198A6 (5 B, the
  taCenter arm; the card's InfoMemo is taCenter) -> `call cave_render`.  Same arguments as SetText
  (EAX font, EDX x, ECX y, [esp+4] surface, [esp+8] text; ret 8).  A markup line is parsed into
  items: an icon's visible box is the TRLESprite16 clip rectangle (+0x50 x, +0x54 y, +0x58 w,
  +0x5C h, plus the image shifts +0x28/+0x2C), or the whole image (+0x20 w, +0x24 h) for other
  image classes; text width from GetTextWidth on a stack AnsiString (refcount -1).  The row is
  centred on the line's raw centre (Draw's x plus half the raw width).  When every icon is at most
  1.5 rows tall (the 15 px stat icons) the row keeps its own line: icons centred on
  y + ItemHeight/2, text at y.  Taller icons (the 18-32 px damage splats) get AoWx's two-row band:
  icons centred on y + ItemHeight, text at y + ItemHeight/2 (ItemHeight = memo +0x164, Self from
  Draw's [ebp-4]).  Gaps: icon->text 1 px, otherwise 5 px.  Any malformed item, a nil library or a
  nil image falls back to the plain SetText.
  Fit at 640x480: the card memo is 178x90 px, 10 px rows, 9 visible.  The card adds one blank row
  and the markup row and nothing after it (a trailing blank row only adds a scroll bar), so a text
  of up to 7 rows keeps a stat line in view and up to 6 rows a ranged line.
  Cave 0x59827000 (CODE zero tail; nothing else declares 0x59825000..0x5982FFFF except
  build_error_detail.py's 0x59826000..0x598261FF), slot 0x59827000..0x598277FF.

RNG: none.  Nothing is serialised; display only.  No AoWEPACK.dpl bytes, so no Ghidra layer.

COUPLINGS
  * build_pfs_typos.py rows and the DESC constants of build_satchels_pfs.py, build_lethe_pfs.py,
    build_thunderstrike_pfs.py, build_banejavelin_pfs.py, build_flamingskull_pfs.py and
    build_stonegaze_pfs.py were trimmed of the numbers this line now shows (2026-11-21); the trims
    landed through build_pfs_typos.py's tag-5 rows only.  ⚠ Do not re-apply those six feature
    scripts to rewrite a text: their --apply rebuilds the whole record and would undo later changes
    to its other fields (Thunderstrike tag 8, Bane Javelin tag 6, the Satchels/Lethe spell records).
    build_thunderstrike_pfs.py, build_stonegaze_pfs.py and build_voidsickness_pfs.py find donor
    records by their card text; their checks were loosened to the trimmed texts.  Undoing this
    script leaves those cards without numbers: re-tune the texts back first if that matters.
  * A new ranged ability is covered by its class; a new status effect needs its id in STATUS
    (and a getter that does not read the owner: nil is passed off the unit window and battle).
  * aowInt.dpl 0x598198A6 is the only taCenter SetText in TAOWMemo.Draw; build_memo_clamp.py
    (SetListOff) and build_error_detail.py (the Draw's MessageBoxA) touch other bytes.

Revert: --undo restores both hooks and zeroes both slots.
"""
import os, re, sys, struct
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zigexe                                                    # noqa: E402
import aowepack_patch as P                                       # noqa: E402
from aowepack_patch import asm                                   # noqa: E402

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
if os.environ.get("AOW_GAME_DIR"):          # a scratch copy: leave every running game alone
    P.kill_aow = lambda: print("  (scratch target: no running game is stopped)")

# ---------------------------------------------------------------- AoWz.exe
EXE_BASE = 0x00400000
HOOK_EXE, VAN_EXE, RESUME_EXE = 0x00407040, bytes.fromhex("8bc68b08ff511c"), 0x00407047
FN_EXE = (0x0040701C, 0x0040707A)                     # the card routine
SLOT_EXE = (0x0062DA00, 0x0062DC00)                   # main routine
SLOT_EXE2 = (0x0062DE00, 0x0062E000)                  # helpers + status table
CAVE_EXE, CAVE_EXE2 = 0x0062DA00, 0x0062DE00
ENTRIES = ("do_ranged", "put_statval", "put_num", "put_dec", "put_crlf", "put_type", "put_stat_icon", "put_icon")
RET_UNITWIN, RET_TCUNIT = 0x0040ABB0, 0x00434A11       # return addresses of the two unit callers
IAT_HSSET = 0x0045DF78                                 # -> AoWE.AoWHSSet (variable import)
VAR_GAMEUI = 0x0045A420                                # -> var; +0xC0 unit window unit, +0xC4 TC unit HS
VAR_INTGFX = 0x0045A4A0                                # -> IntGfxMod; +0x80 UnitIcons (Int\Icons.ILB)
LSTR_FROMSTR, LSTR_CAT, LSTR_CLR = 0x00401100, 0x00401118, 0x004010D8

# Status effects that get a line.  Every one has TAbility's own 0 stubs or a constant getter
# (checked live 2026-11-21: Stunned/Webbed/Entangled -4, Cursed -4/-4, Frozen +3, Poisoned -3/-3,
# Vertigo -3/-3, Asleep and Petrified as above, Void Sickness's copy `xor eax,eax`).
STATUS = (0x22, 0x30, 0x35, 0x50, 0x5C, 0x5D, 0x5E, 0x5F, 0x60, 0x61, 0x62, 0x66, 0x67, 0x68, 0x6B,
          0x6C, 0x7F, 0x83, 0x84, 0x89, 0x95, 0x96, 0xB2, 0xB3, 0xB4, 0xB5, 0xB6, 0xB7, 0xB8, 0xB9,
          0xBB, 0xCC)


HELPERS = """
    do_ranged:
        call put_crlf
        xor  edx, edx
        call put_stat_icon
        mov  eax, ebx
        mov  edx, dword ptr [ebp-4]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0x114]
        movzx eax, al
        call put_num
        mov  edx, 2
        call put_stat_icon
        mov  eax, ebx
        mov  edx, dword ptr [ebp-4]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0x110]
        movzx eax, al
        call put_num
        mov  eax, ebx
        mov  edx, dword ptr [ebp-4]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0x118]
        movzx eax, al
        cmp  eax, 1
        jbe  b_types
        mov  byte ptr [edi], 2
        mov  byte ptr [edi+1], 0x78
        add  edi, 2
        call put_dec
    b_types:
        mov  eax, ebx
        mov  edx, dword ptr [ebp-4]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0x11C]
        movzx eax, ax
        mov  dword ptr [ebp-0x14], eax
        xor  edx, edx
    b_tl:
        call put_type
        inc  edx
        cmp  edx, 7
        jb   b_tl
        ret

    put_statval:
        push edx
        mov  eax, ebx
        mov  edx, dword ptr [ebp-4]
        add  ecx, dword ptr [eax]
        call dword ptr [ecx]
        pop  edx
        movsx eax, al
        test eax, eax
        jz   ps_r
        push eax
        call put_stat_icon
        pop  eax
        mov  byte ptr [edi], 2
        inc  edi
        mov  byte ptr [edi], 0x2B
        test eax, eax
        jns  ps_pos
        mov  byte ptr [edi], 0x2D
        neg  eax
    ps_pos:
        inc  edi
        call put_dec
    ps_r:
        ret

    put_num:
        mov  byte ptr [edi], 2
        inc  edi
    put_dec:
        push edx
        push ecx
        cmp  eax, 100
        jb   pd2
        xor  edx, edx
        mov  ecx, 100
        div  ecx
        add  al, 0x30
        mov  byte ptr [edi], al
        inc  edi
        mov  eax, edx
        jmp  pd10
    pd2:
        cmp  eax, 10
        jb   pd1
    pd10:
        xor  edx, edx
        mov  ecx, 10
        div  ecx
        add  al, 0x30
        mov  byte ptr [edi], al
        inc  edi
        mov  eax, edx
    pd1:
        add  al, 0x30
        mov  byte ptr [edi], al
        inc  edi
        pop  ecx
        pop  edx
        ret

    put_crlf:
        mov  word ptr [edi], 0x0A0D
        add  edi, 2
        ret

    put_type:
        mov  eax, dword ptr [ebp-0x14]
        bt   eax, edx
        jnc  pt_r
        push edx
        add  edx, 10
        mov  eax, dword ptr [ebp-0x10]
        call put_icon
        pop  edx
    pt_r:
        ret

    put_stat_icon:
        mov  eax, dword ptr [ebp-0xC]
    put_icon:
        test eax, eax
        jz   pi_r
        push edx
        push ecx
        mov  byte ptr [edi], 1
        inc  edi
        mov  ecx, 8
    pi_l:
        rol  eax, 4
        call hexch
        dec  ecx
        jnz  pi_l
        mov  eax, dword ptr [esp+4]
        shl  eax, 24
        mov  ecx, 2
    pi_2:
        rol  eax, 4
        call hexch
        dec  ecx
        jnz  pi_2
        pop  ecx
        pop  edx
    pi_r:
        ret

    hexch:
        push eax
        and  al, 0xF
        cmp  al, 10
        jb   hc1
        add  al, 7
    hc1:
        add  al, 0x30
        mov  byte ptr [edi], al
        inc  edi
        pop  eax
        ret
"""


def exe_cave():
    n = len(STATUS)
    src = f"""
    cave:
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0x1c]
        pushal
        call build
        popal
        jmp  {RESUME_EXE:#x}

    build:
        mov  eax, dword ptr [{IAT_HSSET:#x}]
        mov  eax, dword ptr [eax]
        test eax, eax
        jz   b_ret
        mov  eax, dword ptr [eax+0x80]
        test eax, eax
        jz   b_ret
        mov  eax, dword ptr [eax+8]
        test eax, eax
        jz   b_ret
        mov  ecx, dword ptr [eax+8]
        mov  edx, dword ptr [eax+4]
    b_find:
        dec  ecx
        js   b_ret
        mov  ebx, dword ptr [edx+ecx*4]
        test ebx, ebx
        jz   b_find
        cmp  dword ptr [ebx+0x10], esi
        jne  b_find
        xor  edi, edi
        mov  eax, dword ptr [ebp+4]
        cmp  eax, {RET_UNITWIN:#x}
        jne  b_n1
        mov  eax, dword ptr [{VAR_GAMEUI:#x}]
        mov  eax, dword ptr [eax]
        test eax, eax
        jz   b_u
        mov  edi, dword ptr [eax+0xC0]
        jmp  b_u
    b_n1:
        cmp  eax, {RET_TCUNIT:#x}
        jne  b_u
        mov  eax, dword ptr [{VAR_GAMEUI:#x}]
        mov  eax, dword ptr [eax]
        test eax, eax
        jz   b_u
        mov  eax, dword ptr [eax+0xC4]
        test eax, eax
        jz   b_u
        mov  eax, dword ptr [eax+0x1C]
        test eax, eax
        jz   b_u
        mov  edi, dword ptr [eax+0x4C]
    b_u:
        push ebp
        mov  ebp, esp
        sub  esp, 0x118
        mov  dword ptr [ebp-4], edi
        mov  dword ptr [ebp-8], 0
        mov  eax, dword ptr [{VAR_INTGFX:#x}]
        mov  eax, dword ptr [eax]
        test eax, eax
        jz   b_out
        mov  eax, dword ptr [eax+0x80]
        mov  dword ptr [ebp-0xC], eax
        mov  eax, dword ptr [{IAT_HSSET:#x}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax+0x50]
        mov  dword ptr [ebp-0x10], eax
        lea  edi, [ebp-0x117]
        mov  eax, dword ptr [ebx]
        mov  ecx, 8
    b_cls:
        mov  edx, dword ptr [eax-0x20]
        cmp  byte ptr [edx], 0x14
        jne  b_par
        cmp  dword ptr [edx+1], 0x6e615254
        jne  b_par
        cmp  dword ptr [edx+5], 0x41646567
        jne  b_par
        cmp  dword ptr [edx+9], 0x63617474
        jne  b_par
        cmp  dword ptr [edx+0xD], 0x6962416b
        jne  b_par
        cmp  dword ptr [edx+0x11], 0x7974696c
        je   b_ranged
    b_par:
        mov  eax, dword ptr [eax-0x18]
        test eax, eax
        jz   b_status
        mov  eax, dword ptr [eax]
        dec  ecx
        jnz  b_cls
        jmp  b_status

    b_ranged:
        call do_ranged
        jmp  b_done

    b_status:
        mov  eax, dword ptr [ebx+0xC]
        cmp  eax, 0xFF
        ja   b_done
        mov  ecx, offset_status
        mov  edx, {n}
    b_sl:
        cmp  byte ptr [ecx], al
        je   b_isstat
        inc  ecx
        dec  edx
        jnz  b_sl
        jmp  b_done
    b_isstat:
        call put_crlf
        mov  esi, edi
        mov  ecx, 0x5C
        xor  edx, edx
        call put_statval
        mov  ecx, 0x60
        mov  edx, 1
        call put_statval
        mov  ecx, 0x68
        mov  edx, 2
        call put_statval
        mov  ecx, 0x64
        mov  edx, 3
        call put_statval
        cmp  edi, esi
        je   b_empty
        jmp  b_done
    b_empty:
        lea  edi, [ebp-0x117]

    b_done:
        lea  eax, [ebp-0x117]
        mov  ecx, edi
        sub  ecx, eax
        jz   b_out
        mov  byte ptr [ebp-0x118], cl
        lea  eax, [ebp-8]
        lea  edx, [ebp-0x118]
        call {LSTR_FROMSTR:#x}
        mov  eax, dword ptr [ebp]
        lea  eax, [eax-4]
        mov  edx, dword ptr [ebp-8]
        call {LSTR_CAT:#x}
        lea  eax, [ebp-8]
        call {LSTR_CLR:#x}
    b_out:
        mov  esp, ebp
        pop  ebp
    b_ret:
        ret

    """
    # The helpers live in the second run behind a table of 5-byte jumps, one per entry point the
    # main routine calls; the status table follows them.
    # Pass 1 assembles `mov eax, <entry>` (B8 imm32, always 5 bytes) to learn each entry's address;
    # the table is then rewritten as E9 rel32 jumps, which moves nothing behind it.
    probe = asm("".join("        mov  eax, %s\n" % e for e in ENTRIES) + HELPERS, CAVE_EXE2)
    assert all(probe[5 * k] == 0xB8 for k in range(len(ENTRIES))), "probe table is not 5-byte movs"
    jt = b""
    for k in range(len(ENTRIES)):
        dst = struct.unpack_from("<I", probe, 5 * k + 1)[0]
        jt += b"\xE9" + struct.pack("<i", dst - (CAVE_EXE2 + 5 * k + 5))
    hl = jt + probe[5 * len(ENTRIES):]
    tbl = CAVE_EXE2 + len(hl)
    main = src.replace("offset_status", "%#x" % tbl)
    for k, e in enumerate(ENTRIES):
        main = re.sub(r"call %s$" % e, "call %#x" % (CAVE_EXE2 + 5 * k), main, flags=re.M)
    return asm(main, CAVE_EXE), hl + bytes(STATUS)


# ---------------------------------------------------------------- aowInt.dpl
INT_BASE = 0x59800000
HOOK_INT = 0x598198A6
FN_INT = (0x59819368, 0x59819B18)                     # AoWMemo.TAOWMemo.Draw
F_SETTEXT, F_TEXTWIDTH, F_SHOWCLIPPED, F_LIBGET = 0x59801894, 0x59801884, 0x59801864, 0x598018D4
VAN_INT = b"\xE8" + struct.pack("<i", F_SETTEXT - (HOOK_INT + 5))
SLOT_INT = (0x59827000, 0x59827800)
CAVE_INT = 0x59827000
ITEMS, POOL, NMAX, ISZ = 0x1B0, 0x2B0, 16, 0x18


def int_cave():
    src = f"""
    render:
        push ebx
        push esi
        push edi
        push ebp
        mov  esi, dword ptr [esp+0x18]
        test esi, esi
        jz   r_plain0
        cmp  byte ptr [esi], 1
        jne  r_plain0
        cmp  dword ptr [esi-4], 11
        jl   r_plain0
        mov  edi, ebp
        mov  ebp, esp
        sub  esp, 0x2C0
        mov  dword ptr [ebp-4], eax
        mov  dword ptr [ebp-8], edx
        mov  dword ptr [ebp-0xC], ecx
        mov  dword ptr [ebp-0x10], edi
        mov  dword ptr [ebp-0x18], 0
        mov  dword ptr [ebp-0x30], 0
        mov  ecx, dword ptr [esi-4]
        lea  ecx, [esi+ecx]
        mov  dword ptr [ebp-0x28], ecx
        mov  ebx, esi
    r_parse:
        cmp  ebx, dword ptr [ebp-0x28]
        jae  r_parsed
        mov  eax, dword ptr [ebp-0x18]
        cmp  eax, {NMAX}
        jae  r_parsed
        imul edi, eax, {ISZ}
        lea  edi, [ebp+edi-{ITEMS:#x}]
        mov  al, byte ptr [ebx]
        cmp  al, 1
        je   r_icon
        cmp  al, 2
        je   r_text
        jmp  r_abort
    r_icon:
        lea  eax, [ebx+11]
        cmp  eax, dword ptr [ebp-0x28]
        ja   r_abort
        lea  esi, [ebx+1]
        mov  ecx, 8
        call hexn
        push edx
        mov  ecx, 2
        call hexn
        pop  eax
        mov  ebx, esi
        test eax, eax
        jz   r_abort
        call {F_LIBGET:#x}
        test eax, eax
        jz   r_abort
        mov  dword ptr [edi], 1
        mov  dword ptr [edi+4], eax
        mov  ecx, dword ptr [eax+0x20]
        mov  dword ptr [edi+8], ecx
        mov  ecx, dword ptr [eax+0x24]
        xor  edx, edx
        xor  esi, esi
        call is_rle
        jne  r_box
        mov  edx, dword ptr [eax+0x50]
        mov  esi, dword ptr [eax+0x54]
        mov  ecx, dword ptr [eax+0x58]
        mov  dword ptr [edi+8], ecx
        mov  ecx, dword ptr [eax+0x5C]
    r_box:
        cmp  ecx, dword ptr [ebp-0x30]
        jle  r_box2
        mov  dword ptr [ebp-0x30], ecx
    r_box2:
        add  edx, dword ptr [eax+0x28]
        neg  edx
        mov  dword ptr [edi+0xC], edx
        sar  ecx, 1
        add  esi, ecx
        add  esi, dword ptr [eax+0x2C]
        neg  esi
        mov  dword ptr [edi+0x10], esi
        jmp  r_next
    r_text:
        inc  ebx
        mov  eax, dword ptr [ebp-0x18]
        shl  eax, 4
        lea  esi, [ebp+eax-{POOL:#x}]
        mov  dword ptr [esi], 0xFFFFFFFF
        lea  edx, [esi+8]
        xor  ecx, ecx
    r_tc:
        cmp  ebx, dword ptr [ebp-0x28]
        jae  r_tend
        mov  al, byte ptr [ebx]
        cmp  al, 2
        jbe  r_tend
        cmp  ecx, 7
        jae  r_tskip
        mov  byte ptr [edx+ecx], al
        inc  ecx
    r_tskip:
        inc  ebx
        jmp  r_tc
    r_tend:
        mov  byte ptr [edx+ecx], 0
        mov  dword ptr [esi+4], ecx
        mov  dword ptr [edi], 2
        mov  dword ptr [edi+4], edx
        mov  eax, dword ptr [ebp-4]
        call {F_TEXTWIDTH:#x}
        mov  dword ptr [edi+8], eax
    r_next:
        inc  dword ptr [ebp-0x18]
        jmp  r_parse

    r_parsed:
        cmp  dword ptr [ebp-0x18], 0
        je   r_abort
        xor  ecx, ecx
        xor  edx, edx
        mov  ebx, dword ptr [ebp-0x18]
        lea  edi, [ebp-{ITEMS:#x}]
    r_tw:
        call gap
        add  ecx, eax
        add  ecx, dword ptr [edi+8]
        mov  edx, dword ptr [edi]
        add  edi, {ISZ}
        dec  ebx
        jnz  r_tw
        mov  dword ptr [ebp-0x14], ecx
        mov  eax, dword ptr [ebp-4]
        mov  edx, dword ptr [ebp+0x18]
        call {F_TEXTWIDTH:#x}
        sar  eax, 1
        add  eax, dword ptr [ebp-8]
        mov  ecx, dword ptr [ebp-0x14]
        sar  ecx, 1
        sub  eax, ecx
        mov  dword ptr [ebp-0x1C], eax
        mov  eax, dword ptr [ebp-0x10]
        mov  eax, dword ptr [eax-4]
        mov  eax, dword ptr [eax+0x164]
        mov  ecx, eax
        sar  ecx, 1
        add  ecx, eax
        cmp  dword ptr [ebp-0x30], ecx
        jg   r_band2
        mov  ecx, dword ptr [ebp-0xC]
        mov  dword ptr [ebp-0x24], ecx
        sar  eax, 1
        add  ecx, eax
        mov  dword ptr [ebp-0x20], ecx
        jmp  r_banded
    r_band2:
        mov  ecx, dword ptr [ebp-0xC]
        add  ecx, eax
        mov  dword ptr [ebp-0x20], ecx
        sar  eax, 1
        add  eax, dword ptr [ebp-0xC]
        mov  dword ptr [ebp-0x24], eax
    r_banded:
        mov  dword ptr [ebp-0x2C], 0
        mov  ebx, dword ptr [ebp-0x18]
        lea  edi, [ebp-{ITEMS:#x}]
    r_dl:
        mov  edx, dword ptr [ebp-0x2C]
        call gap
        add  dword ptr [ebp-0x1C], eax
        cmp  dword ptr [edi], 1
        jne  r_dtext
        push dword ptr [ebp+0x14]
        mov  eax, dword ptr [edi+4]
        mov  edx, dword ptr [ebp-0x1C]
        add  edx, dword ptr [edi+0xC]
        mov  ecx, dword ptr [ebp-0x20]
        add  ecx, dword ptr [edi+0x10]
        call {F_SHOWCLIPPED:#x}
        jmp  r_dadv
    r_dtext:
        push dword ptr [edi+4]
        push dword ptr [ebp+0x14]
        mov  eax, dword ptr [ebp-4]
        mov  edx, dword ptr [ebp-0x1C]
        mov  ecx, dword ptr [ebp-0x24]
        call {F_SETTEXT:#x}
    r_dadv:
        mov  eax, dword ptr [edi+8]
        add  dword ptr [ebp-0x1C], eax
        mov  eax, dword ptr [edi]
        mov  dword ptr [ebp-0x2C], eax
        add  edi, {ISZ}
        dec  ebx
        jnz  r_dl
        mov  esp, ebp
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret  8
    r_abort:
        mov  eax, dword ptr [ebp-4]
        mov  edx, dword ptr [ebp-8]
        mov  ecx, dword ptr [ebp-0xC]
        mov  esp, ebp
    r_plain0:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        jmp  {F_SETTEXT:#x}

    gap:
        xor  eax, eax
        test edx, edx
        jz   g_r
        mov  eax, 5
        cmp  dword ptr [edi], 2
        jne  g_r
        cmp  edx, 1
        jne  g_r
        mov  eax, 1
    g_r:
        ret

    hexn:
        xor  edx, edx
    hx_l:
        movzx eax, byte ptr [esi]
        inc  esi
        sub  eax, 0x30
        cmp  eax, 9
        jbe  hx_d
        sub  eax, 7
    hx_d:
        and  eax, 0xF
        shl  edx, 4
        or   edx, eax
        dec  ecx
        jnz  hx_l
        ret

    is_rle:
        push eax
        push ecx
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax-0x20]
        movzx ecx, byte ptr [eax]
        cmp  ecx, 11
        jb   ir_no
        lea  eax, [eax+ecx-10]
        cmp  dword ptr [eax], 0x53454C52
        jne  ir_out
        cmp  dword ptr [eax+4], 0x74697270
        jne  ir_out
        cmp  word ptr [eax+8], 0x3165
        jne  ir_out
        cmp  byte ptr [eax+10], 0x36
        jmp  ir_out
    ir_no:
        or   ecx, 1
    ir_out:
        pop  ecx
        pop  eax
        ret
    """
    return asm(src, CAVE_INT)


# ---------------------------------------------------------------- generic PE plumbing
def sections(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    return e, [struct.unpack_from("<IIII", d, e + 24 + opt + 40 * i + 8) for i in range(nsec)]


def va2off(d, base, va):
    rva = va - base
    for vsize, vaddr, rsize, raw in sections(d)[1]:
        if vaddr <= rva < vaddr + rsize:
            return raw + (rva - vaddr)
    sys.exit("ABORT: VA %08X has no file bytes" % va)


def relocs_in(d, base, lo, hi):
    e = sections(d)[0]
    rva, size = struct.unpack_from("<II", d, e + 24 + 136)
    if not size:
        return []
    off = va2off(d, base, base + rva)
    end, hits = off + size, []
    while off < end:
        page, blk = struct.unpack_from("<II", d, off)
        if blk < 8:
            break
        for k in range((blk - 8) // 2):
            ent = struct.unpack_from("<H", d, off + 8 + 2 * k)[0]
            va = base + page + (ent & 0xFFF)
            if ent >> 12 and va < hi and va + 4 > lo:
                hits.append(va)
        off += blk
    return hits


def jumps_into(d, base, lo, hi, fn):
    """Jumps that land strictly inside (lo, hi): any E8/E9 rel32 in an executable section (byte
    scan), and every relative jump/call capstone decodes in the host function fn = (start, end).
    A hook must not cut an instruction something else jumps to."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    hits = []
    e = sections(d)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    for i in range(nsec):
        sh = e + 24 + opt + 40 * i
        vsize, vaddr, rsize, raw = struct.unpack_from("<IIII", d, sh + 8)
        if not struct.unpack_from("<I", d, sh + 36)[0] & 0x20000000:
            continue
        for j in range(raw, raw + min(vsize or rsize, rsize) - 5):
            if d[j] in (0xE8, 0xE9):
                src = base + vaddr + (j - raw)
                t = src + 5 + struct.unpack_from("<i", d, j + 1)[0]
                if lo < t < hi and not (lo <= src < hi):
                    hits.append(src)
    f0, f1 = fn
    o = va2off(d, base, f0)
    for ins in Cs(CS_ARCH_X86, CS_MODE_32).disasm(bytes(d[o:o + f1 - f0]), f0):
        if lo <= ins.address < hi or not (ins.mnemonic.startswith("j") or ins.mnemonic == "call"):
            continue
        try:
            t = int(ins.op_str, 16)
        except ValueError:
            continue
        if lo < t < hi:
            hits.append(ins.address)
    return sorted(set(hits))


def target(name, path, base, hook, van, new, slots, caves, fn):
    d = bytearray(open(path, "rb").read())
    o = va2off(d, base, hook)
    cur = bytes(d[o:o + len(van)])
    hs = "vanilla" if cur == van else "installed" if cur == new else "FOREIGN " + cur.hex(" ")
    zone = b"".join(bytes(d[va2off(d, base, lo):va2off(d, base, lo) + (hi - lo)]) for lo, hi in slots)
    ours = all(bytes(d[va2off(d, base, va):va2off(d, base, va) + len(b)]) == b for va, b in caves)
    rl = relocs_in(d, base, hook, hook + len(van)) + [v for lo, hi in slots for v in relocs_in(d, base, lo, hi)]
    inner = jumps_into(d, base, hook, hook + len(van), fn)
    # An installed hook means the slots hold this script's caves; if they differ from the ones
    # built now they are an earlier tune (STALE), which --apply rewrites in place.
    state = ("VANILLA" if hs == "vanilla" and not any(zone) else
             "INSTALLED" if hs == "installed" and ours else
             "STALE" if hs == "installed" else "MIXED")
    print("  %-12s %-9s hook %08X: %s   slots %s: %s   .reloc: %s   jumps into hook: %s"
          % (name, state, hook, hs.split()[0], ", ".join("%08X-%08X" % sl for sl in slots),
             "zero" if not any(zone) else "our caves" if ours else
             "an earlier tune" if hs == "installed" else "NOT ZERO",
             ", ".join("%08X" % v for v in rl) or "none", ", ".join("%08X" % v for v in inner) or "none"))
    bad = hs.startswith("FOREIGN") or rl or inner or (any(zone) and not ours and hs != "installed")
    return dict(name=name, path=path, base=base, d=d, hook=hook, van=van, new=new, slots=slots,
                caves=caves, state=state, bad=bad)


def write(t, apply_):
    d, base = t["d"], t["base"]
    buf = bytearray(d)
    for lo, hi in t["slots"]:
        o = va2off(d, base, lo)
        buf[o:o + (hi - lo)] = b"\0" * (hi - lo)
    if apply_:
        for va, blob in t["caves"]:
            o = va2off(d, base, va)
            buf[o:o + len(blob)] = blob
    o = va2off(d, base, t["hook"])
    new = t["new"] if apply_ else t["van"]
    buf[o:o + len(new)] = new
    P.write_atomic(t["path"], buf, expect=d)
    back = open(t["path"], "rb").read()
    o = va2off(back, base, t["hook"])
    assert back[o:o + len(t["van"])] == (t["new"] if apply_ else t["van"]), "%s hook did not stick" % t["name"]


def main():
    args = sys.argv[1:]
    apply_, undo, dis = "--apply" in args, "--undo" in args, "--dis" in args
    if apply_ and undo:
        sys.exit("--apply and --undo are exclusive")
    (ce, ce2), ci = exe_cave(), int_cave()
    assert CAVE_EXE + len(ce) <= SLOT_EXE[1], "exe cave %d B overflows its slot" % len(ce)
    assert CAVE_EXE2 + len(ce2) <= SLOT_EXE2[1], "exe helpers %d B overflow their slot" % len(ce2)
    assert CAVE_INT + len(ci) <= SLOT_INT[1], "aowInt cave %d B overflows its slot" % len(ci)
    hook_exe = b"\xE9" + struct.pack("<i", CAVE_EXE - (HOOK_EXE + 5)) + b"\x90\x90"
    hook_int = b"\xE8" + struct.pack("<i", CAVE_INT - (HOOK_INT + 5))
    print("build_abilcard_lines -- %s\n  caves: exe %d B at %08X + %d B at %08X, aowInt %d B at %08X"
          % (GAME, len(ce), CAVE_EXE, len(ce2), CAVE_EXE2, len(ci), CAVE_INT))
    ts = [target(zigexe.GAME_EXE, os.path.join(GAME, zigexe.GAME_EXE), EXE_BASE, HOOK_EXE, VAN_EXE,
                 hook_exe, [SLOT_EXE, SLOT_EXE2], [(CAVE_EXE, ce), (CAVE_EXE2, ce2)], FN_EXE),
          target("aowInt.dpl", os.path.join(GAME, "aowInt.dpl"), INT_BASE, HOOK_INT, VAN_INT,
                 hook_int, [SLOT_INT], [(CAVE_INT, ci)], FN_INT)]
    if dis:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
        for va, blob in ((CAVE_EXE, ce), (CAVE_EXE2, ce2), (CAVE_INT, ci)):
            print("\n; ---- %08X (%d B)" % (va, len(blob)))
            for ins in Cs(CS_ARCH_X86, CS_MODE_32).disasm(blob, va):
                print("  %08X  %-7s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if any(t["bad"] for t in ts):
        sys.exit("ABORT: foreign bytes at a hook, a .reloc or a jump under a hook/slot, or a slot not ours")
    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    want = "INSTALLED" if apply_ else "VANILLA"
    todo = [t for t in ts if t["state"] != want]
    if not todo:
        print("\nnothing to do")
        return
    P.kill_aow()
    for t in todo:
        write(t, apply_)
    print("\n%s: %s" % ("APPLIED" if apply_ else "UNDONE -- hooks vanilla, slots zeroed",
                        ", ".join(t["name"] for t in todo)))


if __name__ == "__main__":
    main()
