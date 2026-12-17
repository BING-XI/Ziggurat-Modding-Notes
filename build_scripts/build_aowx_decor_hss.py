#!/usr/bin/env python3
r"""
build_aowx_decor_hss.py -- AoWx's decoration copies in Release/Release.hss under AoWx's guids, on a
palette page of their own, Tiles > AoWx beside Surface and Underground (2026-12-06, owner: "Don't
re-ID mine then, let's create them in a new AoWx tab just for that"; moved up 2026-12-07).  The page
is build_deved_aowx_tab.py (AoWDevEd.exe, then build_zigeditor.py).

WHY  Both mods copied the surface decorations into the underground palette, and the Dirt ones onto
  the surface.  Ziggurat's copies keep their original's guid (434 guids appear twice); AoWx gave every
  copy a guid of its own.  A map stores the guid, so an AoWx map that uses those copies did not open
  here (HSEngine.TMapObject.ReadWrite raises EMapObjectResourceMissing; LoadHSMEx frees the map):
  7 of the 112 maps in Scenario/XMaps use 185 of them.  The owner kept Ziggurat's guids, so AoWx's
  are added as records of their own.

THE RECORDS  426: one for each AoWx copy whose content (every tag but 1-3) equals a Ziggurat record.
  Each is cloned from that Ziggurat record (PLAN's source guid and edit id; where Ziggurat holds two
  identical copies, either serves), so art and data are Ziggurat's own.  Three u32s are rewritten in
  place, so the record keeps its size:
    tag 1  guid       AoWx's
    tag 2  edit id    8: the id Release.hss's grid-name list gives "uCitiesMOR", a name no grid had
                      and an id no record used; build_deved_aowx_tab.py's grid has that name
    tag 3  grid slot  PLAN's slot + SHIFT (36; slots 0-35 hold build_aowx_structures_hss.py's
                      structures, since 2026-12-10): AoWx 1.37.438's layout block by block, each
                      block from a row of 4: Grass 36-179, Steppe 180-299, Desert 300-411, Snow
                      412-531, Wasteland 532-655 (his Underground Grass..Wasteland tabs, edit ids
                      8/1/2/18/12), Surface Objects 656-711 (his 20), Dirt 712-735 (his 10),
                      Underground Objects 736 (his 22: the Poison Cloud copy)
  Left out: his six TRndHexagonResource copies (class 0x20154), editor brushes no map holds.
  A slot held twice frees its first holder (TECustomResourceGrid.SetResource, 09-terrain-movement.md
  "1128-resource ceiling"): the script checks that the slots are distinct and that no other edit-id-8 record holds one.
  --aowx (default: "Age of Wonders X" beside the game root) compares each record with AoWx's; a
  difference is reported, not fatal (a later edit to either mod's original shows up there).

LOOKUP  Engine.TEResourceList.FindResource (EngineP 0x5551B0F0) returns the first record with a guid.
  These guids were in no Ziggurat record, so no existing map or save loads anything different.
  A map saved with one of them does not open in a Ziggurat release without this script.

CONTAINER  build_hss_addresource.rebuild(): appended after the last child (after
  build_moveon_events_hss.py's six), root tags past the child table bumped, CRC repaired, then
  build_hss_addresource.verify().  --undo drops them only while they are the last 426 children: undo
  any later records script first.

An AoWzEd resource save re-randomises animation phases and drops a slot tag of 0, so after one the
  dry run reports records that differ from their sources; they still count as installed.

WRITE  A new file renamed over Release.hss: a running AoWz.exe or AoWzEd.exe keeps the file it
  opened and is not stopped.  ⚠ An editor started before the apply holds the old resource list, and a
  resource save from it would drop these records: restart it first.
Dry run by default; --apply; --undo.
"""
import argparse, os, shutil, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import build_hss_addresource as ba  # noqa: E402
import hss_crc  # noqa: E402
import aowepack_patch as P  # noqa: E402

HSS = ba.HSS
GRID_NAME = "uCitiesMOR"
EDIT_ID = 8
BRUSH_CLASS = 0x20154           # TRndHexagonResource (stored class id), never cloned here

# block, AoWx guid, Ziggurat source guid, source edit id, grid slot
PLAN_TXT = """
Grass     0349785A 0A75015A 22   0
Grass     0A531444 0CBA6DB5 22   1
Grass     05BC9219 0809390E 22   2
Grass     08D44281 0CE4EC0C 22   4
Grass     0300DCCA 0000000E 22   5
Grass     0A2FA973 00000009 22   6
Grass     016D9703 01131CF5 22   8
Grass     0F1FE211 00F6F549 22   9
Grass     03479D9D 031A4930 22  10
Grass     0B9C9C95 0AC46FF1 22  11
Grass     050241B1 03A3C1FC 22  12
Grass     01042E95 04125CF1 22  14
Grass     00C9306D 05DAB9BA 22  15
Grass     0FD1DFE2 0D64B5E7 22  16
Grass     0FA48C6F 0508800A 22  17
Grass     0CA32770 0CBB0558 22  18
Grass     08135BB7 00B0767C 22  19
Grass     02ED4358 0E72A7D9 22  20
Grass     082434BC 05192701 22  21
Grass     024F03F1 07A8AA08 22  22
Grass     041E8936 0AB3F5FD 22  28
Grass     049081D2 01CC5EB6 22  29
Grass     0E59341C 078C3592 22  30
Grass     060BE3D4 0675601E 22  31
Grass     075E57A9 01D60E1C 22  32
Grass     04D8B510 00DCB250 22  33
Grass     021C0B52 08C71E93 22  34
Grass     0F774ADB 0C4FB90F 22  36
Grass     097DBAD1 0079CCCF 22  37
Grass     0C5B0F1A 01F775CD 22  38
Grass     04EBE0C8 0B36CED0 22  40
Grass     03C7D66A 0BC07755 22  41
Grass     0A4FF4D7 0000004C 22  42
Grass     048F2837 0000004D 22  43
Grass     09C93157 0000004E 22  44
Grass     0C228839 0000004F 22  45
Grass     0C3A08E0 00000050 22  46
Grass     0EC49367 06EDBADE 22  52
Grass     079F6C4B 05F7A25A 22  53
Grass     0D555DFB 08E5A006 22  54
Grass     0C86A0AE 0655277A 22  56
Grass     0AF7A16C 0DDF5267 22  57
Grass     0DFF2563 019CE549 22  58
Grass     0F623A72 0B84DA22 22  64
Grass     022A2A01 0151141A 22  65
Grass     02857706 084575C3 22  66
Grass     08AD145F 062D8030 22  67
Grass     09DFB45D 0E043CB3 22  68
Grass     0ED09696 01086287 22  72
Grass     0470CCF2 0AB673E6 22  73
Grass     0FF9D4FE 018C7003 22  74
Grass     04AFD67C 0F1D96D1 22  75
Grass     0D6F1C2F 07EC7C1C 22  76
Grass     053AAFF3 0A3E4A59 22  84
Grass     0AFDA702 045DDBC1 22  85
Grass     022ADF8F 09B5DB09 22  86
Grass     0019F48E 00D1A0B3 22  87
Grass     0B0F40C7 00146B43 22  88
Grass     0F782E29 0EAC8C44 22  89
Grass     0D7E0255 0E5CFA99 22  90
Grass     02DE1D70 02DD9F85 22  91
Grass     03067431 0000004A 22  92
Grass     0F143235 00000028 22  93
Grass     0BFE2590 00000051 22  94
Grass     0D5F1895 067EB076 22  95
Grass     0038D2EE 0EAE4611 22  96
Grass     05CF5EE6 0C1F095D 22  97
Grass     042EA3FF 06DE0E14 22  98
Grass     00F8ABBF 0B422AE8 22  99
Grass     096839BE 0B38D54F 22 100
Grass     014603FA 049DAC92 22 101
Grass     013C0C62 0D24711C 22 102
Grass     0524A0AD 0BF0190F 22 103
Grass     0DFC9962 04A07711 22 104
Grass     0CA2D531 005DB95A 22 112
Grass     0DAAE178 0D01A6CE 22 113
Grass     07E4851E 08D88573 22 114
Grass     0F14B69B 00000025 22 115
Grass     00F2AA4D 07D2E4D5 22 116
Grass     03FA5A03 0ACBBFAC 22 117
Grass     0BEF6AD4 05312B51 22 120
Grass     0D6AEA28 083F8AC6 22 121
Grass     0D9C3F0C 0881ED89 22 122
Grass     07FB20C2 00000027 22 123
Grass     0263A78E 0558BFB7 22 124
Grass     00CDE0C9 0DBBAC22 22 125
Grass     00BBF331 048689B0 22 126
Grass     0F9A1474 05A219B1 22 127
Grass     01BC950C 0BF716F7 22 128
Grass     01ED5B3E 0CECEB98 22 129
Grass     0B238A78 02190917 22 136
Grass     05DF07DC 09AD1890 22 137
Grass     0FCC510D 009A3052 22 138
Grass     033AEE47 0E05355D 22 139
Grass     0FBDECA3 0694E5D9 22 140
Grass     06DF81B6 04BB4C80 22 141
Grass     08797D53 08241305 22 142
Steppe    099EC2A3 0DD613C7 22 144
Steppe    0216E574 00000047 22 145
Steppe    07657CC5 0D95930C 22 146
Steppe    0F00FF9C 00000048 22 148
Steppe    09C05514 0000004B 22 149
Steppe    0BC6E4A7 09C19913 22 150
Steppe    0F0A27C7 0E72A89F 22 151
Steppe    0B7BC1AA 0E3AEDA4 22 152
Steppe    02A33659 0E572FF7 22 153
Steppe    0482BDFF 023632DB 22 154
Steppe    0F84A57E 02A6D58A 22 155
Steppe    0A68713C 08B6E837 22 156
Steppe    0257CB32 0A8CBFD5 22 157
Steppe    0C8F693A 0A5E592F 22 164
Steppe    07ECCCA9 07D94832 22 165
Steppe    07F94012 090FA47D 22 166
Steppe    05800C5E 0592E837 22 167
Steppe    0D59C21A 0F5D8A18 22 168
Steppe    06B1E808 03533FBE 22 169
Steppe    04E5A3EC 00738939 22 170
Steppe    0668469F 0E2DA598 22 176
Steppe    07F2485E 05354988 22 177
Steppe    0105765B 073C032B 22 178
Steppe    0680168A 02621007 22 180
Steppe    0473DAB4 0313EE15 22 181
Steppe    0D2CDFC6 0656762D 22 182
Steppe    0A79EA61 040DE5E4 22 183
Steppe    07CFD5AB 05577FEF 22 184
Steppe    009DFD5D 04A985ED 22 185
Steppe    0F249011 0ECD4524 22 186
Steppe    0B956ADC 0830CDDB 22 192
Steppe    056EA311 05FDB74E 22 193
Steppe    0FCE7759 0F6D96C7 22 194
Steppe    0FE34501 0C2A856B 22 195
Steppe    0A18928B 088404DD 22 196
Steppe    01EA847B 0608B156 22 204
Steppe    07C2656A 0ED6FBF3 22 205
Steppe    04ED8E55 08C20E46 22 206
Steppe    09B9302E 06E07C23 22 207
Steppe    046B83A9 0384FCB3 22 208
Steppe    0F48F84E 0A0647C3 22 212
Steppe    0B725FCD 0043A855 22 213
Steppe    00110685 064E196D 22 214
Steppe    075D6E5A 0E111623 22 215
Steppe    0E9434C7 0D66E9F7 22 216
Steppe    0CDED128 04678258 22 224
Steppe    0A808C4F 0D80C67A 22 225
Steppe    00DD9650 09B78E68 22 226
Steppe    005DB395 05D0B64F 22 227
Steppe    0795DE28 0C93BF0E 22 228
Steppe    08C5AC4E 0162310D 22 229
Steppe    02AC914A 0A9FCA41 22 232
Steppe    089F6175 0DFBA48A 22 233
Steppe    038C268C 081F3539 22 234
Steppe    03068541 0B5F8AE2 22 235
Steppe    0363F908 0B92C26E 22 236
Steppe    09A03F29 0217906B 22 237
Steppe    0E87AE13 0F482F97 22 238
Steppe    061029E8 093B49BC 22 239
Steppe    06B02B49 0413C3AF 22 240
Steppe    04152173 0147F9AF 22 241
Steppe    0FC39C7F 099F2CEB 22 248
Steppe    04896102 0822E759 22 249
Steppe    0E4E09CF 06CD2EC4 22 250
Steppe    0315710F 08C3C416 22 251
Steppe    06B7FD8F 04A59FF2 22 252
Steppe    0FD96550 00C8A17C 22 253
Steppe    018CBA59 0511386C 22 254
Steppe    08A3EAC0 0EE37DFC 22 260
Steppe    0CC58103 0FD07230 22 261
Desert    0F82A593 08242C29 22 264
Desert    0D1366A6 00000046 22 265
Desert    038B5F45 0F0E0F39 22 266
Desert    05853A9B 00000043 22 268
Desert    01B1848B 00000044 22 269
Desert    00AAFC79 00000045 22 270
Desert    0B4F735D 084CAADD 22 272
Desert    0D7C6216 0889CE55 22 273
Desert    03BF18F5 0C45E7ED 22 274
Desert    04CBED8E 0B677127 22 275
Desert    02F15FCA 081D4D87 22 276
Desert    0AF41336 0ECA82A5 22 277
Desert    0567ED94 01091082 22 278
Desert    05AFEFA8 06C16B0A 22 279
Desert    0748B14B 0ACE19F4 22 284
Desert    08B50DBA 071517CB 22 285
Desert    0D76C126 0E8AED38 22 286
Desert    05A7BC86 03D779A1 22 287
Desert    01B008A0 06781DE6 22 288
Desert    06677562 08FDD283 22 289
Desert    0AA3466D 0423D5D5 22 290
Desert    0C74D1E7 0AA253AB 22 296
Desert    0BC5DA88 0731EB1C 22 297
Desert    0F64E428 021C8B90 22 298
Desert    0D67318D 0EF3E675 22 304
Desert    05012FC5 024968CE 22 305
Desert    04588F1E 016F1EC9 22 306
Desert    0B797517 0000005E 22 312
Desert    01FF2137 0000005F 22 313
Desert    0EDA6515 00000060 22 314
Desert    059A3CB1 0F19BC5A 22 315
Desert    09E007FA 0DFA4307 22 316
Desert    0AD2EAA4 0DB8C1AA 22 317
Desert    0847EB3B 07FB0F97 22 324
Desert    050ECE69 0BB4DF79 22 325
Desert    0E079F90 0912BD21 22 326
Desert    0C789B96 0DF118A7 22 327
Desert    054F06F3 0233068B 22 328
Desert    04439C05 0FC0613B 22 329
Desert    0EF1F29B 004AB0EF 22 330
Desert    0233C5CC 00000056 22 336
Desert    03689100 00000061 22 337
Desert    0C57E144 00000062 22 338
Desert    030A2BDA 0000006C 22 339
Desert    04273F06 0858F762 22 340
Desert    0F79B620 0960AF6C 22 341
Desert    0ED87DE8 07725814 22 344
Desert    036FAA0D 06D2462A 22 345
Desert    02CAE104 09A3ABD7 22 346
Desert    0620B716 06106479 22 347
Desert    0A3FB5B0 02EDACE0 22 348
Desert    0174BFF4 04497920 22 349
Desert    0D654985 08EC61A4 22 350
Desert    0B15A89E 049F8479 22 351
Desert    01D8F05C 06372BDE 22 352
Desert    0D11744E 082A4F1A 22 353
Desert    0D499A4B 0E300B53 22 360
Desert    085F337B 0AEC7CF6 22 361
Desert    0CC879AB 0E4139E1 22 362
Desert    0F0A41DC 082EA969 22 363
Desert    03993915 04147F52 22 364
Desert    0A1B546C 039FF61B 22 365
Desert    03F7415F 0D57301D 22 366
Desert    0D8AD75F 0F518D17 22 372
Desert    0B498FA2 02182177 22 373
Snow      000866B5 0DC7534F 10 376
Snow      06CB978B 0000000F 10 377
Snow      04FA6BF9 0628B441 10 378
Snow      075FF360 00000010 10 380
Snow      04E97EA6 00000049 10 381
Snow      0D17B643 07CC52CA 10 382
Snow      00144895 0E81FE2E 10 384
Snow      077F916B 00000057 10 385
Snow      095B1FDC 00000058 10 386
Snow      021D9350 00000059 10 387
Snow      0D922CD4 027EBFEA 10 388
Snow      04A3E5AA 0000005A 10 389
Snow      0E772015 0000005B 10 390
Snow      0B955B71 0509C4F7 10 391
Snow      071FF878 0A80B8D7 10 392
Snow      0C874EDC 0B138477 10 393
Snow      07BC5914 0992BB2A 10 394
Snow      01404F66 04BE5D6B 10 400
Snow      0EE6EF3F 0C44939B 10 401
Snow      0EE71FC3 0BD92CCE 10 402
Snow      08886895 06962613 10 403
Snow      067178EC 08AC4420 10 404
Snow      0EF65F1E 098879A5 10 405
Snow      0655705B 0E16A17E 10 406
Snow      007AA1CC 0AFD2201 10 408
Snow      0CB2E13B 0F0D5B4A 10 409
Snow      088487AD 05B2C6F9 10 410
Snow      0D7BD624 0475F8B7 10 412
Snow      0D04A5BB 014DCC18 10 413
Snow      0AF317EF 0A07373A 10 414
Snow      0F98482F 007AC229 10 415
Snow      0A3803B2 0EE1777C 10 416
Snow      0E9CA080 016D6231 10 417
Snow      0C5E70C7 0F54B2F9 10 418
Snow      053E4367 00000079 10 424
Snow      0BB426C4 0000007A 10 425
Snow      0EAC76D9 0000007B 10 426
Snow      0FF96382 0000007C 10 427
Snow      004BD012 0000007D 10 428
Snow      0AD5F11A 0000007E 10 436
Snow      0757A186 08735685 10 437
Snow      08B84BE2 058C2FDC 10 438
Snow      0CD5B8F0 0C53F3D0 10 439
Snow      02905874 036961D8 10 440
Snow      0413ED47 02615D93 10 444
Snow      037B29A6 0640389F 10 445
Snow      091AFCC3 01739B1F 10 446
Snow      0B795691 0CBF0FDF 10 447
Snow      02963ADC 05EE00E1 10 448
Snow      0EAD608D 053A3653 10 456
Snow      0AA38E49 01C77024 10 457
Snow      0063A934 055D9B77 10 458
Snow      00D33F05 06B9A755 10 459
Snow      00000052 0314E2EB 10 460
Snow      00000078 0AC90E1A 10 461
Snow      0000007F 0D8EEC48 10 464
Snow      00000080 01EA626E 10 465
Snow      00000081 0A474D66 10 466
Snow      00000082 0F8AF185 10 467
Snow      00000083 0FF1685E 10 468
Snow      00000084 048005DA 10 469
Snow      00000085 00DD9187 10 470
Snow      00000086 0A98A524 10 471
Snow      00000087 0AC9C578 10 472
Snow      00000088 01891E5B 10 473
Snow      00000089 0BBB6BFD 10 480
Snow      0000008A 06D409B2 10 481
Snow      0000008B 01CBCDB8 10 482
Snow      0000008C 0D43BD55 10 483
Snow      0000008D 0EA74CAF 10 484
Snow      0000008E 061BE7B7 10 485
Snow      0000008F 0CB36F0A 10 486
Snow      00000090 0CAA0428 10 492
Snow      00000091 08C59BD0 10 493
Wasteland 00000092 07DB7950 10 496
Wasteland 00000093 0000000A 10 497
Wasteland 0F9C1C30 0050368B 10 498
Wasteland 0AA29B37 0000000B 10 500
Wasteland 05F4D797 0000000C 10 501
Wasteland 052DCBB4 0000000D 10 502
Wasteland 0E986F89 0AC65022 10 504
Wasteland 014FFEF3 014AAD2F 10 505
Wasteland 0AA29941 0EBF78AD 10 506
Wasteland 07C49F0A 0D6B5567 10 507
Wasteland 0930C736 0AE7154A 10 508
Wasteland 06E4C852 0ED505F5 10 509
Wasteland 075DE720 0BAA5841 10 510
Wasteland 0089FF64 00E4B0C9 10 511
Wasteland 088CE681 0ECC4395 13 514
Wasteland 09AFCA8B 046FAF8F 10 520
Wasteland 0DC3EEFE 07FFFF30 10 521
Wasteland 0B061679 0A9ED8B5 10 522
Wasteland 02091224 0288138D 10 523
Wasteland 0AAA0BB4 03AE2206 10 524
Wasteland 0B8637C9 0F24F39E 10 525
Wasteland 01B89175 05D6B9DF 10 526
Wasteland 08C4C409 00000075 10 528
Wasteland 013CFC31 00000076 10 529
Wasteland 0A4B3D39 00000077 10 530
Wasteland 0BDD4BA3 0FD6A45C 10 532
Wasteland 02F281F3 0D6EC01C 10 533
Wasteland 075C38C2 0A23E612 10 534
Wasteland 0EA80F0D 0D6CC21D 10 535
Wasteland 0A7C93C6 0140EF22 10 536
Wasteland 0456D5A1 0DA5652B 10 537
Wasteland 04E57227 0545219B 10 538
Wasteland 05142105 0035CE92 10 544
Wasteland 019AAC9D 0A26B3DD 10 545
Wasteland 09720CD2 04EE6294 10 546
Wasteland 0E712D1F 0125D169 10 547
Wasteland 0EFD0AE0 0E8515CF 10 548
Wasteland 089A8CE7 0A5CEF11 10 556
Wasteland 046DF948 0C2ABD9C 10 557
Wasteland 0CF7826C 0A81978F 10 558
Wasteland 0BFE4860 06B1EF91 10 559
Wasteland 07549F66 0F9316DA 10 560
Wasteland 098FB0C2 07030788 10 564
Wasteland 0308DECD 0436982A 10 565
Wasteland 06FCF944 0660BD97 10 566
Wasteland 06A182D9 0E6613F7 10 567
Wasteland 0CED4CFF 0A8ACC17 10 568
Wasteland 085AC302 0BC450C7 10 576
Wasteland 02E7A14C 0EC0F5E9 10 577
Wasteland 0F18C9FF 0C663FD4 10 578
Wasteland 0727ABC1 02A95F60 10 579
Wasteland 086883CA 02012722 10 580
Wasteland 06D9E838 024ABF2E 10 581
Wasteland 04C3BB9A 09B58DF9 10 584
Wasteland 0AE82EC7 0D1025A0 10 585
Wasteland 04E809E7 0FC62327 10 586
Wasteland 0D6459C7 08C63B0B 10 587
Wasteland 02841269 0BB267BB 10 588
Wasteland 08E27BD1 0B5ED16E 10 589
Wasteland 0EB825BB 0453952D 10 590
Wasteland 0BEEBD2B 0479E823 10 591
Wasteland 041A3C9F 02330833 10 592
Wasteland 0CC16D1C 08552EC0 10 593
Wasteland 0176DFD3 05CF8EC5 10 600
Wasteland 005A9EA3 0B5E8B1E 10 601
Wasteland 0C2CDEF0 0E92061D 10 602
Wasteland 015EBFB6 06732F56 10 603
Wasteland 01E63FCF 0760C8B2 10 604
Wasteland 0DE34D8D 0A78BFBE 10 605
Wasteland 075F5486 00356C3C 10 606
Wasteland 08AA42A2 064208F0 10 612
Wasteland 0347E16F 096C4FB3 10 613
Wasteland 071FD4AC 0454C5C2 10 614
Wasteland 0A2FD320 02B9794F 10 615
Wasteland 0AD202A3 0829F54D 10 616
Wasteland 03150472 09C24487 10 617
Wasteland 024D72BF 04E640EA 10 618
Wasteland 0E2B947D 004F6016 10 619
SurfObj   077EF43C 038FA6F0 22 620
SurfObj   0752270C 08393B06 22 621
SurfObj   0E666C78 00000066 20 632
SurfObj   093C5D1F 00000067 20 633
SurfObj   0B3693A1 00000068 20 634
SurfObj   0DC5346C 00000072 20 640
SurfObj   0E49299F 00000073 20 641
SurfObj   016809E2 00000074 20 642
SurfObj   0D32DA6A 00000022 20 644
SurfObj   08781958 0B328D70 20 645
SurfObj   072F313A 0C730734 20 646
SurfObj   0CA7FAE7 001F0049 20 647
SurfObj   03E78687 0CCFFF23 20 652
SurfObj   09A448E7 05E0D840 20 653
SurfObj   00103E09 07286545 20 654
SurfObj   001DD5F1 01B18A1D 20 655
SurfObj   0073D4B8 00000023 20 660
SurfObj   0838F2DB 0A0BD6EE 20 661
SurfObj   0E373ECB 0C05E669 20 662
SurfObj   0F5B44BE 00428B15 20 663
SurfObj   0E3715BC 083276AC 20 664
SurfObj   08B5AAF3 0C9695E0 20 668
SurfObj   0E511642 00C6CC28 20 669
SurfObj   04ABB510 0A6ADEC9 20 670
SurfObj   03416E56 09CB4C34 20 671
SurfObj   025E28EF 0CEAC087 20 672
Dirt      0C1CC8EF 0CA9858B 10 676
Dirt      003076F2 00000053 10 677
Dirt      0CDE8E3D 00000054 10 678
Dirt      072478F7 0FD30751 10 679
Dirt      0BD85DD8 0FFC57DD 10 680
Dirt      04E8627E 00000055 10 681
Dirt      044836F8 0000005D 10 682
Dirt      030B0F9D 0D2D3FD5 10 683
Dirt      0034C616 0B0271F0 10 684
Dirt      085BBEAD 0D65B64A 20 692
Dirt      008FA2E7 05599E7A 20 693
Dirt      098D4647 0ACDEBA5 20 694
Dirt      083D5E66 01B842BE 20 695
Dirt      07965B41 06792079 20 696
Dirt      080EE0CA 04E8485F 20 697
UgObj     074983EE 0FF2FE49 22 700
"""
SHIFT = 36                      # slots 0-35: build_aowx_structures_hss.py's structures
PLAN = [(b, int(g, 16), int(s, 16), int(e), int(sl) + SHIFT)
        for b, g, s, e, sl in (ln.split() for ln in PLAN_TXT.splitlines() if ln.strip())]
GUIDS = {p[1] for p in PLAN}


def name_ids(d):
    """the grid-name -> edit id list stored in Release.hss (CRLF names, then one u32 each)"""
    k = d.index(b"uSpeedBarMOR\r\nFastSelectMOR\r\n")
    n = struct.unpack_from("<I", d, k - 4)[0]
    names = d[k:k + n].decode("latin1").split("\r\n")[:-1]
    return dict(zip(names, struct.unpack_from("<%dI" % len(names), d, k + n)))


def tag_spans(rec):
    """{tag: (offset, length)} inside one child record (u32 class, then its tag table)"""
    f, b = ba.tbl(rec, 4)
    items = sorted(f.items(), key=lambda kv: kv[1])
    out = {}
    for i, (t, o) in enumerate(items):
        end = b + items[i + 1][1] if i + 1 < len(items) else len(rec)
        out[t] = (b + o, end - b - o)
    return out


def content(rec, skip=(1, 2, 3)):
    sp = tag_spans(rec)
    return struct.unpack_from("<I", rec, 0)[0], {t: rec[o:o + n] for t, (o, n) in sp.items() if t not in skip}


def planned(d, infos):
    by = {}
    for i in infos:
        by.setdefault((i["resid"], i["editid"]), []).append(i)
    out = {}
    for blk, g, src, ed, slot in PLAN:
        hit = by.get((src, ed), [])
        if len(hit) != 1:
            sys.exit("ABORT: %d records with guid %08X and edit id %d (the source of %08X)" % (len(hit), src, ed, g))
        i = hit[0]
        if i["cls"] == BRUSH_CLASS:
            sys.exit("ABORT: the source of %08X is a brush" % g)
        rec = bytearray(d[i["start"]:i["end"]])
        sp = tag_spans(rec)
        for t in (1, 2, 3):
            if t not in sp or sp[t][1] != 4:
                sys.exit("ABORT: source %08X has no 4-byte tag %d" % (src, t))
        struct.pack_into("<I", rec, sp[1][0], g)
        struct.pack_into("<I", rec, sp[2][0], EDIT_ID)
        struct.pack_into("<I", rec, sp[3][0], slot)
        out[g] = bytes(rec)
    return out


def compare_aowx(path, want):
    if not os.path.isfile(path):
        print("  AoWx comparison skipped: %s not found" % path)
        return
    ad = open(path, "rb").read()
    arec = {i["resid"]: ad[i["start"]:i["end"]] for i in ba.Hss(ad).all_info()}
    diff = [g for g, rec in want.items() if g not in arec or content(arec[g], (2, 3)) != content(rec, (2, 3))]
    print("  AoWx comparison: %d of %d records match AoWx's apart from edit id and slot%s"
          % (len(want) - len(diff), len(want), "" if not diff else "; differ: " + " ".join("%08X" % g for g in diff[:12])))


def running():
    """AoW programs running from the live tree (not another session's copy under /tmp)"""
    if os.name == "nt":
        return []
    return ["%s.exe (pid %d)" % (n, pid) for n in P.AOW_PROCS for pid, scratch in P._linux_aow_pids(n + ".exe")
            if not scratch]


def write(out):
    tmp = HSS + ".aowxdecor.tmp"
    with open(tmp, "wb") as fh:
        fh.write(out)
    shutil.copymode(HSS, tmp)
    os.replace(tmp, HSS)


def main():
    ap = argparse.ArgumentParser(description="AoWx's decoration copies in Release.hss")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--aowx", default=os.path.join(ba.GAME, "..", "..", "Age of Wonders X"))
    a = ap.parse_args()
    d = open(HSS, "rb").read()
    print("build_aowx_decor_hss -- %s" % HSS)
    if not hss_crc.verify(d):
        sys.exit("ABORT: Release.hss already has a bad CRC -- find out why first")
    if name_ids(d).get(GRID_NAME) != EDIT_ID:
        sys.exit("ABORT: the grid-name list does not give %s edit id %d" % (GRID_NAME, EDIT_ID))
    if len(GUIDS) != len(PLAN) or len({p[4] for p in PLAN}) != len(PLAN):
        sys.exit("ABORT: PLAN repeats a guid or a slot")
    h = ba.Hss(d)
    infos = h.all_info()
    mine = [i for i in infos if i["resid"] in GUIDS]
    slots = {p[4] for p in PLAN}
    others8 = [i for i in infos if i["editid"] == EDIT_ID and i["resid"] not in GUIDS and (i["gridpos"] or 0) in slots]
    if others8:
        sys.exit("ABORT: edit id %d slot %d is held by guid %08X" % (EDIT_ID, others8[0]["gridpos"], others8[0]["resid"]))
    want = planned(d, [i for i in infos if i["resid"] not in GUIDS])
    if mine and len(mine) != len(PLAN):
        sys.exit("ABORT: only %d of the %d records are present" % (len(mine), len(PLAN)))
    stale = [i["resid"] for i in mine if d[i["start"]:i["end"]] != want[i["resid"]]]
    state = "ABSENT" if not mine else "INSTALLED" if not stale else "INSTALLED, %d differ from their sources" % len(stale)
    blocks = {}
    for blk, _g, _s, _e, slot in PLAN:
        lo, hi, n = blocks.get(blk, (slot, slot, 0))
        blocks[blk] = (min(lo, slot), max(hi, slot), n + 1)
    for blk, (lo, hi, n) in blocks.items():
        print("  %-9s %3d records, slots %3d-%3d" % (blk, n, lo, hi))
    print("  %d records, %d bytes; state: %s (%d children)" % (len(want), sum(map(len, want.values())), state, len(infos)))
    compare_aowx(os.path.join(os.path.abspath(a.aowx), "Release", "Release.hss"), want)
    run = running()
    if run:
        print("  running from the live tree: %s -- restart it after this change" % ", ".join(run))
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return 0
    if a.apply and mine:
        print("\nalready installed -- nothing to do"); return 0
    if a.undo and not mine:
        print("\nalready absent -- nothing to do"); return 0
    if a.apply:
        new = [(p[0], want[p[1]], None, None, p[1]) for p in PLAN]
        out, _growth = ba.rebuild(d, h, infos, new)
        out = hss_crc.fix(out)
        after = ba.verify(d, out, len(PLAN))
        got = {i["resid"]: out[i["start"]:i["end"]] for i in after if i["resid"] in GUIDS}
        assert got == want, "the written records differ from the plan"
    else:
        top = sorted(i["cid"] for i in infos)[-len(PLAN):]
        if sorted(i["cid"] for i in mine) != top:
            sys.exit("ABORT: these records are not the last children -- undo the later script first")
        out, _growth = ba.rebuild(d, h, [i for i in infos if i["resid"] not in GUIDS], [])
        out = hss_crc.fix(out)
        assert hss_crc.verify(out)
        old_i = {i["cid"]: d[i["start"]:i["end"]] for i in infos if i["resid"] not in GUIDS}
        new_i = {i["cid"]: out[i["start"]:i["end"]] for i in ba.Hss(out).all_info()}
        assert old_i == new_i, "a child other than these changed"
    write(out)
    print("\n%s (%d -> %d bytes, %d children)" % ("APPLIED" if a.apply else "UNDONE", len(d), len(out),
                                                 len(ba.Hss(out).all_info())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
