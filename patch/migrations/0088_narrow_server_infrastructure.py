"""
Server Infrastructure taken from 100 messages where the word that gave it, "server", doesn't mean running the
servers. The topic is found from the words server, downtime, maintenance and restart (patch/tagging.py), and
about a third of its messages had it only from lines such as "These are currently available on the Test server",
"Fixed some missing strings on the server select screen" or "Today's patch consisted mostly of server-side
changes".

Every Server Infrastructure message was read (dev copy, 2027-01-01). A message is listed in REMOVED only when
every line with one of the topic's words uses "server" in one of these senses, and nothing else in its text is
about infrastructure (its whole text was checked for lag, stability, downtime, maintenance, restarts, outages,
performance, hardware, network, zone and world crashes and merges):

- ruleset: a kind of server (Test, Live, PvP, Firiona Vie, Legends, progression, Beta) or a named server as the
  place a game change applies, "all servers", "your server", or a per-server limit ("per character per server")
- select: the server select screen, the login screen, /camp server
- side: the server as where a change was made or game logic runs ("server-side changes", "out of sync on the
  client and server")

The topic stays on every message about running the servers: downtime, restarts, updates and maintenance windows,
hardware and network, server, zone and world stability, crashes, lag and performance, opening, splitting and
merging servers, and moving characters between them. The full list with every quoted line, and the reasons, is
in the review that went with this change. Two messages that have the topic from "downtime" and "maintenance" in
their in-game sense (a mercenary's "downtime timer", "a maintenance crew") are not about "server" and keep it.

This is a list, not a rule: it takes the topic only from these messages, and only when the quoted words are still
in the message's text. Undoing this gives the topic back to the same messages.
"""
from django.db import migrations, transaction

TOPIC = 'server-infrastructure'

# message: (what "server" means in it, words of its text that show it)
REMOVED = {
    '1999-02-10-1': ('ruleset',
        'to restore their accounts need to use the Test Server. If you want to connect to the'),
    '1999-04-16-1': ('ruleset',
        'From the Test Server page (Note: Applies only to Test'),
    '1999-07-16-1': ('ruleset',
        'play enhancements have been made to the Test Server,'),
    '1999-12-21-1': ('ruleset+side',
        'properly (we promise!), and available on all servers.'),
    '2000-02-17-1': ('ruleset',
        'following changes have been implemented on the live servers:'),
    '2000-02-23-1': ('ruleset+side',
        "Today's patch was primarily comprised of server-side changes in"),
    '2000-08-30-1': ('select',
        'game, exited to the server selection screen, and tried to'),
    '2000-09-19-1': ('ruleset+select',
        '*Server Selection Screen*'),
    '2000-10-03-1': ('side',
        "Today's patch consisted mostly of server-side changes, additions, and"),
    '2000-12-19-1': ('ruleset+select',
        'been implemented on the Live servers:'),
    '2001-01-09-1': ('select',
        '- The additional options for /camp (/camp server, /camp desktop) have'),
    '2001-02-21-2': ('side',
        'possess only one. When this change occurs, the server deletes additional items upon'),
    '2001-03-27-3': ('side',
        '- Added server-side filtering for the chat channels.'),
    '2001-05-30-1': ('ruleset',
        'been expanded to 30 names per character per server. The new ignore list'),
    '2001-06-04-1': ('side',
        "Today's patch consisted only of server-side data, and does not contain"),
    '2001-06-27-1': ('ruleset',
        '- If you go link dead on a PvP server and are killed you can still be'),
    '2001-09-30-1': ('ruleset',
        'Firiona Vie server is available on Test now:'),
    '2001-11-07-1': ('ruleset',
        'Tonight we have patched something to the PvP servers that many players'),
    '2001-12-03-1': ('ruleset',
        'the Test server over the past couple of days,'),
    '2002-02-01-1': ('ruleset',
        'This means that in order to access the Test Server you will need to run'),
    '2002-03-19-1': ('side',
        'and on the various class and server boards. We appreciate all the'),
    '2002-06-06-1': ('ruleset',
        '- Your server should once again have Trivial'),
    '2002-07-24-1': ('ruleset',
        'servers. Many of you will find that it'),
    '2003-03-13-1': ('ruleset',
        'the players on your assigned server. Your role as a Guide will also'),
    '2003-04-08-1': ('ruleset',
        '- Cross-server tells are now filtered under the'),
    '2003-05-27-1': ('ruleset',
        'to seeing how these changes play out on Test Server.'),
    '2003-06-11-1': ('ruleset+side',
        "the same account and server. No-Drop and No Rent items can't"),
    '2003-08-06-1': ('ruleset',
        'text filters. We will bring those to the Live servers as soon as we'),
    '2003-08-07-2': ('select+side',
        'Pre-order yours today by pressing Pre-order at the server select'),
    '2003-10-09-1': ('ruleset',
        'Legends server. These are Guk-themed raids, one'),
    '2004-01-22-1': ('select+side',
        'Pre-order yours today by pressing Pre-order at the server select screen, or at https://store.station.sony.com!'),
    '2004-01-30-1': ('ruleset',
        'Make sure you log onto the Test server to see what other changes we are'),
    '2004-06-02-1': ('ruleset+side',
        'Collision fixes collide with servers!'),
    '2004-08-11-1': ('ruleset',
        'All New PVP System for PVP Servers *'),
    '2005-01-26-1': ('ruleset+side',
        'Mistmoore and SplitPaw revamps live for all servers'),
    '2005-03-17-1': ('ruleset',
        'Firiona Vie server.'),
    '2005-09-13-1': ('ruleset',
        'EverQuest players can play on the Escape To Norrath server by using the'),
    '2005-10-27-1': ('ruleset',
        'has been on display on our Escape to Norrath server (www.escapetonorrath.com)'),
    '2005-12-07-1': ('ruleset',
        '- Corrected an issue that prevented server-based suffixes for the Cazic Thule'),
    '2005-12-13-1': ('ruleset',
        '- Corrected an issue that prevented server-based suffixes for the Cazic Thule'),
    '2007-10-30-1': ('ruleset',
        'are now also not tradable on the Firiona Vie server.'),
    '2008-02-28-1': ('select',
        '- Old Man Thorren on the Beta server is now able to take tokens from'),
    '2008-04-17-1': ('ruleset',
        '/who commands now use a similar code path to server wide /who all commands.  Note'),
    '2008-10-07-1': ('ruleset',
        'character slots available on the Firiona Vie server to 3 characters.'),
    '2008-10-21-1': ('ruleset',
        'server was selected as the winner for'),
    '2008-11-21-1': ('ruleset',
        'is now available for testing over on the Test Server. You can use /testcopy on the'),
    '2009-02-11-1': ('ruleset',
        'that caused items to be lost on the Firiona Vie server (mostly).'),
    '2009-02-26-1': ('select',
        'function. These are currently available on the Test server. If you use a custom UI or just'),
    '2009-07-15-1': ('ruleset',
        '- Removed the NO TRANSFER flag from 51/50 server starting gear that prevented augments'),
    '2009-08-12-1': ('side',
        '- New Spam Filter: Added server-side SPAM filtering to reduce'),
    '2009-09-15-1': ('ruleset',
        'wedding pack can now be traded on the Firiona server.'),
    '2009-12-15-1': ('ruleset',
        'tokens can no longer be traded on the Firiona Vie server.'),
    '2011-01-13-1': ('ruleset',
        'divine aura effect whenever they zone on a PvP server.'),
    '2011-06-15-1': ('ruleset',
        '*** Progression Servers ***'),
    '2012-06-27-1': ('ruleset',
        'experience over this new range.  Progression servers will not get this bonus until'),
    '2014-02-19-1': ('ruleset+side',
        '- Progression servers have a new poll available regarding'),
    '2014-03-12-1': ('ruleset',
        'the Underfoot expansion has launched on your server.'),
    '2014-04-29-1': ('ruleset',
        'are now available on Time-Locked Progression Servers. See the Progression Server section'),
    '2015-01-21-1': ('ruleset',
        'Alerynril in Plane of Knowledge. On progression servers, Rain of Fear must be open to'),
    '2015-04-22-1': ('ruleset',
        'These harbingers will not appear on Progression servers until House of Thule is unlocked.'),
    '2015-06-17-1': ('ruleset',
        '*** Progression Servers ***'),
    '2015-09-23-1': ('ruleset',
        '- The server is no longer alcohol powered and'),
    '2016-05-18-1': ('ruleset+side',
        'required Secrets of Faydwer to be unlocked on the server and owned by the player in order'),
    '2016-07-06-1': ('ruleset+side',
        '*** Progression Servers ***'),
    '2016-08-17-1': ('ruleset+side',
        'their anti-exploit mechanic disabled once the server has unlocked Prophecy of Ro. With'),
    '2016-09-21-1': ('ruleset+select+side',
        'Key Ring will now be accessible on progression servers before The Darkened Sea, if you'),
    '2016-12-14-1': ('ruleset',
        'Sebilisian Coins are now Tradable on the Firiona Vie server.'),
    '2017-04-19-1': ('ruleset+side',
        '*** Progression Servers ***'),
    '2017-05-17-1': ('ruleset',
        '- Non-Progression servers can now create Imbued Black Sapphire'),
    '2017-07-19-1': ('ruleset+side',
        '*** Progression Servers ***'),
    '2017-11-15-1': ('ruleset',
        'used if Seeds of Destruction is open on your server.'),
    '2018-01-17-1': ('ruleset+select+side',
        '*** Progression Servers ***'),
    '2018-08-15-1': ('ruleset',
        'prevented Kapok Leaves from dropping on specific servers.'),
    '2018-12-11-1': ('ruleset+side',
        '*** Progression Servers ***'),
    '2019-01-16-1': ('ruleset',
        'using the /outputfile command will now include a server name. Ex: Soandso_Test-Inventory.txt.'),
    '2019-04-17-1': ('ruleset+side',
        '- There are no longer Progression Server specific spawns in open world'),
    '2019-09-18-1': ('ruleset',
        'Corrected an error that made fire pets on Progression servers deal more damage than expected'),
    '2019-12-18-1': ('ruleset+select+side',
        '*** Progression Servers ***'),
    '2020-04-15-1': ('ruleset+select',
        'have been open for 3, 6, and 9 months on live servers. On Progression Servers these'),
    '2020-05-20-1': ('ruleset',
        '*** Progression Servers ***'),
    '2020-06-17-1': ('ruleset+side',
        '*** Progression Servers ***'),
    '2020-12-10-1': ('select+side',
        '- Fixed some missing strings on the server select screen.'),
    '2021-03-10-1': ('ruleset',
        '- Players should now only have to confirm the server ruleset on Aradune and Rizlona'),
    '2021-04-21-1': ('ruleset',
        'available once Planes of Power opens on your server.'),
    '2021-05-19-1': ('ruleset',
        '- Fixed a typo in the Server Transfer Window.'),
    '2021-06-16-1': ('ruleset',
        'this month from June 16 to June 30! Available on servers with Underfoot unlocked. Individual'),
    '2022-01-19-1': ('ruleset',
        '*** Progression Servers ***'),
    '2022-06-15-1': ('ruleset',
        'Velious is now free-to-play on Test and Live servers.'),
    '2023-01-18-1': ('ruleset',
        '*** Progression Servers ***'),
    '2023-04-19-1': ('ruleset',
        'will not offer items that are not usable on your server at the time of opening.'),
    '2023-08-16-1': ('ruleset',
        '*** Progression Servers ***'),
    '2024-01-17-1': ('ruleset+side',
        'factor in: perk, legacy character, and level and server-based experience modifiers.'),
    '2024-04-17-1': ('ruleset',
        '- The alternate currency server bonus should now affect adventure'),
    '2024-05-22-1': ('select',
        '- Fixed a crash while in the server selection window.'),
    '2024-06-19-1': ('ruleset+select+side',
        '- The server select screen has been updated'),
    '2025-05-21-1': ('ruleset+select',
        '- Added a View Characters button at server select that will display the names'),
    '2025-10-15-1': ('ruleset',
        "the Friends window will now accept entering a server before a player's name. The list"),
    '2026-01-21-1': ('ruleset+select',
        'device reset failure when logging out to the server select screen.'),
    '2026-02-11-1': ('ruleset',
        'following books do not progress correctly if the server has bonus evolving item experience.'),
    '2026-05-20-2': ('ruleset+side',
        'an expansion that has not yet launched on the server.'),
}


def _removed(apps):
    """The listed messages whose text still has the quoted words."""
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    return [m for m in PatchMessage.objects.filter(slug__in=REMOVED).only('id', 'slug', 'body_plaintext')
            if REMOVED[m.slug][1] in (m.body_plaintext or '')]


def take_topic(apps, schema_editor):
    PatchTag = apps.get_model('patch', 'PatchTag')
    tag = PatchTag.objects.filter(slug=TOPIC).first()
    if tag is None:
        return
    check_starting_state(apps)
    with transaction.atomic():
        for message in _removed(apps):
            message.tags.remove(tag)


def check_starting_state(apps):
    """Stop unless every listed message has the topic now, so that undoing this gives it back only where it was."""
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    listed = PatchMessage.objects.filter(slug__in=REMOVED).prefetch_related('tags')
    found = {m.slug: m for m in listed}
    problems = [f'{s} is missing' for s in sorted(set(REMOVED) - set(found))]
    problems += [f'{s} no longer has the quoted words' for s, m in sorted(found.items())
                 if REMOVED[s][1] not in (m.body_plaintext or '')]
    problems += [f'{s} does not have Server Infrastructure' for s, m in sorted(found.items())
                 if TOPIC not in {t.slug for t in m.tags.all()}]
    if problems:
        raise RuntimeError('This database differs from the one the list was made from; nothing was changed:\n  '
                           + '\n  '.join(problems))


def give_topic_back(apps, schema_editor):
    PatchTag = apps.get_model('patch', 'PatchTag')
    tag = PatchTag.objects.filter(slug=TOPIC).first()
    if tag is None:
        return
    with transaction.atomic():
        for message in _removed(apps):
            message.tags.add(tag)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0087_plural_topic_words'),
    ]

    operations = [
        migrations.RunPython(take_topic, give_topic_back),
    ]
