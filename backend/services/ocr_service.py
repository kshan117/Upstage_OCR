import base64
import json
import os
from pathlib import Path

from openai import OpenAI
from PIL import Image
import io

client = OpenAI(
    api_key=os.getenv("UPSTAGE_API_KEY"),
    base_url="https://api.upstage.ai/v1/information-extraction",
)

RECEIPT_SCHEMA = {
    "type": "object",
    "properties": {
        "store_name":     {"type": "string",  "description": "가게(상호) 이름"},
        "receipt_date":   {"type": "string",  "description": "날짜 YYYY-MM-DD"},
        "receipt_time":   {"type": "string",  "description": "시각 HH:MM (없으면 null)"},
        "category":       {"type": "string",  "description": "식료품|외식|교통|쇼핑|의료|기타"},
        "items": {
            "type": "array",
            "description": "품목 목록",
            "items": {
                "type": "object",
                "properties": {
                    "name":        {"type": "string"},
                    "quantity":    {"type": "integer"},
                    "unit_price":  {"type": "integer"},
                    "total_price": {"type": "integer"},
                },
            },
        },
        "subtotal":       {"type": "integer", "description": "소계"},
        "discount":       {"type": "integer", "description": "할인 금액"},
        "tax":            {"type": "integer", "description": "세금"},
        "total_amount":   {"type": "integer", "description": "최종 결제 금액"},
        "payment_method": {"type": "string",  "description": "결제 수단 (없으면 null)"},
    },
}


def _to_base64_png(file_bytes: bytes, content_type: str) -> tuple[str, str]:
    """이미지를 PNG Base64로 변환. PDF는 첫 페이지만 변환."""
    if content_type == "application/pdf":
        from pdf2image import convert_from_bytes
        tmp_dir = Path("/tmp") if os.getenv("VERCEL") else Path(__file__).parent.parent / "uploads"
        images = convert_from_bytes(file_bytes, dpi=200, output_folder=str(tmp_dir), first_page=1, last_page=1)
        buf = io.BytesIO()
        images[0].save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8"), "image/png"

    img = Image.open(io.BytesIO(file_bytes))
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8"), "image/png"


def parse_receipt(file_bytes: bytes, content_type: str) -> dict:
    b64, mime = _to_base64_png(file_bytes, content_type)
    response = client.chat.completions.create(
        model="information-extract",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                ],
            }
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "receipt_schema", "schema": RECEIPT_SCHEMA},
        },
    )
    return json.loads(response.choices[0].message.content)
