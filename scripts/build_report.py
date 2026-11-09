"""Validate a Cafe24 issuance cohort and render a self-contained HTML report."""

import argparse
import hashlib
import html
import json
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "report_template.html"
KST = ZoneInfo("Asia/Seoul")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, label):
    require(type(value) is int and value >= 0, f"{label}: nonnegative integer required")
    return value


def local_timestamp(value, label):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.replace(tzinfo=KST) if parsed.tzinfo is None else parsed.astimezone(KST)


def totals(records, orders):
    ids = {order_id for r in records for order_id in r["order_ids"]}
    issued = sum(r["issued"] for r in records)
    used = sum(r["used"] for r in records)
    return {
        "issued": issued, "used": used,
        "usage_rate_pct": round(100 * used / issued, 6) if issued else 0,
        "orders": len(ids),
        "original_amount": sum(orders[i]["original_amount"] for i in ids),
        "paid_amount": sum(orders[i]["paid_amount"] for i in ids),
    }


def normalize(data):
    meta = data["meta"]
    require(meta.get("collection_complete") is True, "Collection is not complete")
    require(meta.get("currency", "KRW") == "KRW", "This renderer supports KRW only")
    start, end = date.fromisoformat(meta["start_date"]), date.fromisoformat(meta["end_date"])
    require(start <= end, "Start date is after end date")
    as_of = local_timestamp(meta["as_of"], "as_of")
    require(start <= as_of.date(), "Period starts after capture date")
    require(end <= as_of.date(), "Period ends after capture date")
    for field in ["shop_name", "mall_id", "admin_origin", "capture_window"]:
        require(isinstance(meta.get(field), str) and bool(meta[field].strip()), f"Missing meta.{field}")
    origin = urlsplit(meta["admin_origin"])
    require(origin.scheme == "https" and origin.hostname and not origin.username and not origin.password,
            "admin_origin must be an HTTPS origin")
    origin_key = (origin.scheme, origin.netloc)
    normalized = []
    seen = set()
    for raw in data["records"]:
        coupon_id = str(raw["id"])
        require(coupon_id not in seen, f"Duplicate coupon ID: {coupon_id}")
        seen.add(coupon_id)
        issued = integer(raw["issued"], f"{coupon_id}.issued")
        used = integer(raw["used"], f"{coupon_id}.used")
        require(issued > 0 and used <= issued, f"Invalid issuance/use count: {coupon_id}")
        events = []
        for row in raw["used_rows"]:
            issued_at = local_timestamp(row["issued_at"], "issued_at")
            used_at = local_timestamp(row["used_at"], "used_at")
            require(start <= issued_at.date() <= end and start <= used_at.date() <= end,
                    f"Event outside issuance cohort: {coupon_id}")
            require(issued_at <= used_at <= as_of, f"Invalid event chronology: {coupon_id}")
            require(bool(row["order_id"]), f"Missing used order: {coupon_id}")
            events.append({"issued_at": issued_at.strftime("%Y-%m-%d %H:%M:%S"),
                           "used_at": used_at.strftime("%Y-%m-%d %H:%M:%S"),
                           "order_id": str(row["order_id"])})
        require(len(events) == used, f"Usage count does not match events: {coupon_id}")
        ids = sorted({r["order_id"] for r in events})
        if "order_ids" in raw:
            require(set(raw["order_ids"]) == set(ids), f"Order IDs disagree with events: {coupon_id}")
        source = urlsplit(raw["source"])
        require((source.scheme, source.netloc) == origin_key and not source.username and not source.password,
                f"Unexpected coupon source origin: {coupon_id}")
        campaign_date = raw.get("campaign_date") or raw.get("created", "")[:10] or str(start)
        date.fromisoformat(campaign_date)
        normalized.append({
            "id": coupon_id, "name": str(raw["name"]), "category": str(raw["category"]),
            "created": str(raw.get("created", "")), "validity": str(raw.get("validity", "")),
            "campaign_date": campaign_date, "benefit": str(raw.get("benefit", "")),
            "condition": str(raw.get("condition", "")), "issued": issued, "used": used,
            "order_ids": ids, "source": raw["source"], "used_rows": events,
        })
    raw_orders = data["orders"]
    if isinstance(raw_orders, dict):
        require(all(str(key) == str(value["order_id"]) for key, value in raw_orders.items()),
                "Order dictionary keys disagree with order IDs")
        raw_orders = list(raw_orders.values())
    orders = {}
    for raw in raw_orders:
        order_id = str(raw["order_id"])
        require(order_id not in orders, f"Duplicate order ID: {order_id}")
        cancelled = integer(raw.get("cancelled_quantity", 0), f"{order_id}.cancelled_quantity")
        returned = integer(raw.get("return_quantity", 0), f"{order_id}.return_quantity")
        refund = raw.get("refund_amount")
        if refund is not None:
            integer(refund, f"{order_id}.refund_amount")
        claim_note = str(raw.get("claim_note", ""))
        require(not (cancelled or returned or refund) or bool(claim_note.strip()),
                f"Cancellation/return/refund needs a reviewed claim_note: {order_id}")
        orders[order_id] = {
            "order_id": order_id,
            "original_amount": integer(raw.get("original_amount"), f"{order_id}.original_amount"),
            "paid_amount": integer(raw.get("paid_amount"), f"{order_id}.paid_amount"),
            "payment_status": str(raw["payment_status"]), "cancelled_quantity": cancelled,
            "return_quantity": returned, "cancelled": cancelled > 0,
            "refund_amount": refund, "claim_note": claim_note,
        }
    required_ids = {i for r in normalized for i in r["order_ids"]}
    require(set(orders) == required_ids, "Missing or unassociated order amount records")
    counts = {k: integer(data[k], k) for k in ["catalog_count", "checked_count", "no_period_issue_count"]}
    require(counts["catalog_count"] >= counts["checked_count"], "Checked count exceeds catalog count")
    require(len(normalized) + counts["no_period_issue_count"] == counts["checked_count"],
            "Coupon coverage counts do not reconcile")
    safe_meta = {key: meta[key] for key in ["shop_name", "mall_id", "admin_origin", "start_date", "end_date", "capture_window"]}
    safe_meta.update({"as_of": as_of.isoformat(), "currency": "KRW", "collection_complete": True, "demo": meta.get("demo") is True})
    return {"meta": safe_meta, "records": normalized, "orders": orders,
            "capture_window": meta["capture_window"], **counts}


def render(data, output):
    payload = normalize(data)
    meta = payload["meta"]
    as_of = datetime.fromisoformat(meta["as_of"])
    replacements = {
        "__REPORT_DATA__": json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c"),
        "__SHOP_NAME__": html.escape(meta["shop_name"]),
        "__MALL_ID__": html.escape(meta["mall_id"]),
        "__PERIOD_START__": html.escape(meta["start_date"].replace("-", ".")),
        "__PERIOD_END__": html.escape(meta["end_date"].replace("-", ".")),
        "__AS_OF_LABEL__": as_of.strftime("%Y.%m.%d %H:%M KST 조회"),
        "__CAPTURE_WINDOW__": html.escape(meta["capture_window"]),
    }
    document = TEMPLATE.read_text()
    for marker, value in replacements.items():
        require(marker in document, f"Template marker missing: {marker}")
        document = document.replace(marker, value)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(document)
    by_category = defaultdict(list)
    for record in payload["records"]:
        by_category[record["category"]].append(record)
    validation = {
        "period": [meta["start_date"], meta["end_date"]], "shop_name": meta["shop_name"],
        "totals": totals(payload["records"], payload["orders"]),
        "categories": {k: totals(v, payload["orders"]) for k, v in by_category.items()},
        "coupon_definitions_with_issues": len(payload["records"]),
        "capture_window": payload["capture_window"],
        "html_sha256": hashlib.sha256(document.encode()).hexdigest(),
    }
    output.with_suffix(".validation.json").write_text(json.dumps(validation, ensure_ascii=False, indent=2))
    return validation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = render(json.loads(args.input.read_text()), args.output)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Report validation failed: {exc}\n")
    print(json.dumps({"html": str(args.output.resolve()), **result}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
