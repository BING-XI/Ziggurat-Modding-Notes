#!/usr/bin/env python
r"""
build_lost_display.py -- the game survives losing the screen (monitor sleep, minimise, Alt+Tab,
screen lock).  Gfxepack.dpl + Dcpack.dpl, vanilla code in both.

PLAYER REPORT (2026-10-31, relayed): after the monitor went to sleep the game could not be
un-minimised; a box "Exception occured during ExecuteBltSurface event" on a black screen.  Later:
"it does it when i minimise too now".

CAUSE (read from the code; not reproduced -- this machine has no 16-bit fullscreen mode)
  1. The box is TCustomDisplay.ExecuteBltSurfaceEvent (Dcpack 0x55105340): the step that copies a
     finished frame from the back surface to the screen.  Callers: UpdateFrame (every frame) and
     WM_PAINT of the window or the fullscreen control.  The main display's DFM sets
     BackSurfaceControlMode = bmBltSurface, no OnBltSurface handler, so the step is just
     DC.BltSurface.  Its except arm shows the box and then RE-RAISES (@RaiseAgain 0x55105419).
     UpdateFrameMode is umSynchrone: the frame loop is TCustomDisplay.StartUpdateFrameLoop
     (`UpdateFrame; Application.ProcessMessages` while [display+0x184] bit 0).  The re-raised
     exception unwinds out of that loop past its epilogue, the loop bit stays set, and
     StartUpdateFrameLoop refuses to start again -- no frame is ever drawn after the box.
  2. Window mode presents with TWindowsDC.BltSurface -> TDIB16Surface.BltDC (StretchDIBits): it
     cannot raise.  So the player plays fullscreen: TDDrawFullScr16DC, DC.BltSurface =
     TDDrawDC.BltSurface -> TSurface.BltStretch -> TDDrawSurface.Blt (Gfxepack 0x550099F0), whose
     only raises are 'SURFACE IS LOCKED' / 'DESTSURFACE IS LOCKED' -- the wrapper's lock flag
     ([surface+0x1D] bit 1, counts [+0x20] Lock and [+0x24] LockEx).  Lost surfaces themselves
     come back as HRESULTs and are restored by the surface's OnLost event (TDDrawDC.SurfaceLost
     -> VerifyLostSurfaces).
  3. The flag sticks in TDDrawSurface.Unlock (0x55009F70) and UnlockEx (0x5500A128): when
     IDirectDrawSurface::Unlock fails they return early and keep the count and the flag.  It fails
     when the surface was lost while locked, and a monitor power-off, display mode change,
     Alt+Tab or screen lock takes the surfaces away from another process, at any point of a
     frame -- the frame spends most of its time drawing into the locked back surface.  From then
     on Lock hands back the stale cached pointer without locking, every Blt of that surface raises,
     and the first present raises -> (1).
  4. v2 (2026-11-04).  Player report (relayed; their build unknown): "Error - TaskWindow / Blt
     Error", Exception in module GFXEPACK.dpl at 00009A4D, DESTSURFACE IS LOCKED, "it never used to
     crash this much from me minimizeing to do other things while ai takes turn".  0x55009A4D is
     the return of TDDrawSurface.Blt's DESTSURFACE raise: the bottom task bar (TaskWindow, a
     buffered top-level window) blitting its buffer onto the back surface, which carries the lock
     flag -- fullscreen, since only TDDrawFullScr16DC has DirectDraw surfaces.  On a build before
     v1, (3) explains it.  On v1 the flag can only come from a lock that was never released.  The
     back surface is locked with no try/finally around the drawing in three places (Lock ..
     Unlock calls): TAOWWinManager.DrawSurface (aowInt 0x59806A31 .. 0x59806AB0, 0x59806AC0 ..
     0x59806C13, 0x59806D47 .. 0x59806E48), the unbuffered windows' TAOWBaseWindow.DrawSurface
     (0x598077DC .. 0x59807E19; only the window's own "Draw Error" try sits inside), and
     TMainForm.DisplayUpdateFrame's cursor draw (AoWz.exe 0x453069 .. 0x453091).  An exception in
     any of them unwinds past the Unlock.  Since v1 the present step no longer stops the frame
     loop, so frames carry on and every redraw of a buffered window raises against the leaked
     lock, one box per redraw.  Ruled out (from the code): a second thread (AoWz.exe starts
     threads only to send e-mail), a nested frame (UpdateFrame is called only by
     StartUpdateFrameLoop, which refuses to nest), and a redraw from the surface-lost path
     (TMainForm.DisplaySurfaceDataLost 0x453900 only clears the window manager's redraw byte).
     A lock on the display's own surfaces cannot legitimately outlive a frame: each frame ends by
     presenting the back surface, and Blt refuses a locked one.  So the frame start heals it,
     whichever of the two set it.

THE PATCH (no .reloc under any site; the packages in place, the exe through one cave)
  Gfxepack.dpl  0x55009FAD  74 1D -> 90 90   TDDrawSurface.Unlock: a failed DirectDraw Unlock still
                                             decrements [+0x20] and clears the flag when [+0x24] is
                                             0; the failure HRESULT is still returned.
  Gfxepack.dpl  0x5500A147  74 1B -> 90 90   TDDrawSurface.UnlockEx: the same for [+0x24].
      A lost surface holds no lock in DirectDraw; the wrapper now agrees.  Unlock never fails in
      normal play, and window mode (TDIB*Surface) never reaches either routine.
  Dcpack.dpl    0x55105414  call ShowMessage; call @RaiseAgain -> jmp 0x5510541E (@DoneExcept)
      The except arm swallows: no box, no re-raise; the frame is skipped and the loop carries on.
      The next present goes through Blt's own lost-surface path, and the vanilla deactivate /
      reactivate (TDDrawFullScrDC.MainWindowHook: WM_ACTIVATEAPP / WM_DISPLAYCHANGE -> Hide;
      0x69FF -> Show: SetCooperativeLevel, SetDisplayMode, VerifyLostSurfaces) brings the screen
      back.  No caller reads the step's result (UpdateFrame, both WM_PAINT handlers).  Silent
      because the step only presents a finished frame -- it holds no game logic -- and its
      failures are display states the next frame retries; game faults in the draw itself still
      reach their own boxes, with module and offset (build_error_detail.py).
  AoWz.exe      0x00452E59  33 DB 89 5D A0 (xor ebx,ebx; mov [ebp-0x60],ebx) -> jmp cave_heal
      TMainForm.DisplayUpdateFrame, the main display's OnUpdateFrame, right after its prologue
      (ECX = the DC).  cave_heal (.hcol 0x0062BE00, absolute addresses): only when the DC's VMT is
      TDDrawFullScr16DC (the exe's import cell 0x0045E990), for each of its surfaces [dc+0x4C]
      primary, [+0x50] and [+0x54] back (TDDrawDC.GetSurface 0x55106D28) still marked locked
      (count [+0x20] or [+0x24] non-zero, or flag [+0x1D] bit 1): IDirectDrawSurface::Unlock(NULL)
      ([+0x18], vtable +0x80, result ignored) when a count is non-zero, both counts := 0, the flag
      cleared; then the window manager's redraw byte [[[0x0045A420]]+0x44]+0x2D := 0, as
      DisplaySurfaceDataLost does, so the next draw repaints the whole screen instead of the dirty
      rects of an interrupted frame.  Replays the 5 bytes, resumes 0x00452E5E.  Window mode
      (TWindows16DC) and the editors (no AoWz.exe) never enter it.

Slot: AoWz.exe .hcol 0x0062BE00-0x0062BE7F, exclusive (cave_heal is exactly 128 B).
Couplings: none.  Gfxepack.dpl had no patch before this; Dcpack.dpl's other sites belong to
build_window_zoom.py (0x55103C81, 0x55104107, 0x551050A9, 0x551051DC, 0x55105DBC, CODE tail) --
disjoint, either can be undone first.  Both modules load in the editors too (window mode, unaffected).
No other script touches DisplayUpdateFrame's code.
Rolls: none.  Local display state only.
Verified 2026-11-04: Unicorn over six DC/surface states (window DC untouched; a leaked Lock,
Lock x2 + LockEx with a failing Unlock, flag only, nil UI global; registers kept); --undo
round-trips byte-identical; build_relocfix.py --audit 0; window-mode run: the cave reads its class
cell every frame from UpdateFrame's OnUpdateFrame call (DCPACK+0x5A4D) and the game runs on.
UNPROVEN: the fullscreen branch live (this machine has no 16-bit mode), and what leaks the lock on
the player's machine.  A leak raises once in its own arm first ("Exception during DrawSurface" or
"Exception occurred during Update", with module and offset); the player sent only the TaskWindow
box.  After v2 a leak costs that one box (plus at most one "Blt Error" in the same frame) and the
next frame draws normally; a fault that recurs every frame still shows its box every frame.

USAGE  python build_lost_display.py [--dis] | --apply | --undo   (surgical; kills running AoW)
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run
import exe_patch as X

GFX = os.path.join(P.GAME, "Gfxepack.dpl")
DC = os.path.join(P.GAME, "Dcpack.dpl")

# Gfxepack.dpl (preferred base 0x55000000): `test al, al; je <keep the lock>` after ActiveX.Succeeded
G_UNLOCK, G_UNLOCKEX = 0x55009FAB, 0x5500A145
G_HOOKS = [(G_UNLOCK, bytes.fromhex("84c0741d"), bytes.fromhex("84c09090")),
           (G_UNLOCKEX, bytes.fromhex("84c0741b"), bytes.fromhex("84c09090"))]
G_FUNCS = [(G_UNLOCK, G_UNLOCK + 4, 0x55009F70, 0x55009FD1),      # TDDrawSurface.Unlock
           (G_UNLOCKEX, G_UNLOCKEX + 4, 0x5500A128, 0x5500A169)]  # TDDrawSurface.UnlockEx

# Dcpack.dpl (preferred base 0x55100000): ExecuteBltSurfaceEvent's except arm
D_SITE, D_DONE = 0x55105414, 0x5510541E
SHOWMESSAGE, RAISEAGAIN = 0x551019EC, 0x551010C0                   # import thunks


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


D_VAN = call_to(D_SITE, SHOWMESSAGE) + call_to(D_SITE + 5, RAISEAGAIN)
D_NEW = b"\xEB" + bytes([D_DONE - (D_SITE + 2)]) + b"\x90" * 8
D_FUNC = (D_SITE, D_SITE + len(D_VAN), 0x55105340, 0x5510542A)   # ExecuteBltSurfaceEvent

# AoWz.exe (never rebases): TMainForm.DisplayUpdateFrame 0x452E50, after its prologue
X_HOOK, X_VAN, X_RET = 0x00452E59, bytes.fromhex("33db895da0"), 0x00452E5E
X_SLOT = (0x0062BE00, 0x0062BE80)
DC16_CELL = 0x0045E990      # import cell DCPACK DisplayC..TDDrawFullScr16DC = the class's VMT
UI_VAR = 0x0045A420         # [[UI_VAR]]+0x44 = TAOWWinManager; its +0x2D = 0 -> full redraw


def heal_cave(va):
    return asm(f"""
        pushad
        test ecx, ecx
        jz   l_done
        mov  eax, dword ptr [{DC16_CELL:#x}]
        cmp  dword ptr [ecx], eax
        jne  l_done
        mov  esi, ecx
        xor  ebp, ebp
        mov  edi, 0x4C
    l_next:
        mov  ebx, dword ptr [esi + edi]
        test ebx, ebx
        jz   l_skip
        mov  eax, dword ptr [ebx + 0x20]
        or   eax, dword ptr [ebx + 0x24]
        jnz  l_locked
        test byte ptr [ebx + 0x1D], 2
        jz   l_skip
    l_locked:
        inc  ebp
        test eax, eax
        jz   l_clear
        mov  eax, dword ptr [ebx + 0x18]
        test eax, eax
        jz   l_clear
        push 0
        push eax
        mov  eax, dword ptr [eax]
        call dword ptr [eax + 0x80]
    l_clear:
        xor  eax, eax
        mov  dword ptr [ebx + 0x20], eax
        mov  dword ptr [ebx + 0x24], eax
        and  byte ptr [ebx + 0x1D], 0xFD
    l_skip:
        add  edi, 4
        cmp  edi, 0x58
        jb   l_next
        test ebp, ebp
        jz   l_done
        mov  eax, dword ptr [{UI_VAR:#x}]
        test eax, eax
        jz   l_done
        mov  eax, dword ptr [eax]
        test eax, eax
        jz   l_done
        mov  eax, dword ptr [eax + 0x44]
        test eax, eax
        jz   l_done
        mov  byte ptr [eax + 0x2D], 0
    l_done:
        popad
        xor  ebx, ebx
        mov  dword ptr [ebp - 0x60], ebx
        jmp  {X_RET:#x}
    """, va)


X_CAVES = [("cave_heal", X_SLOT[0], heal_cave(X_SLOT[0]))]
X_HOOKS = [(X_HOOK, X_VAN, X.jmp_to(X_HOOK, X_SLOT[0], len(X_VAN)))]


def go(argv):
    P.TARGET, P.IMAGE_BASE = GFX, 0x55000000
    run("build_lost_display [Gfxepack.dpl]", G_HOOKS, [], (G_UNLOCK, G_UNLOCK), G_FUNCS, argv)
    P.TARGET, P.IMAGE_BASE = DC, 0x55100000
    run("build_lost_display [Dcpack.dpl]", [(D_SITE, D_VAN, D_NEW)], [], (D_SITE, D_SITE),
        [D_FUNC], argv)
    X.run("build_lost_display [AoWz.exe]", X_HOOKS, X_CAVES, X_SLOT, argv)


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--apply" in argv or "--undo" in argv:
        go([a for a in argv if a not in ("--apply", "--undo")])   # both modules verify first
        print("\n" + "=" * 60)
    go(argv)
