from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter

from services.storage_service import load_expenses

router = APIRouter()


@router.get("/summary")
def get_summary(month: Optional[str] = None):
    data = load_expenses()
    now = datetime.now(timezone.utc)
    this_month = now.strftime("%Y-%m")

    total_amount = sum(e.get("total_amount", 0) for e in data)

    this_month_amount = sum(
        e.get("total_amount", 0)
        for e in data
        if str(e.get("receipt_date", "")).startswith(month or this_month)
    )

    category_map: dict[str, int] = {}
    for e in data:
        if month and not str(e.get("receipt_date", "")).startswith(month):
            continue
        cat = e.get("category") or "기타"
        category_map[cat] = category_map.get(cat, 0) + e.get("total_amount", 0)

    category_summary = [{"category": k, "amount": v} for k, v in sorted(category_map.items(), key=lambda x: -x[1])]

    return {
        "total_amount": total_amount,
        "this_month_amount": this_month_amount,
        "category_summary": category_summary,
    }
