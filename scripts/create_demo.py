"""Create reproducible fictional input and an interactive example report."""

import argparse
import json
from pathlib import Path

from build_report import render


ROOT = Path(__file__).resolve().parents[1]


def sample_data():
    orders = {}
    records = []

    def coupon(code, name, category, issued, used, day, benefit, discount, shared=None, minimum=32000):
        rows = []
        for i in range(used):
            order_id = shared[i] if shared and i < len(shared) else f"DEMO-{code}-{i + 1:03d}"
            if order_id not in orders:
                original = minimum + (i % 8) * 3500 + 3000
                orders[order_id] = {"order_id": order_id, "original_amount": original,
                    "paid_amount": original, "payment_status": "결제완료",
                    "cancelled_quantity": 0, "return_quantity": 0, "refund_amount": None}
            order = orders[order_id]
            reduction = round((order["original_amount"] - 3000) * discount) if discount < 1 else int(discount)
            order["paid_amount"] -= reduction
            rows.append({"issued_at": f"2026-10-{day:02d} 09:00:00",
                         "used_at": f"2026-10-{day:02d} 12:00:00", "order_id": order_id})
        records.append({"id": f"DEMO-COUPON-{code}", "name": name, "category": category,
            "created": f"2026-10-{day:02d} 08:00:00", "campaign_date": f"2026-10-{day:02d}",
            "validity": f"2026-10-{day:02d} 00:00 ~ 2026-10-{day:02d} 23:59",
            "benefit": benefit, "condition": "샘플 조건", "issued": issued, "used": used,
            "order_ids": sorted({r["order_id"] for r in rows}),
            "source": f"https://demo-store.cafe24.com/example/{code}", "used_rows": rows})
        return [r["order_id"] for r in rows]

    coupon("A", "가을 장보기 5% 쿠폰", "프로모션", 1200, 12, 5, "5% 할인", .05)
    coupon("B", "가을 장보기 5% 쿠폰", "프로모션", 900, 8, 19, "5% 할인", .05)
    coupon("C", "재구매 감사 9% 쿠폰", "프로모션", 400, 16, 12, "9% 할인", .09, minimum=52000)
    coupon("D", "VIP 12% 쿠폰", "프로모션", 120, 10, 19, "12% 할인", .12, minimum=82000)
    first = coupon("E", "첫구매 4천원 쿠폰", "신규가입", 700, 120, 7, "4,000원 할인", 4000)
    coupon("F", "첫구매 무료배송 쿠폰", "신규가입", 700, 72, 7, "배송비 3,000원 할인", 3000, shared=first[:45])
    coupon("G", "신규가입 2천원 쿠폰", "신규가입", 700, 25, 15, "2,000원 할인", 2000)
    coupon("H", "주말 무료배송 쿠폰", "프로모션", 600, 0, 26, "배송비 3,000원 할인", 3000)
    coupon("I", "API 검증 쿠폰", "검증용", 2, 0, 20, "1,000원 할인", 1000)
    return {"meta": {"shop_name": "샘플 마켓", "mall_id": "demo-store",
        "admin_origin": "https://demo-store.cafe24.com", "start_date": "2026-10-01", "end_date": "2026-10-31",
        "as_of": "2026-11-01T10:20:00+09:00", "capture_window": "가상 데이터 · 재현용 고정 시각",
        "currency": "KRW", "collection_complete": True, "demo": True},
        "catalog_count": 12, "checked_count": 10, "no_period_issue_count": 1,
        "records": records, "orders": list(orders.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/demo/coupon-report.html")
    parser.add_argument("--input-output", type=Path, default=ROOT / "examples/sample-input.json")
    args = parser.parse_args()
    data = sample_data()
    args.input_output.parent.mkdir(parents=True, exist_ok=True)
    args.input_output.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    validation = render(data, args.output)
    print(json.dumps({"html": str(args.output.resolve()), "totals": validation["totals"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
