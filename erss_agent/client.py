"""ERSS REST API 클라이언트.

TODO(사내): 모든 엔드포인트 경로/파라미터/응답 필드를 실제 ERSS API에 맞게 수정.
확인 방법: ERSS Swagger 문서가 있으면 참조. 없으면 브라우저 개발자도구
Network 탭에서 검색/다운로드 시 발생하는 실제 요청을 캡처해서 맞춘다.

단독 테스트: python -m erss_agent.client
"""
from pathlib import Path
from typing import Any

import httpx

from .auth import ERSSAuthError, get_auth_headers
from .config import Config

# 오디오 파라미터 파일로 취급할 확장자/파일명 패턴
AUDIO_PARAM_PATTERNS = [".acdb", ".qwsp", "acdb_cal", "workspacefile"]


class ERSSClient:
    def __init__(self) -> None:
        self._client = httpx.Client(
            base_url=Config.ERSS_BASE_URL,
            headers=get_auth_headers(),
            timeout=60.0,
            verify=False,  # TODO(사내): 사내 루트 인증서 설정 후 True 권장
        )

    def _get(self, path: str, **params: Any) -> Any:
        resp = self._client.get(path, params={k: v for k, v in params.items() if v is not None})
        if resp.status_code in (401, 403):
            raise ERSSAuthError("인증 만료 — .env의 토큰/쿠키를 갱신하세요.")
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # 검색 API
    # ------------------------------------------------------------------

    def search_binaries(
        self, model: str, version: str | None = None, limit: int = 10
    ) -> list[dict]:
        """모델명(예: SM-S931)으로 바이너리를 검색한다.

        TODO(사내): 실제 엔드포인트/파라미터로 수정.
        반환 예시: [{"binary_id": ..., "model": ..., "version": ..., "date": ...}]
        """
        data = self._get(
            "/api/binaries/search",  # TODO(사내)
            model=model,
            version=version,
            limit=limit,
        )
        # TODO(사내): 응답 구조에 맞게 필요한 필드만 추려서 반환
        return data.get("results", data)

    def search_cl(self, keyword: str, limit: int = 10) -> list[dict]:
        """CL 번호 또는 키워드로 CL(Change List)을 검색한다.

        TODO(사내): 실제 엔드포인트/파라미터로 수정.
        """
        data = self._get("/api/cl/search", q=keyword, limit=limit)  # TODO(사내)
        return data.get("results", data)

    def list_files(self, binary_id: str, pattern: str | None = None) -> list[dict]:
        """바이너리에 포함된 파일 목록을 조회한다.

        pattern이 주어지면 파일명에 해당 문자열이 포함된 것만 반환.
        TODO(사내): 실제 엔드포인트로 수정.
        반환 예시: [{"file_id": ..., "name": ..., "size": ..., "path": ...}]
        """
        data = self._get(f"/api/binaries/{binary_id}/files")  # TODO(사내)
        files = data.get("files", data)
        if pattern:
            files = [f for f in files if pattern.lower() in f.get("name", "").lower()]
        return files

    def list_audio_param_files(self, binary_id: str) -> list[dict]:
        """오디오 파라미터 파일(acdb, qwsp 등)만 필터링해서 반환."""
        files = self.list_files(binary_id)
        return [
            f
            for f in files
            if any(p in f.get("name", "").lower() for p in AUDIO_PARAM_PATTERNS)
        ]

    # ------------------------------------------------------------------
    # 다운로드 API
    # ------------------------------------------------------------------

    def download_file(self, file_id: str, filename: str) -> str:
        """파일을 다운로드하고 로컬 저장 경로를 반환한다.

        TODO(사내): 실제 다운로드 엔드포인트로 수정.
        """
        dest = Config.DOWNLOAD_DIR / Path(filename).name
        with self._client.stream(
            "GET", f"/api/files/{file_id}/download"  # TODO(사내)
        ) as resp:
            resp.raise_for_status()
            with open(dest, "wb") as fh:
                for chunk in resp.iter_bytes():
                    fh.write(chunk)
        return str(dest.resolve())


if __name__ == "__main__":
    client = ERSSClient()
    print(client.search_binaries("SM-S931", limit=3))
