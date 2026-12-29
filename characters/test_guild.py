"""Tests for the character page's guild tab that need no database."""
from django.db import models
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from characters.utils import get_guild_rank_title
from characters.utils import get_guild_rank_titles
from common.models.characters import Characters
from common.models.guilds import GuildMembers
from common.models.guilds import GuildRanks
from common.models.guilds import Guilds


class GuildRankTitlesTest(SimpleTestCase):
    def test_defaults_without_guild_ranks_rows(self):
        self.assertEqual(get_guild_rank_titles([]), {0: "Member", 1: "Officer", 2: "Leader"})

    def test_row_title_replaces_default(self):
        titles = get_guild_rank_titles([(0, "Recruit"), (2, "Warlord"), (5, "Raider")])
        self.assertEqual(titles, {0: "Recruit", 1: "Officer", 2: "Warlord", 5: "Raider"})

    def test_empty_row_title_replaces_default(self):
        # TAKP's LoadGuilds assigns the row's title even when it is empty.
        self.assertEqual(get_guild_rank_titles([(1, "")])[1], "")

    def test_rows_above_max_rank_are_skipped(self):
        self.assertNotIn(9, get_guild_rank_titles([(9, "Too high")]))

    def test_rank_title(self):
        titles = get_guild_rank_titles([(1, ""), (3, "Raider")])
        self.assertEqual(get_guild_rank_title(titles, 0), "Member")
        self.assertEqual(get_guild_rank_title(titles, 3), "Raider")
        self.assertEqual(get_guild_rank_title(titles, 1), "Nameless")
        self.assertEqual(get_guild_rank_title(titles, 4), "Nameless")
        self.assertEqual(get_guild_rank_title(titles, 9), "Invalid Rank")


class GuildModelsTest(SimpleTestCase):
    def test_many_members_can_share_a_guild(self):
        field = GuildMembers._meta.get_field('guild_id')
        self.assertIsInstance(field, models.ForeignKey)
        self.assertNotIsInstance(field, models.OneToOneField)
        self.assertFalse(field.unique)
        self.assertEqual(field.column, 'guild_id')

    def test_guild_ranks_key(self):
        self.assertFalse(GuildRanks._meta.managed)
        self.assertEqual(GuildRanks._meta.db_table, 'guild_ranks')
        self.assertEqual([f.name for f in GuildRanks._meta.pk_fields], ['guild_id', 'rank'])


class GuildTemplateTest(SimpleTestCase):
    def render_guild_tab(self):
        guild = Guilds(id=7, name="Test Guild", leader=1, motd="Hello", url="")
        leader = Characters(id=1, name="Leaderone", level=60, class_name=1, race=1, zone_id=1, last_login=0)
        member = Characters(id=2, name="Memberone", level=50, class_name=2, race=2, zone_id=2, last_login=0)
        rows = [GuildMembers(char_id=leader, guild_id=guild, rank=2, public_note=""),
                GuildMembers(char_id=member, guild_id=guild, rank=0, public_note="")]
        rows[0].rank_title, rows[0].zone_name = "Warlord", "South Qeynos"
        rows[1].rank_title, rows[1].zone_name = "Nameless", "Unknown"
        summary = {"leader_name": "Leaderone", "member_count": 2, "rank_title": "Warlord"}
        return render_to_string("characters/guild.html",
                                {"guild": guild, "guild_members": rows, "guild_summary": summary})

    def test_roster_uses_rank_titles_and_zone_names(self):
        html = self.render_guild_tab()
        for text in ("Warlord", "Nameless", "South Qeynos", "Unknown", "Leaderone", "Memberone"):
            self.assertIn(text, html)
        self.assertInHTML("<div><strong>Members:</strong> 2</div>", html)
        self.assertInHTML("<div><strong>Leader:</strong> Leaderone</div>", html)

    def test_no_rank_change_form(self):
        html = self.render_guild_tab()
        self.assertNotIn("<form", html)
        self.assertNotIn("new_rank", html)
