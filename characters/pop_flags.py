"""
Planes of Power flag checker.

Every rule here comes from TAKP's quest scripts (github.com/EQMacEmu/quests) or
its server source and game database.  Paths in the comments are relative to the
quests repository unless they start with ``zone/`` (server source) or name a
table.

How TAKP stores Planes of Power progression
-------------------------------------------
* Character qglobals, written with ``eq.set_global(name, value, 5, "F")``.
  Option 5 means npcid 0 and zoneid 0 for this character (zone/questmgr.cpp
  setglobal), and "F" means no expiry.  The names are listed at the top of
  poknowledge/Seer_Mal_Nae-Shi.lua (lines 4-42).
* Zone flags, one ``character_zone_flags`` row per zone (zone/zoning.cpp
  SetZoneFlag).  Zoning into a zone whose ``zone.flag_needed`` is not empty
  needs that row (zone/zoning.cpp CanEnterZone and the zone-change handler).
  The scripts add the row when a character who meets the qglobal (or level)
  test clicks a portal, for example potranquility/player.lua.

Seer Mal Nae`Shi (poknowledge/Seer_Mal_Nae-Shi.lua) prints one fixed line per
qglobal value when a seated character says "guided meditation", and turns
checklist flags into character flags on "unlock memories".  The parser below
matches those lines exactly as the script writes them.
"""
from dataclasses import dataclass, field
import re

SEER_SCRIPT = 'poknowledge/Seer_Mal_Nae-Shi.lua'

# Character qglobals the flag scripts use (Seer_Mal_Nae-Shi.lua lines 4-24) and
# the checklist flags (lines 28-42).  'seventh' is set by The Tribunal
# (pojustice/The_Tribunal.lua:241) but no script reads it for zone access and
# the Seer prints nothing for it, so it is loaded but not shown.
CHARACTER_FLAGS = (
    'mavuin', 'seventh', 'thelin', 'poi_door', 'zeks', 'fuirstel', 'grummus',
    'aerindar', 'bertox_key', 'hohtrials', 'mmarr', 'mmarr_book', 'tylis',
    'saryrn', 'karana', 'cipher', 'sol_room', 'zebuxoruk', 'pofire', 'time',
    'earthb_key',
)
CHECKLIST_FLAGS = (
    'cl_grummus', 'cl_maze', 'cl_behemoth', 'cl_aerindar', 'cl_terris',
    'cl_bertox', 'cl_keeper', 'cl_saryrn', 'cl_vallon', 'cl_tallon',
    'cl_rallos', 'cl_karana', 'cl_mmarr', 'cl_mmarr_book', 'cl_solusek',
)
ALL_FLAGS = CHARACTER_FLAGS + CHECKLIST_FLAGS

# Flags made of one digit per part: hohtrials (3 trials) and sol_room (5 wings).
DIGIT_FLAGS = {'hohtrials': 3, 'sol_room': 5}

GUIDED = 'guided meditation'
UNLOCK = 'unlock memories'

CHAINS = (
    ('justice', 'Plane of Justice: Mavuin'),
    ('disease', 'Plane of Disease and the Crypt of Decay: the Fuirstels'),
    ('nightmare', 'Plane of Nightmares: Thelin'),
    ('torment', 'Plane of Torment: Tylis and Saryrn'),
    ('innovation', 'Plane of Innovation: Nitram and Giwin'),
    ('tactics', 'Drunder: the Zeks'),
    ('valor', 'Plane of Valor and the Halls of Honor'),
    ('storms', 'Plane of Storms and the Bastion of Thunder: Askr and Karana'),
    ('maelin', 'Grand Librarian Maelin'),
    ('solro', 'Tower of Solusek Ro and the Plane of Fire'),
    ('elemental', 'Elemental planes'),
    ('time', 'Plane of Time'),
)


@dataclass(frozen=True)
class SeerPhrase:
    key: str
    chain: str
    command: str
    lines: tuple
    text: str
    sets: dict = field(default_factory=dict)


def _p(key, chain, command, lines, text, **sets):
    return SeerPhrase(key, chain, command, tuple(lines) if isinstance(lines, (list, tuple)) else (lines,), text, sets)


# Every line Seer_Mal_Nae-Shi.lua prints, verbatim, with the qglobal value it
# proves.  The digit flags use 'x' for "not shown" (e.g. '1xx' is trial one).
SEER_PHRASES = (
    # --- guided meditation (GuidedMeditation, lines 140-330) ---
    _p('time', 'time', GUIDED, 146, "Your soul has formed a bond with the Plane of Time.  You can now pass through the portal in the Plane of Tranquility safely.", time='1'),
    _p('zebuxoruk1', 'maelin', GUIDED, 151, "The History translated for you reveals the fate of Zebuxoruk.  Trapped in the Plane of Time you must gain the power of the elements to gain entrance.", zebuxoruk='1'),
    _p('zebuxoruk2', 'maelin', GUIDED, 153, "Learning of Zebuxoruk's fate, the only way to save him is gather materials that will allow you to power up the machine to send you into the Plane of Time.  Maelin has charged you with finding an elemental power source sufficient to activate Meldrath's time machine.", zebuxoruk='2'),
    _p('mmarr_book', 'valor', GUIDED, 166, "The information obtained from Mithaniel is written in a language that you cannot comprehend.", mmarr_book='1'),
    _p('karana1', 'storms', GUIDED, 172, "You have shown your prowess in battle to Askr, now you must make strides to get to the Bastion of Thunder.", karana='1'),
    # Printed for karana "2" and "3" alike (line 173); the parser records 2.
    _p('karana2', 'storms', GUIDED, 174, "You have obtained the Talisman of Thunderous Foyer from Askr, he seeks further assistance in the Bastion of Thunder.", karana='2'),
    _p('karana4', 'storms', GUIDED, 176, "The information obtained from Karana is written in a language that you cannot comprehend.", karana='4'),
    _p('cipher', 'maelin', GUIDED, 181, "The Cipher of the Divine Language appears on your arms for a brief moment then fades.", cipher='1'),
    _p('saryrn', 'torment', GUIDED, 193, "Saryrn been destroyed.  An aura surrounds the mystical symbols that have appeared on your arm.", saryrn='1'),
    _p('mmarr', 'valor', GUIDED, 197, "Mithaniel has been bested.  An aura surrounds the mystical symbols that have appeared on your arm.", mmarr='1'),
    _p('hoh_all', 'valor', GUIDED, 203, "You have completed all of Honor's Trials.", hohtrials='111'),
    _p('hoh1', 'valor', GUIDED, 206, "You have beaten Rydda`Dar in the first of Honor's Trials.", hohtrials='1xx'),
    _p('hoh2', 'valor', GUIDED, 209, "You have saved the villagers in the second of Honor's Trials.", hohtrials='x1x'),
    _p('hoh3', 'valor', GUIDED, 212, "You have defeated the nomads in the third of Honor's Trials.", hohtrials='xx1'),
    _p('aerindar2', 'valor', GUIDED, 218, "You have bested Aerin`Dar and proven yourself honorable enough to pass into Mithaniel's Halls.", aerindar='2'),
    _p('mavuin1', 'justice', GUIDED, 223, "The evidence of Mavuin is the only thing that can save him now.", mavuin='1'),
    _p('mavuin2', 'justice', GUIDED, 225, "Having endured the trials, the Tribunal has agreed to reconsider Mavuin's case.", mavuin='2'),
    _p('mavuin3', 'justice', GUIDED, 227, "Mavuin is grateful to you for taking his case before the Tribunal.  The information provided to you, that Mithaniel Marr and Karana carry information you should seek, could be quite useful.", mavuin='3'),
    _p('tylis1', 'torment', GUIDED, 233, "Tylis is being tortured by Saryrn.  The only way for him to get away from his misery is to escape from the Plane of Torment.", tylis='1'),
    _p('tylis2', 'torment', GUIDED, 235, "Tylis has been removed from his agony.", tylis='2'),
    _p('thelin1', 'nightmare', GUIDED, 241, "Thelin being tormented by the imagery of Terris Thule needs assisstance escaping from the Plane of Nightmares.", thelin='1'),
    _p('thelin2', 'nightmare', GUIDED, 243, "Thelin has completed his pact with Terris Thule, but has been refused. The only way to escape his torment now is to destroy Terris Thule.", thelin='2'),
    _p('thelin3', 'nightmare', GUIDED, 245, "Terris Thule's grasp over Thelin has been released.", thelin='3'),
    _p('thelin4', 'nightmare', GUIDED, 247, "Saved from a world of eternal nightmares, Thelin is forever in your debt.", thelin='4'),
    _p('fuirstel1', 'disease', GUIDED, 253, "Alder Fuirstel wishes you to obtain the Ward from the Plane of Disease and take it to his ill brother Milyk.", fuirstel='1'),
    _p('fuirstel2', 'disease', GUIDED, 255, "Grummus has been destroyed, about his corpse you found a small ward to protect from disease.", fuirstel='2'),
    _p('fuirstel3', 'disease', GUIDED, 257, "Milyk has been saved from certain death, but is not recovering.  Only by destroying the ruler of all things pestilent will his curse be lifted.", fuirstel='3'),
    _p('fuirstel4', 'disease', GUIDED, 259, "Bertoxxulous has been slain, the curse from Milyk now lifted.", fuirstel='4'),
    _p('fuirstel5', 'disease', GUIDED, 261, "Saved from certain doom, Milyk and Adler are forever in your debt.", fuirstel='5'),
    _p('grummus', 'disease', GUIDED, 266, "Now that Grummus has been destroyed, the entrance to the Crypt of Bertoxxulous should open before your might.", grummus='1'),
    _p('pofire1', 'solro', GUIDED, 272, "The portal into the Plane of Fire has been altered.  Miak needs you to find the correct way to channel the portal.", pofire='1'),
    # The five wings are printed only while pofire is "1" (lines 271-291).
    _p('sol_xuzl', 'solro', GUIDED, 277, "Xuzl's arcane wisdom pulses in your mind.", sol_room='1xxxx'),
    _p('sol_arlyxir', 'solro', GUIDED, 280, "Arlyxir's wealth of knowledge flows through your mind.", sol_room='x1xxx'),
    _p('sol_dresolik', 'solro', GUIDED, 283, "The power of Dresolik surges through you.", sol_room='xx1xx'),
    _p('sol_rizlona', 'solro', GUIDED, 286, "Rizlona's song slips through your thoughts.", sol_room='xxx1x'),
    _p('sol_jiva', 'solro', GUIDED, 289, "Jiva's strength fills your body.", sol_room='xxxx1'),
    _p('pofire2', 'solro', GUIDED, 294, "The true route to the Plane of Fire is now clear in your mind.", pofire='2'),
    # zeks "1" has no line (comment on line 300).
    _p('zeks2', 'innovation', GUIDED, 301, "Giwin would like you to find him in Drunder so he can present you to Rallos Zek.", zeks='2'),
    # zeks "5" prints both of these (lines 306-308); the merge turns 3 and 4 into 5.
    _p('zeks_vallon', 'tactics', GUIDED, (303, 307), "The pack of notes from Vallon are scribbled in a language that you cannot comprehend.", zeks='3'),
    _p('zeks_tallon', 'tactics', GUIDED, (305, 308), "The pack of notes from Tallon are scribbled in a language that you cannot comprehend.", zeks='4'),
    _p('zeks6', 'tactics', GUIDED, 310, "The words of Maelin echo in your mind, 'The Zeks and Solusek are planning an invasion of Norrath, find out more from Rallos if you can.'", zeks='6'),
    # Not printed once pofire is "2" (line 312).
    _p('zeks7', 'tactics', GUIDED, 313, "The parchments of Rallos are scribed in a language that you cannot comprehend; they do however have detailed drawings of the manaetic behemoth that you have already destroyed.", zeks='7'),
    _p('poi_door', 'innovation', GUIDED, 319, "You remember Nitram's words - 'three small turns to the right on the bottommost rivet should open the door'.", poi_door='1'),

    # --- unlock memories (checklistFlags, lines 45-138) ---
    # "locked" lines mean the checklist flag is held but its prerequisite is
    # not; "unlocked" lines mean the Seer just granted the new character flag.
    _p('cl_grummus_locked', 'disease', UNLOCK, 48, "You remember seeing a small trinket by Grummus' body and wondering what it was for. Perhaps speaking to someone near the Plane of Disease will shed some light on the situation.", cl_grummus='1'),
    _p('cl_grummus_unlocked', 'disease', UNLOCK, 50, "For a moment you pause, sticking a hand in your pocket.  Inside you find the small ward that was lying near Grummus' body, perhaps you should bring this to Milyk.", fuirstel='2'),
    _p('cl_maze_unlocked', 'nightmare', UNLOCK, 56, "Thelin speaks in your mind, 'It was an act of kindness to help me in the maze before you knew I was in need of help.  Please finish your task and free me from Terris' grasp.'", thelin='2'),
    _p('cl_behemoth_unlocked', 'innovation', UNLOCK, 62, "Giwin Mirakon's image appears in your mind, 'Sorry for the misunderstanding, I forgot that I asked you to test the machine for me.  The Zeks will be proud of your warrior spirit, meet me in the Plane of Tactics.", zeks='2'),
    _p('cl_terris_locked', 'nightmare', UNLOCK, 73, "Terris still haunts your nightmares whenever you attemt to recall your battle with her.", cl_terris='1'),
    _p('cl_terris_unlocked', 'nightmare', UNLOCK, 74, "You black out for a moment, in your nightmare you see Terris-Thule, still alive.  There is a blur which seems like hours, finally you manage to strike Terris down with Thelin's dagger.  Terris' image flutters for a moment and you see Thelin's image, 'Finally, you have freed me from nightmare.  I thank you, my friend.'", thelin='3'),
    _p('cl_bertox_locked', 'disease', UNLOCK, 79, "As you recall your memory of your battle against the Plaguebringer, an image of the Fuirstel brothers flashes through your mind.", cl_bertox='1'),
    _p('cl_bertox_unlocked', 'disease', UNLOCK, 80, "You focus back to your battle with the Plaguebringer, memories of his death give you a moment of clarity.  You now have the knowledge to help Milyk.", fuirstel='4'),
    _p('cl_keeper_locked', 'torment', UNLOCK, 85, "Although it was kind of you to help him, Tylis still seems to have no idea who you are.", cl_keeper='1'),
    _p('cl_keeper_unlocked', 'torment', UNLOCK, 86, "Tylis voice rings in your ears, 'Now I remember you.  Thank you for saving me, your spirit now may access places in my prison where it could not.  Beware Sorrowsong.'", tylis='2'),
    _p('cl_saryrn_locked', 'torment', UNLOCK, 91, "You attempt to recall your defeat of Saryrn, but whenever you try to focus you feel a searing pain on your arm.", cl_saryrn='1'),
    _p('cl_saryrn_unlocked', 'torment', UNLOCK, 92, "You feel the searing pain of torment as half of the Cipher of the Gods glows on your arm.", saryrn='1'),
    _p('cl_vallon_locked', 'tactics', UNLOCK, 97, "Vallon fell before you with great ease, you seem to remember some strange pouches around his body, but... well it is probably nothing.", cl_vallon='1'),
    _p('cl_vallon_unlocked', 'tactics', UNLOCK, 98, "Giwin's invitation to Drunder reminds you of some notes you found around Vallon's body.", zeks='3'),
    _p('cl_tallon_locked', 'tactics', UNLOCK, 103, "Tallon fell before you with great ease, you seem to remember some strange pouches around his body, but... well it is probably nothing.", cl_tallon='1'),
    _p('cl_tallon_unlocked', 'tactics', UNLOCK, 104, "Giwin's invitation to Drunder reminds you of some notes you found around Tallon's body.", zeks='4'),
    _p('cl_rallos_locked', 'tactics', UNLOCK, 109, "Your heart beat speeds as you recall the Warlord's flaming axe, behind the dark sockets of his helm you sense darker intentions.", cl_rallos='1'),
    _p('cl_rallos_unlocked', 'tactics', UNLOCK, 110, "The Cipher on your arm glows for a moment, the booming voice of the Warlord rings through your ears, 'You have finally earned the right to claim you have 'defeated' me.'", zeks='7'),
    _p('cl_karana_locked', 'storms', UNLOCK, 115, "You recall meeting with Karana, but the memory is clouded.  You sense that the answer you seek may be in Storms.", cl_karana='1'),
    _p('cl_karana_unlocked', 'storms', UNLOCK, 116, "As you think back to your meeting with Karana the Talisman in your chest warms and a light rain falls from the sky.  When you look down, a small book written in a language you can not read, rests in your hands.", karana='4'),
    _p('cl_mmarr_locked', 'valor', UNLOCK, 121, "An Image of Mithaniel flashes before you, 'You have yet to earn a place of Honor.  When you have, we will speak again.'", cl_mmarr='1'),
    _p('cl_mmarr_unlocked', 'valor', UNLOCK, 122, "An Image of Mithaniel flashes before you, 'You have finally earned a place of Honor.  Wear this Cipher with pride.'", mmarr='1'),
    _p('cl_mmarr_book_locked', 'valor', UNLOCK, 127, "An image of Mithaniel flashes before you.  He looks up from a small book in his hands and smiles at you, 'You have not yet earned the Honor to see these words.'", cl_mmarr_book='1'),
    _p('cl_mmarr_book_unlocked', 'valor', UNLOCK, 128, "An Image of Mithaniel flashes before you, 'These notes should assist you on your quest for the Fallen.  Justify the Honor that you have been given.'", mmarr_book='1'),
    # cl_solusek's unlocked text is empty in the script (line 134).
    _p('cl_solusek_locked', 'solro', UNLOCK, 133, "Besting the Burning Prince proves your might, but you still must prove your warrior's spirit.", cl_solusek='1'),
)
PHRASES_BY_KEY = {phrase.key: phrase for phrase in SEER_PHRASES}


def normalize(text: str) -> str:
    """Lower-case, backticks as apostrophes, and every run of whitespace (including line breaks) as one space."""
    return re.sub(r'\s+', ' ', text.replace('`', "'")).strip().lower()


_NORMALIZED = tuple((phrase, normalize(phrase.text)) for phrase in SEER_PHRASES)


def match_phrases(seer_text: str) -> list:
    """Keys of the Seer lines found in a pasted log, in SEER_PHRASES order."""
    haystack = normalize(seer_text or '')
    return [phrase.key for phrase, needle in _NORMALIZED if needle in haystack]


def _merge_digits(current: str, new: str) -> str:
    current = current or 'x' * len(new)
    return ''.join('1' if '1' in (a, b) else ('0' if '0' in (a, b) else 'x') for a, b in zip(current, new))


def state_from_phrases(keys) -> dict:
    """
    Rebuild qglobal values from the Seer lines a character saw.

    Series flags keep the highest value seen.  Both Zek notes lines together
    mean zeks "5" (Seer lines 306-308).  Digit flags merge per position.
    """
    state = {}
    zeks_seen = set()
    for key in keys:
        phrase = PHRASES_BY_KEY.get(key)
        if phrase is None:
            continue
        for name, value in phrase.sets.items():
            if name in DIGIT_FLAGS:
                state[name] = _merge_digits(state.get(name), value)
            elif name == 'zeks':
                zeks_seen.add(int(value))
            elif name not in state or int(value) > int(state[name]):
                state[name] = value
    if zeks_seen:
        zeks = max(zeks_seen)
        if {3, 4} <= zeks_seen:
            zeks = max(zeks, 5)
        state['zeks'] = str(zeks)
    for name in DIGIT_FLAGS:
        if name in state:
            state[name] = state[name].replace('x', '0')
    return state


def state_from_rows(rows) -> dict:
    """qglobal name -> value from (name, value) rows of quest_globals, keeping only the PoP flags."""
    return {name: str(value) for name, value in rows if name in ALL_FLAGS}


class Flags:
    """Read-only view of a character's PoP qglobals, with the flags the scripts delete folded back in."""

    def __init__(self, state: dict, from_seer: bool = True):
        self.raw = dict(state or {})
        # The Seer prints one line for Karana "2" and "3" (Seer_Mal_Nae-Shi.lua:173-174),
        # so pasted text cannot tell them apart.
        self.from_seer = from_seer

    def has(self, name):
        return name in self.raw

    def num(self, name):
        try:
            return int(self.raw.get(name, 0))
        except ValueError:
            return 0

    def digit(self, name, position):
        value = self.raw.get(name) or ''
        return len(value) > position and value[position] == '1'

    # Maelin deletes mmarr and saryrn when she grants cipher
    # (poknowledge/Grand_Librarian_Maelin.lua:15-20).
    @property
    def saryrn_done(self):
        return self.has('saryrn') or self.has('cipher')

    @property
    def mmarr_done(self):
        return self.has('mmarr') or self.has('cipher')

    # Maelin deletes mmarr_book and karana when she grants zebuxoruk "1"
    # (Grand_Librarian_Maelin.lua:37-42).
    @property
    def book_done(self):
        return self.has('mmarr_book') or self.has('zebuxoruk')

    @property
    def karana(self):
        return 4 if self.has('zebuxoruk') else self.num('karana')

    # pofire "2" is only granted when zeks is "7" (solrotower/A_Planar_Projection.lua:13,
    # Seer_Mal_Nae-Shi.lua:135), and the Seer stops printing zeks then (line 312).
    # zebuxoruk "2" also needs zeks "7" (Grand_Librarian_Maelin.lua:57).
    @property
    def zeks(self):
        if self.raw.get('pofire') == '2' or self.raw.get('zebuxoruk') == '2':
            return max(self.num('zeks'), 7)
        return self.num('zeks')

    @property
    def vallon_done(self):
        return self.zeks in (3, 5, 6, 7)

    @property
    def tallon_done(self):
        return self.zeks in (4, 5, 6, 7)

    @property
    def hoh_all(self):
        return self.raw.get('hohtrials') == '111'

    @property
    def sol_all(self):
        return self.raw.get('sol_room') == '11111'


# ---------------------------------------------------------------------------
# Zone access.  Each zone lists how the scripts set its zone flag; 'level' is
# the level at which the Plane of Tranquility portal lets a character through
# without the quest flags (potranquility/player.lua lines 1-4 and 90).
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ZoneRule:
    zone_id: int
    short_name: str
    requirement: str
    route: str
    source: str
    test: object = None  # Flags -> bool; None means the zone has no zone flag
    level: int = None
    key_item: str = None
    seer_hidden: bool = False  # the deciding flag is not printed by the Seer


ZONE_GROUPS = (
    ('No zone flag needed', (
        ZoneRule(201, 'pojustice', 'None', 'Plane of Knowledge or Plane of Tranquility', 'zone.flag_needed is empty'),
        ZoneRule(204, 'ponightmare', 'None', 'Plane of Tranquility', 'zone.flag_needed is empty'),
        ZoneRule(205, 'podisease', 'None', 'Plane of Tranquility', 'zone.flag_needed is empty'),
        ZoneRule(206, 'poinnovation', 'None', 'Plane of Tranquility', 'zone.flag_needed is empty'),
    )),
    ('Reached from the open planes', (
        ZoneRule(221, 'nightmareb', 'Thelin flag past "1" (help Thelin in the maze)',
                 'Click the portal in the Plane of Nightmares', 'ponightmare/player.lua:5-13',
                 lambda f: f.num('thelin') > 1),
        ZoneRule(214, 'potactics', 'Zeks flag "2" or higher (Giwin, after the Manaetic Behemoth)',
                 'Plane of Tranquility portal', 'potranquility/player.lua:84-97',
                 lambda f: f.zeks >= 2, level=60, key_item='Completed Diaku Emblem'),
    )),
    ('Tier two', (
        ZoneRule(208, 'povalor', 'Mavuin flag "3"',
                 'Plane of Tranquility portal (also flags Plane of Storms)', 'potranquility/player.lua:10-20',
                 lambda f: f.num('mavuin') >= 3, level=55),
        ZoneRule(210, 'postorms', 'Mavuin flag "3"',
                 'Plane of Tranquility portal (also flags Plane of Valor)', 'potranquility/player.lua:10-20',
                 lambda f: f.num('mavuin') >= 3, level=55),
        ZoneRule(200, 'codecay', 'Grummus flag (hail the Planar Projection after Grummus dies)',
                 'Zone in from the Plane of Disease once; after that the Plane of Tranquility portal works',
                 'podisease/player.lua:1-5, potranquility/player.lua:22-38',
                 lambda f: f.has('grummus'), level=55, key_item='Bangle of Disease Warding'),
        ZoneRule(207, 'potorment', 'Fuirstel flag "5" and Thelin flag "4"',
                 'Plane of Tranquility portal', 'potranquility/player.lua:40-52',
                 lambda f: f.num('fuirstel') >= 5 and f.num('thelin') >= 4, level=55, key_item='Symbol of Torment'),
    )),
    ('Tier three', (
        ZoneRule(211, 'hohonora', "Aerin`Dar flag (hail the Planar Projection after Aerin`Dar dies, with the Mavuin flag)",
                 'Click the Halls of Honor portal in the Plane of Valor; after that the Plane of Tranquility portal works',
                 'povalor/player.lua:5-27, potranquility/player.lua:66-82',
                 lambda f: f.num('aerindar') >= 1, level=62, key_item='Ring of Marr', seer_hidden=True),
        ZoneRule(220, 'hohonorb', 'All three Halls of Honor trials (hohtrials "111")',
                 'Click the portal in the Halls of Honor', 'hohonora/player.lua:1-19',
                 lambda f: f.hoh_all),
        ZoneRule(209, 'bothunder', 'Askr\'s Talisman (Karana flag "2") with the Mavuin flag, or Karana flag "3" or higher',
                 'Touch the shrine in the Plane of Storms (sets Karana "3"); after that the Plane of Tranquility portal works',
                 'postorms/player.lua:1-27, potranquility/player.lua:54-64',
                 lambda f: (f.karana >= 2 and f.num('mavuin') >= 3) or f.karana >= 3, level=62),
    )),
    ('Tier four', (
        ZoneRule(212, 'solrotower', 'Cipher of Druzzil and Zeks flag "6" or higher',
                 'Plane of Tranquility portal', 'potranquility/player.lua:99-109',
                 lambda f: f.has('cipher') and f.zeks >= 6),
    )),
    ('Elemental', (
        ZoneRule(217, 'pofire', 'Plane of Fire flag "2" (hail the Planar Projection after Solusek Ro dies)',
                 "Fall into the Lava Well in Solusek Ro's chamber once; after that the Plane of Tranquility portal works",
                 'solrotower/player.lua:102-105, potranquility/player.lua:111-123',
                 lambda f: f.raw.get('pofire') == '2'),
        ZoneRule(215, 'poair', 'Zebuxoruk flag "2"', 'Plane of Tranquility portal (flags Air, Water and Earth together)',
                 'potranquility/player.lua:125-136', lambda f: f.raw.get('zebuxoruk') == '2'),
        ZoneRule(216, 'powater', 'Zebuxoruk flag "2"', 'Plane of Tranquility portal (flags Air, Water and Earth together)',
                 'potranquility/player.lua:125-136', lambda f: f.raw.get('zebuxoruk') == '2'),
        ZoneRule(218, 'poeartha', 'Zebuxoruk flag "2"', 'Plane of Tranquility portal (flags Air, Water and Earth together)',
                 'potranquility/player.lua:125-136', lambda f: f.raw.get('zebuxoruk') == '2'),
        ZoneRule(222, 'poearthb', 'Earth key flag (hail the Planar Projection after A Mystical Arbitor of Earth dies)',
                 'Click a portal in the Plane of Earth', 'poeartha/player.lua:1-13, poeartha/A_Planar_Projection.lua:62-72',
                 lambda f: f.has('earthb_key'), seer_hidden=True),
    )),
    ('Plane of Time', (
        ZoneRule(219, 'potimea', 'Plane of Time flag',
                 "Click Meldrath's time machine in the Plane of Innovation with Zebuxoruk \"2\" and the Quintessence of Elements",
                 'poinnovation/player.lua:17-26', lambda f: f.has('time')),
        ZoneRule(223, 'potimeb', 'Plane of Time flag', 'Set together with the Plane of Time A flag',
                 'poinnovation/player.lua:17-26', lambda f: f.has('time')),
    )),
)
ZONE_IDS = tuple(rule.zone_id for _, rules in ZONE_GROUPS for rule in rules)

# Flags that only a script inside the zone sets.  Holding one means the
# character has been in the zone, so it has the zone flag: zoning in needs it
# (zone/zoning.cpp, flag_needed checks) and no quest script clears zone flags;
# only the GM #flagedit command does (zone/gm_commands/flagedit.cpp).
ENTERED = {
    200: lambda f: f.has('bertox_key') or f.has('cl_bertox') or f.num('fuirstel') >= 4,   # codecay/Tarkil_Adan.lua, codecay/A_Planar_Projection.lua
    207: lambda f: f.num('tylis') >= 2 or f.has('cl_keeper') or f.saryrn_done or f.has('cl_saryrn'),  # potorment/#Tylis_Newleaf.lua, potorment/A_Planar_Projection.lua
    208: lambda f: f.num('aerindar') >= 1,                                                  # povalor/A_Planar_Projection.lua, povalor/player.lua
    209: lambda f: f.karana >= 4 or f.has('cl_karana'),                                      # bothunder/Karana.lua
    210: lambda f: f.karana >= 1,                                                            # postorms/Askr_the_Lost.lua
    211: lambda f: '1' in (f.raw.get('hohtrials') or '') or f.num('aerindar') >= 2,          # hohonora/encounters/*.lua, povalor/player.lua:17-26
    212: lambda f: '1' in (f.raw.get('sol_room') or '') or f.raw.get('pofire') == '2' or f.has('cl_solusek'),  # solrotower/player.lua, solrotower/A_Planar_Projection.lua
    214: lambda f: f.zeks >= 3 or f.has('cl_vallon') or f.has('cl_tallon') or f.has('cl_rallos'),  # potactics/2143*.lua
    218: lambda f: f.has('earthb_key'),                                                      # poeartha/A_Planar_Projection.lua
    220: lambda f: f.mmarr_done or f.book_done or f.has('cl_mmarr') or f.has('cl_mmarr_book'),  # hohonorb/A_Planar_Projection.lua
    221: lambda f: f.num('thelin') >= 3 or f.has('cl_terris'),                               # nightmareb/A_Planar_Projection.lua
}


def zone_access(flags: Flags, zone_flags=None, level=None):
    """
    Status of each zone, grouped.

    zone_flags and level come from the database in auto-load mode and are None
    for pasted Seer text.  Status is one of:
      'open'     the zone has no zone flag
      'flagged'  a character_zone_flags row exists
      'ready'    the quest flags are met (the route sets the zone flag), or a
                 flag earned inside the zone shows the character has it
      'level'    the character is high enough for the portal's level test
      'locked'   neither
    """
    groups = []
    for label, rules in ZONE_GROUPS:
        zones = []
        for rule in rules:
            # With the database's zone flags in hand, those decide; ENTERED is for pasted text.
            entered = ENTERED.get(rule.zone_id) if zone_flags is None else None
            if rule.test is None:
                status = 'open'
            elif zone_flags is not None and rule.zone_id in zone_flags:
                status = 'flagged'
            elif rule.test(flags) or (entered is not None and entered(flags)):
                status = 'ready'
            elif rule.level is not None and level is not None and level >= rule.level:
                status = 'level'
            else:
                status = 'locked'
            zones.append({'rule': rule, 'status': status,
                          'unknown': status == 'locked' and rule.seer_hidden and zone_flags is None})
        groups.append({'label': label, 'zones': zones})
    return groups


# ---------------------------------------------------------------------------
# Steps.  Each step is what one script does, in order within its chain.
# 'hidden' marks steps whose flag the Seer never prints, so pasted text cannot
# show them done.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Step:
    chain: str
    text: str
    source: str
    done: object       # Flags -> bool
    available: object  # Flags -> bool
    needs: str = ''
    hidden: object = False  # bool, or Flags -> bool: the Seer does not print this step's flag
    zone: int = None   # the step happens in this zone, so it also needs access to it


def _wings_hidden(flags):
    # The Seer lists the five wings only while pofire is "1" (Seer_Mal_Nae-Shi.lua:269-291).
    return flags.raw.get('pofire') != '1'


STEPS = (
    # Plane of Justice
    Step('justice', 'Hail Mavuin in the Plane of Justice and say "information".', 'pojustice/#Mavuin.lua:21-26',
         lambda f: f.num('mavuin') >= 1, lambda f: True),
    Step('justice', 'Finish one trial of the Tribunal so you carry its Mark, then say "Mavuin" to The Tribunal. One Mark is enough.',
         'pojustice/The_Tribunal.lua:47-56, 192-203',
         lambda f: f.num('mavuin') >= 2, lambda f: f.num('mavuin') >= 1, 'Mavuin flag "1"'),
    Step('justice', 'Hail Mavuin again.', 'pojustice/#Mavuin.lua:7-12',
         lambda f: f.num('mavuin') >= 3, lambda f: f.num('mavuin') >= 2, 'Mavuin flag "2"'),

    # Disease and the Crypt of Decay
    Step('disease', 'Say "ward" to Adler Fuirstel in the Plane of Tranquility.', 'potranquility/Adler_Fuirstel.lua:22-27',
         lambda f: f.num('fuirstel') >= 1, lambda f: True),
    Step('disease', 'Kill Grummus in the Plane of Disease and hail the Planar Projection. Without the Adler flag you get only a checklist flag; the Seer converts it later.',
         'podisease/#Grummus.lua:1, podisease/A_Planar_Projection.lua:59-91',
         lambda f: f.num('fuirstel') >= 2 and f.has('grummus'), lambda f: True),
    Step('disease', 'Hail Elder Fuirstel in the Plane of Tranquility.', 'potranquility/Elder_Fuirstel.lua:9-14',
         lambda f: f.num('fuirstel') >= 3, lambda f: f.num('fuirstel') >= 2, 'Fuirstel flag "2"'),
    Step('disease', 'In the Crypt of Decay, kill High Priest Ultor Szanvon and hail Tarkil Adan for the key to the lower depths.',
         'codecay/#High_Priest_Ultor_Szanvon.lua:20-21, codecay/Tarkil_Adan.lua:62-79',
         lambda f: f.has('bertox_key') or f.num('fuirstel') >= 4 or f.has('cl_bertox'),
         lambda f: True, 'access to the Crypt of Decay', hidden=True, zone=200),
    Step('disease', 'Kill Bertoxxulous and hail the Planar Projection.', 'codecay/encounters/Bertox.lua:23, codecay/A_Planar_Projection.lua:55-86',
         lambda f: f.num('fuirstel') >= 4, lambda f: f.num('fuirstel') >= 3, 'Fuirstel flag "3" and the Tarkil Adan key', zone=200),
    Step('disease', 'Hail Elder Fuirstel again.', 'potranquility/Elder_Fuirstel.lua:16-21',
         lambda f: f.num('fuirstel') >= 5, lambda f: f.num('fuirstel') >= 4, 'Fuirstel flag "4"'),

    # Nightmares
    Step('nightmare', 'Say "tortured by nightmares" to Adroha Jezith in the Plane of Tranquility.', 'potranquility/Adroha_Jezith.lua:19-24',
         lambda f: f.num('thelin') >= 1, lambda f: True),
    Step('nightmare', 'Hail Thelin Poxbourne at the end of the maze event in the Plane of Nightmares.', 'ponightmare/encounters/Maze.lua:434-455',
         lambda f: f.num('thelin') >= 2, lambda f: f.num('thelin') >= 1, 'Thelin flag "1"'),
    Step('nightmare', 'Kill Terris Thule in the Lair of Terris Thule and hail the Planar Projection.', 'nightmareb/Terris_Thule.lua:5, nightmareb/A_Planar_Projection.lua:55-83',
         lambda f: f.num('thelin') >= 3, lambda f: f.num('thelin') >= 2, 'Thelin flag "2"'),
    Step('nightmare', 'Hail Elder Poxbourne in the Plane of Tranquility.', 'potranquility/Elder_Poxbourne.lua:5-11',
         lambda f: f.num('thelin') >= 4, lambda f: f.num('thelin') >= 3, 'Thelin flag "3"'),

    # Torment
    Step('torment', 'Say "will go" to Fahlia Shadyglade in the Plane of Tranquility.', 'potranquility/Fahlia_Shadyglade.lua:39-49',
         lambda f: f.num('tylis') >= 1 or f.saryrn_done, lambda f: f.num('thelin') >= 4 and f.num('fuirstel') >= 5,
         'Thelin flag "4" and Fuirstel flag "5"'),
    Step('torment', 'Kill The Keeper of Sorrows and hail Tylis Newleaf.', 'potorment/The_Keeper_of_Sorrows.lua:3, potorment/#Tylis_Newleaf.lua:14-46',
         lambda f: f.num('tylis') >= 2, lambda f: f.num('tylis') >= 1, 'Tylis flag "1"'),
    Step('torment', 'Kill Saryrn and hail the Planar Projection.', 'potorment/Saryrn.lua:1, potorment/A_Planar_Projection.lua:55-80',
         lambda f: f.saryrn_done, lambda f: f.num('tylis') >= 2, 'Tylis flag "2"'),

    # Innovation
    Step('innovation', 'Give Nitram Anizok his three parts, kill Xanamech Nezmirthafen and hail Nitram. This opens the factory door.',
         'poinnovation/Nitram_Anizok.lua:57-71, 96-123, poinnovation/player.lua:11-15',
         lambda f: f.has('poi_door'), lambda f: True),
    Step('innovation', 'Say "test the machine" to Giwin Mirakon in the Plane of Innovation.', 'poinnovation/Giwin_Mirakon.lua:17-20',
         lambda f: f.zeks >= 1, lambda f: True, hidden=True),
    Step('innovation', 'Kill the Manaetic Behemoth and hail Giwin Mirakon.', 'poinnovation/encounters/Behemoth.lua:5-6, poinnovation/#Giwin_Mirakon.lua:56-85',
         lambda f: f.zeks >= 2, lambda f: f.zeks >= 1, 'Zeks flag "1"'),

    # Drunder
    Step('tactics', 'Kill Vallon Zek and hail the Planar Projection.', 'potactics/214317.lua:3, potactics/214324.lua',
         lambda f: f.vallon_done, lambda f: f.zeks >= 2, 'Zeks flag "2"'),
    Step('tactics', 'Kill Tallon Zek and hail the Planar Projection.', 'potactics/214026.lua:3-7, potactics/214323.lua',
         lambda f: f.tallon_done, lambda f: f.zeks >= 2, 'Zeks flag "2"'),
    Step('tactics', 'Say "information" to Grand Librarian Maelin in the Plane of Knowledge.', 'poknowledge/Grand_Librarian_Maelin.lua:63-77',
         lambda f: f.zeks >= 6, lambda f: f.zeks == 5 and f.has('cipher'), 'both Zek notes and the Cipher of Druzzil'),
    Step('tactics', 'Kill Rallos Zek the Warlord and hail the Planar Projection.', 'potactics/encounters/Rallos.lua:428-430, potactics/214322.lua',
         lambda f: f.zeks >= 7, lambda f: f.zeks >= 6, 'Zeks flag "6"'),

    # Valor and Honor
    Step('valor', "Kill Aerin`Dar in the Plane of Valor and hail the Planar Projection.", 'povalor/#Aerin-Dar.lua:1, povalor/A_Planar_Projection.lua:55-67',
         lambda f: f.num('aerindar') >= 1, lambda f: f.num('mavuin') >= 3, 'Mavuin flag "3"', hidden=True),
    # The projection's flag (aerindar "1") is never printed (Seer line 11, 217), so
    # pasted text offers this step once the Mavuin flag the projection needs is there.
    Step('valor', "Click the Halls of Honor portal in the Plane of Valor (after hailing Aerin`Dar's projection).", 'povalor/player.lua:5-27',
         lambda f: f.num('aerindar') >= 2, lambda f: f.num('aerindar') >= 1 or (f.from_seer and f.num('mavuin') >= 3),
         "the Aerin`Dar projection flag"),
    Step('valor', "Complete Trydan Faye's trial (Rydda`Dar) in the Halls of Honor.", 'hohonora/encounters/RyddaDar.lua:58-75',
         lambda f: f.digit('hohtrials', 0), lambda f: True, 'access to the Halls of Honor', zone=211),
    Step('valor', "Complete Rhaliq Trell's trial (the villagers).", 'hohonora/encounters/Villagers.lua:85-100',
         lambda f: f.digit('hohtrials', 1), lambda f: True, 'access to the Halls of Honor', zone=211),
    Step('valor', "Complete Alekson Garn's trial (the nomads).", 'hohonora/encounters/Crazed.lua:108-122',
         lambda f: f.digit('hohtrials', 2), lambda f: True, 'access to the Halls of Honor', zone=211),
    Step('valor', 'Kill Lord Mithaniel Marr in the Temple of Marr and hail the Planar Projection.', 'hohonorb/Lord_Mithaniel_Marr.lua:1, hohonorb/A_Planar_Projection.lua:55-91',
         lambda f: f.mmarr_done and f.book_done, lambda f: f.hoh_all, 'all three trials'),

    # Storms and Thunder
    Step('storms', "Give Askr the Lost in the Plane of Storms Askr's Sealed Bag of Verity.", 'postorms/Askr_the_Lost.lua:170-179',
         lambda f: f.karana >= 1, lambda f: True, 'access to the Plane of Storms', zone=210),
    Step('storms', 'Give Askr the Lost the Esoteric Meld.', 'postorms/Askr_the_Lost.lua:181-192',
         lambda f: f.karana >= 2, lambda f: f.karana >= 1, 'Karana flag "1"', zone=210),
    Step('storms', 'Touch the shrine in the Plane of Storms to enter the Bastion of Thunder.', 'postorms/player.lua:1-27',
         lambda f: f.karana >= 3, lambda f: f.karana >= 2 and f.num('mavuin') >= 3, 'Karana flag "2" and Mavuin flag "3"',
         hidden=lambda f: f.karana == 2),
    Step('storms', 'Say "follow the path of the Fallen" to Karana in the Bastion of Thunder.', 'bothunder/Karana.lua:55-80',
         lambda f: f.karana >= 4, lambda f: f.karana >= 3 or (f.from_seer and f.karana == 2), 'Karana flag "3"', zone=209),

    # Maelin
    Step('maelin', 'Hail Grand Librarian Maelin in the Plane of Knowledge for the Cipher of Druzzil.', 'poknowledge/Grand_Librarian_Maelin.lua:15-20',
         lambda f: f.has('cipher'), lambda f: f.has('mmarr') and f.has('saryrn'), 'the Saryrn and Mithaniel Marr flags'),
    Step('maelin', 'Say "lore" to Maelin.', 'poknowledge/Grand_Librarian_Maelin.lua:37-42',
         lambda f: f.num('zebuxoruk') >= 1, lambda f: f.has('mmarr_book') and f.karana >= 4, "Mithaniel Marr's book and Karana flag \"4\""),
    Step('maelin', 'Say "information" to Maelin.', 'poknowledge/Grand_Librarian_Maelin.lua:57-61',
         lambda f: f.num('zebuxoruk') >= 2, lambda f: f.num('zebuxoruk') == 1 and f.zeks >= 7, 'Zebuxoruk flag "1" and Zeks flag "7"'),

    # Solusek Ro
    Step('solro', 'Say "portal\'s destination" to Miak the Searedsoul in the Plane of Tranquility.', 'potranquility/Miak_the_Searedsoul.lua:25-34',
         lambda f: f.num('pofire') >= 1, lambda f: True),
    Step('solro', 'Kill Xuzl in the Tower of Solusek Ro and touch the flaming cauldron that appears.', 'solrotower/Xuzl.lua:2, solrotower/player.lua:79-90',
         lambda f: f.digit('sol_room', 0) or f.raw.get('pofire') == '2', lambda f: True, 'access to the Tower of Solusek Ro',
         hidden=_wings_hidden, zone=212),
    Step('solro', 'Kill Arlyxir and touch the flaming cauldron.', 'solrotower/Arlyxir.lua:2, solrotower/player.lua:40-51',
         lambda f: f.digit('sol_room', 1) or f.raw.get('pofire') == '2', lambda f: True, 'access to the Tower of Solusek Ro',
         hidden=_wings_hidden, zone=212),
    Step('solro', 'Kill The Protector of Dresolik and touch the flaming cauldron.', 'solrotower/The_Protector_of_Dresolik.lua:2, solrotower/player.lua:53-64',
         lambda f: f.digit('sol_room', 2) or f.raw.get('pofire') == '2', lambda f: True, 'access to the Tower of Solusek Ro',
         hidden=_wings_hidden, zone=212),
    Step('solro', 'Kill Rizlona and touch the flaming cauldron.', 'solrotower/#Rizlona.lua:2, solrotower/player.lua:27-38',
         lambda f: f.digit('sol_room', 3) or f.raw.get('pofire') == '2', lambda f: True, 'access to the Tower of Solusek Ro',
         hidden=_wings_hidden, zone=212),
    Step('solro', 'Kill Jiva and touch the flaming cauldron.', 'solrotower/Jiva.lua:26, solrotower/player.lua:66-77',
         lambda f: f.digit('sol_room', 4) or f.raw.get('pofire') == '2', lambda f: True, 'access to the Tower of Solusek Ro',
         hidden=_wings_hidden, zone=212),
    Step('solro', "Kill Solusek Ro and hail the Planar Projection. His chamber's runes need all five cauldrons and Zeks flag \"7\".",
         'solrotower/player.lua:4-25, solrotower/Solusek_Ro.lua:28-29, solrotower/A_Planar_Projection.lua:55-80',
         lambda f: f.raw.get('pofire') == '2', lambda f: f.num('pofire') >= 1 and f.sol_all and f.zeks >= 7,
         'Miak\'s flag, all five cauldrons and Zeks flag "7"', zone=212),

    # Elemental planes
    Step('elemental', 'In the Plane of Earth, kill A Mystical Arbitor of Earth and hail the Planar Projection for the key to the second Plane of Earth zone.',
         'poeartha/A_Mystical_Arbitor_of_Earth.lua:1, poeartha/A_Planar_Projection.lua:62-72',
         lambda f: f.has('earthb_key'), lambda f: True, 'access to the Plane of Earth', hidden=True, zone=218),

    # Time
    Step('time', "Carry the Quintessence of Elements, ask Chronographer Muon in the Plane of Innovation to send you to the time machine, and click it.",
         'poinnovation/#Chronographer_Muon.lua:26-35, poinnovation/player.lua:17-26',
         lambda f: f.has('time'), lambda f: f.raw.get('zebuxoruk') == '2', 'Zebuxoruk flag "2" and the Quintessence of Elements'),
)

# Checklist flags the Seer converts on "unlock memories" (Seer_Mal_Nae-Shi.lua:45-138,
# 337-366): checklist flag -> (required flag, required value, label).
# cl_vallon and cl_tallon also convert from zeks "4" and "3" (lines 343-353).
UNLOCKS = {
    'cl_grummus': ('fuirstel', ('1',), 'Grummus'),
    'cl_maze': ('thelin', ('1',), 'the Nightmares maze'),
    'cl_behemoth': ('zeks', ('1',), 'the Manaetic Behemoth'),
    'cl_terris': ('thelin', ('2',), 'Terris Thule'),
    'cl_bertox': ('fuirstel', ('3',), 'Bertoxxulous'),
    'cl_keeper': ('tylis', ('1',), 'The Keeper of Sorrows'),
    'cl_saryrn': ('tylis', ('2',), 'Saryrn'),
    'cl_vallon': ('zeks', ('2', '4'), 'Vallon Zek'),
    'cl_tallon': ('zeks', ('2', '3'), 'Tallon Zek'),
    'cl_rallos': ('zeks', ('6',), 'Rallos Zek the Warlord'),
    'cl_karana': ('karana', ('3',), 'Karana'),
    'cl_mmarr': ('hohtrials', ('111',), 'Lord Mithaniel Marr'),
    'cl_mmarr_book': ('hohtrials', ('111',), "Lord Mithaniel Marr's book"),
    'cl_solusek': ('zeks', ('7',), 'Solusek Ro'),
}


def checklist(flags: Flags):
    """Checklist flags held: which the Seer would convert now, and which still wait for their prerequisite."""
    ready, waiting = [], []
    for name, (required, values, label) in UNLOCKS.items():
        if not flags.has(name):
            continue
        current = flags.raw.get(required)
        if required == 'zeks':
            current = str(flags.zeks) if flags.zeks else None
        (ready if current in values else waiting).append(label)
    return ready, waiting


ACCESSIBLE = ('open', 'flagged', 'ready', 'level')


def evaluate(state: dict, zone_flags=None, level=None, from_seer=True):
    """
    Everything the page shows for one set of qglobals.

    from_seer is True for pasted Seer text (steps whose flag the Seer never
    prints are reported as unknown) and False for qglobals read from the
    database, where zone_flags and level are known too.
    """
    flags = Flags(state, from_seer=from_seer)
    zones = zone_access(flags, zone_flags=zone_flags, level=level)
    zone_status = {entry['rule'].zone_id: entry['status'] for group in zones for entry in group['zones']}
    chain_labels = dict(CHAINS)
    done, now, blocked, unknown = [], [], [], []
    for step in STEPS:
        item = {'chain': chain_labels[step.chain], 'text': step.text, 'source': step.source, 'needs': step.needs}
        hidden = step.hidden(flags) if callable(step.hidden) else step.hidden
        if step.done(flags):
            done.append(item)
        elif hidden and from_seer:
            unknown.append(item)
        elif step.available(flags) and (step.zone is None or zone_status.get(step.zone) in ACCESSIBLE):
            now.append(item)
        else:
            blocked.append(item)
    ready, waiting = checklist(flags)
    return {
        'zones': zones,
        'done': done,
        'now': now,
        'blocked': blocked,
        'unknown': unknown,
        'unlock_ready': ready,
        'unlock_waiting': waiting,
        'steps_done': len(done),
        'steps_total': len(STEPS),
    }


def phrase_groups(checked=()):
    """Seer lines grouped by chain for the checkbox list."""
    checked = set(checked)
    groups = []
    for chain, label in CHAINS:
        phrases = [{'phrase': phrase, 'checked': phrase.key in checked}
                   for phrase in SEER_PHRASES if phrase.chain == chain]
        if phrases:
            groups.append({'label': label, 'phrases': phrases})
    return groups
