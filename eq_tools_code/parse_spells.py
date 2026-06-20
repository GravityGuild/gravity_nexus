"""
Parses EverQuest's spells_us.txt into a list of Spell dataclasses.

Mirrors ParseSpells_spells_us.cs, using only the P99 column layout (offset=0).
"""

from __future__ import annotations

from typing import Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from spell_icons import SpellIcons

from models import (
    DescrNumber,
    PetReagent,
    PlayerClasses,
    ResistType,
    Spell,
    SpellBenefitDetriment,
    SpellType,
)

# ---------------------------------------------------------------------------
# Hard-coded ignore / patch lists (ported from C#)
# ---------------------------------------------------------------------------

IGNORE_SPELL_NAMES = {
    "Shield of the Ring", "FireElementalAttack2", "Outbreak", "Paroxysm of Zek",
    "Dark Madness", "Peace of the Disciple Strike", "HandOfHolyVengeanceIRecourse",
    "HandOfHolyVengeanceIIRecourse", "HandOfHolyVengeanceIVRecourse",
    "HandOfHolyVengeanceVRecourse", "Complete Heal", "Denon`s Disruptive Discord",
    "Chords of Dissonance", "Infection Test 1", "Infection Test 2", "Levitate Test",
    "Test GLT", "Test GMD", "Test Shield", "Test GACD", "Bond of Sathir",
    "Soul Consumption R.", "Soul Claw Strike", "Malevolent Vex", "Caustic Mist",
    "Ojun Roar", "Dragon Bellow", "Ice Comet", "IceBoneFrostBurst", "FrostAOE",
    "Ring of Winter", "Frost Shards", "Umbral Rot", "Grimling Rot", "Crystal Roar",
    "Rimebone Frost Burst", "Trushar's Frost", "Icicle Shock", "Shock of Frost",
    "Talendor's Immolating Breath", "Lava Breath - Test", "Vengeance of the Undying",
    "Gift of A'err", "Zun`Muram's Terror", "Extended Regeneration", "Aura of Battle",
    "Nature's Recovery", "Regrowth of Dar Khura", "Vampyre Regeneration",
    "Aura of Courage", "Aura of Daring", "Aura of Bravery", "Aura of Valor",
    "Aura of Resolution", "Refreshment",
}

IGNORE_IDS = {6615}

IGNORE_ROMAN_NUMERALS = [
    " I", " II", " III", " IV", " V", " VI", " VII", " VIII", " IX",
    " X", " XI", " XII", " XIII", " XIV",
]

GOOD_ROMAN_NUMERAL_SPELLS = [
    "Cannibalize", "Rune", "Yaulp", "Burnout", "Contact Poison",
    "Berserker Madness", "Brittle Haste", "Feeble Mind", "Injected Poison",
    "Clarity", "Monster Summoning", "Dizzy", "Blinding Poison",
]

SPELL_CASTABLE_BY_EVERYONE = {
    "Aura of Blue Petals", "Aura of White Petals", "Aura of Red Petals",
    "Aura of Black Petals", "Shield of the Eighth", "Frostreaver's Blessing",
}

IGNORE_SPELL_TYPES = {
    SpellType.TargetedAreaofEffectLifeTap,
    SpellType.AreaofEffectCaster,
    SpellType.AreaPCOnly,
    SpellType.AreaNPCOnly,
    SpellType.AreaofEffectPCV2,
    SpellType.RagZhezumSpecial,
    SpellType.Corpse,
}

LATE_ERA_DESCR_NUMBERS = {
    DescrNumber.ThePlanes,
    DescrNumber.Luclin,
    DescrNumber.Taelosia,
    DescrNumber.Discord,
}

EPIC_SPELLS: Dict[str, tuple] = {
    "Wrath of Nature": (9000, PlayerClasses.Druid),
    "Speed of the Shissar": (6000, PlayerClasses.Enchanter),
    "Torment of Shadows": (9000, PlayerClasses.Necromancer),
    "Earthcall": (0, PlayerClasses.Ranger),
    "Soul Consumption": (0, PlayerClasses.ShadowKnight),
    "Curse of the Spirits": (9000, PlayerClasses.Shaman),
    "Barrier of Force": (15000, PlayerClasses.Wizard),
    "Dance of the Blade": (0, PlayerClasses.Bard),
    "Celestial Tranquility": (0, PlayerClasses.Monk),
    "Seething Fury": (0, PlayerClasses.Rogue),
    "Manifest Elements": (0, PlayerClasses.Magician),
}


# ---------------------------------------------------------------------------
# Line parser — mirrors ParseLine(line, offset=0, spelliconoffset=0)
# ---------------------------------------------------------------------------

def _parse_line(line: str) -> Optional[Spell]:
    try:
        splits = line.split("^")

        spell_id = int(splits[0])
        name = splits[1]
        cast_on_you = splits[6].strip()
        cast_on_other = splits[7].strip()
        spell_fades = splits[8].strip()
        cast_time = int(splits[13])
        recast_time = int(splits[15])
        buff_duration_formula = int(splits[16])
        buff_duration = int(splits[17])
        benefit_detriment = SpellBenefitDetriment(int(splits[83]))
        resist_type = ResistType(int(splits[85]))
        spell_type = SpellType(int(splits[98]))
        spell_icon = int(splits[144])
        resist_check = int(splits[147])

        descr_number = 0
        if len(splits) > 157:
            try:
                descr_number = int(splits[157])
            except (ValueError, IndexError):
                pass

        pvp_buff_duration_formula = 0
        if len(splits) > 181:
            try:
                pvp_buff_duration_formula = int(splits[181])
            except (ValueError, IndexError):
                pass

        # classes: fields 104 through 104+13 (Warrior=0 … Enchanter=13)
        classes: Dict[PlayerClasses, int] = {}
        for i in range(int(PlayerClasses.Enchanter) + 1):
            col = 104 + i
            try:
                level = int(splits[col])
                if 0 <= level < 255:
                    classes[PlayerClasses(i)] = level
            except (ValueError, IndexError):
                pass

        # pet reagents: component IDs at [58..61], quantities at [62..65]
        pet_reagents = []
        for ndx in range(58, 62):
            try:
                reagent_id = int(splits[ndx])
                reagent = PetReagent(reagent_id)
                quantity = int(splits[ndx + 4])
                if reagent != PetReagent.NotUsed:
                    pet_reagents.append((reagent, quantity))
            except (ValueError, KeyError, IndexError):
                pass

        spell = Spell(
            id=spell_id,
            name=name,
            cast_on_you=cast_on_you,
            cast_on_other=cast_on_other,
            spell_fades=spell_fades,
            benefit_detriment=benefit_detriment,
            cast_time=cast_time,
            recast_time=recast_time,
            buff_duration=buff_duration,
            buff_duration_formula=buff_duration_formula,
            pvp_buff_duration_formula=pvp_buff_duration_formula,
            spell_icon=spell_icon,
            resist_check=resist_check,
            resist_type=resist_type,
            spell_type=spell_type,
            descr_number=descr_number,
            classes=classes,
            pet_reagents=pet_reagents,
        )

        # apply epic spell overrides
        if name in EPIC_SPELLS:
            cast_time_override, player_class = EPIC_SPELLS[name]
            spell.cast_time = cast_time_override
            spell.classes[player_class] = 46

        return spell

    except Exception:
        return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_spells(
    spells_us_path: str,
    spell_icons: Optional["SpellIcons"] = None,
) -> List[Spell]:
    """
    Read spells_us.txt and return the filtered, patched spell list.

    When *spell_icons* is provided, each spell's icon is cropped from the
    appropriate TGA sheet and stored as a PIL Image on spell.icon.
    Spells whose spell_icon index doesn't map to a valid sheet are dropped,
    mirroring the HasSpellIcon filter in EQSpells.BuildSpellInfo().
    """
    with open(spells_us_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    spells: Dict[str, Spell] = {}

    for raw_line in lines:
        spell = _parse_line(raw_line.rstrip("\n"))

        if spell is None:
            continue
        if not spell.name and not spell.cast_on_you and spell.buff_duration <= 0 and spell.spell_icon <= 0:
            continue

        # --- hard id/type/name filters ---
        if spell.id in IGNORE_IDS:
            continue
        if spell.spell_type in IGNORE_SPELL_TYPES:
            continue
        if any(kw in spell.name for kw in
               ("Translocate", "Translocation", "Prayer to ", " Port", "Journey:", "Ring of ", "Portal")
               ):
            continue
        if spell.name.startswith(("GM ", "Guide ", "NPC")):
            continue
        if "test" in spell.name.lower() or "beta" in spell.name.lower():
            continue
        if spell.resist_type > ResistType.DISEASE:
            continue
        if spell.name in IGNORE_SPELL_NAMES:
            continue

        # late-era content filter (ThePlanes, Luclin, Taelosia, Discord) except
        # for "Alter Plane" and "Primal Essence" prefixes, and anything below Traps2
        try:
            dn = DescrNumber(spell.descr_number)
            if dn in LATE_ERA_DESCR_NUMBERS or dn >= DescrNumber.Traps2:
                if not (spell.name.startswith("Alter Plane") or spell.name.startswith("Primal Essence")):
                    continue
        except ValueError:
            pass  # descr_number not in enum — allow it

        # all classes must be > 60 (and ≤ 255) → skip
        if spell.classes and all(60 < v <= 255 for v in spell.classes.values()):
            continue

        # roman numeral filter
        ends_with_numeral = any(spell.name.endswith(n) for n in IGNORE_ROMAN_NUMERALS)
        starts_with_good = any(spell.name.startswith(g) for g in GOOD_ROMAN_NUMERAL_SPELLS)
        if ends_with_numeral and not starts_with_good:
            continue

        if spell.spell_type == SpellType.RagZhezumSpecial:  # IgnoreSpellTypes second check
            continue

        # --- patches ---
        if spell.name == "Defensive Discipline" and spell.cast_on_you.endswith(".."):
            spell.cast_on_you = spell.cast_on_you[:-1]

        if spell.name.startswith("Primal Essence") and PlayerClasses.Shaman not in spell.classes:
            spell.classes[PlayerClasses.Shaman] = 35

        if spell.name == "Pacify":
            spell.buff_duration = 35

        if spell.name == "Bind Sight":
            spell.buff_duration = 999

        if spell.name == "Wake of Tranquility":
            spell.buff_duration = 1000

        if spell.name == "Rampage":
            spell.buff_duration = 1000

        if spell.name == "LowerElement" and PlayerClasses.Wizard not in spell.classes:
            spell.classes[PlayerClasses.Wizard] = 51

        if spell.name == "Soul Well":
            spell.cast_time = 13 * 1000
            if PlayerClasses.Necromancer not in spell.classes:
                spell.classes[PlayerClasses.Necromancer] = 50

        if spell.name in SPELL_CASTABLE_BY_EVERYONE and PlayerClasses.Other not in spell.classes:
            spell.classes[PlayerClasses.Other] = 46

        if spell.name == "Maniacal Strength":
            spell.name = "Manicial Strength"

        if spell.name == "Lay on Hands":
            spell.recast_time = 4_320_000  # 72 minutes in ms

        # icon filter — mirrors HasSpellIcon in EQSpells.BuildSpellInfo()
        if spell_icons is not None:
            if not spell_icons.has_icon(spell.spell_icon):
                continue
            spell.icon = spell_icons.get_icon(spell.spell_icon)

        # "Levitate" gets a phantom copy for Peggy
        if spell.name == "Levitate" and "Peggy Levitate" not in spells:
            import copy
            peggy = copy.copy(spell)
            peggy.name = "Peggy Levitate"
            peggy.buff_duration = 120
            peggy.buff_duration_formula = 12
            peggy.cast_time = 6000
            spells["Peggy Levitate"] = peggy

        # dedup: prefer entries that have class data
        if spell.name in spells:
            existing = spells[spell.name]
            if existing.classes and not spell.classes:
                pass  # keep existing
            else:
                spells[spell.name] = spell
        else:
            spells[spell.name] = spell

    return list(spells.values())
