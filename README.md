# 교육용 사례 영상 자동화 시스템

PDF 중심의 레포트를 업로드하면 사건 시나리오를 생성하고, 10개 이상 프레임의 스토리보드/자막을 편집한 뒤 MP4로 내보낼 수 있는 FastAPI 웹앱입니다.

## 기능
- 드래그앤드롭 기반 문서 업로드 (PDF 비중 검증)
- 사건 시나리오 자동 생성 (4개 핵심요소 고정 순서)
- 최소 10프레임 스토리보드 자동 생성 (각 프레임 10초 이하, 총 180초 이하)
- 내레이션/자막 편집 및 편집 내용 기반 시각 프롬프트 재생성
- PDF에서 추출한 이미지 에셋 선택 기능
- MP4 다운로드 (자막 포함)
- 모든 백엔드 응답은 JSON 형식

## 빠른 시작
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

브라우저에서 `http://localhost:8000` 접속.

## API 키(선택)
- 기본 구성은 오프라인 규칙 기반 생성기를 사용합니다.
- 더 자연스러운 시나리오/프롬프트 생성을 원하면 `OPENAI_API_KEY`를 설정해 확장 로직을 연결할 수 있습니다(현재 템플릿 코드 제공).

## 구조
- `app/main.py`: FastAPI 진입점
- `app/services/analysis.py`: PDF 분석/시나리오/스토리보드 생성
- `app/services/video.py`: 스토리보드 기반 MP4 렌더링
- `app/static/`: 웹 UI
