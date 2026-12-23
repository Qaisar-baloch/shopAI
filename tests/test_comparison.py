import unittest
from comparison import compare, shopping_reply


class CompareTest(unittest.TestCase):
    items = [dict(name="Rice " + str(n), aliases="chawal", unit=u,
                  current_stock=q, unit_price=n)
             for n, u, q in [(20, "kg", 2), (10, "kg", 1), (5, "bag", 4), (1, "kg", 0)]]

    def test_quantity_unit_and_budget(self):
        self.assertEqual(compare(self.items, "chawal", "kg", 2, 40), [(40, self.items[0])])
        self.assertFalse(compare(self.items, "", "kg", 2, 39))

    def test_command(self):
        self.assertIsNone(shopping_reply("buy rice", self.items))
        result = shopping_reply("Compare rice under 15", self.items)
        self.assertLess(result.index("Rice 5"), result.index("Rice 10"))
        self.assertNotIn("Rice 20", result)
