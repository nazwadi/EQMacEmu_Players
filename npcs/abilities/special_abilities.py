"""
NPC special abilities as implemented by the TAKP (EQMacEmu) server.

IDs and names come from common/emu_constants.h (namespace SpecialAbility and its
name table) in https://github.com/EQMacEmu/Server. Descriptions are based on how
the zone server uses each ability. Default numbers are the server defaults;
individual NPCs can override them with ability parameters.

npc_types.special_abilities is stored as "id,value[,param...]^id,value...".
A value of 0 means the ability is off.
"""
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class NPCSpecialAbility:
    id: int
    name: str
    description: str


_ability_name_map: Dict[str, NPCSpecialAbility] = {}
_ability_id_map: Dict[int, NPCSpecialAbility] = {}


def _initialize_ability_maps():
    abilities = [
        NPCSpecialAbility(
            1,
            'Summon',
            'Once its health drops to 97%, the NPC pulls its target to itself, or with some NPCs, '
            'teleports itself to the target. It can do this every 11 seconds (every 6 seconds above level 65). '
            'NPCs of level 48 to 50 only summon once Shadows of Luclin is enabled.'
        ),
        NPCSpecialAbility(
            2,
            'Enrage',
            'At 10% health the NPC enrages for 10 seconds. While enraged it ripostes every melee attack '
            'it can, and its own attacks cannot be riposted. NPCs of level 53 to 55 never enrage.'
        ),
        NPCSpecialAbility(
            3,
            'Rampage',
            'Each melee round has a 20% chance to also attack someone other than its current target: '
            'the next person on its rampage list (players who have attacked it, in the order they engaged) '
            'within range.'
        ),
        NPCSpecialAbility(
            4,
            'Area Rampage',
            'Each melee round has a 20% chance to attack everyone on its hate list around it.'
        ),
        NPCSpecialAbility(
            5,
            'Flurry',
            'After its main-hand attack, has a 20% chance to flurry, adding extra attacks against its target.'
        ),
        NPCSpecialAbility(
            6,
            'Triple Attack',
            'Not used by the TAKP server. NPC triple attack depends on class and level instead: '
            'Warriors and Monks of level 60 and above triple attack about 13.5% of the time.'
        ),
        NPCSpecialAbility(
            7,
            'Dual Wield',
            'The NPC attacks with its off hand even without an off-hand weapon, and can equip a second '
            'one-handed weapon from its loot.'
        ),
        NPCSpecialAbility(
            8,
            'Disallow Equip',
            'The NPC never equips items from its loot, so they do not change how it looks or fights.'
        ),
        NPCSpecialAbility(
            9,
            'Bane Attack',
            'Its melee attacks can hurt monsters that are immune to everything except bane damage.'
        ),
        NPCSpecialAbility(
            10,
            'Magical Attack',
            'Its melee attacks count as magical, so they can hurt monsters that are immune to non-magical '
            'weapons. NPCs of level 10 and above always count as magical, so this only matters below level 10.'
        ),
        NPCSpecialAbility(
            11,
            'Ranged Attack',
            'The NPC attacks with ranged attacks without needing a bow. With a value of 2 or higher it also '
            'needs ammunition.'
        ),
        NPCSpecialAbility(
            12,
            'Immune to Slow',
            'Slow spells have no effect.'
        ),
        NPCSpecialAbility(
            13,
            'Immune to Mesmerize',
            'Mesmerize spells have no effect.'
        ),
        NPCSpecialAbility(
            14,
            'Immune to Charm',
            'Charm spells have no effect.'
        ),
        NPCSpecialAbility(
            15,
            'Immune to Stun',
            'Stun spells, and the stuns from bash and kick, have no effect.'
        ),
        NPCSpecialAbility(
            16,
            'Immune to Snare',
            'Snare and root spells have no effect.'
        ),
        NPCSpecialAbility(
            17,
            'Immune to Fear',
            'Fear spells have no effect. NPCs above level 52 are immune to fear even without this ability.'
        ),
        NPCSpecialAbility(
            18,
            'Immune to Dispell',
            'Cancel Magic and other dispel spells have no effect.'
        ),
        NPCSpecialAbility(
            19,
            'Immune to Melee',
            'Cannot be hurt by melee or ranged weapon attacks.'
        ),
        NPCSpecialAbility(
            20,
            'Immune to Magic',
            'Fully resists every spell, and elemental damage on weapons does not apply.'
        ),
        NPCSpecialAbility(
            21,
            'Immune to Fleeing',
            'Never flees at low health.'
        ),
        NPCSpecialAbility(
            22,
            'Immune to Melee except Bane',
            'Can only be hurt in melee by weapons that do bane damage against its race or body type, '
            'or by NPCs with Bane Attack.'
        ),
        NPCSpecialAbility(
            23,
            'Immune to Non-Magical Melee',
            'Can only be hurt in melee by magical weapons. Monks and Beastlords above level 29 can hit it '
            'with their hands, and NPCs of level 10 and above always can.'
        ),
        NPCSpecialAbility(
            24,
            'Immune to Aggro',
            'Never turns hostile when attacked, and never comes to help other NPCs.'
        ),
        NPCSpecialAbility(
            25,
            'Immune to Being Aggro',
            'Whatever it attacks does not add it to its hate list, so its targets will not fight back against it.'
        ),
        NPCSpecialAbility(
            26,
            'Immune to Ranged Spells',
            'Spells cast from outside melee range fail completely and generate no hate, so casters must stand '
            'next to it ("belly casting").'
        ),
        NPCSpecialAbility(
            27,
            'Immune to Feign Death',
            'Sees through Feign Death: feigning does not clear its hate, and it can still aggro players who '
            'are feigning.'
        ),
        NPCSpecialAbility(
            28,
            'Immune to Taunt',
            'Taunt has no effect.'
        ),
        NPCSpecialAbility(
            29,
            'Tunnel Vision',
            'Stays focused on its current target: everyone else generates only 75% of the normal hate.'
        ),
        NPCSpecialAbility(
            30,
            'Does Not Heal or Buff Allies',
            'Never casts heals or buffs on other NPCs.'
        ),
        NPCSpecialAbility(
            31,
            'Immune to Pacify',
            'Lull and pacify spells have no effect.'
        ),
        NPCSpecialAbility(
            32,
            'Leashed',
            'If pulled too far from its spawn point (by default, its aggro range), it returns there with full '
            'health, its buffs removed and its hate list cleared.'
        ),
        NPCSpecialAbility(
            33,
            'Tethered',
            'If pulled too far from its spawn point (by default, its aggro range), it returns there but keeps '
            'its health and its hate list.'
        ),
        NPCSpecialAbility(
            34,
            'Permaroot Flee',
            'Although it is permanently rooted, it can still run when fleeing or feared.'
        ),
        NPCSpecialAbility(
            35,
            'Immune to Harm from Client',
            'Players and their pets cannot attack it or cast harmful spells on it.'
        ),
        NPCSpecialAbility(
            36,
            'Always Flees',
            'Flees at low health even while other NPCs are fighting alongside it. Normally NPCs do not flee '
            'when they have help.'
        ),
        NPCSpecialAbility(
            37,
            'Flee Percentage',
            'Flees at a set health percentage instead of the normal threshold. This also lets NPCs with '
            'more than 15,000 health flee.'
        ),
        NPCSpecialAbility(
            38,
            'Allows Beneficial Spells',
            'Players can cast beneficial spells, such as heals and buffs, on it.'
        ),
        NPCSpecialAbility(
            39,
            'Melee is Disabled',
            'Does not melee.'
        ),
        NPCSpecialAbility(
            40,
            'Chase Distance',
            'Not used by the TAKP server.'
        ),
        NPCSpecialAbility(
            41,
            'Allowed to Tank',
            'Enemies keep attacking it even when players are in melee range. Normally NPCs switch to a player '
            'within melee range.'
        ),
        NPCSpecialAbility(
            42,
            'Proximity Aggro',
            'While already fighting, it keeps adding players who come within its aggro range, not just the '
            'people already on its hate list.'
        ),
        NPCSpecialAbility(
            43,
            'Always Call for Help',
            'Calls nearby allies for help even when it joined the fight to assist another NPC.'
        ),
        NPCSpecialAbility(
            44,
            'Use Warrior Skills',
            'Gets warrior combat skills, such as bash, kick and riposte, whatever its class.'
        ),
        NPCSpecialAbility(
            45,
            'Always Flee on Low Con',
            'Flees at low health when it cons green to its attacker, even while other NPCs are fighting '
            'alongside it.'
        ),
        NPCSpecialAbility(
            46,
            'No Loitering',
            'Goes straight back to its walking path after a fight instead of pausing where the fight ended.'
        ),
        NPCSpecialAbility(
            47,
            'Block Quest Handin on Bad Faction',
            'Refuses quest items from players whose faction is threatening or worse, and hands them back.'
        ),
        NPCSpecialAbility(
            48,
            'PC Deathblow to Corpse',
            'Leaves a lootable corpse whenever a player lands the killing blow, even if players did not do '
            'enough of the damage to earn it.'
        ),
        NPCSpecialAbility(
            49,
            'Corpse Camper',
            'After a fight it stays where the fight ended for a set time, or indefinitely, before going back to '
            'its path.'
        ),
        NPCSpecialAbility(
            50,
            'Reverse Slow',
            'Slow spells haste it instead.'
        ),
        NPCSpecialAbility(
            51,
            'Immune to Haste',
            'Haste spells have no effect.'
        ),
        NPCSpecialAbility(
            52,
            'Immune to Disarm',
            'Cannot be disarmed.'
        ),
        NPCSpecialAbility(
            53,
            'Immune to Riposte',
            'Its attacks cannot be riposted.'
        ),
    ]

    for ability in abilities:
        _ability_name_map[ability.name.lower()] = ability
        _ability_id_map[ability.id] = ability


# Initialize when module loads
_initialize_ability_maps()


def get_ability_by_name(name: str) -> Optional[NPCSpecialAbility]:
    return _ability_name_map.get(name.lower())


def get_ability_by_id(id: int) -> Optional[NPCSpecialAbility]:
    return _ability_id_map.get(id)
