"""환경 설정. .env 파일에서 로드한다."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Config:
    # ERSS
    ERSS_BASE_URL: str = os.getenv("ERSS_BASE_URL", "")
    ERSS_SSO_TOKEN: str = os.getenv("ERSS_SSO_TOKEN", "")
    ERSS_SSO_COOKIE: str = os.getenv("ERSS_SSO_COOKIE", "")

    # 사내 LLM
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "")

    # 다운로드 경로
    DOWNLOAD_DIR: Path = Path(os.getenv("DOWNLOAD_DIR", "./downloads"))

    @classmethod
    def validate(cls) -> list[str]:
        """필수 설정 누락 목록을 반환. 비어 있으면 정상."""
        missing = []
        if not cls.ERSS_BASE_URL:
            missing.append("ERSS_BASE_URL")
        if not cls.LLM_BASE_URL:
            missing.append("LLM_BASE_URL")
        if not cls.LLM_MODEL:
            missing.append("LLM_MODEL")
        return missing


Config.DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
