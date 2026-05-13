from typing import Optional
from fastapi import APIRouter, HTTPException

from services.storage_service import load_expenses, save_expenses

router = APIRouter()


@router.get("/expenses")
def get_expenses(from_date: Optional[str] = None, to_date: Optional[str] = None):
    data = load_expenses()
    if from_date:
        data = [e for e in data if e.get("receipt_date", "") >= from_date]
    if to_date:
        data = [e for e in data if e.get("receipt_date", "") <= to_date]
    return data


@router.delete("/expenses/{expense_id}")
def delete_expense(expense_id: str):
    data = load_expenses()
    filtered = [e for e in data if e.get("id") != expense_id]
    if len(filtered) == len(data):
        raise HTTPException(status_code=404, detail="해당 지출 항목을 찾을 수 없습니다.")
    save_expenses(filtered)
    return {"message": "삭제되었습니다."}


@router.put("/expenses/{expense_id}")
def update_expense(expense_id: str, body: dict):
    data = load_expenses()
    for i, e in enumerate(data):
        if e.get("id") == expense_id:
            data[i] = {**e, **body, "id": expense_id}
            save_expenses(data)
            return data[i]
    raise HTTPException(status_code=404, detail="해당 지출 항목을 찾을 수 없습니다.")
