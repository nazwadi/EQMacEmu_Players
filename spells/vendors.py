"""
Spell scroll vendor lists, read live from the TAKP game database.

A spell is taught by any item whose ``items.scrolleffect`` is the spell's id: the server only scribes
the spell when ``item->Scroll.Effect == spell_id`` (zone/client_process.cpp, Client::OPMemorizeSpell).
A merchant NPC sells the items in ``merchantlist`` rows whose ``merchantid`` is the NPC's
``npc_types.merchant_id``, and the NPC is in a zone through ``spawnentry`` and ``spawn2``; this is the
join the server uses to load a zone's merchant lists (zone/zone.cpp, Zone::GetMerchantDataForZoneLoad).
The server opens a shop window only for an NPC of class Merchant (Client::Handle_OP_ShopRequest in
zone/client_packet.cpp; Class::Merchant is 41 in common/classes.h).

Given a common.expansion.ServerContent, it keeps only what the server's rules switch on: merchantlist, spawnentry
and spawn2 rows ContentFilterCriteria passes, zones a player can enter, and spells from the current expansion or
earlier (spell_expansion; a spell with no row there is kept) up to the level cap.
"""
from django.db import connections

from spells.models import SpellExpansion

# Classes that scribe spells or songs (the classes the buy page has always listed).
SPELL_CLASSES = (2, 3, 4, 5, 6, 8, 10, 11, 12, 13, 14, 15)

MERCHANT_CLASS = 41


def merchant_price(price, sellrate):
    """
    The merchant's base price in copper for an item, before the buyer's charisma and faction modifier.

    The server sets it with ``inst->SetPrice(item->Price * item->SellRate)`` (zone/client_process.cpp),
    and SetPrice takes a uint32, so the fraction is dropped.
    """
    return int(price * sellrate)


def build_buy_list(scroll_rows, vendor_rows):
    """
    Build the rows of the spell buy page.

    :param scroll_rows: (spell_id, spell_name, level, new_icon, item_id, item_name, price, sellrate) for
        every scroll item of every spell the class can scribe, ordered as the page lists them
    :param vendor_rows: (item_id, npc_id, npc_name, zone_long_name) for every NPC that sells one of those
        items, ordered as the page lists them; duplicates are dropped
    :return: one dict per scroll item. A scroll that no NPC sells is listed only when no scroll for the
        spell is sold, and then its ``vendors`` is an empty dict.
    """
    vendors_by_item = {}
    for item_id, npc_id, npc_name, zone_name in vendor_rows:
        zones = vendors_by_item.setdefault(item_id, {})
        merchants = zones.setdefault(zone_name, [])
        merchant = {'id': npc_id, 'info': npc_name}
        if merchant not in merchants:
            merchants.append(merchant)

    sold_spells = {row[0] for row in scroll_rows if row[4] in vendors_by_item}
    spells = []
    for spell_id, spell_name, level, new_icon, item_id, item_name, price, sellrate in scroll_rows:
        vendors = vendors_by_item.get(item_id, {})
        if not vendors and spell_id in sold_spells:
            continue
        spells.append({
            'id': spell_id,
            'name': spell_name,
            'level': level,
            'new_icon': new_icon,
            'item_id': item_id,
            'item_name': item_name,
            'price': merchant_price(price, sellrate),
            'vendors': vendors,
        })
    return spells


def get_buy_list(class_id, content=None):
    """
    Read the scrolls a class can scribe, and the NPCs that sell them, from the game database.

    A class can scribe a spell when its ``classes<N>`` level is below 255 and the spell is not
    ``not_player_spell`` (Mob::CanClassCastSpell in zone/mob.h and Client::GetScribeableSpells in
    zone/client.cpp use the same two tests).

    :param class_id: one of SPELL_CLASSES
    :param content: a common.expansion.ServerContent to filter by, or None for everything
    :return: see build_buy_list
    """
    if class_id not in SPELL_CLASSES:
        raise ValueError(f"class {class_id} does not scribe spells")
    level_column = f"classes{class_id}"
    with connections['game_database'].cursor() as cursor:
        cursor.execute(f"""
            SELECT s.id, s.name, s.{level_column}, s.new_icon, i.id, i.Name, i.price, i.sellrate
            FROM spells_new s
            JOIN items i ON i.scrolleffect = s.id
            WHERE s.{level_column} < 255 AND s.not_player_spell = 0
            ORDER BY s.{level_column}, s.name, i.id""")
        scroll_rows = cursor.fetchall()
        if content is not None:
            scroll_rows = [row for row in scroll_rows if content.allows_level(row[2])]
            expansions = dict(SpellExpansion.objects.filter(id__in={row[0] for row in scroll_rows})
                              .values_list('id', 'expansion'))
            scroll_rows = [row for row in scroll_rows if content.allows_expansion(expansions.get(row[0]))]
        vendor_rows = []
        item_ids = sorted({row[4] for row in scroll_rows})
        if item_ids:
            placeholders = ', '.join(['%s'] * len(item_ids))
            gate, gate_params = '', []
            if content is not None:
                for sql, params in (*(content.filter_sql(table) for table in ('ml', 'se', 's2')), content.zone_sql('z')):
                    gate += sql
                    gate_params += params
            cursor.execute(f"""
                SELECT DISTINCT ml.item, nt.id, nt.name, COALESCE(z.long_name, s2.zone) AS zone_name
                FROM merchantlist ml
                JOIN npc_types nt ON nt.merchant_id = ml.merchantid
                JOIN spawnentry se ON se.npcID = nt.id
                JOIN spawn2 s2 ON s2.spawngroupID = se.spawngroupID
                LEFT JOIN zone z ON z.short_name = s2.zone
                WHERE ml.item IN ({placeholders}) AND nt.class = %s{gate}
                ORDER BY zone_name, nt.name, nt.id""", [*item_ids, MERCHANT_CLASS, *gate_params])
            vendor_rows = cursor.fetchall()
    return build_buy_list(scroll_rows, vendor_rows)
