"""The Scroll source: which spells have one, its era, and quest rewards with an inferred era (item 16)."""
from unittest import mock

from django.template.loader import render_to_string
from django.test import SimpleTestCase

from spells import quest_rewards, scroll_eras as se
from spells.quest_rewards import reward_items, script_zone


class RewardParserTests(SimpleTestCase):
    def test_positional_item_argument(self):
        self.assertEqual(reward_items('e.other:QuestReward(e.self,0,0,0,0,15288,1000); -- Spell: Minor Shielding'),
                         [15288])

    def test_choose_random(self):
        src = 'e.other:QuestReward(e.self,0,math.random(10),math.random(5),0,eq.ChooseRandom(15202,15011),5000);'
        self.assertEqual(reward_items(src), [15202, 15011])

    def test_table_form(self):
        src = 'e.other:QuestReward(e.self,{itemid = eq.ChooseRandom(15270,15226),exp = 50});'
        self.assertEqual(reward_items(src), [15270, 15226])
        self.assertEqual(reward_items('e.other:QuestReward(e.self,{items = {15001, 15002}, exp = 15000})'),
                         [15001, 15002])

    def test_summon_item(self):
        self.assertEqual(reward_items('e.other:SummonItem(15093); e.other:SummonCursorItem(eq.ChooseRandom(1,2))'),
                         [15093, 1, 2])

    def test_money_experience_and_comments_are_not_items(self):
        self.assertEqual(reward_items('e.other:QuestReward(e.self,0,0,0,15030,0,15040) -- gives 15050'), [])
        self.assertEqual(reward_items('--[[ e.other:SummonItem(15060) ]] x = 1'), [])
        self.assertEqual(reward_items('e.other:Message(15, "QuestReward(e.self,0,0,0,0,15070)")'), [])

    def test_a_variable_is_not_seen(self):
        self.assertEqual(reward_items('e.other:QuestReward(e.self,0,0,0,0,reward,1000)'), [])

    def test_script_zone(self):
        self.assertEqual(script_zone('sharvahl/Some_Npc.lua'), 'sharvahl')
        self.assertIsNone(script_zone('global/global_player.lua'))
        self.assertIsNone(script_zone('lua_modules/items.lua'))

    def test_the_shipped_file_names_its_source(self):
        source = quest_rewards.quest_source()
        self.assertTrue(source['repository'])
        self.assertEqual(len(source['commit']), 40)


class EraSqlTests(SimpleTestCase):
    def test_start_and_end(self):
        self.assertEqual(se._start('a.min', 'z.expansion'), 'GREATEST(0, a.min, z.expansion)')
        self.assertEqual(se._end('a.max'), 'IF(a.max < 0, 99, a.max)')
        self.assertEqual(se._end('a.max', 'b.max'), 'LEAST(IF(a.max < 0, 99, a.max), IF(b.max < 0, 99, b.max))')

    def test_join_order_is_forced_only_for_small_lookups(self):
        captured = []

        class Cursor:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def execute(self, sql, params): captured.append(sql)
            def fetchall(self): return []

        with mock.patch.object(se, 'connections', {'game_database': mock.Mock(cursor=Cursor)}):
            se._query('loot', [1], None, False)
            se._query('loot', list(range(se.SMALL_LOOKUP + 1)), None, False)
        self.assertIn('STRAIGHT_JOIN', captured[0])
        self.assertNotIn('STRAIGHT_JOIN', captured[1])

    def test_npcs_with_no_spawn_point_count_only_when_a_script_names_them(self):
        captured = []

        class Cursor:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def execute(self, sql, params): captured.append((sql, params))
            def fetchall(self): return []

        with mock.patch.object(se, 'connections', {'game_database': mock.Mock(cursor=Cursor)}):
            with mock.patch.object(se, 'script_npcs', return_value=frozenset()):
                self.assertEqual(se._query('scripted loot', [15001], None, False), [])
            self.assertEqual(captured, [])
            with mock.patch.object(se, 'script_npcs', return_value=frozenset({162491})):
                se._query('scripted loot', [15001], None, False)
        sql, params = captured[0]
        self.assertIn('FLOOR(nt.id / 1000)', sql)
        self.assertIn('AND nt.id IN (%s)', sql)
        self.assertEqual(params, [15001, 162491])


class ScrollEraTests(SimpleTestCase):
    """scroll_eras with the database queries replaced."""

    def run_eras(self, rows_by_kind, rewards=None, zones=None, detail=False):
        def fake_query(kind, item_ids, content, detail):
            return rows_by_kind.get(kind, [])
        with mock.patch.object(se, '_scroll_items', return_value={15001: 10, 15002: 20, 15003: 30}), \
                mock.patch.object(se, '_query', side_effect=fake_query), \
                mock.patch.object(se, 'quest_rewards', side_effect=lambda items: {
                    i: s for i, s in (rewards or {}).items() if i in items}), \
                mock.patch.object(se, '_zones', return_value=zones or {}):
            return se.scroll_eras([10, 20, 30], detail=detail)

    def test_the_earliest_source_sets_the_era(self):
        eras = self.run_eras({'merchant': [(15001, 2, 99, 'Vendor', 'kael', 'Kael Drakkel', 5)],
                              'loot': [(15001, 1, 99, 'a_giant', 'wakening', 'The Wakening Land', 6)]}, detail=True)
        self.assertEqual(eras[10].start, 1)
        self.assertEqual(eras[10].start_name, 'Kunark')
        self.assertEqual([e.kind for e in eras[10].evidence], ['loot', 'merchant'])

    def test_a_scroll_nothing_hands_out_has_no_scroll_source(self):
        self.assertEqual(set(self.run_eras({'merchant': [(15001, 0, 99)]})), {10})

    def test_a_quest_reward_has_an_inferred_era_only(self):
        eras = self.run_eras({}, rewards={15002: ['sharvahl/Npc.lua', 'global/x.lua']},
                             zones={'sharvahl': ('The City of Shar Vahl', 3)})
        era = eras[20]
        self.assertFalse(era.dated)
        self.assertIsNone(era.start_name)
        self.assertEqual((era.inferred_era_name, era.inferred_zone_name), ('Luclin', 'The City of Shar Vahl'))
        self.assertIn('(inferred)', era.tooltip)

    def test_a_quest_without_a_zone_has_no_inferred_era(self):
        era = self.run_eras({}, rewards={15003: ['global/x.lua']})[30]
        self.assertIsNone(era.inferred_era)
        self.assertNotIn('inferred', era.tooltip)

    def test_a_dated_source_wins_over_a_quest(self):
        eras = self.run_eras({'merchant': [(15002, 0, 99)]}, rewards={15002: ['qeynos/Npc.lua']})
        self.assertTrue(eras[20].dated)
        self.assertEqual(eras[20].quests, [])


class TemplateTests(SimpleTestCase):
    def render(self, era):
        return render_to_string('spells/includes/scroll_source.html',
                                {'era': era, 'quest_source': {'commit': 'a' * 40, 'commit_date': '2026-01-18'}})

    def test_dated(self):
        era = se.ScrollEra(start=1, evidence=[se.Evidence('merchant', None, 'Some_Vendor', 'fieldofbone',
                                                          'The Field of Bone', 1, 99)])
        html = self.render(era)
        self.assertIn('Scroll · Kunark', html)
        self.assertIn('Why Kunark?', html)
        self.assertIn('Sold by Some Vendor', html)
        self.assertNotIn('inferred', html)

    def test_quest_is_marked_inferred(self):
        era = se.ScrollEra(quests=[se.QuestReward('sharvahl/Npc.lua', 'sharvahl', 'The City of Shar Vahl', 3)])
        html = self.render(era)
        self.assertIn('Scroll (quest)', html)
        self.assertIn('≈ Luclin, inferred from The City of Shar Vahl', html)
        self.assertIn('spell-source-inferred', html)
        self.assertIn('commit aaaaaaaa', html)
