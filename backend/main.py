import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from routers import upload, expenses, summary

app = FastAPI(title="영수증 지출 관리 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# uploads 디렉토리 자동 생성
uploads_dir = Path("/tmp/uploads") if os.getenv("VERCEL") else Path(__file__).parent / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)

# expenses.json 초기화 (없을 경우)
_env_data_path = os.getenv("DATA_FILE_PATH")
if _env_data_path:
    data_file = Path(_env_data_path)
elif os.getenv("VERCEL"):
    data_file = Path("/tmp/expenses.json")
else:
    data_file = Path(__file__).parent / "data" / "expenses.json"
if not data_file.exists():
    data_file.parent.mkdir(parents=True, exist_ok=True)
    data_file.write_text("[]", encoding="utf-8")

app.include_router(upload.router, prefix="/api")
app.include_router(expenses.router, prefix="/api")
app.include_router(summary.router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "upstage_api_key_set": bool(os.getenv("UPSTAGE_API_KEY")),
        "data_file": str(data_file),
        "data_file_exists": data_file.exists(),
    }
