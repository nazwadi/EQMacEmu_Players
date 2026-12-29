"""
Add eight messages from the known missing list, from copies already saved: three Phase 4 beta messages from
February 1999 (Dolalin's eq-archives, one from the release CD's eqnews.txt), John Smedley's April 20, 1999 corpse
bug post on eqtrade.com, EverQuest Taiwan's March 21 and 22, 2000 messages (the eqnews.txt in its patch download),
the January 14, 2001 Producer's Letter on the official site, and the September 18, 2001 melee changes. Their entries
in the known missing list are removed, and the May 27, 1999 entry's link is corrected (the folder is EQ_Magic).
Undoing this puts the entries back and removes the messages.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'
TEXT_1999_02_15_1 = CR.join([
    ' We have added the EverQuest tutorial, which is recommended for new players getting started in the world of Norrath.  To patch the tutorial, you will need to patch using the',
    ' "testeverquest.exe" to receive all of the required files, then run "tutorial.exe".  Please give us any feedback that you may have for improvments that should be made.  All of the',
    ' character restorations from phases 3 and 3.5 to the "Test" server should be completed by the end of the day.  Also, please note that the "News" window will only contain information regarding the current additions and bug fixes, all past news can be read from the "revision.txt" file located in your EverQuest directory.',
    '',
    ' Bug Fixes',
    '',
    '* The "Backstab" and "Bind Wound" skills should be working as intended.',
    '',
    '* We believe we have solved one of the problems that occurs when people',
    '  would get booted at the EverQuest loading screen (with the Elf woman on it).',
    '',
    '* We should very shortly have fixed all of the registration problems. Try back',
    "  later tonight if you haven't successfully registered.",
    '',
    '* Zones should be MUCH, MUCH more stable now. We fixed a major crash problem with them.',
    '',
    '* New Banshee drivers should be up on www.everquest.com - These are EverQuest specific.',
    '  Thanks to 3dfx for giving us these drivers before they are generally released.',
    '',
    '* If you have a Voodoo2 and you have THE latest drivers from 3dfx, you will have',
    '  a problem switching resolutions. Please use the drivers off of www.everquest.com, as they',
    '  work properly.',
    '',
    ' ***** If you are having account problems, please direct e-mail to everquest@989studios.com *******',
    ' ****** If this is your first time playing, read everquest_manual.txt FIRST! *******',
    ' ****** If this is your first time playing, read everquest_manual.txt FIRST! *******',
])
TEXT_1999_02_16_1 = CR.join([
    'This patch fixes some server bugs, which should make zones much more stable. We also added more debug information to the client to help us track down the remaining lockup problems that some people are having.',
    '',
    '***** If you are having account problems, please direct e-mail to everquest@989studios.com *****',
    '***** If this is your first time playing, read everquest_manual.txt FIRST! *****',
    '',
    '***** If this is your first time playing, read everquest_manual.txt FIRST! *****',
])
TEXT_1999_02_23_1 = CR.join([
    'The patch on the Test Server includes the following fixes:',
    '',
    '1) Problem with people unable to enter the game after getting disconnected - We found this problem and we believe we have completely corrected it.',
    '',
    "2) Seeing your own Hit Point bug - We corrected several problems in this area. You shouldn't have any more problems seeing your own Hit Points any more. In addition, you shouldn't have any more problems seeing the Hit Points of your own party or monsters you target. This should fix the Paladin - Lay Hands on problem as well.",
    '',
    '3) Charm Spell problems - We should have fixed all the problems related to this spell, particularly regarding Hit Points and other associated problems.',
    '',
    '4) Problems with falling thru the World while zoning - We believe this problem has been fixed. If anyone still encounters this problem, please email us immediately.',
    '',
    '5) All Bards should now get Dual Wield.',
    '',
    '6) Rangers, Shadow Knights and Paladins should all get channelling.',
    '',
    '7) Several Crash Bugs have been fixed on both the zone and world servers.',
    '',
    '8) Several Combat bugs have been fixed regarding damage.',
    '',
    '9) You should now be able to target translucent creatures (also see note below).',
    '',
    "10) You can no longer trade with NPC's from any height.",
    '',
    '11) If you zone while anonymous, you will still be anonymous when you reach the new zone.',
    '',
    "12) Sound - We have finally activated music. You will only get music if you have a Sound Font capable sound card. These cards include - Awe 64 Gold and Value, Awe32, SB Live - In the next few days we will be activating the music on ALL sound cards. As this is code hasn't been in before, please let us know of any problems you encounter.",
    '',
    'In order to run on the Test Server, run TestEverQuest.exe. If the above fixes are stable, we will be releasing them to the other servers tomorrow morning around 10am pst. Other Notes: We are currently working on the following problems:',
    '1) Boats - We will be fixing the problems regarding boats very quickly. This is a HIGH priority item.',
    '',
    '2) Targeting - We are working on major improvements to the targeting system. We have listened to our playerbase and are making many of the changes you have all reccomended.',
    '',
    '3) Losing Newbie Guild Tunics upon death.',
    '',
    '4) Invisible Players/Monsters/Corpses',
    '',
    '5) General NPC Pathing problems',
    '',
    "6) Various NPC's in the world that appear as humans.",
    '',
    '7) Various NPC\'s in the world that have the "can\'t open textfile.txt" problem.',
    '',
    'We believe the above items should all be taken care of pretty quickly (we are hoping this week). We are also aware of other problems, and are working hard on many things. The above items represent what we feel are the major problems.',
])
TEXT_1999_04_20_1 = CR.join([
    'Hello All,',
    "Well... thanks to all of your help we've been able to find a significant corpse dissapearence bug. We feel that this is a significant enough problem to warrant updating the servers during normal hours today, as we don't want anyone else's corpses to dissapear. We've also extended the amount of online time characters above 5th level have to recover their bodies from 8 hours to 24 hours (online).",
    '',
    'In a nutshell, the Corpse Recovery rules are as follows:',
    '',
    'Characters All Levels: If you have no items on your corpse, it will dissapear within 3 minutes.',
    '',
    "Characters Level 1-5: Corpse will dissapear within 30 minutes (real time) whether you are online or offline. Those of you wondering why this rule is in place? - There would be WAY to many bodies if we didn't do it this way.",
    '',
    'Characters Level 6 and above - Corpse will dissapear within 24 hours if the player is online (being at the character select screen STILL counts as online). Corpses will dissapear within 1 week if the player is offline.',
    '',
    'In addition, this server patch will include the following:',
    '',
    '1) Warrior\'s now get a "Berzerker Frenzy" if they are down to under 35% of their Hit Points.',
    '',
    '2) Several server side crash bugs have been fixed.',
    'I also wanted to mention that we have begun shipping units to Europe. Units should be in Electronics Boutique in the UK in a few days. Germany and other places in Europe will be hitting shortly... and Austrailia will be seeing units shortly as well.',
    '',
    'John Smedley, President and CEO of Verant',
])
TEXT_2000_03_21_1 = CR.join([
    '***UPDATE MESSAGE***',
    '',
    "This morning's update consisted primarily of server-side changes to improve performance of the game engine in general.  However, there are several changes to note:",
    '',
    '*Spell Changes*',
    '',
    "- Skin Like Nature has had its damage shield removed and has regained its regeneration component.  We're certain this time :)",
    '- Many Shaman buff spells have had their recast delay removed.  You can now cast them on multiple people without having to wait between each cast.',
    '- The Wizard spell "Rend" was improperly saving versus cold.  It now saves versus Magic.',
    '',
    '*Bug Fixes and General Enhancements*',
    '',
    "The spawning problem in Solusek's Eye (SoldungA), related to the spawn of the Clockwork gnomes, will be fixed later today in a zone patch.",
    '',
    'The +/= key will no longer take screenshots.',
    '',
    'You can now adjust your clipping plane by using the SHIFT/- and SHIFT/+ key combinations.',
    '',
    'You can now view the Message of the Day by typing /motd.',
    '',
    'Corrected a bug in the /follow process that would cause your character to loop around to the right at times when following someone.',
    '',
    'Corrected a bug that would cause item-loss associated with trading a container marked LORE.',
    '',
    'Corrected some grouping bugs that had the potential to cause the client to crash.',
    '',
    '*Feign Death and Pets*',
    '',
    'The Feign Death spell will no longer wear off.  This change had been made due to an issue that was discovered that allowed Necromancers to solo creatures while feigned and AFK.',
    'The change had some unintended effects, as we discovered that there are a few cases where someone could be legitimately feigned for a longer period. Instead of having the spell',
    'wear off, any summoned pet will automatically suicide 2 minutes after its owner feigns.  This is the solution requested by most of the players who voiced an opinion, and should',
    'serve the same goal as the original change.',
    '',
    '- The EverQuest Team',
])
TEXT_2000_03_22_1 = CR.join([
    'Though a little late in coming, we wish to congratulate Musk of Celestial',
    'Crusade on the Tunare server for being the first to obtain the Fiery',
    'Avenger.  He is the first of what surely will be many to follow the path of',
    'Nobility and Sacrifice in search of the coveted blade.  We also received',
    'word that Musk wanted to thank the guild of Celestial Crusade, and in',
    'particular, Drool Darklighter, who assisted in completing the tasks',
    'necessary to acquire the weapon.',
    '',
    'Congratulations to Musk and everyone involved!',
    '',
    '-The EverQuest Team',
])
TEXT_2001_01_14_1 = CR.join([
    'Hello all,',
    'Since the launch of EverQuest: The Scars of Velious, the EverQuest Live team has been working on a number of things, from addressing issues in Velious to adding additional content to other portions of the world. At this same time, we\'ve been working towards a point where we can stop tweaking class-based abilities, and declare with confidence that they are as "balanced" as we can make them.',
    '',
    "It is a foregone conclusion that the diversity of EverQuest's population will never let us reach a point where everyone will be perfectly satisfied with their class's abilities, as nearly every change we make tends to bother some people while pleasing others. Still, we are confident that we can reach a point where problems in our current game systems can be reduced to the point that those left are either negligible in their impact, or offset inversely by a similar problem affecting gameplay in an opposite direction. We're nearly there, but following heated debate and the review of material and opinions sent in by the players, we've decided to make some exciting and unprecedented changes to a game system that has remained intact since release: the experience system itself.",
    '',
    'While the EverQuest Message-board FAQ states that the experience system is not subject to post-production changes, it also explains that as developers of an ongoing MMORPG in a dynamic world, there are times that we need to be flexible and address issues as necessary. Though it has always been our goal to avoid changes to core systems whenever possible, our additional goal of finalizing class balance takes precedence in this case.',
    '',
    "We're going to depart from our usual method of releasing information by giving everyone some specific information in regards to how these systems currently work, and how they will work after the patch. It is very important to us that everyone understands our goals, and the fact that these changes are helpful to all of the players. We can only do that by giving you the details necessary for you to draw your own conclusions.",
    '',
    'Zone Experience',
    'The first and perhaps easiest to explain change that we are making to the experience system is the modification of what we call the "Zone Experience Multiplier", or \'ZEM\'. Currently, every creature in game of a given level yields a fixed amount of "Base Experience" (experience before it is allocated to group members). That base experience is then multiplied by the ZEM which is set to a value in correlation with the risk in a particular zone compared with the reward; at least, that is the goal.',
    '',
    'Recently we evaluated many underutilized dungeons and considered reasons why they might be underutilized. Some people suggested that proximity of bind locations plays a part, and as such we are considering adding more binding locations to the game. We of course will not allow everyone to bind on the doorstep of a dungeon, but these changes should hopefully reduce the potential run for a melee class. While additional binding locations probably will not be in the next patch, we did want to discuss our thoughts on the matter.',
    '',
    'Another suggestion, one that probably has the most merit, is that some dungeons are too risky given everything concerned. The natural conclusion is that we should increase the reward in order to offset the added risk. Our contention is that most people would rather be grouping and fighting their way through a dungeon because it\'s more fun, but feel "forced" to sit outdoors and camp zero-risk single spawns because it is safer and thus more efficient. While that statement might be true in an ideal world, it usually results in crowding in these popular outdoor zones (for example, Lake of Ill Omen or Oasis). The crowding in these zones really results in less efficient progress than one could make in a dungeon given a good group, but is still SAFE, at least ensuring that one will not have to tolerate "going backwards".',
    '',
    "We can increase the reward of a particular dungeon in two fashions: We can either put in good loot, or we can change the ZEM. The problem with increasing the quality or quantity of loot is that if the loot is good enough, it's more likely to draw people far above the desired level range for the dungeon, making it some place that appropriately leveled folk choose to avoid. The second problem with the ever-increasing quality of loot is inflation: as good loot becomes more widely available, its value and the prestige value from owning it declines.",
    '',
    'In this case, we decided that the most appropriate action for several underutilized dungeons would be to increase the ZEM; that is, increase the amount of experience that everyone gets when adventuring in the zone.',
    '',
    'As of the next patch, you will receive additional experience (per kill) in the following zones:',
    '',
    '- Droga increased by 12%',
    '- Nurga increased by 12%',
    "- Solusek's Eye (SolA) increased by 13%",
    '- Najena increased by 13%',
    '- Befallen increased by 13%',
    '- Paw increased by 13%',
    '- Permafrost increased by 13%',
    '- Kaesora increased by 18%',
    '- Qeynos Catacombs increased by 20%',
    '- Runnyeye increased by 20%',
    '- Kerra Ridge increased by 20%',
    '- The Hole increased by 25%',
    '',
    'Grouping Bonus',
    "We've always been the first to say that EverQuest is designed to promote grouping. Those who prefer to solo should be able to do so with some restrictions, but probably will not be able to go everywhere and do everything like a well-oiled, or like multiple well-oiled groups. This is a main foundation of EverQuest, and is what drove our decision to implement a class-based system where classes have strengths and weaknesses that complement each other.",
    '',
    'Aside from making it so that the best gear requires groups, either to get quest items or get the best gear directly, our goal was to make it so that groups could advance faster than a solo player. One way we tried to reach this goal was by putting experience bonuses in dungeons, so our changes mentioned above should certainly help in that area. Another way we tried to reach that goal was by giving a per-kill experience bonus based on the size of the group.',
    '',
    'One thing that has been confirmed by many of our high level players, both inside and outside the company, is that the "best" groups can already advance faster in a grouping situation than by any one member camping a single spawn. However, it has been pointed out that not everyone has the opportunity to get in the "best group". This led to many players choosing to "camp the single spawn" because they then do not have to worry about someone else getting their character killed. This in turn exacerbated the problem, as many players chose to "camp the single spawn" from creation to old age, and are just beginning to experience grouping and learn group-skills at about the time that dungeons become the most unforgiving. The inevitable result is that the level 50 "dungeon newbies" contribute to the fact that the group isn\'t the "best group".',
    '',
    'Our goal is to get people grouping earlier, and provide them enough of a bonus where they do not feel that they are losing ground during the learning process. We feel we can do this by doubling the grouping experience bonus and by scaling it up based on the size of the group. Currently, the bonus is an additional 2% experience per group member, not counting the first one, leading to a maximum bonus of 10%. Following the next patch, the bonus will be as follows:',
    '',
    '- 2 person group - 2% total bonus.',
    '- 3 person group - 6% total bonus.',
    '- 4 person group - 10% total bonus.',
    '- 5 person group - 14% total bonus.',
    '- 6 person group - 20% total bonus.',
    '',
    'This bonus is applied to the total experience reward for killing a creature prior to distributing it to the group.',
    '',
    "Many people have pointed out that when killing in a group you get less experience per kill. This is of course true, but what is often missed is that you can kill many more creatures, and creatures of a higher level when in that group. For instance, a good two-person group should be able to kill things of a higher level over twice as fast as a solo person should. Now, we're going to give them even more of a bonus for doing so, AND make it easier for people to find pickup groups on the basis of getting higher scaled bonus.",
    '',
    'Finally, we very well may decide to revamp and/or readjust NPC populations and/or experience multipliers in the future in order to ensure that groups adventuring there find them worthwhile.',
    '',
    'Experience Penalties - Description',
    'I think that it would be appropriate to say that most players are aware that there are different experience requirements for advancement based upon the race and class you choose to play. Ogres, for instance, require more experience to level than Halflings, and Shadowknights require more experience to level than Warriors. As such, an Ogre Shadowknight requires FAR more experience to level than a Halfling Warrior does. What some people have discovered is that when in a group, everyone shares in this penalty. Before getting into our plan, I think that its important to talk about what our goals were regarding experience penalties and the group sharing in that penalty.',
    '',
    'When EverQuest player characters were being designed, it was immediately apparent that some races and classes would be more powerful than others given versatility and other factors. Later, it came to light that the concept of being "more powerful" began to break down at the upper levels, given that everyone capped at the same level. We could not let any one race or class be immensely more powerful than another at that final point, as it would essentially put parts of the game off limits to those who chose the less powerful classes. While we did a good job of making races vary in power, but not so much as to be unbalancing, the same could not be said for classes. Still, though classes would be roughly equivalent in regard to the compelling reason to play them through versatility, the experience penalties were kept.',
    '',
    'In regards to the sharing of the experience penalty, it was apparent in beta, before the penalty was shared, that those playing characters without an experience penalty leveled faster than those that did. It was obvious that this would occur, but it was to the extreme that a group of friends, all playing together, would become separated to the point that they could no longer group efficiently in the mid to upper-mid levels. So we chose to distribute experience in the group on the basis of the total experience of each member rather than the level, in order to keep groups together.',
    '',
    "As such, a level 20 Troll SK, having more experience total than a Human Wizard of the same level, would get more experience from each kill, while the total experience for the kill was unchanged. Essentially, the SK would take part of the Wizard's share were everything distributed equally to begin with.",
    '',
    'Experience Penalties - Resolutions',
    'Over the past week the EverQuest team has been considering experience penalties in all their forms. We had many meetings where the issue was hotly debated from both sides. We had to consider not only the effect on the individual player, but also the effect of any changes on the game as a whole. Eventually, we nearly unanimously decided the following:',
    '',
    '1. Race-based penalties are appropriate. An ogre, for instance, does indeed make a better warrior than a halfling. It is not so little that the faction and size problems make up for it, and not so much that it is really unbalancing at upper levels, but enough that the penalty should apply. Secondly, the penalty is not so severe (compared with class-based penalties) that it would cause groups to break up on the journey from one to sixty due to level differences.',
    '2. Class-based penalties are not appropriate. Classes are roughly equivalent in power throughout the level ranges, and the versatility does not make up for that penalty. In fact, the majority of changes made to classes in the name of balance in the last year were based on the assumption that, at the high end, each class should still be roughly as needed and balanced as any other.',
    '3. Penalties, in any form, should not be shared with the group. Players know that no one class is immensely more powerful/valuable than another, and as such it is not fair to ask them to share a burden. If classes with penalties were really more powerful or valuable than the other classes, then it might be right, but that isn\'t the case here. Furthermore, sharing of penalties causes people to reject potential group members on the basis of them "sucking" too much experience.',
    "4. We're going to fix it.",
    "5. Class-based experience bonuses (which warriors and rogues get) are also not appropriate, as they cannot be so if penalties are not. However, we've decided to leave this as-is, since the bonus is not so severe as to be unbalancing. Bottom line: we don't feel the bonus is enough to warrant a fix that could be interpreted as a 'nerf'.",
    '',
    'Experience Penalties - Implementation',
    'Though people often refer to the class-based penalties as the "Hybrid Penalty", most classes have a penalty. Hybrids just have the largest. A hybrid requires 40% more experience to level than standard, Monks require 20% more, and Intelligence casters require 10% additional experience.',
    '',
    'Unfortunately, we cannot change the experience tables themselves without running each character (which number in the tens of millions) through an "Experience Converter" without existing players changing levels spontaneously. While some might argue that we should grant free levels to everyone with a penalty, that would not be in the best interest of gameplay. After all, who would want a paladin with level 40 skills (skills in the player-sense, rather than the character-sense) in your level 60 group tomorrow? Everyone earns his or her experience under the rules that exist at the time.',
    '',
    'This means that we must address the penalty differently: basically, for every kill, after all grouping bonuses and zone bonuses are applied, the experience will be split up according to level, rather than experience. For those classes that do not have a penalty, they will then be given that share. Those classes that have a penalty will get their share, multiplied by their experience penalty. Essentially we are creating extra experience to give to those with a penalty after everyone else has gotten their share.',
    '',
    'Since penalties are always a value over "1", this results in the creation of additional experience. And, since shares are determined by level rather than total experience as before, a character will get just as much experience for a kill based upon the size and level of the group, regardless of the class makeup. Finally, everyone in the group gains experience at a faster rate because we\'re creating the additional experience for those with penalties out of thin air, rather than taking it from other members of the group. That means that after implementation, those without penalties will get more experience for every kill than they would have if they ever grouped with a class with a penalty.',
    '',
    "Now you'll notice that we are dividing up experience based upon the LEVEL makeup of the group. For instance, if a level 20 and a level 21 group together, the level 21 will get more experience per kill. That is however only fair since the level 21 does actually contribute more value to the group.",
    '',
    "There is a problem, however, with this 'new' formula. Death penalties are currently based off of the level before your current one. Secondly, everyone suffers the same numeric experience loss on death as anyone else of their race, regardless of class or class-based experience penalties. What this means is: if I am a cleric, and you are an SK of the same level and race, we both die and lose the same numeric value of experience (Example: 100,000 experience points). When we go back to recover from death, you as the SK will get your 100,000 points back faster than I will as a cleric, since all of the experience you get is multiplied by your class-penalty (1.4). Essentially, I lose and gain experience at 1.0, but you lose at 1.0, and gain at 1.4.",
    '',
    "This is a balance issue we decided was also necessary to address. If we are going to make the statement that class experience penalties should not exist, we then have to do it on both ends (with exception to the two classes that we've decided to leave as-is). As such, rather than losing the same numeric value, loss on death will ALSO be multiplied by the experience penalty. Since everyone currently loses experience as if they are a warrior of their own race, we do not want anyone to lose more relative experience (e.g. experience such that recovery from death is more difficult). Hence, we further multiply the experience loss on death by the class experience modifier for warriors (0.9).",
    '',
    'In our example above, my cleric would lose 90,000 XP on death at my level (Same as before since clerics do not have an XP penalty), but your SK will lose 126,000 XP (Same as before, plus something to offset the experience gain bonus). Death is, however, still easier to recover from for both classes since we create experience out of thin air for every kill.',
    '',
    'We felt that it was important to announce this as well since those with penalties will see a larger portion of their "bubble" lost upon a death, but will now recover that experience much faster. It\'s VERY important to understand this. Again, if you play a class that gets a bonus now when you make a kill, you will also lose more due to death. Please remember this when, after your first death post-patch, you see a greater experience loss on your screen: you are ALSO gaining more experience for each kill.',
    '',
    'Summary',
    'The changes that we are making in the next patch should have a profound impact upon the game:',
    '',
    '- Classes no longer have a true class-based experience penalty, making it easier for people to play the class that they want to play, rather than the class that they feel compelled to play due to faster advancement.',
    '- Race based penalties are no longer shared with the group, and in truth are not severe enough to greatly impact the advancement speed of any particular race. Even the race with the worst penalty will level no slower than a human monk does now, and in truth will level faster due to the other changes that went in.',
    '- The grouping bonus increase, in addition to the other changes, makes grouping much more efficient, without reducing the current efficiency of soloing for those who prefer that route.',
    '- Experience modifiers turned up in the other zones should encourage people to spread out, have more fun, and allow those staying behind in other areas to have more fun themselves since the area is less crowded.',
    '- All players, assuming that they have an experience penalty, or ever group with anyone who does, will level faster.',
    '',
    'Many of these changes are quite involved in regards to their implementation, and as such we want to be sure that everyone interested understands them. Alan "Absor" VanCouvering will be happy to answer any questions that you may have on the EverQuest Message boards. Until then, we sincerely hope that these changes will help all players, whether "uber" or "causal", experience and enjoy EverQuest to their greatest potential.',
    '',
    'For Brad McQuaid, Jeff Butler, and every dedicated member of the EverQuest Team,',
    '',
    'Gordon Wrinn',
    'Associate Producer, EQLive',
    'Sony Online Entertainment',
])
TEXT_2001_09_18_1 = CR.join([
    '** Melee changes **',
    '',
    "We're wrapping up an extensive look at the way that melee works in EverQuest. These changes are appearing now on Test (in fact, most of them are working as of right now). We wanted to make you aware of these changes in some detail so that you can give us the feedback that we need on them. Please try these changes out and comment on results that you've seen.",
    '',
    'We will be beginning our final analysis on casters in the very near future.',
    '',
    '* Melee Tables *',
    '',
    'Melee combat is based, at least in part, on tables that determines how each class functions. Up until 50th level melee and hybrid classes are on the same table, with the exception being monks who are on a separate table (one that has them doing more damage). At 50th level warriors, rogues and rangers were all moved to the monk table along with the monk, who did not receive a new separate table.',
    '',
    'The problem here is that post 50th level the disparity between these two tables, combined with lower combat abilities for the hybrids as well as a more restricted selection of weapons acted as a double (almost triple) penalty, making them less effective in combat than was really intended.',
    '',
    'Therefore, all melee and hybrid classes will be basing their combat off the melee table once they reach 51st level. This should increase the combat effectiveness of hybrids noticeably.',
    '',
    'Monks, however, are intended to be somewhat better at dealing out damage in combat than warriors. To slightly improve their combat prowess they will be working from an improved combat table once they reach 55th level and again at 60th level. This will improve the combat ability of monks somewhat, essentially placing them a half a step ahead of everyone else in toe-to-toe combat in the same way that they were prior to 50th level. The rogue will still maintain a margin of superiority when you consider their ability to backstab.',
    '',
    '* Two-Handed Weapons *',
    '',
    "The effectiveness of these weapons falls slightly below our desire for them. This tends to make those that rely on them most often (shadowknights and paladins) also fall slightly behind our desires for their damage output, at least at levels beyond 50. We'd also like to see a broader range of weapons used by higher level warriors, and it would be nice to see two-handers as a more viable option.",
    '',
    "Therefore, we will be increasing the minimum damage of these weapons for all classes once they reach 50th level. There will be an increase in the minimum damage of two-handed weapons based on the wielder's level and delay of the weapon. The higher level the character and the larger the delay, the bigger the bonus. Obviously we're not going to give out exact numbers, but this should result in a solid increase in damage output when using two-handed weapons.",
    '',
    "We also believe that there has been a bit of disparity between the very high-end one-handed weapons and their counterpart two-handed weapons. The ultra-high end one-handed weapons are comparatively better than their two-handed counterparts. We will, on a case by case basis, be improving many of the high-end two-handed weapons. Because this is essentially a fix for an oversight on our parts, we will be making these changes retroactive (meaning you won't have to trade the items in or hunt for new ones, existing weapons will just change).",
    '',
    '* Rangers *',
    '',
    "We've also noticed that rangers, while intended to be hit harder in combat than other melee/hybrid classes, are getting hit harder than we planned. Again, this only happens in the 50+ level range. So we will be increasing the defense cap for rangers again slightly to 210 at 60th level. Exactly how these points will be distributed is uncertain, but probably just one point per level after 50. We will also be giving rangers triple attack.",
    '',
    '* Monks *',
    '',
    'Monks will be getting triple attack. This along with the improvement of their combat tables should place them about where we want them, combat-wise.',
    '',
    '* Bards *',
    '',
    "Bards are indeed intended to have the least ability to deal damage physically of all the classes we're discussing. However, with their lack of double attack they didn't meet even our intentions for their damage output. We will, therefore, be raising the offense and one-handed weapon caps for bards over 50th level to match that of warriors. This should place their ability to do damage by means of melee within our intended range without making them more effective than the knights at any given level, since double attack is a potent melee skill that bards do not get.",
])

MESSAGES = {
    '1999-02-15-1': ({
        'title': 'February 15, 1999 12:30am',
        'header': '2/15/99 12:30am',
        'patch_date': datetime.datetime(1999, 2, 15, 0, 30, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_02_15_1,
        'body_markdown': TEXT_1999_02_15_1,
        'source_notes': 'The link is Dolalin\'s eq-archives (beta-patch-notes.txt), which records that this English text was found in the EverQuest release CD\'s eqnews.txt. There it is headed "EverQuest Phase 4 Beta News". The Project 1999 wiki\'s Beta Patch Notes page has it too, and jcss.net has a Japanese copy.',
    }, ['content', 'bugfix'], [
        ('EverQuest release CD, eqnews.txt', 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
        ('jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese', '', "Cited by Dolalin's eq-archives and the Project 1999 wiki."),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-02-16-1': ({
        'title': 'February 16, 1999 11:40am',
        'header': '2/16/99 11:40am',
        'patch_date': datetime.datetime(1999, 2, 16, 11, 40, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_02_16_1,
        'body_markdown': TEXT_1999_02_16_1,
        'source_notes': "Dolalin's eq-archives (beta-patch-notes.txt) has the earliest copy found; it doesn't say where the text came from. The Project 1999 wiki's Beta Patch Notes page has it too.",
    }, ['server', 'bugfix'], [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
    ]),
    '1999-02-23-1': ({
        'title': 'February 23, 1999',
        'header': 'February 23, 1999  New patch on Test Server',
        'patch_date': datetime.datetime(1999, 2, 23, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_1999_02_23_1,
        'body_markdown': TEXT_1999_02_23_1,
        'source_notes': "Dolalin's eq-archives (beta-patch-notes.txt) has the earliest copy found; it doesn't say where the text came from. The Project 1999 wiki's Beta Patch Notes page has it too.",
    }, ['bugfix', 'class_changes', 'spells'], [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
    ]),
    '1999-04-20-1': ({
        'title': 'April 20, 1999',
        'header': 'Corpse Bug Found !!! And more...',
        'patch_date': datetime.datetime(1999, 4, 20, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 1999,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'posted',
        'body_plaintext': TEXT_1999_04_20_1,
        'body_markdown': TEXT_1999_04_20_1,
        'source_notes': 'eqtrade.com posted it on April 20, 1999 at 23:19 CST, headed "Corpse Bug Found !!! And more..."; the "Thanks!" eqtrade.com put after it is left out. The Project 1999 wiki and Dolalin\'s eq-archives have it too.',
    }, ['bugfix', 'class_changes'], [
        ('eqtrade.com', 'http://web.archive.org/web/20001007161716/http://www.eqtrade.com/cgi/news.pl?id=15', '', 'April 20, 1999 at 23:19 CST', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-03-21-1': ({
        'title': 'March 21, 2000  11:00 am',
        'header': 'March 21st, 11:00am',
        'patch_date': datetime.datetime(2000, 3, 21, 11, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'patch',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_21_1,
        'body_markdown': TEXT_2000_03_21_1,
        'source_notes': "In the eqnews.txt of EverQuest Taiwan's March 21, 2000 patch download, as Dolalin's eq-archives gives it (the newest message first). The Project 1999 wiki has it too.",
    }, ['spells', 'bugfix', 'ui', 'class_changes'], [
        ('EverQuest Taiwan patch download', 'https://web.archive.org/web/www.everquest.com.tw/download/patch/EQ_Patch_20000321.zip', '', '', "In the eqnews.txt in the patch zip, as given in Dolalin's eq-archives."),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-03-22-1': ({
        'title': 'March 22, 2000  7:00 pm',
        'header': 'March 22nd, 7:00pm',
        'patch_date': datetime.datetime(2000, 3, 22, 19, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2000,
        'patch_type': 'news',
        'expansion': 'classic',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2000_03_22_1,
        'body_markdown': TEXT_2000_03_22_1,
        'source_notes': "In the eqnews.txt of EverQuest Taiwan's March 21, 2000 patch download, as Dolalin's eq-archives gives it (the newest message first). The Project 1999 wiki has it too.",
    }, ['items'], [
        ('EverQuest Taiwan patch download', 'https://web.archive.org/web/www.everquest.com.tw/download/patch/EQ_Patch_20000321.zip', '', '', "In the eqnews.txt in the patch zip, as given in Dolalin's eq-archives."),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-01-14-1': ({
        'title': "January 14, 2001  Producer's Letter",
        'header': 'January 14, 2001',
        'patch_date': datetime.datetime(2001, 1, 14, 0, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2001,
        'patch_type': 'news',
        'expansion': 'velious',
        'date_basis': 'posted',
        'body_plaintext': TEXT_2001_01_14_1,
        'body_markdown': TEXT_2001_01_14_1,
        'source_notes': "The Producer's Letter on the official EverQuest website, dated January 14, 2001, about changes to the experience system in the next patch. The Project 1999 wiki and Dolalin's eq-archives have it too.",
    }, ['class_changes', 'zones'], [
        ('Sony EverQuest website', 'https://web.archive.org/web/20010124043300/http://everquest.station.sony.com/news/letter.shtml', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-09-18-1': ({
        'title': 'September 18, 2001  6:00 pm',
        'header': 'September 18th, 6:00pm',
        'patch_date': datetime.datetime(2001, 9, 18, 18, 0, tzinfo=datetime.timezone.utc),
        'patch_number_this_date': 1,
        'patch_year': 2001,
        'patch_type': 'news',
        'expansion': 'velious',
        'date_basis': 'unknown',
        'body_plaintext': TEXT_2001_09_18_1,
        'body_markdown': TEXT_2001_09_18_1,
        'source_notes': "Dolalin's eq-archives has the only copy found; it doesn't say where the text came from. It describes melee changes then on the Test server.",
    }, ['class_changes'], [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
}

# The known missing entries these messages replace, as they were
MISSING = [
    {'date': datetime.date(1999, 2, 15), 'description': 'Patch: tutorial added (2/15/99 12:30am)',
     'source_name': 'EverQuest release CD, eqnews.txt', 'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt',
     'translated_from': '', 'note': "English text from the release CD's eqnews.txt, as given in eq-archives. A Japanese copy is on jcss.net."},
    {'date': datetime.date(1999, 2, 16), 'description': 'Patch: server and zone stability fixes (2/16/99 11:40am)',
     'source_name': "Dolalin's eq-archives", 'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt',
     'translated_from': '', 'note': ''},
    {'date': datetime.date(1999, 2, 23), 'description': 'New patch on the test server',
     'source_name': "Dolalin's eq-archives", 'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt',
     'translated_from': '', 'note': ''},
    {'date': datetime.date(1999, 4, 20), 'description': 'Post by John Smedley about a corpse bug',
     'source_name': 'eqtrade.com', 'source_url': 'http://web.archive.org/web/20001007161716/http://www.eqtrade.com/cgi/news.pl?id=15',
     'translated_from': '', 'note': 'eqtrade.com posted it on April 20, 1999 at 23:19 CST.'},
    {'date': datetime.date(2000, 3, 21), 'description': 'Update message (March 21st, 11:00am)',
     'source_name': 'EverQuest Taiwan patch download', 'source_url': 'https://web.archive.org/web/www.everquest.com.tw/download/patch/EQ_Patch_20000321.zip',
     'translated_from': '', 'note': 'In the eqnews.txt in the patch zip, as given in eq-archives.'},
    {'date': datetime.date(2000, 3, 22), 'description': 'News: the first Fiery Avenger (March 22nd, 7:00pm)',
     'source_name': 'EverQuest Taiwan patch download', 'source_url': 'https://web.archive.org/web/www.everquest.com.tw/download/patch/EQ_Patch_20000321.zip',
     'translated_from': '', 'note': 'In the eqnews.txt in the patch zip, as given in eq-archives.'},
    {'date': datetime.date(2001, 1, 14), 'description': 'Letter to players ("Hello all")',
     'source_name': 'Sony EverQuest website', 'source_url': 'https://web.archive.org/web/20010124043300/http://everquest.station.sony.com/news/letter.shtml',
     'translated_from': '', 'note': "The Project 1999 wiki's Patch Notes page gives this copy of the letter on the official site."},
    {'date': datetime.date(2001, 9, 18), 'description': 'Melee changes on the test server (September 18th, 6:00pm)',
     'source_name': "Dolalin's eq-archives", 'source_url': 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt',
     'translated_from': '', 'note': ''},
]
MAILING_LIST_URL = ('https://github.com/dbsanfte/eq-archives/blob/master/mailing-lists/_EQ_Magic/html/159.html', 'https://github.com/dbsanfte/eq-archives/blob/master/mailing-lists/EQ_Magic/html/159.html')  # (old, new)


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
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for slug, (fields, tags, sources) in MESSAGES.items():
        _create(apps, slug, fields, tags, sources)
    for entry in MISSING:
        KnownMissingMessage.objects.filter(date=entry['date'], description=entry['description']).delete()
    KnownMissingMessage.objects.filter(source_url=MAILING_LIST_URL[0]).update(source_url=MAILING_LIST_URL[1])


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    KnownMissingMessage.objects.filter(source_url=MAILING_LIST_URL[1]).update(source_url=MAILING_LIST_URL[0])
    for entry in MISSING:
        KnownMissingMessage.objects.get_or_create(date=entry['date'], description=entry['description'],
                                                  defaults=entry)
    for slug, (fields, tags, sources) in MESSAGES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is not None and fingerprint(message.body_plaintext) == fingerprint(fields['body_plaintext']):
            message.delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0044_add_22_baldio_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
