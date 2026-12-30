"""
Add three messages that only Neriak.COM, an EverQuest fan site, is known to have, from its "General Everquest News"
section as the Internet Archive saved it in 2000 and 2001 (the saved pages are in sources/NERIAK.COM):
- May 31, 2000: Sony Pictures Entertainment's press release on acquiring Verant Interactive and naming Kelly Flock
  president and CEO of Sony Online Entertainment, dated by its own dateline (Neriak.COM posted it June 1, 2000);
- June 1, 2000 7:00 am: a client patch, headed "June 1st, 7:00am";
- March 6, 2001: the fuller text of the March 6, 2001 3:00 am message, with an announcement of the April 2001 Fan
  Faire before the patch notes, which are word for word the site's. It is another version of 2001-03-06-1.
Each is credited to neriak.com with the time Neriak.COM posted it. The header is the message's own heading line where
it has one, else Neriak.COM's headline; the text keeps Neriak.COM's line breaks. The expansion is that of the message
before each, and the tags are the ones patch/tagging.py gives the text.

Undoing this removes the three messages.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'
NAME = 'neriak.com'
URL = 'http://www.neriak.com/cgi-bin/cgiwrap/pazuzu/powernews.cgi?General+Everquest+News'

TEXT_2000_05_31_1 = CR.join([
    "SONY PICTURES ENTERTAINMENT ACQUIRES",
    "ONLINE GAMING COMPANY VERANT INTERACTIVE &",
    "APPOINTS KELLY FLOCK AS PRESIDENT & CEO OF",
    "SONY ONLINE ENTERTAINMENT (SOE)",
    "",
    "Verant Becomes Part Of SOE As Sony Pictures Entertainment",
    "Takes Steps To Strengthen Its Interactive Gaming Leadership Position",
    "",
    "CULVER CITY, CA, May 31, 2000-Sony Pictures Entertainment (SPE) announced",
    "today it has acquired the online games company Verant Interactive, Inc. and",
    "named prominent digital gaming executive Kelly Flock as president and CEO of",
    "Sony Online Entertainment (SOE) to bolster SOE's position as the dominant",
    "cyber-destination for interactive game enthusiasts.",
    "",
    "Verant, a San Diego-based development studio that creates and markets",
    "cutting-edge online games, will be merged into SOE as part of SOE's effort",
    "to concentrate on becoming the premier attraction for interactive gaming",
    "enthusiasts from its new San Diego headquarters. With a staff of more than",
    "150 software developers, Verant has been responsible for operating the",
    "popular online games EverQuest®, TanarusT and SovereignT. Verant President",
    "John Smedley will remain with SOE as executive vice president and chief",
    "operating officer.",
    "",
    "Mr. Flock will supervise the development of engaging new interactive games",
    "by SOE and Verant, and will oversee SOE's award-winning Web site, the",
    "Station@sony.com, which features EverQuest, the top-selling online PC game",
    "title, and such popular attractions for non-paying, casual users as Wheel of",
    "Fortune, JEOPARDY! and Trivial Pursuit Online.",
    "",
    "Yair Landau, president of SPE's recently created Sony Pictures Digital",
    "Entertainment (SPDE) unit, which includes SOE, said the acquisition of",
    "privately-held Verant and Mr. Flock's appointment reinforces SPE's",
    "determination to fortify its online businesses and enable SOE to deliver the",
    "most exciting, cutting-edge, network gaming to interactive consumers.",
    "",
    "In Mr. Flock's previous role as president of the interactive game company",
    "989 Studios, he oversaw the rapid growth of EverQuest into an interactive",
    "gaming powerhouse. Under his supervision, EverQuest broke all",
    "subscription-based online gaming sales records, reaching more than 250,000",
    "paid subscribers and 350,000 units sold. During peak periods online, more",
    "than 60,000 people can play EverQuest simultaneously, acting as adventurers",
    "and dragon slayers in cyberspace. Average playing time per player is about",
    "20 hours a week.",
    "",
    "\"As the pre-eminent executive in the interactive gaming community, Kelly",
    "Flock is perfectly suited to build on Sony Online Entertainment's leadership",
    "position and lift it to new levels of excellence,\" said Howard Stringer,",
    "chairman and CEO of Sony Corporation of America (SCA). \"With all of his",
    "wonderful skills, talent and creativity, we're delighted that Kelly will",
    "continue to work his digital magic in the extended Sony family.\"",
    "",
    "\"We're delighted to welcome Verant and Kelly into the fold at a time when",
    "interactive gaming is an increasingly important part of our business",
    "portfolio,\" said Mel Harris, co-president and chief operating officer for",
    "Sony Pictures Entertainment. \"Considering that consumers worldwide spent",
    "nearly $7 billion on computer games last year, we look to Kelly and his team",
    "at SOE to broaden our base and make us a pre-eminent force in this",
    "fast-growing business.\"",
    "",
    "\"The acquisition of Verant is a very natural fit for us, considering the way",
    "our companies have worked together on games like Everquest. And, we've been",
    "very interested in having Kelly join us for some time,\" Mr. Landau said.",
    "\"Kelly is a world-class executive who commands enormous respect in the",
    "interactive gaming universe. As we focus more and more on SOE becoming a",
    "pure gaming company, we're pleased to bring aboard both a high-profile",
    "industry leader like Kelly and to acquire an innovative gaming leader in",
    "Verant to oversee both our 'casual' gaming, led by such tent-pole properties",
    "as Wheel of Fortune and JEOPARDY!, and our pay programming led by the",
    "hot-selling EverQuest.\"",
    "",
    "\"I continue to believe that online gaming is the fastest-growing, most excit",
    "ing area of interactive entertainment,\" Mr. Flock said. \"It is a great",
    "honor to be able to rejoin the pioneers at SOE and the EverQuest development",
    "teams, under John Smedly's direction at Verant, in furthering our goal of",
    "facilitating the next evolution in games. Sony Online Entertainment has the",
    "edge in technology and content, and I am excited by the opportunity to",
    "create and lead the next mass-market category of gaming.\"",
    "",
    "The appointment of Mr. Flock, a longtime Sony executive, as president of SOE",
    "coincides with a shift in emphasis and location for the interactive gaming",
    "concern. The company has sharpened its focus on SOE as a creator and",
    "distributor of all kinds of networked gaming, and has moved its headquarters",
    "from New York to San Diego, where Mr. Flock will be based.",
    "",
    "Mr. Flock was appointed president of Sony Imagesoft in March 1995.",
    "Imagesoft evolved into Sony Computer Entertainment America's (SCEA's) sole",
    "North American development studio before launching as 989 StudiosT, an SCEA",
    "wholly-owned independent PlayStation publisher, in April 1998. In that",
    "position, he was responsible for day-to-day operations of the",
    "cross-platform, multimedia entertainment software company and reported",
    "directly to Ken Kutaragi, the chairman and chief executive officer of Sony",
    "Computer Entertainment America, Inc., who was recently named to the Board of",
    "Directors of Tokyo-based Sony Corporation.",
    "",
    "Before joining Sony, Mr. Flock held various senior executive positions at",
    "LucasArts Entertainment Company and other interactive entertainment",
    "companies, including Electronic Arts and Activision. During his tenure with",
    "LucasArts Entertainment Company, the company emerged as one of the leading",
    "CD-ROM publishers in the industry. He obtained his B.A. in English",
    "literature from San Francisco State University.",
    "",
    "About Sony Pictures Digital Entertainment",
    "",
    "Sony Pictures Digital Entertainment (SPDE), an operating unit of Sony",
    "Pictures",
    "Entertainment (SPE), oversees the activities of SPE's digital production and",
    "online",
    "assets which include Sony Pictures Imageworks, Sony Online Entertainment and",
    "Columbia Tri-Star Interactive. SPDE focuses on three areas: 1) producing",
    "and developing",
    "visual effects and computer-generated imaging (CGI), digital character",
    "animation, and",
    "original content for motion picture, television, online and PlayStation",
    "audiences; 2) tapping",
    "SPE's film and television libraries and its talent relationships to develop",
    "new forms of online",
    "content, games and interactive programming; and 3) leading SPE's efforts to",
    "provide",
    "video-on-demand, interactive television and the distribution of other forms",
    "of digital content",
    "and services over the emerging broadband networks.",
    "",
    "About Sony Pictures Entertainment",
    "",
    "Sony Pictures Entertainment (SPE) is a division of Sony Corporation of",
    "America (SCA), a subsidiary of Tokyo-based Sony Corporation. SPE's global",
    "operations encompass motion picture production and distribution, television",
    "programming and syndication, worldwide channel investments, home video",
    "acquisition and distribution, operation of studio facilities, development of",
    "new entertainment products, services and technologies and distribution of",
    "filmed entertainment in 67 countries. Sony Pictures Entertainment can be",
    "found on the World Wide Web .",
    "",
    "About Verant",
    "",
    "Verant Interactive, Inc. is a development studio that develops cutting-edge",
    "online games. Based in San Diego, California, Verant Interactive has a",
    "staff of more than 150 employees who consist of the creative teams",
    "responsible for the online games EverQuest®, Star Wars OnlineT, TanarusT and",
    "SovereignT.",
    "",
    "For more information, contact:",
    "",
    "Don Levy",
    "Sony Pictures Entertainment",
    "310.244.3553",
    "",
    "Jerry Giaquinta",
    "Sony Pictures Entertainment",
    "310.244.3400",
])

TEXT_2000_06_01_1 = CR.join([
    "*Client Patch*",
    "",
    "Today's download consists of a new version of the EverQuest client.  Testing indicates that it should resolve the problems being encountered by a small number of people, causing them to crash frequently while playing the game.",
    "",
    "-The EverQuest Team",
])

TEXT_2001_03_06_2 = CR.join([
    "*The Fan Faire comes home!*",
    "",
    "The next EverQuest Fan Faire will be held April 6 - April 7, 2001 at the Sheraton San Diego Hotel and Marina. We expect this one to sell out quicker than Baltimore not only because the weather will be warmer, but also because it's a safe bet to say you'll get to meet even more Verant personalities since our offices are local. Don't delay with registration because you may get left out!",
    "",
    "The registration deadline is March 28th.  Go to http://www.station.sony.com/fanfaire for details.",
    "",
    "***Patch Day***",
    "",
    "*General Changes*",
    "",
    "-- Doubled the chance gain skill points in skills that are above 200.",
    "-- Fixed a bug that disallowed casting of the Donal's Breatplate on others once casted upon yourself.",
    "-- The spell scrolls for Grim Aura should now all reflect usability by SKs",
    "-- Fixed a bug that would allow melee players to open a spellbook via /book or alt+b.",
    "-- Merchants will now recognize Iksar as a valid race.",
    "-- New bind locations have been added to three zones in the world - One on Antonica and two others on Kunark.  NPCs at these locations can fill you in on the details.  Good hunting.",
    "-- The casting time for four cleric brestplates sporting the \"Celestial Healing\" effect has been increased to one minute.  We understand that this severely limits the use of that effect and we are currently discussing alternate effects to place on those items in the next patch.  We did, however, need to address the 300pt per tick regen that could be placed and kept on the group tank.  When we've decided on the new affect, it will be applied to those items retroactively.",
    "-- Numeric skill values will be shown on character skill display for skill values over 100.  Values under 100 still show the qualitative identifiers.",
    "-- Players have expressed concern about accidentally inspecting other players.  You can now turn on or off your ability to inspect other players by typing /inspect.",
    "-- Those of you with z-axis mouse wheels on your mice may use them over the chat window.",
    "-- Fixed \"Breath of the Sea\". It was mistakenly set to be unresistable.",
    "-- Same-zone evac-type spells will now cause you to reload the current zone.  This is a necessary step to ensure that you are removed from all hatelists and clean up your pet.",
    "-- \"Voice Graft\" will no longer show the spawn number (Jobaber00) of your pet.",
    "-- You will now receive a message when you are being bandaged.",
    "-- The tracking skill cap for Druids has been raised to 125.  It was the intent for druids to be better at tracking than they were, however before the scroll bar, smaller skill numbers were often considered better.  With the tracking improvements from the last patch, this increase was appropriate.",
    "-- Increased the number of hitpoints healed by Celestial Cleansing.",
    "",
    "*NPC AI Adjustments*",
    "",
    "-- Level 60 players with the taunt skill will now have a chance to taunt creatures that are level 60 to 65.  Previously, players could only taunt creatures below their level.",
    "-- NPCs that are mesmerized or stunned will now only add a very small amount of hate when they see you cast beneficial spells on their enemies.  Prior to this, they would add full hate when they saw you do this.  This is why NPCs would always jump the cleric after breaking Mez.",
    "-- Fixed a bug that would cause NPCs to add too much \"temporary hate\" when a player would sit down in front of them.",
    "-- The maximum amount of \"hate\" that an NPC can add when witnessing a heal to targets above level 50 has been decreased substantially.",
    "-- Hate from heals is also now calculated at a lesser number than the number of hitpoints healed.  Previously, healing one hitpoint would cause one point of hate.  Now, healing 3 hitpoints will cause 2 points of hate.",
    "",
    "*Velious Music*",
    "",
    "Velious subscribers should run the Velious Patch to pick up new mood music for some Velious Zones.  Let us know what you think of the new compositions.",
    "",
    "*EQGems*",
    "",
    "A new \"mini-game\" has been added to the EverQuest client.  EQGems is our first effort aimed towards allowing people to engage in different activities while playing EverQuest.  Based upon the success of EQGems, we may explore opportunities for other mini-games in the future, even some that are multiplayer in and of themselves.  Type /gems to play.",
    "",
    "- The EverQuest Team",
])

# slug: (fields, tags, posted, the message it is a version of)
MESSAGES = {
    '2000-05-31-1': ({
        'title': 'May 31, 2000  Press Release - Sony Pictures Entertainment Acquires Verant Interactive',
        'header': 'Sony Acquires Verant Interactive',
        'patch_date': datetime.datetime(2000, 5, 31, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1, 'patch_year': 2000, 'patch_type': 'press_release', 'expansion': 'kunark',
        'date_basis': 'posted', 'body_plaintext': TEXT_2000_05_31_1, 'body_markdown': TEXT_2000_05_31_1,
        'source_notes': 'Neriak.COM, an EverQuest fan site, has the only copy found; the date is the press '
                        'release\'s own dateline. The "T" after Tanarus, Sovereign, Star Wars Online and 989 Studios '
                        'is as Neriak.COM\'s copy has it.',
    }, [], 'June 1, 2000 at 1:30 PM', None),
    '2000-06-01-1': ({
        'title': 'June 1, 2000  7:00 am',
        'header': 'June 1st, 7:00am',
        'patch_date': datetime.datetime(2000, 6, 1, 7, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1, 'patch_year': 2000, 'patch_type': 'patch', 'expansion': 'kunark',
        'date_basis': 'unknown', 'body_plaintext': TEXT_2000_06_01_1, 'body_markdown': TEXT_2000_06_01_1,
        'source_notes': 'Neriak.COM, an EverQuest fan site, has the only copy found.',
    }, ['bugfix'], 'June 1, 2000 at 3:00 PM', None),
    '2001-03-06-2': ({
        'title': 'March 6, 2001',
        'header': 'March 6th, 3:00am',
        'patch_date': datetime.datetime(2001, 3, 6, 3, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2, 'patch_year': 2001, 'patch_type': 'patch', 'expansion': 'velious',
        'date_basis': 'unknown', 'body_plaintext': TEXT_2001_03_06_2, 'body_markdown': TEXT_2001_03_06_2,
        'source_notes': 'Neriak.COM, an EverQuest fan site, has the only copy found of this fuller text. It is the '
                        'March 6, 2001 3:00 am message with an announcement of the April 2001 Fan Faire before the '
                        'patch notes, which are word for word the same.',
    }, ['bugfix', 'class_changes', 'spells', 'zones'], 'March 6, 2001 at 11:47 AM', '2001-03-06-1'),
}


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchTag = apps.get_model('patch', 'PatchTag')
    for slug, (fields, tags, posted, variant_of) in MESSAGES.items():
        existing = PatchMessage.objects.filter(slug=slug).first()
        if existing is not None:
            if fingerprint(existing.body_plaintext) == fingerprint(fields['body_plaintext']):
                continue
            raise RuntimeError(f"{slug} is already used by another message")
        if PatchSlugRedirect.objects.filter(old_slug=slug).exists():
            raise RuntimeError(f"{slug} was used before and redirects elsewhere")
        if PatchMessage.objects.filter(title=fields['title']).exists():
            raise RuntimeError(f"the title {fields['title']!r} is taken")
        day = fields['patch_date'].replace(hour=0, minute=0)
        if PatchMessage.objects.filter(patch_date__gte=day, patch_date__lt=day + datetime.timedelta(days=1),
                                       patch_number_this_date=fields['patch_number_this_date']).exists():
            raise RuntimeError(f"another message has {slug}'s date and number")
        message = PatchMessage.objects.create(slug=slug, **fields)
        if variant_of:
            message.variant_of = PatchMessage.objects.get(slug=variant_of)
            message.save(update_fields=['variant_of'])
        message.tags.set(PatchTag.objects.filter(slug__in=tags))
        PatchSource.objects.create(patch_message=message, position=0, name=NAME, url=URL, posted=posted)


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (fields, tags, posted, variant_of) in MESSAGES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is not None and fingerprint(message.body_plaintext) == fingerprint(fields['body_plaintext']):
            message.delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0070_credit_neriak_on_11_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
