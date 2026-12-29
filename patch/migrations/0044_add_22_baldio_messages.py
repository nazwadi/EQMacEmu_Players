"""
Add 22 messages from Baldio, a Japanese site that kept English copies of the patch messages, and list Baldio as a copy
of two more.

Baldio has the earliest copy found of each. The Project 1999 wiki has six of them, five saying they came from Baldio,
and Dolalin's eq-archives has seven; the other ten are only on Baldio. Each is dated as Baldio dates it, except
Baldio's August 17, 2000 replacement message: it replaces the site's August 16, 2000 message, posted "earlier today",
so it is dated August 16 and linked to that message as another version. Baldio's dates are sometimes a day after
other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later. Those
two messages now list Baldio as a copy, with its date as a date given elsewhere.

Six of the messages were in the known missing list; their entries are removed. Undoing this puts them back, removes
the messages, and takes Baldio off the two messages' lists.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'
TEXT_2000_05_12_1 = CR.join([
    'Newbie Guards:',
    '',
    'As we are sure many people are aware, there are guards that exist specifically for the purpose of giving new characters a place to run in order to be saved from a certain death. However, as many people have mentioned, these guards are frequently either dead, or engaged by players choosing to hunt them. This makes things very frustrating for newer players, and with the large influx of new players due to the release of EverQuest: The Ruins of Kunark, we decided that a change was warranted.',
    '',
    'Though we do not have a problem with players choosing to hunt guards, the newbie guards themselves, specifically the ones at the gates of cities and in the vicinity of newbie zones, need to remain alive under most circumstances. To that end, we have buffed up these newbie-protecting guards, made them immune to magic, and given them some pretty good healing properties, in order to make them less attractive to people hunting them.',
    '',
    "In addition, though we have left the guards inside cities as-is from the perspective of power, we've also found a problem with the respawn rate. Previously they were typically on a six-minute timer, making them spawn much faster than an equivalent NPC would in a dungeon. We have normalized the respawn time of guards inside cities to bring them in line with dungeon NPCs.",
])
TEXT_2000_08_16_2 = CR.join([
    "Some additional changes were included in today's patch that were not listed in the patch message earlier today. This patch message is a replacement for the one posted earlier:",
    '',
    'Miscellaneous Changes:',
    '',
    '- /trackplayers now supports a "GROUP" option, allowing trackers to exclude all player characters, except ones in their current group.',
    '- The EQCLIENT.INI has some new features, including one allowing logging (/log) to be on by default. Updated documentation for the EQCLIENT.INI file is at the end of this patch message.',
    "- Activatable items, such as Journeyman's Boots, can now be activated by the corresponding number-key if placed in a hotbox.",
    '- Items that are "out of charges" now display "Charges: None" when inspecting the item.',
    '- Attack-speed buffs and debuffs will now stack correctly. In other words, lower level spells will no longer overwrite higher level spells of the same type.',
    '- The "U" key (short for "use") has had its functionality enhanced. It now does the equivalent of a single left-click and single right-click at the center of the screen. In addition to opening doors, it will now consider and inspect PCs, consider NPCs, and use bankers, merchants, and guildmasters.',
    '- Fixed the way that spell-effect icons are displayed on the UI. Previously, after adding several "buffs" to a character, one of the icons would be placed down in the chat window.',
    '',
    'Chat/Login Server:',
    '',
    'This patch contains eqmain.dll, which is used by the EverQuest login/chat frontend. The following changes have been implemented:',
    '',
    '- #help now accepts arguments. #help #command will return help for the requested command.',
    '- Errors issued within the chat/login server frontend now display an "Error Number". Please have this error number ready when requesting technical assistance.',
    '',
    'Looking for Group Flag:',
    '',
    'Players can now indicate that they are "looking for a group" by typing /LFG. This command will flag your character in both zone-specific /who lists, and the server-wide "/who all" list with "LFG". The LFG flag will remain active until you either enter a group or log out. Players can search for other players who are LFG by using filters in the /who command. For instance, to find rangers between level 40 and 50 who are looking for a group across the server, type "/who all ranger 40 50 lfg".',
    '',
    'It is our hope that this flag will make it easier for players to seek out group members, allowing for more adventuring with less preparation time.',
    '',
    'Updated EQCLIENT.INI Documentation:',
    '',
    'If the file does not exist it will be generated by eqgame.exe with default values. If an entry in the file is missing it will be added by eqgame.exe with default values.',
    '',
    'The [TextColors] section contains entries for various text colors in the client. All colors are to be set with Red, Green, and Blue values, in decimal. Valid settings for each color range between 0 and 255. "Black" (0 red, 0 green, and 0 blue) will be white in overlay mode, and black in normal mode.',
    '',
    'Here is a list of user colors to use as a guide when editing the file:',
    '',
    '1 - Say',
    '2 - Tell',
    '3 - Group',
    '4 - Guild',
    '5 - OOC',
    '6 - Auction',
    '7 - Shout',
    '8 - Emote',
    '9 - Spells (meming, scribing, casting, etc.)',
    '10 - You hit other',
    '11 - Other hits you',
    '12 - You miss other',
    '13 - Other misses you',
    '14 - Some broadcasts (duels)',
    '15 - Skills (ups, non-combat use, etc.)',
    '16 - Disciplines or special abilities',
    '17 - Unused at this time',
    '18 - Default text and stuff you type',
    '19 - Unused at this time',
    '20 - Merchant Offer Price',
    '21 - Merchant Buy/Sell',
    '22 - Your death message',
    '23 - Others death message',
    '24 - Other damage other',
    '25 - Other miss other',
    '26 - /who command',
    '27 - yell for help',
    '28 - Hit for non-melee',
    '29 - Spell worn off',
    '30 - Money splits',
    '31 - Loot message',
    '32 - Unused at this time',
    '',
    'The [Defaults] section contains some default setting for the client. Here is a list of valid settings:',
    '',
    'RunMode - TRUE for run, FALSE for walk.',
    'ScreenMode - NORMAL for the default window view, FULL for the full view with overlays.',
    'Log - TRUE for logging on, FALSE for logging off.',
])
TEXT_2000_08_24_1 = CR.join([
    'Voice Recognition Support:',
    '',
    'We are pleased to announce that EverQuest now supports standardized voice recognition technology. If you have a standardized voice recognition package (such as Dragon NaturallySpeaking) on your system, you can refer to the EQROKManualSupplement.doc (or .txt) file in your EverQuest directory for information about using the new features.',
    '',
    'Voice Recognition:',
    '',
    'EverQuest now supports standardized voice recognition packages, such as Dragon Naturally Speaking(r).',
    '',
    'Activating Voice Recognition',
    '',
    'You must already have a voice recognition engine, such as Dragon Naturally Speaking, installed on your system, and have the default user (this was "Unknown" for me) trained, etc. You do NOT have to run the engine yourself, the game will do that for you.',
    '',
    'Once in EQ, bring up the chat bar (hit enter) and type in "/voice". Make sure it gives you the message, "Voice Recognition will be *ON* the next time you run the game..." If it does, then quit all the way out of EverQuest like the message instructs you to do and re run it.',
    '',
    'After you have done this, you should get a message in the chat box when you get back in letting you know that Voice Recognition is Enabled. You must turn the Microphone on though. Typing in the /microphone command (/mic also works, perhaps even /mi) will toggle the microphone on/off. Voice commands and dictation are ignored when the Mic is off, and the game starts up with the microphone off.',
    '',
    'Other related typed commands:',
    '',
    '/vrdelay - Allows the user to set how long EQ will Sleep in the main rendering loop in order to improve voice recognition response. The higher the delay, the lower framerate will be, so it is recommended that the user start with "/vrdelay 1" and go up by one each time until they are happy with the voice recognition response time. Use the lowest number that provides adequate response time.',
])
TEXT_2000_08_31_1 = CR.join([
    'Why are enchanters not given the ability to cast these very same race/creature illusions upon either the group as a whole, or individuals in a group? (You already HAVE the code for specific-case faction issues with the already in-game illusion series of spells)',
    '',
    "I agree that the code exists, is in game, and would be easy to do. Our reasons for not implementing illusions on others via enchanters is that its not what we had in mind for them. It's part of the premise for the enchanter class.",
    '',
    'Are you explicitly saying that in order for an enchanter to cast any illusion spell on themselves/others that a faction adjustment MUST take place and that for this reason, Verant would not attempt to try to code a spell allowing an illusion change to any NPC model in a particular zone? Or would Verant consider allowing enchanters to create illusions with no faction adjustments?',
    '',
    'Illusions always have faction adjustments. They adjust the "race" portion of the faction formula. The game/faction engine does not allow someone to appear as a different race without adopting the faction settings for that race. As such, special allowances have been made for every race that can be illusioned. Opening more races to this would require a massive revamp of the faction engine and how it interacts with illusions. That revamp would constitute a major change to what defines EverQuest. Furthermore, the diversity the various areas in the game would surely lead to some bugs that would be implemented in the course of the revamp. Given these reasons, a change along these lines does not have benefits that outweigh cost.',
    '',
    "Aside from faction issues, are you saying that by essentially allowing the 'minor illusion' spell to also include NPC models, in addition to the myriad of other object models in a particular zone, that this creates some sort of a problem? If so, could you please elaborate?",
    '',
    'I think that I covered this one above. If I need to elaborate further, please let me know.',
    '',
    '- Gordon',
])
TEXT_2000_12_05_1 = CR.join([
    'Emergency Patch:',
    '',
    "This morning's patch was to correct a problem with the EverQuest client that caused those trying to exit The Hole or The Plane of Hate to crash and not be able to reenter the game.",
    '',
    "As part of this patch we've added a new /-command. /dynamiclights [on/off](on by default) will turn on or off your ability to view dynamic lighting in game, such as that created by a torch or lightstone. Dynamic lighting uses CPU power. We've found that those participating in large raids with many people can increase their framerate by setting this to off for the scope of the raid.",
    '',
    'New settings to this option will take place after you zone, and the preferred setting is stored in the EQCLIENT.INI',
])
TEXT_2001_02_02_1 = CR.join([
    "Siren's Grotto Changed:",
    '',
    "Update: We also made several changes to Siren's Grotto to address player concerns with the difficulty of the zone.",
    '',
    'File Download:',
    '',
    'More future art was added.',
])
TEXT_2001_03_30_1 = CR.join([
    'Client Patch:',
    '',
    'Tonight we patched out a new EverQuest client. This client will address issues reported by those using video cards that require square textures, and who are crashing or experiencing garbled textures.',
    '',
    'We are working on the other problems reported. As always, please be sure you have installed DirectX 7 or higher, and have also installed the latest drivers for your video card. It is very important that the video drivers are installed AFTER DirectX.',
])
TEXT_2002_01_10_1 = CR.join([
    'Changes made with the Emergency Patch:',
    '',
    "- Fixed the bug where Rune spells and others (such as the buff icon when a familiar is used) where not being removed and where cancel magic wasn't appearing to cancel anything.",
    '- Clerics, wizards, and druids can buff their own pets/familiars again.',
    '- Fixed a bug that was allowing the Necromancer Group spells to stack.',
    '- Bards should now gain singing skill when singing and should no longer gain skill in an instrument when they are not using one.',
    '- The chance to critical with the use of all levels of the Alternate Advancement abilities Spell Casting Fury and Spell Casting Fury Mastery has been increased.',
    "- We've also added a few more messages to indicate when spells can't affect their targets, these mostly concern pets.",
])
TEXT_2002_05_09_1 = CR.join([
    'Cleanup Patch:',
    '',
    "We're sorry to have to patch again so soon, but there are some issues that we felt should be taken care of right away.",
    '',
    "- Fixed NPC's multi spawning in Grimling Forest.",
    '- Fixed a spawning issue related to the Coldain 10th Ring War.',
    '- Fixed assorted issues with several other zones.',
    "- Fixed a bug that made archery work like Innoruuk's own machine gun.",
    '- Fixed the Petrifier Cockatrice name truncation in Dreadlands.',
    "- Fixed Innoruuk's Chosen name truncation in the Plane of Hate.",
    '- Fixed a memory leak in the animation player.',
    "- Tavee's shoulders effect has been changed to specifically exclude affecting the duration of the Donal's Chestplate timer effect.",
    "- Naki's rings now report the altered casting time properly.",
    "- Most NPCs in the world will now return items that they don't care about. Summoned pets can still be handed anything you like.",
    '- Fixed a bug that was causing GMs to be incomprehensible to players if they did not share a common language on Firiona Vie.',
    '- Fixed a bug that was preventing players from being able to turn off /roleplay on Firiona Vie.',
    '- Fixed a bug that was causing bard song modifiers (such as Instrument/Singing Mastery and Puretone) to break if the combined bonuses went too high.',
    '- Fixed a bug that was causing some quests to think they required a higher faction than they actually did.',
    '- A quest for a new high level Druid spell is now live. (requires Luclin)',
    '- Addressed a balance issue with high end Magician and Necromancer pets by improving them. (Half of this change went live last night but was missed in the previous patch message.)',
    '- Improved many rewards in an overall rebalancing effort of many Luclin encounters. (This went live last night but was missed in the previous patch message.)',
    '- Made stacking changes to allow more spells to stack with Dance of the Blades.',
    '',
    'News arrives from Freeport:',
    '',
    'The streets of Freeport have been overtaken by greed and turmoil. The conflict between the Dismal Rage and the law-abiding citizens of Freeport has reached a boiling point. New heroes have been called on to aid both sides in the constant power struggle of this city. Numerous guildmasters have advanced the training that is given to all those brave enough to rise from Freeport, either for good or for evil. The Commonlands have also started to see strange new individuals and even stranger creatures. There is also word that the Deathfist Orcs have begun to stockpile supplies for an unknown reason. Citizens knowing the nature of the Deathfist Orcs are preparing themselves for anything.',
    '',
    "Late arriving news from Ak'Anon:",
    '',
    "It has not been long since two wayward gnomes returned to their home city of Ak'Anon, one empowered with gifts of a Paladin of Brell and the other wielding the dark knowledge of a Shadowknight of Bertoxxulous. Already pupils have flocked to the chapel of the Deep Muses and the mines of the Dark Reflection to learn the secrets and skills these opposing masters possess. Led by their new champions of Brell, the Deep Muses, Gem Cutters, and Eldritch Collective have begun a campaign to exterminate the Dark Reflection from the mines of Ak'Anon and their cherished homeland, the Steamfont Mountains.",
])
TEXT_2002_06_05_1 = CR.join([
    'Acrylia Caverns:',
    '',
    "- The Chieftain has gone on a vacation. We're retuning this encounter, and beg your indulgence while we work on it.",
    '',
    'Spells:',
    '',
    '- Fixed magician summoned focus earrings.',
    '- Characters on horses are no longer immune to Ignite Bones.',
    '- The Shadowbond series of spells can no longer be dispelled by the Necromancer.',
    "- Nature's melody and Song of the Deep Seas should now stack with Dance of the Blades.",
    '',
    'Items:',
    '',
    "- Added 'focus' effects to over 150 existing items.",
    "- Mischievous Chainmail armor is now Dwarf wearable (for those lil Bristlebane worshipin' dorf rogues).",
    '- Changed several of the new cultural chain skirts from Leg slot to Waist slot.',
    "- Keys for Veeshan's Peak, Sleeper's Tomb, Vex Thal are now no-drop on the Firiona Vie server.",
    '- The key to the Plane of Air should now disappear when the character leaves the plane.',
    '- Fixed Sifaye, Owlbear Feather, Grimling fang and Rockhopper talon darts to use the Throwing skill rather than the Archery skill.',
    '- Added a 4 second casting time to Golem Metal Wand.',
    '- Added a 3 second casting time on Egg Shaped Pumice.',
    '- Added a 4 second casting time to Oil of Fennin Ro.',
    '- The effect from Hammer of the Sun (Dawncall) now has a longer range.',
    "- Fixed it so you can't fire fishing grubs with a bow (we know this had a lot of you worried...).",
    '- Smithed Acrylia Chain and Plate armors are now magical.',
    '',
    'NPCs:',
    '',
    '- NPC casters should be a little bit smarter now. They will choose their spells a little more carefully.',
    '',
    'Quests:',
    '',
    '- Arbogast and Miller should be responding properly now.',
    "- Sir Lucan's skeleton should be available again.",
    '- Fixed spawns in the Grey for Beastlord Epic.',
    '- The Neriak Initiate Breastplate recipe should now work.',
    '- Freeport Monk Guild Master Klom Jyson should be responding now.',
    '- Made several adjustments that should fix issues with the 10th ring war.',
    '',
    'Tradeskills:',
    '',
    '- Made some changes to the General Blacksmithing difficulties to make the progression in this trade skill more logical and to allow for more variety in that path.',
    '- Added more than 200 smithing recipes.',
    '- Enchanted Clay is now stackable.',
    '- Sheet of Fiery Metal, Essence of Fire, Imp Blood, and Fiery Temper are now stackable.',
    '- Enchanted HQ Ore can now be worked into rings, jointing, sheets, bricks, and blocks in a standard forge.',
    '',
    'Pet Changes:',
    '',
    "With this patch we've made some rather sweeping changes to the way pets work.",
    '',
    '- Pets will not attack mesmerized creatures. Pets basically treat mesmerized NPCs as if they were dead.',
    '- Pets are neutral to NPCs. Monsters will not attack pets first unless the pet is being aggressive to something.',
    '- Pets take 75% of the experience from a creature if no player does damage to that creature.',
    '- Pets take ZERO experience from a creature unless no player does damage to that creature.',
    '- The exception to the above rule is Dire Charmed pets, which will take a share of the experience scaled by the amount of damage they do. In most situations (with an active party, for example) the Dire Charmed pet will not take experience. Like all pets, they will take 75% of the experience if no PC does damage to the target. As long as a player does damage to a creature, a Dire Charmed pet will never take more experience than it used to.',
    '- Charmed NPCs will now respond to the /pet report health command.',
    '- /pet sit down command should now work on charmed NPCs.',
    '- Fixed a bug that was preventing reclaim energy from working on Magician Epic pets.',
    '',
    'Miscellaneous:',
    '',
    '- Fixed a bug that was causing a person that logs out with "damage shields: OFF" to be unable to see damage shield even when they turned them back on.',
    '- Fixed a problem that was causing crashes when /following someone on a horse if they went out of range.',
    '- Fixed a bug that prevented targeting an invisible NPC from horseback, even with See Invisible.',
])
TEXT_2002_06_05_2 = CR.join([
    'Emergency Patch:',
    '',
    '- Fixed the zone between Iceclad and Eastern Wastes.',
    '- Fixed the firepot room in Timorous Deep.',
    '- Updated a handful of zones to fix a problem with NPCs spawning in the wrong place.',
    "- Fixed the graphics cache issue that was causing characters' inventories to appear with the wrong item icons.",
    '- The petition queue is now working as it should be. (The delays some of you might have experienced with your petitions this morning should be reduced dramatically.)',
    '',
    'We are aware of the following items, but are not able to fix them at this time:',
    '',
    '- The skiff is broken in Erudin.',
    "- Corpse resurrection timers aren't decrementing while people are offline.",
    '',
    'Previous Patch Update:',
    '',
    'We fixed these items in the original patch, but forgot to mention them.',
    '',
    '- Familiar Link Death issues.',
    '- Moving traps.',
    '',
    "We're sorry for the downtime. Thanks for your patience.",
])
TEXT_2002_07_31_1 = CR.join([
    'We apologize for updating the servers on such short notice. As a bonus, /hitsmode functionality is now available in the new UI. Please check out the context (right-click) menus from New UI Chat windows. Hopefully this version is somewhat easier to understand.',
    '',
    'General Enhancements and Tweaks:',
    '',
    '- NPC and PC names display settings should be saved between sessions.',
    '- Bazaar Search Window is now resizable.',
    '- Disabled Begging and Stealing in the Bazaar.',
    '- The New UI Train window no longer cuts off any skill names for INT casters.',
])
TEXT_2002_09_06_1 = CR.join([
    'Experience Balancing:',
    '',
    'The combination of the NPC experience changes and the post-50 "penalty level" rebalancing at once had a stronger effect than we anticipated.',
    '',
    "We've altered a few of the changes to more accurately reflect our intent.",
    '',
    '- The intent is to promote grouping, not to inflict a harsh nerf on our more casual players who frequently do not have the time to invest in finding and forming a group.',
    '- However, we do not believe that going solo should be the single most optimal way to gain experience in EverQuest, which is what it had become prior to these changes.',
    '',
    "That said, we'd like to take a moment and explain what happened.",
    '',
    'On "Penalty Level" Rebalancing (Levels 51, 54, and 59):',
    '',
    '- Many people saw much smaller experience gains at level 60. This was due to the "penalty level" rebalancing effect more than anything that was done to NPC experience values.',
    '- In the previous patch, Level 60 became a full level, when it had been half a half level the day before.',
    '- "Penalty levels" have once again been rebalanced such that level 60 is much closer to the half level that it was before, and experience was instead redistributed throughout the earlier levels.',
    '- The penalty effect is still mostly mitigated, however the distribution should be more fair to those who are already level 60, yet do not have a full bar in that level.',
    '',
    'On Grouping and Soloing:',
    '',
    '- From the point of view of a level 60 character, a steady stream of level 45 NPCs represented the single best advancement in EverQuest, when the score is kept in "Experience Per Hour."',
    '- With the advent of Luclin Alternate Abilities, nearly every sufficiently advanced level 60 could eventually and easily solo these "optimal" NPCs, and benefit more than they could in any type of grouping.',
    '- We understand that forming a group, travelling to your destination, and other inconveniences have an effect on progression.',
    "- With that in mind, we've undone the penalties for killing low blue NPCs, and instead added an additional group bonus to those who fight NPCs that are reasonably close to the group's level.",
    '- The idea is that people should be willing to take risks, fighting the hardest NPCs that they possibly can, to reap the best rewards in EverQuest, as opposed to the blue NPCs that represent the lowest risk.',
    '- For both groups and soloists, we strongly recommend trying out harder overall zones and the more difficult areas of zones that you might already be used to.',
    "- We're confident that you're going to find that the additional risk pays off *extremely* well.",
    '',
    'Resistance Balancing:',
    '',
    'Resistances have been altered in PvP to bring the game back into more of a balance. Please do remember, however; In both PvP and PvE, resist gear above 100 will still remain important. We thank you for your feedback. Please do continue let us know how the next round feels on a larger scale.',
])
TEXT_2002_10_31_1 = CR.join([
    'Patch:',
    '',
    '- Fixed a bug that was causing people to crash when certain text was sent.',
    '- Spell drops were updated in the first two tier Planes of Power zones.',
    '- Classes with 61+ level spells from other expansions will find they no longer receive these spells as rewards for turning in scrolls in the Plane of Knowledge. Spells that can be purchased will no longer be given as rewards either.',
    "- Updated several spells that classes should have been able to use but couldn't. Also removed a few no rent and no drop flags from some spells.",
    '- Anizok Maximizing Device and Anizok Minimizing Device can now be recharged via class-6 manabattery.',
    '- Anizok Gauze Press changed to have 20 charges, rechargeable via class-1 manabattery.',
    '- Addressed issues with Thelin Poxbourne hedge maze event.',
    '- The combination for Greasy Diamond of Innovation has been fixed.',
    '- If you helped Grimror and are uncertain what to do next you may glean some knowledge through Identify.',
    '- Technique of Master Wu should no longer give a "You can\'t hit them from here" message when using flying kick or eagle strike.',
    '- Wembly in the Plane of Storms should be more willing to talk to people.',
    "- Also note, the volume of information in the Bazaar window has increased with the new search feature added on the 25th. If you can't see the FIND button, you can stretch the window by clicking and dragging the lower right corner of the window.",
])
TEXT_2002_11_15_1 = CR.join([
    'Planes of Power Zones Updated:',
    '',
    '- The Ring of Torden should now function properly this time.',
    "- If you were looking for Grenic's compatriots it may be worth your while to check places you have already looked.",
])
TEXT_2002_11_19_1 = CR.join([
    'Spells:',
    '',
    '- Affliction Efficiency should now work on Damage over Time spells of level 61 and greater.',
    '- Imbue Disease should be scribeable by Shaman at level 63.',
    '- Corrected the range on some Planes of Power group spells so they will affect the group, not just the caster.',
    "- Corrected the animation for Katta's Song of Sword Dancing.",
    '- Corrected the animation for Spirit of Eagle.',
    '- Increased the affect radius of Radiant Cure so that it will affect group members.',
    "- Changed the method of obtaining the Planes of Power 'imbue' spells. Speak with the fellow that gave them to you before for more information.",
    '- Fixed a bug where casting Levant while on a horse could cause crashes.',
    '- Fixed a problem that was preventing pet owners from controlling their regular pets if they had a Wake the Dead pet in use.',
    '- Fixed a bug that caused characters to summon corpses with similar names rather than the intended corpse.',
    '- Fixed a bug with Unswerving Hammer of Faith and Flaming Sword of Xuzl that prevented them from disappearing when they should.',
    '- Temporarily removed the Scarecrow Change Form component from Nights Dark Terror to correct a faction issue. The Scarecrow form change will be reinstated in the near future.',
    '- Fixed the spell gem colors for some Area of Effect spells.',
    '- Corrected more issues with spell turn-ins. You should no longer get vendor sold spells, and all the spells you get should be at the appropriate level.',
    '',
    'Items:',
    '',
    '- Removed the level casting restriction from Necrotic Divining Device.',
    '- Fungus Covered Scale Tunic is now Magic.',
    '- Removed the "Pending Lore" tag from the Shralok Pack. There is no current plan to make this into a lore item.',
    '',
    'Alternate Advancement:',
    '',
    '- Corrected the description for Host of Elements.',
    '',
    'Tradeskills:',
    '',
    '- Fixed the invisible forge in Felwithe.',
    '- Added Collapsing Fletching, and Collapsing Mortar and Pestle. Added recipe books for them.',
    '- Added Vah Shir Spirit Stone recipe. Check existing recipe note for information.',
    '- Added a few forges to Crystal Caverns in Frostone.',
    '- Added the Ignore Trivial Loot flag to several temper components for the Firiona Vie server.',
    '- Removed the Lore tag from the crafted planar steins.',
    '- Added a level limit and recommended level to some Planes of Power jewel crafted items.',
    '- Saltwater Seaweed is now tradable.',
    '- Paladin and Shadowknight gnomes should now be able to gain skill above 200 in tinkering.',
    '- Attempting to create planar sheets of metal will no longer destroy the Tanaan Smithing Hammer.',
    "- Stacked items can't be combined in a container, they must be separated.",
    '',
    'User Interface:',
    '',
    '- Fixed an issue in the interface with the size of the last columns in windows.',
    '- /w all guild will now display all of your guild members.',
    '- Made it so it is much easier to trade items to a player on a horse.',
    '- Added new column to Bazaar Search Window that will display stat numbers if you choose to sort by a stat.',
    '- /doability 1 should work again.',
    '- Increased the size of raids to 72 members.',
    '- Increased the amount of experience given to the raid for most raid groups.',
    '',
    'Music Player:',
    '',
    '- The Music Player is now available on the Live servers. Alt-K opens the player. Using it should be relatively self-explanatory.',
    '',
    'Miscellaneous:',
    '',
    '- Fixed a couple of broken teleporters in Paineel.',
    '- The Missionaries should be back on Sullon Zek.',
    "- Fixed a bug with NPCs' ability to mitigate slow.",
    '- Fixed an odd bug with enraging NPCs that could cause zones to crash.',
    '- Characters no longer consume food or get the food and drink messages when in trader mode.',
    '- Small races should now be able to get out of the pool in Shadowhaven.',
    "- Your box of Souls should now be returned to you when you are collecting souls. For those of you whose Box of Souls ended up stick in a Soul Orb, combining your Orb inside a Collector's Box from Curator Merri should yield your Box of Souls as well as your Soul Orb.",
    '',
    'Interface Files Changed:',
    '',
    '- EQUI.xml',
    '- EQUI_FileSelectionWnd.xml',
    '- EQUI_BazaarSearchWnd.xml',
    '- EQUI_MusicPlayerWnd.xml',
    '',
    'New Labels and Gauges:',
    '',
    '- New Gauge type (22) = Current Song Progress. Will show the progress through the currently playing MP3.',
    '- New Label types (75-79):',
    '  - 75 = Current Song Name',
    '  - 76 = Current Song Duration Minutes Value',
    '  - 77 = Current Song Duration Seconds Value (2 digits always)',
    '  - 78 = Current Song Position Minutes Value',
    '  - 79 = Current Song Position Seconds Value (2 digits always)',
    '',
    'By Winged Messenger:',
    '',
    "A lone messenger streaks across the rocky roads of the mighty Wakening Lands, an urgent message kept safely within his talons. Dire news he brings to his master, the Lord Yelinak; there is much turmoil in wake of the prismatic's release, and he must inform the ancient dragon of the weary times to come. As he rushes past the lumbering trees on all sides of him, he harks back to a more peaceful time. Certainly the brow of his mighty Lord showed less strain, less agitation, though not much. He had always thought that the prismatic's release would surely be more problematic than anything else he could imagine. He now knew that there was much more at stake than ever before, and that the Shrine would need to be on its guard.",
    '',
    "As he came to the entrance of the Shrine, he tensed for a moment, hoping that this dire news wouldn't end the life that he and his kin had known for so long. Yet he feared that nothing could stop that change, for the might of the Kin would be tested in the coming times, and there would surely be dangers he had yet to see. He made his way through the corridors up to his master's chambers. As he came closer, he noticed new members of the Kin he had never before seen. As large as his Lord, they spoke quietly amongst themselves and with Yelinak himself. He was unnerved by this startling addition to the Shrine, but felt that it was likely necessary. Perhaps his Lord had already heard the news and had already begun making plans. Either way, it was his duty to inform Yelinak of the recent events; the Giants would know no struggle like that which the Shrine would give them.",
    '',
    'He walked towards Lord Yelinak, majestic in his appearance yet with a certain calming aura about him. He cleared his throat and began, "M\'lord Yelinak, I bring news from the East..."',
])
TEXT_2002_11_22_1 = CR.join([
    'Planes of Power Zones Updated:',
    '',
    'Changes affecting the Planes of Power storyline:',
    '',
    '- You will now earn credit for your accomplishments in Drunder regardless of content that you have completed.',
    '- There were places where you could progress through the storyline without knowing why, these have been corrected. If you find there was someplace you could once go but no longer can, be sure to speak to those who have been your guides thus far.',
])
TEXT_2002_11_23_1 = CR.join([
    'Planes of Power Zones Updated:',
    '',
    '- The zone in point into the Plane of Tactics from the Plane of Tranquility has been moved to a safer location.',
])
TEXT_2002_11_26_1 = CR.join([
    'Planes of Power Zones Updated:',
    '',
    '- The Plane of Tranquility was brought down to address the zone in point issue from November 23rd.',
])
TEXT_2002_12_04_1 = CR.join([
    'Zones:',
    '',
    '- Updated the sage quests in the Plane of Knowledge.',
    '- Addressed several bugs with the Rallos Zek encounter.',
    "- Vallon Zek's script should now work correctly.",
    '',
    'Spells:',
    '',
    '- Fixed a bug with lull and harmony type spells that could cause zone-wide agro.',
    '- Reduced the fizzle rate on Beastlord spells to match that of all other hybrid classes.',
    '- Fixed a bug that was allowing some charmed NPCs to break mez.',
    '- Blinding spells will now affect characters on horseback.',
    '- Spells that automatically target your pet will now work (on your regular pet) when you have a Servant of Ro.',
    '- You should be able to heal and buff your regular pet when using Host of Elements or Wake the Dead.',
    '- Eldritch rune should now absorb more damage.',
    '- The last patch changes to Mental Corruption made it too powerful for a level 52 spell. The damage has been toned down, and the mana recourse has been changed to scale from level 52 to 60.',
    '',
    'Music Player:',
    '',
    '- Typing /mp3 with no arguments will now bring up the Music Player.',
    '- When saving play lists, the player will automatically remove any extension on the filename entered and replace it with .m3u. Since only files with the .m3u extension can be loaded as playlists by the Music Player, this should remove some "can\'t load a list I just saved" issues.',
    '',
    'Miscellaneous:',
    '',
    'If you are working to explore Planes of Power without progressing through the storyline, you may find that the alternate methods to enter some zones now goes a little bit faster.',
])
TEXT_2002_12_05_1 = CR.join([
    'Spells:',
    '',
    '- Fixed a bug with the spell Mental Corruption that was causing PCs to gain more mana back than was intended.',
    '',
    'Miscellaneous:',
    '',
    '- Negative faction hits with the RyGorr Clan Snow Orcs will no longer decrease your faction standing with the Citizens of Froststone.',
])
TEXT_2002_12_12_1 = CR.join([
    'Spells:',
    '',
    '- Fixed a number of inconsistencies with Bard song messages. Thanks to the players that submitted the comprehensive list of oddities.',
    '- Mind Wrack should no longer overwrite Force Shield or the Wizard Epic effect.',
    '- Splurt should now stack better with most Damage over Time spells.',
    '- Infectious Cloud should no longer overwrite Demi-Lich.',
    '- Despair should no longer overwrite Yaulp V.',
    '- Several spell particle effects should appear correctly on the target now.',
    '- Several Bard songs have had their animations corrected.',
    '- Grim Aura should no longer overwrite the Spiritual Brawn series.',
    "- Riftwind's Protection should no longer overwrite the Augmentation series.",
    '- Added new particle effects to the Gnomish Firework spells.',
    '- The Psalm series of bard songs should no longer be overwritten by Elemental Chorus or Purifying Chorus. Additionally, Psalm of Veeshan should overwrite all other lower level Psalms.',
    "- Searing Flames' fire debuff has been reduced in power, but it should stack with most other debuffs now.",
    '- The Malo line should no longer overwrite the druid circle series of spells.',
    '',
    'Items:',
    '',
    '- Shield of the Immaculate now has a 1 second casting time.',
    "- Anizok's Gauze Press should now summon 20 bandages regardless of your level.",
    '',
    'Miscellaneous:',
    '',
    '- Aten Ha Ra now draws strength from her allies. It may be unwise to attempt to defeat her without first killing them.',
    '- Removed most of the negative stat effects from the Shaman made potions. This should make them more useful and allow them to stack better with other magic.',
    '- Added a few more keys to the player key ring for convenience.',
    '- Water needed to make a Box of Souls no longer needs to be either Sacred or Holy.',
])
BALDIO = 'http://www.tski.co.jp/baldio/patch/{}.html'
P99 = ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes')
DOLALIN = ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt')

# slug: (fields, tags, [(name, url, language, posted, note)])
MESSAGES = {
    '2000-05-12-1': ({
        'title': 'May 12, 2000',
        'header': 'MAY 12, 2000',
        'patch_date': datetime.datetime(2000, 5, 12, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'patch',
        'expansion': 'kunark',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_05_12_1,
        'body_markdown': TEXT_2000_05_12_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found. The Project 1999 wiki and Dolalin's eq-archives took it from Baldio.",
    }, ['content'], [
        ('Baldio', BALDIO.format('20000512'), '', '', ''),
        (*P99, '', '', 'Took it from Baldio, as its note says.'),
        (*DOLALIN, '', '', 'Took it from Baldio, as its note says.'),
    ]),
    '2000-08-16-2': ({
        'title': 'August 16, 2000',
        'header': 'AUGUST 17, 2000',
        'patch_date': datetime.datetime(2000, 8, 16, 7, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2000,
        'patch_type': 'patch',
        'expansion': 'kunark',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_08_16_2,
        'body_markdown': TEXT_2000_08_16_2,
        'source_notes': 'A fuller copy of the August 16, 2000 message, which it says it replaces: "This patch message is a replacement for the one posted earlier". It is dated August 16, the day of that message, since it was posted the same day ("earlier today"). Baldio, a Japanese site, has the earliest copy found and dates both August 17; the Project 1999 wiki and Dolalin\'s eq-archives took it from Baldio with that date.',
    }, ['ui', 'items', 'spells'], [
        ('Baldio', BALDIO.format('20000817b'), '', '', ''),
        (*P99, '', '', 'Took it from Baldio, as its note says.'),
        (*DOLALIN, '', '', 'Took it from Baldio, as its note says.'),
    ]),
    '2000-08-24-1': ({
        'title': 'August 24, 2000',
        'header': 'VOICE SUPPORT, AUGUST 24, 2000',
        'patch_date': datetime.datetime(2000, 8, 24, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'kunark',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_08_24_1,
        'body_markdown': TEXT_2000_08_24_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['ui'], [
        ('Baldio', BALDIO.format('20000824'), '', '', ''),
        (*P99, '', '', ''),
    ]),
    '2000-08-31-1': ({
        'title': 'August 31, 2000',
        'header': 'ILLUSIONS EXPLAINED, AUGUST 31, 2000',
        'patch_date': datetime.datetime(2000, 8, 31, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'kunark',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_08_31_1,
        'body_markdown': TEXT_2000_08_31_1,
        'source_notes': "Answers to players' questions about enchanter illusions. Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['class_changes', 'spells'], [
        ('Baldio', BALDIO.format('20000831'), '', '', ''),
        (*P99, '', '', ''),
    ]),
    '2000-12-05-1': ({
        'title': 'December 5, 2000',
        'header': 'DECEMBER 5, 2000',
        'patch_date': datetime.datetime(2000, 12, 5, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'patch',
        'expansion': 'velious',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_12_05_1,
        'body_markdown': TEXT_2000_12_05_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['bugfix', 'ui'], [
        ('Baldio', BALDIO.format('20001205'), '', '', ''),
        (*P99, '', '', ''),
    ]),
    '2001-02-02-1': ({
        'title': 'February 2, 2001',
        'header': 'FEBRUARY 2, 2001',
        'patch_date': datetime.datetime(2001, 2, 2, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2001,
        'patch_type': 'patch',
        'expansion': 'velious',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2001_02_02_1,
        'body_markdown': TEXT_2001_02_02_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['zones'], [
        ('Baldio', BALDIO.format('20010202'), '', '', ''),
        (*P99, '', '', ''),
    ]),
    '2001-03-30-1': ({
        'title': 'March 30, 2001',
        'header': 'MARCH 30, 2001',
        'patch_date': datetime.datetime(2001, 3, 30, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2001,
        'patch_type': 'patch',
        'expansion': 'velious',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2001_03_30_1,
        'body_markdown': TEXT_2001_03_30_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['bugfix'], [
        ('Baldio', BALDIO.format('20010330'), '', '', ''),
        (*P99, '', '', ''),
    ]),
    '2002-01-10-1': ({
        'title': 'January 10, 2002',
        'header': 'JANUARY 10, 2002',
        'patch_date': datetime.datetime(2002, 1, 10, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'luclin',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_01_10_1,
        'body_markdown': TEXT_2002_01_10_1,
        'source_notes': "Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['bugfix', 'spells', 'class_changes'], [
        ('Baldio', BALDIO.format('20020110'), '', '', ''),
    ]),
    '2002-05-09-1': ({
        'title': 'May 9, 2002',
        'header': 'MAY 9, 2002',
        'patch_date': datetime.datetime(2002, 5, 9, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'luclin',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_05_09_1,
        'body_markdown': TEXT_2002_05_09_1,
        'source_notes': 'Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio\'s dates are sometimes a day after other archives\': it dates the site\'s August 16 and September 12, 2000 and April 23, 2002 messages a day later. Dolalin\'s eq-archives gives the same date, as the date of the Usenet post it found the text in, with a question mark. The message says some of its changes "went live last night but was missed in the previous patch message".',
    }, ['bugfix', 'spells', 'items', 'zones', 'content'], [
        ('Baldio', BALDIO.format('20020509'), '', '', ''),
        (*DOLALIN, '', '', 'Dated "May 9, 2002?  Usenet post was that date".'),
    ]),
    '2002-06-05-1': ({
        'title': 'June 5, 2002',
        'header': 'JUNE 5, 2002',
        'patch_date': datetime.datetime(2002, 6, 5, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'luclin',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_06_05_1,
        'body_markdown': TEXT_2002_06_05_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['spells', 'items', 'tradeskills', 'class_changes', 'bugfix'], [
        ('Baldio', BALDIO.format('20020605a'), '', '', ''),
        (*DOLALIN, '', '', ''),
    ]),
    '2002-06-05-2': ({
        'title': 'June 5, 2002 (2)',
        'header': 'JUNE 5, 2002',
        'patch_date': datetime.datetime(2002, 6, 5, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 2,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'luclin',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_06_05_2,
        'body_markdown': TEXT_2002_06_05_2,
        'source_notes': "The emergency patch after the June 5, 2002 patch. Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['bugfix', 'zones'], [
        ('Baldio', BALDIO.format('20020605b'), '', '', ''),
    ]),
    '2002-07-31-1': ({
        'title': 'July 31, 2002',
        'header': 'JULY 31, 2002',
        'patch_date': datetime.datetime(2002, 7, 31, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'luclin',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_07_31_1,
        'body_markdown': TEXT_2002_07_31_1,
        'source_notes': 'Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio\'s dates are sometimes a day after other archives\': it dates the site\'s August 16 and September 12, 2000 and April 23, 2002 messages a day later. Baldio\'s page has a smiley image after "somewhat easier to understand."',
    }, ['ui'], [
        ('Baldio', BALDIO.format('20020731'), '', '', ''),
    ]),
    '2002-09-06-1': ({
        'title': 'September 6, 2002',
        'header': 'SEPTEMBER 6, 2002',
        'patch_date': datetime.datetime(2002, 9, 6, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'luclin',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_09_06_1,
        'body_markdown': TEXT_2002_09_06_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later. Dolalin's eq-archives gives the same day, at 3:00 am.",
    }, ['class_changes', 'pvp'], [
        ('Baldio', BALDIO.format('20020906'), '', '', ''),
        (*DOLALIN, '', '', 'Dated "September 6, 2002 3:00 am".'),
    ]),
    '2002-10-31-1': ({
        'title': 'October 31, 2002',
        'header': 'OCTOBER 31, 2002',
        'patch_date': datetime.datetime(2002, 10, 31, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_10_31_1,
        'body_markdown': TEXT_2002_10_31_1,
        'source_notes': "Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['bugfix', 'spells', 'items', 'tradeskills', 'ui'], [
        ('Baldio', BALDIO.format('20021031'), '', '', ''),
    ]),
    '2002-11-15-1': ({
        'title': 'November 15, 2002',
        'header': 'NOVEMBER 15, 2002',
        'patch_date': datetime.datetime(2002, 11, 15, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_11_15_1,
        'body_markdown': TEXT_2002_11_15_1,
        'source_notes': "Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['zones', 'content'], [
        ('Baldio', BALDIO.format('20021115'), '', '', ''),
    ]),
    '2002-11-19-1': ({
        'title': 'November 19, 2002',
        'header': 'NOVEMBER 19, 2002',
        'patch_date': datetime.datetime(2002, 11, 19, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_11_19_1,
        'body_markdown': TEXT_2002_11_19_1,
        'source_notes': "Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['spells', 'items', 'tradeskills', 'ui', 'bugfix', 'content'], [
        ('Baldio', BALDIO.format('20021119'), '', '', ''),
    ]),
    '2002-11-22-1': ({
        'title': 'November 22, 2002',
        'header': 'NOVEMBER 22, 2002',
        'patch_date': datetime.datetime(2002, 11, 22, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_11_22_1,
        'body_markdown': TEXT_2002_11_22_1,
        'source_notes': "Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['zones', 'content'], [
        ('Baldio', BALDIO.format('20021122'), '', '', ''),
    ]),
    '2002-11-23-1': ({
        'title': 'November 23, 2002',
        'header': 'NOVEMBER 23, 2002',
        'patch_date': datetime.datetime(2002, 11, 23, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_11_23_1,
        'body_markdown': TEXT_2002_11_23_1,
        'source_notes': "Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['zones'], [
        ('Baldio', BALDIO.format('20021123'), '', '', ''),
    ]),
    '2002-11-26-1': ({
        'title': 'November 26, 2002',
        'header': 'NOVEMBER 26, 2002',
        'patch_date': datetime.datetime(2002, 11, 26, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_11_26_1,
        'body_markdown': TEXT_2002_11_26_1,
        'source_notes': "Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['zones', 'server'], [
        ('Baldio', BALDIO.format('20021126'), '', '', ''),
    ]),
    '2002-12-04-1': ({
        'title': 'December 4, 2002',
        'header': 'DECEMBER 4, 2002',
        'patch_date': datetime.datetime(2002, 12, 4, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_12_04_1,
        'body_markdown': TEXT_2002_12_04_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later. Dolalin's eq-archives gives the same day, at 3:00 am.",
    }, ['zones', 'spells', 'ui', 'bugfix'], [
        ('Baldio', BALDIO.format('20021204'), '', '', ''),
        (*DOLALIN, '', '', 'Dated "December 4, 2002 3:00 am".'),
    ]),
    '2002-12-05-1': ({
        'title': 'December 5, 2002',
        'header': 'DECEMBER 5, 2002',
        'patch_date': datetime.datetime(2002, 12, 5, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_12_05_1,
        'body_markdown': TEXT_2002_12_05_1,
        'source_notes': "Baldio, a Japanese site, has the only copy found. It is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later.",
    }, ['spells', 'bugfix'], [
        ('Baldio', BALDIO.format('20021205'), '', '', ''),
    ]),
    '2002-12-12-1': ({
        'title': 'December 12, 2002',
        'header': 'DECEMBER 12, 2002',
        'patch_date': datetime.datetime(2002, 12, 12, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2002,
        'patch_type': 'patch',
        'expansion': 'pop',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2002_12_12_1,
        'body_markdown': TEXT_2002_12_12_1,
        'source_notes': "Baldio, a Japanese site, has the earliest copy found, and it is dated as Baldio dates it. Baldio's dates are sometimes a day after other archives': it dates the site's August 16 and September 12, 2000 and April 23, 2002 messages a day later. Dolalin's eq-archives gives the same day, at 3:00 am.",
    }, ['spells', 'items', 'bugfix'], [
        ('Baldio', BALDIO.format('20021212'), '', '', ''),
        (*DOLALIN, '', '', 'Dated "December 12, 2002 3:00 am".'),
    ]),
}

# The replacement message is another version of the one it replaces; Baldio dates it August 17
VARIANT_OF = {'2000-08-16-2': '2000-08-16-1'}
DATE_CLAIMS = {
    '2000-08-16-2': (datetime.date(2000, 8, 17), 'Baldio', BALDIO.format('20000817b'),
                     'Baldio, a Japanese site, dates it and the message it replaces August 17. The Project 1999 wiki '
                     "and Dolalin's eq-archives took that date from Baldio."),
}

# Messages already on the site that Baldio has too: (slug, Baldio page, the date Baldio gives)
COPIES = [
    ('2000-09-12-1', '20000913', datetime.date(2000, 9, 13)),
    ('2002-04-23-1', '20020424', datetime.date(2002, 4, 24)),
]
COPY_NOTE = "Baldio, a Japanese site, dates it a day after Allakhazam's date."

MISSING = [
    {'date': datetime.date(2000, 5, 12), 'description': 'Newbie guards', 'source_name': 'Baldio',
     'source_url': 'http://www.tski.co.jp/baldio/patch/20000512.html', 'translated_from': '', 'note': ''},
    {'date': datetime.date(2002, 5, 9), 'description': 'Cleanup patch', 'source_name': "Dolalin's eq-archives",
     'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', 'translated_from': '', 'note': 'The date may not be exact: eq-archives gives it as the date of the Usenet post the text was found in.'},
    {'date': datetime.date(2002, 6, 5), 'description': 'Patch', 'source_name': "Dolalin's eq-archives",
     'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', 'translated_from': '', 'note': ''},
    {'date': datetime.date(2002, 9, 6), 'description': 'Patch', 'source_name': "Dolalin's eq-archives",
     'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', 'translated_from': '', 'note': ''},
    {'date': datetime.date(2002, 12, 4), 'description': 'Patch', 'source_name': "Dolalin's eq-archives",
     'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', 'translated_from': '', 'note': ''},
    {'date': datetime.date(2002, 12, 12), 'description': 'Patch', 'source_name': "Dolalin's eq-archives",
     'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', 'translated_from': '', 'note': ''},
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
    if PatchMessage.objects.filter(patch_date=fields['patch_date'],
                                   patch_number_this_date=fields['patch_number_this_date']).exists():
        raise RuntimeError(f"another message has {slug}'s date and number")
    message = PatchMessage.objects.create(slug=slug, **fields)
    message.tags.set(PatchTag.objects.filter(slug__in=tags))
    PatchSource.objects.bulk_create(
        PatchSource(patch_message=message, position=i, name=name, url=url, translated_from=language,
                    posted=posted, note=note)
        for i, (name, url, language, posted, note) in enumerate(sources))
    return message


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for slug, (fields, tags, sources) in MESSAGES.items():
        message = _create(apps, slug, fields, tags, sources)
        if message is None:
            continue
        if slug in VARIANT_OF:
            message.variant_of = PatchMessage.objects.get(slug=VARIANT_OF[slug])
            message.save(update_fields=['variant_of'])
        if slug in DATE_CLAIMS:
            date, name, url, note = DATE_CLAIMS[slug]
            PatchDateClaim.objects.create(patch_message=message, claimed_date=date, source_name=name,
                                          source_url=url, note=note)
    for slug, baldio_page, date in COPIES:
        message = PatchMessage.objects.filter(slug=slug).first()
        url = BALDIO.format(baldio_page)
        if message is None or message.sources.filter(url=url).exists():
            continue
        # After the credited source, as on the August 16, 2000 message
        for source in message.sources.filter(position__gte=1).order_by('-position'):
            source.position += 1
            source.save(update_fields=['position'])
        PatchSource.objects.create(patch_message=message, position=1, name='Baldio', url=url)
        PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=date, source_name='Baldio',
                                             defaults={'source_url': url, 'note': COPY_NOTE})
    for entry in MISSING:
        KnownMissingMessage.objects.filter(date=entry['date'], description=entry['description']).delete()


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for entry in MISSING:
        KnownMissingMessage.objects.get_or_create(date=entry['date'], description=entry['description'],
                                                  defaults=entry)
    for slug, baldio_page, date in COPIES:
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None:
            continue
        url = BALDIO.format(baldio_page)
        PatchDateClaim.objects.filter(patch_message=message, source_name='Baldio', claimed_date=date,
                                      source_url=url).delete()
        removed = message.sources.filter(url=url, name='Baldio').first()
        if removed is None:
            continue
        position = removed.position
        removed.delete()
        for source in message.sources.filter(position__gt=position).order_by('position'):
            source.position -= 1
            source.save(update_fields=['position'])
    for slug, (fields, tags, sources) in MESSAGES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is not None and fingerprint(message.body_plaintext) == fingerprint(fields['body_plaintext']):
            message.delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0043_year_from_date_unique_date_number_fulltext'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
