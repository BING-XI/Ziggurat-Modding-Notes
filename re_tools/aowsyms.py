"""Shared symbol resolution for AoW modules.

get_symbols(modname) -> (pe, base, {va: name}, iat {slot_va: name})
 - dpl: names from export table
 - exe: names from Delphi VMT scan (class names) + published method tables
"""
import os, re, struct, sys, hashlib
TOOLS = os.path.dirname(os.path.abspath(__file__))
# game dir = two levels up from this script (<game>/Modding Resources/<subdir>/);
# override with the AOW_GAME_DIR environment variable.
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, TOOLS)
from pescan import PE

def _iat(pe):
    base = pe.image_base
    iat = {}
    rva_dir, size = pe.dirs[1]
    if rva_dir:
        i = 0
        while True:
            ent = pe.read(rva_dir + i*20, 20)
            if ent is None or ent == b"\0"*20:
                break
            oft, ts, fc, name_rva, ft = struct.unpack("<IIIII", ent)
            dll = pe.cstr(name_rva)
            thunk = oft or ft
            j = 0
            while True:
                v = pe.u32(thunk + j*4)
                if not v:
                    break
                if not (v & 0x80000000):
                    nm = pe.cstr(v + 2, 2048)
                    if nm:
                        nm = re.sub(r"@[0-9A-F]{8}$", "", nm)
                    iat[base + ft + j*4] = f"{dll}!{nm}"
                j += 1
            i += 1
    return iat

def _vmts(pe):
    """scan CODE for VMT self-pointers; return [(vmt_va, classname)]"""
    base = pe.image_base
    d = pe.data
    out = []
    for name, vaddr, vsize, raw, rsize in pe.sections:
        if name not in ("CODE", ".text"):
            continue
        limit = min(vsize, rsize)
        for off in range(raw, raw + limit - 4, 4):
            va = base + vaddr + (off - raw)
            if struct.unpack_from("<I", d, off)[0] == va + 0x40:
                vmt = va + 0x40
                name_ptr = pe.u32(vmt - 0x20 - base)
                cn = pe.shortstr(name_ptr - base) if name_ptr else None
                if cn and 2 < len(cn) < 48:
                    out.append((vmt, cn))
    return out

def module_path(modname):
    """The module's path in GAME. Scripts name packages as Windows spells them ("VCL30.dpl"); on
    Linux the file may differ in case ("vcl30.dpl"), so fall back to a case-insensitive match."""
    p = os.path.join(GAME, modname)
    if os.path.exists(p):
        return p
    folder, leaf = os.path.split(p)
    try:
        hits = [f for f in os.listdir(folder) if f.lower() == leaf.lower()]
    except OSError:
        hits = []
    return os.path.join(folder, hits[0]) if len(hits) == 1 else p


# _symbols() results by a digest of the module's bytes: {digest: (base, syms, iat)}, at most
# _SYMS_MAX of them, oldest first. See get_symbols().
_SYMS = {}
_SYMS_MAX = 8


def get_symbols(modname):
    """(pe, base, {va: name}, iat {slot_va: name}) for a module of the game.

    ⚠ Memoised on the module's CONTENT for the life of the process. A dozen tools and some twenty
    build scripts ask, and the manual's build asked 15 times, each call re-reading the file and
    walking every dword of its CODE section. The key is a digest of the bytes, so a file rewritten
    under a running script is read afresh. Nothing of the memo is handed out: `pe` is built on
    every call as before, and the two dictionaries are copies, so a caller may edit them.
    """
    pe = PE(module_path(modname))
    key = hashlib.blake2b(pe.data, digest_size=16).digest()
    hit = _SYMS.get(key)
    if hit is None:
        hit = _symbols(pe)
        if len(_SYMS) >= _SYMS_MAX:               # a walk over every module must not pile up
            _SYMS.pop(next(iter(_SYMS)))
        _SYMS[key] = hit
    base, syms, iat = hit
    return pe, base, dict(syms), dict(iat)


def _symbols(pe):
    base = pe.image_base
    syms = {}
    for name, frva in pe.exports():
        syms[base + frva] = re.sub(r"@[0-9A-F]{8}$", "", name)
    # exe (or any module): add VMT class names + published methods
    d = pe.data
    for vmt, cn in _vmts(pe):
        syms.setdefault(vmt, f"VMT_{cn}")
        mt = pe.u32(vmt - 0x28 - base)
        if not mt:
            continue
        off = pe.rva2off(mt - base)
        if off is None:
            continue
        try:
            count = struct.unpack_from("<H", d, off)[0]
            p = off + 2
            for i in range(count):
                size, code = struct.unpack_from("<HI", d, p)
                if size < 7:
                    break
                nlen = d[p+6]
                nm = d[p+7:p+7+nlen].decode("latin1", "replace")
                syms.setdefault(code, f"{cn}.{nm}")
                p += size
        except Exception:
            pass
    return base, syms, _iat(pe)
