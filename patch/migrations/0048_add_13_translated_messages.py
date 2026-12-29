"""
Add the 13 messages in the known missing list whose only known copy is in Japanese or Chinese: nine from the
Phase 4 beta (February 18 to March 11, 1999) and four from May to July 1999. The English text is the machine
translation that Dolalin's eq-archives (and, for most, the Project 1999 wiki) gives; each message credits the
original-language page, which marks it "Translated from" on the site, and its notes say the English isn't the
original wording and that its kind and region aren't known. Their entries in the known missing list are removed.
Undoing this puts the entries back and removes the messages.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'

TEXT_1999_02_18_1 = CR.join([
    'The deadline for application for character revival (from Phase 3) is 6pm on 2/2/99 (Sunday). A resurrection beyond this cannot be done. There are no exceptions.',
    '',
    '* Fixed a big bug to prevent the character selection and EQ title screen from getting stuck.',
])
TEXT_1999_02_19_1 = CR.join([
    'Important items for success as a merchant:',
    '',
    "* All the materials needed to make an item are available from the merchant is not. They don't want players to sell cheaper than themselves.",
    "* Merchants usually don't put retail prices on products they want to sell. They also want to make money.",
    '* Merchants usually charge items that are only available from a PC at a higher price than material costs.',
    '* Merchants usually charge high for trade items. This will make PC merchants make more money by selling to players.',
    '* Trade items are usually better in quality than those sold by merchants at the same price.',
])
TEXT_1999_02_22_1 = CR.join([
    'Patch server messages:',
    '',
    'The following players were expelled from the Phase4EQ beta test. On the Rallos Zek server, they are fraudsters and PvP + players who did not follow repeated warnings.',
    '',
    'Chat handle / character name:',
    '',
    '* Tweed / Tweed',
    '* Bendoggius / Smizzurf',
    '* Lucenthawk / Lucenthawk',
    '* DustyAirs / Amoush',
    '* lou76 / Llan',
    '',
    'The following players were expelled for chatting on religions and ethnicities on chat servers and ignoring repeated warnings:',
    '',
    '* Moonrings',
])
TEXT_1999_02_24_1 = CR.join([
    'Substantial bug fixes',
    '',
    '1) This fix fixes a lockup bug. If you have trouble getting into the game, try again.',
    '',
    '2) Fixed some long-lasting magic. Magics such as "Sprit of Wolf" now continue beyond the zone.',
    '',
    '3) Fixed the transparency bug. After the magic of Invisibility has expired, I can see the figure properly.',
    '',
    '4) Fixed some music code bugs. This makes it more stable than before.',
    '',
    '13) Fixed client-side bugs such as lock-up (hardening) and crashes.',
    '',
    '14) Ship--The ship is very stable. Enjoy the voyage!',
    '',
    '15) Targeting--The targeting method is greatly improved. Please tell me what to do.',
    '',
    '16) The first Guild Tunic will not be lost even if it dies.',
    '',
    '17) The chat server is now optional.',
    '',
    '18) Banshee temporarily disables Glide. Found a deadly problem lurking and working with 3Dfx to fix it.',
])
TEXT_1999_02_27_1 = CR.join([
    'This patch is promulgated to all servers including the Test server.',
    '',
    "* You can listen to music again on SB Live. If you can't hear it for some reason, set the sound font in the control panel of SB Live. Increase cash to 3 mega. For now, you can hear music on all cards that support sound fonts.",
    '* Frame rate--Fixed the problem. Therefore, the frame rate has returned to normal. If something goes wrong with the frame rate, set Sound Realism all the way to the left. This disables 3D sound. 3D sound is for SB Live and A3D compatible cards, or for fast CPUs because it puts a burden on the CPU. There are also options to turn the sky off or single layer. This is under Display Settings in the game. There are many other things that can be done to improve performance.',
    '* Server side patches fix non-functional quests and strange NPC issues. Some previous problems (especially quests) have been fixed and now function correctly.',
    '* Zone crash fix--zone server crash fix.',
    '* Ships--Find and fix some ship issues.',
    '* High packet loss--especially a problem involving the magician--in some cases, the connection was lost while the magic was active. This has been fixed.',
])
TEXT_1999_03_06_1 = CR.join([
    'Several Test server bugs have been fixed in this update:',
    '',
    '* The bow draws a line on the interface and sometimes crashes.',
    '* The line goes down when using the "/ corpse" command.',
    "* Mesmerize's effect on Bard and Enchanter has been fixed and works as planned.",
    '* Unauthorized processing occurs when you press the “Play EverQuest” button from the character or server selection screen.',
    '* If the HomePoint is down when the character dies, the user will crash. This time, it will return to the character selection screen instead of a crash until HomePoint comes back online.',
    "* The equipped missile cannot be seen in the character's appearance until you hold it.",
    "* When ordering pets, text could spam users' chat bars.",
    '* If you dive into the water with a Torch, remove it and hold it again, the torch will not disappear even in the water.',
    '* When using the "Eye of Zomm" magic, the eyes (* summoned by magic) point in a certain direction.',
    '* If you receive a message that the fishing pole is broken while fishing, it will not actually be damaged.',
    '* If you buy multiple scrolls of the same magic, only one scroll is displayed in the inventory.',
    '* When giving another player / consent the right to secure his belongings from his corpse, the player receives the message "You are given permission to loot corpse."',
    '* When you board the ship, you can no longer hear the sea sound effect.',
    '* Display mode settings are not saved.',
    '* The text overlaps when the Spell book and the options menu are open.',
    "* I can't use hotkeys during Meditate.",
    '* When the player is Anonymous and the options menu is open, the character is not actually anonymous.',
    '* When using the Autosplit feature, when a party member collects their belongings from their corpse, the money for that corpse is distributed.',
    '* Various grammatical changes to race and class descriptions on the character selection screen.',
    '* When placing "stacked" items on the trade screen, the number of items is not displayed correctly on the receiving screen.',
    '',
    '-The EverQuest Team',
])
TEXT_1999_03_08_1 = CR.join([
    'Patch server messages:',
    '',
    'The following are the latest patch fixes:',
    '',
    '* Fixed an issue where a Dwarf man had a weapon in his left hand and the weapon looked unusually large.',
    '* A bug in the gamma setting has been fixed and tested, and you can set it again in the options menu in the game.',
    '* Fixed a bug that sometimes crashed when using the keys on the right side of the screen (Combat, Social etc.)',
    '* Fixed a bug that appears in the graphic when you access the options menu and drag the mouse icon over it.',
    '* Some items that were duplicated on your corpse now disappear from the inventory when placed in your inventory.',
    '* Fixed an issue where the raised fruit looked the same as the Muffin.',
    '* Fixed an issue that caused certain items to disappear when placed on the ground.',
    '* Various “safe zones” are gone.',
])
TEXT_1999_03_09_1 = CR.join([
    'Patch server messages:',
    '',
    'Norrath, the end is coming!',
    '',
    'The EverQust Phase 4 beta test will end Friday, Friday, at midnight.',
    '',
    'The lag and disconnection from the patch last night seems to have been mitigated with this patch. Here is a list of corrections:',
    '',
    '* Players can change the direction of the sky while stuck in Root.',
    '* Fixed an issue where the spell would not be displayed in the message when the magic hits the target.',
    '* Fixed "Eye of Zomm" magic disappearing when entering the water.',
    '* Fixed an issue where executing the / shout, / tell, and / group commands and entering 16 consecutive characters (without spaces) would display extra characters for the player receiving the message.',
    '* Fixed an issue where raised food could not be stacked.',
    '* Fixed an issue that prevented "Opal Sycthe" from being caught from NPC corpses.',
    '* With Diamond Viper V550, fixed the problem that the screen brightness is dark even if the gamma setting is changed.',
    '* Fixed an issue where stunned characters could be in that state forever.',
    '* Fixed an issue where players could not move when the Minor Illusion magic was applied.',
])
TEXT_1999_03_11_1 = CR.join([
    'Fixed some major bugs related to sound and crashes. We also made some changes to the corpse rot system and described it below:',
    '',
    "The next patch will be deployed soon. It contains changes related to corpse corruption, and all corpses on the Test server will be erased. This means that if a player's account is not logged into Norrath, the decay of the corpse will take much longer. Unless you are willing to lose a corpse due to this change, do not let the character go to a place where you risk logging out or dying. When you hit a new patch, sacrifice your newly created character and your current character to test this change.",
    '',
    'The modifications are as follows:',
    '',
    '* A level 1 corpse will remain for one hour if you are not logged in with that account.',
    '* Level 2-5 corpses will only remain 8 hours if you are not logged in with that account.',
    '* A corpse of level 6 or higher will remain for 7 days if you are not logged in with that account.',
    '',
    'The numbers mentioned above relate to the corpse and the remaining items, not including the intended item. While the corpse account is logged in, the corruption time is as before.',
    '',
    'Other bug fixes:',
    '',
    '* Fixed a bug where the connection was lost after death and the character selection screen returned.',
    '* Fixed a crash when switching zones.',
    '* Fixed many issues related to quest and NPC language.',
    '* Fixed an issue that caused items to disappear after removing them from the trade window.',
    '* Fixed an issue where new characters could not get a class of guild tunics.',
    '* Fixed an issue where creatures jumping on the water would swim on the ground.',
    '* Fixed an issue where characters would jump somewhere if they lost their mind when there was no food or water in the inventory.',
])
TEXT_1999_05_21_1 = CR.join([
    'Enchanter next update',
    '',
    "From Enchanter's magic that will be fixed in the next update from Geoffrey Zatkin, EQ Magic:",
    '',
    '- The Alliance will probably be upgraded on the next Monday update.',
    '- Whirl Till You Hurl 2 magic will be introduced on Monday and will now affect your opponents at level 30 and above.',
    '- The effect of Whirl (CF, SW, Swarm, etc.) is no longer lost by Bash and Stun.',
    '- Only monsters with level 40 or higher gain resistance to Blur.',
])
TEXT_1999_06_08_2 = CR.join([
    "- Last night, we updated the data that made the wizard's bolt spells ineffective against creatures. The issue has been revised and is currently being tested on a test server. We will continue to test new changes and update the server late at midnight on PDT Wednesday if there are no problems.",
    "- I mentioned that the item is Pending Lore, but it is not displayed as a bug. It will be fixed in tomorrow's patch.",
    '- We added faction conversion function to PvP. If a player PKs another player, the player who killed him / her will modify the faction related faction.',
    '',
    'We have extended and activated specialization skills:',
    '',
    'Specialization brings two things to your character.',
    '',
    '(1) Specialization reduces spell mana consumption. This begins gradually (slightly depending on the situation) and increases with specialization skills.',
    '',
    '(2) Specialization reduces the chance of fizzle spells. There are five types of specialization. But you can only focus on one specialization. The first specialization that reaches 51 will be gathered, and other specializations will not rise above 50. Choose wisely.',
    '',
    'Example: Mildred the Magnificent (Wizard) has 50 Evocation and Abjuration Specialization skills. Mildred decided to become an Evocation expert. She visited the Guildmaster and made 1 point 51 for Specialize. Other specialization skills can no longer be increased from 50.',
    '',
    '-EverQuest Team',
])
TEXT_1999_06_11_1 = CR.join([
    'As a large number of players went online at midnight, we decided to change the update time from midnight to 7am PDT. Therefore, we will update the EverQuest ™ server on Thursday 6/10 7:00 AM PDT. In addition to the previously announced new features and bug fixes, two additional amendments are added as follows.',
    '',
    '- Rewritten sea travel, hoping that the effect of taking a boat will be more stable (players should not be kicked off the boat as often).',
    '',
    '- High-level non-player characters with the ability to summon characters can only use the summoning ability if the characters cause more than 10% damage to the NPC.',
])
TEXT_1999_07_07_1 = CR.join([
    'Note, Important, Please Read',
    '',
    "Made a temporary change to the Test server rules to test the new PvP team code. This test lasts about a week. If you play during this period, please understand that this is a PvP situation and will be killed by the player. If you don't like this, it is recommended that you play on a regular server until you return the Test server to normal rules.",
    '',
    'In addition to testing the PvP team code, we will also try to balance the initial team and the range of possible PK levels. Please be aware that these items may change at any time.',
    '',
    'The team is organized as follows:',
    '',
    '- Team1: High Elf, Wood Elf, Half Elf',
    '- Team2: Dwarf, Gnome, Halfling',
    '- Team3: Human, Barbarian, Erudite',
    '- Team4: Ogre, Troll, Dark Elf',
    '',
    'Members of one team are killed by members of the other three teams, but cannot be killed in the same team.',
    '',
    'PvP level limit is set to +/- 8 for Rallos Zek (normal PvP server) +/- 4 for this server.',
    '',
    'The following is a brief list of new changes:',
    '',
    "- PvP's effect of Faction is removed until an attacker flag can be introduced (if we decide to do so).",
    '- If you are killed by a person with PK flag ON (+ PvP), you will be revived in the state of Mana0. This is considered "nuked mage syndrome".',
    "- Increased Warrior's Hit Point, inherent magic resistance, and the chance of hitting critical hits beyond normal critical hits.",
    '- Pets no longer open locked doors.',
    '- When a character revives with resuscitation magic, all the magic on that character is released and replaced with a “ressurrection effect” that disappears over time. This is to prevent you from participating in battle immediately after resuscitation.',
    '- Before moving this patch to a regular server, document changes to the client and server.',
    '- Also, the upgrade to Rogue is still being tuned--Apply Poison is technically complete, but this is up to Make Poison as Make Poison is in the final tuning phase.',
])

MESSAGES = {
    '1999-02-18-1': ({
        'title': 'February 18, 1999 6:30pm',
        'header': '99/2/18 6:30 pm',
        'patch_date': datetime.datetime(1999, 2, 18, 18, 30, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_02_18_1,
        'body_markdown': TEXT_1999_02_18_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on April 10, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['bugfix'], [
        ('jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-02-19-1': ({
        'title': 'February 19, 1999 9:00pm',
        'header': '99/2/19 9:00 pm',
        'patch_date': datetime.datetime(1999, 2, 19, 21, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_02_19_1,
        'body_markdown': TEXT_1999_02_19_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on April 10, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['tradeskills'], [
        ('jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-02-22-1': ({
        'title': 'February 22, 1999',
        'header': '',
        'patch_date': datetime.datetime(1999, 2, 22, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_02_22_1,
        'body_markdown': TEXT_1999_02_22_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on April 10, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['pvp'], [
        ('jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-02-24-1': ({
        'title': 'February 24, 1999 4:12pm',
        'header': '2/24/99 4:12 pm',
        'patch_date': datetime.datetime(1999, 2, 24, 16, 12, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_02_24_1,
        'body_markdown': TEXT_1999_02_24_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on April 10, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['bugfix', 'spells'], [
        ('jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-02-27-1': ({
        'title': 'February 27, 1999',
        'header': '1999/2/27',
        'patch_date': datetime.datetime(1999, 2, 27, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_02_27_1,
        'body_markdown': TEXT_1999_02_27_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on April 10, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['bugfix', 'server'], [
        ('jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-03-06-1': ({
        'title': 'March 6, 1999',
        'header': '',
        'patch_date': datetime.datetime(1999, 3, 6, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_03_06_1,
        'body_markdown': TEXT_1999_03_06_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on October 6, 2000. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['bugfix'], [
        ('jcss.net', 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-03-08-1': ({
        'title': 'March 8, 1999',
        'header': '',
        'patch_date': datetime.datetime(1999, 3, 8, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_03_08_1,
        'body_markdown': TEXT_1999_03_08_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on October 6, 2000. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['bugfix'], [
        ('jcss.net', 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-03-09-1': ({
        'title': 'March 9, 1999',
        'header': '',
        'patch_date': datetime.datetime(1999, 3, 9, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_03_09_1,
        'body_markdown': TEXT_1999_03_09_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on October 6, 2000. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['bugfix', 'spells'], [
        ('jcss.net', 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-03-11-1': ({
        'title': 'March 11, 1999',
        'header': 'Thursday, March 11',
        'patch_date': datetime.datetime(1999, 3, 11, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_03_11_1,
        'body_markdown': TEXT_1999_03_11_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on March 12, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Beta Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['bugfix'], [
        ('jcss.net', 'http://web.archive.org/web/20010312012332/http://www3.jcss.net/~rpg/eqi/news/99-3-15.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-05-21-1': ({
        'title': 'May 21, 1999',
        'header': '',
        'patch_date': datetime.datetime(1999, 5, 21, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_05_21_1,
        'body_markdown': TEXT_1999_05_21_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on May 1, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['spells', 'class_changes'], [
        ('jcss.net', 'http://web.archive.org/web/20010501063057/http://www3.jcss.net/~rpg/eqi/news/99-5-16.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-06-08-2': ({
        'title': 'June 8, 1999  6:30 pm',
        'header': '6/8/99 6:30 pm',
        'patch_date': datetime.datetime(1999, 6, 8, 18, 30, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_06_08_2,
        'body_markdown': TEXT_1999_06_08_2,
        'source_notes': 'Only a copy in Japanese is known: big.or.jp\'s EverQuest news page, as the Internet Archive saved it on August 12, 2002. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['spells', 'pvp', 'class_changes'], [
        ('big.or.jp', 'http://web.archive.org/web/20020812174059fw_/http://www4.big.or.jp/~kenzi/eq/old-06.html', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-06-11-1': ({
        'title': 'June 11, 1999',
        'header': '',
        'patch_date': datetime.datetime(1999, 6, 11, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_06_11_1,
        'body_markdown': TEXT_1999_06_11_1,
        'source_notes': 'Only a copy in Chinese is known: EverQuest Taiwan\'s patch page, as the Internet Archive saved it on December 6, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Patch Notes page give ("auto-translated from Chinese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['server'], [
        ('EverQuest Taiwan', 'https://web.archive.org/web/20011206145013/http://www.everquest.com.tw/patch_199906.html', 'Chinese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-07-07-1': ({
        'title': 'July 7, 1999',
        'header': '',
        'patch_date': datetime.datetime(1999, 7, 7, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_07_07_1,
        'body_markdown': TEXT_1999_07_07_1,
        'source_notes': 'Only a copy in Japanese is known: jcss.net\'s EverQuest news page, as the Internet Archive saved it on March 12, 2001. The English here is the machine translation Dolalin\'s eq-archives and the Project 1999 wiki\'s Patch Notes page give ("auto-translated from Japanese"), quoted as it is there; it is not the original wording. Whether the original was a patch message or another kind of notice, and whether it applied in every region, isn\'t known.',
    }, ['pvp', 'class_changes'], [
        ('jcss.net', 'http://web.archive.org/web/20010312012034/http://www3.jcss.net/~rpg/eqi/news/99-7-1.htm', 'Japanese', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
}

# The known missing entries these messages replace, as they were
MISSING = [
    {'date': datetime.date(1999, 2, 18), 'description': 'Deadline for restoring Phase 3 characters (99/2/18 6:30 pm)',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 2, 19), 'description': 'Notes for merchants (99/2/19 9:00 pm)',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 2, 22), 'description': 'Patch server message: players removed from the beta',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 2, 24), 'description': 'Patch: bug fixes (2/24/99 4:12 pm)',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 2, 27), 'description': 'Patch for all servers, including the test server',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 3, 6), 'description': 'Test server bug fixes',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 3, 8), 'description': 'Patch server message: latest fixes',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 3, 9), 'description': 'Patch server message: the end of the Phase 4 beta',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 3, 11), 'description': 'Patch: sound and crash fixes',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010312012332/http://www3.jcss.net/~rpg/eqi/news/99-3-15.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 5, 21), 'description': 'Developer comments on enchanter spell changes, part 1',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010501063057/http://www3.jcss.net/~rpg/eqi/news/99-5-16.htm',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 6, 8), 'description': 'Status update on wizard bolt spells (6/8/99 6:30 pm)',
     'source_name': 'big.or.jp', 'source_url': 'http://web.archive.org/web/20020812174059fw_/http://www4.big.or.jp/~kenzi/eq/old-06.html',
     'translated_from': 'Japanese', 'note': ''},
    {'date': datetime.date(1999, 6, 11), 'description': 'Update time moved from midnight to 7:00 AM PDT',
     'source_name': 'EverQuest Taiwan', 'source_url': 'https://web.archive.org/web/20011206145013/http://www.everquest.com.tw/patch_199906.html',
     'translated_from': 'Chinese', 'note': ''},
    {'date': datetime.date(1999, 7, 7), 'description': 'Test server rules changed to test PvP teams',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010312012034/http://www3.jcss.net/~rpg/eqi/news/99-7-1.htm',
     'translated_from': 'Japanese', 'note': ''},
]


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
    day = fields['patch_date'].replace(hour=0, minute=0)  # the UTC day, as patch.utils.patch_day reads it
    if PatchMessage.objects.filter(patch_date__gte=day, patch_date__lt=day + datetime.timedelta(days=1),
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
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for slug, (fields, tags, sources) in MESSAGES.items():
        _create(apps, slug, fields, tags, sources)
    for entry in MISSING:
        KnownMissingMessage.objects.filter(date=entry['date'], description=entry['description']).delete()


def remove(apps, schema_editor):
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for entry in MISSING:
        KnownMissingMessage.objects.get_or_create(date=entry['date'], description=entry['description'],
                                                  defaults=entry)
    _remove_messages(apps)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0047_add_23_eqic_and_board_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
