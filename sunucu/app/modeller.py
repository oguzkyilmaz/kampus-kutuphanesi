"""Pydantic modelleri: API'ye giren (Girdi) ve API'den çıkan (Cikti) veri biçimleri (O6).

Python'da alan adları snake_case yazılır; JSON'da to_camel ile camelCase görünür
(ör. son_iade_tarihi -> sonIadeTarihi). ORM modelleri ile ayrıdır: şifre özeti
gibi alanlar hiçbir çıktı modelinde yer almadığı için hiçbir cevaba sızamaz.
"""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class KamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, populate_by_name=True, from_attributes=True
    )


Rol = Literal["uye", "kutuphaneci"]
NushaDurumu = Literal["rafta", "oduncte", "kayip"]
OduncDurumu = Literal["aktif", "iade_edildi"]
RezervasyonDurumu = Literal["bekliyor", "hazir", "iptal", "tamamlandi"]


# --- Kullanıcı ve oturum ---

class KayitGirdi(KamelModel):
    # bcrypt yalnızca ilk 72 baytı dikkate alır; daha uzun şifreyi baştan reddediyoruz.
    kullanici_adi: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_.]+$")
    sifre: str = Field(min_length=8, max_length=72)

    @field_validator("sifre")
    @classmethod
    def bayt_siniri(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Şifre çok uzun (en fazla 72 bayt; Türkçe harfler 2 bayttır)")
        return v


class KullaniciCikti(KamelModel):
    id: int
    kullanici_adi: str
    rol: Rol


class Token(BaseModel):
    # OAuth2 standardı bu iki alanı snake_case bekler; KamelModel'den türemez.
    access_token: str
    token_type: str = "bearer"


# --- Kitap ve nüsha ---

class KitapTemel(KamelModel):
    baslik: str = Field(min_length=1, max_length=200)
    yazar: str = Field(min_length=1, max_length=120)
    isbn: str = Field(min_length=10, max_length=17, pattern=r"^[0-9-]+X?$")
    yayin_yili: int = Field(ge=1450, le=2100)
    kategori: str = Field(min_length=1, max_length=50)


class KitapGirdi(KitapTemel):
    """Sıkı doğrulama yalnız girişte: eskiden kaydedilmiş veri okunurken 500 vermez."""

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("isbn")
    @classmethod
    def isbn_sadelestir(cls, v: str) -> str:
        sade = v.replace("-", "")
        if not re.fullmatch(r"\d{13}|\d{9}[\dX]", sade):
            raise ValueError("ISBN 10 ya da 13 haneli olmalı")
        return sade


class KitapCikti(KitapTemel):
    id: int
    musait_sayisi: int = 0  # raftakiler eksi sıradaki üyeye ayrılanlar
    rafta_sayisi: int = 0
    nusha_sayisi: int = 0


class NushaGirdi(KamelModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    barkod: str = Field(min_length=3, max_length=40)


class NushaDurumGirdi(KamelModel):
    durum: NushaDurumu


class NushaCikti(KamelModel):
    id: int
    kitap_id: int
    barkod: str
    durum: NushaDurumu


class KitapDetayCikti(KitapCikti):
    nushalar: list[NushaCikti]


# --- Ödünç ---

class OduncGirdi(KamelModel):
    nusha_id: int = Field(gt=0)
    kullanici_id: int = Field(gt=0)


class OduncCikti(KamelModel):
    id: int
    nusha_id: int
    kullanici_id: int
    alis_tarihi: str
    son_iade_tarihi: str
    iade_tarihi: str | None
    durum: OduncDurumu
    uzatildi: bool
    # Arayüzün ek istek atmadan gösterebilmesi için ilişkilerden doldurulur.
    kitap_id: int
    kitap_baslik: str
    barkod: str
    kullanici_adi: str
    gecikmis: bool


# --- Rezervasyon ---

class RezervasyonGirdi(KamelModel):
    kitap_id: int = Field(gt=0)


class RezervasyonCikti(KamelModel):
    id: int
    kitap_id: int
    kullanici_id: int
    olusturma_zamani: str
    durum: RezervasyonDurumu
    kitap_baslik: str
