#!/usr/bin/env python3
r"""
SETTINGS > SPELLS LISTED UNDER THE FOUR CASTER FAMILIES   (AoWDevEd.exe -> AoWzEd.exe)

Owner's request 2026-11-28: in the open Map Set view (Release.hss), split the spell list the way
build_deved_abcolumns.py splits Settings > Abilities, into the four caster families that the
casting-cost discount uses:

    — Enchanter —   — Ritualist —   — Conjurer —   — Evoker —   (— None —)

Each spell's family is its own byte +0x23 (0 None, 1 Evoker, 2 Conjurer, 3 Enchanter,
4 Ritualist; streamed as Spells.pfs tag 0x12 by build_spell_family.py and authored by
build_deved_casterfamily.py's "Caster:" combo), read when the list is filled, so the grouping
follows the data.  A heading appears only over a non-empty group: "— None —" (family 0, or a
value above 4) is empty while every spell has a family (140 of 140 on 2026-11-28).  Spells are
alphabetical within each group, as the vanilla list (Sorted=True) was.

THE LIST -- the real SpellListBox is regrouped, not mirrored, so build_deved_listarrows.py's arrow
keys (keyed on this listbox's handle) and every vanilla handler that reads its ItemIndex keep
working:
    sp_fill    replaces HSSEditActivate's `call ListSpells`: Sorted on, ListSpells (alphabetical),
               copy to a TStringList, Sorted off, refill: a heading (object HDR_OBJ) before each
               non-empty group, then its spells.  TCustomListBox.SetSorted is not imported:
               VCL30 is reached by the rebase delta [IAT GetItemIndex] - link(GetItemIndex) +
               link(SetSorted), as in build_deved_abcolumns.py.
    sp_cat     spell id -> group: TSpellControl.GetSpell, byte [spell+0x23], FAMTBL.
    sp_click   at SpellListBoxClick's entry, so every caller is covered: a heading row moves the
               selection one row down, or one row up when the previous selection was the row below
               it (Up arrow).  Then it CALLS the vanilla body (body: the displaced prologue and a
               jump to 0x0042BF66; the body ends in a plain `ret`) and, afterwards, hook_change.
    hook_change  once build_deved_casterfamily.py has built its combo (G_COMBO, on the first spell
               click, inside the body), swaps the combo's OnChange code (+0x150) for sp_change and
               keeps the old one in G_CFCHANGE.  Its Data (+0x154, the form) is left alone.
    sp_change  runs the old OnChange (which writes [spell+0x23]), then sp_refill: the list is
               refilled and the same spell reselected, so a spell moves to its new heading the
               moment its family changes.  TopIndex is restored before the reselect.

HOOKS
    D1 0x0042A661  HSSEditActivate's `call ListSpells` (E8, operand only) -> sp_fill
    D2 0x0042BF60  SpellListBoxClick entry, 6 B `push ebp / mov ebp,esp / add esp,-20h` ->
                   jmp sp_click + nop
    Audited each run: no .reloc entry in D1, D2 or the cave; no branch into D2's interior;
    the code around D1 is the vanilla ListSpells argument set-up.
    code   0x00510000 .. 0x005107FF  `.mtb`, inside the DEAD TMAINFORM DFM master (file 0x10B600),
           in bitmap data above build_deved_layout.py's window; no `TPF0`, no `\x08MaxValue`
           (the next one is at 0x0051634E).  Original bytes embedded; --undo restores them.
           Needs `.mtb` executable (build_deved_listarrows.py).
    data   .tres page slack 0x00592F20 G_SPPREV, 0x00592F24 G_CFCHANGE (RWX, loader-zeroed, not
           file-backed).
    roll   NONE.

Unproven: the regroup after a Caster change (hook_change -> sp_change -> sp_refill) has never run;
only the grouped fill on opening Release.hss was seen, in a hidden editor copy (2026-11-28).

Couplings: build_deved_casterfamily.py's G_COMBO (0x004E0700) and the TComboBox OnChange field
(+0x150) are read, never written by this script's bytes; without that script (G_COMBO stays 0) the
list is grouped at fill time only.  build_deved_listarrows.py must stay applied (`.mtb` execute
bit).  The heading rows carry object HDR_OBJ (0x7FFFFFFF): code that walks SpellListBox.Items
must skip them.  Anything that re-derives from the `.mtb` TMAINFORM copy (build_deved_terrainpal.py
after a `.ctp` deletion) must undo this first.

    python build_scripts/build_deved_spellgroups.py            dry run + state
    python build_scripts/build_deved_spellgroups.py --apply    then: build_zigeditor.py --apply
    python build_scripts/build_deved_spellgroups.py --undo     then: build_zigeditor.py --apply
    python build_scripts/build_deved_spellgroups.py --dis
"""
import argparse, base64, hashlib, os, struct, subprocess, sys, zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import zigexe                       # noqa: E402
from aowepack_patch import write_atomic    # noqa: E402

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
TARGET = os.path.join(GAME, zigexe.SRC_EDITOR)
LIVE = os.path.join(GAME, zigexe.LIVE_EDITOR)
BASE = 0x00400000

CAVE, CAVE_END, CAVE_FILE = 0x00510000, 0x00510800, 0x0010B600
WIN_SHA = "99d072b1d030ad5d"
WIN_ORIG_B64 = (
    "eNqtVUmP3EQU/o8cEHcOcEWIEIWgIEBwAyWEhMnM9Ex3u71XuVzlqvK+u213u6enZyMECQlEtpmE8BN4IyQOCKEk4JPd6lJ979te"
    "lr3y8/tvL1JPOpqujsbMwm2YFjyc3t0xxzP45LZTyaiWEVZ0R9ETTwTECzAteMQ0uw7TNi+HdrF97272fzzPL55VQTzkNXcINe2I"
    "eNIiEWZkX/U0O5NhFSSh62Ui1PemkScKP8k8nxtOiGiIWUT5YbeEcZo4v3375n8E8+ziAm6U2IWL1m3LbRIgWsiwT3JpYmt3mjJ5"
    "vFg5mpGLUDq0T0sghGmWqxhATkplE6aBw/DMQFNtsjP65tbXrw3m0aNHeQwXh57tcEQeHB0jVeOWU8oI5Ghk1EdZ5ScgEFYNbiKg"
    "EVC1UVZ4finCyOUPDk/goO9QfTSxJzPhMOHSm7e+eg0w50+fUgvlQSSIW0Xppl+2eWWNZ6mQINnBvPvh6JQj53RYA12uZul747N+"
    "lXJf2EQiF+QrRUQ0E/gp/ZgYyNVt32F5GHPCvvjy01cC8/TJE2uieSbGMy3mfldUIWFUs0LHE4g0UXp/fXy23lRJ3mala9j2WPEd"
    "13cZ8ONZyMcuUjRA5WPaZVURJMBw4PEiiHzKavCXQz7/7MZLgnnx/DnaV5CiS0yHcg5e3SxWwkQJk4uiWjbtqp6frDahy4oghMGt"
    "iQIpQ6qRiOBkcVBHaRZE9kwnuslMO3A5WHpVzqlhH3WrvqjW7bIQIdPtT25ce5lo51yiyUxiknp+zKTAxEPYms6qKI6YmOfVPCuH"
    "pqvj1DFsYth3bt7e3x4Ze1Nm44jJPEyIbgEz7syMqajBY2FqjKcAaVHW634JAxoTZd3MY5df/fD9f0vT+UXgUJjLUTXl7q4wcS1j"
    "5d4u1s1NN5wtVg/Wx+CB1A9W807AjbopXE8dTXa+/Q6wdUXNsRswQWZ6GxfWFBR3YKhKxNrOXu5HkSdXbT9PC1AQfH62Ogwo++ja"
    "B//smcdPhOUA+ZnwOZDDRBfn6taIqpa0cBcXkBpuYfD2su6Ey2xNl4SCIsZoP6Z8qFtQrQjiZV6BRl1SADOJJw/mPbiaGqiUcR0k"
    "QPthPxwP67ao6zir4su2vH7tyt/AXJyfU8OSiADtkeuB4nAQjocWjYnHdVsfTTMqPRvXadHkJdJNijCa6VhRoYczLyj8cJ6UmR8e"
    "HRxe+iQtMx6AfEBFwn1gqUsrGLPLyjJMq7Toq6ZJ81QGVZKA+tc/vvoXmMe/PoSqT5iA3iuD+HIQPylFnBEPVgPV7cnWLtNMT0fg"
    "SeG4ZZRhzYQUAyFQPoDfQ6Qvavhl06+OuwEKylXMNkpXdRsyjnU75hJesjDOA8g7BTBHq/XxcHD/YAP3AnjI75Ur7wGYhz//gsYz"
    "qhpD0WBFc1Qj80QX5XOR6Nv7nmpBrRHNAmNAgZj700u7muig6f/snJQHZZjAyvAJG6q2S8tF3vRJSWbGuu6W8w7rViJ8pBkB4ww5"
    "0qXwzyYrfjw5++n0+027BCOVfggbECrr3Xfe7tpmtr3HDAT1Aotp/869RVa1QQaR92ZGE8R4okEiQD57oiZUmFOIHjRkNt3eq5OU"
    "Arb5Ylm1VZydDoersg0wg30BEwlEsWaASWxFI4bZZtV4a8dSVCgKaZOzYV1dOlyAyZsoAV2KMH7rzTeAImybvkW4iY2tPXv0B47C"
    "xUg=")
G_SPPREV, G_CFCHANGE = 0x00592F20, 0x00592F24

# ---- groups ------------------------------------------------------------------------------------
# Family byte [spell+0x23]: 0 None, 1 Evoker, 2 Conjurer, 3 Enchanter, 4 Ritualist
# (build_spell_family.py).  Shown in the owner's order; NONE takes family 0 and any value above 4.
GROUPS = ["Enchanter", "Ritualist", "Conjurer", "Evoker", "None"]
FAMILY_GROUP = {0: 4, 1: 3, 2: 2, 3: 0, 4: 1}
NONE = GROUPS.index("None")
SPELL_FAMILY = 0x23
# A heading row's item data.  Never -1: TListBoxStrings.GetObject raises "List index out of
# bounds" when the item data equals LB_ERR (build_deved_abcolumns.py, 2026-10-20).
HDR_OBJ = 0x7FFFFFFF

# ---- editor addresses (thunks verified against the import table on every run) -----------------
TH = {"GetItemIndex": (0x00401AC0, "StdCtrls.TCustomListBox.GetItemIndex"),
      "SetItemIndex": (0x00401AC8, "StdCtrls.TCustomListBox.SetItemIndex"),
      "GetSpell": (0x00401D28, "AoWE.TSpellControl.GetSpell"),
      "ListSpells": (0x00401D30, "AoWE.TSpellControl.ListSpells"),
      "ObjCreate": (0x00401038, "System.TObject.Create"),
      "ObjFree": (0x00401040, "System.TObject.Free"),
      "LStrClr": (0x004010B0, "System.@LStrClr")}
IAT = {"BeginUpdate": (0x004324F4, "Classes.TStrings.BeginUpdate"),
       "EndUpdate": (0x004324F0, "Classes.TStrings.EndUpdate"),
       "IndexOfObject": (0x004324EC, "Classes.TStrings.IndexOfObject"),
       "SetTopIndex": (0x004325BC, "StdCtrls.TCustomListBox.SetTopIndex"),
       "GetTopIndex": (0x004325C0, "StdCtrls.TCustomListBox.GetTopIndex"),
       "GetItemIndexVCL": (0x004325C8, "StdCtrls.TCustomListBox.GetItemIndex"),
       "TStringList": (0x00432518, "Classes..TStringList")}
VCL_LINK = {"StdCtrls.TCustomListBox.GetItemIndex": 0x413522F0,
            "StdCtrls.TCustomListBox.SetSorted": 0x4135252C}
D_SETSORTED = VCL_LINK["StdCtrls.TCustomListBox.SetSorted"] - VCL_LINK["StdCtrls.TCustomListBox.GetItemIndex"]
HSSET_CELL = 0x00432898             # [[cell]] = the open mapset; +0x84 = TSpellControl
MAP_SPELLS = 0x84
FILTER_CELL = 0x004328F4            # [[cell]] word = ListSpells' sphere filter (vanilla's argument)
SPELL_LIST = 0x4DC                  # TMainForm.SpellListBox (published field table)
O_ITEMS = 0x118                     # TListBox.Items
O_CB_ONCHANGE = 0x150               # TComboBox.OnChange Code (+0x154 Data)
G_COMBO = 0x004E0700                # build_deved_casterfamily.py's combo, 0 until built

D1, D1_ORIG = 0x0042A661, bytes.fromhex("e8ca76fdff")       # call ListSpells
D1_SETUP = (0x0042A63F, bytes.fromhex("8b0df4284300668b098b83dc0400008b9018010000"
                                      "a1982843008b008b8084000000"))
D2, D2_ORIG = 0x0042BF60, bytes.fromhex("558bec83c4e0")      # push ebp/mov ebp,esp/add esp,-20h
D2_BODY = 0x0042BF66
HOOKS = {"D1": (D1, D1_ORIG), "D2": (D2, D2_ORIG)}
INTERIOR = ("D2",)


def asm(src, va):
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    enc, _ = Ks(KS_ARCH_X86, KS_MODE_32).asm(src, va)
    return bytes(enc)


def lstr(s):
    raw = s.encode("cp1252")
    blob = b"\xff\xff\xff\xff" + struct.pack("<I", len(raw)) + raw + b"\0"
    return blob + b"\0" * (-len(blob) % 4)


class Layout:
    def __init__(self):
        self.va, self.parts, self.sym = CAVE, [], {}

    def add(self, name, blob, align=16):
        self.sym[name] = self.va
        self.parts.append((name, self.va, blob))
        self.va = (self.va + len(blob) + align - 1) & ~(align - 1)

    def blob(self):
        out = bytearray()
        for _n, va, b in self.parts:
            out += b"\xcc" * (va - CAVE - len(out)) + b
        assert CAVE + len(out) <= CAVE_END, "cave overflows its window"
        return bytes(out)


def build():
    L = Layout()
    t = {k: v[0] for k, v in TH.items()}
    i = {k: v[0] for k, v in IAT.items()}
    famtbl = bytes(FAMILY_GROUP[f] for f in range(5))
    L.add("famtbl", famtbl.ljust(8, b"\0"), 4)
    hdr = []
    for g in GROUPS:
        L.add("lit:" + g, lstr("— %s —" % g), 4)
        hdr.append(L.sym["lit:" + g] + 8)
    L.add("hdrs", b"".join(struct.pack("<I", v) for v in hdr))
    FAMTBL, HDRS = L.sym["famtbl"], L.sym["hdrs"]

    # ---- sp_cat: EAX = spell id -> EAX = group ------------------------------------------------
    L.add("sp_cat", asm(f"""
        mov  edx, eax
        mov  eax, dword ptr [{HSSET_CELL:#x}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + {MAP_SPELLS:#x}]
        call {t['GetSpell']:#x}
        test eax, eax
        je   none
        movzx eax, byte ptr [eax + {SPELL_FAMILY:#x}]
        cmp  eax, 4
        ja   none
        movzx eax, byte ptr [{FAMTBL:#x} + eax]
        ret
    none:
        mov  eax, {NONE}
        ret
    """, L.va))
    sp_cat = L.sym["sp_cat"]

    # ---- sp_fill: ListSpells' own arguments (EAX control, EDX Items, CX filter); EBX = form ----
    L.add("sp_fill", asm(f"""
        push esi
        push edi
        push ebp
        sub  esp, 0x10
        mov  dword ptr [esp], 0
        mov  esi, dword ptr [ebx + {SPELL_LIST:#x}]
        push eax
        push edx
        push ecx
        mov  eax, esi
        mov  dl, 1
        mov  ecx, dword ptr [{i['GetItemIndexVCL']:#x}]
        add  ecx, {D_SETSORTED}
        call ecx
        pop  ecx
        pop  edx
        pop  eax
        call {t['ListSpells']:#x}
        mov  dl, 1
        mov  eax, dword ptr [{i['TStringList']:#x}]
        call {t['ObjCreate']:#x}
        mov  edi, eax
        mov  edx, dword ptr [esi + {O_ITEMS:#x}]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 8]
        mov  eax, esi
        xor  edx, edx
        mov  ecx, dword ptr [{i['GetItemIndexVCL']:#x}]
        add  ecx, {D_SETSORTED}
        call ecx
        mov  eax, dword ptr [esi + {O_ITEMS:#x}]
        call dword ptr [{i['BeginUpdate']:#x}]
        mov  eax, dword ptr [esi + {O_ITEMS:#x}]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x40]
        xor  ebp, ebp
    grp:
        cmp  ebp, {len(GROUPS)}
        jae  grps_done
        mov  dword ptr [esp + 4], 0
        mov  dword ptr [esp + 8], 0
    item:
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x14]
        cmp  dword ptr [esp + 8], eax
        jge  next_grp
        mov  edx, dword ptr [esp + 8]
        mov  eax, edi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x18]
        mov  dword ptr [esp + 12], eax
        call {sp_cat:#x}
        cmp  eax, ebp
        jne  next_item
        cmp  dword ptr [esp + 4], 0
        jne  have_hdr
        mov  dword ptr [esp + 4], 1
        mov  edx, dword ptr [{HDRS:#x} + ebp*4]
        mov  ecx, {HDR_OBJ:#x}
        mov  eax, dword ptr [esi + {O_ITEMS:#x}]
        push ebx
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x38]
        pop  ebx
    have_hdr:
        mov  ecx, esp
        mov  edx, dword ptr [esp + 8]
        mov  eax, edi
        push ebx
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0xc]
        pop  ebx
        mov  edx, dword ptr [esp]
        mov  ecx, dword ptr [esp + 12]
        mov  eax, dword ptr [esi + {O_ITEMS:#x}]
        push ebx
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x38]
        pop  ebx
    next_item:
        inc  dword ptr [esp + 8]
        jmp  item
    next_grp:
        inc  ebp
        jmp  grp
    grps_done:
        mov  eax, dword ptr [esi + {O_ITEMS:#x}]
        call dword ptr [{i['EndUpdate']:#x}]
        mov  eax, edi
        call {t['ObjFree']:#x}
        mov  eax, esp
        call {t['LStrClr']:#x}
        mov  dword ptr [{G_SPPREV:#x}], 0
        add  esp, 0x10
        pop  ebp
        pop  edi
        pop  esi
        ret
    """, L.va))
    sp_fill = L.sym["sp_fill"]

    # ---- sp_refill: EAX = form.  Regroup, keep the selected spell and the scroll position ------
    L.add("sp_refill", asm(f"""
        push ebx
        push esi
        push edi
        push ebp
        mov  ebx, eax
        mov  eax, dword ptr [{HSSET_CELL:#x}]
        cmp  dword ptr [eax], 0
        je   out
        mov  esi, dword ptr [ebx + {SPELL_LIST:#x}]
        mov  eax, esi
        call {t['GetItemIndex']:#x}
        test eax, eax
        jl   out
        mov  edx, eax
        mov  eax, dword ptr [esi + {O_ITEMS:#x}]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x18]
        cmp  eax, {HDR_OBJ:#x}
        je   out
        mov  edi, eax
        mov  eax, esi
        call dword ptr [{i['GetTopIndex']:#x}]
        mov  ebp, eax
        mov  ecx, dword ptr [{FILTER_CELL:#x}]
        mov  cx, word ptr [ecx]
        mov  edx, dword ptr [esi + {O_ITEMS:#x}]
        mov  eax, dword ptr [{HSSET_CELL:#x}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + {MAP_SPELLS:#x}]
        call {sp_fill:#x}
        mov  edx, ebp
        mov  eax, esi
        call dword ptr [{i['SetTopIndex']:#x}]
        mov  edx, edi
        mov  eax, dword ptr [esi + {O_ITEMS:#x}]
        call dword ptr [{i['IndexOfObject']:#x}]
        test eax, eax
        jl   out
        mov  dword ptr [{G_SPPREV:#x}], eax
        mov  edx, eax
        mov  eax, esi
        call {t['SetItemIndex']:#x}
    out:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, L.va))
    sp_refill = L.sym["sp_refill"]

    # ---- sp_change: the combo's OnChange.  EAX = Data (the form), EDX = Sender -----------------
    L.add("sp_change", asm(f"""
        push ebx
        mov  ebx, eax
        call dword ptr [{G_CFCHANGE:#x}]
        mov  eax, ebx
        pop  ebx
        jmp  {sp_refill:#x}
    """, L.va))
    sp_change = L.sym["sp_change"]

    # ---- hook_change: put sp_change in front of the Caster combo's OnChange, once -------------
    L.add("hook_change", asm(f"""
        mov  ecx, dword ptr [{G_COMBO:#x}]
        test ecx, ecx
        je   out
        mov  edx, dword ptr [ecx + {O_CB_ONCHANGE:#x}]
        cmp  edx, {sp_change:#x}
        je   out
        test edx, edx
        je   out
        mov  dword ptr [{G_CFCHANGE:#x}], edx
        mov  dword ptr [ecx + {O_CB_ONCHANGE:#x}], {sp_change:#x}
    out:
        ret
    """, L.va))
    hook_change = L.sym["hook_change"]

    # ---- body: the displaced prologue, then the vanilla SpellListBoxClick ---------------------
    L.add("body", asm(f"""
        push ebp
        mov  ebp, esp
        add  esp, -0x20
        jmp  {D2_BODY:#x}
    """, L.va))
    body = L.sym["body"]

    # ---- sp_click: SpellListBoxClick's entry.  EAX = form, EDX = Sender ------------------------
    L.add("sp_click", asm(f"""
        push eax
        push edx
        push ebx
        push esi
        mov  esi, dword ptr [eax + {SPELL_LIST:#x}]
        mov  eax, esi
        call {t['GetItemIndex']:#x}
        test eax, eax
        jl   done
        mov  ebx, eax
        mov  edx, eax
        mov  eax, dword ptr [esi + {O_ITEMS:#x}]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x18]
        cmp  eax, {HDR_OBJ:#x}
        jne  remember
        lea  eax, [ebx + 1]
        cmp  eax, dword ptr [{G_SPPREV:#x}]
        jne  go
        lea  eax, [ebx - 1]
        test eax, eax
        jge  go
        lea  eax, [ebx + 1]
    go:
        mov  ebx, eax
        mov  edx, eax
        mov  eax, esi
        call {t['SetItemIndex']:#x}
    remember:
        mov  dword ptr [{G_SPPREV:#x}], ebx
    done:
        pop  esi
        pop  ebx
        pop  edx
        pop  eax
        push eax
        call {body:#x}
        pop  eax
        jmp  {hook_change:#x}
    """, L.va))
    return L


def hook_bytes(L):
    s = L.sym
    rel = lambda va, op, dst, n: bytes([op]) + struct.pack("<i", dst - (va + 5)) + b"\x90" * (n - 5)
    return {"D1": rel(D1, 0xE8, s["sp_fill"], 5),
            "D2": rel(D2, 0xE9, s["sp_click"], 6)}


class PE:
    def __init__(self, path):
        self.d = bytearray(open(path, "rb").read())
        e = struct.unpack_from("<I", self.d, 0x3C)[0]
        n = struct.unpack_from("<H", self.d, e + 6)[0]
        opt = struct.unpack_from("<H", self.d, e + 20)[0]
        self.e = e
        self.secs = [(bytes(self.d[e + 24 + opt + 40 * i:e + 32 + opt + 40 * i]).rstrip(b"\0"),)
                     + struct.unpack_from("<IIII", self.d, e + 24 + opt + 40 * i + 8)
                     + struct.unpack_from("<I", self.d, e + 24 + opt + 40 * i + 36)
                     for i in range(n)]

    def sec(self, va):
        for s in self.secs:
            if s[2] <= va - BASE < s[2] + max(s[1], s[3]):
                return s
        sys.exit("ABORT: VA %08X is in no section" % va)

    def off(self, va):
        _nm, _vs, vaddr, rs, raw, _ch = self.sec(va)
        assert va - BASE - vaddr < rs, "VA %08X has no file bytes" % va
        return raw + va - BASE - vaddr

    def read(self, va, n):
        o = self.off(va)
        return bytes(self.d[o:o + n])

    def relocs_in(self, lo, hi):
        rva, size = struct.unpack_from("<II", self.d, self.e + 24 + 136)
        out = []
        o = self.off(BASE + rva) if size else 0
        end = o + size
        while o < end:
            page, blk = struct.unpack_from("<II", self.d, o)
            if blk < 8:
                break
            for k in range((blk - 8) // 2):
                ent = struct.unpack_from("<H", self.d, o + 8 + 2 * k)[0]
                va = BASE + page + (ent & 0xFFF)
                if ent >> 12 and va < hi and va + 4 > lo:
                    out.append(va)
            o += blk
        return out

    def code(self):
        for nm, vs, vaddr, rs, raw, _ch in self.secs:
            if nm == b"CODE":
                return BASE + vaddr, bytes(self.d[raw:raw + min(vs, rs)])


def interior_jumps(pe, windows):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    base, code = pe.code()
    hits = []
    for k in range(len(code) - 5):
        if code[k] in (0xE8, 0xE9):
            tgt = base + k + 5 + struct.unpack_from("<i", code, k + 1)[0]
            hits += [base + k for lo, hi in windows if lo < tgt < hi]
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for lo, hi in windows:
        for ins in md.disasm(code[lo - 0x200 - base:hi + 0x200 - base], lo - 0x200):
            if lo <= ins.address < hi or not (ins.mnemonic.startswith("j") or ins.mnemonic == "call"):
                continue
            try:
                tgt = int(ins.op_str, 16)
            except ValueError:
                continue
            if lo < tgt < hi and ins.size < 5:
                hits.append(ins.address)
    return sorted(set(hits))


def check_imports():
    """Every thunk and IAT slot used is the import this script believes it is."""
    from aowsyms import get_symbols
    pe, _b, _e, iat = get_symbols(zigexe.SRC_EDITOR)
    bad = []
    p = PE(TARGET)
    for name, (va, want) in TH.items():
        b = p.read(va, 6)
        slot = struct.unpack_from("<I", b, 2)[0] if b[:2] == b"\xff\x25" else None
        if slot is None or not str(iat.get(slot, "")).endswith(want):
            bad.append("%s thunk %08X" % (name, va))
    for name, (va, want) in IAT.items():
        if not str(iat.get(va, "")).endswith(want):
            bad.append("%s IAT %08X -> %s" % (name, va, iat.get(va)))
    _p, _b, vexp, _i = get_symbols("VCL30.dpl")
    for nm, va in VCL_LINK.items():
        if vexp.get(va) != nm:
            bad.append("VCL30 %s not at %08X" % (nm, va))
    return bad


def check_casterfamily():
    """build_deved_casterfamily.py's combo global and the TComboBox OnChange field it sets."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_cf", os.path.join(HERE, "build_deved_casterfamily.py"))
    cf = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(cf)
    except SystemExit:
        return ["build_deved_casterfamily.py did not load"]
    bad = []
    if getattr(cf, "G_COMBO", None) != G_COMBO:
        bad.append("casterfamily G_COMBO is %r, not %08X" % (getattr(cf, "G_COMBO", None), G_COMBO))
    if getattr(cf, "F_SPELLLIST", SPELL_LIST) != SPELL_LIST:
        bad.append("casterfamily F_SPELLLIST differs")
    for nm in ("F_CB_ONCHANGE", "CB_ONCHANGE", "O_CB_ONCHANGE"):
        if hasattr(cf, nm) and getattr(cf, nm) != O_CB_ONCHANGE:
            bad.append("casterfamily %s is %#x, not %#x" % (nm, getattr(cf, nm), O_CB_ONCHANGE))
    return bad


def kill_aow():
    if os.environ.get("AOW_GAME_DIR"):
        return
    if os.name != "nt":             # Linux: by pid, leaving test copies under /tmp alone
        import aowepack_patch
        aowepack_patch.kill_aow()
        return
    for n in zigexe.LOCKING_PROCESSES:
        subprocess.run(["taskkill", "/F", "/IM", n + ".exe"], capture_output=True)


def state(pe, L, new):
    blob = L.blob()
    win = pe.read(CAVE, CAVE_END - CAVE)
    orig = zlib.decompress(base64.b64decode(WIN_ORIG_B64))
    assert hashlib.sha256(orig).hexdigest()[:16] == WIN_SHA, "embedded window is corrupt"
    cave = ("original" if win == orig else
            "ours" if win[:len(blob)] == blob and win[len(blob):] == orig[len(blob):] else "FOREIGN")
    hooks = {}
    for k, (va, o) in HOOKS.items():
        cur = pe.read(va, len(o))
        hooks[k] = "vanilla" if cur == o else "installed" if cur == new[k] else "FOREIGN " + cur.hex(" ")
    return cave, hooks, orig


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--dis", action="store_true")
    a = ap.parse_args()

    L = build()
    new = hook_bytes(L)
    pe = PE(TARGET)
    cave, hooks, orig = state(pe, L, new)
    print("build_deved_spellgroups -- %s" % TARGET)
    print("  code window %08X-%08X: %s (%d B of %d used)" % (CAVE, CAVE_END, cave, len(L.blob()),
                                                          CAVE_END - CAVE))
    for k, st in hooks.items():
        print("  %-3s %08X  %s" % (k, HOOKS[k][0], st))
    windows = {k: (va, va + len(o)) for k, (va, o) in HOOKS.items()}
    rl = [v for k in HOOKS for v in pe.relocs_in(*windows[k])] + pe.relocs_in(CAVE, CAVE_END)
    inner = interior_jumps(pe, [windows[k] for k in INTERIOR])
    bad = check_imports() + check_casterfamily()
    setup_ok = pe.read(D1_SETUP[0], len(D1_SETUP[1])) == D1_SETUP[1]
    mtb = pe.sec(CAVE)
    print("  .reloc under D1/D2/cave: %s" % (", ".join("%08X" % v for v in rl) or "none"))
    print("  jumps into a hook's interior: %s" % (", ".join("%08X" % v for v in inner) or "none"))
    print("  imports, casterfamily: %s" % ("; ".join(bad) or "all as expected"))
    print("  ListSpells argument set-up before D1: %s" % ("vanilla" if setup_ok else "CHANGED"))
    print("  %s execute: %s" % (mtb[0].decode(), bool(mtb[5] & 0x20000000)))
    print("  groups: %s" % ", ".join(GROUPS))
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
            if name.startswith(("lit", "hdrs", "famtbl")):
                continue
            print("\n  ---- %s @%08X (%d B)" % (name, va, len(b)))
            for ins in md.disasm(b, va):
                print("    %08X  %-24s %s %s" % (ins.address, ins.bytes.hex(" "), ins.mnemonic,
                                                 ins.op_str))
    st = "VANILLA" if cave == "original" and all(s == "vanilla" for s in hooks.values()) else \
        "INSTALLED" if cave == "ours" and all(s == "installed" for s in hooks.values()) else "MIXED"
    print("state: %s" % st)
    if cave == "FOREIGN" or any(s.startswith("FOREIGN") for s in hooks.values()):
        sys.exit("ABORT: foreign bytes at the cave or a hook site")
    if rl or inner or bad or not setup_ok:
        sys.exit("ABORT: a .reloc entry, an interior jump, an import or the D1 set-up does not match")
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    if a.apply and not mtb[5] & 0x20000000:
        sys.exit("ABORT: .mtb is not executable -- build_deved_listarrows.py is not applied")
    if a.apply and st == "INSTALLED":
        print("\nalready installed -- nothing to do")
        return
    if a.undo and st == "VANILLA":
        print("\nalready vanilla -- nothing to do")
        return
    kill_aow()
    win = L.blob() + orig[len(L.blob()):] if a.apply else orig
    pe.d[CAVE_FILE:CAVE_FILE + len(win)] = win
    for k, (va, o) in HOOKS.items():
        h = new[k] if a.apply else o
        po = pe.off(va)
        pe.d[po:po + len(h)] = h
    write_atomic(TARGET, pe.d)
    c2, h2, _ = state(PE(TARGET), L, new)
    want = "installed" if a.apply else "vanilla"
    assert c2 == ("ours" if a.apply else "original") and all(s == want for s in h2.values()), \
        "write did not stick"
    print("\n%s" % ("APPLIED" if a.apply else "UNDONE -- hooks vanilla, window restored"))
    print("    !! NOW RUN:  python build_zigeditor.py --apply   (rebuilds %s)" % zigexe.LIVE_EDITOR)


if __name__ == "__main__":
    main()
