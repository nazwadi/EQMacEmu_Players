"""The item stats block's flag line, rendered from an unsaved item (no database needed)."""
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from common.models.items import Items


def item(**flags):
    # A plain tradeable item: not magic, not no-rent (norent 0 means NO RENT), no lore, droppable (nodrop 0 = NO DROP)
    values = dict(Name='Test Item', icon=500, magic=0, no_rent=1, lore='Test Item', no_drop=1, slots=0)
    values.update(flags)
    return Items(**values)  # unsaved: every other field keeps its model default


class ItemFlagLineTests(SimpleTestCase):
    def render(self, **flags):
        return render_to_string('items/item_stats_template.html', {'item': item(**flags)})

    def test_no_drop_alone_is_shown(self):
        self.assertIn('NODROP', self.render(no_drop=0))

    def test_tradeable_item_has_no_flag(self):
        self.assertNotIn('NODROP', self.render())

    def test_no_drop_with_other_flags(self):
        html = self.render(no_drop=0, magic=1)
        self.assertIn('MAGIC ITEM', html)
        self.assertIn('NODROP', html)
