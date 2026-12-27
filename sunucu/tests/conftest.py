"""Ortak fixture'lar: her test boş, bellekte kurulu ayrı bir veritabanıyla başlar."""

import os
from datetime import datetime, timedelta

# Testler .env'e bağımlı olmasın; app içe aktarılmadan önce ayarlanmalı.
os.environ.setdefault("SECRET_KEY", "test-icin-gizli-anahtar-en-az-32-bayt-uzunlukta")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.guvenlik import giris_sinirlayici, sifre_ozetle, token_uret
from app.main import app
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB
from app.veritabani import Base, get_db, sqlite_ayarla


@pytest.fixture
def oturum_fabrikasi():
    # StaticPool: tüm Session'lar aynı bağlantıyı paylaşır; yoksa her bağlantı
    # kendi boş :memory: veritabanını görürdü.
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    sqlite_ayarla(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine)
    Base.metadata.drop_all(engine)


@pytest.fixture
def client(oturum_fabrikasi):
    def test_db():
        db = oturum_fabrikasi()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = test_db
    giris_sinirlayici.sifirla()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def veri(oturum_fabrikasi):
    """Bir kütüphaneci, iki üye, iki kitap ekler.

    kitap1: iki nüsha (B1-1, B1-2), kitap2: tek nüsha (B2-1).
    """
    db = oturum_fabrikasi()
    kutuphaneci = KullaniciDB(kullanici_adi="kutup", sifre_ozeti=sifre_ozetle("sifre1234"), rol="kutuphaneci")
    uye1 = KullaniciDB(kullanici_adi="uye1", sifre_ozeti=sifre_ozetle("sifre1234"), rol="uye")
    uye2 = KullaniciDB(kullanici_adi="uye2", sifre_ozeti=sifre_ozetle("sifre1234"), rol="uye")
    kitap1 = KitapDB(baslik="Python", yazar="Guido", isbn="1111111111", yayin_yili=2020, kategori="Bilgisayar")
    kitap2 = KitapDB(baslik="Roman Kitabı", yazar="Yazar", isbn="2222222222", yayin_yili=1990, kategori="Roman")
    kitap1.nushalar = [NushaDB(barkod="B1-1"), NushaDB(barkod="B1-2")]
    kitap2.nushalar = [NushaDB(barkod="B2-1")]
    db.add_all([kutuphaneci, uye1, uye2, kitap1, kitap2])
    db.commit()
    sonuc = {
        "kutuphaneci": kutuphaneci.id,
        "uye1": uye1.id,
        "uye2": uye2.id,
        "kitap1": kitap1.id,
        "kitap2": kitap2.id,
        "nusha1a": kitap1.nushalar[0].id,
        "nusha1b": kitap1.nushalar[1].id,
        "nusha2": kitap2.nushalar[0].id,
        "baslik": {
            "kutuphaneci": {"Authorization": f"Bearer {token_uret(kutuphaneci)}"},
            "uye1": {"Authorization": f"Bearer {token_uret(uye1)}"},
            "uye2": {"Authorization": f"Bearer {token_uret(uye2)}"},
        },
    }
    db.close()
    return sonuc


@pytest.fixture
def gecikmis_odunc(oturum_fabrikasi, veri):
    """uye1'in kitap1'den bir nüshası 3 gün gecikmiş olsun."""
    db = oturum_fabrikasi()
    simdi = datetime.now()
    nusha = db.get(NushaDB, veri["nusha1a"])
    nusha.durum = "oduncte"
    odunc = OduncDB(
        nusha_id=nusha.id,
        kullanici_id=veri["uye1"],
        alis_tarihi=(simdi - timedelta(days=17)).isoformat(timespec="seconds"),
        son_iade_tarihi=(simdi - timedelta(days=3)).isoformat(timespec="seconds"),
        iade_tarihi=None,
        durum="aktif",
    )
    db.add(odunc)
    db.commit()
    odunc_id = odunc.id
    db.close()
    return odunc_id
