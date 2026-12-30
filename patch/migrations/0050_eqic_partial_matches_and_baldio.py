"""
Settle the partial matches between the site and two saved pages (eqic.net's patch archive and the official boards'
post of March 28, 2001), and add Baldio's two February 17, 2000 pages:
- six messages: Baldio's spell-change addendum of February 17, 2000 (removing it from the known missing list);
  eqic.net's updated April 10, 2000 message (another version of it), and the store and EULA notices under the same
  date; eqic.net's shipping update of May 10, 2000; and the boards' shorter wording of the March 27, 2001 2:00 am
  message (another version of it);
- eqic.net or Baldio as another copy on five messages, with the dates they give where these differ, and the extra
  lines of eqic.net's copies quoted in two messages' notes.
Undoing this removes all of it and puts the missing-list entry back.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'

TEXT_2000_02_17_3 = CR.join([
    "Here's some more information on spell changes which weren't in the patch message:",
    '',
    '- Mana costs for enchanting metals has been reduced.',
    "- Dyn's Dizzying Draught has been altered slightly. It now reduces AC, Agility, and drains mana as well as spinning the target.",
    '- Blanket of Forgetfulness has received a minor upgrade.',
    '- Burnout III now has a slightly higher haste bonus.',
])
TEXT_2000_04_11_1 = CR.join([
    '***Updated Patch Message***',
    '',
    'The following is a list of changes that were implemented on the Live EverQuest servers today:',
    '',
    '*Spells*',
    '',
    '- You will now receive a message when attempting to mesmerize a creature that is immune to that type of spell.',
    '- You can now right-click-and-hold on bard songs to determine what instrument skill is used by the spell.',
    "- Dyn's Dizzying Draught has had its recast time lowered significantly.",
    "- Corrected a bug in the Druid root+damage spells (Enveloping roots series) that caused the spell's damage to have a chance of breaking the spell. They work much better now.",
    '- The Magicians Phantom Armor series now grants HP regeneration.',
    '- The Druid spell, dance of the fireflies, has been changed from "Outdoor only" to "Night only". It may now be cast in dungeons.',
    '- Corrected a typographical error that allowed high level magicians to inscribe the Malosi spell. It was not intended for magicians under level 50.',
    '- Augment Death has had its mana cost doubled, and its duration tripled.',
    '',
    '*General Changes/Fixes*',
    '',
    '- Items have gained the ability to be restricted by Deity. If a deity restriction is placed upon an item, it will show when you right-click-and-hold on the item.',
    '- The AC on the mid-level cleric quest armor has been increased.',
    '- The Terror Mask will now cast "Fear" instead of "Call of Bones" as previously announced. The "Call of Bones" effect was placed on this item by mistake.',
    '- The Mempo of Likato now grants AC.',
    '- The Quest for the Short Sword of Morin has been fixed.',
    '- Some spawn-time problems in Mistmoore have been repaired.',
    '- Five spawn-time problems were identified in regards to the Armor of Ro (Paladin) quests. They have been fixed and Paladins should have a much easier time of obtaining their armor.',
    '- Pets should now attack Willowisps on command.',
    '- Many spell-gems and icons have been changed to reflect the appropriate action of the spell. Be sure to reacquaint yourself with your spell line-up.',
    '- Fixed a bug that caused targetable bard songs to ignore the instrument in use.',
    '',
    '*Kerra Ridge*',
    '',
    "- Kerra Ridge has been completely revamped. The target level-range for the zone has been slightly increased. In addition, many new quests have been added to the zone. The faction for Kerrans has been changed so that those who killed them indiscriminately before today's update can take part. Be warned that the Kerrans still do not like everyone.",
    '',
    '*Paw*',
    '',
    '- Paw has received another minor difficulty adjustment. In addition, item drop percentages have been increased.',
    '',
    '*The Plane of Hate*',
    '',
    '- The Plane of Hate has received an item-drop/spawn-time revamp. Take care in your exploration of this zone as many things have changed.',
    '',
    '- The EverQuest Team',
])
TEXT_2000_04_11_2 = CR.join([
    '***PATCH NOTICE***',
    '',
    'We are happy to announce the grand opening of the EverQuest store. Through the store we will be offering the EverQuest: Ruins of Kunark Upgrade to current EverQuest subscribers. Please note, that we will not start shipping Kunark Upgrade orders until 4/11/00.',
    '',
    '-The EverQuest Team',
])
TEXT_2000_04_11_3 = CR.join([
    '***ANNOUNCEMENT***',
    '',
    "Ok. We put the poll in, and with roughly 15,000 people participating the poll came up with 83% of the people being fine with us running the check for cheating. DESPITE THIS POLL we have decided that it's the wrong thing to do. Enough people have convinced us that it's chipping away a little too much at people's privacy EVEN if they do consent for us to implement this policy.",
    '',
    'Therefore, the change to the EULA will read as follows:',
    'Solely for the purpose of patching and updating the Game, you hereby grant us permission to (i) upload Game file information from the Everquest directory and (ii) download Game files to you.',
    '',
    'Now, before anyone wonders exactly what this is, let me explain. Technically speaking we probably should have had this language in there from day one for you to consent us to even download new game files to you in the first place. We apologize for not realizing that we should have gotten this consent, but live and learn.',
    '',
    "We can admit when we make mistakes, and I believe this is a case where we owe an apology to our Playerbase. In our haste to try and thwart people from damaging the game we went overboard. There will be absolutely no scanning of anyones computer for any reason other than the normal patching process (which won't do any sort of checking on what you have running).",
    '',
    'Regards,',
    '',
    'John Smedley',
    'President and CEO',
    'Verant Interactive, Inc.',
])
TEXT_2000_05_10_1 = CR.join([
    '** Shipping Update ** We believe all orders that we have recieved (and successfully billed) have been shipped out and should be recieved within 3-6 business days. If you are unhappy with that delay, you may cancel your order and recieve a full refund by emailing kunarkrefund@verant.com. If you have any questions you may call the phone number listed in the Kunark FAQ on www.everquest.com',
])
TEXT_2001_03_27_3 = CR.join([
    '***Fan Faire Reminder***',
    '',
    'Registration for the San Diego Fan Faire closes on Wednesday, March 28th, and we are running out of spaces. Once all the spaces are taken, we will not be accepting any further registrations (or walk-ins). So if you plan to attend sign up before someone else gets your spot. Head over to www.everquest.com to register.',
    '',
    '*** Patch Day ***',
    '',
    '*Spell Changes and Additions*',
    '',
    '- A new teleportation spell has been added to the game for both Druids and Wizards. These are self-only gate spells to the Dreadlands. These spells should be available on the more exclusive spell vendors in Norrath.',
    '',
    '- Increased the drop rate on some Kunark spells.',
    '',
    "- Wizards now have access to a new type of spell that only works on certain types of target. Generically called 'bane' spells, a few are now available in the game. May your quest for such spells be successful.",
    '',
    '*Item Changes*',
    '',
    '- Changed the effects on the Singing Steel Boots and Greaves. After a fair amount of concern from players, we have removed the summon food and water effects from these items. They have been replaced with modified versions of Aria of the Eagles (boots) and Appalling Screech (greaves).',
    '',
    '- The Incandescent Bracer can now be worn on the wrist rather than the waist.',
    '',
    '- The Incarnadine Breastplate must now be worn to activate.',
    '',
    '- Changed spell effects on Pauldrons of the Fearsome and Fearsome Shield to right click and worn to activate.',
    '',
    '*Bug Fixes*',
    '',
    '- Fixed a bug that was causing some players to zone into the Warrens at the wrong location.',
    '',
    '- Corrected an error with the Bixie Sword Blade, changing its delay from 6 to 16.',
    '',
    '- Fixed a bug where Iskar Monks were unable to Feign Death after Foraging.',
    '',
    '- Kodiaks in the Great Divide are now seen as animals.',
    '',
    '- Toxdil, the wandering rogue poison vendor, will now sell to characters even when he is away from his home.',
    '',
    '*Enhancements*',
    '',
    '- Fixed a problem that occurred when players mistyped /guild. Typing /guildd in the chat window is the shortcut for typing /guilddelete. /guildd now has a confirmation box so that such an error should no longer lead to the accidental deletion of a guild.',
    '',
    "- Added /showspelleffects. Using this toggle ('on' or 'off') a player can turn on or off the display of particle effects for spells. This will only affect spells, not world effects like waterfalls or weapon particle effects. This should allow you to turn off many of the 'lag' inducing effects of spells while still being able to see some of the awesome effects, like those on certain paladin weapons…",
    '',
    "- Added server-side filtering for the chat channels. This will allow you to turn off guild chat, shouts, auctions, oocs, 'my misses', 'others misses', 'others hits', 'attacker misses me', PC spells (all options), NPC spells and Bard songs (all options) at the server instead of at the client. This can reduce that amount of data sent to you over your connection, and can help those with slower connections with better performance and connectivity.",
    '',
    '- Ships will now be announcing their arrival in most zones. They will also be announcing their progress to any zone they travel through. Any zones of that they are not currently making announcements in will be added in the next patch or two.',
    '',
    "- Shift – Left and Shift – Right will now repeat in the chat window. This means that when editing what you've typed, you can just hold down the Shift and Left Arrow keys and the cursor will move left until it reaches the beginning of the line or until you release the keys.",
    '',
    '- The spell slot number will now show up in front of the spell name when you press Alt to cast a spell using the Alt-Spell Number method.',
    '',
    '- View perspective in wolf form has been fixed. First-person view will now be on level with the wolf, rather than a few feet above it.',
    '',
    "- Trade skill success and failure messages will be sent to the craftsperson's group instead of just the craftsperson, as long as the craftsperson is using the proper ingredients.",
    '',
    '- In order to prevent a few trade scams, money can no longer be removed from a trade window. You will have to cancel the trade and start over to adjust the amount of money involved in the trade.',
    '',
    '*Quest*',
    '',
    "Several new quests have been added as well, so don't be afraid to talk to the folks of Norrath, they might have new information for you.",
    '',
    '- The EverQuest Team',
])

MESSAGES = {
    '2000-02-17-3': ({
        'title': 'February 17, 2000 (2)',
        'header': 'FEBRUARY 17, 2000',
        'patch_date': datetime.datetime(2000, 2, 17, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 3,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_02_17_3,
        'body_markdown': TEXT_2000_02_17_3,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, on a page of its own after its copy of the day's patch message. The Project 1999 wiki and Dolalin's eq-archives took it from Baldio.",
    }, ['spells'], [
        ('Baldio', 'http://www.tski.co.jp/baldio/patch/20000217b.html', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ], None),
    '2000-04-11-1': ({
        'title': 'April 11, 2000',
        'header': '4-11-2000',
        'patch_date': datetime.datetime(2000, 4, 11, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_04_11_1,
        'body_markdown': TEXT_2000_04_11_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 4-11-2000. It is the April 10, 2000 message, updated: Dyn\'s Dizzying Draught has its "recast" time lowered (the April 10 message says "casting"), and a line about Augment Death is added. Two more notices follow it there under the same date (April 11, 2000 (2) and (3)); the order they were posted in isn\'t known.',
    }, ['bugfix', 'class_changes', 'spells', 'items', 'zones'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ], '2000-04-10-1'),
    '2000-04-11-2': ({
        'title': 'April 11, 2000 (2)',
        'header': '4-11-2000',
        'patch_date': datetime.datetime(2000, 4, 11, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_04_11_2,
        'body_markdown': TEXT_2000_04_11_2,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 4-11-2000, after the updated patch message of that date. It says Kunark Upgrade orders will not ship "until 4/11/00"; eqic.net gives no other date for it.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ], None),
    '2000-04-11-3': ({
        'title': 'April 11, 2000 (3)',
        'header': '4-11-2000',
        'patch_date': datetime.datetime(2000, 4, 11, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 3,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_04_11_3,
        'body_markdown': TEXT_2000_04_11_3,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 4-11-2000, after the updated patch message and the EverQuest store notice of that date.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ], None),
    '2000-05-10-1': ({
        'title': 'May 10, 2000',
        'header': '5-10-2000',
        'patch_date': datetime.datetime(2000, 5, 10, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'kunark',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_05_10_1,
        'body_markdown': TEXT_2000_05_10_1,
        'source_notes': "From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 5-10-2000. There it follows the Newbie Guards message (on the site as May 12, 2000, the date Baldio gives it) under the same date; whether the two were one notice isn't known.",
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ], None),
    '2001-03-27-3': ({
        'title': 'March 27, 2001  2:00 am (2)',
        'header': 'March 27th, 2:00 am',
        'patch_date': datetime.datetime(2001, 3, 27, 2, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 3,
        'patch_year': 2001,
        'patch_type': 'patch',
        'expansion': 'velious',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2001_03_27_3,
        'body_markdown': TEXT_2001_03_27_3,
        'source_notes': 'Posted on the official EverQuest message boards (Developer\'s Corner) on 03-28-2001 at 01:22 PM Pacific, in a post that repeats the patch messages of March 27 and 28, 2001; this one is headed "March 27th, 2:00 am". It is shorter than the March 27, 2001 2:00 am message as Allakhazam gives it: it lacks the line about hitpoint updates and parts of three others, and words two lines differently. Which wording came first isn\'t known.',
    }, ['bugfix', 'class_changes', 'spells', 'items', 'zones', 'server'], [
        ('Sony EverQuest message boards', 'https://web.archive.org/web/20011228012911/http://boards.station.sony.com/ubb/everquest/Forum1/HTML/000002.html', '', '', ''),
    ], '2001-03-27-1'),
}

# slug: (position, source name, url, note, date it gives when that differs, text added to the notes)
COPIES = {
    '2000-02-17-1': (2, 'Baldio', 'http://www.tski.co.jp/baldio/patch/20000217a.html',
        'Lacks the opening line ("Enjoy! The following changes have been implemented on the live servers:") and the sign-off, and has "(XXX)" where this has "(###)".',
        None, ''),
    '2000-05-12-1': (1, 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
        'Dated 5-10-2000 there, headed "*Newbie Guards*" and ending "Thank you, The EverQuest Team". The shipping update that follows it there is on the site as May 10, 2000.',
        datetime.date(2000, 5, 10), ''),
    '1999-10-13-1': (1, 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
        'Opens with an introduction to the optional patch system (quoted in the notes above), names the class on three spell lines, and ends "- The EverQuest Team".',
        None, 'eqic.net\'s copy, which the Project 1999 wiki also gives, opens: "We are excited to announce the implementation of the new "Optional" patch system. This new system will allow players to download new optional files such as zones, music, character animations, etc. After the EverQuest executable is run (everquest.exe), and once the download is complete, you will receive an option to patch the "optional" files. If "Yes" is selected, the optional files will begin downloading, if "No" is selected, you will bypass the optional files and continue. Please note that this optional patch requestor will appear every time everquest.exe is run. In addition to the optional patch program, the following changes and enhancements have been made:"'),
    '1999-09-26-1': (1, 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
        'Dated 09-24-99 there. It continues with four Test Server changes (quoted in the notes above) and ends "- The EverQuest Team".',
        datetime.date(1999, 9, 24), 'eqic.net\'s copy continues: "Also: The following enhancements have been made to the Test Server: - Experience and looting rights is now awarded based on group aggregate damage (i.e. If a group\'s combined damage if greater than an individual player, the group members will be given the exp. and looting rights). - NPC corpses will only remain for 8 minutes. - If a party member goes link-dead, the remaining members will be notified. When the link-dead player returns, the group members will be notified as well. - Pets with greater than 20 hit points cannot receive hit point buffs." The same four changes are in the September 28, 1999 message.'),
    '1999-12-14-1': (1, 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
        'Opens "The following changes have been implemented with this minor update." and ends "- The EverQuest Team".',
        None, ''),
}

MISSING = [
    {'date': datetime.date(2000, 2, 17), 'description': "Spell changes left out of the day's patch message",
     'source_name': 'Baldio', 'source_url': 'http://www.tski.co.jp/baldio/patch/20000217b.html', 'translated_from': '',
     'note': ''},
]


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _create(apps, slug, fields, tags, sources, variant_of):
    """Create the message unless its address or title is taken; returns it, or None if it was already there."""
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchTag = apps.get_model('patch', 'PatchTag')
    existing = PatchMessage.objects.filter(slug=slug).first()
    if existing is not None:
        if fingerprint(existing.body_plaintext) == fingerprint(fields['body_plaintext']):
            return None  # already added
        raise RuntimeError(f"{slug} is already used by another message")
    if PatchSlugRedirect.objects.filter(old_slug=slug).exists():
        raise RuntimeError(f"{slug} was used before and redirects elsewhere")
    if PatchMessage.objects.filter(title=fields['title']).exists():
        raise RuntimeError(f"the title {fields['title']!r} is taken")
    day = fields['patch_date'].replace(hour=0, minute=0)  # the UTC day, as patch.utils.patch_day reads it
    if PatchMessage.objects.filter(patch_date__gte=day, patch_date__lt=day + datetime.timedelta(days=1),
                                   patch_number_this_date=fields['patch_number_this_date']).exists():
        raise RuntimeError(f"another message has {slug}'s date and number")
    message = PatchMessage.objects.create(slug=slug, **fields)
    if variant_of:
        message.variant_of = PatchMessage.objects.get(slug=variant_of)
        message.save(update_fields=['variant_of'])
    message.tags.set(PatchTag.objects.filter(slug__in=tags))
    PatchSource.objects.bulk_create(
        PatchSource(patch_message=message, position=i, name=name, url=url, translated_from=language,
                    posted=posted, note=note)
        for i, (name, url, language, posted, note) in enumerate(sources))
    return message


def _add_copies(apps):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    for slug, (position, name, url, note, claimed, extra) in COPIES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or message.sources.filter(url=url).exists():
            continue
        for source in message.sources.filter(position__gte=position).order_by('-position'):
            source.position += 1
            source.save(update_fields=['position'])
        PatchSource.objects.create(patch_message=message, position=position, name=name, url=url, note=note)
        if claimed is not None:
            PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=claimed, source_name=name,
                                                 defaults={'source_url': url, 'note': f"{name}'s date"})
        if extra and extra not in message.source_notes:
            message.source_notes = f'{message.source_notes} {extra}'.strip()
            message.save(update_fields=['source_notes'])


def _remove_copies(apps):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    for slug, (position, name, url, note, claimed, extra) in COPIES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None:
            continue
        if claimed is not None:
            PatchDateClaim.objects.filter(patch_message=message, claimed_date=claimed, source_name=name,
                                          source_url=url).delete()
        if extra and message.source_notes.endswith(extra):
            message.source_notes = message.source_notes[:-len(extra)].rstrip()
            message.save(update_fields=['source_notes'])
        removed = message.sources.filter(url=url, name=name, note=note).first()
        if removed is None:
            continue
        gone = removed.position
        removed.delete()
        for source in message.sources.filter(position__gt=gone).order_by('position'):
            source.position -= 1
            source.save(update_fields=['position'])


def add(apps, schema_editor):
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for slug, (fields, tags, sources, variant_of) in MESSAGES.items():
        _create(apps, slug, fields, tags, sources, variant_of)
    _add_copies(apps)
    for entry in MISSING:
        KnownMissingMessage.objects.filter(date=entry['date'], description=entry['description']).delete()


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for entry in MISSING:
        KnownMissingMessage.objects.get_or_create(date=entry['date'], description=entry['description'],
                                                  defaults=entry)
    _remove_copies(apps)
    for slug, (fields, tags, sources, variant_of) in MESSAGES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is not None and fingerprint(message.body_plaintext) == fingerprint(fields['body_plaintext']):
            message.delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0049_list_eqic_as_a_copy'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
