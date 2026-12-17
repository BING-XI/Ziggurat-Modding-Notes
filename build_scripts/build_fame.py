#!/usr/bin/env python
r"""
build_fame.py -- Fame: a per-player reputation after Master of Magic.  AoWEPACK.dpl.
Owner's rulings 2026-12-03 (dictated; the starting numbers are his or marked "default").
The leader's card shows the number: build_fame_card.py (AoWz.exe + Int\Scenes\RelFr.ILB).

THE VALUE
    fame = the leader's level + earned fame.  The leader counts while he stands on the map
    ([leader+4] <> nil), so a Leaders-off game has base 0.  Earned fame is a new saved dword on
    TPlayer and never drops below 0.

    TPlayer grows 0xDC -> 0xF0 (instance-size dword 0x5570C4EC; no class descends from TPlayer, the
    VCL's InitInstance zero-fills by [VMT-0x1C]):
        +0xDC  earned fame                                   property id 0x70
        +0xE0  mercenary group on offer: unit id | race << 28, 0 none    0x71
        +0xE4  merchant's item on offer: item id + 1, 0 none             0x72
        +0xE8  merchant's hero: unit id                                  0x73
        +0xEC  battle XP balance, signed, not yet turned into fame       0x74
    TPlayer.ReadWrite's `call TEObject.ReadWrite` at 0x5575315A is retargeted to cave_rw, which
    streams the five with rwInteger (stream vmt +0x2C: absent id reads 0, zero writes nothing, an
    unknown id is ignored by a build without this script) and tail-jumps to the original target.

WHAT FAME DOES
    Upkeep      TPlayer.GetUpkeep 0x557520C4 returns max(0, army upkeep - fame): the turn charge
                (0x55755447), the AI's headroom (0x5573695B), the desertion wording (0x5578F2C1) and
                the exe's three displays all call it.  The Realm window's list row reads
                [player+0xC8] itself and still shows the unreduced total.
    Hero level  TPlayer.GetHeroJoinLevelMax 0x55752ACC -> jmp fame_get: a hero joins when his level
                is at most the player's fame (THero.CanJoin; GetHeroJoinChance's weights follow).
    Hero offers TPlayer.UpdateHeroJoin's tail (0x55752A5C: the waiting-period test and the 1-in-4
                roll) -> cave_turn.  Each turn start, unless a hero emerged in the last HERO_GAP
                days:  per mille = min(HERO_CAP, HERO_BASE + HERO_SLOPE * fame) * 2 / (2 + heroes),
                leader included -- Master of Magic's divisor 1.5 + 0.5 per hero employed -- against
                TAoWHSMap.Random(1000).  GetIdealHeroJoinDay / GetIdealHeroEmergeDay are no longer
                consulted; the day-1 hero of a Leaders-off game is unchanged.
                A hero the player cannot pay for emerges all the same (owner, 2026-12-03):
                MakeHeroEmerge's two `jge` past a hero whose price is not below the player's gold,
                0x557525E0 and 0x557526C7 (the first hero), are NOPs.
    Where       MakeHeroEmerge's city walk (0x5575270D) -> list_cities: only cities of the player's
                largest size or one below it (TCity size = [[city+8]+0x78], 1..4).

HOW FAME CHANGES
    Towns       City.TCity.StructureCaptured 0x557AA0A4 (EAX city, DL old owner, CL new owner; the
                engine calls it only on day > 0) -> cave_captured.  n = size - 1 (0/1/2/3).
                old owner > 0 loses n, unless the city goes to nobody with the contested bit
                ([city+0x44] bit 0) clear -- that is a raze or loot, counted below.
                new owner > 0 gains n, unless it comes from nobody with the razed bit (bit 1) set --
                that is a rebuild.  A contested city (A -> nobody -> A or B) nets out.
    Raze        City.TCity.ExecuteRaze's success branch, `call SetPlayerRelationValue` at 0x557AB467
                (ESI city, BL player) -> cave_raze.
    Loot        TCityProductionControl.NewTurn case 5, `call SetGems` at 0x557A86E1 (EAX the looter,
                [EDI+0x28] the city) -> cave_loot.
                Both: the player's race alignment (TRaceResource.GetAlignment 0x5575A028: 0-1 good,
                2-3 neutral, 4-5 evil).  Good loses the size (1..4), Evil gains it, Neutral nothing.
    Battles     (owner, 2026-12-03, replacing the first rule of 4 kills / a tier-4 kill)
                fame = (XP gained by the player's side - XP gained by the enemy side) / XP_PER_FAME,
                "gained XP counts XP gained by units that proceeded to die", ten times as much in
                an arena fight, "nothing else for battles".
                Every in-battle award goes through TCombatUnit.SetExperience 0x55725504 (VMT slot
                +0x9C of TCombatUnit and TFastCombatUnit; callers: the kill award in the cave at
                0x5580C390 behind TCombatObject.DoDamage, TDamageEffectCA.Execute, TCommandCA.Execute,
                TMindDecayCA.Execute).  Its entry (5 B) -> cave_setxp: gain = new - old XP of the
                strategic unit [unit+0x4C]; a gain > 0 in the map's own battle ([unit+8] =
                [map+0x120], which leaves a replay's objects out) is multiplied by ARENA_MULT when
                the combat's context [combat+0x30] is a TArena (build_arena.py sets it, with a nil
                callback), added to the balance [+0xEC] of the unit's side's first player and
                subtracted from the other side's.  Side: TCombatObject.GetSide; first player:
                [data+0x24] / [data+0x25] -> TCombatPlayer+8; the independents have no balance.
                TCombat.Finalize 0x55727E81 ([ebp-4] the combat; all six general registers dead)
                -> cave_battle: for both first players, balance / XP_PER_FAME (toward zero) goes
                to fame_add and the remainder stays in the balance for the next battle.  Every
                real battle passes Finalize once -- auto-resolve, manual, site, raze, arena.
                No winner is looked at: a retreat or a draw pays by the same difference.
                A kill is worth min(victim level, 10) squared + half the victim's XP (the mod's
                own award), so a hero's death now costs fame through the XP its killer gains.
                ⚠ 2026-12-16: build_hero_battle_xp.py hooks the two battle-cave resume sites,
                0x55725509 and 0x55727E87.  Keep those resume targets; if one moves, re-point
                that script.
    Elimination TPlayer.SetGameOverStatus 0x55751888 (EBX the player, [ebp-1] the new status, run
                once per player) -> cave_gameover.  On status 2 with a battle in [map+0x120] that
                the player is in, the first player of the other side gains ELIMINATE.  A leader
                killed in battle and the last army lost in battle both arrive here; an elimination
                outside a battle (spell, surrender, turn limit) pays nobody.

MERCENARIES (owner's rulings, same day)
    Each turn start from day MERC_FIRST_DAY, per mille min(MERC_CAP, MERC_BASE + MERC_SLOPE * fame)
    against TAoWHSMap.Random(1000) -> merc_offer:
      power    max = clamp(fame / 4, 1, 25); rating drawn in [(max + 1) / 2, max]
      city     as a hero offer: list_cities, one drawn
      race     every enabled race the player is Neutral or better with (TRace.GetPlayerRelation
               >= 2) that has a race resource, each equally likely
      units    while rating is left and fewer than 8: tier drawn in 1..min(4, isqrt(rating left)),
               then one unit of that tier drawn from the race's list raceRes[+0x38] (type
               humanoid or creature, no transporter); no unit of the tier -> one tier down.
               Rating left -= tier squared.  An empty group is no offer.  The player's gold does
               not limit the group (owner, 2026-12-03): an offer he cannot pay for still appears.
      price    per unit: gold cost [res+0x4C] x 100 / 75 / 50 % at Neutral / Polite / Friendly
      on map   the Crusade recipe: TArmyHS.Create, TArmy.SetPlayer(0), TAbstractUnit.Create +
               SetUnitResource + AddUnit + Release per unit, TArmyHS.PlaceEx (flags 2, spiral from
               the city's anchor hex), Activate, then TArmy.SetBehavior with Scout (4), Guard Area
               (3) or Raid (6), one in three each -- what the group does if nobody hires it.
      mark     player[+0xE0] = first unit's id (28 bits, as TUnitControl issues them) | race << 28.  cave_turn zeroes it at the player's
               next turn start: the offer lasts one turn, as a hero's does.
      event    a THeroEmergeEventLog filled by hand (player, unit id, day, text; Setup would call
               THero slots on a TUnit), added to the player's logbook and executed at once for a
               seated human.
    While the mark stands, a unit that is independent and in the anchor's army is "on offer":
      TUnit vmt +0x194 CanJoin / +0x19C OfferToJoin (cells 0x55710E40 / 0x55710E48, repointed; the
      .reloc entries stay) answer "is this the offered player", whatever the relation or AI group;
      TUnit vmt +0x198 JoinAmount (cell 0x55710E44) answers the price above for that player.
      Every other case falls through to the vanilla routines (and the 0x557821C4 cave).  THero and
      TLeader have their own VMT and are untouched.
    THeroEmergeEventLog.Execute 0x55785E84 -> cave_emerge_exec: a logged unit that is not a THero
      gets merc_show -- a TNegotiateRequestEventLog of kind 2 with no moving army, filled by
      TArmy.IncommingNegotiateRequest: the exe's party window (units, price, Accept / Attack /
      Cancel), and Accept sends the ordinary TNegotiateTE.  The stored entry stays in the logbook;
      reopened after the group was hired or has gone it does nothing.
    TProcessEventlogAIPA's `call THeroEmergeEventLog.ExecuteAI` at 0x55735D68 -> cave_emerge_ai: for
      a unit that is not a THero, merc_ai builds a THeroJoinEventLog over the army
      (TJoinEventLog.SetupJoinArmy) and runs THeroJoinEventLog.ExecuteAI: the computer player hires
      when its budget covers the price.
    After the turn the group is ordinary independents: vanilla join rules (Polite or Friendly,
    75 % of cost, never from a Guard Area group).  One stack per offer; no multi-stack offers yet.

ITEM MERCHANTS (owner's rulings, same day)
    Each turn start from day SHOP_FIRST_DAY, per mille min(SHOP_CAP, SHOP_BASE + fame / 2) against
    TAoWHSMap.Random(1000) -> merchant_offer:
      hero     one of the player's heroes or his leader, drawn; he must stand on the map
      item     TItemControl.GenerateItem 0x55794F40 over every item type and value: the engine's
               own weighted pick among the map's unowned registered items, seeded as vanilla seeds
               it (RandSeed := TAoWHSMap.Random($FFFFFF)).  It creates nothing; no free item, no offer
      price    TItem.GetObtainValue.  Above the player's gold + 2 x mana there is no offer, and
               one is owed: player[+0xE4] = 0 with player[+0xE8] = -1.  cave_turn reads that before
               it clears the marks and calls merchant_offer without the roll, which then draws only
               among items the player can pay for (GenerateItem's maximum = gold + 2 x mana) and
               stays owed while it finds none, or no hero on the map (owner, 2026-12-03: "another
               item (or a cheaper item) should proc the next turn")
      mark     player[+0xE4] = item id + 1, player[+0xE8] = the hero's unit id; cave_turn zeroes
               both at the player's next turn start
      event    a THeroEmergeEventLog with mode byte [+0x24] = 2 and the hero's unit id
    cave_emerge_exec sees mode 2 first -> merchant_show: a TMessageEventLog (title, the item's name,
      the price, the exchange rate; buttons 3 = Yes / No / Cancel, and the padding byte [log+0x27]
      = 1 by which build_fame_pay.py's exe cave relabels them: the price in gold with the gold
      glyph, the price in mana with the mana glyph, 'Refuse'), executed queued (dl = 0) with merchant_answer as its close callback (called as
      code(EAX = data, EDX = log); [log+0x26] = 3 Yes, 4 No).  merchant_send(hero id, EDX = 0 gold
      first / 1 mana first): a THeroUpdateTE with command 4, the mark's item value in [+0x18] and
      the choice in [+0x1C], through the player's token control.
    cave_emerge_ai sees mode 2 -> merchant_ai: a computer player sends the same event, gold first,
      when its gold alone is three times the price.
    THeroUpdateTE.Execute's dispatch tail 0x55789D57 -> cave_herocmd: command 4, run on every
      machine like the hero's other item commands (it is the current player's hero, no battle
      running).  If the mark still names this item and hero, the item is still unowned and `pay`
      succeeds: THero.AutoPlaceItem (the item's own slot if empty, else the first free backpack
      slot), else TAbstractAoWHSMap.DropHeroItem at the hero's hex; hero Changed; mark cleared.
    Not traced: whether THeroUpdateTE passes its current-player test in simultaneous turns.

PAYMENT IN GOLD AND MANA (owner, 2026-12-03: 1 mana worth 2 gold; "Hire/Pay with Gold, and
Hire/Pay with Mana, as two buttons", the shortfall of the chosen one made up from the other; the
same day extended to independent parties and heroes met on the map and to cities)
    Applies to every priced hire or purchase a human player accepts: a hero's offer, a mercenary
    offer, an independent party or hero met on the map, a city, a merchant.  A computer player
    keeps the vanilla gold test and payment throughout.
    funds(player)   gold + 2 x mana; mana is [[player+0x54]+0x24], set by TPlayerMagicControl.SetMana.
    pay(player, price, mode)   mode 0 gold only (vanilla); bit 0 mana may pay; bit 1 mana first.
        Nothing is taken unless funds cover the price.  Gold first: g = min(gold, price), mana for
        the rest at 2 gold each, rounded up, and one gold given back when that rounding overpays.
        Mana first: m = min(mana, price / 2), the rest in gold, or one more mana when the last odd
        gold is missing.
    offer_mana(log)   1 for a THeroJoinEventLog or a TNegotiateRequestEventLog (kind 1 a city,
        kind 2 an army) with a price [log+0x30] > 0 whose player is human.  The exe calls it too.
    The click   THeroJoinEventLog.Accept's and TNegotiateRequestEventLog.Accept's `call
        TJoinEventLog.Accept` (0x55785A24, 0x5572C7D7) -> cave_hj_accept / cave_nr_accept: an
        offer_mana log passes when funds cover [log+0x30] (accept_funds), else the message is 'Not
        enough gold and mana'; any other log goes to the vanilla gold test.
    The event   where each Accept fills its TNegotiateTE (0x55785AB9, 0x5572C832) -> cave_hj_te /
        cave_nr_te -> te_flags: on an offer_mana log, flags [TE+0x2D] |= 0x40 (mana may pay), and
        0x80 too (mana first) when the log's byte +0x35 is set -- padding in TJoinEventLog that the
        exe's mana button writes.  The flags byte is streamed raw and the engine only bit-tests it
        (bits 0, 1, 2).
    The payment   TNegotiateTE.Accept's entry 0x5572C42C (8 B; every machine) -> cave_te_accept: an
        event with bit 0x40 pays through `pay`, any other takes the vanilla gold path.
    A city   City.TCity.IncommingNegotiateOffer compares the player's gold with the offer before
        the city changes hands; its `mov eax,[eax+0xC4]` at 0x557AD2EA (6 B) -> cave_city_funds:
        funds(player) when the event has bit 0x40.  TArmy.IncommingNegotiateOffer has no such test.

THE HIRE WINDOWS' ROWS (owner, 2026-12-05; the record is build_fame_pay.py's docstring)
    ui_offer lays out and captions the button row of the exe's hero, party and city windows on
    every show, ui_click notes which pay button was clicked, ui_merchant captions the merchant's
    box.  They live here because the exe has no cave space left; the exe passes its own objects,
    a descriptor of the form and its SetGText thunk.  The offsets they use are aowInt.dpl's.

ARENA (owner, 2026-12-03): an arena fight pays ten times the battle fame (cave_setxp, above); the
    flat +1 for a win in the strongest category, which build_arena.py paid for a few hours, is gone.

RNG: synchronised draws only (TAoWHSMap.Random, pattern P1), all inside TPlayer.UpdateHeroJoin where
vanilla drew its own Random(4): the hero roll, the mercenary roll and the merchant roll; for a
mercenary group the rating, city, race, each tier, each unit and the behaviour; for a merchant the
hero and the seed for GenerateItem's one raw pick (vanilla's own bridge, P1 anchoring P2).  An owed
merchant offer skips its roll; "owed" is saved player state, the same on every machine.

NOT TESTED IN A GAME.  Unproven: whether a replay's combat units reach cave_setxp at all (the
[map+0x120] test is there in case they do); the last-army elimination reads
[combat+0x0C] and [data+0x38] while TCombat.Destroy is running (the party list is freed first,
these later); a city that flips D -> A -> D inside one battle resolution
(TCity.FinalizeCombat then UpdatePlayer) pays D back what it took, so D gains when its earned fame
was already 0; loading a save that holds a contested city may fire the town hook once.

Slot: AoWEPACK 0x55890000-0x55893FFF, exclusive.  Fixed entries (never move one):
    0x55890000 fame_get(EAX player) -> EAX          0x55890040 fame_add(EAX player, EDX delta)
    0x55890080 fame_add_idx(EAX index, EDX delta)   0x55890100 cave_rw        0x55890180 cave_upkeep
    0x55890200 cave_captured   0x55890280 fame_sack(EAX index, EDX city)
    0x55890300 cave_raze       0x55890320 cave_loot   0x55890340 cave_cities
    0x55890380 list_cities(EAX player, EDX TXYLList)  0x55890480 cave_turn
    0x558905C0 fame_side(EAX side, EDX delta, ESI TCombatData)   (the elimination award)
    0x55890600 cave_battle     0x55890780 cave_gameover
    0x55890800 find_unit(EDX id) -> EAX        0x55890840 merc_owner(EAX unit) -> EAX player or 0
    0x55890900 merc_factor(EAX player index) -> EAX per cent
    0x558909C0 cave_canjoin    0x55890A00 cave_offertojoin    0x55890A40 cave_joinamount
    0x55890AC0 merc_show(EAX log) -> AL        0x55890BC0 merc_ai(EAX log)
    0x55890C80 cave_emerge_exec   0x55890D00 cave_emerge_ai   0x55890D60 the event text
    0x55890DC0 merc_offer(EAX player, EDX fame)
    0x55891400 merchant texts   0x55891500 merchant_item(EAX hero id, EDX player index) -> EAX item,
    EDX hero, ECX player        0x558915C0 merchant_send(EAX hero id)   0x55891660 merchant_answer
    0x55891680 merchant_ai(EAX log)   0x558916E0 merchant_show(EAX log) -> AL
    0x55891800 cave_herocmd     0x558918C0 merchant_offer(EAX player, EDX fame, ECX owed)
    0x55891B00 offer_mana(EAX log) -> AL   0x55891B80 funds(EAX player) -> EAX
    0x55891BC0 pay(EAX player, EDX price, CL mode) -> AL   0x55891CC0 'Not enough gold and mana'
    0x55891D00 cave_hj_accept   0x55891D60 cave_nr_accept   0x55891D80 cave_hj_te
    0x55891DA0 cave_nr_te       0x55891DE0 cave_te_accept   0x55891E40 accept_funds
    0x55891EC0 te_flags(EAX log, EDX TNegotiateTE)           0x55891F00 cave_city_funds
    0x55891F40 side_player(EAX side, ESI TCombatData) -> EAX TPlayer or nil
    0x55891FC0 side_settle(EAX side, ESI TCombatData)        0x55892000 cave_setxp
    0x558920C0 merchant_price(EAX hero id, EDX player index) -> EAX
    0x558920E0 the row's texts  0x55892120 ui_is_mana  0x55892160 ui_find_mana  0x558921A0 ui_place
    0x558921E0 ui_caption       and the three the exe calls (build_fame_pay.py):
    0x55892240 ui_offer(EAX form, EDX descriptor, ECX SetGText) -> EAX
    0x55892400 ui_click(EAX log, EDX Sender)   0x55892440 ui_merchant(EAX form, EDX log, ECX SetGText)
The exe's caves call fame_get (build_fame_card.py) and offer_mana (build_fame_pay.py) through the
rebase delta: undo both exe scripts first.
FORWARD HAZARD: build_aowx_sky_render.py (and the sky scripts that share its slot) declare
0x55852200-0x55899FFF although their code ends at 0x55886000; their --undo, and an --apply that
replaces another of them, zero-fill that whole range, this slot included, and leave these hooks
pointing at nothing.  Undo this script before either, then re-apply it.  (Since 2026-12-06
build_aowx_sky_render.py's --apply over an earlier build of its own stops at 0x55886000.)

    python build_scripts/build_fame.py            dry run + state
    python build_scripts/build_fame.py --dis
    python build_scripts/build_fame.py --apply
    python build_scripts/build_fame.py --undo     surgical: hooks, size dword, slot zeroed
"""
import struct, sys
sys.dont_write_bytecode = True
from aowepack_patch import asm, jmp_to, run

# ---- tunables ---------------------------------------------------------------------------------
HERO_BASE, HERO_SLOPE, HERO_CAP = 100, 2, 300      # per mille: 10 % + 0.2 % per fame, at most 30 %
HERO_GAP = 2                                       # days after an emergence without a hero roll
XP_PER_FAME, ARENA_MULT = 50, 10                   # battle XP difference per fame; arena fights x 10
ELIMINATE = 10                                     # for the player who eliminates another in battle
MERC_BASE, MERC_SLOPE, MERC_CAP = 250, 5, 750      # per mille: 25 % + 0.5 % per fame, at most 75 %
MERC_FIRST_DAY = 2
MERC_POWER_DIV, MERC_POWER_MAX = 4, 25             # power rating up to fame / 4, at most 25
MERC_PCT = (100, 75, 50)                           # price at Neutral, Polite, Friendly
MERC_TEXT = "Mercenaries offer to join you"
SHOP_BASE, SHOP_CAP, SHOP_FIRST_DAY = 20, 70, 2    # per mille: 2 % + 0.05 % per fame, at most 7 %
SHOP_AI_RESERVE = 3                                # a computer player buys when gold >= 3 x price
SHOP_TEXTS = ("A merchant offers an item", "Merchant", "A merchant offers:", "Price in gold:",
              "One mana pays for two gold.")
MANA_RATE = 2                                      # gold one mana pays for; the caves shift, so 2 only
PAY_TEXT = "Not enough gold and mana"
assert MANA_RATE == 2

# ---- engine ------------------------------------------------------------------------------------
MAP, HSSET = 0x558FA040, 0x558FA044
GET_LEVEL, GET_PLAYERS, RANDOM = 0x55787740, 0x557544D0, 0x5577827C
SET_ARMY_UPKEEP = 0x557520D4
MAKE_HERO_EMERGE, GET_STRUCTURE, ADD_XYL = 0x55752520, 0x557507FC, 0x55701CD4
GET_RACE_RESOURCE, RACE_ALIGNMENT = 0x5575A0C4, 0x5575A028
EOBJECT_READWRITE, SET_RELATION_VALUE, SET_GEMS = 0x557030FC, 0x5574CDC4, 0x55751F38
IS_CLASS, COMBATOBJECT_GETSIDE, CPL_INDEXOFPLAYER = 0x557010C0, 0x55726660, 0x557288B8
VMT_TCOMBATUNIT, VMT_TUNIT = 0x55715A54, 0x55710C6C          # cells holding the VMT
VMT_THERO, CLS_ARMYHS, CLS_EMERGELOG = 0x55711FAC, 0x55713360, 0x55711E98
CLS_NEGREQ, CLS_HEROJOINLOG, IAT_XYLLIST = 0x5571CD8C, 0x55711D54, 0x558FC0E0
FIND_UNIT, RACELIST_GETRACE, RACE_RELATION = 0x5577E948, 0x5574D1F0, 0x5574CE2C
GET_UNIT_RESOURCE, UNITRES_TRANSPORT = 0x55785050, 0x55784D24
UNIT_CREATE, UNIT_SETRESOURCE = 0x5577EB28, 0x55782BE4
ARMYHS_CREATE, ARMY_SETPLAYER, ARMYHS_PLACEEX, ARMY_SETBEHAVIOR = 0x557908BC, 0x5578D690, 0x55791F58, 0x5578C590
TOBJECT_FREE, XYL_CREATE, XYL_GET, LSTR_ASG = 0x557010B8, 0x55701CB4, 0x55701CF4, 0x55701150
EVENTLOG_CREATE, LOGBOOK_ADDEVENT = 0x557FD398, 0x557FDB90
NEGREQ_CREATE, ARMY_NEGREQUEST = 0x5572C678, 0x5578FB2C
JOINLOG_CREATE, JOINLOG_SETUPARMY, HEROJOIN_EXECUTEAI = 0x5572BEC8, 0x5572C008, 0x55785900
UNIT_CANJOIN, UNIT_JOINAMOUNT, UNIT_OFFERTOJOIN = 0x557821AC, 0x55782324, 0x55782364
EMERGE_EXECUTE_RESUME, EMERGE_EXECUTEAI = 0x55785E8A, 0x55785E5C
VMT_TMESSAGELOG, MSGLOG_CREATE, IT_ALL, IAT_RANDSEED = 0x557FCD24, 0x557FE080, 0x558E803C, 0x558FB720
HEROLIST_GETHERO, GENERATE_ITEM, FIND_ITEM, ITEM_VALUE = 0x5578A208, 0x55794F40, 0x55794D84, 0x557945B4
AUTO_PLACE_ITEM, CREATE_HERO_UPDATE_TE, GET_BUSY = 0x5578901C, 0x55788C60, 0x557516D0
GET_TOKEN_CONTROL, INT_TO_STR, LSTR_CLR = 0x5570372C, 0x5570158C, 0x55701140
HEROCMD_3, HEROCMD_END = 0x55789D8D, 0x55789D96
SET_MANA, JOINLOG_ACCEPT = 0x5577C9B0, 0x5572C1C8
VMT_NEGREQ, VMT_HEROJOINLOG = 0x5571CDCC, 0x55711D94
TE_ACCEPT_GOLD, TE_ACCEPT_PAID, TE_ACCEPT_EXIT = 0x5572C434, 0x5572C48B, 0x5572C574
VMT_TARENA, H_SETXP_RESUME = 0x557D6240, 0x55725509
LSTR_CAT = 0x55701188
# the hire windows' rows (build_fame_pay.py): the two glyphs it adds to Age10.ILB, aowInt.dpl's
# TAoWComponent fields and a TAOWButton's virtual slots, TMessageDlg's form fields, and the
# offsets inside a form's descriptor
GOLD_CH, MANA_CH = 0x80, 0x81
UI_TEXTS = (" " + chr(GOLD_CH), " " + chr(MANA_CH), "Refuse")
C_VISIBLE, C_ALIGN, A_LEFTOFFSET = 0x75, 0xD4, 0x18
V_SETSIZE, V_SETWINLEFT, V_SETWIDTH, V_SETVISIBLE = 0x30, 0x58, 0x60, 0x6C
MSG_YES, MSG_NO, MSG_CANCEL, MSG_DATA = 0x8C, 0x90, 0x94, 0xB4
D_THREE, D_FOUR = 0x14, 0x2C
HJ_TE_RESUME, NR_TE_RESUME = 0x55785AC0, 0x5572C83A
TEF_MANA, TEF_MANA_FIRST = 0x40, 0x80              # TNegotiateTE flags [+0x2D]: spare bits 6 and 7
LOG_MANA = 0x35                                    # TJoinEventLog padding byte: 1 = pay mana first

FAME, F_MERC, F_ITEM, F_ITEMHERO, F_XPBANK = 0xDC, 0xE0, 0xE4, 0xE8, 0xEC
SIZE_NEW = 0xF0

SLOT = (0x55890000, 0x55894000)
E = dict(fame_get=0x55890000, fame_add=0x55890040, fame_add_idx=0x55890080, cave_rw=0x55890100,
         cave_upkeep=0x55890180, cave_captured=0x55890200, fame_sack=0x55890280,
         cave_raze=0x55890300, cave_loot=0x55890320, cave_cities=0x55890340,
         list_cities=0x55890380, cave_turn=0x55890480, fame_side=0x558905C0,
         cave_battle=0x55890600, cave_gameover=0x55890780,
         find_unit=0x55890800, merc_owner=0x55890840, merc_factor=0x55890900,
         cave_canjoin=0x558909C0, cave_offertojoin=0x55890A00, cave_joinamount=0x55890A40,
         merc_show=0x55890AC0, merc_ai=0x55890BC0, cave_emerge_exec=0x55890C80,
         cave_emerge_ai=0x55890D00, merc_text=0x55890D60, merc_offer=0x55890DC0,
         shop_text=0x55891400, merchant_item=0x55891500, merchant_send=0x558915C0,
         merchant_answer=0x55891660, merchant_ai=0x55891680, merchant_show=0x558916E0,
         cave_herocmd=0x55891800, merchant_offer=0x558918C0,
         offer_mana=0x55891B00, funds=0x55891B80, pay=0x55891BC0, pay_text=0x55891CC0,
         cave_hj_accept=0x55891D00, cave_nr_accept=0x55891D60, cave_hj_te=0x55891D80,
         cave_nr_te=0x55891DA0, cave_te_accept=0x55891DE0,
         accept_funds=0x55891E40, te_flags=0x55891EC0, cave_city_funds=0x55891F00,
         side_player=0x55891F40, side_settle=0x55891FC0, cave_setxp=0x55892000,
         merchant_price=0x558920C0, ui_text=0x558920E0, ui_is_mana=0x55892120,
         ui_find_mana=0x55892160, ui_place=0x558921A0, ui_caption=0x558921E0, ui_offer=0x55892240,
         ui_click=0x55892400, ui_merchant=0x55892440)

SRC = {}
SRC["fame_get"] = f"""
    push ebx
    mov  ebx, eax
    xor  eax, eax
    mov  edx, [ebx+0xD4]
    test edx, edx
    jz   fg_add
    cmp  dword ptr [edx+4], 0
    je   fg_add
    mov  eax, edx
    call {GET_LEVEL:#x}
    movsx eax, al
    test eax, eax
    jns  fg_add
    xor  eax, eax
fg_add:
    add  eax, [ebx+{FAME:#x}]
    pop  ebx
    ret
"""
SRC["fame_add"] = f"""
    test eax, eax
    jz   fa_ret
    add  edx, [eax+{FAME:#x}]
    jns  fa_cmp
    xor  edx, edx
fa_cmp:
    cmp  edx, [eax+{FAME:#x}]
    je   fa_ret
    mov  [eax+{FAME:#x}], edx
    mov  edx, [eax+0xC8]
    jmp  {SET_ARMY_UPKEEP:#x}
fa_ret:
    ret
"""
SRC["fame_add_idx"] = f"""
    test eax, eax
    jle  fi_ret
    push ebx
    push esi
    mov  ebx, eax
    mov  esi, edx
    call fi_anchor
fi_anchor:
    pop  ecx
    sub  ecx, fi_anchor
    mov  eax, [ecx+{MAP:#x}]
    test eax, eax
    jz   fi_out
    mov  eax, [eax+0x140]
    push eax
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    pop  ecx
    cmp  ebx, eax
    jge  fi_out
    mov  eax, ecx
    mov  edx, ebx
    call {GET_PLAYERS:#x}
    mov  edx, esi
    call {E['fame_add']:#x}
fi_out:
    pop  esi
    pop  ebx
fi_ret:
    ret
"""
SRC["cave_rw"] = "".join(f"""
    lea  edx, [ebx+{off:#x}]
    mov  ecx, {pid:#x}
    mov  eax, esi
    mov  edi, [eax]
    call dword ptr [edi+0x2C]
""" for off, pid in ((FAME, 0x70), (F_MERC, 0x71), (F_ITEM, 0x72), (F_ITEMHERO, 0x73),
                     (F_XPBANK, 0x74))) + f"""
    mov  eax, ebx
    mov  edx, esi
    jmp  {EOBJECT_READWRITE:#x}
"""
SRC["cave_upkeep"] = f"""
    push ebx
    mov  ebx, eax
    call {E['fame_get']:#x}
    mov  edx, [ebx+0xC8]
    add  edx, [ebx+0xCC]
    sub  edx, eax
    jns  up_ok
    xor  edx, edx
up_ok:
    mov  eax, edx
    pop  ebx
    ret
"""
SRC["cave_captured"] = f"""
    pushad
    movsx esi, dl
    movsx edi, cl
    mov  ebx, eax
    mov  eax, [ebx+8]
    test eax, eax
    jz   cp_done
    movzx ebp, byte ptr [eax+0x78]
    dec  ebp
    jle  cp_done
    test esi, esi
    jle  cp_gain
    cmp  edi, -1
    jne  cp_lose
    test byte ptr [ebx+0x44], 1
    jz   cp_gain
cp_lose:
    mov  eax, esi
    mov  edx, ebp
    neg  edx
    call {E['fame_add_idx']:#x}
cp_gain:
    test edi, edi
    jle  cp_done
    cmp  esi, -1
    jne  cp_take
    test byte ptr [ebx+0x44], 2
    jnz  cp_done
cp_take:
    mov  eax, edi
    mov  edx, ebp
    call {E['fame_add_idx']:#x}
cp_done:
    popad
    push ebp
    mov  ebp, esp
    add  esp, -0x18
    jmp  0x557AA0AA
"""
SRC["fame_sack"] = f"""
    test eax, eax
    jle  fs_ret
    push ebx
    push esi
    push edi
    mov  ebx, eax
    mov  esi, edx
    call fs_anchor
fs_anchor:
    pop  edi
    sub  edi, fs_anchor
    mov  eax, [edi+{MAP:#x}]
    test eax, eax
    jz   fs_out
    mov  eax, [eax+0x140]
    mov  edx, ebx
    call {GET_PLAYERS:#x}
    test eax, eax
    jz   fs_out
    movsx edx, byte ptr [eax+0xA5]
    mov  eax, [edi+{HSSET:#x}]
    mov  eax, [eax+0x54]
    call {GET_RACE_RESOURCE:#x}
    test eax, eax
    jz   fs_out
    call {RACE_ALIGNMENT:#x}
    mov  ecx, [esi+8]
    test ecx, ecx
    jz   fs_out
    movzx edx, byte ptr [ecx+0x78]
    cmp  al, 1
    jbe  fs_good
    cmp  al, 4
    je   fs_pay
    cmp  al, 5
    je   fs_pay
    jmp  fs_out
fs_good:
    neg  edx
fs_pay:
    mov  eax, ebx
    call {E['fame_add_idx']:#x}
fs_out:
    pop  edi
    pop  esi
    pop  ebx
fs_ret:
    ret
"""
SRC["cave_raze"] = f"""
    pushad
    movsx eax, bl
    mov  edx, esi
    call {E['fame_sack']:#x}
    popad
    jmp  {SET_RELATION_VALUE:#x}
"""
SRC["cave_loot"] = f"""
    pushad
    mov  edx, [edi+0x28]
    movsx eax, byte ptr [eax+0xA6]
    call {E['fame_sack']:#x}
    popad
    jmp  {SET_GEMS:#x}
"""
SRC["cave_cities"] = f"""
    mov  eax, edi
    mov  edx, [ebp-0x10]
    call {E['list_cities']:#x}
    jmp  0x55752764
"""
SRC["list_cities"] = f"""
    push ebx
    push esi
    push edi
    push ebp
    mov  ebx, eax
    mov  ebp, edx
    xor  edi, edi
    push 0
lc_pass:
    mov  eax, [ebx+0x1C]
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    mov  esi, eax
lc_loop:
    dec  esi
    js   lc_next
    mov  eax, [ebx+0x1C]
    mov  edx, esi
    call {GET_STRUCTURE:#x}
    push eax
    mov  edx, [eax]
    call dword ptr [edx+0x24]
    cmp  eax, 0x20108
    pop  eax
    jne  lc_loop
    push eax
    mov  eax, [eax+8]
    test eax, eax
    jnz  lc_size
    pop  ecx
    jmp  lc_loop
lc_size:
    movzx eax, byte ptr [eax+0x78]
    cmp  dword ptr [esp+4], 0
    jne  lc_add
    pop  ecx
    cmp  eax, edi
    jle  lc_loop
    mov  edi, eax
    jmp  lc_loop
lc_add:
    cmp  eax, edi
    jge  lc_take
    pop  ecx
    jmp  lc_loop
lc_take:
    mov  eax, [esp]
    mov  edx, [eax]
    call dword ptr [edx+0x7C]
    xchg eax, [esp]
    push eax
    mov  edx, [eax]
    call dword ptr [edx+0x78]
    xchg eax, [esp]
    mov  edx, [eax]
    call dword ptr [edx+0x74]
    mov  edx, eax
    pop  ecx
    mov  eax, ebp
    call {ADD_XYL:#x}
    jmp  lc_loop
lc_next:
    cmp  dword ptr [esp], 0
    jne  lc_done
    mov  dword ptr [esp], 1
    dec  edi
    jmp  lc_pass
lc_done:
    pop  ecx
    pop  ebp
    pop  edi
    pop  esi
    pop  ebx
    ret
"""
SRC["cave_turn"] = f"""
    push edi
    xor  eax, eax
    cmp  [ebx+{F_ITEM:#x}], eax
    jne  t_owe
    cmp  dword ptr [ebx+{F_ITEMHERO:#x}], -1
    jne  t_owe
    inc  eax
t_owe:
    push eax
    xor  eax, eax
    mov  [ebx+{F_MERC:#x}], eax
    mov  [ebx+{F_ITEM:#x}], eax
    mov  [ebx+{F_ITEMHERO:#x}], eax
    mov  eax, ebx
    call {E['fame_get']:#x}
    mov  esi, eax
    call t_anchor
t_anchor:
    pop  edi
    sub  edi, t_anchor
    mov  eax, [edi+{MAP:#x}]
    mov  eax, [eax+0x174]
    mov  edx, [ebx+0x78]
    add  edx, {HERO_GAP}
    cmp  eax, edx
    jl   t_merc
    mov  eax, [ebx+0x80]
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    lea  ecx, [eax+2]
    imul eax, esi, {HERO_SLOPE}
    add  eax, {HERO_BASE}
    cmp  eax, {HERO_CAP}
    jle  t_h1
    mov  eax, {HERO_CAP}
t_h1:
    add  eax, eax
    cdq
    idiv ecx
    push eax
    mov  edx, 1000
    mov  eax, [edi+{MAP:#x}]
    call {RANDOM:#x}
    pop  edx
    cmp  eax, edx
    jge  t_merc
    xor  edx, edx
    mov  eax, ebx
    call {MAKE_HERO_EMERGE:#x}
t_merc:
    mov  eax, [edi+{MAP:#x}]
    cmp  dword ptr [eax+0x174], {MERC_FIRST_DAY}
    jl   t_shop
    imul eax, esi, {MERC_SLOPE}
    add  eax, {MERC_BASE}
    cmp  eax, {MERC_CAP}
    jle  t_m1
    mov  eax, {MERC_CAP}
t_m1:
    push eax
    mov  edx, 1000
    mov  eax, [edi+{MAP:#x}]
    call {RANDOM:#x}
    pop  edx
    cmp  eax, edx
    jge  t_shop
    mov  eax, ebx
    mov  edx, esi
    call {E['merc_offer']:#x}
t_shop:
    pop  ecx
    mov  eax, [edi+{MAP:#x}]
    cmp  dword ptr [eax+0x174], {SHOP_FIRST_DAY}
    jl   t_done
    test ecx, ecx
    jnz  t_s2
    mov  eax, esi
    shr  eax, 1
    add  eax, {SHOP_BASE}
    cmp  eax, {SHOP_CAP}
    jle  t_s1
    mov  eax, {SHOP_CAP}
t_s1:
    push eax
    mov  edx, 1000
    mov  eax, [edi+{MAP:#x}]
    call {RANDOM:#x}
    pop  edx
    cmp  eax, edx
    jge  t_done
    xor  ecx, ecx
t_s2:
    mov  eax, ebx
    mov  edx, esi
    call {E['merchant_offer']:#x}
t_done:
    pop  edi
    jmp  0x55752A7B
"""
SRC["fame_side"] = f"""
    movzx ecx, byte ptr [esi+eax+0x24]
    mov  eax, [esi+0x38]
    test eax, eax
    jz   sd_ret
    mov  eax, [eax+8]
    cmp  ecx, [eax+8]
    jae  sd_ret
    mov  eax, [eax+4]
    mov  eax, [eax+ecx*4]
    test eax, eax
    jz   sd_ret
    movsx eax, byte ptr [eax+8]
    jmp  {E['fame_add_idx']:#x}
sd_ret:
    ret
"""
# TCombat.Finalize: settle both sides' first players' XP balances into fame
SRC["cave_battle"] = f"""
    mov  eax, [ebp-4]
    mov  esi, [eax+0xC]
    test esi, esi
    jz   b_out
    xor  eax, eax
    call {E['side_settle']:#x}
    mov  eax, 1
    call {E['side_settle']:#x}
b_out:
    mov  eax, [ebp-4]
    mov  eax, [eax+0xC]
    jmp  0x55727E87
"""
# EAX = side 0 / 1, ESI = TCombatData -> EAX = the side's first player, nil for the independents
SRC["side_player"] = f"""
    movzx ecx, byte ptr [esi+eax+0x24]
    mov  eax, [esi+0x38]
    test eax, eax
    jz   sp_no
    mov  eax, [eax+8]
    cmp  ecx, [eax+8]
    jae  sp_no
    mov  eax, [eax+4]
    mov  eax, [eax+ecx*4]
    test eax, eax
    jz   sp_no
    movsx edx, byte ptr [eax+8]
    test edx, edx
    jle  sp_no
    call sp_anchor
sp_anchor:
    pop  ecx
    sub  ecx, sp_anchor
    mov  eax, [ecx+{MAP:#x}]
    test eax, eax
    jz   sp_no
    mov  eax, [eax+0x140]
    push eax
    push edx
    mov  ecx, [eax]
    call dword ptr [ecx+0x54]
    pop  edx
    pop  ecx
    cmp  edx, eax
    jge  sp_no
    mov  eax, ecx
    jmp  {GET_PLAYERS:#x}
sp_no:
    xor  eax, eax
    ret
"""
# EAX = side, ESI = TCombatData: balance / XP_PER_FAME to fame, the remainder stays
SRC["side_settle"] = f"""
    call {E['side_player']:#x}
    test eax, eax
    jz   ss_ret
    push ebx
    mov  ecx, eax
    mov  eax, [ecx+{F_XPBANK:#x}]
    cdq
    mov  ebx, {XP_PER_FAME}
    idiv ebx
    pop  ebx
    mov  [ecx+{F_XPBANK:#x}], edx
    test eax, eax
    jz   ss_ret
    mov  edx, eax
    mov  eax, ecx
    jmp  {E['fame_add']:#x}
ss_ret:
    ret
"""
# TCombatUnit.SetExperience's entry: EAX = the combat unit, EDX = its new XP
SRC["cave_setxp"] = f"""
    push eax
    push edx
    push ebx
    push esi
    push edi
    mov  ebx, eax
    mov  edi, edx
    mov  eax, [ebx+0x4C]
    test eax, eax
    jz   sx_go
    mov  ecx, [eax]
    call dword ptr [ecx+0x15C]
    sub  edi, eax
    jle  sx_go
    mov  eax, [ebx+8]
    test eax, eax
    jz   sx_go
    call sx_anchor
sx_anchor:
    pop  edx
    sub  edx, sx_anchor
    mov  ecx, [edx+{MAP:#x}]
    test ecx, ecx
    jz   sx_go
    cmp  eax, [ecx+0x120]
    jne  sx_go
    mov  esi, [eax+0xC]
    test esi, esi
    jz   sx_go
    mov  ecx, [eax+0x30]
    test ecx, ecx
    jz   sx_side
    lea  edx, [edx+{VMT_TARENA:#x}]
    cmp  [ecx], edx
    jne  sx_side
    imul edi, edi, {ARENA_MULT}
sx_side:
    mov  eax, ebx
    call {COMBATOBJECT_GETSIDE:#x}
    cmp  al, 1
    ja   sx_go
    movzx ebx, al
    mov  eax, ebx
    call {E['side_player']:#x}
    test eax, eax
    jz   sx_other
    add  [eax+{F_XPBANK:#x}], edi
sx_other:
    mov  eax, ebx
    xor  eax, 1
    call {E['side_player']:#x}
    test eax, eax
    jz   sx_go
    sub  [eax+{F_XPBANK:#x}], edi
sx_go:
    pop  edi
    pop  esi
    pop  ebx
    pop  edx
    pop  eax
    mov  eax, [eax+0x4C]
    mov  ecx, [eax]
    jmp  {H_SETXP_RESUME:#x}
"""
SRC["cave_gameover"] = f"""
    cmp  byte ptr [ebp-1], 2
    jne  go_done
    call go_anchor
go_anchor:
    pop  esi
    sub  esi, go_anchor
    mov  eax, [esi+{MAP:#x}]
    test eax, eax
    jz   go_done
    mov  eax, [eax+0x120]
    test eax, eax
    jz   go_done
    mov  esi, [eax+0xC]
    test esi, esi
    jz   go_done
    mov  eax, [esi+0x38]
    test eax, eax
    jz   go_done
    mov  dl, [ebx+0xA6]
    call {CPL_INDEXOFPLAYER:#x}
    test eax, eax
    js   go_done
    mov  ecx, [esi+0x38]
    mov  ecx, [ecx+8]
    mov  ecx, [ecx+4]
    mov  eax, [ecx+eax*4]
    movzx eax, byte ptr [eax+0xA]
    xor  eax, 1
    cmp  eax, 1
    ja   go_done
    mov  edx, {ELIMINATE}
    call {E['fame_side']:#x}
go_done:
    mov  al, [ebp-1]
    mov  [ebx+0x44], al
    jmp  0x5575188E
"""
SRC["find_unit"] = f"""
    call fu_anchor
fu_anchor:
    pop  eax
    sub  eax, fu_anchor
    mov  eax, [eax+{MAP:#x}]
    test eax, eax
    jz   fu_ret
    mov  eax, [eax+0xFC]
    jmp  {FIND_UNIT:#x}
fu_ret:
    ret
"""
SRC["merc_owner"] = f"""
    cmp  byte ptr [eax+0x24], 0
    jne  mo_zero
    mov  ecx, [eax+4]
    test ecx, ecx
    jz   mo_zero
    push ebx
    push esi
    push edi
    push ebp
    mov  ebp, ecx
    call mo_anchor
mo_anchor:
    pop  edi
    sub  edi, mo_anchor
    mov  eax, [edi+{MAP:#x}]
    test eax, eax
    jz   mo_none
    mov  esi, [eax+0x140]
    mov  eax, esi
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    mov  ebx, eax
mo_loop:
    dec  ebx
    jle  mo_none
    mov  eax, esi
    mov  edx, ebx
    call {GET_PLAYERS:#x}
    test eax, eax
    jz   mo_loop
    mov  edx, [eax+{F_MERC:#x}]
    and  edx, 0xFFFFFFF
    jz   mo_loop
    mov  eax, [edi+{MAP:#x}]
    mov  eax, [eax+0xFC]
    call {FIND_UNIT:#x}
    test eax, eax
    jz   mo_loop
    cmp  [eax+4], ebp
    jne  mo_loop
    mov  eax, ebx
    jmp  mo_ret
mo_none:
    xor  eax, eax
mo_ret:
    pop  ebp
    pop  edi
    pop  esi
    pop  ebx
    ret
mo_zero:
    xor  eax, eax
    ret
"""
SRC["merc_factor"] = f"""
    push ebx
    push edi
    mov  ebx, eax
    call mf_anchor
mf_anchor:
    pop  edi
    sub  edi, mf_anchor
    mov  eax, [edi+{MAP:#x}]
    mov  eax, [eax+0x140]
    mov  edx, ebx
    call {GET_PLAYERS:#x}
    mov  ecx, {MERC_PCT[0]}
    test eax, eax
    jz   mf_ret
    mov  edx, [eax+{F_MERC:#x}]
    shr  edx, 28
    mov  eax, [edi+{MAP:#x}]
    mov  eax, [eax+0x144]
    call {RACELIST_GETRACE:#x}
    mov  ecx, {MERC_PCT[0]}
    test eax, eax
    jz   mf_ret
    mov  edx, ebx
    call {RACE_RELATION:#x}
    mov  ecx, {MERC_PCT[0]}
    cmp  al, 3
    jb   mf_ret
    mov  ecx, {MERC_PCT[1]}
    je   mf_ret
    mov  ecx, {MERC_PCT[2]}
mf_ret:
    mov  eax, ecx
    pop  edi
    pop  ebx
    ret
"""
SRC["cave_canjoin"] = f"""
    push eax
    push edx
    call {E['merc_owner']:#x}
    test eax, eax
    jz   cj_van
    pop  edx
    pop  ecx
    cmp  al, dl
    sete al
    ret
cj_van:
    pop  edx
    pop  eax
    jmp  {UNIT_CANJOIN:#x}
"""
SRC["cave_offertojoin"] = f"""
    push eax
    push edx
    call {E['merc_owner']:#x}
    test eax, eax
    jz   oj_van
    pop  edx
    pop  ecx
    cmp  al, dl
    sete al
    ret
oj_van:
    pop  edx
    pop  eax
    jmp  {UNIT_OFFERTOJOIN:#x}
"""
SRC["cave_joinamount"] = f"""
    push ebx
    push esi
    mov  ebx, eax
    movsx esi, dl
    call {E['merc_owner']:#x}
    test eax, eax
    jz   ja_van
    cmp  eax, esi
    jne  ja_van
    mov  eax, [ebx+0x40]
    mov  eax, [eax+0x4C]
    push eax
    mov  eax, esi
    call {E['merc_factor']:#x}
    pop  edx
    imul eax, edx
    xor  edx, edx
    mov  ecx, 100
    div  ecx
    pop  esi
    pop  ebx
    ret
ja_van:
    mov  eax, ebx
    mov  edx, esi
    pop  esi
    pop  ebx
    jmp  {UNIT_JOINAMOUNT:#x}
"""
SRC["merc_show"] = f"""
    push ebx
    push esi
    push edi
    mov  ebx, eax
    mov  edx, [ebx+0x18]
    call {E['find_unit']:#x}
    test eax, eax
    jz   ms_no
    cmp  byte ptr [eax+0x24], 0
    jne  ms_no
    mov  esi, [eax+4]
    test esi, esi
    jz   ms_no
    mov  dl, [ebx+0x10]
    mov  ecx, [eax]
    call dword ptr [ecx+0x19C]
    test al, al
    jz   ms_no
    call ms_anchor
ms_anchor:
    pop  edi
    sub  edi, ms_anchor
    mov  eax, [edi+{CLS_NEGREQ:#x}]
    mov  dl, 1
    xor  ecx, ecx
    call {NEGREQ_CREATE:#x}
    mov  edi, eax
    mov  al, [ebx+0x10]
    mov  [edi+0x10], al
    mov  al, [esi+0x13]
    mov  [edi+0x3C], al
    mov  al, [esi+0x14]
    mov  [edi+0x3D], al
    mov  al, [esi+0x15]
    mov  [edi+0x3E], al
    mov  eax, esi
    mov  edx, edi
    call {ARMY_NEGREQUEST:#x}
    push 0
    push 0
    xor  ecx, ecx
    mov  dl, 1
    mov  eax, edi
    mov  esi, [eax]
    call dword ptr [esi+0x70]
    mov  eax, edi
    mov  edx, [eax]
    call dword ptr [edx+0x2C]
    mov  al, 1
    jmp  ms_ret
ms_no:
    xor  eax, eax
ms_ret:
    pop  edi
    pop  esi
    pop  ebx
    ret
"""
SRC["merc_ai"] = f"""
    push ebx
    push esi
    push edi
    mov  ebx, eax
    mov  edx, [ebx+0x18]
    call {E['find_unit']:#x}
    test eax, eax
    jz   ma_out
    cmp  byte ptr [eax+0x24], 0
    jne  ma_out
    mov  esi, [eax+4]
    test esi, esi
    jz   ma_out
    mov  dl, [ebx+0x10]
    mov  ecx, [eax]
    call dword ptr [ecx+0x19C]
    test al, al
    jz   ma_out
    call ma_anchor
ma_anchor:
    pop  edi
    sub  edi, ma_anchor
    mov  eax, [edi+{CLS_HEROJOINLOG:#x}]
    mov  dl, 1
    xor  ecx, ecx
    call {JOINLOG_CREATE:#x}
    mov  edi, eax
    mov  eax, [ebx+0xC]
    mov  [edi+0x28], eax
    mov  al, [edi+0x34]
    push eax
    mov  cl, [ebx+0x10]
    mov  edx, esi
    mov  eax, edi
    call {JOINLOG_SETUPARMY:#x}
    mov  eax, edi
    call {HEROJOIN_EXECUTEAI:#x}
    mov  eax, edi
    mov  edx, [eax]
    call dword ptr [edx+0x2C]
ma_out:
    xor  eax, eax
    pop  edi
    pop  esi
    pop  ebx
    ret
"""
SRC["cave_emerge_exec"] = f"""
    cmp  byte ptr [eax+0x24], 2
    jne  ee_unit
    call {E['merchant_show']:#x}
    ret  8
ee_unit:
    push eax
    push edx
    push ecx
    mov  edx, [eax+0x18]
    call {E['find_unit']:#x}
    test eax, eax
    jz   ee_van
    call ee_anchor
ee_anchor:
    pop  edx
    sub  edx, ee_anchor
    mov  edx, [edx+{VMT_THERO:#x}]
    call {IS_CLASS:#x}
    test al, al
    jnz  ee_van
    pop  ecx
    pop  edx
    pop  eax
    call {E['merc_show']:#x}
    ret  8
ee_van:
    pop  ecx
    pop  edx
    pop  eax
    push ebp
    mov  ebp, esp
    add  esp, -0x14
    jmp  {EMERGE_EXECUTE_RESUME:#x}
"""
SRC["cave_emerge_ai"] = f"""
    cmp  byte ptr [eax+0x24], 2
    je   ea_shop
    push eax
    mov  edx, [eax+0x18]
    call {E['find_unit']:#x}
    test eax, eax
    jz   ea_van
    call ea_anchor
ea_anchor:
    pop  edx
    sub  edx, ea_anchor
    mov  edx, [edx+{VMT_THERO:#x}]
    call {IS_CLASS:#x}
    test al, al
    jnz  ea_van
    pop  eax
    jmp  {E['merc_ai']:#x}
ea_van:
    pop  eax
    jmp  {EMERGE_EXECUTEAI:#x}
ea_shop:
    jmp  {E['merchant_ai']:#x}
"""
# frame: -4 player, -8 rating left, -0xC load delta, -0x10 city list, -0x14 packed x/y/level,
# -0x18 race, -0x1C race resource, -0x20 units so far, -0x24 price so far, -0x28 per cent,
# -0x2C gold, -0x30 sprite, -0x34 army, -0x38 tier, -0x3C wanted ordinal, -0x5C..-0x40 unit
# resource indices [8], -0x60 chosen index, -0x64 its price
SRC["merc_offer"] = f"""
    push ebp
    mov  ebp, esp
    sub  esp, 0x64
    push ebx
    push esi
    push edi
    mov  [ebp-4], eax
    mov  [ebp-8], edx
    call mk_anchor
mk_anchor:
    pop  eax
    sub  eax, mk_anchor
    mov  [ebp-0xC], eax
    mov  eax, [ebp-8]
    test eax, eax
    jns  mk_r0
    xor  eax, eax
mk_r0:
    xor  edx, edx
    mov  ecx, {MERC_POWER_DIV}
    div  ecx
    cmp  eax, {MERC_POWER_MAX}
    jle  mk_r1
    mov  eax, {MERC_POWER_MAX}
mk_r1:
    cmp  eax, 1
    jge  mk_r2
    mov  eax, 1
mk_r2:
    mov  ebx, eax
    lea  esi, [eax+1]
    shr  esi, 1
    mov  edx, ebx
    sub  edx, esi
    inc  edx
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    call {RANDOM:#x}
    add  eax, esi
    mov  [ebp-8], eax
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{IAT_XYLLIST:#x}]
    mov  dl, 1
    call {XYL_CREATE:#x}
    mov  [ebp-0x10], eax
    mov  edx, eax
    mov  eax, [ebp-4]
    call {E['list_cities']:#x}
    mov  eax, [ebp-0x10]
    mov  edx, [eax+8]
    test edx, edx
    jnz  mk_city
    call {TOBJECT_FREE:#x}
    jmp  mk_out
mk_city:
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    call {RANDOM:#x}
    mov  edx, eax
    mov  eax, [ebp-0x10]
    call {XYL_GET:#x}
    mov  [ebp-0x14], eax
    mov  eax, [ebp-0x10]
    call {TOBJECT_FREE:#x}
    xor  edi, edi
    mov  dword ptr [ebp-0x18], -1
    mov  dword ptr [ebp-0x3C], -1
mk_racepass:
    xor  esi, esi
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    mov  eax, [eax+0x144]
    mov  eax, [eax+8]
    mov  ebx, [eax+8]
mk_raceloop:
    dec  ebx
    js   mk_raceend
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    mov  eax, [eax+0x144]
    mov  edx, ebx
    call {RACELIST_GETRACE:#x}
    test eax, eax
    jz   mk_raceloop
    cmp  byte ptr [eax+0x14], 0
    je   mk_raceloop
    mov  edx, [ebp-4]
    mov  dl, [edx+0xA6]
    call {RACE_RELATION:#x}
    cmp  al, 2
    jb   mk_raceloop
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{HSSET:#x}]
    mov  eax, [eax+0x54]
    mov  edx, ebx
    call {GET_RACE_RESOURCE:#x}
    test eax, eax
    jz   mk_raceloop
    cmp  esi, [ebp-0x3C]
    jne  mk_racenext
    mov  [ebp-0x18], ebx
    mov  [ebp-0x1C], eax
mk_racenext:
    inc  esi
    jmp  mk_raceloop
mk_raceend:
    test edi, edi
    jnz  mk_racedone
    test esi, esi
    jz   mk_out
    mov  edx, esi
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    call {RANDOM:#x}
    mov  [ebp-0x3C], eax
    inc  edi
    jmp  mk_racepass
mk_racedone:
    cmp  dword ptr [ebp-0x18], -1
    je   mk_out
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    mov  eax, [eax+0x144]
    mov  edx, [ebp-0x18]
    call {RACELIST_GETRACE:#x}
    mov  edx, [ebp-4]
    mov  dl, [edx+0xA6]
    call {RACE_RELATION:#x}
    mov  ecx, {MERC_PCT[0]}
    cmp  al, 3
    jb   mk_pct
    mov  ecx, {MERC_PCT[1]}
    je   mk_pct
    mov  ecx, {MERC_PCT[2]}
mk_pct:
    mov  [ebp-0x28], ecx
    xor  eax, eax
    mov  [ebp-0x20], eax
    mov  [ebp-0x24], eax
mk_unit:
    cmp  dword ptr [ebp-0x20], 8
    jge  mk_built
    mov  eax, [ebp-8]
    xor  ecx, ecx
    cmp  eax, 1
    jl   mk_built
    inc  ecx
    cmp  eax, 4
    jl   mk_tmax
    inc  ecx
    cmp  eax, 9
    jl   mk_tmax
    inc  ecx
    cmp  eax, 16
    jl   mk_tmax
    inc  ecx
mk_tmax:
    mov  edx, ecx
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    call {RANDOM:#x}
    inc  eax
    mov  [ebp-0x38], eax
mk_tier:
    mov  dword ptr [ebp-0x3C], -1
    xor  edi, edi
mk_candpass:
    xor  esi, esi
    mov  eax, [ebp-0x1C]
    mov  eax, [eax+0x38]
    mov  ebx, [eax+8]
mk_candloop:
    dec  ebx
    js   mk_candend
    mov  eax, [ebp-0x1C]
    mov  eax, [eax+0x38]
    mov  eax, [eax+4]
    mov  edx, [eax+ebx*4]
    cmp  edx, -1
    je   mk_candloop
    push edx
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{HSSET:#x}]
    mov  eax, [eax+0x5C]
    call {GET_UNIT_RESOURCE:#x}
    pop  edx
    test eax, eax
    jz   mk_candloop
    cmp  byte ptr [eax+0x30], 1
    ja   mk_candloop
    movzx ecx, byte ptr [eax+0x2F]
    cmp  ecx, [ebp-0x38]
    jne  mk_candloop
    push edx
    push eax
    call {UNITRES_TRANSPORT:#x}
    mov  ecx, eax
    pop  eax
    pop  edx
    test ecx, ecx
    jnz  mk_candloop
    cmp  esi, [ebp-0x3C]
    jne  mk_candnext
    mov  [ebp-0x60], edx
    mov  eax, [eax+0x4C]
    imul eax, [ebp-0x28]
    xor  edx, edx
    mov  ecx, 100
    div  ecx
    mov  [ebp-0x64], eax
mk_candnext:
    inc  esi
    jmp  mk_candloop
mk_candend:
    test edi, edi
    jnz  mk_picked
    test esi, esi
    jnz  mk_candroll
    dec  dword ptr [ebp-0x38]
    jg   mk_tier
    jmp  mk_built
mk_candroll:
    mov  edx, esi
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    call {RANDOM:#x}
    mov  [ebp-0x3C], eax
    inc  edi
    jmp  mk_candpass
mk_picked:
    mov  eax, [ebp-0x24]
    add  eax, [ebp-0x64]
    mov  [ebp-0x24], eax
    mov  ecx, [ebp-0x20]
    mov  edx, [ebp-0x60]
    mov  [ebp+ecx*4-0x5C], edx
    inc  dword ptr [ebp-0x20]
    mov  eax, [ebp-0x38]
    imul eax, eax
    sub  [ebp-8], eax
    jmp  mk_unit
mk_built:
    cmp  dword ptr [ebp-0x20], 0
    je   mk_out
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{CLS_ARMYHS:#x}]
    mov  dl, 1
    xor  ecx, ecx
    call {ARMYHS_CREATE:#x}
    mov  [ebp-0x30], eax
    mov  eax, [eax+0x1C]
    mov  [ebp-0x34], eax
    xor  edx, edx
    call {ARMY_SETPLAYER:#x}
    xor  esi, esi
mk_add:
    cmp  esi, [ebp-0x20]
    jge  mk_place
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{VMT_TUNIT:#x}]
    mov  dl, 1
    xor  ecx, ecx
    call {UNIT_CREATE:#x}
    mov  ebx, eax
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{HSSET:#x}]
    mov  eax, [eax+0x5C]
    mov  edx, [ebp+esi*4-0x5C]
    call {GET_UNIT_RESOURCE:#x}
    mov  edx, eax
    mov  eax, ebx
    call {UNIT_SETRESOURCE:#x}
    mov  eax, [ebp-0x34]
    mov  edx, ebx
    mov  ecx, [eax]
    call dword ptr [ecx+0xAC]
    mov  eax, ebx
    mov  edx, [eax]
    call dword ptr [edx+0x2C]
    inc  esi
    jmp  mk_add
mk_place:
    mov  eax, [ebp-0x14]
    mov  ecx, eax
    shr  ecx, 16
    push ecx
    push 2
    mov  ecx, eax
    shr  ecx, 8
    mov  edx, eax
    mov  eax, [ebp-0x30]
    call {ARMYHS_PLACEEX:#x}
    test al, al
    jnz  mk_placed
    mov  eax, [ebp-0x30]
    call {TOBJECT_FREE:#x}
    jmp  mk_out
mk_placed:
    mov  eax, [ebp-0x30]
    mov  edx, [eax]
    call dword ptr [edx+0xE0]
    mov  edx, 3
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    call {RANDOM:#x}
    mov  ecx, 4
    test eax, eax
    jz   mk_beh
    mov  ecx, 3
    dec  eax
    jz   mk_beh
    mov  ecx, 6
mk_beh:
    mov  eax, [ebp-0x34]
    mov  edx, 0xFF
    call {ARMY_SETBEHAVIOR:#x}
    mov  eax, [ebp-0x34]
    mov  eax, [eax+8]
    mov  eax, [eax+4]
    mov  eax, [eax]
    mov  eax, [eax+0x18]
    and  eax, 0xFFFFFFF
    mov  edx, [ebp-0x18]
    shl  edx, 28
    or   eax, edx
    mov  edx, [ebp-4]
    mov  [edx+{F_MERC:#x}], eax
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{CLS_EMERGELOG:#x}]
    mov  dl, 1
    xor  ecx, ecx
    call {EVENTLOG_CREATE:#x}
    mov  ebx, eax
    mov  edx, [ebp-4]
    mov  al, [edx+0xA6]
    mov  [ebx+0x10], al
    mov  eax, [edx+{F_MERC:#x}]
    and  eax, 0xFFFFFFF
    mov  [ebx+0x18], eax
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{MAP:#x}]
    mov  eax, [eax+0x174]
    mov  [ebx+0x1C], eax
    mov  byte ptr [ebx+0x24], 0
    lea  eax, [ebx+0x20]
    mov  edx, [ebp-0xC]
    lea  edx, [edx+{E['merc_text'] + 8:#x}]
    call {LSTR_ASG:#x}
    mov  eax, [ebp-4]
    mov  eax, [eax+0xD8]
    mov  edx, ebx
    call {LOGBOOK_ADDEVENT:#x}
    mov  edx, [ebp-4]
    mov  al, [edx+0xA6]
    mov  ecx, [ebp-0xC]
    mov  ecx, [ecx+{MAP:#x}]
    cmp  al, [ecx+0xA5]
    jne  mk_norun
    cmp  byte ptr [edx+0xA7], 0
    jne  mk_norun
    push 0
    push 0
    xor  ecx, ecx
    xor  edx, edx
    mov  eax, ebx
    mov  esi, [eax]
    call dword ptr [esi+0x70]
mk_norun:
    mov  eax, ebx
    mov  edx, [eax]
    call dword ptr [edx+0x2C]
mk_out:
    pop  edi
    pop  esi
    pop  ebx
    mov  esp, ebp
    pop  ebp
    ret
"""


SHOP_OFF = {}
_blob = bytearray()
for _i, _t in enumerate(SHOP_TEXTS):
    while len(_blob) % 4:
        _blob += b"\0"
    SHOP_OFF[_i] = E["shop_text"] + len(_blob) + 8          # address of the characters
    _blob += struct.pack("<iI", -1, len(_t)) + _t.encode("latin1") + b"\0"
SHOP_BLOB = bytes(_blob)
L_LINE, L_TITLE, L_OFFERS, L_PRICE, L_BUY = (SHOP_OFF[i] for i in range(5))

SRC["merchant_item"] = f"""
    push ebx
    push esi
    push edi
    mov  esi, eax
    mov  ebx, edx
    test ebx, ebx
    jle  mi_no
    call mi_anchor
mi_anchor:
    pop  edi
    sub  edi, mi_anchor
    mov  eax, [edi+{MAP:#x}]
    test eax, eax
    jz   mi_no
    mov  eax, [eax+0x140]
    mov  edx, ebx
    call {GET_PLAYERS:#x}
    test eax, eax
    jz   mi_no
    mov  ebx, eax
    cmp  dword ptr [ebx+{F_ITEM:#x}], 0
    je   mi_no
    cmp  [ebx+{F_ITEMHERO:#x}], esi
    jne  mi_no
    mov  edx, esi
    mov  eax, [edi+{MAP:#x}]
    mov  eax, [eax+0xFC]
    call {FIND_UNIT:#x}
    test eax, eax
    jz   mi_no
    mov  esi, eax
    mov  dl, [ebx+0xA6]
    cmp  dl, [esi+0x24]
    jne  mi_no
    cmp  dword ptr [esi+4], 0
    je   mi_no
    mov  edx, [ebx+{F_ITEM:#x}]
    dec  edx
    mov  eax, [edi+{MAP:#x}]
    mov  eax, [eax+0xF4]
    call {FIND_ITEM:#x}
    test eax, eax
    jz   mi_no
    cmp  dword ptr [eax+0x20], 1
    jne  mi_no
    mov  edx, esi
    mov  ecx, ebx
    jmp  mi_ret
mi_no:
    xor  eax, eax
mi_ret:
    pop  edi
    pop  esi
    pop  ebx
    ret
"""
SRC["merchant_send"] = f"""
    push ebx
    push esi
    push edi
    push ebp
    mov  ebp, edx
    mov  edx, eax
    call {E['find_unit']:#x}
    test eax, eax
    jz   sn_out
    mov  esi, eax
    movsx ebx, byte ptr [esi+0x24]
    mov  eax, [esi+0x18]
    mov  edx, ebx
    call {E['merchant_item']:#x}
    test eax, eax
    jz   sn_out
    mov  edi, ecx
    mov  eax, edi
    call {GET_BUSY:#x}
    test al, al
    jnz  sn_out
    mov  eax, esi
    call {CREATE_HERO_UPDATE_TE:#x}
    mov  byte ptr [eax+0x14], 4
    mov  edx, [edi+{F_ITEM:#x}]
    mov  [eax+0x18], edx
    mov  [eax+0x1C], ebp
    mov  esi, eax
    call sn_anchor
sn_anchor:
    pop  eax
    sub  eax, sn_anchor
    mov  eax, [eax+{MAP:#x}]
    mov  eax, [eax+0x23C]
    mov  edx, ebx
    call {GET_TOKEN_CONTROL:#x}
    mov  edx, esi
    mov  ecx, [eax]
    call dword ptr [ecx+0x10]
    mov  eax, esi
    mov  edx, [eax]
    call dword ptr [edx+0x2C]
sn_out:
    pop  ebp
    pop  edi
    pop  esi
    pop  ebx
    ret
"""
SRC["merchant_answer"] = f"""
    mov  cl, [edx+0x26]
    xor  edx, edx
    cmp  cl, 3
    je   {E['merchant_send']:#x}
    inc  edx
    cmp  cl, 4
    je   {E['merchant_send']:#x}
    ret
"""
SRC["merchant_ai"] = f"""
    push ebx
    mov  ebx, eax
    mov  eax, [ebx+0x18]
    movsx edx, byte ptr [ebx+0x10]
    call {E['merchant_item']:#x}
    test eax, eax
    jz   mai_out
    push ecx
    call {ITEM_VALUE:#x}
    pop  ecx
    imul eax, eax, {SHOP_AI_RESERVE}
    cmp  eax, [ecx+0xC4]
    jg   mai_out
    mov  eax, [ebx+0x18]
    xor  edx, edx
    call {E['merchant_send']:#x}
mai_out:
    xor  eax, eax
    pop  ebx
    ret
"""
# frame: -4 load delta, -8 item, -0xC string temporary
SRC["merchant_show"] = f"""
    push ebp
    mov  ebp, esp
    sub  esp, 0xC
    push ebx
    push esi
    push edi
    mov  ebx, eax
    xor  eax, eax
    mov  [ebp-0xC], eax
    mov  eax, [ebx+0x18]
    movsx edx, byte ptr [ebx+0x10]
    call {E['merchant_item']:#x}
    test eax, eax
    jz   sh_no
    mov  [ebp-8], eax
    call sh_anchor
sh_anchor:
    pop  eax
    sub  eax, sh_anchor
    mov  [ebp-4], eax
    lea  eax, [eax+{VMT_TMESSAGELOG:#x}]
    mov  dl, 1
    xor  ecx, ecx
    call {MSGLOG_CREATE:#x}
    mov  esi, eax
    mov  al, [ebx+0x10]
    mov  [esi+0x10], al
    mov  byte ptr [esi+0x25], 3
    mov  byte ptr [esi+0x27], 1
    lea  eax, [esi+0x18]
    mov  edx, [ebp-4]
    lea  edx, [edx+{L_TITLE:#x}]
    call {LSTR_ASG:#x}
    mov  edi, [esi+0x20]
    mov  eax, edi
    mov  edx, [ebp-4]
    lea  edx, [edx+{L_OFFERS:#x}]
    mov  ecx, [eax]
    call dword ptr [ecx+0x34]
    mov  eax, edi
    mov  edx, [ebp-8]
    mov  edx, [edx+0x18]
    mov  ecx, [eax]
    call dword ptr [ecx+0x34]
    mov  eax, edi
    mov  edx, [ebp-4]
    lea  edx, [edx+{L_PRICE:#x}]
    mov  ecx, [eax]
    call dword ptr [ecx+0x34]
    mov  eax, [ebp-8]
    call {ITEM_VALUE:#x}
    lea  edx, [ebp-0xC]
    call {INT_TO_STR:#x}
    mov  eax, edi
    mov  edx, [ebp-0xC]
    mov  ecx, [eax]
    call dword ptr [ecx+0x34]
    mov  eax, edi
    mov  edx, [ebp-4]
    lea  edx, [edx+{L_BUY:#x}]
    mov  ecx, [eax]
    call dword ptr [ecx+0x34]
    lea  eax, [ebp-0xC]
    call {LSTR_CLR:#x}
    push dword ptr [ebx+0x18]
    mov  eax, [ebp-4]
    lea  eax, [eax+{E['merchant_answer']:#x}]
    push eax
    mov  cl, 1
    xor  edx, edx
    mov  eax, esi
    mov  edi, [eax]
    call dword ptr [edi+0x70]
    mov  eax, esi
    mov  edx, [eax]
    call dword ptr [edx+0x2C]
    mov  al, 1
    jmp  sh_ret
sh_no:
    xor  eax, eax
sh_ret:
    pop  edi
    pop  esi
    pop  ebx
    mov  esp, ebp
    pop  ebp
    ret
"""
# host: ESI = the THeroUpdateTE, EDI = the hero, EBX = the result (0 here), AL = command - 2
SRC["cave_herocmd"] = f"""
    dec  al
    je   {HEROCMD_3:#x}
    dec  al
    jne  {HEROCMD_END:#x}
    push ebp
    mov  ebp, esp
    sub  esp, 8
    mov  eax, [edi+0x18]
    movsx edx, byte ptr [edi+0x24]
    call {E['merchant_item']:#x}
    test eax, eax
    jz   hc_out
    mov  [ebp-4], eax
    mov  [ebp-8], ecx
    mov  edx, [ecx+{F_ITEM:#x}]
    cmp  edx, [esi+0x18]
    jne  hc_out
    call {ITEM_VALUE:#x}
    mov  edx, eax
    mov  ecx, [esi+0x1C]
    and  ecx, 1
    lea  ecx, [ecx*2+1]
    mov  eax, [ebp-8]
    call {E['pay']:#x}
    test al, al
    jz   hc_out
    mov  eax, edi
    mov  edx, [ebp-4]
    call {AUTO_PLACE_ITEM:#x}
    test al, al
    jnz  hc_have
    call hc_anchor
hc_anchor:
    pop  eax
    sub  eax, hc_anchor
    mov  eax, [eax+{MAP:#x}]
    mov  edx, edi
    mov  ecx, [ebp-4]
    mov  ebx, [eax]
    call dword ptr [ebx+0x108]
hc_have:
    mov  eax, edi
    mov  edx, [eax]
    call dword ptr [edx+0x90]
    mov  ecx, [ebp-8]
    xor  eax, eax
    mov  [ecx+{F_ITEM:#x}], eax
    mov  [ecx+{F_ITEMHERO:#x}], eax
    mov  ebx, 1
    jmp  hc_end
hc_out:
    xor  ebx, ebx
hc_end:
    mov  esp, ebp
    pop  ebp
    jmp  {HEROCMD_END:#x}
"""
# EAX = the merchant's hero (unit id), EDX = player index -> EAX = the offered item's price, 0 when
# there is no offer.  The exe's message window calls it for its button captions: a fixed entry.
SRC["merchant_price"] = f"""
    call {E['merchant_item']:#x}
    test eax, eax
    jz   mp_ret
    jmp  {ITEM_VALUE:#x}
mp_ret:
    ret
"""
# frame: -4 player, -8 load delta, -0xC hero, -0x10 item, -0x14 owed, -0x18 gold + 2 x mana
SRC["merchant_offer"] = f"""
    push ebp
    mov  ebp, esp
    sub  esp, 0x18
    push ebx
    push esi
    push edi
    mov  [ebp-4], eax
    mov  [ebp-0x14], ecx
    call so_anchor
so_anchor:
    pop  eax
    sub  eax, so_anchor
    mov  [ebp-8], eax
    mov  eax, [ebp-4]
    call {E['funds']:#x}
    mov  [ebp-0x18], eax
    mov  eax, [ebp-4]
    mov  eax, [eax+0x80]
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    test eax, eax
    jle  so_keep
    mov  edx, eax
    mov  eax, [ebp-8]
    mov  eax, [eax+{MAP:#x}]
    call {RANDOM:#x}
    mov  edx, eax
    mov  eax, [ebp-4]
    mov  eax, [eax+0x80]
    call {HEROLIST_GETHERO:#x}
    test eax, eax
    jz   so_keep
    cmp  dword ptr [eax+4], 0
    je   so_keep
    mov  [ebp-0xC], eax
    mov  edx, 0xFFFFFF
    mov  eax, [ebp-8]
    mov  eax, [eax+{MAP:#x}]
    call {RANDOM:#x}
    mov  edx, [ebp-8]
    mov  edx, [edx+{IAT_RANDSEED:#x}]
    mov  [edx], eax
    mov  eax, 0xFFFF
    cmp  dword ptr [ebp-0x14], 0
    je   so_max
    mov  eax, [ebp-0x18]
so_max:
    push eax
    mov  edx, [ebp-8]
    mov  dl, [edx+{IT_ALL:#x}]
    xor  ecx, ecx
    mov  eax, [ebp-8]
    mov  eax, [eax+{MAP:#x}]
    mov  eax, [eax+0xF4]
    call {GENERATE_ITEM:#x}
    test eax, eax
    jz   so_keep
    mov  [ebp-0x10], eax
    call {ITEM_VALUE:#x}
    mov  edx, [ebp-4]
    cmp  eax, [ebp-0x18]
    jg   so_owe
    mov  eax, [ebp-0x10]
    mov  eax, [eax+0x14]
    inc  eax
    mov  [edx+{F_ITEM:#x}], eax
    mov  eax, [ebp-0xC]
    mov  eax, [eax+0x18]
    mov  [edx+{F_ITEMHERO:#x}], eax
    mov  eax, [ebp-8]
    mov  eax, [eax+{CLS_EMERGELOG:#x}]
    mov  dl, 1
    xor  ecx, ecx
    call {EVENTLOG_CREATE:#x}
    mov  ebx, eax
    mov  edx, [ebp-4]
    mov  al, [edx+0xA6]
    mov  [ebx+0x10], al
    mov  eax, [edx+{F_ITEMHERO:#x}]
    mov  [ebx+0x18], eax
    mov  eax, [ebp-8]
    mov  eax, [eax+{MAP:#x}]
    mov  eax, [eax+0x174]
    mov  [ebx+0x1C], eax
    mov  byte ptr [ebx+0x24], 2
    lea  eax, [ebx+0x20]
    mov  edx, [ebp-8]
    lea  edx, [edx+{L_LINE:#x}]
    call {LSTR_ASG:#x}
    mov  eax, [ebp-4]
    mov  eax, [eax+0xD8]
    mov  edx, ebx
    call {LOGBOOK_ADDEVENT:#x}
    mov  edx, [ebp-4]
    mov  al, [edx+0xA6]
    mov  ecx, [ebp-8]
    mov  ecx, [ecx+{MAP:#x}]
    cmp  al, [ecx+0xA5]
    jne  so_norun
    cmp  byte ptr [edx+0xA7], 0
    jne  so_norun
    push 0
    push 0
    xor  ecx, ecx
    xor  edx, edx
    mov  eax, ebx
    mov  esi, [eax]
    call dword ptr [esi+0x70]
so_norun:
    mov  eax, ebx
    mov  edx, [eax]
    call dword ptr [edx+0x2C]
    jmp  so_out
so_keep:
    cmp  dword ptr [ebp-0x14], 0
    je   so_out
so_owe:
    mov  edx, [ebp-4]
    mov  dword ptr [edx+{F_ITEMHERO:#x}], -1
so_out:
    pop  edi
    pop  esi
    pop  ebx
    mov  esp, ebp
    pop  ebp
    ret
"""

# ---- payment in gold and mana ------------------------------------------------------------------
# EAX = a join log -> AL = 1 when the offer may be paid in gold and mana: a THeroJoinEventLog (a
# hero's offer) or a TNegotiateRequestEventLog (a mercenary group, an independent party or hero
# met on the map, a city) with a price, for a human player.  A computer player gets 0 and keeps the
# vanilla gold test and payment.  The exe's hire windows call it through the rebase delta
# (build_fame_pay.py): a fixed entry.
SRC["offer_mana"] = f"""
    test eax, eax
    jz   om_no
    call om_anchor
om_anchor:
    pop  edx
    sub  edx, om_anchor
    lea  ecx, [edx+{VMT_HEROJOINLOG:#x}]
    cmp  [eax], ecx
    je   om_cls
    lea  ecx, [edx+{VMT_NEGREQ:#x}]
    cmp  [eax], ecx
    jne  om_no
om_cls:
    cmp  dword ptr [eax+0x30], 0
    jle  om_no
    movsx ecx, byte ptr [eax+0x10]
    mov  eax, [edx+{MAP:#x}]
    test eax, eax
    jz   om_no
    mov  eax, [eax+0x140]
    mov  edx, ecx
    call {GET_PLAYERS:#x}
    test eax, eax
    jz   om_no
    cmp  byte ptr [eax+0xA7], 0
    jne  om_no
    mov  eax, 1
    ret
om_no:
    xor  eax, eax
    ret
"""
# EAX = player -> EAX = gold + 2 x mana (neither counted below 0)
SRC["funds"] = f"""
    mov  edx, [eax+0x54]
    mov  eax, [eax+0xC4]
    test eax, eax
    jns  fu_g
    xor  eax, eax
fu_g:
    test edx, edx
    jz   fu_ret
    mov  edx, [edx+0x24]
    test edx, edx
    jle  fu_ret
    lea  eax, [eax+edx*2]
fu_ret:
    ret
"""
# EAX = player, EDX = price, CL = mode (bit 0 mana may pay, bit 1 mana first) -> AL = 1 paid.
# Mode 0 is vanilla: gold, all or nothing.  With mana: nothing is taken unless gold + 2 x mana
# covers the price; gold first takes g = min(gold, price) and m = ceil(rest / 2), giving one gold
# back when the rest is odd; mana first takes m = min(mana, price / 2) and the rest in gold, or
# one more mana when the last odd gold is missing.
SRC["pay"] = f"""
    push ebx
    push esi
    push edi
    mov  ebx, eax
    mov  esi, edx
    mov  edi, [ebx+0x54]
    test esi, esi
    jle  pay_ok
    mov  eax, [ebx+0xC4]
    test cl, 1
    jnz  pm_both
    cmp  eax, esi
    jl   pay_no
    sub  eax, esi
    mov  edx, eax
    mov  eax, ebx
    call {SET_GEMS:#x}
    jmp  pay_ok
pm_both:
    xor  edx, edx
    test edi, edi
    jz   pm_have
    mov  edx, [edi+0x24]
    test edx, edx
    jns  pm_have
    xor  edx, edx
pm_have:
    test eax, eax
    jns  pm_g
    xor  eax, eax
pm_g:
    push eax
    push edx
    lea  eax, [eax+edx*2]
    cmp  eax, esi
    jl   pm_fail
    test cl, 2
    jnz  pm_manafirst
    mov  eax, [esp+4]
    cmp  eax, esi
    jle  pm_g1
    mov  eax, esi
pm_g1:
    mov  edx, esi
    sub  edx, eax
    test dl, 1
    jz   pm_even
    test eax, eax
    jz   pm_even
    dec  eax
    inc  edx
pm_even:
    inc  edx
    shr  edx, 1
    jmp  pm_apply
pm_manafirst:
    mov  edx, esi
    shr  edx, 1
    cmp  edx, [esp]
    jle  pm_m1
    mov  edx, [esp]
pm_m1:
    mov  eax, esi
    sub  eax, edx
    sub  eax, edx
    cmp  eax, [esp+4]
    jle  pm_apply
    inc  edx
    xor  eax, eax
pm_apply:
    mov  ecx, [esp]
    sub  ecx, edx
    mov  edx, [ebx+0xC4]
    sub  edx, eax
    push ecx
    mov  eax, ebx
    call {SET_GEMS:#x}
    pop  edx
    test edi, edi
    jz   pm_done
    mov  eax, edi
    call {SET_MANA:#x}
pm_done:
    add  esp, 8
pay_ok:
    mov  eax, 1
    jmp  pay_ret
pm_fail:
    add  esp, 8
pay_no:
    xor  eax, eax
pay_ret:
    pop  edi
    pop  esi
    pop  ebx
    ret
"""
# THeroJoinEventLog.Accept's and TNegotiateRequestEventLog.Accept's `call TJoinEventLog.Accept`
# (EAX log, EDX the message variable): an offer_mana log goes to accept_funds, any other to vanilla.
SRC["cave_hj_accept"] = f"""
    push eax
    push edx
    call {E['offer_mana']:#x}
    test al, al
    pop  edx
    pop  eax
    jnz  {E['accept_funds']:#x}
    jmp  {JOINLOG_ACCEPT:#x}
"""
SRC["cave_nr_accept"] = f"""
    jmp  {E['cave_hj_accept']:#x}
"""
# the click passes when gold + 2 x mana covers the price [log+0x30]
SRC["accept_funds"] = f"""
    push eax
    push edx
    movsx edx, byte ptr [eax+0x10]
    call ha_anchor
ha_anchor:
    pop  ecx
    sub  ecx, ha_anchor
    mov  eax, [ecx+{MAP:#x}]
    mov  eax, [eax+0x140]
    call {GET_PLAYERS:#x}
    call {E['funds']:#x}
    mov  ecx, [esp+4]
    cmp  eax, [ecx+0x30]
    jl   ha_short
    add  esp, 8
    mov  eax, 1
    ret
ha_short:
    pop  eax
    pop  ecx
    test eax, eax
    jz   ha_no
    call ha_anchor2
ha_anchor2:
    pop  edx
    sub  edx, ha_anchor2
    lea  edx, [edx+{E['pay_text'] + 8:#x}]
    call {LSTR_ASG:#x}
ha_no:
    xor  eax, eax
    ret
"""
# EAX = the log, EDX = its TNegotiateTE: the mana flags, for an offer_mana log
SRC["te_flags"] = f"""
    push ebx
    push esi
    mov  ebx, eax
    mov  esi, edx
    call {E['offer_mana']:#x}
    test al, al
    jz   tf_out
    mov  al, {TEF_MANA:#x}
    cmp  byte ptr [ebx+{LOG_MANA:#x}], 0
    je   tf_or
    mov  al, {TEF_MANA | TEF_MANA_FIRST:#x}
tf_or:
    or   [esi+0x2D], al
tf_out:
    pop  esi
    pop  ebx
    ret
"""
# THeroJoinEventLog.Accept, where the TNegotiateTE (EDI) is filled from the log (ESI)
SRC["cave_hj_te"] = f"""
    mov  byte ptr [edi+0x2E], 1
    mov  eax, esi
    mov  edx, edi
    call {E['te_flags']:#x}
    mov  eax, [esi+0x28]
    jmp  {HJ_TE_RESUME:#x}
"""
# TNegotiateRequestEventLog.Accept, the same place: ESI the event, EDI the log
SRC["cave_nr_te"] = f"""
    mov  byte ptr [esi+0x2E], 1
    mov  eax, edi
    mov  edx, esi
    call {E['te_flags']:#x}
    movsx edx, byte ptr [edi+0x10]
    jmp  {NR_TE_RESUME:#x}
"""
# City.TCity.IncommingNegotiateOffer's `mov eax,[eax+0xC4]` before it compares the player's gold
# with the offer (EAX player, EBX the TNegotiateTE): gold + 2 x mana when the event may pay in mana
SRC["cave_city_funds"] = f"""
    test byte ptr [ebx+0x2D], {TEF_MANA:#x}
    jnz  {E['funds']:#x}
    mov  eax, [eax+0xC4]
    ret
"""
# TNegotiateTE.Accept's entry (every machine): an event that carries TEF_MANA pays through `pay`
SRC["cave_te_accept"] = f"""
    push ebx
    push esi
    mov  ebx, eax
    movsx edx, byte ptr [ebx+0x1C]
    test byte ptr [ebx+0x2D], {TEF_MANA:#x}
    jz   {TE_ACCEPT_GOLD:#x}
    call ta_anchor
ta_anchor:
    pop  eax
    sub  eax, ta_anchor
    mov  eax, [eax+{MAP:#x}]
    mov  eax, [eax+0x140]
    call {GET_PLAYERS:#x}
    mov  edx, [ebx+0x10]
    movzx ecx, byte ptr [ebx+0x2D]
    shr  ecx, 6
    call {E['pay']:#x}
    test al, al
    jz   {TE_ACCEPT_EXIT:#x}
    jmp  {TE_ACCEPT_PAID:#x}
"""

# ---- the hire windows' button row (owner, 2026-12-05) ------------------------------------------
# Called by the exe through the rebase delta (build_fame_pay.py), which has no room for them: the
# exe passes its own objects and the address of its TAOWBaseButton.SetGText thunk.
UI_OFF = {}
_ub = bytearray()
for _i, _t in enumerate(UI_TEXTS):
    while len(_ub) % 4:
        _ub += b"\0"
    UI_OFF[_i] = E["ui_text"] + len(_ub) + 8             # address of the characters
    _ub += struct.pack("<iI", -1, len(_t)) + _t.encode("latin1") + b"\0"
UI_BLOB = bytes(_ub)
SUF_GOLD, SUF_MANA, S_REFUSE = (UI_OFF[i] for i in range(3))


def _field(n):
    """EAX = the object in the form field whose offset the descriptor holds at +n"""
    return f"mov  eax, [esi+{n:#x}]\n    mov  eax, [ebx+eax]"


def _put(button, pair):
    return f"""
    {button}
    lea  edx, [esi+{pair:#x}]
    call {E['ui_place']:#x}
"""


# EAX = a component or nil -> EAX = 1 when its Name (TComponent +8) is ManaBtn
SRC["ui_is_mana"] = """
    test eax, eax
    jz   im_no
    mov  eax, [eax+8]
    test eax, eax
    jz   im_no
    cmp  dword ptr [eax-4], 7
    jne  im_no
    cmp  dword ptr [eax], 0x616E614D
    jne  im_no
    cmp  word ptr [eax+4], 0x7442
    jne  im_no
    cmp  byte ptr [eax+6], 0x6E
    jne  im_no
    mov  eax, 1
    ret
im_no:
    xor  eax, eax
    ret
"""
# EAX = a form -> EAX = its ManaBtn (TComponent.FComponents +0x10: items +4, count +8) or nil
SRC["ui_find_mana"] = f"""
    push esi
    push edi
    mov  esi, [eax+0x10]
    test esi, esi
    jz   fm_none
    mov  edi, [esi+8]
fm_loop:
    dec  edi
    js   fm_none
    mov  eax, [esi+4]
    mov  eax, [eax+edi*4]
    push eax
    call {E['ui_is_mana']:#x}
    test eax, eax
    pop  eax
    jz   fm_loop
    jmp  fm_out
fm_none:
    xor  eax, eax
fm_out:
    pop  edi
    pop  esi
    ret
"""
# EAX = a button, EDX = the address of a (left, width) pair: the button's own SetWinLeft, SetWidth
# and SetSize, and the alignment's LeftOffset so that a realign keeps the place
SRC["ui_place"] = f"""
    push ebx
    push esi
    mov  ebx, eax
    mov  esi, edx
    mov  edx, [esi]
    mov  ecx, [eax]
    call dword ptr [ecx+{V_SETWINLEFT:#x}]
    mov  edx, [esi+4]
    mov  eax, ebx
    mov  ecx, [eax]
    call dword ptr [ecx+{V_SETWIDTH:#x}]
    mov  eax, [ebx+{C_ALIGN:#x}]
    test eax, eax
    jz   pl_size
    mov  edx, [esi]
    mov  [eax+{A_LEFTOFFSET:#x}], edx
pl_size:
    mov  eax, ebx
    mov  ecx, [eax]
    call dword ptr [ecx+{V_SETSIZE:#x}]
    pop  esi
    pop  ebx
    ret
"""
# EAX = a button, EDX = a number, ECX = a suffix literal, [esp+4] = SetGText: the caption becomes
# IntToStr(number) + suffix
SRC["ui_caption"] = f"""
    push ebx
    push esi
    push 0
    mov  ebx, eax
    mov  esi, ecx
    mov  eax, edx
    mov  edx, esp
    call {INT_TO_STR:#x}
    mov  eax, esp
    mov  edx, esi
    call {LSTR_CAT:#x}
    mov  eax, ebx
    mov  edx, [esp]
    call dword ptr [esp+0x10]
    mov  eax, esp
    call {LSTR_CLR:#x}
    pop  ecx
    pop  esi
    pop  ebx
    ret  4
"""
# EAX = a hire form, EDX = its descriptor, ECX = SetGText -> EAX = offer_mana(log).
# frame: -4 SetGText, -8 load delta, -0xC offer_mana;  EBX form, ESI descriptor, EDI ManaBtn
SRC["ui_offer"] = f"""
    push ebp
    mov  ebp, esp
    sub  esp, 0xC
    push ebx
    push esi
    push edi
    mov  ebx, eax
    mov  esi, edx
    mov  [ebp-4], ecx
    call uo_anchor
uo_anchor:
    pop  eax
    sub  eax, uo_anchor
    mov  [ebp-8], eax
    {_field(0)}
    call {E['offer_mana']:#x}
    movzx eax, al
    mov  [ebp-0xC], eax
    mov  eax, ebx
    call {E['ui_find_mana']:#x}
    mov  edi, eax
    test edi, edi
    jnz  uo_have
    mov  dword ptr [ebp-0xC], 0
uo_have:
    cmp  dword ptr [ebp-0xC], 0
    je   uo_vanilla
    test byte ptr [esi+0x10], 1
    jz   uo_rows
    {_field(0)}
    cmp  dword ptr [eax+0x44], 0
    jne  uo_rows
    {_field(8)}
    xor  edx, edx
    mov  ecx, [eax]
    call dword ptr [ecx+{V_SETVISIBLE:#x}]
uo_rows:
    {_field(8)}
    cmp  byte ptr [eax+{C_VISIBLE:#x}], 0
    jne  uo_four
    {_put(_field(4), D_THREE)}
    {_put("mov  eax, edi", D_THREE + 8)}
    {_put(_field(0xC), D_THREE + 16)}
    {_field(0xC)}
    mov  edx, [ebp-8]
    lea  edx, [edx+{S_REFUSE:#x}]
    call dword ptr [ebp-4]
    jmp  uo_caps
uo_four:
    {_put(_field(4), D_FOUR)}
    {_put("mov  eax, edi", D_FOUR + 8)}
    {_put(_field(8), D_FOUR + 16)}
    {_put(_field(0xC), D_FOUR + 24)}
uo_caps:
    push dword ptr [ebp-4]
    {_field(4)}
    mov  ecx, [esi]
    mov  ecx, [ebx+ecx]
    mov  edx, [ecx+0x30]
    mov  ecx, [ebp-8]
    lea  ecx, [ecx+{SUF_GOLD:#x}]
    call {E['ui_caption']:#x}
    push dword ptr [ebp-4]
    mov  ecx, [esi]
    mov  ecx, [ebx+ecx]
    mov  edx, [ecx+0x30]
    inc  edx
    shr  edx, 1
    mov  eax, edi
    mov  ecx, [ebp-8]
    lea  ecx, [ecx+{SUF_MANA:#x}]
    call {E['ui_caption']:#x}
    mov  dl, 1
    mov  eax, edi
    mov  ecx, [eax]
    call dword ptr [ecx+{V_SETVISIBLE:#x}]
    jmp  uo_out
uo_vanilla:
    test edi, edi
    jz   uo_v3
    xor  edx, edx
    mov  eax, edi
    mov  ecx, [eax]
    call dword ptr [ecx+{V_SETVISIBLE:#x}]
uo_v3:
    {_put(_field(4), D_THREE)}
    {_put(_field(8), D_THREE + 8)}
    {_put(_field(0xC), D_THREE + 16)}
uo_out:
    mov  eax, [ebp-0xC]
    pop  edi
    pop  esi
    pop  ebx
    mov  esp, ebp
    pop  ebp
    ret
"""
# EAX = the form's log, EDX = the click's Sender: on an offer_mana log the byte the event carries
SRC["ui_click"] = f"""
    push ebx
    push esi
    mov  ebx, eax
    mov  esi, edx
    call {E['offer_mana']:#x}
    test al, al
    jz   uc_out
    mov  eax, esi
    call {E['ui_is_mana']:#x}
    mov  [ebx+{LOG_MANA:#x}], al
uc_out:
    pop  esi
    pop  ebx
    ret
"""
# EAX = the TMessageDlg, EDX = the merchant's log, ECX = SetGText: its three buttons
SRC["ui_merchant"] = f"""
    push ebp
    push ebx
    push esi
    push edi
    mov  ebx, eax
    mov  edi, ecx
    call um_anchor
um_anchor:
    pop  ebp
    sub  ebp, um_anchor
    mov  eax, [ebx+{MSG_DATA:#x}]
    movsx edx, byte ptr [edx+0x10]
    call {E['merchant_price']:#x}
    mov  esi, eax
    push edi
    mov  eax, [ebx+{MSG_YES:#x}]
    mov  edx, esi
    lea  ecx, [ebp+{SUF_GOLD:#x}]
    call {E['ui_caption']:#x}
    push edi
    mov  eax, [ebx+{MSG_NO:#x}]
    lea  edx, [esi+1]
    shr  edx, 1
    lea  ecx, [ebp+{SUF_MANA:#x}]
    call {E['ui_caption']:#x}
    mov  eax, [ebx+{MSG_CANCEL:#x}]
    lea  edx, [ebp+{S_REFUSE:#x}]
    call edi
    pop  edi
    pop  esi
    pop  ebx
    pop  ebp
    ret
"""


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def ansistr(text):
    """A Delphi AnsiString literal (reference count -1); its characters start at +8."""
    b = text.encode("latin1")
    return struct.pack("<iI", -1, len(b)) + b + b"\0"


order = sorted(E, key=E.get)
caves = []
for i, name in enumerate(order):
    blob = (ansistr(MERC_TEXT) if name == "merc_text" else SHOP_BLOB if name == "shop_text"
            else ansistr(PAY_TEXT) if name == "pay_text" else UI_BLOB if name == "ui_text"
            else asm(SRC[name], E[name]))
    end = E[order[i + 1]] if i + 1 < len(order) else SLOT[1]
    assert E[name] + len(blob) <= end, "%s (%d B) runs into the next entry" % (name, len(blob))
    caves.append((name, E[name], blob))

H_SIZE, H_RW, H_UPKEEP, H_LEVELMAX = 0x5570C4EC, 0x5575315A, 0x557520C4, 0x55752ACC
H_TURN, H_CITIES, H_CAPTURED, H_RAZE, H_LOOT = 0x55752A5C, 0x5575270D, 0x557AA0A4, 0x557AB467, 0x557A86E1
H_BATTLE, H_GAMEOVER = 0x55727E81, 0x55751888
H_EMERGE_EXEC, H_EMERGE_AI, H_HEROCMD = 0x55785E84, 0x55735D68, 0x55789D57
H_HJ_ACCEPT, H_NR_ACCEPT, H_HJ_TE, H_NR_TE, H_TE_ACCEPT = 0x55785A24, 0x5572C7D7, 0x55785AB9, 0x5572C832, 0x5572C42C
H_GOLD_HERO, H_GOLD_FIRST = 0x557525E0, 0x557526C7        # MakeHeroEmerge: `jge` past a hero too dear
H_CITY_FUNDS, H_SETXP = 0x557AD2EA, 0x55725504
C_CANJOIN, C_JOINAMOUNT, C_OFFERTOJOIN = 0x55710E40, 0x55710E44, 0x55710E48     # TUnit VMT cells
V_TURN = bytes.fromhex("85f67f1bba04000000")        # test esi,esi / jg +0x1B / mov edx,4
hooks = [
    (H_SIZE, bytes.fromhex("dc000000"), struct.pack("<I", SIZE_NEW)),
    (H_RW, bytes.fromhex("e89dfffaff"), call_to(H_RW, E["cave_rw"])),
    (H_UPKEEP, bytes.fromhex("8b90c8000000"), jmp_to(H_UPKEEP, E["cave_upkeep"], 6)),
    (H_LEVELMAX, bytes.fromhex("5356518bf0"), jmp_to(H_LEVELMAX, E["fame_get"], 5)),
    (H_TURN, V_TURN, jmp_to(H_TURN, E["cave_turn"], len(V_TURN))),
    (H_CITIES, bytes.fromhex("8b471c8b10"), jmp_to(H_CITIES, E["cave_cities"], 5)),
    (H_CAPTURED, bytes.fromhex("558bec83c4e8"), jmp_to(H_CAPTURED, E["cave_captured"], 6)),
    (H_RAZE, bytes.fromhex("e85819faff"), call_to(H_RAZE, E["cave_raze"])),
    (H_LOOT, bytes.fromhex("e85298faff"), call_to(H_LOOT, E["cave_loot"])),
    (H_BATTLE, bytes.fromhex("8b45fc8b400c"), jmp_to(H_BATTLE, E["cave_battle"], 6)),
    (H_GAMEOVER, bytes.fromhex("8a45ff884344"), jmp_to(H_GAMEOVER, E["cave_gameover"], 6)),
    (H_EMERGE_EXEC, bytes.fromhex("558bec83c4ec"), jmp_to(H_EMERGE_EXEC, E["cave_emerge_exec"], 6)),
    (H_EMERGE_AI, bytes.fromhex("e8ef000500"), call_to(H_EMERGE_AI, E["cave_emerge_ai"])),
    (H_HEROCMD, bytes.fromhex("fec87432eb39"), jmp_to(H_HEROCMD, E["cave_herocmd"], 6)),
    (C_CANJOIN, struct.pack("<I", UNIT_CANJOIN), struct.pack("<I", E["cave_canjoin"])),
    (C_JOINAMOUNT, struct.pack("<I", UNIT_JOINAMOUNT), struct.pack("<I", E["cave_joinamount"])),
    (C_OFFERTOJOIN, struct.pack("<I", UNIT_OFFERTOJOIN), struct.pack("<I", E["cave_offertojoin"])),
    (H_HJ_ACCEPT, bytes.fromhex("e89f67faff"), call_to(H_HJ_ACCEPT, E["cave_hj_accept"])),
    (H_NR_ACCEPT, bytes.fromhex("e8ecf9ffff"), call_to(H_NR_ACCEPT, E["cave_nr_accept"])),
    (H_HJ_TE, bytes.fromhex("c6472e018b4628"), jmp_to(H_HJ_TE, E["cave_hj_te"], 7)),
    (H_NR_TE, bytes.fromhex("c6462e010fbe5710"), jmp_to(H_NR_TE, E["cave_nr_te"], 8)),
    (H_TE_ACCEPT, bytes.fromhex("53568bd80fbe531c"), jmp_to(H_TE_ACCEPT, E["cave_te_accept"], 8)),
    (H_GOLD_HERO, bytes.fromhex("7d11"), b"\x90\x90"),
    (H_GOLD_FIRST, bytes.fromhex("7d1e"), b"\x90\x90"),
    (H_CITY_FUNDS, bytes.fromhex("8b80c4000000"), call_to(H_CITY_FUNDS, E["cave_city_funds"]) + b"\x90"),
    (H_SETXP, bytes.fromhex("8b404c8b08"), jmp_to(H_SETXP, E["cave_setxp"], 5)),
]
interior = [
    (H_UPKEEP, H_UPKEEP + 6, 0x557520C4, 0x557520D4),
    (H_LEVELMAX, H_LEVELMAX + 5, 0x55752ACC, 0x55752B50),
    (H_TURN, H_TURN + len(V_TURN), 0x5575295C, 0x55752A7E),
    (H_CITIES, H_CITIES + 5, 0x557526F1, 0x55752925),
    (H_CAPTURED, H_CAPTURED + 6, 0x557AA0A4, 0x557AA0B0),
    (H_BATTLE, H_BATTLE + 6, 0x55727E38, 0x557280AC),
    (H_GAMEOVER, H_GAMEOVER + 6, 0x55751848, 0x55751B37),
    (H_EMERGE_EXEC, H_EMERGE_EXEC + 6, 0x55785E84, 0x55785FBC),
    (H_HEROCMD, H_HEROCMD + 6, 0x55789CDC, 0x55789DA5),
    (H_HJ_TE, H_HJ_TE + 7, 0x55785A1C, 0x55785AEC),
    (H_NR_TE, H_NR_TE + 8, 0x5572C7D0, 0x5572C860),
    (H_TE_ACCEPT, H_TE_ACCEPT + 8, 0x5572C42C, 0x5572C577),
    (H_CITY_FUNDS, H_CITY_FUNDS + 6, 0x557AD280, 0x557AD490),
    (H_SETXP, H_SETXP + 5, 0x55725504, 0x55725510),
]

if __name__ == "__main__":
    run("build_fame", hooks, caves, SLOT, interior, reloc_ok=(C_CANJOIN, C_JOINAMOUNT, C_OFFERTOJOIN))
