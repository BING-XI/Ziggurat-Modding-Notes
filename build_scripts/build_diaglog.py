#!/usr/bin/env python
r"""
build_diaglog.py -- the diagnostic log: AoWz.exe writes Ziggurat\Logs\Ziggurat.log, always on, so
a player can attach one file to a bug report.  AoWEPACK.dpl (the logger and 14 hooks) and AoWz.exe
(8 stubs: the start, 7 hooks).  Owner request 2026-12-05 ("some logging, so that I can ask him for a log
file in future"), after Shizznitski's Highpass PBEM stall and black screen.

THE FILE
    <folder of AoWz.exe>\Logs\Ziggurat.log.  At start-up the previous sessions rotate:
    Ziggurat.4.log -> .5, ... Ziggurat.log -> Ziggurat.1.log, so the restart after a hard reset
    never overwrites the log of the session that hung; five old sessions are kept.  Each line is
    written with CreateFileA / SetFilePointer(end) / WriteFile / CloseHandle, so a frozen or killed
    game loses nothing already written.  Lines whose format starts with '!' (session header, PBEM
    load, the defeat chain, display changes, menus, exceptions, shutdown) are also flushed with
    FlushFileBuffers; turn, battle and event-queue lines are not, to keep AI turns cheap.
    Every line starts with the local time to the millisecond.  Any token containing '@' is
    overwritten with '*' before it is written, so no e-mail address reaches the file (PBEM
    settings carry them; SMTP error text could).  Paths are cut to their last two components.

WHAT IT LOGS
    header   Ziggurat version (first word of <exe folder>\version.txt, written by the installer),
             Windows version (ntdll!RtlGetVersion, and wine_get_version under Wine), the Video
             settings under HKCU\Software\Triumph Studios\Age of Wonders Z\Video (Display Mode,
             Width, Height, Allow Resolution Switches, Window Zoom, and build_ddraw_preload.py's
             cnc-ddraw switch), whether ddraw.dll is loaded at start-up from the game folder
             (cnc-ddraw, fullscreen only since build_ddraw_preload.py v2) or is the system copy, and
             the command-line file.
    exe      the file being loaded (0x41FA60, the file dialog's load routine, EDX = full path;
             the command-line start reaches it through 0x41FC08); the
             event dispatcher's choice in TMapEvents.TheMapExecuteEventLog: defeat screen
             (call 0x4291F8 at 0x44F0C1) or plain notice (call 0x439040 at 0x44F0DA); the display
             apply 0x40B390 when a change is pending (mode, fullscreen DC active, current and
             requested sizes) and its common exit 0x40B5A2 (resulting size); the End Game menu
             (TPopupWindows.EndMenuSelect 0x4276B0: Surrender, Exit to Title, Exit to Windows);
             the end of Application.Run (0x459FB4), the clean-shutdown line, with the session's
             exception count.  No such line = the game hung or was killed.
    dll      PBEM load (TPBEMPlayerControl.ValidateLoadedMap: game, local id, day, current and
             seated player, PBEM flags and the path it will take -- normal, first load on this
             machine, first load of a restarted turn, restarted-turn warning, turn-already-played
             warning -- found with FindEmailGame / EmailGameRestarted, both pure queries) and the
             answers to both warnings (ContinueRestartedGameCallBack, ContinueTurnDoneGameCallBack);
             turn start and end (TPlayerControl.NewTurn / EndTurn; a player not in play, +0x45 != 1,
             is marked: TTurnPlayerControl.EndTurn passes each of them every day); battle
             start and end (TAoWHSMap.CreateCombat: manual 0x220110 / automatic 0x202B0;
             DestroyCombat at 0x55778A1D, after Deactivate and Finalize and before the combat is
             freed -- a manual battle's result is only computed there, so the entry read 0 and
             logged every manual battle as drawn until 2026-12-07: TCombat+0x14 result 3
             attackers won, 6 attackers won with nothing to fight, 4 defenders won, 2 no damage,
             8 no breach, else drawn); TPlayer.SetGameOverStatus; ExecuteGameOverEvent (queued for the seated
             defeated player, parked under the game-over lock, or not queued because he is not
             seated); UnlockGameOverEvent when parked entries wait; GameOverEventHandled with its
             caller (0x557FDFC1 = TGameOverEventLog.Handled, 0x558A10xx = build_defeated_turn_end.py);
             every event-queue entry shown (ExecuteNextEventLog) and done (ExecuteEventLogDone)
             with its class; TAoWHSMap.ExitGame.
    except   a vectored exception handler (registered at start, returns CONTINUE_SEARCH, changes
             nothing) logs every Delphi raise (0x0EEDFADE: class, message, raise site) and every
             error-severity OS exception except stack overflow, as module+offset.  Each site is
             logged at most twice; 200 lines per session at most, then a count only.  That covers
             what the "Exception occured during ..." handlers show or swallow and what the
             application handler shows.

HOW IT IS BUILT
    AoWEPACK.dpl slot 0x558A2000..0x558A3FFF, exclusive: pinned entries 0x558A2000 zlog (cdecl:
    id, args), 0x558A2005 zlog_path (cdecl: id, path), 0x558A200A zstart (stdcall: the address of
    kernel32!GetModuleHandleA), 0x558A200F zend; then strings, the format table, the core and the
    hook caves.  Every cave is PIC (call/pop delta).  BSS 0x558FA400 holds the pointer to a 4 KB
    LocalAlloc'd state block (function table, paths, buffers); until zstart runs it is 0 and every
    hook returns at once, so in the editors (which load AoWEPACK.dpl but never call zstart) the
    logger is dormant.  zstart finds GetProcAddress by walking kernel32's export names (kernel32 from
    the exe's GetModuleHandleA import) and resolves everything else through it (forwarders such as
    AddVectoredExceptionHandler resolve too).
    AoWz.exe slot 0x0063CA80..0x0063CFFF in .ibnr's tail, exclusive.  The exe reaches the DLL
    through [0x45DF7C] (its import of AoWE.AoWHSMap, 0x558FA040) + the link-time difference, as
    build_skylevel_ui.py does.  zstart is called right after TApplication.SetTitle (call retarget at
    0x4599D7), after the single-instance checks, so a second copy started by mistake does not
    rotate the running one's log.
    Apply order: AoWEPACK.dpl, then AoWz.exe (the exe's stubs call into the DLL slot).  --undo
    reverses it.  The script never kills a game: it refuses to write while an AoW binary runs from
    the target tree.  No randomness.

COUPLINGS (forward hazards)
    - build_combatdiag.py (diagnostic, not applied) hooks the same CreateCombat / DestroyCombat
      entries: never apply both.
    - build_taskbar_coords.py --apply from a state other than INSTALLED zero-fills .ibnr above its
      blob, and its --undo truncates .ibnr: undo this script's exe half first.
    - build_defeated_turn_end.py's caves call GameOverEventHandled; they are logged, not changed.

TESTED  hidden copy, 2026-12-05; what each run showed and how to read a log: 12-re-toolchain.md §3b.

USAGE
    python build_diaglog.py            verify / dry run (writes nothing)
    python build_diaglog.py --dis      also disassemble every cave
    python build_diaglog.py --apply    AoWEPACK.dpl, then AoWz.exe
    python build_diaglog.py --undo     AoWz.exe, then AoWEPACK.dpl: hooks vanilla, slots zeroed
"""
import os
import struct
import sys

sys.dont_write_bytecode = True
import aowepack_patch as ap                       # noqa: E402
import exe_patch as xp                            # noqa: E402

# ------------------------------------------------------------------------------------------
# addresses
# ------------------------------------------------------------------------------------------
DLL_SLOT = (0x558A2000, 0x558A4000)
EXE_SLOT = (0x0063CA80, 0x0063D000)
E_ZLOG, E_ZPATH, E_ZSTART, E_ZEND = 0x558A2000, 0x558A2005, 0x558A200A, 0x558A200F
DATA_VA = 0x558A2020

G_STATE = 0x558FA400              # BSS: pointer to the state block (0 = dormant)
MAP_VAR = 0x558FA040              # AoWE.AoWHSMap
ENGINE_VAR = 0x558FA048           # AoWE.AoWEngine
IAT_LOCALALLOC = 0x558FB750
GETPLAYERS = 0x557544D0           # TPlayerList.GetPlayers(eax list, edx idx) -> player or nil
FINDEMAILGAME = 0x55732B78        # TEmailGameControl.FindEmailGame(eax ctl, edx game) -> rec / nil
EMAILRESTARTED = 0x55732BBC       # TEmailGameControl.EmailGameRestarted(eax ctl, edx game) -> al
VMT_GAMEOVER = 0x557FC95C         # EventLog.TGameOverEventLog
TURNDONE_CONSTS = 0x55758AA0      # ValidateLoadedMap: (flags & 5) == 4 -> turn already played

EXE_MAPVAR_IAT = 0x0045DF7C       # AoWz.exe import of AoWE.AoWHSMap (holds 0x558FA040 + delta)
EXE_GMH_IAT = 0x0045D39C          # AoWz.exe import of kernel32!GetModuleHandleA
EXE_MAINFORM = 0x0045A168         # &MainForm: +0x1DC display, +0x1E4 fullscreen DC

# state block (heap, 0x1000 bytes, zeroed)
S_ACTIVE, S_LOCK, S_VEHLOCK, S_EXCCOUNT, S_EXCLINES, S_NSEEN, S_WRITTEN, S_FLUSH = \
    0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C
S_VEHH, S_VNAME, S_VOFF, S_T0, S_T1, S_T2, S_T3 = 0x20, 0x24, 0x28, 0x30, 0x34, 0x38, 0x3C
F_BASE = 0x40
S_SEEN, S_DIR, S_PATH, S_TMP1, S_TMP2 = 0x100, 0x300, 0x410, 0x520, 0x630
S_TIME, S_MBI, S_REGVAL, S_REGSIZE, S_REGTYPE, S_HKEY = 0x740, 0x750, 0x770, 0x774, 0x778, 0x77C
S_VER, S_CLS, S_VCLS, S_OSV, S_MOD, S_MSG, S_LINE = 0x780, 0x7A0, 0x7E0, 0x820, 0x940, 0xA50, 0xB40
STATE_SIZE = 0x1000

# resolved functions: (slot, dll index, name); slots 0..13 are required
DLLS = ["kernel32.dll", "user32.dll", "advapi32.dll", "ntdll.dll"]
FUNCS = [(2, 0, "LoadLibraryA"), (3, 0, "CreateFileA"), (4, 0, "WriteFile"),
         (5, 0, "SetFilePointer"), (6, 0, "CloseHandle"), (7, 0, "FlushFileBuffers"),
         (8, 0, "GetLocalTime"), (9, 0, "MoveFileExA"), (10, 0, "CreateDirectoryA"),
         (11, 0, "GetModuleFileNameA"), (12, 1, "wvsprintfA"), (13, 0, "ReadFile"),
         (14, 0, "IsBadReadPtr"), (15, 0, "VirtualQuery"), (16, 0, "GetCommandLineA"),
         (17, 2, "RegOpenKeyExA"), (18, 2, "RegQueryValueExA"), (19, 2, "RegCloseKey"),
         (20, 0, "AddVectoredExceptionHandler"), (21, 3, "RtlGetVersion"),
         (22, 3, "wine_get_version")]
SLOT = {n: s for s, _d, n in FUNCS}
SLOT.update(GetModuleHandleA=0, GetProcAddress=1)
REQUIRED = 14


def F(name):
    return F_BASE + 4 * SLOT[name]


# formats: a leading '!' means "flush this line"
FMTS = [
    ("START", "!Ziggurat %s, diagnostic log started (log format 1)"),
    ("WINVER", "!Windows %u.%u build %u%s%s"),
    ("VIDEO", "!Video settings: Display Mode %d, Display Width %d, Display Height %d, "
              "Allow Resolution Switches %d, Window Zoom %d, cnc-ddraw %d (-1 = not set)"),
    ("DDRAW", "!ddraw.dll: %s"),
    ("CMDLINE", "!Started with: %s"),
    ("LOADFILE", "!Loading %s"),
    ("PBEM", "!PBEM load: game '%s' (local id %u), day %d, current player %d %s, seated %d, "
             "PBEM flags %X, path: %s"),
    ("RESTART_ANSWER", "!PBEM restarted-turn warning answered: %s"),
    ("TURNDONE_ANSWER", "!PBEM turn-already-played warning answered: %s"),
    ("TURN_START", "Turn start: day %d, player %d %s (%s%s), seated %d"),
    ("TURN_END", "Turn end: day %d, player %d %s%s, seated %d"),
    ("BATTLE_START", "Battle start: %s (flag %X), day %d, current player %d, seated %d%s"),
    ("BATTLE_END", "Battle end: %s (result %d, combat flags %X)"),
    ("GAMEOVER_STATUS", "!SetGameOverStatus: player %d %s, status %d -> %d "
                        "(current %d, seated %d)"),
    ("DEFEAT_ENTRY", "!Defeat entry for player %d %s: %s (game-over lock %d, seated %d, "
                     "current %d)"),
    ("UNLOCK", "!Game-over unlock: lock %d -> %d, %d parked entries (released at 0), seated %d"),
    ("GOEH", "!GameOverEventHandled: player %d %s (+0x44 = %d, +0x45 = %d), called from %08X"),
    ("EVENT_SHOWN", "Event shown: %s (queue length %d)"),
    ("EVENT_SHOWN_GO", "!Event shown: %s for player %d (queue length %d)"),
    ("EVENT_DONE", "Event done: %s"),
    ("DISPATCH_DEFEAT", "!Dispatcher: defeat screen for player %d (seated %d)"),
    ("DISPATCH_NOTICE", "!Dispatcher: plain defeat notice for player %d (seated %d)"),
    ("DISPLAY_APPLY", "!Display apply: mode %d, fullscreen active %d, current resolution %dx%d, "
                      "requested %dx%d and %dx%d"),
    ("DISPLAY_DONE", "!Display applied: fullscreen active %d, resolution %dx%d"),
    ("MENU0", "!End Game menu: Surrender (asks for confirmation)"),
    ("MENU1", "!End Game menu: Exit to Title"),
    ("MENU2", "!End Game menu: Exit to Windows"),
    ("MENU3", "!End Game menu: item %d"),
    ("EXITGAME", "!Leaving the map (ExitGame, reason %d)"),
    ("MAINEND", "!Main loop ended (%u exceptions raised this session); shutting down"),
    ("EXC_DELPHI", "!Exception %s \"%s\" raised at %s+%X"),
    ("EXC_OS", "!Exception %08X at %s+%X (parameters %X %X)"),
    ("EXC_LIMIT", "!Exception lines limit reached; later exceptions are counted, not logged"),
]
ID = {k: i for i, (k, _t) in enumerate(FMTS)}

WORDS = {
    "s_empty": "",
    "s_unknown": "unknown",
    "s_prefix": "%04u-%02u-%02u %02u:%02u:%02u.%03u ",
    "s_kernel32": "kernel32.dll",
    "s_GetProcAddress": "GetProcAddress",
    "s_ddraw": "ddraw.dll",
    "s_videokey": "Software\\Triumph Studios\\Age of Wonders Z\\Video",
    "s_rv_mode": "Display Mode", "s_rv_w": "Display Width", "s_rv_h": "Display Height",
    "s_rv_ars": "Allow Resolution Switches", "s_rv_zoom": "Window Zoom", "s_rv_cnc": "cnc-ddraw",
    "s_wine": " under Wine ",
    "s_dd_none": "not loaded at start-up (no wrapper; DirectDraw comes later through COM)",
    "s_dd_game": "loaded from the game folder (a wrapper such as cnc-ddraw)",
    "s_dd_sys": "the system copy",
    "f_logsdir": "%sLogs", "f_logfile": "%sLogs\\Ziggurat.log",
    "f_logn": "%sLogs\\Ziggurat.%d.log", "f_verfile": "%sversion.txt",
    "s_path_normal": "normal",
    "s_path_first": "first load of this game on this machine",
    "s_path_first_rs": "first load on this machine of a restarted turn (restart events, no dialog)",
    "s_path_rs_dialog": "restarted turn: warning dialog",
    "s_path_sent": "turn already played: warning dialog",
    "s_ans_continue": "Continue", "s_ans_exit": "Exit",
    "s_human": "human", "s_computer": "computer",
    "s_b_manual": "manual", "s_b_auto": "automatic", "s_b_other": "other",
    "s_b_already": " - a battle already exists",
    "s_r_won": "attackers won", "s_r_walk": "attackers won: nothing could fight them",
    "s_r_lost": "defenders won",
    "s_r_drawn": "no winner (the game's text: Battle drawn)",
    "s_out": ", not in play", "s_out2": " (not in play)",
    "s_r_nodmg": "Cannot inflict damage", "s_r_nobreach": "Cannot breach wall",
    "s_v_parked": "parked under the game-over lock",
    "s_v_queued": "queued for the seated defeated player",
    "s_v_unseated": "not queued for him: he is not the seated player",
}


def build_data():
    """Strings, the DLL-name table, the resolve table and the format table, laid out from
    DATA_VA.  Returns (bytes, {name: va})."""
    blob, addr = bytearray(), {}

    def put(name, raw, align=1):
        while len(blob) % align:
            blob.append(0)
        addr[name] = DATA_VA + len(blob)
        blob.extend(raw)

    for k, t in FMTS:
        put("fmt_" + k, t.encode("ascii") + b"\0")
    for k, t in WORDS.items():
        put(k, t.encode("ascii") + b"\0")
    for i, n in enumerate(DLLS):
        put("dll_%d" % i, n.encode("ascii") + b"\0")
    res = bytearray()
    for slot, dll, name in FUNCS:
        res += bytes((slot, dll)) + name.encode("ascii") + b"\0"
    res.append(0xFF)
    put("res_table", bytes(res))
    put("dll_table", b"".join(struct.pack("<I", addr["dll_%d" % i]) for i in range(len(DLLS))), 4)
    put("fmt_table", b"".join(struct.pack("<I", addr["fmt_" + k]) for k, _t in FMTS), 4)
    return bytes(blob), addr


DATA, A = build_data()


# ------------------------------------------------------------------------------------------
# AoWEPACK.dpl code.  Each piece is assembled at its own VA; {name} is another piece or a datum.
# ------------------------------------------------------------------------------------------
def dll_pieces():
    P = []

    P.append(("delta", """
        call d_x
    d_x:
        pop eax
        sub eax, d_x
        ret
    """))

    # out: ebx = delta, esi = state (ZF = 1 when nil); clobbers eax
    P.append(("state", f"""
        call {{delta}}
        mov ebx, eax
        mov esi, dword ptr [ebx + {G_STATE:#x}]
        test esi, esi
        ret
    """))

    # zlog(id, args...) cdecl; preserves every register
    P.append(("zlog", f"""
        pushad
        call {{state}}
        jz z_out
        cmp dword ptr [esi + {S_ACTIVE:#x}], 0
        je z_out
        mov eax, 1
        xchg eax, dword ptr [esi + {S_LOCK:#x}]
        test eax, eax
        jnz z_out
        mov eax, dword ptr [esp + 0x24]
        cmp eax, {len(FMTS)}
        jae z_unlock
        mov edx, dword ptr [ebx + eax*4 + {A['fmt_table']:#x}]
        add edx, ebx
        lea ecx, [esp + 0x28]
        call {{emit}}
    z_unlock:
        mov dword ptr [esi + {S_LOCK:#x}], 0
    z_out:
        popad
        ret
    """))

    # emit: edx = format (runtime), ecx = arglist, esi = state, ebx = delta
    P.append(("emit", f"""
        push ebp
        mov ebp, esp
        push ecx
        push edx
        xor eax, eax
        mov dword ptr [esi + {S_FLUSH:#x}], eax
        cmp byte ptr [edx], 0x21
        jne e_t
        inc dword ptr [esi + {S_FLUSH:#x}]
        inc dword ptr [ebp - 8]
    e_t:
        lea eax, [esi + {S_TIME:#x}]
        push eax
        call dword ptr [esi + {F('GetLocalTime'):#x}]
        movzx eax, word ptr [esi + {S_TIME + 14:#x}]
        push eax
        movzx eax, word ptr [esi + {S_TIME + 12:#x}]
        push eax
        movzx eax, word ptr [esi + {S_TIME + 10:#x}]
        push eax
        movzx eax, word ptr [esi + {S_TIME + 8:#x}]
        push eax
        movzx eax, word ptr [esi + {S_TIME + 6:#x}]
        push eax
        movzx eax, word ptr [esi + {S_TIME + 2:#x}]
        push eax
        movzx eax, word ptr [esi + {S_TIME:#x}]
        push eax
        mov eax, esp
        push eax
        lea eax, [ebx + {A['s_prefix']:#x}]
        push eax
        lea eax, [esi + {S_LINE:#x}]
        push eax
        call dword ptr [esi + {F('wvsprintfA'):#x}]
        add esp, 28
        mov edi, eax
        push dword ptr [ebp - 4]
        push dword ptr [ebp - 8]
        lea eax, [esi + edi + {S_LINE:#x}]
        push eax
        call dword ptr [esi + {F('wvsprintfA'):#x}]
        add edi, eax
        lea ecx, [esi + {S_LINE:#x}]
        mov edx, edi
        call {{scrub}}
        mov word ptr [esi + edi + {S_LINE:#x}], 0x0a0d
        add edi, 2
        xor eax, eax
        push eax
        mov eax, 0x80
        push eax
        push 4
        push 0
        push 3
        mov eax, 0x40000000
        push eax
        lea eax, [esi + {S_PATH:#x}]
        push eax
        call dword ptr [esi + {F('CreateFileA'):#x}]
        cmp eax, -1
        je e_done
        mov dword ptr [ebp - 4], eax
        push 2
        push 0
        push 0
        push eax
        call dword ptr [esi + {F('SetFilePointer'):#x}]
        push 0
        lea eax, [esi + {S_WRITTEN:#x}]
        push eax
        push edi
        lea eax, [esi + {S_LINE:#x}]
        push eax
        push dword ptr [ebp - 4]
        call dword ptr [esi + {F('WriteFile'):#x}]
        cmp dword ptr [esi + {S_FLUSH:#x}], 0
        je e_close
        push dword ptr [ebp - 4]
        call dword ptr [esi + {F('FlushFileBuffers'):#x}]
    e_close:
        push dword ptr [ebp - 4]
        call dword ptr [esi + {F('CloseHandle'):#x}]
    e_done:
        mov esp, ebp
        pop ebp
        ret
    """))

    # isdelim: al -> ZF = 1 when al ends an address-like token
    P.append(("isdelim", """
        cmp al, 0x20
        jbe d_yes
        cmp al, 0x22
        je d_ret
        cmp al, 0x27
        je d_ret
        cmp al, 0x3c
        je d_ret
        cmp al, 0x3e
        je d_ret
        cmp al, 0x28
        je d_ret
        cmp al, 0x29
        je d_ret
        cmp al, 0x2c
        je d_ret
        cmp al, 0x3b
        je d_ret
        cmp al, 0x5b
        je d_ret
        cmp al, 0x5d
    d_ret:
        ret
    d_yes:
        cmp al, al
        ret
    """))

    # scrub(ecx = buffer, edx = length): control characters -> space; a token holding '@' -> '*'
    P.append(("scrub", """
        push esi
        push edi
        mov esi, ecx
        mov edi, edx
        xor ecx, ecx
    s_loop:
        cmp ecx, edi
        jae s_end
        mov al, byte ptr [esi + ecx]
        cmp al, 0x20
        jae s_at
        mov byte ptr [esi + ecx], 0x20
        jmp s_next
    s_at:
        cmp al, 0x40
        jne s_next
        mov edx, ecx
    s_left:
        test edx, edx
        jz s_mask
        mov al, byte ptr [esi + edx - 1]
        call {isdelim}
        je s_mask
        dec edx
        jmp s_left
    s_mask:
        mov byte ptr [esi + edx], 0x2a
        inc edx
        cmp edx, edi
        jae s_end
        mov al, byte ptr [esi + edx]
        call {isdelim}
        jne s_mask
        mov ecx, edx
        jmp s_loop
    s_next:
        inc ecx
        jmp s_loop
    s_end:
        pop edi
        pop esi
        ret
    """))

    # zlog_path(id, path) cdecl: logs the path's last two components
    P.append(("zlog_path", """
        push esi
        mov esi, dword ptr [esp + 0xc]
        test esi, esi
        jz zp_go
        mov eax, esi
    zp_end:
        cmp byte ptr [eax], 0
        je zp_back
        inc eax
        jmp zp_end
    zp_back:
        xor ecx, ecx
    zp_b:
        cmp eax, esi
        jbe zp_go
        dec eax
        mov dl, byte ptr [eax]
        cmp dl, 0x5c
        je zp_sep
        cmp dl, 0x2f
        jne zp_b
    zp_sep:
        inc ecx
        cmp ecx, 2
        jb zp_b
        lea esi, [eax + 1]
    zp_go:
        push esi
        push dword ptr [esp + 0xc]
        call {zlog}
        add esp, 8
        pop esi
        ret
    """))

    P.append(("zend", f"""
        pushad
        call {{state}}
        jz ze_out
        push dword ptr [esi + {S_EXCCOUNT:#x}]
        push {ID['MAINEND']}
        call {{zlog}}
        add esp, 8
    ze_out:
        popad
        ret
    """))

    # find_export(eax = module base, edx = name, ecx = length incl. NUL) -> eax or 0
    P.append(("find_export", """
        push ebx
        push esi
        push edi
        push ebp
        mov ebx, eax
        mov ebp, edx
        push ecx
        mov eax, dword ptr [ebx + 0x3c]
        mov eax, dword ptr [ebx + eax + 0x78]
        test eax, eax
        je fe_fail
        lea esi, [ebx + eax]
        mov ecx, dword ptr [esi + 0x18]
        mov edx, dword ptr [esi + 0x20]
        add edx, ebx
    fe_loop:
        dec ecx
        js fe_fail
        mov edi, dword ptr [edx + ecx*4]
        add edi, ebx
        push ecx
        push esi
        mov esi, ebp
        mov ecx, dword ptr [esp + 8]
        repe cmpsb
        pop esi
        pop ecx
        jne fe_loop
        mov edx, dword ptr [esi + 0x24]
        add edx, ebx
        movzx eax, word ptr [edx + ecx*2]
        mov edx, dword ptr [esi + 0x1c]
        add edx, ebx
        mov eax, dword ptr [edx + eax*4]
        add eax, ebx
        jmp fe_ret
    fe_fail:
        xor eax, eax
    fe_ret:
        pop ecx
        pop ebp
        pop edi
        pop esi
        pop ebx
        ret
    """))

    # mkpath(edi = destination, edx = format (runtime), ecx = number): "<exe folder>..." ; esi = state
    P.append(("mkpath", f"""
        push ecx
        lea eax, [esi + {S_DIR:#x}]
        push eax
        mov eax, esp
        push eax
        push edx
        push edi
        call dword ptr [esi + {F('wvsprintfA'):#x}]
        add esp, 8
        ret
    """))

    # regdw(edx = value name (runtime)) -> eax = DWORD or -1; esi = state
    P.append(("regdw", f"""
        or eax, -1
        cmp dword ptr [esi + {S_HKEY:#x}], 0
        je r_ret
        mov dword ptr [esi + {S_REGVAL:#x}], eax
        mov dword ptr [esi + {S_REGSIZE:#x}], 4
        lea eax, [esi + {S_REGSIZE:#x}]
        push eax
        lea eax, [esi + {S_REGVAL:#x}]
        push eax
        lea eax, [esi + {S_REGTYPE:#x}]
        push eax
        push 0
        push edx
        push dword ptr [esi + {S_HKEY:#x}]
        call dword ptr [esi + {F('RegQueryValueExA'):#x}]
        test eax, eax
        mov eax, dword ptr [esi + {S_REGVAL:#x}]
        jz r_ret
        or eax, -1
    r_ret:
        ret
    """))

    # zstart(GetModuleHandleA) stdcall: once per process
    def lea_w(reg, key):
        return "lea %s, [ebx + %#x]" % (reg, A[key])

    P.append(("zstart", f"""
        pushad
        call {{delta}}
        mov ebx, eax
        cmp dword ptr [ebx + {G_STATE:#x}], 0
        jne zs_out
        mov eax, {STATE_SIZE:#x}
        push eax
        push 0x40
        call dword ptr [ebx + {IAT_LOCALALLOC:#x}]
        test eax, eax
        jz zs_out
        mov esi, eax
        mov eax, dword ptr [esp + 0x24]
        mov dword ptr [esi + {F('GetModuleHandleA'):#x}], eax
        {lea_w('eax', 's_kernel32')}
        push eax
        call dword ptr [esi + {F('GetModuleHandleA'):#x}]
        test eax, eax
        jz zs_out
        {lea_w('edx', 's_GetProcAddress')}
        mov ecx, 15
        call {{find_export}}
        test eax, eax
        jz zs_out
        mov dword ptr [esi + {F('GetProcAddress'):#x}], eax
        {lea_w('edi', 'res_table')}
    zs_res:
        movzx eax, byte ptr [edi]
        cmp al, 0xff
        je zs_resolved
        movzx ecx, byte ptr [edi + 1]
        mov edx, dword ptr [ebx + ecx*4 + {A['dll_table']:#x}]
        add edx, ebx
        push eax
        push edx
        push edx
        call dword ptr [esi + {F('GetModuleHandleA'):#x}]
        pop edx
        test eax, eax
        jnz zs_have
        mov ecx, dword ptr [esi + {F('LoadLibraryA'):#x}]
        test ecx, ecx
        jz zs_skip
        push edx
        call ecx
        test eax, eax
        jz zs_skip
    zs_have:
        lea ecx, [edi + 2]
        push ecx
        push eax
        call dword ptr [esi + {F('GetProcAddress'):#x}]
        pop ecx
        mov dword ptr [esi + ecx*4 + {F_BASE:#x}], eax
        jmp zs_next
    zs_skip:
        pop ecx
    zs_next:
        add edi, 2
    zs_nul:
        cmp byte ptr [edi], 0
        lea edi, [edi + 1]
        jne zs_nul
        jmp zs_res
    zs_resolved:
        xor ecx, ecx
    zs_req:
        cmp dword ptr [esi + ecx*4 + {F_BASE:#x}], 0
        je zs_out
        inc ecx
        cmp ecx, {REQUIRED}
        jb zs_req

        mov eax, 260
        push eax
        lea eax, [esi + {S_DIR:#x}]
        push eax
        push 0
        call dword ptr [esi + {F('GetModuleFileNameA'):#x}]
        lea edx, [esi + {S_DIR:#x}]
    zs_dir:
        test eax, eax
        jz zs_dircut
        cmp byte ptr [edx + eax - 1], 0x5c
        je zs_dircut
        dec eax
        jmp zs_dir
    zs_dircut:
        mov byte ptr [edx + eax], 0

        lea edi, [esi + {S_TMP1:#x}]
        {lea_w('edx', 'f_logsdir')}
        xor ecx, ecx
        call {{mkpath}}
        push 0
        lea eax, [esi + {S_TMP1:#x}]
        push eax
        call dword ptr [esi + {F('CreateDirectoryA'):#x}]
        lea edi, [esi + {S_PATH:#x}]
        {lea_w('edx', 'f_logfile')}
        xor ecx, ecx
        call {{mkpath}}
        mov ebp, 4
    zs_rot:
        lea edi, [esi + {S_TMP1:#x}]
        {lea_w('edx', 'f_logn')}
        mov ecx, ebp
        call {{mkpath}}
        lea edi, [esi + {S_TMP2:#x}]
        {lea_w('edx', 'f_logn')}
        lea ecx, [ebp + 1]
        call {{mkpath}}
        push 1
        lea eax, [esi + {S_TMP2:#x}]
        push eax
        lea eax, [esi + {S_TMP1:#x}]
        push eax
        call dword ptr [esi + {F('MoveFileExA'):#x}]
        dec ebp
        jnz zs_rot
        lea edi, [esi + {S_TMP2:#x}]
        {lea_w('edx', 'f_logn')}
        mov ecx, 1
        call {{mkpath}}
        push 1
        lea eax, [esi + {S_TMP2:#x}]
        push eax
        lea eax, [esi + {S_PATH:#x}]
        push eax
        call dword ptr [esi + {F('MoveFileExA'):#x}]

        lea edi, [esi + {S_TMP1:#x}]
        {lea_w('edx', 'f_verfile')}
        xor ecx, ecx
        call {{mkpath}}
        push 0
        mov eax, 0x80
        push eax
        push 3
        push 0
        push 3
        mov eax, 0x80000000
        push eax
        lea eax, [esi + {S_TMP1:#x}]
        push eax
        call dword ptr [esi + {F('CreateFileA'):#x}]
        cmp eax, -1
        je zs_nover
        mov edi, eax
        push 0
        lea eax, [esi + {S_WRITTEN:#x}]
        push eax
        push 31
        lea eax, [esi + {S_VER:#x}]
        push eax
        push edi
        call dword ptr [esi + {F('ReadFile'):#x}]
        push edi
        call dword ptr [esi + {F('CloseHandle'):#x}]
        mov ecx, dword ptr [esi + {S_WRITTEN:#x}]
        xor eax, eax
    zs_v:
        cmp eax, ecx
        jae zs_vcut
        cmp byte ptr [esi + eax + {S_VER:#x}], 0x21
        jb zs_vcut
        inc eax
        jmp zs_v
    zs_vcut:
        mov byte ptr [esi + eax + {S_VER:#x}], 0
    zs_nover:
        mov dword ptr [esi + {S_ACTIVE:#x}], 1
        mov dword ptr [ebx + {G_STATE:#x}], esi

        lea eax, [esi + {S_VER:#x}]
        cmp byte ptr [eax], 0
        jne zs_hv
        {lea_w('eax', 's_unknown')}
    zs_hv:
        push eax
        push {ID['START']}
        call {{zlog}}
        add esp, 8

        {lea_w('edi', 's_empty')}
        mov ebp, edi
        mov eax, dword ptr [esi + {F('wine_get_version'):#x}]
        test eax, eax
        jz zs_nowine
        call eax
        test eax, eax
        jz zs_nowine
        mov edi, eax
        {lea_w('ebp', 's_wine')}
    zs_nowine:
        mov dword ptr [esi + {S_OSV:#x}], 0x114
        mov eax, dword ptr [esi + {F('RtlGetVersion'):#x}]
        test eax, eax
        jz zs_noosv
        lea ecx, [esi + {S_OSV:#x}]
        push ecx
        call eax
    zs_noosv:
        push edi
        push ebp
        push dword ptr [esi + {S_OSV + 0xC:#x}]
        push dword ptr [esi + {S_OSV + 8:#x}]
        push dword ptr [esi + {S_OSV + 4:#x}]
        push {ID['WINVER']}
        call {{zlog}}
        add esp, 24

        mov eax, dword ptr [esi + {F('RegOpenKeyExA'):#x}]
        test eax, eax
        jz zs_noreg
        lea ecx, [esi + {S_HKEY:#x}]
        push ecx
        mov ecx, 0x20019
        push ecx
        push 0
        {lea_w('ecx', 's_videokey')}
        push ecx
        mov ecx, 0x80000001
        push ecx
        call eax
        test eax, eax
        jz zs_noreg
        mov dword ptr [esi + {S_HKEY:#x}], 0
    zs_noreg:
        {lea_w('edx', 's_rv_cnc')}
        call {{regdw}}
        push eax
        {lea_w('edx', 's_rv_zoom')}
        call {{regdw}}
        push eax
        {lea_w('edx', 's_rv_ars')}
        call {{regdw}}
        push eax
        {lea_w('edx', 's_rv_h')}
        call {{regdw}}
        push eax
        {lea_w('edx', 's_rv_w')}
        call {{regdw}}
        push eax
        {lea_w('edx', 's_rv_mode')}
        call {{regdw}}
        push eax
        push {ID['VIDEO']}
        call {{zlog}}
        add esp, 28
        mov eax, dword ptr [esi + {S_HKEY:#x}]
        test eax, eax
        jz zs_regdone
        mov ecx, dword ptr [esi + {F('RegCloseKey'):#x}]
        test ecx, ecx
        jz zs_regdone
        push eax
        call ecx
    zs_regdone:

        {lea_w('eax', 's_ddraw')}
        push eax
        call dword ptr [esi + {F('GetModuleHandleA'):#x}]
        {lea_w('edx', 's_dd_none')}
        test eax, eax
        jz zs_ddlog
        mov ecx, 260
        push ecx
        lea ecx, [esi + {S_TMP1:#x}]
        push ecx
        push eax
        call dword ptr [esi + {F('GetModuleFileNameA'):#x}]
        {lea_w('edx', 's_dd_game')}
        lea ecx, [esi + {S_DIR:#x}]
        lea edi, [esi + {S_TMP1:#x}]
        cmp byte ptr [ecx], 0
        je zs_ddsys
    zs_pc:
        mov al, byte ptr [ecx]
        test al, al
        jz zs_ddlog
        mov ah, byte ptr [edi]
        or ax, 0x2020
        cmp al, ah
        jne zs_ddsys
        inc ecx
        inc edi
        jmp zs_pc
    zs_ddsys:
        {lea_w('edx', 's_dd_sys')}
    zs_ddlog:
        push edx
        push {ID['DDRAW']}
        call {{zlog}}
        add esp, 8

        mov eax, dword ptr [esi + {F('GetCommandLineA'):#x}]
        test eax, eax
        jz zs_nocmd
        call eax
        test eax, eax
        jz zs_nocmd
        cmp byte ptr [eax], 0x22
        jne zs_bare
        inc eax
    zs_q:
        mov cl, byte ptr [eax]
        test cl, cl
        jz zs_nocmd
        inc eax
        cmp cl, 0x22
        jne zs_q
        jmp zs_sp
    zs_bare:
        mov cl, byte ptr [eax]
        test cl, cl
        jz zs_nocmd
        cmp cl, 0x20
        je zs_sp
        inc eax
        jmp zs_bare
    zs_sp:
        cmp byte ptr [eax], 0x20
        jne zs_arg
        inc eax
        jmp zs_sp
    zs_arg:
        cmp byte ptr [eax], 0
        je zs_nocmd
        lea edi, [esi + {S_TMP2:#x}]
        xor ecx, ecx
    zs_cp:
        mov dl, byte ptr [eax]
        test dl, dl
        jz zs_cpend
        inc eax
        cmp dl, 0x22
        je zs_cp
        mov byte ptr [edi + ecx], dl
        inc ecx
        cmp ecx, 250
        jb zs_cp
    zs_cpend:
        mov byte ptr [edi + ecx], 0
        push edi
        push {ID['CMDLINE']}
        call {{zlog_path}}
        add esp, 8
    zs_nocmd:

        mov eax, dword ptr [esi + {F('AddVectoredExceptionHandler'):#x}]
        test eax, eax
        jz zs_out
        lea ecx, [ebx + {{veh}}]
        push ecx
        push 1
        call eax
        mov dword ptr [esi + {S_VEHH:#x}], eax
    zs_out:
        popad
        ret 4
    """))

    # okread(eax = pointer, ecx = length) -> ZF = 1 when readable; clobbers eax, ecx, edx
    P.append(("okread", f"""
        test eax, eax
        jz or_bad
        mov edx, dword ptr [esi + {F('IsBadReadPtr'):#x}]
        test edx, edx
        jz or_bad
        push ecx
        push eax
        call edx
        test eax, eax
        ret
    or_bad:
        or eax, 1
        ret
    """))

    # pstr2c(eax = ShortString, edx = destination): at most 63 characters, NUL-terminated
    P.append(("pstr2c", """
        push esi
        push edi
        movzx ecx, byte ptr [eax]
        cmp ecx, 63
        jbe p_ok
        mov ecx, 63
    p_ok:
        lea esi, [eax + 1]
        mov edi, edx
        rep movsb
        mov byte ptr [edi], 0
        pop edi
        pop esi
        ret
    """))

    # the vectored exception handler
    P.append(("veh", f"""
        pushad
        call {{state}}
        jz v_out
        cmp dword ptr [esi + {S_ACTIVE:#x}], 0
        je v_out
        mov eax, 1
        xchg eax, dword ptr [esi + {S_VEHLOCK:#x}]
        test eax, eax
        jnz v_out
        mov eax, dword ptr [esp + 0x24]
        mov edi, dword ptr [eax]
        mov edx, dword ptr [edi]
        cmp edx, 0x0eedfade
        je v_delphi
        cmp edx, 0xc0000000
        jb v_unlock
        cmp edx, 0xc00000fd
        je v_unlock
        mov ebp, dword ptr [edi + 0xc]
        jmp v_count
    v_delphi:
        cmp dword ptr [edi + 0x10], 2
        jb v_unlock
        mov ebp, dword ptr [edi + 0x14]
    v_count:
        inc dword ptr [esi + {S_EXCCOUNT:#x}]
        xor ecx, ecx
    v_find:
        cmp ecx, dword ptr [esi + {S_NSEEN:#x}]
        jae v_new
        cmp dword ptr [esi + ecx*8 + {S_SEEN:#x}], ebp
        je v_found
        inc ecx
        jmp v_find
    v_found:
        inc dword ptr [esi + ecx*8 + {S_SEEN + 4:#x}]
        cmp dword ptr [esi + ecx*8 + {S_SEEN + 4:#x}], 2
        ja v_unlock
        jmp v_cap
    v_new:
        cmp ecx, 64
        jae v_cap
        mov dword ptr [esi + ecx*8 + {S_SEEN:#x}], ebp
        mov dword ptr [esi + ecx*8 + {S_SEEN + 4:#x}], 1
        inc dword ptr [esi + {S_NSEEN:#x}]
    v_cap:
        mov eax, dword ptr [esi + {S_EXCLINES:#x}]
        inc dword ptr [esi + {S_EXCLINES:#x}]
        cmp eax, 200
        ja v_unlock
        jb v_mod
        push {ID['EXC_LIMIT']}
        call {{zlog}}
        add esp, 4
        jmp v_unlock
    v_mod:
        mov word ptr [esi + {S_MOD:#x}], 0x3f
        lea eax, [esi + {S_MOD:#x}]
        mov dword ptr [esi + {S_VNAME:#x}], eax
        mov dword ptr [esi + {S_VOFF:#x}], ebp
        mov eax, dword ptr [esi + {F('VirtualQuery'):#x}]
        test eax, eax
        jz v_text
        push 28
        lea ecx, [esi + {S_MBI:#x}]
        push ecx
        push ebp
        call eax
        test eax, eax
        jz v_text
        mov eax, dword ptr [esi + {S_MBI + 4:#x}]
        test eax, eax
        jz v_text
        push eax
        mov ecx, 260
        push ecx
        lea ecx, [esi + {S_MOD:#x}]
        push ecx
        push eax
        call dword ptr [esi + {F('GetModuleFileNameA'):#x}]
        pop ecx
        test eax, eax
        jnz v_named
        mov word ptr [esi + {S_MOD:#x}], 0x3f
        jmp v_text
    v_named:
        sub dword ptr [esi + {S_VOFF:#x}], ecx
        lea edx, [esi + {S_MOD:#x}]
    v_bn:
        mov al, byte ptr [edx]
        test al, al
        jz v_text
        inc edx
        cmp al, 0x5c
        jne v_bn
        mov dword ptr [esi + {S_VNAME:#x}], edx
        jmp v_bn
    v_text:
        cmp dword ptr [edi], 0x0eedfade
        je v_dtext
        push dword ptr [edi + 0x18]
        push dword ptr [edi + 0x14]
        push dword ptr [esi + {S_VOFF:#x}]
        push dword ptr [esi + {S_VNAME:#x}]
        push dword ptr [edi]
        push {ID['EXC_OS']}
        call {{zlog}}
        add esp, 24
        jmp v_unlock
    v_dtext:
        mov byte ptr [esi + {S_VCLS:#x}], 0
        mov byte ptr [esi + {S_MSG:#x}], 0
        mov ebp, dword ptr [edi + 0x18]
        mov eax, ebp
        mov ecx, 8
        call {{okread}}
        jnz v_dline
        mov ecx, dword ptr [ebp]
        push ecx
        lea eax, [ecx - 0x40]
        mov ecx, 0x44
        call {{okread}}
        pop ecx
        jnz v_msg
        cmp dword ptr [ecx - 0x40], ecx
        jne v_msg
        mov eax, dword ptr [ecx - 0x20]
        push eax
        mov ecx, 32
        call {{okread}}
        pop eax
        jnz v_msg
        lea edx, [esi + {S_VCLS:#x}]
        call {{pstr2c}}
    v_msg:
        mov eax, dword ptr [ebp + 4]
        test eax, eax
        jz v_dline
        push eax
        sub eax, 4
        mov ecx, 4
        call {{okread}}
        pop eax
        jnz v_dline
        mov ecx, dword ptr [eax - 4]
        cmp ecx, 200
        jbe v_ml
        mov ecx, 200
    v_ml:
        push eax
        push ecx
        call {{okread}}
        pop ecx
        pop eax
        jnz v_dline
        push esi
        push edi
        lea edi, [esi + {S_MSG:#x}]
        mov esi, eax
        rep movsb
        mov byte ptr [edi], 0
        pop edi
        pop esi
    v_dline:
        push dword ptr [esi + {S_VOFF:#x}]
        push dword ptr [esi + {S_VNAME:#x}]
        lea eax, [esi + {S_MSG:#x}]
        push eax
        lea eax, [esi + {S_VCLS:#x}]
        push eax
        push {ID['EXC_DELPHI']}
        call {{zlog}}
        add esp, 20
    v_unlock:
        mov dword ptr [esi + {S_VEHLOCK:#x}], 0
    v_out:
        popad
        xor eax, eax
        ret 4
    """))

    # pobj(edx = player index) -> eax = TPlayer or 0; ebx = delta; clobbers ecx
    P.append(("pobj", f"""
        xor eax, eax
        mov ecx, dword ptr [ebx + {MAP_VAR:#x}]
        test ecx, ecx
        jz po_r
        mov eax, dword ptr [ecx + 0x140]
        test eax, eax
        jz po_r
        call {GETPLAYERS:#x}
    po_r:
        ret
    """))

    # pname(eax = TPlayer or 0) -> eax = name (never nil); ebx = delta; clobbers ecx
    P.append(("pname", f"""
        test eax, eax
        jz pn_e
        mov ecx, dword ptr [eax + 0xd4]
        test ecx, ecx
        jz pn_own
        mov ecx, dword ptr [ecx + 0x60]
        test ecx, ecx
        jnz pn_r
    pn_own:
        mov ecx, dword ptr [eax + 0x4c]
        test ecx, ecx
        jnz pn_r
    pn_e:
        lea ecx, [ebx + {A['s_empty']:#x}]
    pn_r:
        mov eax, ecx
        ret
    """))
    return P


# hooks: (name, site, vanilla bytes, function range for the interior scan, body)
#   the body runs between pushad / mov ebp,esp / call state / jz h_out and h_out: popad;
#   [ebp+0x1C] EAX, [ebp+0x18] ECX, [ebp+0x14] EDX, [ebp+0x10] EBX, [ebp+4] ESI, [ebp] EDI,
#   [ebp+0x20] the hooked routine's return address (entry hooks only).  ebx = delta, esi = state.
def W(reg, key):
    return "lea %s, [ebx + %#x]" % (reg, A[key])


DLL_HOOKS = [
    ("h_validate", 0x55758750, "558bec6a006a00", (0x55758750, 0x55758AA8), f"""
        mov edi, dword ptr [ebx + {MAP_VAR:#x}]
        test edi, edi
        jz h_out
        movsx edx, byte ptr [edi + 0xa4]
        call {{pobj}}
        test eax, eax
        jz h_out
        mov dword ptr [esi + {S_T0:#x}], eax
        mov ecx, dword ptr [eax + 0xa0]
        test ecx, ecx
        jz h_out
        movzx edx, byte ptr [ecx + 8]
        mov dword ptr [esi + {S_T1:#x}], edx
        mov ecx, dword ptr [ecx + 0xc]
        test ecx, ecx
        jz h_out
        mov dword ptr [esi + {S_T2:#x}], ecx
        mov eax, dword ptr [ebx + {ENGINE_VAR:#x}]
        test eax, eax
        jz h_out
        mov eax, dword ptr [eax + 0x74]
        test eax, eax
        jz h_out
        mov dword ptr [esi + {S_T3:#x}], eax
        mov edx, ecx
        call {FINDEMAILGAME:#x}
        push eax
        mov eax, dword ptr [esi + {S_T3:#x}]
        mov edx, dword ptr [esi + {S_T2:#x}]
        call {EMAILRESTARTED:#x}
        movzx eax, al
        pop ecx
        test ecx, ecx
        jnz h1_known
        {W('edx', 's_path_first')}
        test eax, eax
        jz h1_word
        {W('edx', 's_path_first_rs')}
        jmp h1_word
    h1_known:
        {W('edx', 's_path_rs_dialog')}
        test eax, eax
        jnz h1_word
        mov eax, dword ptr [esi + {S_T1:#x}]
        and eax, 5
        cmp eax, 4
        {W('edx', 's_path_sent')}
        je h1_word
        {W('edx', 's_path_normal')}
    h1_word:
        push edx
        push dword ptr [esi + {S_T1:#x}]
        movsx eax, byte ptr [edi + 0xa5]
        push eax
        mov eax, dword ptr [esi + {S_T0:#x}]
        call {{pname}}
        push eax
        movsx eax, byte ptr [edi + 0xa4]
        push eax
        push dword ptr [edi + 0x174]
        mov eax, dword ptr [esi + {S_T2:#x}]
        push dword ptr [eax + 0xc]
        mov eax, dword ptr [edi + 0xe4]
        test eax, eax
        jnz h1_name
        {W('eax', 's_empty')}
    h1_name:
        push eax
        push {ID['PBEM']}
        call {{zlog}}
        add esp, 36
    """),
    ("h_restart_answer", 0x557586A4, "538bd8807a2603", (0x557586A4, 0x557586E8), f"""
        mov edx, dword ptr [ebp + 0x14]
        {W('ecx', 's_ans_exit')}
        cmp byte ptr [edx + 0x26], 3
        jne h2_w
        {W('ecx', 's_ans_continue')}
    h2_w:
        push ecx
        push {ID['RESTART_ANSWER']}
        call {{zlog}}
        add esp, 8
    """),
    ("h_turndone_answer", 0x557586E8, "538bd8807a2603", (0x557586E8, 0x55758750), f"""
        mov edx, dword ptr [ebp + 0x14]
        {W('ecx', 's_ans_exit')}
        cmp byte ptr [edx + 0x26], 3
        jne h3_w
        {W('ecx', 's_ans_continue')}
    h3_w:
        push ecx
        push {ID['TURNDONE_ANSWER']}
        call {{zlog}}
        add esp, 8
    """),
    ("h_newturn", 0x557553C4, "558bec83c4c0", (0x557553C4, 0x5575573C), f"""
        mov edi, dword ptr [ebx + {MAP_VAR:#x}]
        test edi, edi
        jz h_out
        movsx edx, byte ptr [ebp + 0x14]
        mov dword ptr [esi + {S_T0:#x}], edx
        call {{pobj}}
        test eax, eax
        jz h_out
        movsx ecx, byte ptr [edi + 0xa5]
        push ecx
        {W('ecx', 's_empty')}
        cmp byte ptr [eax + 0x45], 1
        je h4_in
        {W('ecx', 's_out')}
    h4_in:
        push ecx
        {W('ecx', 's_human')}
        cmp byte ptr [eax + 0xa7], 0
        je h4_t
        {W('ecx', 's_computer')}
    h4_t:
        push ecx
        call {{pname}}
        push eax
        push dword ptr [esi + {S_T0:#x}]
        push dword ptr [edi + 0x174]
        push {ID['TURN_START']}
        call {{zlog}}
        add esp, 28
    """),
    ("h_endturn", 0x5575530C, "5356575583c4c4", (0x5575530C, 0x557553C4), f"""
        mov edi, dword ptr [ebx + {MAP_VAR:#x}]
        test edi, edi
        jz h_out
        movsx edx, byte ptr [ebp + 0x14]
        mov dword ptr [esi + {S_T0:#x}], edx
        call {{pobj}}
        test eax, eax
        jz h_out
        movsx ecx, byte ptr [edi + 0xa5]
        push ecx
        {W('ecx', 's_empty')}
        cmp byte ptr [eax + 0x45], 1
        je h5_in
        {W('ecx', 's_out2')}
    h5_in:
        push ecx
        call {{pname}}
        push eax
        push dword ptr [esi + {S_T0:#x}]
        push dword ptr [edi + 0x174]
        push {ID['TURN_END']}
        call {{zlog}}
        add esp, 24
    """),
    ("h_createcombat", 0x55778714, "5356578bf2", (0x55778714, 0x557787D4), f"""
        mov edi, dword ptr [ebp + 0x1c]
        {W('ecx', 's_empty')}
        cmp dword ptr [edi + 0x120], 0
        je h6_a
        {W('ecx', 's_b_already')}
    h6_a:
        push ecx
        movsx eax, byte ptr [edi + 0xa5]
        push eax
        movsx eax, byte ptr [edi + 0xa4]
        push eax
        push dword ptr [edi + 0x174]
        mov edx, dword ptr [ebp + 0x14]
        push edx
        {W('ecx', 's_b_other')}
        cmp edx, 0x220110
        jne h6_b
        {W('ecx', 's_b_manual')}
        jmp h6_w
    h6_b:
        cmp edx, 0x202b0
        jne h6_w
        {W('ecx', 's_b_auto')}
    h6_w:
        push ecx
        push {ID['BATTLE_START']}
        call {{zlog}}
        add esp, 28
    """),
    ("h_destroycombat", 0x55778A1D, "8b8620010000", (0x557787F8, 0x55778A60), f"""
        mov edi, dword ptr [ebp + 4]
        mov ecx, dword ptr [edi + 0x120]
        test ecx, ecx
        jz h_out
        push dword ptr [ecx + 8]
        movzx eax, byte ptr [ecx + 0x14]
        push eax
        {W('edx', 's_r_drawn')}
        cmp eax, 3
        jne h7_w6
        {W('edx', 's_r_won')}
    h7_w6:
        cmp eax, 6
        jne h7_a
        {W('edx', 's_r_walk')}
    h7_a:
        cmp eax, 4
        jne h7_b
        {W('edx', 's_r_lost')}
    h7_b:
        cmp eax, 2
        jne h7_c
        {W('edx', 's_r_nodmg')}
    h7_c:
        cmp eax, 8
        jne h7_w
        {W('edx', 's_r_nobreach')}
    h7_w:
        push edx
        push {ID['BATTLE_END']}
        call {{zlog}}
        add esp, 16
    """),
    ("h_setgameover", 0x55751848, "558bec83c4d0", (0x55751848, 0x55751B38), f"""
        mov edi, dword ptr [ebx + {MAP_VAR:#x}]
        test edi, edi
        jz h_out
        movsx eax, byte ptr [edi + 0xa5]
        push eax
        movsx eax, byte ptr [edi + 0xa4]
        push eax
        movzx eax, byte ptr [ebp + 0x14]
        push eax
        mov eax, dword ptr [ebp + 0x1c]
        movzx ecx, byte ptr [eax + 0x44]
        push ecx
        call {{pname}}
        push eax
        mov eax, dword ptr [ebp + 0x1c]
        movsx ecx, byte ptr [eax + 0xa6]
        push ecx
        push {ID['GAMEOVER_STATUS']}
        call {{zlog}}
        add esp, 28
    """),
    ("h_execgameover", 0x5577669C, "53565783c4f4", (0x5577669C, 0x55776774), f"""
        mov edi, dword ptr [ebp + 0x1c]
        mov edx, dword ptr [ebp + 0x14]
        movsx eax, byte ptr [edx + 0x10]
        mov dword ptr [esi + {S_T0:#x}], eax
        movsx eax, byte ptr [edi + 0xa4]
        push eax
        movsx ecx, byte ptr [edi + 0xa5]
        push ecx
        mov eax, dword ptr [edi + 0x1c8]
        push eax
        {W('edx', 's_v_parked')}
        test eax, eax
        jnz h9_w
        {W('edx', 's_v_queued')}
        cmp ecx, dword ptr [esi + {S_T0:#x}]
        je h9_w
        {W('edx', 's_v_unseated')}
    h9_w:
        push edx
        mov edx, dword ptr [esi + {S_T0:#x}]
        call {{pobj}}
        call {{pname}}
        push eax
        push dword ptr [esi + {S_T0:#x}]
        push {ID['DEFEAT_ENTRY']}
        call {{zlog}}
        add esp, 28
    """),
    ("h_unlockgameover", 0x55776774, "5356578bf8", (0x55776774, 0x55776830), f"""
        mov edi, dword ptr [ebp + 0x1c]
        mov eax, dword ptr [edi + 0x1cc]
        test eax, eax
        jz h_out
        mov eax, dword ptr [eax + 8]
        test eax, eax
        jz h_out
        mov eax, dword ptr [eax + 8]
        test eax, eax
        jz h_out
        movsx ecx, byte ptr [edi + 0xa5]
        push ecx
        push eax
        mov eax, dword ptr [edi + 0x1c8]
        lea ecx, [eax - 1]
        push ecx
        push eax
        push {ID['UNLOCK']}
        call {{zlog}}
        add esp, 20
    """),
    ("h_goeh", 0x55776690, "8b8044020000", (0x55776690, 0x5577669C), f"""
        movsx edx, byte ptr [ebp + 0x14]
        mov dword ptr [esi + {S_T0:#x}], edx
        mov eax, dword ptr [ebp + 0x20]
        sub eax, ebx
        push eax
        call {{pobj}}
        mov dword ptr [esi + {S_T1:#x}], eax
        test eax, eax
        jz h11_nop
        movzx ecx, byte ptr [eax + 0x45]
        push ecx
        movzx ecx, byte ptr [eax + 0x44]
        push ecx
        jmp h11_n
    h11_nop:
        or eax, -1
        push eax
        push eax
    h11_n:
        mov eax, dword ptr [esi + {S_T1:#x}]
        call {{pname}}
        push eax
        push dword ptr [esi + {S_T0:#x}]
        push {ID['GOEH']}
        call {{zlog}}
        add esp, 24
    """),
    ("h_nextevent", 0x5577650E, "8bf08bfcb904000000", (0x557764E4, 0x5577653C), f"""
        mov eax, dword ptr [ebp + 0x1c]
        test eax, eax
        jz h_out
        mov ecx, dword ptr [eax]
        test ecx, ecx
        jz h_out
        mov dword ptr [esi + {S_T0:#x}], ecx
        mov edi, dword ptr [ebp + 0x10]
        mov eax, dword ptr [edi + 0x1d4]
        mov eax, dword ptr [eax + 4]
        push dword ptr [eax + 8]
        mov eax, dword ptr [ecx]
        push eax
        mov eax, dword ptr [eax - 0x20]
        lea edx, [esi + {S_CLS:#x}]
        call {{pstr2c}}
        pop eax
        lea ecx, [ebx + {VMT_GAMEOVER:#x}]
        cmp eax, ecx
        jne h12_plain
        mov ecx, dword ptr [esi + {S_T0:#x}]
        movsx eax, byte ptr [ecx + 0x10]
        push eax
        lea eax, [esi + {S_CLS:#x}]
        push eax
        push {ID['EVENT_SHOWN_GO']}
        call {{zlog}}
        add esp, 16
        jmp h_out
    h12_plain:
        lea eax, [esi + {S_CLS:#x}]
        push eax
        push {ID['EVENT_SHOWN']}
        call {{zlog}}
        add esp, 12
    """),
    ("h_eventdone", 0x55776580, "53565783c4f0", (0x55776580, 0x55776604), f"""
        mov eax, dword ptr [ebp + 0x14]
        test eax, eax
        jz h_out
        mov eax, dword ptr [eax]
        mov eax, dword ptr [eax - 0x20]
        lea edx, [esi + {S_CLS:#x}]
        call {{pstr2c}}
        lea eax, [esi + {S_CLS:#x}]
        push eax
        push {ID['EVENT_DONE']}
        call {{zlog}}
        add esp, 8
    """),
    ("h_exitgame", 0x55776410, "558bec5356", (0x55776410, 0x55776474), f"""
        movzx eax, byte ptr [ebp + 0x14]
        push eax
        push {ID['EXITGAME']}
        call {{zlog}}
        add esp, 8
    """),
]


def dll_hook_src(site, vanilla_hex, body):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    van = bytes.fromhex(vanilla_hex)
    replay = "\n".join("        %s %s" % (i.mnemonic, i.op_str)
                       for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(van, site))
    return f"""
        pushad
        mov ebp, esp
        call {{state}}
        jz h_out
{body}
    h_out:
        popad
{replay}
        jmp {site + len(van):#x}
    """


def assemble(pieces, base, extra=None):
    """Lay pieces out from base, 16-aligned, iterating until every address is stable."""
    addr = dict(extra or {})
    names = [n for n, _s in pieces]
    for n in names:
        addr.setdefault(n, base)
    blobs = {}
    for _round in range(8):
        va, changed = base, False
        for n, src in pieces:
            va = (va + 15) & ~15
            if addr[n] != va:
                addr[n], changed = va, True
            blobs[n] = ap.asm(src.format(**{k: "%#x" % v for k, v in addr.items()}), va)
            va += len(blobs[n])
        if not changed:
            return [(n, addr[n], blobs[n]) for n in names], addr, va
    sys.exit("ABORT: cave layout did not settle")


def build_dll():
    pieces = dll_pieces()
    hooks_src = [(n, dll_hook_src(site, van, body)) for n, site, van, _fr, body in DLL_HOOKS]
    code_base = (DATA_VA + len(DATA) + 15) & ~15
    caves, addr, end = assemble(pieces + hooks_src, code_base)
    if end > DLL_SLOT[1]:
        sys.exit("ABORT: DLL caves end at %08X, past the slot" % end)
    entries = b""
    for e, target in ((E_ZLOG, "zlog"), (E_ZPATH, "zlog_path"), (E_ZSTART, "zstart"),
                      (E_ZEND, "zend")):
        entries += ap.jmp_to(e, addr[target], 5)
    out = [("entries", E_ZLOG, entries), ("data", DATA_VA, DATA)] + caves
    hooks, interior = [], []
    for n, site, van, (flo, fhi), _body in DLL_HOOKS:
        v = bytes.fromhex(van)
        hooks.append((site, v, ap.jmp_to(site, addr[n], len(v))))
        interior.append((site, site + len(v), flo, fhi))
    return out, hooks, interior, addr


# ------------------------------------------------------------------------------------------
# AoWz.exe stubs
# ------------------------------------------------------------------------------------------
def dllcall(entry):
    return f"""
        mov eax, dword ptr [{EXE_MAPVAR_IAT:#x}]
        add eax, {entry - MAP_VAR}
        call eax"""


FS_ACTIVE = f"""
        xor esi, esi
        xor edi, edi
        mov eax, dword ptr [{EXE_MAINFORM:#x}]
        mov eax, dword ptr [eax]
        test eax, eax
        jz {{L}}_args
        mov esi, dword ptr [eax + 0x1e4]
        mov ecx, dword ptr [eax + 0x1dc]
        test ecx, ecx
        jz {{L}}_args
        cmp esi, dword ptr [ecx + 0x1a8]
        jne {{L}}_args
        inc edi
    {{L}}_args:"""

EXE_CAVES = [
    # (name, site, vanilla, kind, source); kind "call" = the site is a call whose rel32 moves here
    ("x_start", 0x004599D7, "e8707dfaff", "call", f"""
        call 0x40174c
        pushad
        push dword ptr [{EXE_GMH_IAT:#x}]
        {dllcall(E_ZSTART)}
        popad
        ret
    """),
    ("x_defeat", 0x0044F0C1, "e832a1fdff", "call", f"""
        pushad
        mov eax, dword ptr [{EXE_MAPVAR_IAT:#x}]
        mov eax, dword ptr [eax]
        test eax, eax
        jz x2_out
        movsx ecx, byte ptr [eax + 0xa5]
        push ecx
        movsx ecx, byte ptr [edx + 0x10]
        push ecx
        push {ID['DISPATCH_DEFEAT']}
        {dllcall(E_ZLOG)}
        add esp, 12
    x2_out:
        popad
        jmp 0x4291f8
    """),
    ("x_notice", 0x0044F0DA, "e8619ffeff", "call", f"""
        pushad
        mov eax, dword ptr [{EXE_MAPVAR_IAT:#x}]
        mov eax, dword ptr [eax]
        test eax, eax
        jz x3_out
        movsx ecx, byte ptr [eax + 0xa5]
        push ecx
        movsx ecx, byte ptr [edx + 0x10]
        push ecx
        push {ID['DISPATCH_NOTICE']}
        {dllcall(E_ZLOG)}
        add esp, 12
    x3_out:
        popad
        jmp 0x439040
    """),
    ("x_dapply", 0x0040B390, "538bd880bb9100000000", "jmp", f"""
        cmp byte ptr [eax + 0x91], 0
        je x4_go
        pushad
        mov ebx, eax
        {FS_ACTIVE.format(L='x4')}
        push dword ptr [ebx + 0xa0]
        push dword ptr [ebx + 0x9c]
        push dword ptr [ebx + 0x98]
        push dword ptr [ebx + 0x94]
        xor eax, eax
        xor ecx, ecx
        test esi, esi
        jz x4_cur
        mov eax, dword ptr [esi + 0x64]
        mov ecx, dword ptr [esi + 0x60]
    x4_cur:
        push eax
        push ecx
        push edi
        movzx eax, byte ptr [ebx + 0x90]
        push eax
        push {ID['DISPLAY_APPLY']}
        {dllcall(E_ZLOG)}
        add esp, 36
        popad
    x4_go:
        push ebx
        mov ebx, eax
        cmp byte ptr [ebx + 0x91], 0
        jmp 0x40b39a
    """),
    ("x_ddone", 0x0040B5A2, "c68391000000", "jmp7", f"""
        pushad
        {FS_ACTIVE.format(L='x5')}
        xor eax, eax
        xor ecx, ecx
        test esi, esi
        jz x5_cur
        mov eax, dword ptr [esi + 0x64]
        mov ecx, dword ptr [esi + 0x60]
    x5_cur:
        push eax
        push ecx
        push edi
        push {ID['DISPLAY_DONE']}
        {dllcall(E_ZLOG)}
        add esp, 16
        popad
        mov byte ptr [ebx + 0x91], 0
        jmp 0x40b5a9
    """),
    ("x_endmenu", 0x004276B0, "558bec6a006a00", "jmp", f"""
        pushad
        mov eax, dword ptr [edx + 0x200]
        push eax
        cmp eax, 3
        jb x6_k
        mov eax, 3
    x6_k:
        add eax, {ID['MENU0']}
        push eax
        {dllcall(E_ZLOG)}
        add esp, 8
        popad
        push ebp
        mov ebp, esp
        push 0
        push 0
        jmp 0x4276b7
    """),
    ("x_loadfile", 0x0041FA60, "558bec6a006a00", "jmp", f"""
        pushad
        push edx
        push {ID['LOADFILE']}
        {dllcall(E_ZPATH)}
        add esp, 8
        popad
        push ebp
        mov ebp, esp
        push 0
        push 0
        jmp 0x41fa67
    """),
    ("x_mainend", 0x00459FB4, "85f6740656", "jmp", f"""
        pushad
        {dllcall(E_ZEND)}
        popad
        test esi, esi
        je 0x459fbe
        push esi
        jmp 0x459fb9
    """),
]
# function ranges for the exe's interior-jump scan (linear sweep from a known boundary)
EXE_SCAN = {0x0040B390: (0x0040B028, 0x0040B5AC), 0x0040B5A2: (0x0040B028, 0x0040B5AC),
            0x004276B0: (0x004276B0, 0x00427788), 0x0041FA60: (0x0041FA60, 0x0041FC04),
            0x00459FB4: (0x00459969, 0x00459FE7)}


def build_exe():
    caves, va = [], EXE_SLOT[0]
    hooks = []
    for name, site, van, kind, src in EXE_CAVES:
        va = (va + 15) & ~15
        blob = ap.asm(src, va)
        caves.append((name, va, blob))
        v = bytes.fromhex(van)
        if kind == "call":
            new = b"\xE8" + struct.pack("<i", va - (site + 5))
        else:
            new = ap.jmp_to(site, va, len(v))
        hooks.append((site, v, new))
        va += len(blob)
    if va > EXE_SLOT[1]:
        sys.exit("ABORT: exe caves end at %08X, past the slot" % va)
    return caves, hooks


# ------------------------------------------------------------------------------------------
# static checks
# ------------------------------------------------------------------------------------------
def check_blobs(caves, pic):
    """No push imm8 of a value >= 0x80 (the keystone trap), and in the DLL no absolute memory
    operand and no absolute indirect call/jmp: everything goes through a base register."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from capstone.x86 import X86_OP_MEM
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    bad = []
    for name, va, blob in caves:
        if name in ("entries", "data"):
            continue
        end = va
        for ins in md.disasm(blob, va):
            end = ins.address + ins.size
            if ins.bytes[0] == 0x6A and ins.bytes[1] >= 0x80:
                bad.append("%s %08X push imm8 %02X" % (name, ins.address, ins.bytes[1]))
            if pic:
                for op in ins.operands:
                    if op.type == X86_OP_MEM and op.mem.base == 0 and op.mem.index == 0:
                        bad.append("%s %08X absolute operand: %s %s"
                                   % (name, ins.address, ins.mnemonic, ins.op_str))
        if end != va + len(blob):
            bad.append("%s does not disassemble to its end (%08X of %08X)"
                       % (name, end, va + len(blob)))
    if bad:
        sys.exit("ABORT:\n  " + "\n  ".join(bad))


def check_exe_interior(hooks):
    """No rel32 call/jmp in CODE and no branch inside the enclosing routine lands strictly inside
    a hook's displaced bytes."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    path = os.path.join(xp.GAME, xp.zigexe.GAME_EXE)
    d = open(path, "rb").read()
    e, secs = xp.sections(d)
    vsize, vaddr, rsize, raw = secs[0]
    code = d[raw:raw + min(vsize, rsize)]
    bad = []
    for site, van, _new in hooks:
        if len(van) <= 5 and van[0] == 0xE8:
            continue
        lo, hi = site, site + len(van)
        for i in range(len(code) - 5):
            if code[i] in (0xE8, 0xE9):
                src = xp.BASE + vaddr + i
                t = src + 5 + struct.unpack_from("<i", code, i + 1)[0]
                if lo < t < hi and not (lo <= src < hi):
                    bad.append("%08X -> %08X" % (src, t))
        flo, fhi = EXE_SCAN[site]
        o = xp.va2off(d, flo)
        for ins in Cs(CS_ARCH_X86, CS_MODE_32).disasm(d[o:o + fhi - flo], flo):
            if lo <= ins.address < hi:
                continue
            if ins.mnemonic.startswith("j") or ins.mnemonic == "call":
                try:
                    t = int(ins.op_str, 16)
                except ValueError:
                    continue
                if lo < t < hi:
                    bad.append("%08X -> %08X" % (ins.address, t))
    print("  exe: jumps into a hook's interior: %s" % (", ".join(bad) or "none"))
    if bad:
        sys.exit("ABORT: a branch lands inside an exe hook")


def check_vanilla_assumptions():
    d = open(ap.TARGET, "rb").read()
    o = ap.va2off(d, TURNDONE_CONSTS)
    if d[o:o + 8] != bytes.fromhex("0500000004000000"):
        sys.exit("ABORT: ValidateLoadedMap's turn-done constants moved")
    o = ap.va2off(d, VMT_GAMEOVER)
    if struct.unpack_from("<I", d, o - 0x40)[0] != VMT_GAMEOVER:
        sys.exit("ABORT: TGameOverEventLog's VMT is not at %08X" % VMT_GAMEOVER)


def check_bss_free(dcaves):
    """G_STATE's 8 bytes are referenced by nothing outside this script's caves, in any binary."""
    lo, hi = DLL_SLOT
    hits = []
    for f in ("AoWEPACK.dpl", "AoWTCPCK.dpl", "aowInt.dpl", xp.zigexe.GAME_EXE):
        d = open(os.path.join(xp.GAME, f), "rb").read()
        for v in range(G_STATE - 3, G_STATE + 8):
            needle, start = struct.pack("<I", v), 0
            while True:
                i = d.find(needle, start)
                if i < 0:
                    break
                start = i + 1
                if f == "AoWEPACK.dpl":
                    try:
                        va = ap.IMAGE_BASE + next(vaddr + (i - raw)
                                                  for _vs, vaddr, rs, raw in ap.sections(d)[1]
                                                  if raw <= i < raw + rs)
                    except StopIteration:
                        va = 0
                    if lo <= va < hi:
                        continue
                hits.append("%s file+%X (%08X)" % (f, i, v))
    print("  BSS %08X..%08X referenced elsewhere: %s" % (G_STATE, G_STATE + 8,
                                                       ", ".join(hits) or "no"))
    if hits:
        sys.exit("ABORT: the BSS pointer is not free")


# ------------------------------------------------------------------------------------------
def refuse_running():
    """Replaces the helpers' kill: never stop a game; refuse while one runs from the target."""
    if os.name == "nt":
        return ap.__dict__["_orig_kill"]()
    live = []
    for n in ap.AOW_PROCS:
        for pid, scratch in ap._linux_aow_pids(n + ".exe"):
            try:
                cwd = os.readlink("/proc/%d/cwd" % pid)
            except OSError:
                cwd = ""
            if not scratch and os.path.realpath(cwd) == os.path.realpath(xp.GAME):
                live.append("%s.exe (pid %d)" % (n, pid))
    if live:
        sys.exit("ABORT: running from %s: %s. Close them first; this script does not kill."
                 % (xp.GAME, ", ".join(live)))


def main():
    argv = sys.argv[1:]
    for a in argv:
        if a not in ("--apply", "--undo", "--dis"):
            sys.exit(__doc__)
    if "--apply" in argv and "--undo" in argv:
        sys.exit("ABORT: --apply or --undo, not both")
    ap.__dict__["_orig_kill"] = ap.kill_aow
    ap.kill_aow = refuse_running
    xp.kill_aow = refuse_running

    dcaves, dhooks, dinterior, addr = build_dll()
    xcaves, xhooks = build_exe()
    check_blobs(dcaves, pic=True)
    check_blobs(xcaves, pic=False)
    check_vanilla_assumptions()
    check_bss_free(dcaves)
    print("formats %d, DLL code %08X..%08X, exe stubs %08X..%08X"
          % (len(FMTS), dcaves[2][1], max(va + len(b) for _n, va, b in dcaves),
             xcaves[0][1], max(va + len(b) for _n, va, b in xcaves)))
    check_exe_interior(xhooks)

    def dll(args):
        ap.run("build_diaglog (AoWEPACK.dpl)", dhooks, dcaves, DLL_SLOT, dinterior, args)

    def exe(args):
        return xp.run("build_diaglog (AoWz.exe)", xhooks, xcaves, EXE_SLOT, args)

    dis = ["--dis"] if "--dis" in argv else []
    if "--undo" in argv:
        exe(["--undo"])
        dll(["--undo"])
        return
    if "--apply" in argv:
        dll(["--apply"])
        d = open(ap.TARGET, "rb").read()
        if not all(d[ap.va2off(d, va):ap.va2off(d, va) + len(b)] == b for _n, va, b in dcaves):
            sys.exit("ABORT: AoWEPACK.dpl does not hold the logger; the exe half is not applied")
        exe(["--apply"])
        return
    dll(dis)
    exe(dis)


if __name__ == "__main__":
    main()
