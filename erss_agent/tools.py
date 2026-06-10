"""LLM에 노출할 도구 정의 (OpenAI function-calling 스키마) + 실행 매핑.

새 도구 추가 방법:
1. ERSSClient에 메서드 추가 (client.py)
2. 아래 TOOL_SCHEMAS에 동일한 이름으로 스키마 추가
→ execute_tool()이 이름으로 자동 매핑하므로 다른 수정 불필요.
"""
import json
from typing import Any

from .client import ERSSClient

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_binaries",
            "description": "ERSS에서 모델명으로 안드로이드 바이너리를 검색한다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "model": {"type": "string", "description": "모델명. 예: SM-S931"},
                    "version": {"type": "string", "description": "버전 필터 (선택)"},
                    "limit": {"type": "integer", "description": "최대 결과 수", "default": 10},
                },
                "required": ["model"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_cl",
            "description": "ERSS에서 CL 번호나 키워드로 CL(Change List)을 검색한다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "CL 번호 또는 검색 키워드"},
                    "limit": {"type": "integer", "default": 10},
                },
                "required": ["keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_audio_param_files",
            "description": (
                "바이너리에 포함된 오디오 파라미터 파일 목록을 조회한다. "
                "acdb_cal.acdb, workspacefilexml.qwsp 등 오디오 캘리브레이션 파일을 찾을 때 사용."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "binary_id": {
                        "type": "string",
                        "description": "search_binaries로 얻은 바이너리 ID",
                    },
                },
                "required": ["binary_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "바이너리에 포함된 전체 파일 목록을 조회한다. pattern으로 파일명 필터 가능.",
            "parameters": {
                "type": "object",
                "properties": {
                    "binary_id": {"type": "string"},
                    "pattern": {"type": "string", "description": "파일명 부분 일치 필터 (선택)"},
                },
                "required": ["binary_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "download_file",
            "description": "파일을 로컬에 다운로드하고 저장 경로를 반환한다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_id": {"type": "string"},
                    "filename": {"type": "string", "description": "저장할 파일명"},
                },
                "required": ["file_id", "filename"],
            },
        },
    },
]

_TOOL_NAMES = {t["function"]["name"] for t in TOOL_SCHEMAS}


def execute_tool(client: ERSSClient, name: str, arguments: dict[str, Any]) -> str:
    """도구 이름과 인자를 받아 실행하고, 결과를 JSON 문자열로 반환한다."""
    if name not in _TOOL_NAMES:
        return json.dumps({"error": f"알 수 없는 도구: {name}"}, ensure_ascii=False)
    try:
        fn = getattr(client, name)
        result = fn(**arguments)
        return json.dumps(result, ensure_ascii=False, default=str)
    except Exception as exc:  # 도구 실패는 LLM에게 알려서 스스로 대처하게 한다
        return json.dumps({"error": str(exc)}, ensure_ascii=False)
