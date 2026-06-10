# ERSS 검색 에이전트

ERSS(사내 릴리즈 시스템)에서 안드로이드 바이너리, CL, 오디오 파라미터 파일
(`acdb_cal.acdb`, `workspacefilexml.qwsp` 등)을 자연어 채팅으로 검색·다운로드하는 에이전트.

> **현재 상태**: 베이스 코드 (스캐폴드). 사내 환경 연동 작업은 [HANDOFF.md](HANDOFF.md)를 따라 진행.
> 코드 내 `TODO(사내)` 주석이 수정 대상.

## 아키텍처

```
사용자 ──채팅──> app.py (Streamlit UI)
                  │
                  v
          erss_agent/agent.py ──tool-calling──> 사내 LLM API
                  │
                  v
          erss_agent/tools.py (도구 스키마/실행)
                  │
                  v
          erss_agent/client.py ──SSO 인증──> ERSS API
                  │
                  v
              downloads/ (acdb, qwsp 파일 저장)
```

## 설치 및 실행

```bash
# 1. 가상환경 + 의존성
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. 환경 설정
cp .env.example .env             # 값 채우기 (HANDOFF.md Task 1 참조)

# 3. 단계별 검증
python -m erss_agent.client      # ERSS API 연동 확인
python -m erss_agent.agent       # 터미널 채팅 테스트

# 4. 채팅 UI 실행
streamlit run app.py
```

## 파일 구성

| 파일 | 역할 |
|---|---|
| `app.py` | Streamlit 채팅 UI (진입점) |
| `erss_agent/config.py` | `.env` 설정 로드 |
| `erss_agent/auth.py` | ERSS SSO 인증 헤더 |
| `erss_agent/client.py` | ERSS REST API 클라이언트 (검색/파일목록/다운로드) |
| `erss_agent/tools.py` | LLM 도구 스키마 + 실행 매핑 |
| `erss_agent/agent.py` | 사내 LLM tool-calling 루프 |
| `HANDOFF.md` | 사내 LLM 추가 작업 지시서 |

## 사용 예시

- "SM-S931 최신 바이너리 검색해줘"
- "이 바이너리에서 오디오 파라미터 파일 찾아줘"
- "acdb_cal.acdb 다운로드해줘"
- "CL 12345 검색해줘"

## 보안

- `.env` (인증 토큰)와 `downloads/` (사내 파일)는 커밋 금지 — `.gitignore` 등록됨
- 모든 통신은 사내망 내부(ERSS, 사내 LLM)로만 이루어짐
- 파일 내용은 LLM에 전달하지 않음 (메타데이터만)
