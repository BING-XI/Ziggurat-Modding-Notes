# AoW Net — another author's online-multiplayer build of Ziggurat

Examined 2026-11-30 from `AoWNetZig-Setup-0.9.0-beta.12.exe` (Inno Setup 6.7, no Authenticode
signature) and the folder it installed. Read from the files only: strings, PE headers, export
tables. The game was never connected to the server. Nothing in `Ziggurat/` depends on it.

## What the setup program installs

- A second, complete game folder, `AoW Net Ziggurat/`, inside the Age of Wonders folder it is pointed
  at. It refuses a folder outside an Age of Wonders install. The vanilla root and `Ziggurat/` are not
  changed. Vanilla's unchanged files (11 packages, sounds, pictures) are copied from the vanilla
  install; the setup program brings the rest.
- `AoWNet-version.txt`: product `aownet-zig`, `ziggurat: 2026.11.20`, the server address, a ruleset
  hash, and the SHA-256 of 379 files (212 `Images`, 100 `Sfx`, 21 `Release`, 11 `TCMaps`, 10 `Dict`,
  the modules). Players on different rulesets cannot join each other ("other game version").
  `AoWNet-gamecheck.txt` is the setup program's comparison of the vanilla install with that list.
- Registry key `HKCU\Software\Triumph Studios\Age of Wonders N`.
- `%LOCALAPPDATA%\AoWNet\` (`AOWNET_CONFIG` overrides it): `servers.txt` written by the setup program,
  `player.key` (64 hex characters) made at the first connection, `netplay.log`, `netplay-prev.log`,
  `hang.log`, `cursors.json`, `pending.log`.

## How the game was built

- `AoW.exe` and 16 packages are recompiled, not patched. Their CODE sections differ in size from
  vanilla's, including modules Ziggurat never touches (`SoundP`, `Enginep`, `aowFXpck`, `AOWTools`,
  `Adcpack`, `VideoP`). `aowDPlay.dpl` has a new unit `AowNetApi`; `NetworkE` gained exports
  (`TTokenControl.Sequenced`, `TRemotePCC.SubmitBatch`, `NetSessionPaused`, …); `aowFX.TCircleDir` is
  now `TSwarmDirection`; `SoundP` no longer exports the `DSound` interfaces. They are still Delphi 3
  packages importing `VCL30.dpl`. So the author compiles from Delphi source.
- Ziggurat is carried as bytes. Six of those modules (`AoW.exe`, `AoWEPACK`, `AoWTCPCK`, `HSEPack`,
  `Dcpack`, `Network`) have an added `.zig` section; `AoWEPACK`'s is 0xDB600 bytes and 80 % of it
  matches byte runs that exist only in Ziggurat's `AoWEPACK.dpl`. Ziggurat's own added sections
  (`.sc .clog .tres .hcol .syd .pyar .ibnr` in the exe, `.dlgd .rgt .hxg` in `HSEPack`) are absent
  under those names. Whether every Ziggurat feature survives the transplant was not checked.
- `vcl30.dpl` keeps vanilla's layout: 910 bytes differ from vanilla's, 957 from Ziggurat's.
- `AoW.exe` keeps `Video\Window Zoom` and `SetProcessDPIAware`, and shows `Version: Ziggurat
  2026.11.20` on the main menu.

## The network client, `aownet.dll`

- Rust, built 2026-11-26: tokio, tokio-tungstenite, rustls with its own root certificates, ring,
  curve25519-dalek, sha2, serde_json, postcard. It needs nothing from the system's TLS.
- 42 exports `aownet_*`, imported by name through `AowNetApi`: sessions and lobby, `submit`/`poll`,
  state hashes, checkpoints and history (rejoin), pause votes, host and seat transfer, leaderboard,
  result reports, `upload_log`, `report_error`, `update_check`/`update_install`.
- Servers must be `wss://`. The list is `servers.txt`, or `AOWNET_SERVER`, or `-aownet-server`. No
  binary carries a server address.
- Identity is `player.key`; there is no account or password.
- Reports: at a later start the previous session's log and its `# exception`, `# hang`,
  `# runtime error` and `# battle: fault` entries are sent to the server, with the profile path and the
  user name replaced by `%USERPROFILE%` and `%USERNAME%`. `AOWNET_NO_REPORTS` and a `noreports`
  setting turn that off (which form `noreports` takes was not determined).
- Updates: the client reads `https://<server>/downloads/<channel>/manifest-<product>.json`, checks an
  Ed25519 signature against a key built into `aownet.dll`, downloads the named setup program, checks
  its size and SHA-256, and runs it with `/WAITPID /RESTART /DIR /LOG /READY`. The setup program is
  therefore code from that server run with the player's rights; the signature ties it to whoever
  holds the key.
- On 2026-11-30 the manifest offered 0.9.0-beta.16, "Now on Ziggurat 2026.11.25", with a different
  ruleset hash from beta.12's.

## On Linux (Wine)

- Started from its setup program or by a plain double-click it runs in `~/.wine` on the game's
  default, fullscreen 640x480: a 640x480 picture in the corner of a black screen.
- `run-aow.sh net` (the launcher beside the vanilla game) starts it in the games' prefix like
  Ziggurat: Window mode, maximised, own zoom, DirectDraw off. A double-click on its `AoW.exe` and the
  setup program's menu entry both go there. The launcher writes `servers.txt` for that prefix from
  the `server:` line of `AoWNet-version.txt` when the file is missing. Its header has the reasons.
- Launch test 2026-11-30, hidden 4K display, a copy, offline: window 3840x2132 maximised, main menu
  at zoom 2.
- Not tried: connecting, a network game, the in-game update under Wine.

## Release staging

A copy of the setup program in `Ziggurat/` was listed by `re_tools/mod_manifest.py` as an added mod
file (19.5 MB). `IGNORE_GLOBS` has `AoWNet*-Setup-*.exe` since 2026-11-30.
