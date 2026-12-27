"""Turn all orders into one summary."""
import json
from collections import Counter
from collections.abc import Iterable

from dhaba.models import Order


def build_report(orders: Iterable[Order]) -> dict:
    by_status: Counter[str] = Counter()
    dishes: Counter[str] = Counter()
    total = 0
    revenue = 0
    for order in orders:
        total += 1
        by_status[order.status] += 1
        if order.status == "delivered":
            revenue += order.total
            dishes[order.dish] += order.quantity
    best_seller = dishes.most_common(1)[0][0] if dishes else None
    return {
        "orders": total,
        "by_status": dict(by_status),
        "revenue": revenue,
        "best_seller": best_seller,
    }


def save_report(report: dict, path: str = "report.json") -> None:
    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
