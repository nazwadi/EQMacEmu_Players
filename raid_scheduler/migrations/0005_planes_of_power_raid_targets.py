"""
Add the Planes of Power raid targets: the bosses and events of the PoP flag progression, plus the elemental
planes' and the Plane of Time's raid bosses.

Every name and zone is checked against TAKP's game data: npc_types (TAKP numbers each zone's NPCs from its zone id,
e.g. 205091 #Grummus in zone 205, podisease) and the quest scripts that run each event
(pojustice/The_Tribunal.lua for the six trials, ponightmare/encounters/Maze.lua, hohonora/encounters/RyddaDar.lua,
Villagers.lua and Crazed.lua, poearthb/A_Rathe_Councilman.lua for the twelve councilmen). Names are as the game shows
them (underscores as spaces, no leading #). Zone names are TAKP's zone.long_name; where two zones share one, the
short name follows.

Descriptions follow the existing "Expansion — Zone" form, which the event form's target picker groups by.
A target whose name is already taken is left alone. Undoing removes only targets still as this migration made them.
"""
from django.db import migrations

POP = 'PoP'

# (name, zone) in progression order
TARGETS = [
    ('Trial of Execution', 'Plane of Justice'),
    ('Trial of Flame', 'Plane of Justice'),
    ('Trial of Hanging', 'Plane of Justice'),
    ('Trial of Lashing', 'Plane of Justice'),
    ('Trial of Stoning', 'Plane of Justice'),
    ('Trial of Torture', 'Plane of Justice'),
    ('Grummus', 'Plane of Disease'),
    ('High Priest Ultor Szanvon', 'The Crypt of Decay'),
    ('Bertoxxulous', 'The Crypt of Decay'),
    ('Plane of Nightmares maze event', 'Plane of Nightmares'),
    ('Terris Thule', 'The Lair of Terris Thule'),
    ('The Keeper of Sorrows', 'Torment, the Plane of Pain'),
    ('Saryrn', 'Torment, the Plane of Pain'),
    ('Xanamech Nezmirthafen', 'Plane of Innovation'),
    ('Manaetic Behemoth', 'Plane of Innovation'),
    ('Vallon Zek', 'Drunder, the Fortress of Zek'),
    ('Tallon Zek', 'Drunder, the Fortress of Zek'),
    ('Rallos Zek the Warlord', 'Drunder, the Fortress of Zek'),
    ('Aerin`Dar', 'Plane of Valor'),
    ("Trydan Faye's trial (Rydda`Dar)", 'Halls of Honor'),
    ("Rhaliq Trell's trial (villagers)", 'Halls of Honor'),
    ("Alekson Garn's trial (crazed Norrathians)", 'Halls of Honor'),
    ('Lord Mithaniel Marr', 'Temple of Marr'),
    ('Agnarr the Storm Lord', 'Bastion of Thunder'),
    ('Xuzl', 'Tower of Solusek Ro'),
    ('Arlyxir', 'Tower of Solusek Ro'),
    ('The Protector of Dresolik', 'Tower of Solusek Ro'),
    ('Rizlona', 'Tower of Solusek Ro'),
    ('Jiva', 'Tower of Solusek Ro'),
    ('Solusek Ro', 'Tower of Solusek Ro'),
    ('A Mystical Arbitor of Earth', 'Plane of Earth (poeartha)'),
    ('Rathe Councilmen', 'Plane of Earth (poearthb)'),
    ('Fennin Ro the Tyrant of Fire', 'Plane of Fire'),
    ('Xegony the Queen of Air', 'Plane of Air'),
    ('Coirnav the Avatar of Water', 'Plane of Water'),
    ('Quarm', 'Plane of Time (potimeb)'),
]


def description(zone):
    return f'{POP} — {zone}'


def forwards(apps, schema_editor):
    RaidTarget = apps.get_model('raid_scheduler', 'RaidTarget')
    for name, zone in TARGETS:
        RaidTarget.objects.get_or_create(name=name, defaults={'description': description(zone), 'is_active': True})


def backwards(apps, schema_editor):
    RaidTarget = apps.get_model('raid_scheduler', 'RaidTarget')
    for name, zone in TARGETS:
        RaidTarget.objects.filter(name=name, description=description(zone), is_active=True,
                                  raid_events__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('raid_scheduler', '0004_alter_raidevent_status_alter_raidevent_timezone'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
