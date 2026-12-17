# The Ziggurat ILB Editor

The companion to AoWzEd for Age of Wonders image libraries (`.ILB`): browse the 16-bit art,
paint it with layers, import/export PNG, and keep a `_Name.ILB` half-resolution twin in step.
It lives outside `Modding Resources/` — **`<game>/Zig Modding Tools/`** — because it is a
standalone Python toolchain, not a binary patch.  Built 2026-12-16 on the owner's go-ahead for a
modern replacement for the community `IlbMaker_Release_1.0.2.7`; the ILB writer is reimplemented
from the format notes, not copied from IlbMaker's GPL code.

## Pieces

| file | role |
|---|---|
| `Zig Modding Tools/zig_ilb.py` | FORMAT + MODEL layer: AoW1 v4 ILB parser/writer; 16-bit Sprite16/RLESprite16/TransparentRLESprite16/Picture16 pixel codecs; composite top/sub records; twin sync; new-image helpers. Importable without a Qt window. |
| `Zig Modding Tools/zig_ilb_editor.py` | PyQt6 window: image list with previews, layer list, paint canvas, undo/redo, colour picker, image properties (id/name), import/replace/add-sub/delete/export, alpha and book-icon previews. |
| `Zig Modding Tools/Ziggurat ILB Editor.bat` | Launcher.  A dropped/argument `.ILB` opens directly. |
| `ILB_Editor.md` | this note. |

Python 3.10+ and **PyQt6** (`pip install PyQt6`) are required; Pillow is not.  The bat finds `py -3`,
`python.exe`, or `C:\Python314\python.exe` like the map-generator launcher.  A missing PyQt6 is
reported in a Tk message box before the window starts.

## Format layer

`zig_ilb.py` reads v4.0 (v3 is rejected), preserves the header's `someId`, palettes (each 1028-byte
block) and every record's unknown/blend fields, names, widths, `totw/toth`, clip rectangles, keys,
sub trailers and image ids.  On save it rebuilds the directory and image data, recomputes the
record offsets against `imgdir`, and updates `imgdir`/`filelen`.

- Top-level: `<id> [256 composite] <type> <info> <name> <w h xsh ysh subid> <unknownA> <size> <off>
  <totw toth> ...`; a non-composite top ends in a `-1` trailer, the directory in a final `-1`.
- A composite top has no trailer; every sub record is followed by its 4-byte sub trailer, then the
  sub-list `-1`.  `spell_icons.walk` reads this shape; the editor writes it.  The old `ilb.py`
  comment that a type-22 composite top carries 4 extra dwords is not what the live SpellIcn uses:
  it carries the same 5-dword `[clipw cliph clipx clipy transparent]` block as other type 22
  records, and the parser/writer here follows the live file and `spell_icons.walk`.
- Type 22 raw RGB565 is `clipw * cliph * 2` bytes; types 17/18 are the `ilb_rle16` row stream;
  type 16 is raw RGB565 at `w * h`; type 2 is the 8-bit RLE stream with its palette/clip fields.
  Types 1, 2, 19 and 20 are parsed and their payloads preserved but are read-only.  Type 3 is
  rejected.  Inline `info == 1` records are listed read-only.
- Records after the first top-level `-1` are dead to the game and are not carried by a save.  A
  first save writes a one-time `<file>.bak_ilbeditor` backup beside the library and then writes
  atomically via a temp file.

## Editing

The first version paints the 16-bit types the mod actually writes: Sprite16, RLESprite16,
TransparentRLESprite16 and Picture16, including composite tops and sub images.

- Image list: every top-level image with id, name, type, size, sub count and a thumbnail.  A
  `Filter` field matches id/name/type text.  Selecting image 193 happens by default when present.
- Layers: the top and every sub, with type, size and editable/read-only state.  The canvas shows
  the selected layer; the Preview pane shows the composite.  `Book icon preview` (on
  automatically for files whose name contains `SpellIcn`) draws the additive top frame plus the
  black ink sub-frames on the parchment background, matching the book icons; off it uses an
  ordinary alpha stack.
- Tools: pencil, eraser (or right-button drag), flood fill, colour picker, a 16-swatch palette
  derived from the selected layer's colours, brush 1–16, zoom 1–16×, transparent-key alpha,
  undo/redo.  Painting stores RGB565 values; on save the current transparent key maps back to
  transparent.
- Image operations: PNG/BMP import as a new Library entry (Sprite16/RLESprite16/Picture16),
  replace a layer, add a sub image with an X/Y offset, delete a sub, delete an image, export the
  selected layer or the composite as PNG.  `Image Properties` edits the top-level id and the
  top/name (with a checkbox to copy it to the sub records); `Rename Layer` edits one record.
  A new id is rejected if it exists in the main file or the half-res twin.  Existing image ids
  changed here are not updated in `.pfs`/spell data — that remains the build scripts' job.
- `New Library` writes an empty v4 file (`someId 0x40F000`, no palettes); add 16-bit images to it.

## The half-res twin

When both `Name.ILB` and `_Name.ILB` exist, the bat's Save updates the twin from the main file's
changed layers.  Only pixels are sent: the twin keeps its own type, geometry, blend fields,
names (except properties edits made here) and transparent keys.  A changed layer is scaled into
the twin layer's own `clipw × cliph`; the top image of a newly added group is added at half size
and its subs keep the main's full clip geometry, as the live `_SpellIcn` twin does.  New subs are
added, removed subs are trimmed, and deleted image ids are removed from the twin.  `Sync Twin` is
on by default; turning it off leaves the twin alone.  Image Properties mirrors a rename/id change
into the twin, and a sub's new name is mirrored there too.  The twin's own save gets its own
one-time `.bak_ilbeditor`.

## Checks made

The writer round-trips SpellIcn.ILB (149 top-level images, all their subs, top/sub names, clips
and payloads), _SpellIcn.ILB, A_FIRE (type 17 tops with type 18 subs), whirlpool (type 2, one
palette), Cursors (an empty type 0 image), Str_node, Combat and Effects/MSight.  A rewritten
SpellIcn was then walked by the project's `re_tools/spell_icons.walk` and rendered with
`spell_icons.render`; it parsed 149 entries and the composite top/sub structure came through.  The
editor's paint -> undo -> redo -> Save chain was exercised on copies: the edited sub pixel, the
twin copy and the transparent count were checked, and every other image's payload was unchanged.
No game launch was run for the utility and no modified library has been loaded by the game; the
image data is byte-for-byte in the same type-22/type-17 layout as the existing art.

## Limits of this version

- 8-bit types (Picture08/RLESprite08/Sprite08) and inline records are listed and preserved but
  not painted; type 3 is rejected at open.  There is no 8-bit palette editor.  The first version
  therefore cannot repaint units whose libraries are 8-bit RLESprite08.
- No type conversion, batch import/export, frame/sequence grouping, animation preview, AoW2
  format, or 8-bit palette work.  IlbMaker's full feature surface is not attempted.
- `Book icon preview` is a heuristic: automatic for `SpellIcn` names and toggleable; the general
  ILB blend-mode fields are preserved but not interpreted beyond the alpha stack.
- The proposed AoWzEd launch button is **not built**.  The tool starts from
  `Zig Modding Tools\Ziggurat ILB Editor.bat` or `python zig_ilb_editor.py [file.ILB]`.  Wiring it
  into AoWzEd needs a new `TMainForm` handler/cave and method-table/DFM entry (the clear-sky
  button and map-generator scripts are the patterns); not started here.
- The live `Images\SpellIcn.ILB` id 193 was only opened for the checks; its records still carry
  the old `SI-Secret.BMP` names.  Image Properties can set them now.

The new `.py`/`.bat` files fall in the same distributable `Zig Modding Tools` folder as the map
generator; the `Map_Generator.md` release-scan note applies (delete `__pycache__`, the bridge logs
and `last_map.txt` before sharing).
