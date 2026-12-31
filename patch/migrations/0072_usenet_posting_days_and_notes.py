"""
What the saved Usenet threads (alt.games.everquest on Google Groups, in sources/Usenet) show about five 1999-2000
messages. Google Groups gives only the day of these old posts (each shows a 3:00 AM placeholder); a time is known
only where a reply quotes the post's header.

- 1999-07-13-1: eqtrade.com's copy, posted July 13, 1999 at 02:44 CST, is earlier than the Usenet post (replies
  quote its header as "Tue, 13 Jul 1999 16:08:50 +0100", 8:08 AM PT) and is word for word the site's text. The
  Usenet post is a player's repost lacking the two opening paragraphs and the sign-off, so eqtrade.com is credited
  and the Usenet post is listed after it as a copy.
- 1999-09-28-1: the Usenet repost, posted September 28, 1999, a day before eqtrade.com's copy, also lists the
  group-damage experience line under General Enhancements; its note says so.
- 1999-10-28-1: the line about the "Misses" chat filter is in none of the copies found; the notes say it comes only
  from the copy in the EverQuest live patch archive (added there in April 2021, from a source not yet known).
- 1999-10-29-1: a reply posted October 29, 1999 quotes the message; the notes say so. It stays uncredited, since the
  reply quotes only the body.
- The Usenet copies of 1999-09-28-1, 1999-10-28-1 and 2000-01-20-1 get their posting day, and the Usenet source
  description says where the days come from.

Only rows still holding what they held before are changed. Undoing this puts them back.
"""
from django.db import migrations

USENET = 'Usenet: alt.games.everquest'
EQTRADE = 'eqtrade.com'
OLD_IMPORT = 'Combined EverQuest live server patch archive, 1999–2010'

JULY_ORDER_BEFORE = [USENET, EQTRADE, 'eqvault.ign.com', 'Project 1999 wiki', "Dolalin's eq-archives"]
JULY_ORDER_AFTER = [EQTRADE, USENET, 'eqvault.ign.com', 'Project 1999 wiki', "Dolalin's eq-archives"]

# (slug, source name): ((posted, note) before, (posted, note) after)
SOURCES = {
    ('1999-07-13-1', USENET): (('', ''), (
        'July 13, 1999 at 8:08 AM PT',
        'A player\'s repost; replies quote its header as "Tue, 13 Jul 1999 16:08:50 +0100". Lacks the two opening '
        'paragraphs, on the Test Server\'s hours and the UUnet maintenance, and the sign-off.')),
    ('1999-09-28-1', USENET): (('', 'Cited by the Project 1999 wiki.'), (
        'September 28, 1999',
        'Cited by the Project 1999 wiki. A player\'s repost. It also lists the line on experience and looting '
        'rights for group aggregate damage under General Enhancements, not only under Fennin Ro Specific '
        'Enhancements; the poster calls this "an apparent oopsie".')),
    ('1999-10-28-1', USENET): (('', ''), ('October 28, 1999', '')),
    ('2000-01-20-1', USENET): (('', ''), ('January 20, 2000', '')),
}

# slug: (notes before, notes after)
NOTES = {
    '1999-10-28-1': ('', 'The line about the "Misses" chat filter is only in the copy in the EverQuest live patch '
                         'archive (patches-1999.txt), from a source not yet known; the Usenet post, eqic.net, the '
                         'Project 1999 wiki and Dolalin\'s eq-archives lack it.'),
    '1999-10-29-1': (OLD_IMPORT, OLD_IMPORT + ' A reply on Usenet (alt.games.everquest, in the thread "EQ being '
                                              'Hack..Have you seen yet?"), posted October 29, 1999, quotes the '
                                              'message as "the latest message", without its heading and sign-off.'),
}

PROFILE_BEFORE = 'The alt.games.everquest newsgroup, as Google Groups keeps it.'
PROFILE_AFTER = (PROFILE_BEFORE + ' Google Groups gives only the day of these old posts; a time is given only where '
                                  'a reply quotes the post\'s header.')


def _apply(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    SourceProfile = apps.get_model('patch', 'SourceProfile')
    pick = (lambda pair: pair) if forward else (lambda pair: (pair[1], pair[0]))

    old_order, new_order = pick((JULY_ORDER_BEFORE, JULY_ORDER_AFTER))
    july = PatchMessage.objects.filter(slug='1999-07-13-1').first()
    if july is not None and list(july.sources.order_by('position').values_list('name', flat=True)) == old_order:
        rows = {s.name: s for s in july.sources.all()}
        for position, name in enumerate(new_order):
            rows[name].position = position
            rows[name].save(update_fields=['position'])

    for (slug, name), pair in SOURCES.items():
        (posted, note), (new_posted, new_note) = pick(pair)
        PatchSource.objects.filter(patch_message__slug=slug, name=name, posted=posted, note=note).update(
            posted=new_posted, note=new_note)

    for slug, pair in NOTES.items():
        old, new = pick(pair)
        PatchMessage.objects.filter(slug=slug, source_notes=old).update(source_notes=new)

    old, new = pick((PROFILE_BEFORE, PROFILE_AFTER))
    SourceProfile.objects.filter(name=USENET, description=old).update(description=new)


def forwards(apps, schema_editor):
    _apply(apps, True)


def backwards(apps, schema_editor):
    _apply(apps, False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0071_add_three_neriak_messages'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
