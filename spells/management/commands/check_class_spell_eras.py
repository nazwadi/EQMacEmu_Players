"""
Compare spells/data/class_spell_eras.csv with the game database's spell data.

    manage.py check_class_spell_eras

Lists class spells (levels 1-65, player spells) the file is missing, rows the database no longer has at that level,
and rows whose level or name differ. Exits with status 1 if any differ. The file follows TAKP's spell data; a server
with other levels will differ, and the file's levels (and its tests) would need changing to match.
"""
from django.core.management.base import BaseCommand, CommandError

from common.models.spells import SpellsNew
from spells.class_spell_eras import rows

CLASS_IDS = range(1, 16)


def database_class_spells():
    """{(class_id, spell_id): (level, name)} for player spells a class gets at levels 1-65."""
    found = {}
    fields = ['id', 'name', *[f'classes{c}' for c in CLASS_IDS]]
    for spell in SpellsNew.objects.filter(not_player_spell=0).values(*fields):
        for class_id in CLASS_IDS:
            level = spell[f'classes{class_id}']
            if level and 1 <= level <= 65:
                found[(class_id, spell['id'])] = (level, spell['name'])
    return found


class Command(BaseCommand):
    help = "Compare the class spell expansions file with the game database's spell levels."

    def handle(self, **options):
        database = database_class_spells()
        file_rows = {(row['class_id'], row['spell_id']): row for row in rows()}
        problems = []
        for key in sorted(database.keys() - file_rows.keys()):
            level, name = database[key]
            problems.append(f'missing: class {key[0]} level {level} {name} ({key[1]})')
        for key in sorted(file_rows.keys() - database.keys()):
            row = file_rows[key]
            problems.append(f"not in the database: class {key[0]} level {row['level']} {row['spell']} ({key[1]})")
        for key in sorted(file_rows.keys() & database.keys()):
            row, (level, name) = file_rows[key], database[key]
            if row['level'] != level:
                problems.append(f"level: class {key[0]} {name} ({key[1]}) is {row['level']} in the file, "
                                f"{level} in the database")
            if row['spell'] != name:
                problems.append(f"name: class {key[0]} spell {key[1]} is {row['spell']!r} in the file, "
                                f"{name!r} in the database")
        for problem in problems:
            self.stdout.write(problem)
        if problems:
            raise CommandError(f'{len(problems)} differences')
        self.stdout.write(f'{len(file_rows)} class spells match the database')
