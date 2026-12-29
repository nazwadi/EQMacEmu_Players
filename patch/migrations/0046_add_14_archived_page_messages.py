"""
Add 14 messages from pages saved from the Internet Archive:

- seven from "EQ News" on a player's tampabay.rr.com page (July 27 to August 10, 1999), five of them found nowhere
  else;
- five from eqic.net's patch archive (August 1999 to February 2000);
- the March 28, 2001 message from the official message boards, and the June 29, 2001 emergency patch from
  eq.castersrealm.com.

Their nine entries in the known missing list are removed. The tampabay page also dates two messages already here:
the July 27, 1999 message was put up on July 26 at 8:30pm, and the July 31, 1999 message's Tallon Zek part is headed
July 30, 7:00pm. Undoing this reverses all of it.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'

TEXT_1999_08_10_1 = CR.join([
    '*Box of Abu-Kar Update*',
    '',
    "We will NOT be removing the Box of Abu-Kar from player's inventories as previously mentioned. A decision was made to allow the item to remain.",
    '',
    '- The EverQuest Team',
])
TEXT_1999_08_09_1 = CR.join([
    'The servers will be coming down tomorrow at 7 AM, Pacific, for an update. A',
    'list of the updates will be posted on the in-game news tomorrow morning. The',
    'approximate downtime is 2 hours.',
    '',
    '*Fear Plane Update*',
    '',
    'Due to an influx of shallow souls into the Plane of Fear, Cazic Thule has banished all mortals below level 46, from this point forward, from entering. In addition, Cazic has further refined the combat abilities of his minions within the Plane. These changes will begin to take effect after the update is complete.',
    '',
    '*Guild News*',
    '',
    'We are aware of the guild problems (unknown guild tags over characters) which are occurring on a few of the servers. Our programming team is in the process of fixing this problem, and it should be moving over to the live servers early next week, pending thorough testing.',
    '',
    'To accommodate the increase in new guild requests, beginning tonight, guilding will be occurring every night at 6pm, Pacific.',
    '',
    '*Update News*',
    '',
    'The update that will be performed on the servers tomorrow morning will include a few additional enhancements, of which are listed below.',
    '',
    '- A zone crash problem.',
    '- An enhancement to the Fear Plane which includes, a base limit of level 46 for entry into the Fear Plane, and NPC encounter adjustments.',
    '- Paralyzing Earth now Wizard and Necromancer useable',
    '- The Mana cost on some Magician damage shields has been slightly reduced',
    '- Alter Plane: Hate and Alter Plane: Sky have been changed into higher level spells.',
    '- Succor: Ro (Druid) is now a level 39 spell (previously a typo as a level 49 spell)',
    '- Curse of the Simple Mind (Enchanter) now lowers both Int AND Wis.',
    '- Shadow Vortex (Necro) should be more effective.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_08_04_1 = CR.join([
    'As many of you know, we experienced some zone crash problems unique only to Tallon and Vallon Zek. We have been in the process of updating the PvP-teams servers, and will continue to do so, as we narrow down the cause of these zone crashes.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_08_02_1 = CR.join([
    'We will be bringing down the servers early today to resolve the bug which was',
    "recently introduced with Saturday morning's patch. This results in newbies not",
    'returning with all of their starting items after death. An exact time will be',
    'given shortly.',
    '',
    '*Test Server Players*',
    '',
    'The Test Server will be coming down this morning for hardware maintenance, and will remain off-line until the evening of August the 3rd (tomorrow).',
    '',
    '- The EverQuest Team',
    '',
    '*****************',
    'Job Opportunities',
    '',
    'Verant is looking for people in Southern California with customer service experience to become GMs for everquest. We are located in the San Diego area. If interested, email your resume to gmapp@verant.com.',
    '',
    '*****************',
    '',
    'The Guide program is now accepting applications at',
    'http://guideapp.989studios.com. We are looking for dedicated, patient,',
    'funny, ethical people with excellent written communications skills. Being',
    'a Guide raises your participation in the game to a whole new level as you',
    'enhance Norrath, providing support and entertainment for its citizens.',
    'If you have at least 10 hours per week to contribute, come join one of the',
    'most energetic and creative teams in EverQuest.',
])
TEXT_1999_08_02_2 = CR.join([
    'We recently brought up the new Tallon and Vallon Zek servers. There is no guarantee if the new servers exceed capacity that we will keep them on-line. We are going to gauge the player load tonight, and if need be, bring up a third server, possibly as early as tomorrow afternoon.',
    '',
    "As we mentioned in last week's patch message, the Vallon and Tallon Zek (PvP-teams) servers are in a *beta* stage of game development. By this, we mean, due to game-related properties, unique only to the PvP-Teams servers, we reserve the right to make any changes to game play, sweeping if need be.",
    '',
    'The teams are as follows:',
    '',
    'Team 1 Team 2 Team 3 Team 4',
    'High Elf Dwarf Human Ogre',
    'Wood Elf Gnome Barbarian Troll',
    'Half-Elf Halfling Erudite Dark Elf',
    '',
    "This means that any member of one team may be PK'd by a member of any of the other 3 teams, but not my a member of their own team. Looting on the PvP-Teams is exactly the same as looting on the regular PvP (Rallos Zek) server.",
    '',
    'We have increased the level limits for PvP to +/-8 levels as opposed to the +/-4 that exists in Rallos Zek (normal PvP server).',
    '',
    '- The EverQuest Team',
    '',
    "*Producer's Letter*",
    '',
    "All right, let's talk about Gen Con! Verant will be showing off both the Ruins of Kunark (the",
    'EverQuest expansion) and our massively multiplayer real-time strategy game Sovereign. We highly',
    'encourage anyone who can make it to come by and check this new stuff out. Here are the details:',
    '',
    'GEN CON is at the Midwest Express Center in Milwaukee August 5th - 8th.',
    '',
    'Verant is working together with Sony Online Entertainment and we will be at booth #847.',
    'The following products will be shown, EverQuest, EverQuest: The Ruins of Kunark, Sovereign, The',
    'Station web site, Chron-X, and Fantasy War.',
    '',
    "I also encourage you to stop by Keith Parkinson's booth (#422) and check out what he's working on.",
    'Keith was the artist for the EverQuest box cover and posters. He is also Artist Guest of Honor this year',
    'at Gen Con.',
    '',
    "Lastly, you are all invited to attend the EverQuest Player's Party: Please join us Thursday from 7-11pm",
    "at Buck Bradley's Saloon located at 1019 N. Old World Third St. (3 blocks from the Midwest Express",
    'Center). Verant, SOE, and 989 Studios will host food and beverage to the public to celebrate',
    'EverQuest.',
    '',
    'Hope to see you there,',
    '',
    'Brad McQuaid',
    'Producer, EverQuest',
    'Vice President, Verant Interactive',
])
TEXT_1999_07_29_1 = CR.join([
    'The Plane of Fear zone will be coming down across all servers tomorrow morning at 10:00am Pacific and will be brought back up immediately. Some modifications have been made to the NPCs in the zone.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_07_27_2 = CR.join([
    'The EverQuest servers will be coming down tomorrow morning at 1 am Pacific (approximately 4 hours from now) for an update. The estimated downtime is 30 minutes.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_08_26_1 = CR.join([
    'The Test Server has now been converted to a PvP-teams server for testing purposes. In addition, the following changes have been made.',
    '',
    '- PvP spell damage is 60 percent that of player vs NPC damage.',
    '- If a player is rooted by another player, then hit by a spell from another player, the root effect is removed.',
    '- Experience is no longer lost when dying to a DoT spell only on the Pvp and PvP-teams server.',
    "- It is no longer possible to loot from a player's weapon or ammo slots.",
    '- When a warrior is dual wielding whips, both hands will lash out when attacking.',
    '- If a character unsuccessfully cast Minor Illusion, the Minor Illusion Icon would appear and the character would be unable to move. This will no longer occur.',
    '',
    'We have also added approximately 70 new text emotes. For information regarding the new emotes, please refer to the EverQuest_Manual in your EverQuest directory.',
    '- The EverQuest Team',
    '',
    'Also:',
    'We will be converting the Test server over to the PvP-teams rules beginning at 10 am PDT, tomorrow morning. It is estimated that Test will remain a PvP-teams server for the next 1-2 weeks.',
    '',
    'Listed below are some enhancements made to the Test server recently.',
    '',
    '- Rangers may now perform critical hits with bows - this will begin at level 12.',
    '- The Dodge and Parry skill caps for Rangers have been raised significantly.',
    '- Rogues may now perform critical hits with throwing weapons. - this will also begin at level 12.',
    '- The ability to apply poison at lower levels was increased significantly for Rogues.',
    '',
    '- The EverQuest Team',
    '',
    'Also:',
    "As many of you know, a change to reduce kiting made on the Test server. If a creature is pursuing the user or it's target and it is not fleeing, it will not take damage from a DoT spell. If the creature is rooted, meleeing etc, it will take damage from a DoT.",
    '',
    'Example: A Shaman casts spirit of the wolf on himself, then affliction on a creature. The Shaman is careful to run ahead of the creature to keep it in pursuit of him but just out of melee range. While the creature pursues the shaman and is not in melee range, the creature takes no damage from affliction.',
    '',
    'Example: A Shaman casts Affliction on a creature. The creature engages either the shaman or his warrior buddy in combat. The monster will take full affliction DOT damage. If a creature stops to cast a spell or use an ability or engage in melee, or is rooted or fleeing, that creature takes full damage from all DOT spells. If a creature is chasing its target and its target is out of melee range, the creature takes no DOT damage.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_09_14_1 = CR.join([
    'Trade Skills:',
    '- Tailoring: More items have been added to the trade skill. The instructions on how to make the new items were also added. The difficulty of some tailor-made items was lowered making them easier to produce. New patterns now exist t round out the tailor-made items.',
    '- Brewing: New liquor can now be made. The instructions are hinted at in the game.',
    '- Pottery: The Mortar and Pestle is now droppable and Vials are now stackable',
    '- Bowyer: More slots have been added to the Fletching Kit. Dual-cam bows have been added.',
    '- Fletching: The range of normal store-bought arrows has been reduced. Players may now make a cheaper more effective arrow with the fletching skill. Nock vendors now sell all arrow components.',
    '',
    'Items:',
    '- Lustrous Russet Armor, the Hero Bracer, Order of Thunder and the Box of Abu-Kar have been returned to their previous statistics.',
    '',
    'Also:',
    'We apologize for the unexpected server downtime. We try to avoid unscheduled downtime, but it is at times unavoidable.',
    '',
    'There has been no change to spell damage other than those detailed in the DoT and PvP sections of the patch notes below. However, if you are testing spell damage by casting on yourself the numbers returned will be reduced by the changes made to PvP combat. The damage done to an NPC remains unchanged.',
])
TEXT_1999_10_20_1 = CR.join([
    'The Following enhancements have been made with the update:',
    '',
    '*General Enhancements*',
    '- If a user is killed due to self-inflicted spell or melee damage, experience will be lost.',
    '- When using a levitation spell, players are now vulnerable to attack from both waterbound and landbound creatures',
    '.- A number of enhancements have been made to balance the class specificarmor quests implemented last week.',
    '- A bug was resolved which resulted in a quest reward not being given approximately 1 percent of the time.',
    '- This has been fixed.',
    '',
    '*Spell Enhancements*',
    'Spirit Cap has been made slightly more mana-efficent.',
    '',
    '*Announcements*',
    'Transfer of Accounts and in-game Properties (Ebay, etc.)',
    "This is a reminder that, as per the EverQuest License Agreement, ownership transfer of accounts, characters, items (except for in-game trading/selling/buying), and any other game related properties are expressly forbidden. Doing so is in violation of the License, done at your own risk, and we (989 Studios/Sony Online Entertainment/Verant) are not responsible for any issues resulting from such a transaction, including but not limited to fraud, sales of banned or suspended characters, purchased character's bad reputations, etc.",
    '',
    'High Risk Areas and Corpse Retrievals',
    'This is a reminder that the following zones/encounter types are high risk and may result in irretrievable corpses: The Plane of Fear, Dragon Encounters (Vox/Nagafen), and the forthcoming zones, the Plane of Hate and the Plane of Sky. Should members of your party fall in battle it may be extremely difficult, if not impossible, to recover their corpses (for example, they might be at the feet of a big red dragon). GMs and Guides can only help with Corpse Retrievals if there is a bug involved, and while this is true for all areas in the game, because of the extreme danger of the Planes and Dragon Encounters, we felt it important to remind our players of these issues.',
    '',
    'NPC Spawning Issues',
    "This is a reminder that some NPCs are part of what we call 'encounter tables', in which only one encounter (NPC(s)) are present at any given time. Thus, while searching for rare and hidden NPCs throughout the world, it may be necessarily to slay common NPCs in the area you are searching in order to get the rare NPC to appear.",
    '',
    '- The EverQuest Team',
])
TEXT_1999_11_15_1 = CR.join([
    'Due to the Sprint router problem, which is resulting in players being unable to connect to the EverQuest servers, we have decided to perform the update which was originally scheduled for tomorrow morning, to now.',
    '',
    '*PvP and PvP-Teams*',
    'Any spell that results in a "Fear" or "Charm" effect may no longer be cast on other players. Please note that this change will only be active on Rallos Zek (PvP), Tallon Zek, and Vallon Zek (PvP-Teams).',
    '',
    '- The EverQuest Team',
])
TEXT_2000_02_17_2 = CR.join([
    'There\'s one minor issue with Paineel that we neglected to mention in the patch message. At the entrance to the city, there is an elevator that must be activated with a key. The "keyhole" in this instance is a rock that is on the ground near the lift. A minor bug exists that does not allow people to click on the rock to activate the elevator. In order to activate the elevator, players will need to hold the key on their pointer, hover it over the rock, and press the "U" key. This will be fixed in a future patch.',
    '',
    'In addition, the patch message made reference to a teleporter being placed within the Plane of Hate. The information provided concerning this teleporter was incorrect. The information should read as follows:',
    '',
    '- A bug exists within the Plane of Hate that sometimes causes people to be transported to an inactive portion of the zone, from which there is no exit. A teleporter has been placed within this area to transport people who are trapped back to the entrance of Hate.',
    '',
    '- The EverQuest Team',
])
TEXT_2001_03_28_1 = CR.join([
    'IMPORTANT NEW MESSAGE',
    '',
    '***Combine Button Containers***',
    '',
    'First of all thank you to everyone who posted the problem with the Velious Tailoring recipes and other recipes that appeared to be broken after the patch.',
    '',
    'With the most recent patch, we fixed a bug that is causing some confusion with these recipes.',
    '',
    "There was a bug that allowed certain recipes to work in any container of its type, where they were intended to work only in special containers of that type. For example, there are recipes that were intended to only work in the Coldain Tanner's Kit that could be completed in any Sewing Kit. That bug was repaired along with some other minor bugs associated with combine button containers in this last patch.",
    '',
    "Please make sure that you are using the proper container as instructed by in game instructions or npc's when combining trade skill components or quest components in any combine button container.",
    '',
    'The Velious Tailoring Recipes are currently functioning in the Coldain Tanners Kit. We apologize for the inconvenience.',
    '',
    '- The EverQuest Team',
])
TEXT_2001_06_29_1 = CR.join([
    'In the Emergency pach of June 29 we performed the following fixes:',
    '',
    '- We fixed the bug with feign death spells that was causing it to fail and sending a "Your spell has been interrupted" message.',
    '- We fixed the way that NPCs were treating pets. They were accrediting more hate to pets than they should have.',
    "- We also fixed a bug with factions that was making it impossible to raise some factions. There may still be factions that you can't raise because there are no methods for raising them, not because of a bug. If you get a faction message you will also get a faction gain (or hit).",
    '- We also added a message that will let you know when you can no longer gain or lose faction with a certain group. It will say:',
    'Your faction standing with <faction name> could not possibly get any worse.',
    'or',
    'Your faction standing with <faction name> could not possibly get any better.',
    '',
    'That was the essence of the patch last night. Sorry about the problems.',
    '',
    'Alan',
])

MESSAGES = {
    '1999-08-10-1': ({
        'title': 'August 10, 1999  5:00 pm',
        'header': 'August 10th, 5:00pm',
        'patch_date': datetime.datetime(1999, 8, 10, 17, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_08_10_1,
        'body_markdown': TEXT_1999_08_10_1,
        'source_notes': 'From "EQ News" on Tristram Lyonesse, a player\'s page on tampabay.rr.com that copied EverQuest\'s news messages, as the Internet Archive saved it on April 22, 2001. There it is headed "August 10th, 5:00pm". Dolalin\'s eq-archives names this page as where it found the English text. The Project 1999 wiki and Dolalin\'s eq-archives have it too.',
    }, ['items'], [
        ('tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-08-09-1': ({
        'title': 'August 9, 1999  6:30 pm',
        'header': 'August 9th, 6:30pm',
        'patch_date': datetime.datetime(1999, 8, 9, 18, 30, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_08_09_1,
        'body_markdown': TEXT_1999_08_09_1,
        'source_notes': 'From "EQ News" on Tristram Lyonesse, a player\'s page on tampabay.rr.com that copied EverQuest\'s news messages, as the Internet Archive saved it on April 22, 2001. There it is headed "August 9th, 6:30pm". Dolalin\'s eq-archives names this page as where it found the English text. The Project 1999 wiki and Dolalin\'s eq-archives have it too.',
    }, ['server', 'zones', 'spells'], [
        ('tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-08-04-1': ({
        'title': 'August 4, 1999  11:00 am',
        'header': 'August 4th, 11:00am',
        'patch_date': datetime.datetime(1999, 8, 4, 11, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_08_04_1,
        'body_markdown': TEXT_1999_08_04_1,
        'source_notes': 'From "EQ News" on Tristram Lyonesse, a player\'s page on tampabay.rr.com that copied EverQuest\'s news messages, as the Internet Archive saved it on April 22, 2001. There it is headed "August 4th, 11:00am".',
    }, ['server', 'pvp'], [
        ('tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '', '', ''),
    ]),
    '1999-08-02-1': ({
        'title': 'August 2, 1999  8:45 am',
        'header': 'August 2nd, 8:45am',
        'patch_date': datetime.datetime(1999, 8, 2, 8, 45, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_08_02_1,
        'body_markdown': TEXT_1999_08_02_1,
        'source_notes': 'From "EQ News" on Tristram Lyonesse, a player\'s page on tampabay.rr.com that copied EverQuest\'s news messages, as the Internet Archive saved it on April 22, 2001. There it is headed "August 2nd, 8:45am".',
    }, ['server', 'bugfix'], [
        ('tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '', '', ''),
    ]),
    '1999-08-02-2': ({
        'title': 'August 2, 1999  5:55 pm',
        'header': 'August 2nd, 5:55pm',
        'patch_date': datetime.datetime(1999, 8, 2, 17, 55, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_08_02_2,
        'body_markdown': TEXT_1999_08_02_2,
        'source_notes': 'From "EQ News" on Tristram Lyonesse, a player\'s page on tampabay.rr.com that copied EverQuest\'s news messages, as the Internet Archive saved it on April 22, 2001. There it is headed "August 2nd, 5:55pm".',
    }, ['server', 'pvp'], [
        ('tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '', '', ''),
    ]),
    '1999-07-29-1': ({
        'title': 'July 29, 1999  7:00 pm',
        'header': 'July 29th, 7:00pm',
        'patch_date': datetime.datetime(1999, 7, 29, 19, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_07_29_1,
        'body_markdown': TEXT_1999_07_29_1,
        'source_notes': 'From "EQ News" on Tristram Lyonesse, a player\'s page on tampabay.rr.com that copied EverQuest\'s news messages, as the Internet Archive saved it on April 22, 2001. There it is headed "July 29th, 7:00pm".',
    }, ['zones'], [
        ('tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '', '', ''),
    ]),
    '1999-07-27-2': ({
        'title': 'July 27, 1999  9:00 pm',
        'header': 'July 27th, 9:00pm',
        'patch_date': datetime.datetime(1999, 7, 27, 21, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_07_27_2,
        'body_markdown': TEXT_1999_07_27_2,
        'source_notes': 'From "EQ News" on Tristram Lyonesse, a player\'s page on tampabay.rr.com that copied EverQuest\'s news messages, as the Internet Archive saved it on April 22, 2001. There it is headed "July 27th, 9:00pm".',
    }, ['server'], [
        ('tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '', '', ''),
    ]),
    '1999-08-26-1': ({
        'title': 'August 26, 1999',
        'header': '08-26-99',
        'patch_date': datetime.datetime(1999, 8, 26, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_08_26_1,
        'body_markdown': TEXT_1999_08_26_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 08-26-99. eqic.net lists the messages after each "Also:" under the same date, and they are kept together here. The Project 1999 wiki and Dolalin\'s eq-archives have it too.',
    }, ['pvp', 'class_changes', 'spells'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-09-14-1': ({
        'title': 'September 14, 1999',
        'header': '09-14-99',
        'patch_date': datetime.datetime(1999, 9, 14, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_09_14_1,
        'body_markdown': TEXT_1999_09_14_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 09-14-99. eqic.net lists the messages after each "Also:" under the same date, and they are kept together here. The Project 1999 wiki and Dolalin\'s eq-archives have it too.',
    }, ['tradeskills', 'items'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-10-20-1': ({
        'title': 'October 20, 1999',
        'header': '10-20-99',
        'patch_date': datetime.datetime(1999, 10, 20, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_10_20_1,
        'body_markdown': TEXT_1999_10_20_1,
        'source_notes': "From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 10-20-99. The Project 1999 wiki and Dolalin's eq-archives have it too.",
    }, ['bugfix', 'spells'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-11-15-1': ({
        'title': 'November 15, 1999',
        'header': '11-15-99',
        'patch_date': datetime.datetime(1999, 11, 15, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_11_15_1,
        'body_markdown': TEXT_1999_11_15_1,
        'source_notes': "From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 11-15-99. The Project 1999 wiki and Dolalin's eq-archives have it too.",
    }, ['pvp', 'spells', 'server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-02-17-2': ({
        'title': 'February 17, 2000',
        'header': '2-17-2000',
        'patch_date': datetime.datetime(2000, 2, 17, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_02_17_2,
        'body_markdown': TEXT_2000_02_17_2,
        'source_notes': "From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 2-17-2000. The Project 1999 wiki and Dolalin's eq-archives have it too.",
    }, ['zones', 'bugfix'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-03-28-1': ({
        'title': 'March 28, 2001  1:30 pm',
        'header': 'March 28th, 1:30 pm',
        'patch_date': datetime.datetime(2001, 3, 28, 13, 30, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2001,
        'patch_type': 'news',
        'expansion': 'velious',
        'date_basis': 'posted',
        'body_plaintext': TEXT_2001_03_28_1,
        'body_markdown': TEXT_2001_03_28_1,
        'source_notes': 'Posted on the official EverQuest message boards (Developer\'s Corner) on 03-28-2001 at 01:22 PM Pacific, in a post that repeats the patch messages of March 27 and 28, 2001; this one is headed "March 28th, 1:30 pm". The Project 1999 wiki and Dolalin\'s eq-archives have it too.',
    }, ['tradeskills', 'bugfix'], [
        ('Sony EverQuest message boards', 'https://web.archive.org/web/20011228012911/http://boards.station.sony.com/ubb/everquest/Forum1/HTML/000002.html', '', '03-28-2001 01:22 PM (Pacific)', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-06-29-1': ({
        'title': 'June 29, 2001',
        'header': 'FACTION FIXES AND MORE, JUNE 29, 2001',
        'patch_date': datetime.datetime(2001, 6, 29, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2001,
        'patch_type': 'patch',
        'expansion': 'velious',
        'date_basis': 'live',
        'body_plaintext': TEXT_2001_06_29_1,
        'body_markdown': TEXT_2001_06_29_1,
        'source_notes': 'From eq.castersrealm.com, headed "FACTION FIXES AND MORE, JUNE 29, 2001". It describes the emergency patch of June 29 ("the patch last night"), so the site dates it June 29, the day the patch went live. The page\'s HTML has "<faction name>" in two lines, which browsers don\'t show; it is kept here. The Project 1999 wiki and Dolalin\'s eq-archives have it too, with the typo "pach" corrected.',
    }, ['bugfix', 'spells'], [
        ('eq.castersrealm.com', 'http://web.archive.org/web/20010725175604/http://eq.castersrealm.com/viewarticle.asp?Article=3626', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
}

# The known missing entries these messages replace, as they were
MISSING = [
    {'date': datetime.date(1999, 8, 9), 'description': 'Update announced for 7 AM the next day (August 9th, 6:30pm)',
     'source_name': 'tampabay.rr.com', 'source_url': 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm',
     'translated_from': '', 'note': 'A Japanese copy is on jcss.net.'},
    {'date': datetime.date(1999, 8, 10), 'description': 'Box of Abu-Kar update (August 10th, 5:00pm)',
     'source_name': 'tampabay.rr.com', 'source_url': 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm',
     'translated_from': '', 'note': 'A Japanese translation is also in eq-archives.'},
    {'date': datetime.date(1999, 8, 26), 'description': 'Test server converted to a PvP-teams server',
     'source_name': 'eqic.net', 'source_url': 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
     'translated_from': '', 'note': ''},
    {'date': datetime.date(1999, 9, 14), 'description': 'Patch: trade skills and more',
     'source_name': 'eqic.net', 'source_url': 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
     'translated_from': '', 'note': ''},
    {'date': datetime.date(1999, 10, 20), 'description': 'Patch (10/20, 8:00 am)',
     'source_name': 'eqic.net', 'source_url': 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
     'translated_from': '', 'note': ''},
    {'date': datetime.date(1999, 11, 15), 'description': 'Announcement about a router problem stopping players connecting',
     'source_name': 'eqic.net', 'source_url': 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
     'translated_from': '', 'note': ''},
    {'date': datetime.date(2000, 2, 17), 'description': 'Addendum about the entrance to Paineel',
     'source_name': 'eqic.net', 'source_url': 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm',
     'translated_from': '', 'note': ''},
    {'date': datetime.date(2001, 3, 28), 'description': 'Combine button containers (March 28th, 1:30pm)',
     'source_name': 'Sony EverQuest message boards', 'source_url': 'https://web.archive.org/web/20011228012911/http://boards.station.sony.com/ubb/everquest/Forum1/HTML/000002.html',
     'translated_from': '', 'note': ''},
    {'date': datetime.date(2001, 6, 29), 'description': 'Emergency patch',
     'source_name': 'eq.castersrealm.com', 'source_url': 'http://web.archive.org/web/20010725175604/http://eq.castersrealm.com/viewarticle.asp?Article=3626',
     'translated_from': '', 'note': ''},
]

TAMPA = 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm'
# 1999-07-27-1: when the page says the message was put up
JULY_27_POSTED = 'July 26th, 8:30pm'
# 1999-07-31-1: the page as a copy, after the credited eqtrade.com post, and its date for the Tallon Zek part
JULY_31_NOTE = ('Has both parts as separate messages: the Tallon Zek update headed "July 30th, 7:00pm" and the '
                'Customer Service notice headed "July 31st, 1:00pm".')
JULY_31_CLAIM = (datetime.date(1999, 7, 30), 'tampabay.rr.com',
                 'The Tallon Zek update is headed "July 30th, 7:00pm"; the Customer Service notice, July 31.')


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _create(apps, slug, fields, tags, sources):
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
    if PatchMessage.objects.filter(patch_date__date=fields['patch_date'].date(),
                                   patch_number_this_date=fields['patch_number_this_date']).exists():
        raise RuntimeError(f"another message has {slug}'s date and number")
    message = PatchMessage.objects.create(slug=slug, **fields)
    message.tags.set(PatchTag.objects.filter(slug__in=tags))
    PatchSource.objects.bulk_create(
        PatchSource(patch_message=message, position=i, name=name, url=url, translated_from=language,
                    posted=posted, note=note)
        for i, (name, url, language, posted, note) in enumerate(sources))
    return message


def _remove_messages(apps):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (fields, tags, sources) in MESSAGES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is not None and fingerprint(message.body_plaintext) == fingerprint(fields['body_plaintext']):
            message.delete()


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for slug, (fields, tags, sources) in MESSAGES.items():
        _create(apps, slug, fields, tags, sources)
    for entry in MISSING:
        KnownMissingMessage.objects.filter(date=entry['date'], description=entry['description']).delete()
    PatchSource.objects.filter(patch_message__slug='1999-07-27-1', url=TAMPA, posted='').update(posted=JULY_27_POSTED)
    message = PatchMessage.objects.filter(slug='1999-07-31-1').first()
    if message is not None and not message.sources.filter(url=TAMPA).exists():
        for source in message.sources.filter(position__gte=1).order_by('-position'):
            source.position += 1
            source.save(update_fields=['position'])
        PatchSource.objects.create(patch_message=message, position=1, name='tampabay.rr.com', url=TAMPA,
                                   note=JULY_31_NOTE)
        date, name, note = JULY_31_CLAIM
        PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=date, source_name=name,
                                             defaults={'source_url': TAMPA, 'note': note})


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    message = PatchMessage.objects.filter(slug='1999-07-31-1').first()
    if message is not None:
        date, name, note = JULY_31_CLAIM
        PatchDateClaim.objects.filter(patch_message=message, claimed_date=date, source_name=name,
                                      source_url=TAMPA).delete()
        removed = message.sources.filter(url=TAMPA, note=JULY_31_NOTE).first()
        if removed is not None:
            position = removed.position
            removed.delete()
            for source in message.sources.filter(position__gt=position).order_by('position'):
                source.position -= 1
                source.save(update_fields=['position'])
    PatchSource.objects.filter(patch_message__slug='1999-07-27-1', url=TAMPA,
                               posted=JULY_27_POSTED).update(posted='')
    for entry in MISSING:
        KnownMissingMessage.objects.get_or_create(date=entry['date'], description=entry['description'],
                                                  defaults=entry)
    _remove_messages(apps)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0045_add_8_known_missing_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
