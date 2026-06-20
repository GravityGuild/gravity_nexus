from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum
from typing import Any, Dict, List, Optional, Tuple


class PlayerClasses(IntEnum):
    Warrior = 0
    Cleric = 1
    Paladin = 2
    Ranger = 3
    ShadowKnight = 4
    Druid = 5
    Monk = 6
    Bard = 7
    Rogue = 8
    Shaman = 9
    Necromancer = 10
    Wizard = 11
    Magician = 12
    Enchanter = 13
    Other = 14


class SpellBenefitDetriment(IntEnum):
    Detrimental = 0
    Beneficial = 1
    Unused2 = 2
    Unused3 = 3
    Cooldown = 4
    Discipline = 5


class ResistType(IntEnum):
    NONE = 0
    MAGIC = 1
    FIRE = 2
    COLD = 3
    POISON = 4
    DISEASE = 5
    CHROMATIC = 6
    PRISMATIC = 7
    PHYSICAL = 8
    CORRUPTION = 9


class SpellType(IntEnum):
    RagZhezumSpecial = 0
    LineofSight = 1
    GroupV1 = 3
    PointBlankAreaofEffect = 4
    Single = 5
    Self = 6
    TargetedAreaofEffect = 8
    Animal = 9
    Undead = 10
    Summoned = 11
    LifeTap = 13
    Pet = 14
    Corpse = 15
    Plant = 16
    UberGiants = 17
    UberDragons = 18
    TargetedAreaofEffectLifeTap = 20
    AreaofEffectUndead = 24
    AreaofEffectSummoned = 25
    AreaofEffectCaster = 32
    NPCHateList = 33
    DungeonObject = 34
    Muramite = 35
    AreaPCOnly = 36
    AreaNPCOnly = 37
    SummonedPet = 38
    GroupNoPets = 39
    AreaofEffectPCV2 = 40
    Groupv2 = 41
    SelfDirectional = 42
    GroupWithPets = 43
    Beam = 44


class DescrNumber(IntEnum):
    Aegolism = 1
    Agility = 2
    Alliance = 3
    Animal = 4
    Antonica = 5
    ArmorClass = 6
    Attack = 7
    Bane = 8
    Blind = 9
    Block = 10
    Calm = 11
    Charisma = 12
    Charm = 13
    Cold = 14
    CombatAbilities = 15
    CombatInnates = 16
    Conversions = 17
    CreateItem = 18
    Cure = 19
    DamageOverTime = 20
    DamageShield = 21
    Defensive = 22
    Destroy = 23
    Dexterity = 24
    DirectDamage = 25
    DisarmTraps = 26
    Disciplines = 27
    Discord = 28
    Disease = 29
    Disempowering = 30
    Dispel = 31
    DurationHeals = 32
    DurationTap = 33
    EnchantMetal = 34
    Enthrall = 35
    Faydwer = 36
    Fear = 37
    Fire = 38
    FizzleRate = 39
    Fumble = 40
    Haste = 41
    Heals = 42
    Health = 43
    HealthMana = 44
    HPBuffs = 45
    HPtypeone = 46
    HPtypetwo = 47
    IllusionOther = 48
    IllusionPlayer = 49
    ImbueGem = 50
    Invisibility = 51
    Invulnerability = 52
    Jolt = 53
    Kunark = 54
    Levitate = 55
    LifeFlow = 56
    Luclin = 57
    Magic = 58
    Mana = 59
    ManaDrain = 60
    ManaFlow = 61
    MeleeGuard = 62
    MemoryBlur = 63
    Misc = 64
    Movement = 65
    Objects = 66
    Odus = 67
    Offensive = 68
    Pet = 69
    PetHaste = 70
    PetMiscBuffs = 71
    Physical = 72
    Picklock = 73
    Plant = 74
    Poison = 75
    PowerTap = 76
    QuickHeal = 77
    Reflection = 78
    Regen = 79
    ResistBuff = 80
    ResistDebuffs = 81
    Resurrection = 82
    Root = 83
    Rune = 84
    SenseTrap = 85
    Shadowstep = 86
    Shielding = 87
    Slow = 88
    Snare = 89
    Special = 90
    SpellFocus = 91
    SpellGuard = 92
    Spellshield = 93
    Stamina = 94
    ChannelingFocus = 95
    Strength = 96
    Stun = 97
    SumAir = 98
    SumAnimation = 99
    SumEarth = 100
    SumFamiliar = 101
    SumFire = 102
    SumUndead = 103
    SumWarder = 104
    SumWater = 105
    SummonArmor = 106
    SummonFocus = 107
    SummonFoodWater = 108
    SummonUtility = 109
    SummonWeapon = 110
    Summoned = 111
    Symbol = 112
    Taelosia = 113
    Traps = 114
    Techniques = 115
    ThePlanes = 116
    Timer1 = 117
    Timer2 = 118
    Timer3 = 119
    Timer4 = 120
    Timer5 = 121
    Timer6 = 122
    Transport = 123
    Undead = 124
    UtilityBeneficial = 125
    UtilityDetrimental = 126
    Velious = 127
    Visages = 128
    Vision = 129
    WisdomIntelligence = 130
    Traps2 = 131
    Auras = 132
    Endurance = 133
    SerpentsSpine = 134
    Corruption = 135
    Learning = 136
    Chromatic = 137
    Prismatic = 138
    SumSwarm = 139
    Delayed = 140
    Temporary = 141
    Twincast = 142
    SumBodyguard = 143
    Humanoid = 144
    HasteSpellFocus = 145


class PetReagent(IntEnum):
    TinyDagger = 13080
    Peridot = 10028
    BoneChip = 13073
    Malachite = 10015
    LapisLazuli = 10016
    NotUsed = -1


@dataclass
class Spell:
    id: int = 0
    name: str = ""
    cast_on_you: str = ""
    cast_on_other: str = ""
    spell_fades: str = ""
    benefit_detriment: SpellBenefitDetriment = SpellBenefitDetriment.Detrimental
    cast_time: int = 0
    recast_time: int = 0
    buff_duration: int = 0
    buff_duration_formula: int = 0
    pvp_buff_duration_formula: int = 0
    spell_icon: int = 0
    resist_check: int = 0
    resist_type: ResistType = ResistType.NONE
    spell_type: SpellType = SpellType.Single
    descr_number: int = 0
    classes: Dict[PlayerClasses, int] = field(default_factory=dict)
    pet_reagents: List[Tuple[PetReagent, int]] = field(default_factory=list)
    # Cropped 40×40 PIL Image, or None when no icon was loaded
    icon: Optional[Any] = field(default=None, repr=False, compare=False)


# ---------------------------------------------------------------------------
# Events — plain dataclasses emitted by parsers
# ---------------------------------------------------------------------------

@dataclass
class BaseLogEvent:
    timestamp: datetime
    line: str
    line_counter: int


@dataclass
class YouBeginCastingEvent(BaseLogEvent):
    spell: Spell


@dataclass
class YouFinishCastingEvent(BaseLogEvent):
    spell: Spell
    target_name: str


@dataclass
class SpellCastOnYouEvent(BaseLogEvent):
    spell: Spell


@dataclass
class SpellCastOnOtherEvent(BaseLogEvent):
    spells: List[Spell]
    target_name: str


@dataclass
class SpellWornOffSelfEvent(BaseLogEvent):
    spell_names: List[str]


@dataclass
class SpellWornOffOtherEvent(BaseLogEvent):
    spell_name: str


@dataclass
class TriggerMatchEvent(BaseLogEvent):
    trigger_name: str
    display_text: Optional[str]
    audio_text: Optional[str]
