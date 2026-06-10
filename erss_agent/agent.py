"""에이전트 코어: 사내 LLM과의 tool-calling 루프.

사내 LLM이 OpenAI 호환 API라고 가정한다.
TODO(사내): 호환이 아니면 _call_llm()만 사내 API 형식에 맞게 교체하면 된다.
TODO(사내): function-calling 미지원이면 ReAct 프롬프트 방식으로 변경 필요
            (LLM에게 JSON으로 도구 호출을 출력하게 하고 파싱하는 방식 — HANDOFF.md 참조).

터미널 테스트: python -m erss_agent.agent
"""
import json

from openai import OpenAI

from .client import ERSSClient
from .config import Config
from .tools import TOOL_SCHEMAS, execute_tool

SYSTEM_PROMPT = """\
너는 삼성전자 ERSS 시스템 검색 도우미다. 사용자가 안드로이드 바이너리, CL,
오디오 파라미터 파일을 찾는 것을 돕는다.

도메인 지식:
- ERSS: 바이너리 발행과 CL 발행을 관리하는 사내 릴리즈 시스템
- 오디오 파라미터 파일: acdb_cal.acdb (오디오 캘리브레이션 DB),
  workspacefilexml.qwsp (QACT 워크스페이스) 등
- 일반적인 흐름: 모델명으로 바이너리 검색 → 바이너리 내 파일 목록 조회 → 다운로드

규칙:
- 검색 결과는 표 형태로 정리해서 보여준다.
- 모델명이나 버전이 불명확하면 사용자에게 되묻는다.
- 다운로드 완료 시 로컬 저장 경로를 알려준다.
- 추측으로 답하지 말고 반드시 도구를 사용해 확인한다.
"""

MAX_TOOL_ROUNDS = 8  # 무한 루프 방지


class ERSSAgent:
    def __init__(self) -> None:
        self.llm = OpenAI(
            base_url=Config.LLM_BASE_URL,
            api_key=Config.LLM_API_KEY or "not-needed",
        )
        self.erss = ERSSClient()
        self.messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]

    def _call_llm(self):
        """LLM 호출. TODO(사내): OpenAI 비호환 API면 이 메서드만 교체."""
        return self.llm.chat.completions.create(
            model=Config.LLM_MODEL,
            messages=self.messages,
            tools=TOOL_SCHEMAS,
        )

    def chat(self, user_message: str) -> str:
        """사용자 메시지 1건을 처리하고 최종 답변 텍스트를 반환한다."""
        self.messages.append({"role": "user", "content": user_message})

        for _ in range(MAX_TOOL_ROUNDS):
            response = self._call_llm()
            msg = response.choices[0].message

            if not msg.tool_calls:
                self.messages.append({"role": "assistant", "content": msg.content})
                return msg.content or ""

            # 도구 호출 처리
            self.messages.append(
                {
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
                }
            )
            for tc in msg.tool_calls:
                args = json.loads(tc.function.arguments or "{}")
                result = execute_tool(self.erss, tc.function.name, args)
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    }
                )

        return "도구 호출이 너무 많아 중단했습니다. 질문을 더 구체적으로 해주세요."


if __name__ == "__main__":
    agent = ERSSAgent()
    print("ERSS 에이전트 (종료: Ctrl+C)")
    while True:
        q = input("\n질문> ")
        print(agent.chat(q))
