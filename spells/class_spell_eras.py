"""
The expansion each class could first get each of its spells in: spells/data/class_spell_eras.csv.

The file is plain CSV so researchers and other sites can use it without this code. One row per class and spell, for
the spells a class gets at levels 1-65 in TAKP's spell data (the game as of 2002):

    class_id, class        the player class (1 Warrior ... 15 Beastlord)
    level                  the level the class gets the spell, as TAKP's spell data gives it
    spell_id, spell        the spell, by TAKP's spell id and name
    expansion              0 Classic, 1 Kunark, 2 Velious, 3 Luclin, 4 Planes of Power, 5 Legacy of Ykesha;
                           empty when nothing found says
    expansion_name
    basis                  where the expansion comes from:
                             curated     the site's hand-curated spell lists (2024-2025), for levels 1-60
                             curated, Beastlord from Luclin
                                         curated, raised to Luclin: Beastlords came out in Luclin
                             level 61-65 levels above 60 came with the Planes of Power
                             TAKP scroll source
                                         the earliest expansion TAKP's data hands the spell's scroll out in
                                         (spells/scroll_eras.py), where it and Project Miragul's date are later
                                         than the curated value
                             introduced  the expansion the spell came out in, as Project Miragul lists it
                             unknown     nothing found
    introduced             the expansion the spell itself came out in, for any class, as Project Miragul
                           (projectmiragul.org) lists it; empty if it isn't listed

A class can't get a spell before its expansion's level cap allows it (50 in Classic, 60 through Luclin, 65 in the
Planes of Power), and the levels a class got spells at changed over the years, so the levels here are TAKP's.
`manage.py check_class_spell_eras` compares the file with the game database.
"""
import csv
from functools import lru_cache
from pathlib import Path

CLASS_SPELL_ERAS_FILE = Path(__file__).resolve().parent / 'data' / 'class_spell_eras.csv'
FIELDS = ['class_id', 'class', 'level', 'spell_id', 'spell', 'expansion', 'expansion_name', 'basis', 'introduced']

CLASSIC, KUNARK, VELIOUS, LUCLIN, PLANES_OF_POWER = range(5)
# The highest level each expansion allowed
LEVEL_CAPS = {CLASSIC: 50, KUNARK: 60, VELIOUS: 60, LUCLIN: 60, PLANES_OF_POWER: 65}
BEASTLORD = 15


def earliest_for_level(level):
    """The first expansion whose level cap reaches the level."""
    return next(era for era, cap in sorted(LEVEL_CAPS.items()) if level <= cap)


def _int(value):
    return int(value) if value != '' else None


@lru_cache(maxsize=1)
def rows():
    """Every row of the file, with numbers as ints (empty expansion or introduced as None)."""
    with open(CLASS_SPELL_ERAS_FILE, newline='') as f:
        return tuple({**row, 'class_id': int(row['class_id']), 'level': int(row['level']),
                      'spell_id': int(row['spell_id']), 'expansion': _int(row['expansion']),
                      'introduced': _int(row['introduced'])}
                     for row in csv.DictReader(f))


@lru_cache(maxsize=16)
def class_spell_expansions(class_id):
    """{spell_id: expansion} for one class's spells; spells with no known expansion are left out."""
    return {row['spell_id']: row['expansion'] for row in rows()
            if row['class_id'] == class_id and row['expansion'] is not None}
