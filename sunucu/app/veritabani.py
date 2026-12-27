"""Veritabanı bağlantısı: engine, oturum fabrikası ve tüm modellerin taban sınıfı."""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.ayarlar import get_ayarlar


def kucult(metin: str) -> str:
    """Türkçe duyarlı küçültme: İ, I, ı, i aramada aynı sayılır (SQLite lower() yalnız ASCII bilir)."""
    return metin.replace("İ", "i").lower().replace("ı", "i")


def sqlite_ayarla(engine_nesnesi: Engine) -> None:
    """SQLite'ı iki konuda sıkılaştırır.

    1. foreign_keys=ON: SQLite yabancı anahtarları varsayılan olarak denetlemez.
    2. BEGIN IMMEDIATE: transaction başlar başlamaz yazma kilidi alınır; iki
       kütüphaneci aynı anda aynı nüshayı ödünç verirse ikincisi bekler ve
       nüshayı artık 'oduncte' görür (ödünç verme transaction'ı bu sayede güvenli).
    """

    @event.listens_for(engine_nesnesi, "connect")
    def _baglanti_acilinca(dbapi_baglanti, _kayit):
        dbapi_baglanti.isolation_level = None
        dbapi_baglanti.execute("PRAGMA foreign_keys=ON")
        dbapi_baglanti.create_function("kucult", 1, kucult)

    @event.listens_for(engine_nesnesi, "begin")
    def _begin_immediate(baglanti):
        baglanti.exec_driver_sql("BEGIN IMMEDIATE")


engine = create_engine(get_ayarlar().veritabani_url, echo=False)
sqlite_ayarla(engine)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    """Her istek için yeni bir Session açar; istek bitince (hata olsa bile) kapatır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
