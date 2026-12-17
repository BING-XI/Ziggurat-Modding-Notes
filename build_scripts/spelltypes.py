#!/usr/bin/env python
r"""
spelltypes.py -- where AoWTC.SpellTypes lives in AoWTCPCK.dpl right now.  Not a build script.

build_spelltypes_relocate.py moved the table from DATA 0x004672F4 (ids 0..130) to CODE 0x00460000
(ids 0..511).  Every script that reads or writes a SpellTypes byte resolves the table here, from
the export entry the loader binds AoWz.exe's import of it to -- never from a constant, so a script
written before the move still lands on the live table.

    import spelltypes
    va  = spelltypes.table_va()          # 0x004672F4 before the move, 0x00460000 after
    n   = spelltypes.table_len()         # 131 / 512
"""
import os, struct

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TCPCK = os.path.join(GAME, "AoWTCPCK.dpl")
IMAGE_BASE = 0x00400000
OLD_VA, OLD_LEN = 0x004672F4, 131
NEW_VA, NEW_LEN = 0x00460000, 512
EXPORT_PREFIX = b"AoWTC.SpellTypes@"


def _sections(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    return e, [struct.unpack_from("<IIII", d, e + 24 + opt + 40 * i + 8) for i in range(nsec)]


def _rva2off(d, rva):
    for vsize, vaddr, rsize, raw in _sections(d)[1]:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return raw + (rva - vaddr)
    raise ValueError("RVA %08X is in no section" % rva)


def export_cell(d):
    """File offset of the export-address-table dword of AoWTC.SpellTypes."""
    e = _sections(d)[0]
    exp_rva = struct.unpack_from("<I", d, e + 24 + 96)[0]
    o = _rva2off(d, exp_rva)
    nnames = struct.unpack_from("<I", d, o + 24)[0]
    eat, names, ords = struct.unpack_from("<III", d, o + 28)
    hits = []
    for i in range(nnames):
        no = _rva2off(d, struct.unpack_from("<I", d, _rva2off(d, names) + 4 * i)[0])
        if d[no:no + len(EXPORT_PREFIX)] == EXPORT_PREFIX:
            ordinal = struct.unpack_from("<H", d, _rva2off(d, ords) + 2 * i)[0]
            hits.append(_rva2off(d, eat) + 4 * ordinal)
    if len(hits) != 1:
        raise SystemExit("ABORT: %d exports named %s* in AoWTCPCK.dpl" % (len(hits), EXPORT_PREFIX.decode()))
    return hits[0]


def table_va(d=None):
    d = d if d is not None else open(TCPCK, "rb").read()
    va = IMAGE_BASE + struct.unpack_from("<I", d, export_cell(d))[0]
    if va not in (OLD_VA, NEW_VA):
        raise SystemExit("ABORT: AoWTC.SpellTypes is exported at %08X, neither %08X nor %08X"
                         % (va, OLD_VA, NEW_VA))
    return va


def table_len(d=None):
    return NEW_LEN if table_va(d) == NEW_VA else OLD_LEN
