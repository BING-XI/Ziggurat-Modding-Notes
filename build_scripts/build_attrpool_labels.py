#!/usr/bin/env python
r"""
build_attrpool_labels.py -- the hero windows show the attribute pool beside the skill pool.
AoWEPACK.dpl + AoWz.exe + AoWDevEd.exe (then build_zigeditor.py --apply).  2026-12-16, part of
the two-pool design (build_hero_attrpool.py).

WHERE
    level-up dialog   AoWz.exe THeroUpgradeDlg, built at 0x0044679B; layout set by the owner
                      2026-12-17 and laid out by build_herodlg_columns.py:
                        Alignment (+0xB0, the stonework bar that read "Assign Skill Points")
                            "Skill Points c/o"
                        AttrPts (+0x240, its clone in box B's header row, between Add and Done)
                            "Attribute Points a/b"
                        SkillPointsLbl (+0x7C, under "<hero> made a level!")
                            "N experience points to next level" ("1 experience point ..."); empty
                            from level 30 or when the next level needs no more experience
                      (c, a = the dialog's working copy [dlg+0x1DC]; o, b = the hero as the dialog
                      opened [dlg+0x1D8]; experience = GetNextLevelExperience - GetExperience of
                      [dlg+0x1D8], VMT +0x164/+0x15C).  SkillPoints (+0x1BC), which the game still
                      fills with "c/o", is hidden in the form.
    leader setup      AoWz.exe TLeaderSetupWin (Customize leaders, the PBEM turn-1 leader window).
                      [win+0x110] "Skill Points: x/max" + "   Attribute Points: a/max" (hero
                      [win+0x2E4]).  Built at 0x00415CB3.
    hero properties   AoWzEd.exe THeroEditForm (map heroes and library heroes).  [form+0x268], the
                      same text and suffix (hero [form+0x384]).  Built at 0x00415E1F.

HOW
    Each site's 9 bytes after its LStrCatN, `mov edx,[ebp-4] / mov eax,[label]`, become
    `call stub` + 4 nops.  The stub (12 B) is
        mov eax, [IAT AoWHSMap] / add eax, C_RD - 0x558FA040 / jmp eax
    i.e. the DLL routine C_RD through the rebase delta.
        AoWz.exe     stub 0x0062D213 (the last 13 free .hcol bytes, 0x0062D213..0x0062D21F),
                     IAT 0x0045DF7C; hooks 0x004467A0 (dialog), 0x00415CB8 (leader setup)
        AoWDevEd.exe stub 0x0042BDAF (12 of the 21 dead, relocation-free bytes 0x0042BDAF..
                     0x0042BDC3 in RemoveMapLevelClick's body; the dead bytes are --undo's),
                     IAT 0x0043289C; hook 0x00415E24
    C_RD (0x558AFE00, PIC, AoWEPACK) tells the three callers apart by the return address on the
    stack (0x004467A5 dialog, 0x00415CBD leader setup, 0x00415E29 editor; neither exe rebases),
    appends the attribute figures with the caller's own string slots [ebp-8]/[ebp-0xC] (cleared
    by each caller's LStrArrayClr), and returns with EDX/EAX loaded as the displaced instructions
    did.  The dialog arm sets both bars through AoWz.exe's TAOWEdit.SetGText thunk 0x0040326C
    (AttrPts only when the instance is at least 0x244 long, i.e. build_herodlg_columns.py's class)
    and returns EAX = SkillPointsLbl, EDX = the experience line or nil, so the game's own
    TAOWLabel.SetGText call at 0x004467A9 writes that line.  IntToStr and LStrCatN are AoWEPACK's
    own imports; THero.GetLevel 0x55787740 is a rel32 call inside AoWEPACK.  Figures:
    build_hero_attrpool.py E_ATTR (0x558AF008) and E_ATTRMAX (0x558AF010).
    Slot 0x558AFDA0..0x558AFFFF: the two experience-line literals at 0x558AFDA0, then C_RD at
    0x558AFE00 (pinned: the exe stubs jump there) and its other literals.  0x558AFDA0..0x558AFDFF
    was the unused top of build_ai_levelup_split.py's slot (its code ends at 0x558AFD90).

    RNG: none.  Display only; nothing is sent or stored.

COUPLINGS (forward hazards)
    * Apply build_hero_attrpool.py first (--apply refuses without it); undo this before it.
    * build_herodlg_columns.py hides SkillPoints and gives the class AttrPts: without this script
      the dialog shows no figures.  This script without that one writes the skill figure into the
      vanilla "Assign Skill Points" bar and leaves SkillPoints unrefreshed.
    * A re-tune of this routine needs --undo then --apply: the slot has no hook in AoWEPACK, so
      --apply over an older routine stops on "slot ... is not zero".
    * The exe halves jump into AoWEPACK: --undo takes the exes back before the DLL half.
    * AoWz.exe's last free .hcol bytes are now this stub's; build_continue_button.py owns
      0x0062D220 upward.
    * AoWDevEd.exe changes reach the live editor only through build_zigeditor.py --apply.

Unproven: the widths (the 135 px AttrPts bar holds "Attribute Points 105/105" in Age8s with its 10 px
border by estimate; leader setup 460 px, the editor's panel 477 px) were judged from the DFMs, not
seen.

Record: Zig notes/07-ui.md §2.8d, "Attribute points readout".

    python build_scripts/build_attrpool_labels.py            dry run + state
    python build_scripts/build_attrpool_labels.py --apply
    python build_scripts/build_attrpool_labels.py --undo
"""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aowepack_patch as P
import exe_patch as X
import zigexe

DLL_SLOT = (0x558AFDA0, 0x558B0000)   # 0x558AFDA0..0x558AFDFF: the literals below the entry
C_PRE, C_RD = 0x558AFDA0, 0x558AFE00  # C_RD is the entry the exe stubs jump to: pinned
E_ATTR, E_ATTRMAX = 0x558AF008, 0x558AF010
I_CATN = 0x558FB650            # AoWEPACK import cell: System.@LStrCatN
I_INT2STR = 0x558FB7F4         # AoWEPACK import cell: SysUtils.IntToStr
MAP_VAR = 0x558FA040
GZ_EDITSETG = 0x0040326C       # AoWz.exe thunk: TAOWEdit.SetGText
F_SKLBL, F_SKBAR, F_ATTRBAR = 0x7C, 0xB0, 0x240   # THeroUpgradeDlg: SkillPointsLbl, Alignment, AttrPts
ATTRBAR_INST = 0x244           # the instance size build_herodlg_columns.py gives the class with AttrPts
F_GETLEVEL = 0x55787740        # AoWE.THero.GetLevel (static; a rel32 call inside AoWEPACK)
V_GETEXP, V_NEXTEXP = 0x15C, 0x164   # THero VMT: GetExperience, GetNextLevelExperience
LEVEL_TOP = 30                 # owner, 2026-12-17: no experience line from level 30

RET_DLG, RET_LDR, RET_EDT = 0x004467A5, 0x00415CBD, 0x00415E29
SITES_Z = [(0x004467A0, 0x1BC), (0x00415CB8, 0x110)]
SITE_ED = (0x00415E24, 0x268)
STUB_Z, IAT_Z = 0x0062D213, 0x0045DF7C
Z_SLOT = (0x0062D213, 0x0062D220)
STUB_ED, IAT_ED = 0x0042BDAF, 0x0043289C
DEAD_ED = bytes.fromhex("8d45fce8f952fdffc3e9c352")   # AoWDevEd.exe 0x0042BDAF, read 2026-12-16

LITS_PRE = [("L_XP1", " experience point to next level"),     # at C_PRE, below the entry
            ("L_XPN", " experience points to next level")]
LITS = [("L_SKILL", "Skill Points "), ("L_ATTR", "Attribute Points "), ("L_SLASH", "/"),
        ("L_ATTRPTS", "   Attribute Points: ")]


def ansi_const(s):
    """Delphi long-string constant: refcount -1, length, chars, NUL; padded to 4."""
    b = struct.pack("<iI", -1, len(s)) + s.encode("latin1") + b"\0"
    return b + b"\0" * (-len(b) % 4)


def dll_cave():
    head = P.asm("push esi; push edi", C_RD)
    anc = C_RD + len(head) + 5
    call = P.asm("call 0x%x" % anc, C_RD + len(head))

    def src(lit):
        return """
            pop edi
            mov ecx, dword ptr [esp + 8]
            cmp ecx, {rdlg}
            je dlg
            cmp ecx, {rldr}
            je ldr
            cmp ecx, {redt}
            je edt
            int3
          dlg:
            mov eax, dword ptr [ebx + 0x1dc]
            call {attr}
            lea edx, [ebp - 8]
            call dword ptr [edi + {i2s}]
            mov eax, dword ptr [ebx + 0x1d8]
            call {attr}
            lea edx, [ebp - 0xc]
            call dword ptr [edi + {i2s}]
            lea eax, [edi + {attrl}]
            push eax
            push dword ptr [ebp - 8]
            lea eax, [edi + {slash}]
            push eax
            push dword ptr [ebp - 0xc]
            lea eax, [ebp - 8]
            mov edx, 4
            call dword ptr [edi + {catn}]
            mov eax, dword ptr [ebx]
            cmp dword ptr [eax - 0x1c], {ainst}
            jb noattr
            mov eax, dword ptr [ebx + {fattr}]
            test eax, eax
            je noattr
            mov edx, dword ptr [ebp - 8]
            mov ecx, {edset}
            call ecx
          noattr:
            lea eax, [edi + {skill}]
            push eax
            push dword ptr [ebp - 4]
            lea eax, [ebp - 8]
            mov edx, 2
            call dword ptr [edi + {catn}]
            mov eax, dword ptr [ebx + {fskbar}]
            mov edx, dword ptr [ebp - 8]
            mov ecx, {edset}
            call ecx
            mov esi, dword ptr [ebx + 0x1d8]
            mov eax, esi
            call {getlvl}
            movsx eax, al
            cmp eax, {ltop}
            jge noxp
            mov eax, esi
            mov edx, dword ptr [eax]
            call dword ptr [edx + {vexp}]
            push eax
            mov eax, esi
            mov edx, dword ptr [eax]
            call dword ptr [edx + {vnext}]
            pop edx
            sub eax, edx
            jle noxp
            push eax
            lea edx, [ebp - 4]
            call dword ptr [edi + {i2s}]
            pop eax
            lea edx, [edi + {xpn}]
            cmp eax, 1
            jne plural
            lea edx, [edi + {xp1}]
          plural:
            push dword ptr [ebp - 4]
            push edx
            lea eax, [ebp - 4]
            mov edx, 2
            call dword ptr [edi + {catn}]
            mov edx, dword ptr [ebp - 4]
            jmp xpdone
          noxp:
            xor edx, edx
          xpdone:
            mov eax, dword ptr [ebx + {fsklbl}]
            jmp out
          ldr:
            mov esi, dword ptr [ebx + 0x2e4]
            call two
            mov eax, dword ptr [ebx + 0x110]
            jmp fin
          edt:
            mov esi, dword ptr [ebx + 0x384]
            call two
            mov eax, dword ptr [ebx + 0x268]
          fin:
            mov edx, dword ptr [ebp - 4]
          out:
            pop edi
            pop esi
            ret
          two:
            mov eax, esi
            call {attr}
            lea edx, [ebp - 8]
            call dword ptr [edi + {i2s}]
            mov eax, esi
            call {amax}
            lea edx, [ebp - 0xc]
            call dword ptr [edi + {i2s}]
            push dword ptr [ebp - 4]
            lea eax, [edi + {apts}]
            push eax
            push dword ptr [ebp - 8]
            lea eax, [edi + {slash}]
            push eax
            push dword ptr [ebp - 0xc]
            lea eax, [ebp - 4]
            mov edx, 5
            call dword ptr [edi + {catn}]
            ret
        """.format(rdlg=hex(RET_DLG), rldr=hex(RET_LDR), redt=hex(RET_EDT), attr=hex(E_ATTR),
                   amax=hex(E_ATTRMAX), i2s=hex(I_INT2STR - anc), catn=hex(I_CATN - anc),
                   edset=hex(GZ_EDITSETG), skill=hex(lit["L_SKILL"] - anc),
                   attrl=hex(lit["L_ATTR"] - anc), slash=hex(lit["L_SLASH"] - anc),
                   xp1=hex(lit["L_XP1"] - anc), xpn=hex(lit["L_XPN"] - anc),
                   apts=hex(lit["L_ATTRPTS"] - anc), ainst=hex(ATTRBAR_INST),
                   fattr=hex(F_ATTRBAR), fskbar=hex(F_SKBAR), fsklbl=hex(F_SKLBL),
                   getlvl=hex(F_GETLEVEL), ltop=LEVEL_TOP, vexp=hex(V_GETEXP),
                   vnext=hex(V_NEXTEXP))

    pre, fixed = b"", {}
    for n, t in LITS_PRE:
        fixed[n] = C_PRE + len(pre) + 8
        pre += ansi_const(t)
    assert C_PRE + len(pre) <= C_RD, "the literals below C_RD overrun it"
    lit = dict(fixed, **{n: C_RD + 0x1000 for n, _t in LITS})   # far placeholder: disp32
    for _ in range(4):
        code = head + call + P.asm(src(lit), anc)
        va = (C_RD + len(code) + 3) & ~3
        new, data = dict(fixed), b""
        for n, t in LITS:
            c = ansi_const(t)
            new[n] = va + len(data) + 8
            data += c
        if new == lit:
            break
        lit = new
    else:
        sys.exit("ABORT: layout did not converge")
    blob = (pre + b"\0" * (C_RD - C_PRE - len(pre)) + code + b"\0" * ((va - C_RD) - len(code))
            + data)
    assert C_PRE + len(blob) <= DLL_SLOT[1], "C_RD and its literals overrun the slot"
    return blob, len(code)


def stub(iat, at):
    return P.asm("mov eax, dword ptr [%#x]; add eax, %d; jmp eax" % (iat, C_RD - MAP_VAR), at)


def call9(site, to):
    return b"\xE8" + struct.pack("<i", to - (site + 5)) + b"\x90" * 4


def van9(label):
    return bytes.fromhex("8b55fc8b83") + struct.pack("<I", label)


def interior_jumps(exe, site):
    """Branches from the surrounding code into the 9 bytes after the site's first byte."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    d = open(os.path.join(X.GAME, exe), "rb").read()
    lo = site - 0x300
    o = X.va2off(d, lo)
    bad = []
    for start in range(lo, lo + 16):           # several alignments: we only want targets
        for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(d[o + start - lo:o + 0x400], start):
            if i.mnemonic.startswith("j") or i.mnemonic == "call":
                try:
                    t = int(i.op_str, 16)
                except ValueError:
                    continue
                if site < t < site + 9 and not (site <= i.address < site + 9):
                    bad.append(i.address)
    return sorted(set(bad))


def main():
    argv = sys.argv[1:]
    blob, ncode = dll_cave()
    sz = stub(IAT_Z, STUB_Z)
    se = stub(IAT_ED, STUB_ED)
    assert len(sz) <= Z_SLOT[1] - Z_SLOT[0] and len(se) == len(DEAD_ED)
    print("build_attrpool_labels: C_RD %08X, %d B code + literals = %d B; stubs %d B" %
          (C_RD, ncode, len(blob), len(sz)))
    for exe, site in (("AoWz.exe", SITES_Z[0][0]), ("AoWz.exe", SITES_Z[1][0]),
                      ("AoWDevEd.exe", SITE_ED[0])):
        bad = interior_jumps(exe, site)
        if bad:
            sys.exit("ABORT: %s: branches into %08X+1..+8 from %s"
                     % (exe, site, ", ".join("%08X" % b for b in bad)))
    if "--apply" in argv:
        import build_hero_attrpool as A
        d = open(P.TARGET, "rb").read()
        for name, va, cblob in A.build()[1]:
            o = P.va2off(d, va)
            if d[o:o + len(cblob)] != cblob:
                sys.exit("ABORT: build_hero_attrpool.py is not installed (%s); apply it first" % name)
    dll = lambda: P.run("build_attrpool_labels [AoWEPACK.dpl]", [], [("c_rd", C_PRE, blob)],
                        DLL_SLOT, [], argv)
    hz = [(s, van9(lab), call9(s, STUB_Z)) for s, lab in SITES_Z]
    gz = lambda: X.run("build_attrpool_labels [AoWz.exe]", hz, [("stub", STUB_Z, sz)], Z_SLOT,
                       argv, targets=[zigexe.GAME_EXE])
    he = [(SITE_ED[0], van9(SITE_ED[1]), call9(SITE_ED[0], STUB_ED)), (STUB_ED, DEAD_ED, se)]
    ge = lambda: X.run("build_attrpool_labels [AoWDevEd.exe]", he, [], (STUB_ED, STUB_ED),
                       argv, targets=[zigexe.SRC_EDITOR])
    if "--undo" in argv:
        gz(); ge(); dll()
    else:
        dll(); gz(); ge()
    if "--apply" in argv or "--undo" in argv:
        print("now run build_zigeditor.py --apply to rebuild %s" % zigexe.LIVE_EDITOR)


if __name__ == "__main__":
    main()
