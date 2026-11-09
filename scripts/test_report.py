"""Offline checks for report calculations and data boundaries."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from build_report import normalize, render, totals


def example():
    row = {"issued_at": "2025-02-02 10:00:00", "used_at": "2025-02-03 12:00:00", "order_id": "order-A"}
    record = {"id": "coupon-A", "name": "예시 쿠폰", "category": "프로모션",
              "created": "2025-01-20 10:00:00", "campaign_date": "2025-02-01",
              "benefit": "5% 할인", "issued": 10, "used": 1,
              "source": "https://sample.cafe24.com/observed-view", "used_rows": [row]}
    return {
        "meta": {"shop_name": "테스트 상점", "mall_id": "sample", "admin_origin": "https://sample.cafe24.com",
                 "start_date": "2025-02-01", "end_date": "2025-02-28", "as_of": "2025-03-01T09:20:00+09:00",
                 "capture_window": "2025.03.01 09:00–09:20 KST", "currency": "KRW", "collection_complete": True},
        "catalog_count": 1, "checked_count": 1, "no_period_issue_count": 0,
        "records": [record], "orders": [{"order_id": "order-A", "original_amount": 30000,
            "paid_amount": 28500, "payment_status": "결제완료", "refund_amount": None}],
    }


class ReportTests(unittest.TestCase):
    def test_shared_order_is_counted_once(self):
        data = example()
        second = copy.deepcopy(data["records"][0])
        second.update(id="coupon-B", issued=5)
        data["records"].append(second)
        data.update(catalog_count=2, checked_count=2)
        result = normalize(data)
        self.assertEqual(totals(result["records"], result["orders"]), {
            "issued": 15, "used": 2, "usage_rate_pct": 13.333333,
            "orders": 1, "original_amount": 30000, "paid_amount": 28500})

    def test_missing_amount_or_order_rejected(self):
        for change in ["missing_order", "missing_amount", "duplicate_order"]:
            data = example()
            if change == "missing_order":
                data["orders"] = []
            elif change == "missing_amount":
                data["orders"][0]["paid_amount"] = None
            else:
                data["orders"].append(copy.deepcopy(data["orders"][0]))
            with self.subTest(change=change), self.assertRaises(ValueError):
                normalize(data)

    def test_period_and_usage_count_rejected(self):
        for change in ["issued_before_period", "used_after_period", "used_count", "future_as_of"]:
            data = example()
            row = data["records"][0]["used_rows"][0]
            if change == "issued_before_period":
                row["issued_at"] = "2025-01-31 23:59:59"
            elif change == "used_after_period":
                row["used_at"] = "2025-03-01 00:00:00"
            elif change == "used_count":
                data["records"][0]["used"] = 2
            else:
                data["meta"]["as_of"] = "2025-02-02T11:00:00+09:00"
            with self.subTest(change=change), self.assertRaises(ValueError):
                normalize(data)

    def test_unfinished_collection_rejected(self):
        data = example()
        data["meta"]["collection_complete"] = False
        with self.assertRaises(ValueError):
            normalize(data)

    def test_claim_requires_review_note(self):
        data = example()
        data["orders"][0]["return_quantity"] = 1
        with self.assertRaises(ValueError):
            normalize(data)
        data["orders"][0]["claim_note"] = "반품 완료, 표시 금액은 관리자 총 실결제금액이며 환불 차감 순매출이 아님."
        self.assertEqual(normalize(data)["orders"]["order-A"]["return_quantity"], 1)

    def test_dynamic_html_and_private_fields(self):
        data = example()
        data["meta"]["shop_name"] = "상점 <봄>"
        data["records"][0]["member_id"] = "DO-NOT-INCLUDE-MEMBER"
        data["orders"][0]["phone"] = "DO-NOT-INCLUDE-PHONE"
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "report.html"
            result = render(data, target)
            document = target.read_text()
            self.assertIn("2025.02.01 — 2025.02.28", document)
            self.assertIn("상점 &lt;봄&gt;", document)
            self.assertNotIn("DO-NOT-INCLUDE", document)
            self.assertNotIn("2026.11.08", document)
            self.assertNotIn("__REPORT_DATA__", document)
            saved = json.loads(target.with_suffix(".validation.json").read_text())
            self.assertEqual(saved["totals"]["paid_amount"], 28500)
            self.assertEqual(saved["html_sha256"], result["html_sha256"])

    def test_empty_period(self):
        data = example()
        data.update(records=[], orders=[], no_period_issue_count=1)
        value = normalize(data)
        self.assertEqual(totals(value["records"], value["orders"])["paid_amount"], 0)


if __name__ == "__main__":
    unittest.main()
