# HANDOFF: 사내 LLM 추가 작업 지시서

> 이 문서는 사내 LLM(또는 사내 개발 환경의 AI 어시스턴트)이 이 저장소를 받아서
> 완성하기 위한 작업 지시서다. 작업은 반드시 아래 순서대로 진행한다.

## 프로젝트 개요

ERSS(사내 릴리즈 시스템)에서 안드로이드 바이너리/CL/오디오 파라미터 파일
(`acdb_cal.acdb`, `workspacefilexml.qwsp` 등)을 자연어 채팅으로 검색·다운로드하는 에이전트.

```
구조:
사용자 → app.py (Streamlit 채팅 UI)
        → erss_agent/agent.py (사내 LLM tool-calling 루프)
        → erss_agent/tools.py (도구 스키마 + 실행 매핑)
        → erss_agent/client.py (ERSS REST API 클라이언트)
        → erss_agent/auth.py (SSO 인증 헤더)
        → erss_agent/config.py (.env 설정)
```

코드 내 `TODO(사내)` 주석이 달린 곳이 전부 수정 대상이다.
`grep -rn "TODO(사내)" .` 로 전체 목록을 확인할 것.

---

## Task 1: 인증 연동 (`erss_agent/auth.py`)

**목표**: ERSS API 호출이 401/403 없이 통과하는 인증 헤더 구성.

1. 브라우저에서 ERSS 로그인 → 개발자도구(F12) → Network 탭 → 아무 API 요청 클릭
2. Request Headers에서 인증 방식 확인:
   - `Authorization: Bearer ...` → `.env`의 `ERSS_SSO_TOKEN`에 토큰 입력
   - `Cookie: ...` → `.env`의 `ERSS_SSO_COOKIE`에 쿠키 문자열 전체 입력
   - 그 외 커스텀 헤더(예: `X-SSO-Token`)면 `get_auth_headers()`를 그 형식에 맞게 수정
3. `check_auth()`의 `/api/me`를 실제 존재하는 가벼운 엔드포인트로 교체
4. (선택) SSO 프로그래밍 방식 재로그인이 가능하면 `refresh_token()` 구현

**완료 기준**: `python -c "from erss_agent.client import ERSSClient; ERSSClient()"` 가 예외 없이 실행.

## Task 2: ERSS API 연동 (`erss_agent/client.py`)

**목표**: 5개 메서드가 실제 ERSS 데이터를 반환.

1. ERSS Swagger/OpenAPI 문서가 있으면 참조. 없으면 브라우저 Network 탭에서
   검색/파일목록/다운로드 동작 시 발생하는 실제 요청(URL, 쿼리 파라미터, 응답 JSON)을 캡처
2. 아래 메서드를 실제 API에 맞게 수정:

| 메서드 | 수정할 것 | 반환 형태 (유지할 것) |
|---|---|---|
| `search_binaries(model, version, limit)` | 엔드포인트, 파라미터명, 응답 파싱 | `[{binary_id, model, version, date, ...}]` |
| `search_cl(keyword, limit)` | 동일 | `[{cl_id, title, author, date, ...}]` |
| `list_files(binary_id, pattern)` | 동일 | `[{file_id, name, size, path, ...}]` |
| `list_audio_param_files(binary_id)` | 보통 수정 불필요 (list_files 기반 필터) | 동일 |
| `download_file(file_id, filename)` | 다운로드 엔드포인트 | 로컬 저장 경로 문자열 |

3. 응답 JSON의 필드명이 다르면 **반환 dict의 키 이름은 위 표대로 통일**할 것
   (tools.py 스키마 설명과 LLM 프롬프트가 이 이름을 기준으로 작성되어 있음)
4. `AUDIO_PARAM_PATTERNS`에 사내에서 쓰는 다른 오디오 파라미터 파일 패턴이 있으면 추가
5. 사내 인증서 문제가 없으면 `verify=False`를 `True`로 변경

**완료 기준**: `python -m erss_agent.client` 실행 시 실제 바이너리 검색 결과 출력.

## Task 3: 사내 LLM 연동 (`erss_agent/agent.py`)

**목표**: 사내 LLM이 도구를 호출하며 대화 가능.

- **Case A — 사내 LLM이 OpenAI 호환 + function-calling 지원**:
  `.env`의 `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`만 채우면 끝. 코드 수정 불필요.
- **Case B — OpenAI 비호환 API**:
  `_call_llm()` 메서드만 사내 API 호출 형식으로 교체. 반환값이
  `response.choices[0].message` (content, tool_calls 속성) 구조를 유지하도록
  어댑터를 만들 것.
- **Case C — function-calling 미지원**:
  ReAct 방식으로 전환. 시스템 프롬프트에 도구 목록(tools.py의 TOOL_SCHEMAS)을
  텍스트로 넣고, LLM이 `{"tool": "search_binaries", "arguments": {...}}` 형식
  JSON을 출력하면 파싱해서 `execute_tool()` 실행 → 결과를 다시 LLM에 전달하는
  루프로 `chat()`을 재작성.

**완료 기준**: `python -m erss_agent.agent` 실행 후
"SM-S931 바이너리 검색해줘" 입력 시 실제 검색 결과 기반 답변.

## Task 4: 통합 테스트

1. `streamlit run app.py` 실행
2. 시나리오 테스트:
   - "SM-S931 최신 바이너리 검색해줘" → 결과 표 출력
   - "첫 번째 바이너리에서 오디오 파라미터 파일 찾아줘" → acdb/qwsp 목록
   - "acdb_cal.acdb 다운로드해줘" → `downloads/` 폴더에 저장 + 경로 안내
   - "CL 12345 검색해줘" → CL 정보 출력
3. 토큰 만료 상태에서 검색 시도 → 친절한 재로그인 안내 메시지 확인

## Task 5 (확장, 선택): 추가 기능

- CL 상세 조회 도구 (`get_cl_detail`)
- 바이너리 간 오디오 파라미터 파일 비교 (버전 간 acdb 변경 여부)
- 자주 쓰는 모델명 즐겨찾기 (Streamlit sidebar)
- 다운로드 이력 표시

새 도구 추가 절차: `client.py`에 메서드 추가 → `tools.py`의 `TOOL_SCHEMAS`에
같은 이름으로 스키마 추가. (이름 기반 자동 매핑이므로 다른 수정 불필요)

---

## 보안 규칙 (필수 준수)

1. `.env`, `downloads/`는 절대 커밋하지 않는다 (`.gitignore`에 이미 등록됨)
2. 토큰/쿠키 실제 값을 코드, 커밋 메시지, LLM 프롬프트에 포함하지 않는다
3. 외부(사외) 네트워크로 데이터를 전송하는 코드를 추가하지 않는다 —
   허용 대상은 ERSS와 사내 LLM 엔드포인트뿐
4. 다운로드한 파일 내용을 LLM에 전달하지 않는다 (메타데이터만 전달)
