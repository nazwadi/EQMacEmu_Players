# Gives the zone guides' images real alt text in place of their file names, from zones/data/guide_image_alt_text.tsv
# (each image was looked at: maps of their zones, and one picture of the city firepots). Only the alt value of the
# images listed changes: the migration checks every section is otherwise byte for byte the same, and stops if not.
# Images whose files don't exist are not listed and keep their alt text. Also says in the admin how to add a
# picture with a caption to a section.
import csv
import re
from pathlib import Path

from django.db import migrations, models

DATA = Path(__file__).resolve().parent.parent / 'data' / 'guide_image_alt_text.tsv'
IMG = re.compile(r'<img\b[^>]*>', re.IGNORECASE)
ALT = re.compile(r'(\balt=")([^"]*)(")')
SRC = re.compile(r'\bsrc="([^"]*)"')
BODY_HELP = ('HTML, shown as written. To add a picture, with a caption if wanted: <figure><img src="…" alt="what it '
             'shows"><figcaption>Caption</figcaption></figure>. Add class="zone-figure-right" to the figure to set '
             'it beside the text on wide screens.')


def rows():
    with DATA.open(encoding='utf-8') as fh:
        yield from csv.DictReader((line for line in fh if not line.startswith('#')), delimiter='\t')


def without_alts(body):
    return IMG.sub(lambda m: ALT.sub(r'\1\3', m.group(0)), body)


def rewrite(apps, forward):
    ZoneSection = apps.get_model('zones', 'ZoneSection')
    wanted = {}
    for row in rows():
        old, new = (row['old_alt'], row['new_alt']) if forward else (row['new_alt'], row['old_alt'])
        wanted[(row['guide'], row['src'], old)] = new
    guides = {guide for guide, _, _ in wanted}
    changed, images, problems = 0, 0, []
    for section in ZoneSection.objects.filter(guide__short_name__in=guides, body__icontains='<img'):
        guide = section.guide.short_name

        def one(match):
            nonlocal images
            tag = match.group(0)
            src, alt = SRC.search(tag), ALT.search(tag)
            key = (guide, src.group(1) if src else '', alt.group(2) if alt else None)
            if key not in wanted:
                return tag
            images += 1
            return ALT.sub(lambda a: a.group(1) + wanted[key] + a.group(3), tag, count=1)

        body = IMG.sub(one, section.body)
        if body == section.body:
            continue
        if without_alts(body) != without_alts(section.body):
            problems.append(f'{guide} section {section.pk}')
            continue
        section.body = body
        section.save(update_fields=['body'])
        changed += 1
    if problems:
        raise RuntimeError('Only alt text may change, but more would in: ' + ', '.join(problems))
    print(f'\n    Alt text {"set" if forward else "put back"} on {images} image(s) in {changed} section(s).')


class Migration(migrations.Migration):

    dependencies = [
        ('zones', '0011_remove_zonepage'),
    ]

    operations = [
        migrations.RunPython(lambda apps, schema_editor: rewrite(apps, True),
                             lambda apps, schema_editor: rewrite(apps, False)),
        migrations.AlterField(model_name='zonesection', name='body',
                              field=models.TextField(help_text=BODY_HELP)),
    ]
