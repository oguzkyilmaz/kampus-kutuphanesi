"""Uygulama ayarları: gizli bilgiler koda değil `.env` dosyasına yazılır (O10)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Ayarlar(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    veritabani_url: str = "sqlite:///kutuphane.db"


@lru_cache
def get_ayarlar() -> Ayarlar:
    # lru_cache: .env dosyası her istekte değil, yalnızca ilk çağrıda okunur.
    return Ayarlar()
