"""SQLAlchemy ORM modelleri: her sınıf bir tablonun satırıdır.

İlişkiler: Kitap 1–N Nusha, Nusha 1–N Odunc, Kullanici 1–N Odunc,
Kitap 1–N Rezervasyon, Kullanici 1–N Rezervasyon.
Bu sınıflar API'ye doğrudan dönmez; dışarıya app/modeller.py'deki Pydantic modelleri çıkar.
"""

from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class KullaniciDB(Base):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(unique=True)
    sifre_ozeti: Mapped[str]
    rol: Mapped[str] = mapped_column(default="uye")  # 'uye' | 'kutuphaneci'

    oduncler: Mapped[list["OduncDB"]] = relationship(back_populates="kullanici")
    rezervasyonlar: Mapped[list["RezervasyonDB"]] = relationship(back_populates="kullanici")


class KitapDB(Base):
    __tablename__ = "kitaplar"

    id: Mapped[int] = mapped_column(primary_key=True)
    baslik: Mapped[str]
    yazar: Mapped[str]
    isbn: Mapped[str] = mapped_column(unique=True)
    yayin_yili: Mapped[int]
    kategori: Mapped[str]
    arsivlendi: Mapped[bool] = mapped_column(default=False)  # geçmişi olan silinmez, gizlenir

    # Kitap silinince nüshaları ve rezervasyonları da silinir; aktif ödüncü
    # olan kitabın silinmesini servis katmanı zaten 409 ile engeller.
    nushalar: Mapped[list["NushaDB"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )
    rezervasyonlar: Mapped[list["RezervasyonDB"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )


class NushaDB(Base):
    __tablename__ = "nushalar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    barkod: Mapped[str] = mapped_column(unique=True)
    durum: Mapped[str] = mapped_column(default="rafta")  # 'rafta' | 'oduncte' | 'kayip'
    arsivlendi: Mapped[bool] = mapped_column(default=False)

    kitap: Mapped["KitapDB"] = relationship(back_populates="nushalar")
    oduncler: Mapped[list["OduncDB"]] = relationship(
        back_populates="nusha", cascade="all, delete-orphan"
    )


class OduncDB(Base):
    """İade edilen ödünç silinmez, durum='iade_edildi' olarak saklanır (Z4)."""

    __tablename__ = "oduncler"

    id: Mapped[int] = mapped_column(primary_key=True)
    nusha_id: Mapped[int] = mapped_column(ForeignKey("nushalar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    alis_tarihi: Mapped[str]
    son_iade_tarihi: Mapped[str]
    iade_tarihi: Mapped[str | None]
    durum: Mapped[str] = mapped_column(default="aktif")  # 'aktif' | 'iade_edildi'
    uzatildi: Mapped[bool] = mapped_column(default=False)  # E5: tek uzatma hakkı

    nusha: Mapped["NushaDB"] = relationship(back_populates="oduncler")
    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="oduncler")


class RezervasyonDB(Base):
    __tablename__ = "rezervasyonlar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    olusturma_zamani: Mapped[str]
    # 'bekliyor' | 'hazir' | 'iptal' | 'tamamlandi'
    durum: Mapped[str] = mapped_column(default="bekliyor")

    kitap: Mapped["KitapDB"] = relationship(back_populates="rezervasyonlar")
    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="rezervasyonlar")


# Kısmi UNIQUE indeks (Z3): bir nüshanın aynı anda en fazla bir AKTİF ödüncü olur.
# Düz UNIQUE(nusha_id) olmaz, çünkü iade edilmiş eski kayıtlar da tabloda kalır.
# Uygulama kodu kontrolü atlansa bile (ör. iki eşzamanlı istek) veritabanı reddeder.
Index(
    "ux_oduncler_aktif_nusha",
    OduncDB.nusha_id,
    unique=True,
    sqlite_where=(OduncDB.durum == "aktif"),
)
