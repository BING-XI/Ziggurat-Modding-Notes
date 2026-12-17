#!/usr/bin/env python3
r"""
build_thunderstrike_units.py -- the units that carry Thunderstrike (ability 0x21, build_thunderstrike.py).
Data only: Ziggurat/Release/Unitres.pfs.  Owner's ruling 2026-11-20:

    145  Dark Elf Storm Priest   gold owner (tag 0x1F)   + Thunderstrike  (keeps Lightning Bolts)
    224  Air Elemental           gold owner (tag 0x1F)   + Thunderstrike
    238  Druid                   base owner (tag 0x19)   + Thunderstrike  (keeps Lightning Bolts)
     25  Djinn                   heroic option 3 (tag 0x23): was Flying, DEF -2, MV -4; now
                                 Thunderstrike + Marksmanship 5, HP +4, RES +2 (owner: "replace
                                 flying, and replace the flying def/mv debuff with an improvement in
                                 marksmanship and RES and HP"; the numbers his pick of three)

A medal owner is a delta: the gold owner's set is what a unit gains at gold.  The bit is added to
the owner's set, which grows to 0x22 bits when it was shorter (tag 2 = the size in bits, tag 3 the
LSB-first bitset; Thunderstrike needs no per-ability record).  The Djinn's option is built as the
engine writes one (build_heroic_options.py's owner_bytes: tag 2, tag 3, the 0x31 id list and a
TMultiLevelAbilityData record for Marksmanship, level 5 -- one past the Djinn's Always set, which
held Marksmanship 4 after silver 2 and gold 3), and the heroic tail is rewritten in the editor's
order (heroic_record).  Zero deltas are not written, as the editor does not write them.
2026-12-15: the owner ruled the Always set out; build_heroic_always_off.py took it off the Djinn
and the option's Marksmanship down to 4 with it, one past gold, the same levels gained -- so that
is this script's option now too.

Whole-file rebuild (build_heroic_spellcasting.py's codec): the unmodified file must rebuild byte for
byte first, every record but these four is proved identical, every owner re-parses, and the CRC
residue is checked.  Each of the four records must be as the owner left it on 2026-11-20 (sha1
below), or the script refuses: a re-saved record is reported, not overwritten.

Units already on a map keep the abilities they were created with: a Unitres edit reaches new games,
newly built units and units that rank up.

UNDO  Byte-exact: the four original records are embedded below; --undo restores each one that is
still this script's output and reports any that is not.  ⚠ build_holy_man_costs.py (2026-12-10)
changes record 145's gold cost, so 145 reads "RE-SAVED SINCE" while it is applied: undo that first.

    python build_scripts/build_thunderstrike_units.py            dry run + state
    python build_scripts/build_thunderstrike_units.py --apply
    python build_scripts/build_thunderstrike_units.py --undo
"""
import base64, hashlib, importlib.util, os, struct, sys, zlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs, ability_names
import heroicchoice as G
from build_heroic_spellcasting import TARGET, decode_dir, encode_dir, split, join
from aowepack_patch import kill_aow


def _load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


HO = _load("build_heroic_options.py", "_ho")

THUNDER, MARKS, FLYING = 0x21, 0x20, 0x01
BASE, GOLD = 0x19, 0x1F
OPT3 = G.OWNER_TAGS[2]
ADD = {145: ("Dark Elf Storm Priest", GOLD), 224: ("Air Elemental", GOLD), 238: ("Druid", BASE)}
DJINN, DJINN_NAME = 25, "Djinn"
OPT3_OLD = ([(FLYING, None)], {"Defense": -2, "Moves": -4})
OPT3_NEW = ([(MARKS, 4), (THUNDER, None)], {"Hits": 4, "Resistance": 2})
STAT = {n: i for i, n in enumerate(G.STAT_FIELDS)}

# sha1[:16] of each record as it stood 2026-11-20, before this script
ORIG_SHA = {25: 'fee9319be3474939', 145: 'ed2626f7015731cb', 224: '4272d3a39cb4100a', 238: '008bee1fbc24b96b'}
ORIG = {}
ORIG_B64 = {
    25: ('eNqNVNtuE0kQbV9YJYGEkCtJgC3gkWAUKbCvICHQai9aod0HHtszNXbHPd2mu52R+Qw+gl/gN3jjZ9DunmqPs0baByx5'
         'zlyqq845Vd073a76sKWU6qpef21t48aNnc3drb2b+9sHtw53bu8e7R3vnxzcObx7dO/YniDudV+pO8BfgHeBvwLvAX8D'
         '/ghsgAT8CLwP/Ax8APwKfAhcv6bUALgLfALcA54B94HnwAPgM+AhsAc8av/XXl4Y53r/bK39cJO2ex28EcpnJ+FR9dMn'
         'JQokzR9rHakuevLv+fJebiR/h7qqu6Gud7rPV+7P1RcUyyUM6cAUpyaYFMlXlMZ4rP2ELcdIldU1D+hV8DVpitqVMflQ'
         'n0pYZBqycaNIhXaU9IQRMtUh2TkVPkx9YG2pyuHN2BRjaoy1stKR1TFR5EsOCKm9S+M4oBfvgy4o+lBw4BDJsg6Oy0wp'
         'zMCnTTPyWOdoqMNIG4e3Jo1z0EKRVPMg5xtHtR6ZAiWmvpGMorXwLpoShYdWlPlAYI/HUxI685ZFYdJc7HA+MTU6ZgIl'
         'DeeikRM+IjU/nkA/aWuN0PTkHcoGCAr/kYFnmZz1oCIp84fHV+yHXMBjClxZLhLyGJfjGx9KyY4V0RcGIgpfwgPJZ3UD'
         'v95yglR2bTOuCKFtfjYap0xHQ8GYQ+6YCS0rtCkF+EBONFMmAPpD65uILl+ykLjgmAabG5sbfznYddWF5ZC81RNd6wtt'
         'c2oIFnOdx8qSp4yLSwv7jUYhcVtKxBQMBiXO0MelBQP6czUfmhWjDF8a60QT5xs4P+JTGs5Srlz6Ua1bGpBUaem/LjBz'
         'JdhPOZsVk06zKCWXjQj8boYxh6U5MaiWXMtEowVgWi6V1QP62cXEulwZKtJm8ZjHI0JlJfkg0s5PZcgxzUVAQ2qfzKVO'
         'Bu5m81Z32QTzjwZHaW2s0TgMat48lfU6IY0JvPCMht6muBgeWWrcpYmm9RDjlaCQ55iGarEzSwO9rmCUfCnbXvXzcbH+'
         'Zv/+4mTAq/ZC3xwL1EZuvTn+fTVS/W94j743cWcZeb06fHqVcHsZ+83Z1DtXXYk9WQT184OcYt1+/++v31mwT+pfJat9'
         '7Q=='),
    145: ('eNqdVM1u00AQ3jgGQppCWloqyt+0hVIgiUAqiAMgiuCAhBAKHHrd2ON4ib0b7W6aRuqJN0AgCrwND8CD8AjcmPVPmnAk'
         'kv3Fk5lvvvnWk2XPY5/rjDGPVf1ard5YWG1sLm6du3H+ZnN76dbyzoXbK3dW715srbUvddaPL1PmlypjVwi/EV4l/E54'
         'jfAH4XXC34RA+MxnbIPwA+Em4VfCLcJjwoeunpBS2afiqr3gegAvk6jxziqdwlst0Fi/dtr36+tNjzLOOJH3V/Zb8lH3'
         'efTmiEJL3j3282OzyfJPzd2Il23T9ZjlQnbpqoDHvDpbqFS22S8v/84qJ1GYydhlf6jbrAgDXCNgIixCimkPtQEVQSkY'
         'jAoE2kkH4H2MExhq5EEMHIZc81AdioAnkIpDOyIWqgtirohShhAoabVKWjCOBVVYBakyFpSNUYPmARpI+YDu1NomCAal'
         'wbJNiFocIFCu0DBUYyqJtEqLQKgCq4XEVvE8FkmS9cwfAz3CxE6g3W4Dp19IVqHBUQcJFykIGZJ0S+0pCFaPbOzycoIU'
         'jeF9ErOXKtl3QYO5itwtV8J7goQLR6AgRnLBRcdqJEMMWxAKM0RyhvczhzCKMLCmVaosZqLSAeIwi4TO8aJJrgQcFw+B'
         'W+hxOoFXkkxNe9y2ikk4+dlTic0KEtGPrRSkl/IjhUUzQ04NSJigAadqJOr+pLNYX6y/dj8WJuXDu6Npled/gBLm3xYT'
         'j2Shd5K1zLo4V3iPTpEmMohkMnKdTMjmLLeX8GAgydXZyXRfO7c6cw1gzLUWqjB6jHzgOMqxeyObjx4qssoYx8glsUlO'
         'LyCNMXHzujPTaISxXAaZpGxwmtftdsU7ne1aowtu254U67XHWLZp1WKzyi2b7k51Zo+8mU0r6Fb2d+Ru9+lRRrYxpSs/'
         '1X8W94R2hqo6jfrA/Iz2bHd1o6ColLe5eq/MXIjWHkzbNcvcuT8Izz393/SnZqb3ZyT7fwEqij+k'),
    224: ('eNptUktu1EAU7HhGaGQyMIQ/CckLBAJosMQNwoIVkcgCCYld2362W2N3W93tDGYFZ+Am3IAFnzuw4SZQ7QRpBmGpVZZe'
         'dVW9128risSnC0KIDRGNR5PJZjzb3J3uXaLL+7N7V+5vHVx9cO3h9cMbj24+vv3kTrEN5pdIiB3gV+Bd4DfgLvA7cA/4'
         'A0jAn8Bb6kSM8P/r/EyfK0svam5Ye1mPfsfxON6ZjIN5JEbjZ9v28DNo0UEQOPrwcSZWvkgMOVEISJGIYnFxY3Qk3qCy'
         'JuxIWqalcm1PRd0rXVLVNVIblbs5KX2qnEprJm+o6XQuNZNTZeUTel0x1TJbkClIkjO1yqkwtqFGLtiRr9jxqo9qIDAI'
         'SdyzJZPumpTtcN97KLmEjoO2Roo5VWbJp2wRwlEmWxlSgFpJ24SU613MScLBk+tatk8rln5IQBIsqXMIdI4HBvytbFVe'
         '98Tv2lALJ8cA2DpO6KTDPBpZqkzWxJpt2YcE8DCrMXIZOMgBlyahV0XB2qlTrvv5YLwW758WcpZ1uPp3am3Vu8Eurc2S'
         '0h5c5wOha8FNbbBHxoU22eLcEuqmbY2GPIqp6Tze0FfkvDVgZEZnKFnpOaeycyDBd6l0ntA0nsbHaoEmjfNrI/zPYriu'
         'aeCCIXkqoQYdGxK2eBxbdDU030ubu2Qavz3buyhs58thC/fPlnEs/gArWe8v'),
    238: ('eNp9Um1u00AQHTsuCmlTQj/pR8q0/AEpVFAV+INQkFAREkKo4gJbe21v6+yatd0oUkH0CpyIC3AVJE4Az46TpoCwvH67'
         '45k3b2ZnyXXpa4uIXGp4zWZrYWGpvby4cmu1s3Z7fenO8sbK5urW2vZ6d2Nns9iC36lLtA3UwC7QAHeAKfAu8BuQgZ0G'
         '0S7wPXAPeAG8B/wEfAr8DMRLP+o198oWKmj8anre4mar/HOjlPR4Rd8PD+yLCxhu0iOiyw5druFAX5rlt3R8jnWI1cf6'
         'jnrcFs2T4/B45zQOabp3+vTTIXpdCBsooTM2IR8ZK7Oc36pQ9jiPJVdKMo7FueRcnEnNgs/NsPRNzVBazg2/E3lh4S90'
         'wIMC4aGxGXxhGLEIQ5UokSujeajymAdCs7FshS95GCs/LvOMYB6Ns8Qi4NQqU1FLnUurdFT6KMu+OZda6Hyf+Y1mK5FX'
         'Iy+HAsxhkXBQymWVcaTgWVUwlRlLkfQQlClITI3KjJ4eExXFuUaiHgcqS2UCPZHye5zlVqGSWnllKstMrTmV/kwcn5gk'
         'z6Drw6QYXyRJJSAc9xQKYEHrYBvwx0L5Z5yKLBOR5GmxQkdJ2Tfs5WC0z+1Wu1VfgQ/riaxoZcAiZ8j0lUg4TdDKDL2U'
         'Vk4SlgZcUYJ7ZAEzyjA6gjwwHmA0HGc8Ue3jXf3QPntJ48epVzVKXI9TOUrToXH5aqzcq7Hq0zW+oxm+3f/yNWb4GlOr'
         '16e5MZ/tHj/4S51bs/A1Zf2Z0Wbyqvj5cP0JTZ7OhORwNs4rT3W24679dzb+U7fHV/u5Pv0GrhPXkQ=='),
}


def _orig(rid):
    if rid not in ORIG and rid in ORIG_B64:
        ORIG[rid] = zlib.decompress(base64.b64decode(ORIG_B64[rid]))
        assert hashlib.sha1(ORIG[rid]).hexdigest()[:16] == ORIG_SHA[rid], "embedded record %d is corrupt" % rid
    return ORIG.get(rid)


def name_of(body):
    return pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()


def owner_ids(body, tag):
    f = pfs.parse_dir(body, top=True)
    if f.get(tag) in (None, b"\0"):
        return set()
    return set(pfs.abilities_of(pfs.parse_dir(f[tag], top=False)))


def add_bit(owner, aid):
    """An owner directory with `aid` set in its bitset, the size grown to fit; other tags kept."""
    prefix, fields = decode_dir(owner, top=False)
    assert encode_dir(prefix, fields) == owner, "an owner does not rebuild byte for byte"
    F = dict(fields)
    size = struct.unpack("<I", F[2])[0]
    bits = bytearray(F[3])
    if len(bits) != (size + 7) // 8:
        sys.exit("ABORT: owner size %d does not match its %d-byte set" % (size, len(bits)))
    size = max(size, aid + 1)
    bits += b"\0" * ((size + 7) // 8 - len(bits))
    bits[aid >> 3] |= 1 << (aid & 7)
    F[2], F[3] = struct.pack("<I", size), bytes(bits)
    return encode_dir(prefix, [(t, F[t]) for t, _b in fields])


def option_matches(F, k, spec):
    abil, deltas = spec
    return HO.slot_is(F, k, HO.owner_bytes(sorted(abil)), {STAT[s]: v for s, v in deltas.items()})


def transform(rid, body):
    """The record with this script's change, from the original."""
    prefix, fields = decode_dir(body, top=True)
    assert encode_dir(prefix, fields) == body, "record %d does not rebuild byte for byte" % rid
    F = dict(fields)
    if rid in ADD:
        tag = ADD[rid][1]
        F[tag] = add_bit(F[tag], THUNDER)
        return encode_dir(prefix, [(t, F[t]) for t, _b in fields])
    assert rid == DJINN
    if not option_matches(F, 2, OPT3_OLD):
        sys.exit("ABORT: the Djinn's option 3 is not Flying, DEF -2, MV -4 -- edited since; nothing written")
    have = HO.held(F)       # the ranks: the Always set was counted here until 2026-12-15
    assert have.get(MARKS, 0) == 3 and THUNDER not in have, "the Djinn holds Marksmanship %r" % have.get(MARKS)
    newF = dict(F)
    abil, deltas = OPT3_NEW
    newF[OPT3] = HO.owner_bytes(sorted(abil))
    for i in range(G.NSTATS):
        newF.pop(G.stat_tag(2, i), None)
    for s, v in deltas.items():
        newF[G.stat_tag(2, STAT[s])] = struct.pack("<b", v)
    out = HO.heroic_record(prefix, fields, newF, rid)
    assert option_matches(dict(decode_dir(out, top=True)[1]), 2, OPT3_NEW)
    return out


def main():
    apply_, undo, capture = "--apply" in sys.argv, "--undo" in sys.argv, "--capture" in sys.argv
    d = open(TARGET, "rb").read()
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        sys.exit("ABORT: the unmodified file does not rebuild byte for byte")
    idx = {e[0]: k for k, e in enumerate(ent)}
    want_names = {r: n for r, (n, _t) in ADD.items()} | {DJINN: DJINN_NAME}
    if capture:                                   # one-off: print the originals to embed
        for rid in sorted(want_names):
            b = bodies[idx[rid]]
            print("    %d: (%r, %r)," % (rid, hashlib.sha1(b).hexdigest()[:16],
                                         base64.b64encode(zlib.compress(b, 9)).decode()))
        return
    print("build_thunderstrike_units -- %s" % TARGET)
    out = list(bodies)
    changed = []
    for rid in sorted(want_names):
        body = bodies[idx[rid]]
        if name_of(body) != want_names[rid]:
            sys.exit("ABORT: record %d is %r, not %r" % (rid, name_of(body), want_names[rid]))
        orig = _orig(rid)
        ours = transform(rid, orig) if orig is not None else None
        state = ("original" if body == orig else "installed" if body == ours else "RE-SAVED SINCE")
        tag = ADD[rid][1] if rid in ADD else OPT3
        print("  %4d %-22s %s; %s holds %s" % (rid, want_names[rid], state,
              {BASE: "base", GOLD: "gold", OPT3: "option 3"}[tag],
              ", ".join(ability_names.names().get(a, hex(a)) for a in sorted(owner_ids(body, tag)))))
        if apply_ and state == "original":
            out[idx[rid]] = ours
            changed.append(rid)
        elif undo and state == "installed":
            out[idx[rid]] = orig
            changed.append(rid)
        elif (apply_ or undo) and state == "RE-SAVED SINCE":
            print("       not touched: the record differs from both the original and this script's output")
    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    if not changed:
        print("\nnothing to do")
        return
    new = join(d, base, ent, out)
    old_recs, new_recs = dict(pfs.parse_index(d)), dict(pfs.parse_index(new))
    last = pfs.parse_index(new)[-1][0]
    for r in old_recs:
        a, b = (old_recs[r][:-4], new_recs[r][:-4]) if r == last else (old_recs[r], new_recs[r])
        if r not in changed and a != b:
            sys.exit("ABORT: record %d changed" % r)
    for r, body in pfs.parse_index(new):
        f = pfs.parse_dir(body, top=True)
        for tag, _l in pfs.UNIT_OWNERS:
            if tag in f and f[tag] != b"\0":
                pfs.parse_dir(f[tag], top=False)
    for rid in changed:
        body = new_recs[rid]
        tag = ADD[rid][1] if rid in ADD else OPT3
        assert (THUNDER in owner_ids(body, tag)) == bool(apply_), "record %d: bit not as intended" % rid
    kill_aow()
    tmp = TARGET + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(new)
    os.replace(tmp, TARGET)
    print("\n%s %s -- %d -> %d B, CRC OK" % ("APPLIED" if apply_ else "UNDONE",
                                             ", ".join(map(str, changed)), len(d), len(new)))


if __name__ == "__main__":
    main()
