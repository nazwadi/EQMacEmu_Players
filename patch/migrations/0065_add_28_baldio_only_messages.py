"""
Add 28 messages that only Baldio, a Japanese site, is known to have: its pages from February 14, 2003 to
December 16, 2008 that match no message on the site, and aren't in the patcheq files, Dolalin's eq-archives or either
wiki. Some later messages repeat a line or two of them; none has the same text.

Each is credited to Baldio and dated by Baldio's page, at the start of the day, as Baldio gives only the day. The
header is Baldio's heading. The text is Baldio's, with its headings and paragraphs on lines of their own and its
list items as "- " lines (numbered lists keep their numbers). Ten are notices, typed as news; the five headed
"Hotfix:" are typed as hotfixes; the rest are patches. The expansion is that of the message before each on the site,
and the tags are the ones patch/tagging.py gives the text.

Undoing this removes the 28 messages.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'
BALDIO = 'http://www.tski.co.jp/baldio/patch/{}.html'
NOTES = 'Baldio, a Japanese site, has the only copy found, on its page {}.'

TEXT_2003_02_14 = CR.join([
    "Gameplay:",
    "",
    "- An Earth-Infused Crystal has been added to the key ring.",
])

TEXT_2003_04_18 = CR.join([
    "Plane of Earth - part II:",
    "",
    "We're making another change to the method of access to the Plane of Earth B due to the feedback we've received from the community.",
    "",
    "If you have an Eroded Passkey, talk to Muzzrap Dirtdigger in the Plane of Tranquility. He will create a planar projection that will allow you to flag 6 members of your raid for entrance into the depths of the Plane of Earth.",
    "",
    "Also, the Mystical Arbitor will now spawn a planar projection upon his death that will allow you to flag many more members of your raid.",
])

TEXT_2004_03_30 = CR.join([
    "Patch:",
    "",
    "- Wandering monsters should no longer have collision issues which cause them to vanish.",
    "- Server latency should be improved.",
    "- Due to a lack of popularity, we will be removing the pink border from spell icons. (what's wrong with pink?)",
])

TEXT_2005_01_31 = CR.join([
    "Update Message:",
    "",
    "- The primary reason for this update was to improve server stability and correct some network problems.",
    "- Most of the changes to code were server side and should not directly impact the players.",
    "",
    "Client Changes:",
    "",
    "- Networking problems related to routers should be resolved. If you are continuing to experience connectivity issues please visit the tech support forums where our development team has been working with the players to correct the problems that some people have been experiencing since the update on 1/27.",
    "- The network status display (F11) had a display problem corrected.",
])

TEXT_2005_09_02 = CR.join([
    "Please Lend a Helping Hand In the Wake of Hurricane Katrina:",
    "",
    "Hurricane Katrina has left an incredible wake of destruction across the Mid-Atlantic States. Sony Online Entertainment would like to ask you to take a moment to make a donation to the American Red Cross in order to help alleviate some of the suffering.",
    "",
    "In EverQuest II we have added the /donate command, type in /donate to be taken to the American Red Cross's Hurricane 2005 relief page. For those members of SOE Communities in other games, you can contribute using this link, American Red Cross. The American Red Cross will process your donation and make sure that it is put to maximum use to help those whose lives have been affected by the hurricane.",
    "",
    "Additionally, for our 13,000+ players actually in the affected areas, we will be suspending billing until such time as they are able to play again. In addition, any items or structures in any of our games, which decay over time, will be preserved until the user's next login.",
    "",
    "Thank you in advance for your support and generosity.",
    "",
    "The SOE Family.",
])

TEXT_2005_12_07 = CR.join([
    "Headlines:",
    "",
    "Holiday Festival",
    "",
    "M.C. Tinkerton needs help repairing his Clockwork Party Machine in time to celebrate 3199! The party machine's dance gyroscopes, firework cannons and party favor dispensers are fully functional, but the most important piece, the machine's primary party motivator, was stolen at the zero hour. M.C. Tinkerton seeks adventurers to steal back the primary party motivator from the Dark Mistletoe giants, a grouchy clan of frost giant nomads in the Great Divide. Seek out M.C. Tinkerton in the Plane of Knowledge for further details.",
    "",
    "New Arena",
    "",
    "A new arena zone is now available off of Lake Rathe!",
    "",
    "Tradeskill:",
    "",
    "- Shield of Maelin now uses the proper quill.",
    "- The following LDoN spell research recipes have been disabled: Death's Despair, Instinctual Panic, Eidolon Bellow, Soulless Panic, Angstlich's Echo of Terror, Jitterskin, Unholy Bellow, Shadow Bellow, Call of the Muse, Guidance.",
    "- Jar of Clockwork Grease is now made with a Small Grease Jar in a toolbox. A Small Grease Jar is made the same way a clay jar is, except that you use a Small Grease Jar Sketch.",
    "",
    "Events, Missions & Tasks:",
    "",
    "- Additional text has been added to \"Investigate a Disappearance\" that should help clear up a confusing spot late in the task.",
    "- Soulseeker, Death's Sigh can no longer drop more than once per kill.",
    "- The Mask of the Hidden quest in the Ascent now resets properly after 1 hour of inactivity.",
    "- Monster Mission experience now properly takes into account hell level modifiers. These modifiers smooth out the experience curve to lessen the impact of the old hell levels (30, 35, 40, and 45). Inclusion of these modifiers in the monster experience will cause you to gain more experience than before during hell levels, essentially returning it to a normal level, but you will gain slightly less experience than before when you are not on a hell level.",
    "- Within Monster Missions, you will now find Shards of Wisdom that will impart upon you the experiences of the creature you inhabit at the time. Looting one of these shards will grant the experience to your main character upon successful completion of the mission.",
    "- Aid Fimli in the Plane of Knowledge will now offer to trade you a Cloak of Lesser Pernicity for a Cloak of Greater Pernicity. This is for players who wish to have the original cloak instead of the new, attunable cloak.",
    "- Clockwork Commander Cogswain has outfitted his clockwork models with upgraded weaponry for the War Machines monster mission that begins in Lavastorm. He only has a limited supply of Clockwork Models in commission, so be careful with them.",
    "- Farsoth Mal has regained some of his power deep within the Lair of Splitpaw. Defeating him may prove a bigger challenge than before!",
    "- Dinner invitations to Dreadspire Keep are now flame-resistant and reusable.",
    "- The Performer event will now respawn properly after a failure.",
    "- The respawn time on many NPCs in the Demiplane of Blood has been significantly increased.",
    "",
    "Items:",
    "",
    "- Archaeologist Flottwit has uncovered a cache of older Darkhollow items and is currently searching the bazaar for some of the newer items for comparison. If you have a Depths of Darkhollow item that changed from tradeable to no trade with the last patch and you'd prefer to have the old tradeable item instead, give the no trade version to Flottwit and he'll give you the old tradeable item in return. Flottwit will only be around until the next patch.",
    "- Heartlight is now no-drop, poof-on-death, and no-rent.",
    "- The mixing bowl and oven now identify Rockhopper eggs more clearly.",
    "- The Cultural Charms should now be tradeable on Firiona Vie.",
    "- Sporali Battle Hammer of Spirits and Daybreak, Bringer of Light have had their proc chances modified.",
    "- Vule's Frozen Heart and Frozen Heart Shards now have +30 atk, +3 accuracy, and reduced weight.",
    "- The hitpoint and mana values on the following items have been increased: Ring of Dark Mists, Dark Void Shoulders, Jagged Coral Choker, and Pristine Illsalin Stonecraft Mask.",
    "- Some of the Depths of Darkhollow hp/mana augmentations were increased too much in the last patch and have been reverted to their old values.",
    "",
    "NPC:",
    "",
    "- Hatchet the Torturer will now always leave a corpse when slain.",
    "- Nitram Anizok has become interested in some of the clockwork that are near the Plane of Innovation entrance. He will now wander from his workshop and explore the entry to the plane for a few minutes before returning to his workshop.",
    "",
    "Titles:",
    "",
    "- Corrected an issue that prevented server-based suffixes for the Cazic Thule server from being displayed properly.",
    "",
    "Spells:",
    "",
    "- Renamed \"Zombie Malaise\" to \"Wurine Guard\" and \"Wurine Guard\" to \"Zombie Malaise\". This is to correct an inconsistency in the naming.",
    "- Corrected the spelling of \"Thief\" in the description for the spell Enduring Vision.",
    "- Capitalized \"Eyes\" in the spell Thief's Eyes.",
    "- Fixed issues with the Aura of Arcanum spells to allow better stacking with other resist buffs.",
    "- Summon Companion will now summon a pet even when you have Steadfast Servant up.",
    "- Field of Vision spells will now stay persistent through zoning.",
    "",
    "AAs:",
    "",
    "- Gift of Mana will no longer trigger on any spell that costs no mana to cast.",
    "- The monk AA Eye Gouge is now more effective and will stack better with other attack debuffs.",
    "- The magician AA Elemental Agility should now properly cause your pet to be hit less often.",
    "- Guardian of Ro ranks 2 and 3 will now properly increase the damage that your Guardian of Ro does.",
    "- Attempting to use Living Shield before the cool down is finished should no longer result in an error message.",
    "- When Bards use the Origin ability it can now be interrupted by ducking.",
    "- AA's should no longer vanish from your AA list until you zone.",
    "",
    "UI:",
    "",
    "- A bug where the UI could not be reloaded more than a few times has been fixed.",
    "- The 'Skills' option on the EQ menu has been moved down into the player information sub-menu.",
    "- Added new EQType label \"Target of Target Name\", type 135, at the request of the UI community.",
    "- Added optional \"CloseButton\" button to the Story Window at the request of the UI community. The default UI doesn't have this button, but if UI creators want it they can add one now.",
    "- The UI XML parser has been slightly optimized, slower computers may notice a slight decrease in load times.",
    "- Through a change to defaults.ini, the way the Evolving Item XP Transfer window opens should no longer obscure parts of the window.",
    "- A Bazaar Search UI bug where the All Effects filter would no longer bring up weapons with combat effects has been fixed.",
    "- The bandolier window is now persistent across a zone change.",
    "- Hotkeys in the hotbar as well as in the actions window will remain useable when you exit a monster mission.",
    "- It is no longer possible to get 2 group leaders in the same group in the raid window.",
    "- In the Bard Songs Window, all icons should now appear the same size and not overlap each other.",
    "- Fixed a bug with groups and raids where if group member with a shared task /raidinvites a separate player with a different shared task, the group players become bugged.",
    "- Fixed a crash related to minimizing the chat window to as small as it can go.",
    "- Swapping to a weapon configuration that includes a light source in the bandolier should now activate that light source.",
    "",
    "Miscellaneous:",
    "",
    "- Corpses that were under the world when a zone starts up are now moved to the safe spot of the zone.",
    "- Sharvahl and Hollowshade now use Luclin night settings for the sky. Previously there was no sky in these zones.",
    "- The /safelock command now prevents the Esc key from altering in game windows while safelock is activated.",
    "- You can now no longer summon a horse while controlling a boat.",
    "- If a tracking class enters a monster mission that has a template with track, their sort track will now work correctly afterwards.",
    "- /Dzadding a character that is zoning should no longer cause various bugs.",
    "- Various atlas typos have been corrected. Grobb was spelled Gukta; even the trolls could spell enough to tell that was wrong.",
    "- New Half Elves can now claim Kelethin as their starting city.",
    "- Fixed a problem most often seen in the Tutorial where Arias would attack the player if they use the hide ability. This was a general bug; any NPCs that were told to follow the player because of a script would agro when the player tried to hide.",
    "- The '/who all' command will now filter searches for Frogloks.",
])

TEXT_2005_12_08 = CR.join([
    "Events & Missions:",
    "",
    "- The holiday event will now allow a full group to partake instead of just 1 person.",
    "- The Lower Guk and Freeport monster missions will now properly drop Shards of Wisdom.",
    "- /dzadd has been fixed and should work properly again.",
    "",
    "Items:",
    "",
    "- Some of Archaeologist Flottwit's items were missing augmentation slots and spell effects. In addition, some of the items now have a lower required or recommended level.",
    "- A small sample of bags that were incorrectly giving an error message that you were not the right class to use it as a tradeskill container have been fixed.",
    "- Dreadspire invitations are now properly persistent.",
    "",
    "NPCS:",
    "",
    "- Commander Cogswain has returned to Lavastorm.",
])

TEXT_2005_12_15 = CR.join([
    "Headlines:",
    "",
    "- Updates for the launch of EQPlayers.",
    "",
    "As I am sure you have noticed we had to do a quick update again this morning to fix the bug with NPC spell casting.",
    "",
    "Let me step back and try to give a more thorough explanation of why we ended up with the amount of downtime we had this week.",
    "",
    "EQPlayers is a huge separate but connected system to the EverQuest game. Because of this there is a lot of messaging going on and the amount of traffic is dependent on the amount of information that is being dealt with. The consequence of this is that some bugs did not become apparent until we hooked up the system to all of the live servers. Although EQPlayers has not been available for you this week it has been running with all of the live data. Even more unfortunately, some of the leaks and crashes were not seen until the other ones were discovered ¡¦much like the layers of an onion. This is what has caused the repeated updates. Although not immediately obvious, this morning's update dealing with the NPC spell casting bug is also EQPlayers related. As you all know EverQuest is a large and complicated system.",
    "",
    "This being said I am not making excuses but I wanted to communicate the reasons. I do believe that EQPlayers is a great addition to the game and will be a great service to all of you. We do strive to maintain a stable and reliable service to our customers and I hope you agree that this week has been the exception and not the rule.",
    "",
    "Once again, please accept my apologies for this week's downtime.",
])

TEXT_2006_01_21 = CR.join([
    "Follow Up:",
    "",
    "Due to the issues with doubling AA experience the double experience weekend has been extended to Tuesday morning at 10am PST.",
    "",
    "Highlights:",
    "",
    "- Double experience this weekend.",
    "",
    "We sincerely apologize again for the problems caused in response to Wednesday's update. We do understand that many characters were rolled back due to actions beyond their control along with those that took direct advantage of the situation. We also understand that many other players that were not rolled back were also affected in indirect ways. This weekend we will be offering double experience to all players. Please note, this double experience only applies to normal and AA experience. This event will run until Monday morning at 10am PST. Once again please accept our apologies for any interruptions this has caused in your playtime.",
])

TEXT_2006_01_27 = CR.join([
    "Notices:",
    "",
    "- Purging old email.",
    "",
    "In two weeks we will be conducting a purge of all in-game emails older than four months. If you wish to keep emails older than four months then please resend them to yourself. We apologize for any inconvenience this may cause you.",
    "",
    "- Default User Interface.",
    "",
    "We would like to remind everyone that we do not actively maintain the old user interface. If you are still using the older UI then it will have to be updated like any other custom UI when Prophecy of Ro is released on February 21st.",
])

TEXT_2006_06_08 = CR.join([
    "Upgrading to DirectX 9.0c",
    "",
    "As you know we are upgrading to DirectX 9.0c with the update coming up next week. In order to ensure everyone is ready for this we are going to have a special executable for you to run that will let you know if you are prepared for this upgrade to the servers or if you still need to download DirectX 9.0c. If you do need the download, a text box will appear with instructions. The executable is called DirectXTest.exe and will be patched to your EverQuest directory.",
    "",
    "Instructions on How to Upgrade Your Machine",
    "",
    "If your machine doesn't have the latest DirectX 9.0c runtimes, please go to:",
    "",
    "http://go.microsoft.com/fwlink/?linkid=56513&clcid=0x409",
    "",
    "and following the instructions there.",
    "",
    "If this fails, the following solution should work for you.",
    "",
    "If you use the Windows Update to update to DirectX 9.0c, you will be unable to play the Test Server at this time due to a missing file, d3dx9_30.dll, in the Windows Update patch series. This error manifests itself as a dialog that appears when you run testeqgame.exe (the game client) and tells the user the program could not be initialize due to being unable to find the critical file/component d3dx9_30.dll. The file itself is available as a part of the April 2006 DirectX 9.0c SDK redistributable distribution. To solve this situation, follow the following steps to reinstall DirectX 9.0c from the redistributable distribution:",
    "",
    "1. Get the April 2006 DirectX 9.0c redistributable version (Caution: Download is about 52 MB) at: http://www.microsoft.com/downloads/details.aspx?FamilyID=fb73d860-5af1-45e5-bac0-9bc7a5254203&DisplayLang=en",
    "2. Run directx_apr2006_redist.exe. Extract the files to an easily identifiable directory.",
    "3. Go to the directory the files were extracted to in step 2. Run \"DXSETUP.EXE\" from that directory.",
    "4. Accept the license agreement. Allow the installer to update the DirectX components.",
])

TEXT_2006_06_28 = CR.join([
    "Highlights:",
    "",
    "- The guild window is now available to everyone, regardless of expansion!",
    "",
    "Items:",
    "",
    "- Introduced several new weapon augmentations that are available from Gemcrafters in starting cities.",
    "- Mask of the Mad Musician now has the focus effect of Blessing of the Elddar.",
    "- Drape of the Unseen now has the focus effect of Curse of Takish.",
    "- Three Octave Shawl now has the focus effect Okahn's Blood.",
    "- Mayong's Buckled Girdle now has the focus effect Zomm's Right Eye.",
    "- Mayong's Masquerade Mask now has +25 backstab damage.",
    "- Conductor's Suede Gloves now has +20 frenzy damage.",
    "- Cracked Belfry Wristcuff now has +20 flying kick damage.",
    "- The Dread Deeds spell scroll is now tradable.",
    "- Changed the looks of the Brewmaster's Mug.",
    "- Altered the Seals of Block to make them work correctly and to make the effects more in line with other Seals.",
    "- Living Coal has been marked as a tradeskill item.",
    "",
    "NPCs:",
    "",
    "- Many NPCs in zones released prior to Planes of Power have been modified. The most notable difference will be an increase in health and a decrease in the AC of the creatures.",
    "- The All-Seeing Eye should be awake once more.",
    "- The froglok guards in rathe mountains will no longer kill their spiderling pets.",
    "- There is now a banker in Surefall Glade.",
    "- Two Bankers have been added to the bank in West Freeport.",
    "",
    "Tradeskills:",
    "",
    "- Radiant Tourmaline of Minor Quickening will no longer magically turn into Radiant Tourmaline of Aggression if you fail to make the combine.",
    "- Disabled the recipe for Coadjutor Mechanoinstructions so people do not \"waste\" their components on this recipe. (Since the Coadjutor Mechanoinstructions have no use)",
    "",
    "Spells:",
    "",
    "- The Dreadstone spell now summons a stack of 100 Dreadstones.",
    "- The Blessed Aura and the Holy Aura spells should not fade when the Flames of the Valiant and Flames of Redemption buffs fade.",
    "",
    "Tasks:",
    "",
    "- Corrected a problem that was causing some tasks and quests in the following zones to not update properly: Splitpaw, The Hole, Nurga, Droga, Plane of Fear, and Plane of Hate.",
    "",
    "Missions:",
    "",
    "- The Spies Like Them mission should now more accurately recognize when all NPCs in the zone have been slain.",
    "",
    "Events:",
    "",
    "- Many raids in instanced zones that required multiple groups to start can now be started with a single group.",
    "",
    "UI Changes:",
    "",
    "- Fixed a problem with the barter search window not always returning the proper results when searching by player name.",
    "- The guild window is now available to everyone, regardless of expansion!",
])

TEXT_2006_07_11 = CR.join([
    "Patch:",
    "",
    "- Raids are now functional on The Combine and The Sleeper using the raid window only, the / raid commands will be available with the next patch.",
])

TEXT_2007_08_29 = CR.join([
    "Highlights:",
    "",
    "Welcome to the Station LaunchPad!",
    "",
    "EverQuest is now officially on the Station LaunchPad. No game files were changed for this transition, however, here's a helpful guide to learning your way around.",
    "",
    "Why the change? One of the main benefits of having EverQuest on the LaunchPad is that the scans and downloads will be faster. However, please note that the first couple of times you log in the scan may be very slow because the LaunchPad has to build a new patch cache. Future runs will be VERY FAST!",
    "",
    "Login Screen:",
    "",
    "This page allows you to explore options before logging in with your station account.",
    "",
    "- Update: Opens the Game Updates page from EQPlayers.",
    "- Latest News: Opens the main news page from EQPlayers.",
    "- My Account: Allows you to log into the Station to make changes on your station account, including adding subscriptions and updating your email address.",
    "- New Account: Allows you to log into the Station to create a new station account.",
    "- Support: Takes you to the customer support pages. Please remember that you never need to give an SOE employee your password.",
    "",
    "Update Page:",
    "",
    "Once you log in, you'll be directed to the update page. A scan of your game files will automatically be done and it will download any new files. Once the download is completed, the world Play will appear and the words Update Complete will appear below it.",
    "",
    "On the right you'll see a list of the Game Update Notes. On the left, you'll see additional options that you can adjust.",
    "",
    "- My Account: Now that you have logged in, this option will automatically display information about your EverQuest subscription and give you options to make changes to it.",
    "- Game Options: This option will let you set up your video card, select which detailed character models you want displayed, and select engine settings based on your computer's memory status. You do not need to make these changes unless you experience problems running the game.",
    "- Preferences: This allows you to enable Background Downloading. This will download files for future large publishes (such as a new expansion) in the background a little bit at a time while your machine is idle so you never have to wait for a huge patch on release day again.",
    "- Purchase Expansions: If you do not own all of the expansions, this option will take you to the Station Store page so that you can purchase them for download.",
    "- Full Scan: This option runs a full scan of your files to make sure that they are all updated.",
    "- Update Log: This displays a log of the files that are downloaded with the current update.",
    "- Upgrade Textures: This will upgrade the textures for some of the old world zones. This will result in approximately a 600MB download and the act is irreversible. You will only see this button if you currently do not have the upgraded version of the textures.",
    "",
    "Play and Enjoy!",
])

TEXT_2007_09_12 = CR.join([
    "Legends of Norrath:",
    "",
    "- Legends of Norrath loot drop items should now make an appearance more often across the world.",
])

TEXT_2007_09_21 = CR.join([
    "Legends of Norrath Tournament News!",
    "",
    "Join us this Saturday and Sunday (September 22nd - 23rd) for the first ever Legends of Norrath tournaments! We will be loading up the tournament queues this weekend and would appreciate your help. We'll be giving out rewards to those that place well and some even for just participating. Please join us at the two following times this weekend!",
    "",
    "Saturday, September 22nd.",
    "",
    "- Legends of Norrath Constructed Test Tournament.",
    "- 12:00 noon PDT (server time)",
    "- Entry Fee: No Entry Fee.",
    "- Create your best deck using the cards in your collection and bring it to the tournament.",
    "- 1st place wins a loot card of their choice.",
    "- 2nd - 4th place will each receive 3 booster packs.",
    "- 5th - 16th place will each receive 1 booster pack.",
    "- One random participant out of every ten participants who complete the tournament will also receive a Legends of Norrath booster pack.",
    "",
    "Sunday, September 23rd.",
    "",
    "- Legends of Norrath Constructed Test Tournament.",
    "- 12:00 noon PDT (server time)",
    "- Entry Fee: No Entry Fee.",
    "- Create your best deck using the cards in your collection and bring it to the tournament.",
    "- 1st place wins a loot card of their choice.",
    "- 2nd - 4th place will each receive 3 booster packs.",
    "- 5th - 16th place will each receive 1 booster pack.",
    "- One random participant out of every ten participants who complete the tournament will also receive a Legends of Norrath booster pack.",
    "",
    "If you're lost in regards to legends of Norrath, you can find out more information about it from the Official Legends of Norrath website. If you wish, you can chat about this within the EQ Official Forums!",
])

TEXT_2007_10_04 = CR.join([
    "Here's a sneak peek at the Update Notes for the Thursday, October 4th update. Please note that these notes may or may not be changed before the servers re-open on Thursday.",
    "",
    "Highlights:",
    "",
    "- New Cultural Tradeskill Recipes: The long awaited cultural update has been implemented. You will find the new books you need on \"historians\" that you can find in some of the more popular shopping zones. You will actually learn the new recipes directly by scribing these books. With this change the old recipes have been disabled.",
    "- Copy Layout Window: Typing either /copylayout or pressing the Copy Layout button within the General tab of the Options window will bring up a list of all your UI_name_server.ini files with each layout stored in them (along with the ones stored in defaults.ini). Selecting one will copy the layout you selected over the current layout, including any custom skin, viewport and alpha/color/fade settings that might be in use. This can also be done directly (for those with a custom UI that does not contain the new window) by typing \"/copylayout resolution INI_filename\" where resolution is in the form \"1280x1024\" or \"Windowed\" for the windowed layout. INI_filename is optional, and defaults to the currently logged in character's UI INI file.",
    "- Fabled Adventurer Drinks: Criers around the world are carrying news of a new pair of drinks honoring the fabled adventurers.",
    "",
    "Items:",
    "",
    "- Corrected the required level for the spell effect on Soulfed Green Legion Lifestone to match the item's required level.",
    "- The Iron Cudgel of the Clairvoyant has fallen out of style and can no longer be worn as a hat.",
    "- Fixed a bug in the return of Radiant Titanite of Minor Potency. It was returning the incorrect Mark on success.",
    "",
    "Tradeskills:",
    "",
    "- Caerlenya in the bazaar will exchange the old swatches and bars to new items that can be used in the new update.",
    "",
    "UI:",
    "",
    "- Fixed numerous UI issues related to changing the game resolution.",
    "- The /viewport command has a new optional parameter. The 5th parameter \"scale\" can be \"0\" or \"1\". Not including it or using \"0\" causes /viewport to behave the way it always has, allowing a fixed size viewport. Using \"1\" causes the viewport to scale with the windowed mode EQ window as it resizes.",
    "- Fixed several problems with window layouts and custom skins. The changes affect the way the windowed mode window layout is saved. In most cases your windowed mode layout will be converted for you automatically as you log each character into the game. However, in some cases the conversion will be unable to determine the original size of your windowed mode window. If this occurs you can simply use the new copy layout window (which should be displayed automatically for default skin users) or /copylayout command to copy a window layout of your choice to be your windowed mode layout. For more information visit the EverQuest forum thread on the subject. (http://forums.station.sony.com/eq/posts/list.m?topic_id=120218)",
    "- Notes to custom UI builders: There was at least one custom UI that did not render windows at all when they were minimized. The UI changes include persisting the minimized state of windows. In those custom UI's, if you minimize, and the window disappears, there is no way of getting it back unless you manually edit the .ini file to change the Minimized setting.",
    "",
    "New",
    "",
    "- EQUI_LayoutCopyWnd.xml",
    "",
    "Changed",
    "",
    "- EQUI.xml",
    "- EQUI_OptionsWindow.xml",
    "- EQUI_VideoModesWnd.xml",
    "",
    "Previously Updated:",
    "",
    "- Antraygus, the Sporali King will no longer moonlight in Dragons of Norrath Nest missions.",
    "- Antraygus, the Sporali King and his allies now give a raid out-of-combat regeneration lockout.",
])

TEXT_2007_12_17 = CR.join([
    "Bug With Bazaar Pricing:",
    "",
    "Greetings,",
    "",
    "Here's some important news regarding the Bazaar.",
    "",
    "Currently there is an issue when setting prices for stacked items in bazaar. Do not sell a stack of items worth more than 4,294,967 pp (platinum pieces) total.",
    "",
    "Example:",
    "",
    "If you are selling a bottle of water for 1 plat each and have in a stack of 20 of them, the total would be 20 plat this pricing would not be bugged.",
    "",
    "However, if you are selling a bottle of water for 214,750 plat each and have them in a stack of 20, the total value would be 4,295,000 pp but you would lose lots of platinum due to the bug.",
    "",
    "We apologize for the inconvenience and hope to have this issue fixed as soon as possible. Please note that due to the complexity of the issue, a resolution may not be pushed live until the beginning of the year due to the holiday break. However, the status for a fix is currently pending.",
    "",
    "Thank you.",
])

TEXT_2008_01_11 = CR.join([
    "Hotfix:",
    "",
    "- In order to prevent an exploit, we have temporarily disabled the ability to summon players to guild banners and fellowship camps in many instances, primarily raid instances. Once we have a long-term fix in for the exploit, we will return the banner and camp functionality to its previous state.",
])

TEXT_2008_01_30 = CR.join([
    "January EQ Survey Gift News:",
    "",
    "The /claim gifts are now available for the individuals who took part in the log in survey in the beginning of January. If you participated in the chat as well, you should have your extra gift.",
    "",
    "We had a large amount of responses from the survey and we are currently evaluating the feedback. Don't worry if you missed taking the survey, we hope to do more in the future.",
    "",
    "Thank you!",
])

TEXT_2008_03_18 = CR.join([
    "Hotfix:",
    "",
    "- You should now be able to complete Garin Thavlish's anniversary scavenger hunt.",
])

TEXT_2008_04_30 = CR.join([
    "Hotfix:",
    "",
    "- Made additional tuning changes to several raids in Crystallos based on player feedback.",
    "- Created several new rares in the Crystallos group zone and redistributed some of the loot from the Squires to the new rares.",
    "- Several new Type 3 augments have been added to faction vendors in Secrets of Faydwer zones.",
])

TEXT_2008_09_10 = CR.join([
    "Miscellaneous:",
    "",
    "- Fixed a few server and zone stability issues.",
])

TEXT_2008_10_16 = CR.join([
    "Tasks:",
    "",
    "- The task \"The Clock Strikes Twelve\" has been returned to the Plane of Time. It can now only be completed once per character.",
    "",
    "Miscellaneous:",
    "",
    "- Corrected an issue that caused linkdead characters to die and lose their items.",
])

TEXT_2008_10_28 = CR.join([
    "Dear valued customer,",
    "",
    "On June 25, 2008, Sony Online Entertainment adjusted our billing system to lock country and currency as part of our ongoing fraud prevention measures as well as to provide a better service on a global basis. For existing accounts, the change locked the selected currency on the user's account as of that date. For new accounts created after that date and accounts that have been modified after that date, users selecting Australia as the country are then tied to the Australian dollar currency.",
    "",
    "Additionally, we have reviewed our current pricing and are adjusting the prices for Australia due to prevailing currency exchange rates. Therefore, on October 28, 2008 Sony Online Entertainment will be adjusting the Australian dollar subscription rates as follows: (i) a one (1) month subscription for EverQuest for the MAC will be $14.95/month; and (ii) a one (1) month subscription for SOE's PC-based games will be $17.95/month. Our all-in-one monthly subscription, Station Access, will also be adjusted and priced at $35.95/month.",
    "",
    "Any customers that would like change back to paying their monthly subscription in US Dollars may contact Customer Service. Our Account and Billing Support staff is available Monday - Friday, from 10:00am - 7:00pm PST. There are three ways to contact our Billing Support staff:",
    "",
    "1. Live Chat - http://www.station.com/kb - Click on the \"Chat Support\" tab to chat live with a Account and Billing Support Representative. The Live Chat is open Monday to Friday, from 10:00am - 7:00pm PST.",
    "2. Email Support - http://www.station.com/kb - If you cannot find the answer through the knowledge base, click on the \"Email Support\" tab to email an Account and Billing Support Representative.",
    "3. Phone support - Available Monday through Friday from 10:00am - 7:00pm PST, except holidays, at 1-858-537-0898.",
    "",
    "Thank you,",
    "",
    "Sony Online Entertainment.",
])

TEXT_2008_11_06 = CR.join([
    "Emergency Game Update:",
    "",
    "- Players should now receive the appropriate SOD claim items when they log in instead of zoning into the Plane of Knowledge.",
    "- Resolved an issue with some players being unable to activate the Gift of Legacies lost Claimable item.",
])

TEXT_2008_11_11 = CR.join([
    "Hotfix:",
    "",
    "- Corrected an issue that was causing players to be unable to enter the Bloody Kithicor raids if they had not completed a number of Kithicor theme quests. You will still need the proper quests in order to request the raid, but you will be able to enter it once it's spawned regardless of your quest status.",
    "- Replaced Broken Battle Blades with Sundered Blade Shards on forage tables.",
    "- Most rare (\"named\") NPCs in Seeds of Destruction zones will now summon players they hate.",
])

TEXT_2008_12_16 = CR.join([
    "Hotfix:",
    "",
    "Frostfell:",
    "",
    "- Fixed a bug with the Frostfell task \"The Savior of Gemmi Goodkin\" that prevented Father Frostheart from spawning for characters over level 80.",
])

# slug: (title, header, day, type, expansion, text, tags)
MESSAGES = {
    '2003-02-14-1': ("February 14, 2003", "FEBRUARY 14, 2003", (2003, 2, 14), 'patch', 'pop', TEXT_2003_02_14, []),
    '2003-04-18-1': ("April 18, 2003", "APRIL 18, 2003", (2003, 4, 18), 'patch', 'ykesha', TEXT_2003_04_18, []),
    '2004-03-30-1': ("March 30, 2004", "MARCH 30, 2004", (2004, 3, 30), 'patch', 'gates', TEXT_2004_03_30, ['spells', 'server']),
    '2005-01-31-1': ("January 31, 2005", "JANUARY 31, 2005", (2005, 1, 31), 'patch', 'omens', TEXT_2005_01_31, ['bugfix', 'server']),
    '2005-09-02-1': ("September 2, 2005", "SEPTEMBER 2, 2005", (2005, 9, 2), 'news', 'dragons', TEXT_2005_09_02, []),
    '2005-12-07-1': ("December 7, 2005", "DECEMBER 7, 2005", (2005, 12, 7), 'patch', 'dod', TEXT_2005_12_07, ['bugfix', 'class_changes', 'spells', 'items', 'zones', 'tradeskills', 'ui', 'server']),
    '2005-12-08-1': ("December 8, 2005", "DECEMBER 8, 2005", (2005, 12, 8), 'patch', 'dod', TEXT_2005_12_08, ['bugfix', 'spells', 'items', 'tradeskills']),
    '2005-12-15-1': ("December 15, 2005", "DECEMBER 15, 2005", (2005, 12, 15), 'news', 'dod', TEXT_2005_12_15, ['bugfix', 'spells', 'server']),
    '2006-01-21-1': ("January 21, 2006", "JANUARY 21, 2006", (2006, 1, 21), 'news', 'dod', TEXT_2006_01_21, []),
    '2006-01-27-1': ("January 27, 2006", "JANUARY 27, 2006", (2006, 1, 27), 'news', 'dod', TEXT_2006_01_27, ['ui']),
    '2006-06-08-1': ("June 8, 2006", "JUNE 8, 2006", (2006, 6, 8), 'news', 'por', TEXT_2006_06_08, ['server']),
    '2006-06-28-1': ("June 28, 2006", "JUNE 28, 2006", (2006, 6, 28), 'patch', 'por', TEXT_2006_06_28, ['bugfix', 'spells', 'items', 'zones', 'tradeskills', 'ui']),
    '2006-07-11-1': ("July 11, 2006", "JULY 11, 2006", (2006, 7, 11), 'patch', 'por', TEXT_2006_07_11, []),
    '2007-08-29-1': ("August 29, 2007", "AUGUST 29, 2007", (2007, 8, 29), 'news', 'tbs', TEXT_2007_08_29, []),
    '2007-09-12-1': ("September 12, 2007", "SEPTEMBER 12, 2007", (2007, 9, 12), 'patch', 'tbs', TEXT_2007_09_12, ['items']),
    '2007-09-21-1': ("September 21, 2007", "SEPTEMBER 21, 2007", (2007, 9, 21), 'news', 'tbs', TEXT_2007_09_21, ['items', 'server']),
    '2007-10-04-1': ("October 4, 2007", "OCTOBER 4, 2007", (2007, 10, 4), 'patch', 'tbs', TEXT_2007_10_04, ['bugfix', 'spells', 'items', 'tradeskills', 'ui']),
    '2007-12-17-1': ("December 17, 2007", "DECEMBER 17, 2007", (2007, 12, 17), 'news', 'sof', TEXT_2007_12_17, ['bugfix']),
    '2008-01-11-1': ("January 11, 2008", "JANUARY 11, 2008", (2008, 1, 11), 'hotfix', 'sof', TEXT_2008_01_11, ['bugfix']),
    '2008-01-30-1': ("January 30, 2008", "JANUARY 30, 2008", (2008, 1, 30), 'news', 'sof', TEXT_2008_01_30, []),
    '2008-03-18-1': ("March 18, 2008", "MARCH 18, 2008", (2008, 3, 18), 'hotfix', 'sof', TEXT_2008_03_18, []),
    '2008-04-30-1': ("April 30, 2008", "APRIL 30, 2008", (2008, 4, 30), 'hotfix', 'sof', TEXT_2008_04_30, ['items', 'zones']),
    '2008-09-10-1': ("September 10, 2008", "SEPTEMBER 10, 2008", (2008, 9, 10), 'patch', 'sof', TEXT_2008_09_10, ['bugfix', 'zones', 'server']),
    '2008-10-16-1': ("October 16, 2008", "OCTOBER 16, 2008", (2008, 10, 16), 'patch', 'sof', TEXT_2008_10_16, ['bugfix']),
    '2008-10-28-1': ("October 28, 2008", "OCTOBER 28, 2008", (2008, 10, 28), 'news', 'sod', TEXT_2008_10_28, []),
    '2008-11-06-1': ("November 6, 2008", "NOVEMBER 6, 2008", (2008, 11, 6), 'patch', 'sod', TEXT_2008_11_06, ['items']),
    '2008-11-11-1': ("November 11, 2008", "NOVEMBER 11, 2008", (2008, 11, 11), 'hotfix', 'sod', TEXT_2008_11_11, ['bugfix']),
    '2008-12-16-1': ("December 16, 2008", "DECEMBER 16, 2008", (2008, 12, 16), 'hotfix', 'sod', TEXT_2008_12_16, ['bugfix']),
}


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchTag = apps.get_model('patch', 'PatchTag')
    for slug, (title, header, day, patch_type, expansion, text, tags) in MESSAGES.items():
        existing = PatchMessage.objects.filter(slug=slug).first()
        if existing is not None:
            if fingerprint(existing.body_plaintext) == fingerprint(text):
                continue  # already added
            raise RuntimeError(f"{slug} is already used by another message")
        if PatchSlugRedirect.objects.filter(old_slug=slug).exists():
            raise RuntimeError(f"{slug} was used before and redirects elsewhere")
        if PatchMessage.objects.filter(title=title).exists():
            raise RuntimeError(f"the title {title!r} is taken")
        start = datetime.datetime(*day, tzinfo=datetime.timezone.utc)
        if PatchMessage.objects.filter(patch_date__gte=start, patch_date__lt=start + datetime.timedelta(days=1)).exists():
            raise RuntimeError(f"another message is already dated {start:%Y-%m-%d}")
        page = '{:04d}{:02d}{:02d}'.format(*day)
        message = PatchMessage.objects.create(
            slug=slug, title=title, header=header, patch_date=start, patch_number_this_date=1, patch_year=day[0],
            patch_type=patch_type, expansion=expansion, date_basis='unknown', body_plaintext=text,
            body_markdown=text, source_notes=NOTES.format(page))
        message.tags.set(PatchTag.objects.filter(slug__in=tags))
        PatchSource.objects.create(patch_message=message, position=0, name='Baldio', url=BALDIO.format(page))


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (title, header, day, patch_type, expansion, text, tags) in MESSAGES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is not None and fingerprint(message.body_plaintext) == fingerprint(text):
            message.delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0064_note_baldio_parts_of_five_2008_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
