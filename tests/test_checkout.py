import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import db
from inventory import accept_order, reject_order, reopen_order, build_order_summary, execute_order


class CheckoutTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        database = patch.object(db, "DB_PATH", folder.name + "/test.db")
        database.start()
        self.addCleanup(database.stop)
        db.init_db()
        self.a, self.b = db.list_products()[:2]

    def submit(self, *products):
        lines = [dict(product_id=p["id"], product=p["name"], quantity=1, unit=p["unit"])
                 for p in products]
        return execute_order(build_order_summary(lines), "Demo")

    def stock(self):
        return db.get_product_by_id(self.a["id"])["current_stock"]

    def test_partial_submission_blocked(self):
        db.update_stock(self.b["id"], 0)
        self.assertFalse(self.submit(self.a, self.b)["ok"])
        self.assertEqual(db.pending_orders(), [])

    def test_later_shortage_rolls_back_first_item(self):
        oid = self.submit(self.a, self.b)["order_id"]
        db.update_stock(self.b["id"], 0)
        self.assertFalse(accept_order(oid)["ok"])
        self.assertEqual(self.stock(), self.a["current_stock"])
        self.assertEqual(db.pending_orders()[0]["id"], oid)

    def test_missing_product(self):
        oid = self.submit(self.a)["order_id"]
        db.delete_product(self.a["id"])
        self.assertFalse(accept_order(oid)["ok"])

    def test_two_orders_one_unit(self):
        db.update_stock(self.a["id"], 1)
        ids = [self.submit(self.a)["order_id"] for _ in range(2)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(r["ok"] for r in pool.map(accept_order, ids)), 1)
        self.assertEqual(self.stock(), 0)
        self.assertEqual(len(db.pending_orders()), 1)

    def test_reopen_and_approve_once(self):
        oid = self.submit(self.a)["order_id"]
        self.assertTrue(reject_order(oid)["ok"])
        self.assertEqual(db.sales_by_product(), [])
        self.assertEqual(db.all_customers()[0]["total_spent"], 0)
        self.assertTrue(reopen_order(oid)["ok"])
        self.assertEqual(db.recent_sales_for_product(self.a["name"]), 0)
        self.assertEqual(db.dashboard_stats()["best_sellers"], [])
        self.assertTrue(accept_order(oid)["ok"])
        self.assertFalse(accept_order(oid)["ok"])
        self.assertFalse(reject_order(oid)["ok"])
        self.assertEqual(self.stock(), self.a["current_stock"] - 1)
        self.assertEqual(db.dashboard_stats()["total_sales"], self.a["unit_price"])
        self.assertEqual(db.sales_by_product()[0]["total_qty"], 1)
