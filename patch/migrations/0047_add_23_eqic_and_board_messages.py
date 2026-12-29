"""
Add 23 messages that weren't on the site or in the known missing list: 22 from eqic.net's patch archive (August
1999 to May 2000) and the March 27, 2001 server-side filter clarification from the official message boards. Four
are also in the Project 1999 wiki or Dolalin's eq-archives; the rest were found only on eqic.net. Undoing this
removes them.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'

TEXT_1999_08_12_1 = CR.join([
    '*Guild News*',
    'Beginning tonight, we will no longer be performing scheduled guilding after 6pm, Pacific. However, from this point forward, leaders of approved guilds may petition a GM on-line for final guilding at anytime during Verant Customer Service hours.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_08_17_1 = CR.join([
    'To accommodate the increase in the number of users, we are happy to announce that we will be bringing a new server on-line in the next 30 minutes. The Tribunal will be a regular server, not PvP or PvP-Teams.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_09_02_1 = CR.join([
    'This weekend is a free Tanarus weekend! Try out our massively multiplayer tank combat game using your EQ station account and play for free! The event will start Friday (9/3) at noon Pacific Time, and end the morning of Tuesday (9/7). Download your free copy of Tanarus at www.tanarus.com and check out the game that Next Generation Online described as "an excellent example of what Internet gaming should be about".',
    '',
    '--The EverQuest team',
])
TEXT_1999_09_15_1 = CR.join([
    'New enchanter spells, Thicken Mana and Crystallize Mana, have been added to the game. They will be fully function after the next patch.',
])
TEXT_1999_10_21_1 = CR.join([
    'Listed below are two changes that went up yesterday which we forgot to mention:',
    '',
    '- Cancel Magic may only be used on group members.',
    '- Dragons are now able to see invisible.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_11_16_1 = CR.join([
    'Feign Death was recently changed by the Tuning Team to reflect evolving gameplay issues. Since two of the three classes that get Feign Death get it through spells, I thought this might be a good place to explain the changes.',
    '',
    'Previously, when you used Feign Death (and assuming you cast the spell successfully or, in the case of the Monk, made your skill roll) hostile monsters would decided that you were dead and wander off. When you later got up, they would still remember that they were angry with you. If you were within sight, they would immediately come after you. If not, they would come after you at some later point. This might happen within a few minutes, or could happen even a few hours later. The only way to be absolutely sure that a monster had forgotten about you was to zone.',
    '',
    'With our new changes, about a third of the time that you successfully Feign Death, the monster will immediately forget about you, similar to an Enchanter casting Memory Blur. If they do NOT forget about you, they will immediately come after you when you stand up. No more monsters coming back at irregular amounts of time - it should be immediate or not at all.',
    '',
    'This is a change - the old way, if you Feigned Death a SINGLE TIME, the monster would ALWAYS remember you. This way, they remember you about two-thirds of the time.',
    '',
    'Using the old Feign Death, you could Feign Death multiple times to try to confuse the monster. After about seven or eight times doing this, most monsters would eventually forget they were mad at you.',
    '',
    'With the new Feign Death, if you Feign Death once the monster has about a 65 percent chance of remembering you. Twice and the monster has about a 50 percent chance of remembering you. Four times means about 20 percent, and six times means about 8 percent. This is very similar to the old Feign Death.',
    '',
    'Another addition to the new Feign Death involves a monster "going home." When you Feign Death, most monsters will return to where they were before the fight. If a monster returns to its initial location, it will immediately forget about you greater then 90 percent of the time. Therefore, if you Feign Death and stay down long enough for a monster to "go home," you should be safe when you stand up a majority of the time. If the monster IS still mad at you, it will return immediately, rather then wandering back later at some irregular interval.',
    '',
    '*FEIGN DEATH UPDATE*',
    'After further testing and watching these changes on the Live verses the Test Server, we will bechanging Feign Death again on the next patch.',
    '',
    'New changes will make it so that if the creature is less than level 35, the monster will always forget about you. If the creature greater then level 35, then the monster will use the changes detailed above.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_11_23_1 = CR.join([
    'In observation of the holidays, the Verant Technical Support department will be closed on Thursday the 25th, and Friday the 26th. Customer Service (Game Masters) will be lightly staffed on Thursday the 25th as well.',
    '',
    '*Paw Update*',
    'Within the next two weeks, the Paw zone will become a mid-level dungeon. Any characters under level 25 that are bound to Paw may want to bind themselves to an area outside. No GM assistance will be given to low level players bound to Paw after the transformation takes place.',
    '',
    '*Scheduled Server Update*',
    'The EverQuest Servers will be coming down on Wednesday, December the 1st, for a scheduled update. The estimated downtime is approximately 6 hours.',
    '',
    '- The EverQuest Team',
])
TEXT_1999_12_04_1 = CR.join([
    '*Nameless Server Update*',
    "As many of you know, the Nameless server encountered a catastrophichardware failure with the Raid 5 hard drive controller. The Raid 5 hardware has worked flawlessly in the past nine months in safeguarding against data loss in the event of a hard drive crash. However, last night, we had a severe crash on the Nameless server, which resulted in a complete loss of all current data on the server. Unfortunately, the most recent off-site character backups are from about 11am yesterday morning (December 3rd). This means that if you played a character on the Nameless server after 11am pacific yesterday, once the server comes back on-line, that character's stats, items, etc. will be reverted to what they were previous to that time. Due to these unfortunate circumstances, which were beyond our control, no reimbursements will be given whatsoever. Our technicians are now investigating a way to improve upon this near flawless form of data backup, to insure that an event such as this NEVER happens again. We apologize for the inconvenience this has caused.",
])
TEXT_1999_12_09_1 = CR.join([
    'On the patch message yesterday, we forgot to mention that Shamans may now train in Alchemy.',
    '- The EverQuest Team',
])
TEXT_1999_12_15_1 = CR.join([
    'We have found a minor bug with the newly implemented Summon Corpse spell, which was introduced to the live servers yesterday. Therefore, we have temporarily removed the Summon Corpse functionality from the live servers until a fix may be patched, which may be as early as next week. We apologize for the inconvenience this has caused. More information regarding a patch date will be posted later this week.',
    '',
    '- The EverQuest Team',
])
TEXT_2000_02_25_1 = CR.join([
    '***Fennin Ro Server Split***',
    '',
    'PLEASE READ THIS MESSAGE IN ITS ENTIRETY',
    'We are in the process of finalizing plans to implement a split of the Fennin Ro server as announced a few weeks ago. At the time the split occurs, players from Fennin Ro will be moved to the new server on a voluntary basis. Current Fennin Ro players that wish to have all their characters moved from Fennin Ro to the Split Server will need to register for the move.',
    '',
    'The registration log will be opened on Monday during prime-time hours. A server-wide Broadcast will be made on Fennin Ro to announce that the Move Registration Log is open. Furthermore, a patch message will be placed at that time to give the information to incoming players. PLEASE DO NOT ASK THE GM/GUIDE STAFF THE TIME THAT THE REGISTRATION LOG WILL OPEN. EXECUTING THE REGISTRATION COMMAND PRIOR TO THE TIME THAT REGISTRATION IS OFFICIALLY OPENED WILL HAVE NO EFFECT AND MAY IMPAIR YOUR ABILITY TO REGISTER AT THE PROPER TIME.',
    '',
    "Once the registration log is open, and assuming you are a current FENNIN RO player, you may register for the move to the Split Server by logging into a character on Fennin Ro, and executing the command '/movelog yes' (without the quotes). YOU MAY NOT CANCEL THIS REGISTRATION AFTER IT HAS BEEN ISSUED.",
    '',
    'PLEASE NOTE:',
    'The physical move should occur on the following day (Tuesday). We will be moving people on a first-come-fist-serve basis, based upon the order that you executed the /movelog command. The number of people that will be moved is unknown at this time.',
    '',
    'Moves will be made without regard to guild or group, meaning that should you choose to execute the /movelog command, you may be separated from your friends. In addition, your guild affiliations (guild-tags) will not carry over to the new server. You will need to establish new guilds when you arrive.',
    '',
    'Some additional important notes:',
    '1. If you are selected for the move, all of your characters currently on Fennin Ro will be moved to the new server. Those characters will retain all of their equipment. We recommend that all characters settle any outstanding debts over the next few days.',
    '2. You will not receive any confirmation or feedback in regards to whether or not you have been moved. If you log on and find your characters missing from Fennin Ro, you will find them intact on the new server.',
    '3. CORPSES WILL NOT BE MOVED. If you have a corpse in the world, and you are moved, your corpse will not follow. Any equipment that was on the corpse will be lost and will not be subject to a reimbursement of any kind.',
    '4. As mentioned above, once you register by executing the /movelog command, it may not be revoked.',
    '5. The move is one-way. If you are selected for a move, you will not be moved back.',
    '6. No special consideration will be made to keep groups or guilds together. It is recommended that you do not execute the /movelog command unless you are willing to risk separation from your friends.',
    '7. The GM/Guide Staff will not be able to tell you if you have or have not been selected, but should be able to clarify general information in regards to the move.',
    '',
    '-The EverQuest Team',
])
TEXT_2000_03_02_1 = CR.join([
    '***Additional Server Migrations***',
    'Tonight, during primetime hours, we will again be opening the registration log on Fennin Ro to allow another batch of people to request an account-move to the new server, Druzzil Ro. In addition, we will also be opening the logs on Solusek Ro and Xegony, allowing some of the people on those two servers to move to Druzzil Ro as well.',
    '',
    'All of the information contained in the patch message from February 25th (below) still applies to Fennin Ro and also applies to Solusek Ro and Xegony.',
    '',
    'The opening of the registration logs will be announced via an in-game broadcast tonight.',
    '',
    'Clarification on a few items:',
    '1. If you are selected for the move, all of your characters on your account currently on the affected server will be moved. You do not need to log in each character and execute the command like many people did for the first character migration.',
    '2. Please keep in mind that there will be no special consideration given in the move process in reference to groups, friends, or guilds. There is a good change that you will be separated from your friends, and it is recommended that you DO NOT REGISTER for the move unless this is not a problem for you. This is also true for people who have characters on multiple accounts.',
    '3. Since people are being moved from multiple servers, if you are moved there is a possibility that your character\'s name may be changed in order to resolve any duplicates. If a letter "X" is appended to your character\'s name on Druzzil, you may contact a GM in-game to change your name to one of your preference.',
    '4. REMEMBER! As stated below, CORPSES WILL NOT BE TRANSFERRED. If you are moved and your character leaves a corpse behind, the items on the corpse will be lost and will not be subject to reimbursable.',
    '',
    '-The EverQuest Team',
])
TEXT_2000_03_09_1 = CR.join([
    '***ACCOUNT WARNING***',
    'This morning, we became aware that someone is sending out email to EQ Customers directing them to change their password to one provided in the email, then instructing the customer to email their station name back to an address in the aol.com domain. Evidence suggests that the party sending this mail is taking email addresses from fan site Web Boards and the EverQuest Usenet newsgroups.',
    '',
    'Please be aware that this is a scam perpetuated by someone who is attempting to fraudulently gain access to your account. It was NOT sent by Verant Interactive nor The Station@sony.com. Official Representatives for EverQuest will never ask you for your password, and though we may instruct you to change it, we will not instruct you to change it to something specified by us.',
    '',
    'Any official email correspondence in regards to EverQuest will come from either verant.com or station.sony.com. Please be aware that it is very easy to make an email appear official, and then have replies sent to an outside fraudulent address when you hit the "Reply" button. You should double-check the return address of any correspondence that appears official to insure that it goes to the verant.com or station.sony.com domains.',
    '',
    'Please remember to keep your account information safe and private. If you have any questions about the authenticity of any email correspondence you receive, please send inquiries to eqmail@verant.com.',
    '',
    '- The EverQuest Team',
])
TEXT_2000_03_14_1 = CR.join([
    'A new Producer Letter has been posted at http://everquest.station.sony.com/n_letter.html. It contains changes to Customer Service Policy that all EverQuest players will want to review. Thank you,',
    '',
    '-The EverQuest Team',
])
TEXT_2000_03_16_1 = CR.join([
    "Everyone please join us in celebration today, of the one year anniversary of EverQuest's release. We would like to thank all of our dedicated players for helping us make this possible!",
    '',
    '- The EverQuest Team',
])
TEXT_2000_03_16_2 = CR.join([
    '***Announcement of Star Wars development!!!***',
    '',
    'Three Leading Interactive Entertainment Companies to Combine Efforts to Develop, Distribute, and Host First Star Wars Online Multiplayer Title',
    '',
    'LucasArts Entertainment Company LLC announced today it will partner with Verant Interactive Inc. and Sony Online Entertainment to create the first massively multiplayer Star Wars online role-playing game. Expected to release in 2001, the title will immerse thousands of game players into the classic Star Wars universe. Gameplay will feature a unique combination of combat, specialized missions, and daring quests. The Star Wars online game will be developed by Verant, distributed and sold at retail by LucasArts, and available for play exclusively online at The Station@sony.com (www.station.sony.com). The partnership brings together three of the foremost companies in the interactive entertainment industry. LucasArts, a leading international developer and publisher of interactive entertainment software, has developed critically acclaimed and commercially successful Star Wars titles across a variety of platforms since 1991. Verant, creator of EverQuest, the most successful massively multiplayer online game to date, is recognized as the leading creator of persistent gaming universes. EverQuest currently boasts more than 200,000 customers, 120,000 of whom play daily. Sony Online Entertainment produces and distributes online games and gameshows targeted to mainstream consumers and game enthusiasts, including EverQuest. "The combined expertise of LucasArts, Verant, and Sony Online Entertainment will bring to gameplayers an incredibly dynamic online gaming experience worthy of Star Wars," says Simon Jeffery, president of LucasArts. "The immensity and richness of the Star Wars universe lends itself ideally to a game of this nature." "We couldn\'t possibly ask for a better universe in which to create a massively multiplayer game, " says John Smedley, president and CEO of Verant. "Star Wars offers such an incredible amount of depth and detail that we\'ll be able to create a place for fans to feel right at home. This game is going to be incredible!" "Star Wars online will be a phenomenon that transforms online gaming for both gamers and casual game players," says Lisa Simpson, president of Sony Online Entertainment. "It is a great addition to the blue chip brands our audience has come to enjoy at The Station. We are delighted to work with LucasArts and continue our close association with Verant Interactive."',
    '',
    'About LucasArts',
    '',
    'LucasArts Entertainment Company LLC is a leading international developer and publisher of interactive entertainment software for a variety of computer and console platforms. Based in San Rafael, Calif., as well as on the Internet at www.lucasarts.com, LucasArts is one of five companies in the Lucas group which include Lucasfilm Ltd., Lucas Digital Ltd. LLC, Lucas Licensing Ltd., and Lucas Learning Ltd. Lucasfilm is one of the leading film and entertainment companies in the world. Lucasfilm\'s businesses include George Lucas\' film and television production and distribution activities as well as the business activities of the THX Group. Lucas Digital, which consists of Industrial Light & Magic (ILM) and Skywalker Sound, provides visual effects and audio post-production services to the entertainment industry. Lucas Licensing is responsible for the merchandising of all Lucasfilm\'s film and television properties. Lucas Learning strives to create an "uncommon learning" experience by offering engaging interactive software products that provide learning opportunities through exploration and discovery.',
    '',
    'About Verant',
    '',
    'Verant Interactive is an independent development studio that develops cutting-edge online games. Based in San Diego, California, Verant Interactive has a staff of over 70 employees who consist of the development teams responsible for the online games EverQuest(R), Tanarus(TM), and Sovereign(TM).',
    '',
    'About Sony Online Entertainment',
    '',
    "Sony Online Entertainment produces and distributes online games and gameshows targeted to mainstream consumers and game enthusiasts. SOE's site, The Station@sony.com (located at http://www.station.sony.com), is one of the leading online game destinations. The Station distributes online games and gameshows from Sony Pictures Entertainment, 989 Studios, and third-party developers. SOE's advertising sales and partnership marketing team also works with Sony Music Online and Sony Pictures Entertainment Online to offer integrated marketing and sponsorship opportunities for online advertisers across the SOE network of premiere branded entertainment-based Web sites. SOE, a Sony Pictures Entertainment company, is headquartered in New York.",
])
TEXT_2000_03_24_1 = CR.join([
    "A new law goes into effect April 21, 2000 (The Children's Online Privacy Protection Act) which imposes new rules regarding the collection of personal information from children under the age of 13. Because The Station is not directed to children under the age of 13, we can no longer provide or extend the memberships of individuals under the age of 13. Accordingly, as of April 21, the user name and password of anyone under the age of 13 will be deactivated.",
    '',
    'We are reviewing our database of registration information provided to the Station by members to determine which of our members are under the age of 13. If you entered your birthdate incorrectly, please update it now.',
    '',
    "We will provide information to parents of premium game players under the age of 13 to enable them to switch their child's account to their own at their option.",
    '',
    '-The EverQuest Team',
])
TEXT_2000_03_31_1 = CR.join([
    '***EMERGENCY PATCH***',
    '',
    'Today it was necessary to bring the servers down in order to patch some files designed to correct some stability issues that were introduced in the last patch. As part of this patch, some minor changes to game-play have been implemented:',
    '',
    '- Corrected a bug that would sometimes cause an NPC to "warp" out-of-sight when fleeing. The NPC in question would then heal to nearly full health before coming back to re-engage.',
    '- Corrected a bug introduced two patches ago that stopped NPCs (including pets) from using their "bash" skill unless they had a shield equipped.',
    '- Casters of DOT spells will now be notified when their spell wears-off of the target. In addition, pets will also tell their owner when any spell wears-off of them.',
    '',
    '-The EverQuest Team',
])
TEXT_2000_04_19_2 = CR.join([
    'Due to some unfortunate problems we have encountered with the order processing software we are using people may experience delays in receiving Ruins of Kunark. It is still our goal to ship every order that was placed before yesterday by Monday April 24th. Due to these problems there may be people that do not receive the disk on time. We DO NOT expect this to affect very many people. As of today, we have shipped out most of the orders we have received. Anyone that does not receive the disk on time will be getting a free month of EverQuest to compensate for this fact. Again, most people should receive it by the 24th. There will be certain restrictions to this based on when the order was placed. We will announce more information in the next few days.',
    '',
    'We sincerely apologize for the problems we have encountered. We realize that our customers deserve to have the best possible service and we are working diligently to insure that you receive your disks on time.',
    '',
    '-The EverQuest Team',
])
TEXT_2000_04_27_2 = CR.join([
    'Kunark Shipping News',
    '',
    "Due to the unfortunate problems we have had with our order processing system, we've implemented a refund and cancellation policy.",
    '',
    'For anyone who ordered Ruins of Kunark on or before Wednesday, April 19th and does not receive their orders by April 24th, we will be refunding their shipping & handling costs, as well as crediting their accounts for one month of gameplay. Additionally, ANY customers that prefer may cancel their order and be issued a refund for the upgrade and shipping & handling costs.',
    '',
    'We\'ll be taking care of these refunds or cancellations via email at kunarkrefund@verant.com. It will be necessary for anyone that wants to take advantage of either of these options to specify their choice and to send us your Station Name, billing name and address on the account, and the date you placed the order. Also, please include "Kunark Refund" or "Kunark Cancellation" in the subject line. We apologize again for the problems that have come up.',
    '',
    'The EverQuest Team',
    '',
    '*Patch Today*',
    '',
    'Today\'s patch (eqmain.dll) was to correct some Kunark registration problems for overseas customers using the new retail box. In addition, text was updated on the "Kunark Registration" page for those who upgrade using an account key from the retail box.',
    '',
    '*Iksar Factions Changing Tomorrow*',
    '',
    "The faction information on the live servers in reference to Iksar and how they interact with other factions outside Kunark is incorrect. Corrections will be going in tomorrow, making the Iksar KOS (Kill on Sight) to pretty much everything on the other continents. We normally wouldn't announce something like this, however we want to give Iksar who may have bound next to or near something that is liable to become KOS to them tomorrow a chance to get away.",
    '',
    "This announcement is not meant to be a free license to go exploring the mainland with your Iksar tonight, and our plans to pre-announce issues such as this in the future hinge on players not taking advantage of the information. We appreciate everyone's cooperation.",
])
TEXT_2000_04_28_2 = CR.join([
    '*Registration System*',
    '',
    '- This patch corrects an issue that caused some overseas customers creating new accounts to have problems accessing Kunark content. Thank you and enjoy the weekend.',
    '',
    '- The EverQuest Team',
])
TEXT_2000_05_18_1 = CR.join([
    '*New EXE Patched*',
    '',
    "- This morning's patch addresses DirectX driver-related problems that were causing some people difficulty logging in. We apologize to anyone who was adversely affected by the problem.",
    '',
    'Thank you,',
    '',
    '-The EverQuest Team',
])
TEXT_2001_03_27_2 = CR.join([
    '*Server-Side Filter Clarification*',
    '',
    'If you use the Chat Filter options in game to turn off OOC, Shout, Auction, Guild Chat, Damage Shields or any form of combat miss, this filtering will occur on the server automatically. This means that once you turn them off, these messages will not even be sent to your computer.',
    '',
    'All other messages will remain filtered on the Client Side (by your computer rather than the server) even if you turn them off, until you type /serverfilter ON. When you do that then they will be filtered at the server. This may, however, prevent you from seeing certain spell particle effects and possibly some damage animations. /serverfilter OFF will allow these messages to be sent to your computer once again.',
    '',
    "The advantage to filtering things on the server rather than at your computer is that it reduces the amount of data that needs to be sent to your computer. For people that don't have the best connections to the Internet, and/or for those in locations where a lot of data is being sent (such as in raid situations), server-side filtering should make the game more stable.",
    '',
    '- The EverQuest Team',
])

MESSAGES = {
    '1999-08-12-1': ({
        'title': 'August 12, 1999',
        'header': '08-12-99',
        'patch_date': datetime.datetime(1999, 8, 12, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_08_12_1,
        'body_markdown': TEXT_1999_08_12_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 08-12-99.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '1999-08-17-1': ({
        'title': 'August 17, 1999',
        'header': '08-17-99',
        'patch_date': datetime.datetime(1999, 8, 17, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_08_17_1,
        'body_markdown': TEXT_1999_08_17_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 08-17-99.',
    }, ['server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '1999-09-02-1': ({
        'title': 'September 2, 1999',
        'header': '09-02-99',
        'patch_date': datetime.datetime(1999, 9, 2, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_09_02_1,
        'body_markdown': TEXT_1999_09_02_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 09-02-99.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '1999-09-15-1': ({
        'title': 'September 15, 1999',
        'header': '09-15-99',
        'patch_date': datetime.datetime(1999, 9, 15, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_09_15_1,
        'body_markdown': TEXT_1999_09_15_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 09-15-99.',
    }, ['spells'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '1999-10-21-1': ({
        'title': 'October 21, 1999',
        'header': '10-21-99',
        'patch_date': datetime.datetime(1999, 10, 21, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_10_21_1,
        'body_markdown': TEXT_1999_10_21_1,
        'source_notes': "From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 10-21-99. The Project 1999 wiki and Dolalin's eq-archives have it too.",
    }, ['spells'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-11-16-1': ({
        'title': 'November 16, 1999',
        'header': '11-16-99',
        'patch_date': datetime.datetime(1999, 11, 16, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_11_16_1,
        'body_markdown': TEXT_1999_11_16_1,
        'source_notes': "From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 11-16-99. The Project 1999 wiki and Dolalin's eq-archives have it too.",
    }, ['class_changes', 'spells'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-11-23-1': ({
        'title': 'November 23, 1999',
        'header': '11-23-99',
        'patch_date': datetime.datetime(1999, 11, 23, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_11_23_1,
        'body_markdown': TEXT_1999_11_23_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 11-23-99.',
    }, ['zones', 'server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '1999-12-04-1': ({
        'title': 'December 4, 1999',
        'header': '12-4-99',
        'patch_date': datetime.datetime(1999, 12, 4, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_12_04_1,
        'body_markdown': TEXT_1999_12_04_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 12-4-99.',
    }, ['server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '1999-12-09-1': ({
        'title': 'December 9, 1999',
        'header': '12-9-99',
        'patch_date': datetime.datetime(1999, 12, 9, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_12_09_1,
        'body_markdown': TEXT_1999_12_09_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 12-9-99. The Project 1999 wiki has it too.',
    }, ['tradeskills'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-12-15-1': ({
        'title': 'December 15, 1999',
        'header': '12-15-99',
        'patch_date': datetime.datetime(1999, 12, 15, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_12_15_1,
        'body_markdown': TEXT_1999_12_15_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 12-15-99.',
    }, ['spells'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-02-25-1': ({
        'title': 'February 25, 2000',
        'header': '02-25-2000',
        'patch_date': datetime.datetime(2000, 2, 25, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_02_25_1,
        'body_markdown': TEXT_2000_02_25_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 02-25-2000.',
    }, ['server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-03-02-1': ({
        'title': 'March 2, 2000',
        'header': '03-2-2000',
        'patch_date': datetime.datetime(2000, 3, 2, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_02_1,
        'body_markdown': TEXT_2000_03_02_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 03-2-2000.',
    }, ['server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-03-09-1': ({
        'title': 'March 9, 2000',
        'header': '03-9-2000',
        'patch_date': datetime.datetime(2000, 3, 9, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_09_1,
        'body_markdown': TEXT_2000_03_09_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 03-9-2000.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-03-14-1': ({
        'title': 'March 14, 2000',
        'header': '3-14-2000',
        'patch_date': datetime.datetime(2000, 3, 14, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_14_1,
        'body_markdown': TEXT_2000_03_14_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 3-14-2000.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-03-16-1': ({
        'title': 'March 16, 2000',
        'header': '3-16-2000',
        'patch_date': datetime.datetime(2000, 3, 16, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_16_1,
        'body_markdown': TEXT_2000_03_16_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 3-16-2000.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-03-16-2': ({
        'title': 'March 16, 2000 (2)',
        'header': '3-16-2000',
        'patch_date': datetime.datetime(2000, 3, 16, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2000,
        'patch_type': 'press_release',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_16_2,
        'body_markdown': TEXT_2000_03_16_2,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 3-16-2000.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-03-24-1': ({
        'title': 'March 24, 2000',
        'header': '3-24-2000',
        'patch_date': datetime.datetime(2000, 3, 24, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_24_1,
        'body_markdown': TEXT_2000_03_24_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 3-24-2000.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-03-31-1': ({
        'title': 'March 31, 2000',
        'header': '3-31-2000',
        'patch_date': datetime.datetime(2000, 3, 31, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_31_1,
        'body_markdown': TEXT_2000_03_31_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 3-31-2000.',
    }, ['bugfix', 'server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-04-19-2': ({
        'title': 'April 19, 2000',
        'header': '4-19-2000',
        'patch_date': datetime.datetime(2000, 4, 19, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_04_19_2,
        'body_markdown': TEXT_2000_04_19_2,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 4-19-2000.',
    }, [], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-04-27-2': ({
        'title': 'April 27, 2000 (2)',
        'header': '4-27-2000',
        'patch_date': datetime.datetime(2000, 4, 27, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'kunark',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_04_27_2,
        'body_markdown': TEXT_2000_04_27_2,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 4-27-2000.',
    }, ['server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-04-28-2': ({
        'title': 'April 28, 2000 (2)',
        'header': '4-28-2000',
        'patch_date': datetime.datetime(2000, 4, 28, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2000,
        'patch_type': 'patch',
        'expansion': 'kunark',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_04_28_2,
        'body_markdown': TEXT_2000_04_28_2,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 4-28-2000.',
    }, ['server'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2000-05-18-1': ({
        'title': 'May 18, 2000',
        'header': '5-18-2000',
        'patch_date': datetime.datetime(2000, 5, 18, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'patch',
        'expansion': 'kunark',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_05_18_1,
        'body_markdown': TEXT_2000_05_18_1,
        'source_notes': 'From the patch archive on eqic.net (EverQuest Information Compendium), as the Internet Archive saved it on February 10, 2001, where it is dated 5-18-2000.',
    }, ['bugfix'], [
        ('eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', '', ''),
    ]),
    '2001-03-27-2': ({
        'title': 'March 27, 2001  6:00 pm',
        'header': 'March 27th, 6:00 pm',
        'patch_date': datetime.datetime(2001, 3, 27, 18, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2001,
        'patch_type': 'news',
        'expansion': 'velious',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2001_03_27_2,
        'body_markdown': TEXT_2001_03_27_2,
        'source_notes': 'Posted on the official EverQuest message boards (Developer\'s Corner) on 03-28-2001 at 01:22 PM Pacific, in a post that repeats the patch messages of March 27 and 28, 2001; this one is headed "March 27th, 6:00 pm". The Project 1999 wiki has it too.',
    }, ['ui', 'server'], [
        ('Sony EverQuest message boards', 'https://web.archive.org/web/20011228012911/http://boards.station.sony.com/ubb/everquest/Forum1/HTML/000002.html', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
}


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
    for slug, (fields, tags, sources) in MESSAGES.items():
        _create(apps, slug, fields, tags, sources)


def remove(apps, schema_editor):
    _remove_messages(apps)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0046_add_14_archived_page_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
