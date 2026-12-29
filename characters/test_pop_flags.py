from django.test import SimpleTestCase

from characters import pop_flags
from characters.pop_flags import (
    PHRASES_BY_KEY, SEER_PHRASES, evaluate, match_phrases, normalize, state_from_phrases, state_from_rows,
)
from characters.pop_flags_view import _parse_level


def seer_log(*keys):
    """A log as the client writes it: one timestamped line per Seer message."""
    return '\n'.join(f'[Mon Dec 28 20:15:{i:02d} 2026] {PHRASES_BY_KEY[key].text}' for i, key in enumerate(keys))


def zone_status(result, short_name):
    for group in result['zones']:
        for entry in group['zones']:
            if entry['rule'].short_name == short_name:
                return entry['status']
    raise KeyError(short_name)


def step_texts(result, section):
    return [item['text'] for item in result[section]]


def section_of(result, fragment):
    for section in ('done', 'now', 'blocked', 'unknown'):
        if any(fragment in item['text'] for item in result[section]):
            return section
    raise KeyError(fragment)


class PhraseTableTests(SimpleTestCase):
    def test_keys_are_unique(self):
        self.assertEqual(len(PHRASES_BY_KEY), len(SEER_PHRASES))

    def test_no_phrase_contains_another(self):
        """A phrase inside another would match whenever the longer one is pasted."""
        normalized = [(p.key, normalize(p.text)) for p in SEER_PHRASES]
        for key, text in normalized:
            for other_key, other in normalized:
                if key != other_key:
                    self.assertNotIn(text, other, f'{key} is inside {other_key}')

    def test_every_phrase_sets_a_known_flag(self):
        for phrase in SEER_PHRASES:
            self.assertTrue(phrase.sets, phrase.key)
            for name in phrase.sets:
                self.assertIn(name, pop_flags.ALL_FLAGS, phrase.key)

    def test_cl_aerindar_is_not_parsed(self):
        """No script sets cl_aerindar, so its Seer lines can never print."""
        self.assertFalse(any('cl_aerindar' in p.key for p in SEER_PHRASES))


class MatchTests(SimpleTestCase):
    def test_matches_timestamped_log_lines(self):
        log = seer_log('mavuin3', 'thelin4', 'fuirstel5') + '\n[Mon Dec 28 20:16:00 2026] You say, \'guided meditation\''
        self.assertEqual(match_phrases(log), ['mavuin3', 'thelin4', 'fuirstel5'])

    def test_backticks_case_and_wrapped_lines(self):
        text = PHRASES_BY_KEY['aerindar2'].text.replace('`', "'").upper()
        wrapped = text.replace(' and proven ', '\n and proven\n')
        self.assertEqual(match_phrases(wrapped), ['aerindar2'])

    def test_partial_line_does_not_match(self):
        self.assertEqual(match_phrases('Mavuin is grateful to you for taking his case before the Tribunal.'), [])

    def test_nothing_from_empty(self):
        self.assertEqual(match_phrases(''), [])
        self.assertEqual(match_phrases(None), [])


class StateTests(SimpleTestCase):
    def test_series_keep_highest(self):
        self.assertEqual(state_from_phrases(['fuirstel1', 'fuirstel3']), {'fuirstel': '3'})

    def test_both_zek_notes_mean_five(self):
        self.assertEqual(state_from_phrases(['zeks_vallon', 'zeks_tallon'])['zeks'], '5')
        self.assertEqual(state_from_phrases(['zeks_vallon'])['zeks'], '3')
        self.assertEqual(state_from_phrases(['zeks_tallon'])['zeks'], '4')

    def test_unlocked_zek_note_plus_other_note(self):
        self.assertEqual(state_from_phrases(['cl_tallon_unlocked', 'zeks_vallon'])['zeks'], '5')

    def test_trials_merge_by_position(self):
        self.assertEqual(state_from_phrases(['hoh1', 'hoh3'])['hohtrials'], '101')
        self.assertEqual(state_from_phrases(['hoh_all'])['hohtrials'], '111')

    def test_wings_merge_by_position(self):
        keys = ['sol_xuzl', 'sol_arlyxir', 'sol_dresolik', 'sol_rizlona', 'sol_jiva']
        self.assertEqual(state_from_phrases(keys)['sol_room'], '11111')
        self.assertEqual(state_from_phrases(['sol_jiva'])['sol_room'], '00001')

    def test_locked_lines_set_checklist_flags(self):
        self.assertEqual(state_from_phrases(['cl_terris_locked']), {'cl_terris': '1'})

    def test_rows_keep_only_pop_flags(self):
        rows = [('mavuin', '3'), ('some_other_quest', '1'), ('cl_rallos', 1)]
        self.assertEqual(state_from_rows(rows), {'mavuin': '3', 'cl_rallos': '1'})


class ZoneAccessTests(SimpleTestCase):
    def test_new_character(self):
        result = evaluate({})
        for short in ('pojustice', 'ponightmare', 'podisease', 'poinnovation'):
            self.assertEqual(zone_status(result, short), 'open')
        for short in ('povalor', 'postorms', 'codecay', 'potorment', 'solrotower', 'pofire', 'potimea'):
            self.assertEqual(zone_status(result, short), 'locked')

    def test_mavuin_opens_valor_and_storms(self):
        result = evaluate({'mavuin': '3'})
        self.assertEqual(zone_status(result, 'povalor'), 'ready')
        self.assertEqual(zone_status(result, 'postorms'), 'ready')
        self.assertEqual(zone_status(evaluate({'mavuin': '2'}), 'povalor'), 'locked')

    def test_torment_needs_both_chains(self):
        self.assertEqual(zone_status(evaluate({'fuirstel': '5'}), 'potorment'), 'locked')
        self.assertEqual(zone_status(evaluate({'thelin': '4'}), 'potorment'), 'locked')
        self.assertEqual(zone_status(evaluate({'fuirstel': '5', 'thelin': '4'}), 'potorment'), 'ready')

    def test_grummus_flag_opens_crypt(self):
        self.assertEqual(zone_status(evaluate({'grummus': '1'}), 'codecay'), 'ready')

    def test_nightmareb_after_maze(self):
        self.assertEqual(zone_status(evaluate({'thelin': '1'}), 'nightmareb'), 'locked')
        self.assertEqual(zone_status(evaluate({'thelin': '2'}), 'nightmareb'), 'ready')

    def test_bastion_via_shrine_needs_mavuin(self):
        self.assertEqual(zone_status(evaluate({'karana': '2'}), 'bothunder'), 'locked')
        self.assertEqual(zone_status(evaluate({'karana': '2', 'mavuin': '3'}), 'bothunder'), 'ready')
        self.assertEqual(zone_status(evaluate({'zebuxoruk': '1'}), 'bothunder'), 'ready')

    def test_tower_needs_cipher_and_zeks_six(self):
        self.assertEqual(zone_status(evaluate({'zeks': '6'}), 'solrotower'), 'locked')
        self.assertEqual(zone_status(evaluate({'cipher': '1', 'zeks': '5'}), 'solrotower'), 'locked')
        self.assertEqual(zone_status(evaluate({'cipher': '1', 'zeks': '6'}), 'solrotower'), 'ready')

    def test_elemental_planes(self):
        result = evaluate({'zebuxoruk': '2'})
        for short in ('poair', 'powater', 'poeartha'):
            self.assertEqual(zone_status(result, short), 'ready')
        self.assertEqual(zone_status(result, 'pofire'), 'locked')
        self.assertEqual(zone_status(evaluate({'pofire': '2'}), 'pofire'), 'ready')

    def test_level_tests(self):
        self.assertEqual(zone_status(evaluate({}, level=55), 'povalor'), 'level')
        self.assertEqual(zone_status(evaluate({}, level=54), 'povalor'), 'locked')
        self.assertEqual(zone_status(evaluate({}, level=60), 'potactics'), 'level')
        self.assertEqual(zone_status(evaluate({}, level=61), 'hohonora'), 'locked')
        self.assertEqual(zone_status(evaluate({}, level=62), 'bothunder'), 'level')
        self.assertEqual(zone_status(evaluate({}, level=65), 'solrotower'), 'locked')
        self.assertEqual(zone_status(evaluate({}, level=65), 'pofire'), 'locked')

    def test_zone_flag_rows(self):
        result = evaluate({}, zone_flags={207, 212}, level=50, from_seer=False)
        self.assertEqual(zone_status(result, 'potorment'), 'flagged')
        self.assertEqual(zone_status(result, 'solrotower'), 'flagged')
        self.assertEqual(zone_status(result, 'povalor'), 'locked')

    def test_flags_earned_inside_a_zone_show_access(self):
        self.assertEqual(zone_status(evaluate({'hohtrials': '100'}), 'hohonora'), 'ready')
        self.assertEqual(zone_status(evaluate({'cl_terris': '1'}), 'nightmareb'), 'ready')
        self.assertEqual(zone_status(evaluate({'earthb_key': '1'}), 'poeartha'), 'ready')
        self.assertEqual(zone_status(evaluate({'karana': '1'}), 'postorms'), 'ready')
        self.assertEqual(zone_status(evaluate({'sol_room': '00100'}), 'solrotower'), 'ready')
        self.assertEqual(section_of(evaluate({'hohtrials': '101'}), "Rhaliq Trell"), 'now')

    def test_database_zone_flags_decide_in_auto_load(self):
        result = evaluate({'hohtrials': '100'}, zone_flags=set(), from_seer=False)
        self.assertEqual(zone_status(result, 'hohonora'), 'locked')

    def test_hidden_aerindar_flag(self):
        result = evaluate({'mavuin': '3'})
        entry = next(e for g in result['zones'] for e in g['zones'] if e['rule'].short_name == 'hohonora')
        self.assertTrue(entry['unknown'])
        db = evaluate({'mavuin': '3'}, zone_flags=set(), from_seer=False)
        entry = next(e for g in db['zones'] for e in g['zones'] if e['rule'].short_name == 'hohonora')
        self.assertFalse(entry['unknown'])


class StepTests(SimpleTestCase):
    def test_new_character_starts(self):
        result = evaluate({})
        self.assertEqual(section_of(result, 'say "information"'), 'now')
        self.assertEqual(section_of(result, 'Say "ward"'), 'now')
        self.assertEqual(section_of(result, 'Hail Mavuin again'), 'blocked')

    def test_one_tribunal_mark(self):
        self.assertEqual(section_of(evaluate({'mavuin': '1'}), 'say "Mavuin" to The Tribunal'), 'now')
        self.assertEqual(section_of(evaluate({'mavuin': '2'}), 'Hail Mavuin again'), 'now')

    def test_cipher_counts_deleted_flags(self):
        result = evaluate({'cipher': '1', 'tylis': '2', 'hohtrials': '111'})
        self.assertEqual(section_of(result, 'Kill Saryrn'), 'done')
        self.assertEqual(section_of(result, 'Cipher of Druzzil'), 'done')

    def test_zebuxoruk_counts_deleted_flags(self):
        result = evaluate({'zebuxoruk': '1'})
        self.assertEqual(section_of(result, 'follow the path of the Fallen'), 'done')

    def test_pofire_two_implies_rallos(self):
        result = evaluate({'pofire': '2', 'cipher': '1'})
        self.assertEqual(section_of(result, 'Kill Rallos Zek'), 'done')
        self.assertEqual(section_of(result, 'Kill Solusek Ro'), 'done')

    def test_hidden_steps_from_seer_but_not_from_database(self):
        state = {'mavuin': '3'}
        self.assertEqual(section_of(evaluate(state), 'test the machine'), 'unknown')
        self.assertEqual(section_of(evaluate(state, zone_flags=set(), from_seer=False), 'test the machine'), 'now')

    def test_karana_two_or_three(self):
        result = evaluate({'karana': '2', 'mavuin': '3'})
        self.assertEqual(section_of(result, 'Touch the shrine'), 'unknown')
        self.assertEqual(section_of(result, 'follow the path of the Fallen'), 'now')
        db = evaluate({'karana': '2', 'mavuin': '3'}, zone_flags=set(), from_seer=False)
        self.assertEqual(section_of(db, 'Touch the shrine'), 'now')
        self.assertEqual(section_of(db, 'follow the path of the Fallen'), 'blocked')

    def test_halls_portal_offered_from_seer_text(self):
        self.assertEqual(section_of(evaluate({'mavuin': '3'}), 'Click the Halls of Honor portal'), 'now')
        self.assertEqual(section_of(evaluate({'mavuin': '2'}), 'Click the Halls of Honor portal'), 'blocked')
        db = evaluate({'mavuin': '3'}, zone_flags=set(), from_seer=False)
        self.assertEqual(section_of(db, 'Click the Halls of Honor portal'), 'blocked')
        db = evaluate({'mavuin': '3', 'aerindar': '1'}, zone_flags=set(), from_seer=False)
        self.assertEqual(section_of(db, 'Click the Halls of Honor portal'), 'now')

    def test_steps_in_a_zone_need_access(self):
        self.assertEqual(section_of(evaluate({}), 'Trydan Faye'), 'blocked')
        self.assertEqual(section_of(evaluate({}, level=62), 'Trydan Faye'), 'now')
        self.assertEqual(section_of(evaluate({'aerindar': '2'}), 'Trydan Faye'), 'now')

    def test_wings_hidden_without_miak(self):
        self.assertEqual(section_of(evaluate({'cipher': '1', 'zeks': '6'}), 'Kill Xuzl'), 'unknown')
        self.assertEqual(section_of(evaluate({'cipher': '1', 'zeks': '6', 'pofire': '1'}), 'Kill Xuzl'), 'now')

    def test_solusek_ro_needs_everything(self):
        base = {'cipher': '1', 'pofire': '1', 'sol_room': '11111'}
        self.assertEqual(section_of(evaluate(dict(base, zeks='6')), 'Kill Solusek Ro'), 'blocked')
        self.assertEqual(section_of(evaluate(dict(base, zeks='7')), 'Kill Solusek Ro'), 'now')

    def test_counts(self):
        result = evaluate({})
        self.assertEqual(result['steps_total'], len(pop_flags.STEPS))
        self.assertEqual(result['steps_done'], 0)


class ChecklistTests(SimpleTestCase):
    def test_ready_and_waiting(self):
        result = evaluate({'cl_terris': '1', 'thelin': '2', 'cl_grummus': '1'})
        self.assertEqual(result['unlock_ready'], ['Terris Thule'])
        self.assertEqual(result['unlock_waiting'], ['Grummus'])

    def test_zek_brothers_convert_from_either_note(self):
        self.assertEqual(evaluate({'cl_vallon': '1', 'zeks': '4'})['unlock_ready'], ['Vallon Zek'])
        self.assertEqual(evaluate({'cl_tallon': '1', 'zeks': '3'})['unlock_ready'], ['Tallon Zek'])
        self.assertEqual(evaluate({'cl_tallon': '1', 'zeks': '5'})['unlock_waiting'], ['Tallon Zek'])


class LevelInputTests(SimpleTestCase):
    def test_parse_level(self):
        self.assertEqual(_parse_level('62'), 62)
        self.assertIsNone(_parse_level(''))
        self.assertIsNone(_parse_level('abc'))
        self.assertIsNone(_parse_level('0'))
        self.assertIsNone(_parse_level('66'))
