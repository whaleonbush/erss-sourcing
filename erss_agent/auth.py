"""ERSS SSO 인증 처리.

TODO(사내): 사내 SSO 방식에 맞게 구현 필요.
확인 방법: 브라우저에서 ERSS 로그인 후 개발자도구(F12) → Network 탭에서
API 요청의 Request Headers를 확인.
  - "Authorization: Bearer xxx" 형태면 → 토큰 방식 (ERSS_SSO_TOKEN 사용)
  - "Cookie: SSOID=xxx; ..." 형태면 → 쿠키 방식 (ERSS_SSO_COOKIE 사용)
"""
import httpx

from .config import Config


class ERSSAuthError(Exception):
    """인증 실패 (토큰 만료 등)."""


def get_auth_headers() -> dict[str, str]:
    """ERSS API 호출에 필요한 인증 헤더를 반환한다.

    TODO(사내): 실제 헤더 이름/형식 확인 후 수정.
    """
    headers: dict[str, str] = {}
    if Config.ERSS_SSO_TOKEN:
        headers["Authorization"] = f"Bearer {Config.ERSS_SSO_TOKEN}"
    if Config.ERSS_SSO_COOKIE:
        headers["Cookie"] = Config.ERSS_SSO_COOKIE
    if not headers:
        raise ERSSAuthError(
            ".env에 ERSS_SSO_TOKEN 또는 ERSS_SSO_COOKIE를 설정하세요."
        )
    return headers


def refresh_token() -> None:
    """토큰 만료 시 재발급.

    TODO(사내): SSO 재로그인 플로우 구현 (가능한 경우).
    1차 버전에서는 미구현 — 만료되면 브라우저에서 토큰을 다시 복사해 .env 갱신.
    """
    raise ERSSAuthError(
        "토큰이 만료되었습니다. 브라우저에서 ERSS 재로그인 후 "
        ".env의 토큰/쿠키를 갱신하세요."
    )


def check_auth(client: httpx.Client) -> bool:
    """인증이 유효한지 가벼운 API 호출로 확인.

    TODO(사내): 사용자 정보 조회 등 가벼운 실제 엔드포인트로 교체.
    """
    try:
        resp = client.get(f"{Config.ERSS_BASE_URL}/api/me")  # TODO(사내): 실제 경로
        return resp.status_code == 200
    except httpx.HTTPError:
        return False
