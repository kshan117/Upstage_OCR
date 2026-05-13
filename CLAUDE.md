# CLAUDE.md

이 파일은 Claude Code(claude.ai/code)가 이 저장소에서 작업할 때 참고하는 가이드입니다.

## 프로젝트 개요

영수증 지출 관리 앱 — JPG/PNG/PDF 영수증을 업로드하면 LangChain을 통해 Upstage Vision LLM이 자동으로 파싱하고 구조화된 JSON으로 저장합니다. DB 없이 `backend/data/expenses.json` 파일을 데이터 저장소로 사용하며, 클라이언트 `localStorage`를 백업으로 병행 운용합니다.

## 개발 명령어

### 백엔드 (Python/FastAPI)
```bash
# 가상환경 생성 및 활성화
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux

# 의존성 설치
pip install -r backend/requirements.txt

# 개발 서버 실행
uvicorn backend.main:app --reload --port 8000

# Swagger UI: http://localhost:8000/docs
```

### 프론트엔드 (React/Vite)
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run build      # 프로덕션 빌드
```

## 아키텍처

```
receipt-tracker/
├── backend/
│   ├── main.py                    # FastAPI 앱 진입점, CORS 설정, 라우터 등록
│   ├── routers/
│   │   ├── upload.py              # POST /api/upload
│   │   ├── expenses.py            # GET/DELETE/PUT /api/expenses[/{id}]
│   │   └── summary.py             # GET /api/summary
│   ├── services/
│   │   ├── ocr_service.py         # LangChain + ChatUpstage 이미지→JSON 파이프라인
│   │   └── storage_service.py     # expenses.json 읽기/쓰기 헬퍼
│   └── data/expenses.json         # UUID 키 기반 JSON 배열 (누적 저장)
├── frontend/
│   └── src/
│       ├── api/axios.js           # Axios 인스턴스 (VITE_API_BASE_URL)
│       ├── pages/                 # Dashboard, UploadPage, ExpenseDetail
│       └── components/            # DropZone, ParsePreview, ExpenseCard,
│                                  # SummaryCard, FilterBar, Badge, Toast, Modal
├── images/                        # 수동 테스트용 샘플 영수증 이미지
├── vercel.json                    # Vercel 라우팅 설정
└── .env                           # UPSTAGE_API_KEY, GROQ_API_KEY
```

### 핵심 데이터 흐름

1. 프론트엔드 `POST /api/upload` (multipart) → 백엔드에서 파일 형식/크기 검증 (JPG/PNG/PDF, ≤10MB)
2. `ocr_service.py`가 파일을 Base64로 변환 → Upstage Information Extraction API(`model=information-extract`) 호출, `response_format` JSON schema로 구조화 데이터 직접 반환 (OpenAI SDK, `base_url` 변경)
3. 파싱된 JSON에 UUID + `created_at` 부여 후 `expenses.json`에 append 저장
4. 프론트엔드에서 `localStorage`에도 병행 저장 (Vercel 서버리스 파일 시스템 비지속 대응)

### OCR 서비스 계약

`parse_receipt(file_bytes, content_type)` 함수는 `PRD_영수증_지출관리앱.md §7.1`의 JSON 스키마를 반환합니다. OpenAI SDK를 `base_url="https://api.upstage.ai/v1/information-extraction"`으로 초기화하고, `model="information-extract"` + `response_format` JSON schema로 호출합니다. PDF 입력은 Base64 인코딩 전에 `pdf2image`로 이미지로 변환합니다. Vercel 환경에서는 임시 파일 경로로 `/tmp`를 사용합니다 (`VERCEL=1` 환경변수로 감지).

### 환경변수

| 변수명 | 사용 위치 |
|--------|----------|
| `UPSTAGE_API_KEY` | 백엔드 — LangChain ChatUpstage 인증 |
| `VITE_API_BASE_URL` | 프론트엔드 빌드 — Axios baseURL (Vercel 배포 시 빈 문자열로 동일 도메인 상대 경로 사용) |
| `DATA_FILE_PATH` | 백엔드 — expenses.json 저장 경로 (`VERCEL=1`이면 자동으로 `/tmp/expenses.json` 사용) |

## UI 컨벤션

- 스타일링: TailwindCSS v3, 모바일 우선 (`grid-cols-1 sm:grid-cols-2 lg:grid-cols-3`)
- 주요 색상: `indigo-600` (Primary), `red-500` (오류), `green-500` (성공)
- 폰트: Pretendard (CDN), Noto Sans KR 폴백
- Toast: `fixed bottom-4 right-4`, 3초 자동 소멸, 최신 메시지 1개만 표시
- 로딩 중 버튼: `disabled` + `opacity-50 cursor-not-allowed` (중복 요청 방지)
- 커스텀 Tailwind 애니메이션 (`slide-up`, `scale-in`, `fade-in`): `tailwind.config.js`에 keyframes 등록

## 오류 처리 기준

| 오류 상황 | 백엔드 | 프론트엔드 |
|----------|--------|-----------|
| 파일 형식 오류 / 10MB 초과 | HTTP 400 | 빨간 인라인 메시지 |
| OCR 파싱 실패 | HTTP 500 | 빨간 배너 + 재시도 버튼 |
| 항목 없음 (ID 불일치) | HTTP 404 | 노란 Toast |
| 네트워크 단절 | — | 빨간 Toast + 재시도 버튼 |

## 의존성 버전 (requirements.txt)

```
fastapi==0.111.0
uvicorn[standard]==0.29.0
python-multipart==0.0.9
openai>=1.0.0
pillow==10.3.0
pdf2image==1.17.0
python-dotenv==1.0.1
```

프론트엔드: React 18+, Vite 5+, TailwindCSS 3+, Axios 1+, React Router

## Vercel 배포 유의사항

- 백엔드는 `@vercel/python` 서버리스 + Mangum 어댑터 사용
- `.env.production`에서 `VITE_API_BASE_URL`을 `""`(빈 문자열)로 설정하여 동일 도메인 상대 경로로 API 호출
- Vercel 서버리스 컨테이너는 재시작 시 파일 시스템이 초기화됨 — `/tmp/expenses.json`은 영속되지 않으므로 `localStorage` 병행 저장이 필수

### PRD 문서 동시에 업데이트
* Source Code가 변경되거나 라이브러리 버전이 변경되면 반드시 @PRD_영수증_지출관리앱.md 같이 업데이트 합니다.
* 기능구현이 완료되면 @PRD_영수증_지출관리앱.md 문서에 있는 수락기준과 완료기준의 Check Box에 완료된 사항들도 모두 체크표시 하세요.