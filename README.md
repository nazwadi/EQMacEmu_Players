# EQMacEmu Players Website

A self-contained Django web application for [EverQuest Emulator](https://www.eqemulator.org/) servers. A live instance runs at [www.eqarchives.com](https://www.eqarchives.com).

## Features

- **Game server tools**, each of which can be turned off for a site with no game server (see [Game server tools](#game-server-tools)):
  - **Account management** — creating and managing Login Server accounts, and self-service character transfers between accounts you own
  - **Inventory search** — Account-wide search across all characters' banks and inventories
  - **Magelo-style character profiles**
  - **Discovered items**, **raid DKP**, a **raid scheduler**, and player **petitions**
- **Alla-clone database browser:**
  - Items and Best-in-Slot lists
  - NPCs, Factions, Pets
  - Spells (search + per-class listings)
  - Tradeskill recipes
  - Zone pages (items, NPCs, foraged items, ground spawns, lore)
  - Patch messages
- **Quest pages** linking to/from Items, NPCs, and Zones *(in progress)*

## Requirements

- Python 3.11+
- MySQL (three databases — see [Configuration](#configuration))
- Redis (for caching)
- An EverQuest Emulator server with its Login Server and game databases accessible

## Setup

### 1. Clone and install dependencies

```bash
git clone https://github.com/your-org/EQMacEmu_Players.git
cd EQMacEmu_Players
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

Copy the template and fill in your values:

```bash
cp .env.template .env
```

Edit `.env` — see [Configuration](#configuration) below for a description of each variable.

### 3. Set up the database

```bash
python manage.py migrate
```

### 4. Populate app data

After migrating, run the bootstrap script to generate spell data, import Best-in-Slot entries, and build the item expansion table:

```bash
bash scripts/bootstrap.sh
```

This runs the following commands in order — you can also run them individually if you need to refresh a specific dataset:

| Command | What it does |
|---|---|
| `import_bis_from_markdown` | Seeds the Best-in-Slot table from `items/templates/items/best_in_slot/` |
| `resolve_bis_item_ids` | Matches BIS entry names to item IDs in the game database |
| `compute_item_expansions --seed-ranges` | Populates the item ID → expansion range table with defaults |
| `compute_item_expansions` | Infers each item's expansion from zone provenance and ID ranges |

**Re-running after game DB updates:** `compute_item_expansions --force` should be re-run whenever the game database receives a significant content update.

**Quest-rewarded spell scrolls:** a spell page's "Scroll (quest)" source comes from `spells/data/quest_scroll_rewards.json`, which is kept in the repository with the quests repository's address and commit it was read from (the site doesn't need the quest scripts itself). After the quests change, run `python manage.py build_quest_scroll_rewards /path/to/quests` and commit the file. It also records the NPCs with no spawn point that a script in their zone names, so their loot and wares count as a scroll's source.

**Class spell expansions:** the expansion each class could first get each of its spells in is `spells/data/class_spell_eras.csv`, a plain CSV anyone can reuse; its columns and where each value comes from are described in `spells/class_spell_eras.py`. The class spell lists show it and filter by it, and visitors can download it from `/spells/export/class-spell-eras.csv` or, as a JSON array with the same columns, `/spells/export/class-spell-eras.json`. Its levels are TAKP's (the game as of 2002); `python manage.py check_class_spell_eras` lists any differences from your game database.

**Adjusting item expansion ranges:** Edit the ranges via the Django admin (*Item Expansion ID Ranges*), then run `python manage.py compute_item_expansions --force` to recompute. Individual item exceptions can be pinned by setting `is_override=True` on the item's *Item Expansion* admin entry.

### 5. Collect static files

```bash
python manage.py collectstatic
```

This assembles all static assets (including Django admin and third-party app assets) into `staticfiles/`. Your web server should be pointed at that directory.

### 6. Run (development)

```bash
python manage.py runserver
```

For production, use Gunicorn or uWSGI behind Nginx or Apache. Configure your web server to serve the `staticfiles/` directory at `/static/`. [`docs/nginx.example.conf`](docs/nginx.example.conf) is a commented nginx example: static and media files, the canonical-hostname redirect, scanner blocking and old wiki/AllaClone links.

## Configuration

All configuration is done via environment variables. Copy `.env.template` to `.env` and set the following:

### Databases

This app connects to three MySQL databases:

| Variable | Description |
|---|---|
| `DJANGO_APP_DB_NAME` | Django app database name |
| `DJANGO_APP_DB_USER` | Django app database user |
| `DJANGO_APP_DB_PASSWORD` | Django app database password |
| `DJANGO_APP_DB_HOST` | Django app database host (default: `127.0.0.1`) |
| `DJANGO_APP_DB_PORT` | Django app database port (default: `3306`) |
| `GAME_DB_NAME` | EverQuest game database name |
| `GAME_DB_USER` | Game database user |
| `GAME_DB_PASSWORD` | Game database password |
| `GAME_DB_HOST` | Game database host (default: `127.0.0.1`) |
| `GAME_DB_PORT` | Game database port (default: `3306`) |
| `LS_DB_NAME` | Login Server database name |
| `LS_DB_USER` | Login Server database user |
| `LS_DB_PASSWORD` | Login Server database password |
| `LS_DB_HOST` | Login Server database host (default: `127.0.0.1`) |
| `LS_DB_PORT` | Login Server database port (default: `3306`) |

### Application

| Variable | Description |
|---|---|
| `DJANGO_APP_SECRET_KEY` | Django secret key — generate a unique value for production |
| `DEBUG` | Set to `TRUE` for development, `FALSE` for production |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hostnames (e.g. `myserver.com,www.myserver.com`) |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated list of trusted origins (e.g. `https://myserver.com`) |
| `ADMIN_URL` | URL path for the Django admin (default: `admin/`) — change this in production |

### Game server tools

The site serves two audiences: the players of a running TAKP server, and anyone browsing the game's database and
history. The tools below are for a server's players. A server operator can offer all of them (the default), and a
site that only archives the game, with no server, can turn off the ones that need one.

| Variable | Description |
|---|---|
| `GAME_SERVER_TOOLS` | `all` (default), `none`, or a comma-separated list of the tools to keep on, e.g. `dkp,raid_scheduler` |

| Tool | What it covers |
|---|---|
| `accounts` | Creating, editing and deleting Login Server accounts, converting one to a trader account, and the server list. Turned off, the account page shows only the site account's security settings and the register page describes a site account. |
| `characters` | Character pages and guild rosters, inventory search, a faction page's "My Characters' Faction", and loading your own character into the PoP Flags Checker. |
| `magelo` | Magelo profiles (gear, keys, AAs, flags) and item wishlists. |
| `character_transfer` | Character transfers between a player's own game accounts. |
| `petitions` | Player petitions and the staff petition queue. |
| `discovered_items` | The discovered items list. |
| `dkp` | Raid DKP: circuits, standings, raids and auctions. |
| `raid_scheduler` | The raid schedule: the public board, scheduling raids and the calendar feed. |

A tool that is off answers 404 at all of its addresses, and its links disappear from the menus, sidebars and other
pages. An unknown name in the list stops the site at startup with a message naming it.

These are never switched off: the database browser (items, NPCs, zones, spells, factions, recipes, pets, quests),
patch messages, the experience calculator, the PoP Flags Checker with pasted Seer output, and site accounts (login,
registration, password reset, passkeys and MFA).

For developers: each tool's pages are listed in `common/game_server_tools.py` (`APP_TOOLS` for whole apps,
`URL_TOOLS` for single pages), and templates test `game_tools.<name>` before linking to one. A new page in the
`accounts` or `characters` app must be added either there or to the site pages in
`common/test_game_server_tools.py`; the tests fail until it is.

### Email

| Variable | Description |
|---|---|
| `DJANGO_EMAIL_BACKEND` | Django email backend class |
| `DJANGO_EMAIL_HOST` | SMTP host |
| `DJANGO_EMAIL_PORT` | SMTP port |
| `DJANGO_EMAIL_USE_TLS` | `True` or `False` |
| `DJANGO_EMAIL_HOST_USER` | SMTP username |
| `DJANGO_EMAIL_HOST_PASSWORD` | SMTP password |
| `DJANGO_DEFAULT_FROM_EMAIL` | From address for outgoing mail |

## Static Files

Source assets live in `static/` and are tracked in git — no extra download needed. The `staticfiles/` directory is generated by `collectstatic` and is intentionally excluded from version control.

## Contributing

Pull requests are welcome. Please open an issue first to discuss significant changes.
