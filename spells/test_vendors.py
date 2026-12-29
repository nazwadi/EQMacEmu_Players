from django.test import SimpleTestCase

from spells.vendors import build_buy_list, merchant_price


def scroll(spell_id, item_id, price=20, sellrate=5.0, level=1, name='Gate', item_name=None):
    return (spell_id, name, level, 132, item_id, item_name or f'Spell: {name}', price, sellrate)


class MerchantPriceTests(SimpleTestCase):
    def test_price_times_sellrate(self):
        self.assertEqual(merchant_price(80, 5.0), 400)

    def test_fraction_is_dropped(self):
        # SetPrice takes a uint32, so 33 * 1.5 = 49.5 becomes 49
        self.assertEqual(merchant_price(33, 1.5), 49)

    def test_result_is_an_int(self):
        self.assertIsInstance(merchant_price(20, 5.0), int)


class BuildBuyListTests(SimpleTestCase):
    def test_vendors_grouped_by_zone_in_query_order(self):
        rows = build_buy_list(
            [scroll(36, 15036)],
            [(15036, 2, 'Merchant_B', 'North Qeynos'),
             (15036, 3, 'Merchant_C', 'South Qeynos'),
             (15036, 1, 'Merchant_A', 'North Qeynos')],
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(list(rows[0]['vendors']), ['North Qeynos', 'South Qeynos'])
        self.assertEqual(rows[0]['vendors']['North Qeynos'],
                         [{'id': 2, 'info': 'Merchant_B'}, {'id': 1, 'info': 'Merchant_A'}])

    def test_duplicate_vendor_listed_once(self):
        rows = build_buy_list(
            [scroll(36, 15036)],
            [(15036, 1, 'Merchant_A', 'North Qeynos'), (15036, 1, 'Merchant_A', 'North Qeynos')],
        )
        self.assertEqual(rows[0]['vendors'], {'North Qeynos': [{'id': 1, 'info': 'Merchant_A'}]})

    def test_vendors_belong_to_their_own_scroll(self):
        rows = build_buy_list(
            [scroll(35, 15035), scroll(35, 16312, price=800, sellrate=2.0)],
            [(15035, 1, 'Merchant_A', 'North Qeynos'), (16312, 2, 'Merchant_B', 'The Bazaar')],
        )
        self.assertEqual([r['item_id'] for r in rows], [15035, 16312])
        self.assertEqual(rows[0]['vendors'], {'North Qeynos': [{'id': 1, 'info': 'Merchant_A'}]})
        self.assertEqual(rows[1]['vendors'], {'The Bazaar': [{'id': 2, 'info': 'Merchant_B'}]})
        self.assertEqual([r['price'] for r in rows], [100, 1600])

    def test_unsold_scroll_hidden_when_another_scroll_for_the_spell_is_sold(self):
        rows = build_buy_list(
            [scroll(36, 15036), scroll(36, 16303)],
            [(15036, 1, 'Merchant_A', 'North Qeynos')],
        )
        self.assertEqual([r['item_id'] for r in rows], [15036])

    def test_every_scroll_listed_when_none_is_sold(self):
        rows = build_buy_list([scroll(133, 15133), scroll(133, 16240)], [])
        self.assertEqual([r['item_id'] for r in rows], [15133, 16240])
        self.assertEqual([r['vendors'] for r in rows], [{}, {}])

    def test_row_fields_and_order(self):
        rows = build_buy_list(
            [scroll(202, 15202, level=1, name='Courage'), scroll(36, 15036, level=4, price=80)],
            [],
        )
        self.assertEqual(rows[0], {'id': 202, 'name': 'Courage', 'level': 1, 'new_icon': 132,
                                   'item_id': 15202, 'item_name': 'Spell: Courage', 'price': 100,
                                   'vendors': {}})
        self.assertEqual([r['id'] for r in rows], [202, 36])

    def test_empty(self):
        self.assertEqual(build_buy_list([], []), [])
