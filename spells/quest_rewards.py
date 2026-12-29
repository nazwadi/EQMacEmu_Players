"""
Spell scrolls that TAKP's quest scripts hand out.

The site can't read quest scripts while serving pages (production has no copy of them), so
`manage.py build_quest_scroll_rewards <quests checkout>` reads them once and writes QUEST_REWARDS_FILE, which is kept
in the repository with the scripts' repository and commit.

Only item arguments count, never a number in a comment or an experience or money amount:
- QuestReward(npc, copper, silver, gold, platinum, ITEM, exp, ...): the sixth argument (0 is no item);
- QuestReward(npc, {itemid = ITEM, items = {ITEM, ...}, ...}): the table's itemid and items;
- SummonItem(ITEM, ...) and SummonCursorItem(ITEM, ...): the first argument;
where ITEM is a number or eq.ChooseRandom(ITEM, ITEM, ...). An item a script passes in a variable isn't seen.

A script's zone is the folder it is in (quests/<zone short name>/...); scripts in global/ and lua_modules/ have none.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

QUEST_REWARDS_FILE = Path(__file__).resolve().parent / 'data' / 'quest_scroll_rewards.json'

# Folders of the quests repository that aren't zones
NON_ZONE_FOLDERS = frozenset({'global', 'lua_modules'})

_CALL = re.compile(r'\b(QuestReward|SummonItem|SummonCursorItem)\s*\(')
_NUMBER = re.compile(r'^\s*(\d+)\s*$')
_CHOOSE = re.compile(r'^\s*eq\.ChooseRandom\s*\((.*)\)\s*$', re.S)


def _strip_comments(text):
    """Lua source without -- comments (line and --[[ ]] block), with string contents blanked (quotes kept)."""
    out, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch in '"\'':
            j = i + 1
            while j < n and text[j] != ch:
                j += 2 if text[j] == '\\' else 1
            out.append(ch + ' ' * (j - i - 1) + (text[j] if j < n else ''))
            i = j + 1
        elif text.startswith('--[[', i):
            end = text.find(']]', i + 4)
            i = n if end < 0 else end + 2
        elif text.startswith('--', i):
            end = text.find('\n', i)
            i = n if end < 0 else end
        else:
            out.append(ch)
            i += 1
    return ''.join(out)


def _balanced(text, start):
    """The text between the bracket before start and its partner, and the index after the partner."""
    depth, i = 1, start
    pairs = {'(': ')', '{': '}'}
    closing = {')', '}'}
    while i < len(text) and depth:
        if text[i] in pairs:
            depth += 1
        elif text[i] in closing:
            depth -= 1
        i += 1
    return text[start:i - 1], i


def _split_args(text):
    """Top-level comma-separated arguments."""
    args, depth, current = [], 0, []
    for ch in text:
        if ch in '({':
            depth += 1
        elif ch in ')}':
            depth -= 1
        if ch == ',' and depth == 0:
            args.append(''.join(current))
            current = []
        else:
            current.append(ch)
    if current:
        args.append(''.join(current))
    return args


def _items(expr):
    """Item IDs an item expression names: a number, or eq.ChooseRandom of numbers."""
    number = _NUMBER.match(expr)
    if number:
        found = [int(number.group(1))]
    elif choose := _CHOOSE.match(expr):
        found = [int(m.group(1)) for arg in _split_args(choose.group(1)) if (m := _NUMBER.match(arg))]
    else:
        found = []
    return [item_id for item_id in found if item_id > 0]  # 0 is no item


def _table_items(table):
    """itemid and items entries of a QuestReward table argument."""
    found = []
    for arg in _split_args(table):
        key, sep, value = arg.partition('=')
        if not sep:
            continue
        key, value = key.strip(), value.strip()
        if key == 'itemid':
            found += _items(value)
        elif key == 'items' and value.startswith('{') and value.endswith('}'):
            for entry in _split_args(value[1:-1]):
                found += _items(entry)
    return found


def reward_items(source):
    """Item IDs a Lua script hands out with QuestReward, SummonItem or SummonCursorItem, in order of appearance."""
    text = _strip_comments(source)
    found = []
    for call in _CALL.finditer(text):
        inner, _ = _balanced(text, call.end())
        args = [arg.strip() for arg in _split_args(inner)]
        if call.group(1) == 'QuestReward':
            if len(args) >= 2 and args[1].startswith('{') and args[1].endswith('}'):
                found += _table_items(args[1][1:-1])
            elif len(args) >= 6:
                found += _items(args[5])
        elif args:
            found += _items(args[0])
    return found


def script_zone(relative_path):
    """The zone short name of a script path relative to the quests folder, or None."""
    folder = Path(relative_path).parts[0] if Path(relative_path).parts else ''
    return None if folder in NON_ZONE_FOLDERS or folder == relative_path else folder


@lru_cache(maxsize=1)
def _load():
    try:
        return json.loads(QUEST_REWARDS_FILE.read_text())
    except FileNotFoundError:
        return {'source': None, 'rewards': {}, 'script_npcs': []}


def quest_rewards(item_ids):
    """{item_id: [script path relative to the quests folder, ...]} for the scroll items quest scripts hand out."""
    rewards = _load()['rewards']
    return {item_id: rewards[str(item_id)] for item_id in item_ids if str(item_id) in rewards}


def script_npcs():
    """
    The NPC ids with no spawn point that a script in the NPC's own zone names: the ones scripts spawn. An NPC with no
    spawn point that no script names may never appear in the game, so its loot and wares date nothing.
    """
    return frozenset(_load().get('script_npcs', ()))


def quest_source():
    """Where QUEST_REWARDS_FILE was read from: {'repository', 'commit', 'commit_date'}, or None."""
    return _load()['source']
