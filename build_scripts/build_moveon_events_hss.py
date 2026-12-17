#!/usr/bin/env python3
r"""
build_moveon_events_hss.py -- the three move-on map events in the editor's palette (2026-11-29):
Change Song Event, Show Message Event and Play Sample, each with a surface and an underground
record in Release/Release.hss.  Data only: no binary changes.

CUT CONTENT  (Zig notes/Cut_Content.md, find 1)
  Vanilla AoW1 ships a complete map-trigger family that no palette can place, because Release.hss
  has no resource for it (the flag and tutorial message events do have resources).  Everything
  else is in the shipped code:
    AoWEPACK.dpl  MoveOnEvents unit, registered at start-up (RegisterMoveOnEvents, called from
                  AoWEReg+0x1C2):
                    TChangeSongMoveOnEvent  0x2054B  resource 0x2054C  "Change Song Event"
                    TShowMessageMoveOnEvent 0x2054D  resource 0x2054E  "Show Message Event"
                    TPlaySampleMoveOnEvent  0x2055D  resource 0x2055E  "Play Sample"
                  The resource classes share TFlagEventResource's shape (TMapObjectResource, 52 B,
                  layer 0x1B set in Create), so a Message Event record with another class word is a
                  valid record for them.
    AoWzEd.exe    (and vanilla AoWEd.exe) registers TChangeSongEditor, the Show Message and Play
                  Sample editors and their forms (TChangeSongEditForm, ShowMessageEditForm,
                  PlaySampleEditForm, the shared MoveOnEventForm for radius and trigger players) at
                  start-up: TEObjectEditorList.RegisterClass at 0x41E928 / 0x41ED10 / 0x41F0E0
                  (vanilla 0x41E918 / 0x41ED00 / 0x41F0D0).

WHAT THE EVENTS DO  (vanilla code, unchanged)
  * TMoveOnEvent.Connect (vmt+0x90, 0x557D3644) registers the event on every field within its
    radius (byte [+0x10], map tag 0x1F); the trigger-player mask is dword [+0x14] (tag 0x1E).
  * TArmyHS.PlaceOnMap (0x557909F4) sends field message 0x1102 on every step and placement, the same
    message gold and mana piles use for pickup.  TMoveOnEvent.MapFieldMsgProc (0x557D361C) passes it
    to ArmyPlaced (0x557D35D4): if the army's player is in the mask, MovedOnTrigger (vmt+0x11C) runs.
  * Each MovedOnTrigger acts only when that player is the seated local player ([AoWEngine+0xA5]):
      Change Song   PlaySongEx(song, 2) unless that song is already playing   (0x557D3858)
      Play Sample   PlaySample(file)                                          (0x557D396C)
      Show Message  a TShowMessageEventLog with the event's text              (0x557D3A90)
    then clears that player's bit on every machine.  When no bit is left, and the map is not open
    in the editor, the event frees itself.  Each player triggers an event at most once.
  * Shown only in the editor (TMoveOnEvent.Show tests the editor bit [AoWEngine+0x3C] & 2).
  Multiplayer: the bit clearing and the self-free run on every peer as the move executes; only the
  sound, song and message are local, so no state diverges.

THE RECORDS
  Six clones of Ziggurat's own Message Event records (guid 0x03C99962 surface, 0x0F3180FE
  underground; both pinned by hash below), kept byte for byte except:
    * the class word: the move-on resource class;
    * tag 1, guid: new, unused in Ziggurat's and vanilla's Release.hss (crc32 of a fixed name);
    * tag 2, edit id: 20 Surface > Objects, 22 Underground > Objects (the Message Event's own tabs);
    * tag 3, grid slot: 13, 14, 15, the row beside the Sign (12) on both tabs;
    * tag 6, name: the class's own editor name.
  The marker is the Message Event's (EFFECTS\TWINKGR.ILB), so the three look alike in the palette and
  on the map; the name tells them apart.  The surface palette also serves the Firmament and the
  underground one every cave level.

CONTAINER  build_hss_addresource.py's rebuild(): appended to the child table (cids continue the dense
  run), root tags past the child table bumped, CRC-32 repaired (re_tools/hss_crc.py); verify()
  re-parses and proves no other child moved.  --undo drops the six records; it refuses unless they
  are the last six children (undo any later script that appended records first).

COUPLINGS
  * The six records are appended after build_map_clouds_hss.py's eight and build_hss_addresource.py's
    five, and both of those undo only while their records are the last children: undo this script
    first.
  * The templates are the Message Event records (TFlagMessageEventResource): a change to them aborts
    this script until the pinned hashes are re-derived.
  * Applied 2026-11-29: 1143 -> 1149 children, 2,801,953 -> 2,803,515 bytes; apply / undo / re-apply
    byte-identical; launch-tested (AoWzEd.exe and AoWz.exe from a hidden copy).

WRITING  aowepack_patch.write_atomic (a temporary file renamed over Release.hss; aborts if the file
  changed while the script ran).  It never stops a program: a running game or editor keeps the file
  it loaded and sees the new records after a restart.

LATER SAVES  A later save of Release.hss (seen 2026-12-13: 1611 children, the records no longer last)
  re-rolls one byte in each event record, the marker sequence's start frame (SEQ_START in the tag
  9 = tag 10 payload), in the templates and in these six alike.  The dry run accepts that byte;
  --apply refuses while a template differs from its pinned hash, and --undo refuses while the six
  are not the last children.

UNPROVEN (not run in game or editor, by the owner's testing rule)
  * The move-on code has never run in a shipped game.  An army standing inside an event's radius
    when a map or save loads may trigger it at once, if loading places armies through PlaceOnMap.
  * The event frees itself from inside the field-message dispatch.  TMapField.SendMapFieldMsg counts
    down and re-checks the count each pass (build_fieldmsg_hn.py keeps that), so removing the current
    sprite is safe on paper.

Dry run by default; --apply; --undo.
"""
import argparse, hashlib, os, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import build_hss_addresource as ba  # noqa: E402
import build_map_clouds_hss as mc  # noqa: E402  (parse / encode of a record's tag table)
import hss_crc  # noqa: E402
import aowepack_patch as P  # noqa: E402

HSS = ba.HSS
TEMPLATE_CLASS = 0x2056E                       # TFlagMessageEventResource ("Message Event")
TEMPLATES = {20: (0x03C99962, "044b23053a82829c"),    # surface:     guid, sha256 prefix
             22: (0x0F3180FE, "c513b78177b96960")}    # underground
# guid: (resource class, name, edit id, grid slot)
PLAN = {
    0x03F04012: (0x2054C, "Change Song Event",  20, 13),
    0x0BB8577D: (0x2054E, "Show Message Event", 20, 14),
    0x0223647F: (0x2055E, "Play Sample",        20, 15),
    0x040D6356: (0x2054C, "Change Song Event",  22, 13),
    0x0E89AE1D: (0x2054E, "Show Message Event", 22, 14),
    0x04792436: (0x2055E, "Play Sample",        22, 15),
}
ORDER = [0x03F04012, 0x040D6356, 0x0BB8577D, 0x0E89AE1D, 0x0223647F, 0x04792436]


SEQ_START = 31   # in the tag 9 (= tag 10) payload: the marker sequence's start frame, re-rolled by saves


def same(a, b):
    """True when two records match except for the marker's start frame (SEQ_START of tags 9/10)."""
    def norm(rec):
        cls, segs, _m = mc.parse(rec)
        out = []
        for tags, pay in segs:
            if 9 in tags and len(pay) > SEQ_START:
                pay = pay[:SEQ_START] + b"\0" + pay[SEQ_START + 1:]
            out.append((tags, pay))
        return mc.encode(cls, out)
    return a == b or norm(a) == norm(b)


def records(d, infos):
    """(guid -> this script's record cloned from the live Message Event templates, whether a
    template differs from the pinned bytes)."""
    by_guid = {i["resid"]: i for i in infos}
    tmpl, changed = {}, False
    for edit, (g, sha) in TEMPLATES.items():
        if g not in by_guid:
            sys.exit("ABORT: template Message Event %#x is missing" % g)
        rec = d[by_guid[g]["start"]:by_guid[g]["end"]]
        if not hashlib.sha256(rec).hexdigest().startswith(sha):
            changed = True
        cls, segs, m = mc.parse(rec)
        assert cls == TEMPLATE_CLASS and mc.encode(cls, segs) == rec, "template %#x does not round-trip" % g
        tmpl[edit] = (segs, m)
    out = {}
    for g in ORDER:
        cls, name, edit, slot = PLAN[g]
        segs, m = tmpl[edit]
        new = []
        for tags, pay in segs:
            if tags == (1,):
                pay = struct.pack("<I", g)
            elif tags == (2,):
                pay = struct.pack("<i", edit)
            elif tags == (3,):
                pay = struct.pack("<i", slot)
            elif tags == (6,):
                pay = bytes([len(name)]) + name.encode("latin1")
            new.append((tags, pay))
        rec = mc.encode(cls, new)
        c2, _s2, m2 = mc.parse(rec)
        assert c2 == cls and struct.unpack("<I", m2[1])[0] == g
        assert struct.unpack("<i", m2[2])[0] == edit and struct.unpack("<i", m2[3])[0] == slot
        assert m2[6][1:].decode("latin1") == name
        assert all(m2[t] == m[t] for t in m if t not in (1, 2, 3, 6)), "%#x: a tag other than 1/2/3/6 moved" % g
        out[g] = rec
    return out, changed


def main():
    ap = argparse.ArgumentParser(description="the three move-on map events' records in Release.hss")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    d = open(HSS, "rb").read()
    print("build_moveon_events_hss -- %s" % HSS)
    if not hss_crc.verify(d):
        sys.exit("ABORT: Release.hss already has a bad CRC -- find out why first")
    h = ba.Hss(d)
    infos = h.all_info()
    want, template_changed = records(d, infos)
    by_guid = {i["resid"]: i for i in infos}
    present = [gd for gd in ORDER if gd in by_guid]
    rerolled = 0
    for gd in present:
        i = by_guid[gd]
        have = d[i["start"]:i["end"]]
        if not same(have, want[gd]):
            sys.exit("ABORT: guid %#x is present but is not this script's record" % gd)
        rerolled += have != want[gd]
    if present and len(present) != len(ORDER):
        sys.exit("ABORT: only %d of the %d move-on records are present" % (len(present), len(ORDER)))
    for gd in ORDER:
        cls, name, edit, slot = PLAN[gd]
        taken = [i for i in infos if i["editid"] == edit and i["gridpos"] == slot and i["resid"] not in PLAN]
        if taken:
            sys.exit("ABORT: edit id %d grid slot %d is held by guid %#x" % (edit, slot, taken[0]["resid"]))
        print("  %-18s class %#07x  %08X  edit id %d slot %2d  %d B  %s" % (
            name, cls, gd, edit, slot, len(want[gd]), "present" if gd in present else "absent"))
    print("state: %s (%d children)" % ("INSTALLED" if present else "ABSENT", len(infos)))
    if rerolled:
        print("  (%d record(s) differ from this script's only in the marker's start frame, which a"
              " later save of Release.hss re-rolled)" % rerolled)
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return 0
    if a.apply and present:
        print("\nalready installed -- nothing to do"); return 0
    if a.undo and not present:
        print("\nalready absent -- nothing to do"); return 0
    if a.apply and template_changed:
        sys.exit("ABORT: a template Message Event differs from the pinned bytes -- re-derive TEMPLATES first")
    if a.apply:
        new = [(PLAN[gd][1], want[gd], None, None, gd) for gd in ORDER]
        out, _growth = ba.rebuild(d, h, infos, new)
    else:
        top = sorted(i["cid"] for i in infos)[-len(ORDER):]
        if sorted(by_guid[gd]["cid"] for gd in ORDER) != top:
            sys.exit("ABORT: the move-on records are not the last children -- undo the later script first")
        out, _growth = ba.rebuild(d, h, [i for i in infos if i["resid"] not in PLAN], [])
    out = hss_crc.fix(out)
    if a.apply:
        after = ba.verify(d, out, len(ORDER))
        got = {i["resid"]: out[i["start"]:i["end"]] for i in after if i["resid"] in PLAN}
        assert got == want, "the written records differ from the plan"
    else:
        assert hss_crc.verify(out) and len(ba.Hss(out).all_info()) == len(infos) - len(ORDER)
        old_i = {i["cid"]: d[i["start"]:i["end"]] for i in infos if i["resid"] not in PLAN}
        new_i = {i["cid"]: out[i["start"]:i["end"]] for i in ba.Hss(out).all_info()}
        assert old_i == new_i, "a child other than the move-on records changed"
    P.write_atomic(HSS, out, expect=d)
    print("\n%s (%d -> %d bytes, %d children)" % ("APPLIED" if a.apply else "UNDONE", len(d), len(out),
                                                 len(ba.Hss(out).all_info())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
