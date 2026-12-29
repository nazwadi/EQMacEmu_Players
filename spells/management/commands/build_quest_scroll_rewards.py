"""
Write spells/data/quest_scroll_rewards.json: the spell scrolls TAKP's quest scripts hand out (spells/quest_rewards.py).

    manage.py build_quest_scroll_rewards /path/to/quests

Run it again after the quests repository changes, and commit the file. It reads the game database for the list of
spell scroll items and records the quests repository's address and commit.
"""
import json
import subprocess
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from spells.quest_rewards import QUEST_REWARDS_FILE, reward_items
from spells.sources import ITEM_TYPE_SPELL


def _git(folder, *args):
    try:
        result = subprocess.run(['git', '-c', f'safe.directory={folder}', '-C', str(folder), *args],
                                capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip() or None


class Command(BaseCommand):
    help = "Record the spell scrolls TAKP's quest scripts hand out, for the spell pages' Scroll (quest) source."

    def add_arguments(self, parser):
        parser.add_argument('quests', help="A checkout of the server's quests repository")
        parser.add_argument('--output', default=str(QUEST_REWARDS_FILE))

    def handle(self, quests, output, **options):
        folder = Path(quests).expanduser().resolve()
        if not folder.is_dir():
            raise CommandError(f'{folder} is not a folder')
        with connections['game_database'].cursor() as cursor:
            cursor.execute(f"SELECT id FROM items WHERE itemtype = {ITEM_TYPE_SPELL} AND scrolleffect > 0")
            scroll_ids = {row[0] for row in cursor.fetchall()}

        rewards = {}
        for path in sorted(folder.rglob('*.lua')):
            relative = path.relative_to(folder).as_posix()
            for item_id in reward_items(path.read_text(errors='replace')):
                if item_id in scroll_ids and relative not in rewards.setdefault(str(item_id), []):
                    rewards[str(item_id)].append(relative)
        rewards = {item_id: scripts for item_id, scripts in sorted(rewards.items(), key=lambda kv: int(kv[0])) if scripts}

        data = {
            'source': {
                'repository': _git(folder, 'remote', 'get-url', 'origin'),
                'commit': _git(folder, 'rev-parse', 'HEAD'),
                'commit_date': _git(folder, 'log', '-1', '--format=%cs'),
            },
            'rewards': rewards,
        }
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_text(json.dumps(data, indent=1, sort_keys=False) + '\n')
        self.stdout.write(f'{len(rewards)} scroll items in {len({s for v in rewards.values() for s in v})} scripts '
                          f'-> {output}')
