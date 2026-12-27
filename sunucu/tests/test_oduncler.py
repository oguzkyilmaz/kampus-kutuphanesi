"""Ödünç verme, iade, limit, kısmi UNIQUE indeks ve süre uzatma testleri."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.orm_modeller import OduncDB


def odunc_ver(client, veri, nusha_anahtari, uye="uye1"):
    return client.post(
        "/oduncler",
        json={"nushaId": veri[nusha_anahtari], "kullaniciId": veri[uye]},
        headers=veri["baslik"]["kutuphaneci"],
    )


def test_odunc_ver_201_ve_nusha_oduncte(client, veri):
    r = odunc_ver(client, veri, "nusha1a")
    assert r.status_code == 201
    assert r.json()["durum"] == "aktif" and r.json()["kitapBaslik"] == "Python"
    detay = client.get(f"/kitaplar/{veri['kitap1']}").json()
    assert detay["raftaSayisi"] == 1


def test_ayni_nusha_iki_kez_409(client, veri):
    odunc_ver(client, veri, "nusha1a")
    r = odunc_ver(client, veri, "nusha1a", uye="uye2")
    assert r.status_code == 409
    assert r.json()["detail"] == "Nüsha rafta değil"


def test_kismi_indeks_veritabaninda_da_engeller(oturum_fabrikasi, veri):
    """Uygulama kontrolü atlansa bile aynı nüshaya ikinci aktif ödünç yazılamaz."""
    db = oturum_fabrikasi()
    ortak = dict(nusha_id=veri["nusha1a"], alis_tarihi="2026-01-01", son_iade_tarihi="2026-01-15",
                 iade_tarihi=None, durum="aktif")
    db.add(OduncDB(kullanici_id=veri["uye1"], **ortak))
    db.commit()
    db.add(OduncDB(kullanici_id=veri["uye2"], **ortak))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    # İade edilmiş kayıtlar ise aynı nüsha için çoğalabilir (indeks yalnızca 'aktif'i kapsar).
    db.add(OduncDB(kullanici_id=veri["uye2"], **{**ortak, "durum": "iade_edildi"}))
    db.commit()
    db.close()


def test_dorduncu_odunc_409(client, veri, oturum_fabrikasi):
    b = veri["baslik"]["kutuphaneci"]
    yeni = client.post(
        "/kitaplar",
        json={"baslik": "Ek", "yazar": "Y", "isbn": "4444444444", "yayinYili": 2000, "kategori": "Roman"},
        headers=b,
    ).json()
    ek_nusha = client.post(f"/kitaplar/{yeni['id']}/nushalar", json={"barkod": "EK-1"}, headers=b).json()
    for anahtar in ("nusha1a", "nusha1b", "nusha2"):
        assert odunc_ver(client, veri, anahtar).status_code == 201
    r = client.post("/oduncler", json={"nushaId": ek_nusha["id"], "kullaniciId": veri["uye1"]}, headers=b)
    assert r.status_code == 409
    assert "limit" in r.json()["detail"].lower()


def test_uye_odunc_veremez_403(client, veri):
    r = client.post(
        "/oduncler",
        json={"nushaId": veri["nusha1a"], "kullaniciId": veri["uye1"]},
        headers=veri["baslik"]["uye1"],
    )
    assert r.status_code == 403


def test_iade_sonrasi_nusha_rafta_kayit_saklanir(client, veri):
    odunc_id = odunc_ver(client, veri, "nusha2").json()["id"]
    r = client.post(f"/oduncler/{odunc_id}/iade", headers=veri["baslik"]["kutuphaneci"])
    assert r.status_code == 200
    assert r.json()["durum"] == "iade_edildi" and r.json()["iadeTarihi"] is not None
    assert client.get(f"/kitaplar/{veri['kitap2']}").json()["raftaSayisi"] == 1
    # İkinci iade denemesi
    assert client.post(f"/oduncler/{odunc_id}/iade", headers=veri["baslik"]["kutuphaneci"]).status_code == 409


def test_benim_sadece_kendi_oduncleri(client, veri):
    odunc_ver(client, veri, "nusha1a", uye="uye1")
    odunc_ver(client, veri, "nusha2", uye="uye2")
    r = client.get("/oduncler/benim", headers=veri["baslik"]["uye1"])
    assert r.status_code == 200
    assert [o["kullaniciId"] for o in r.json()] == [veri["uye1"]]


def test_benim_tokensiz_401(client):
    assert client.get("/oduncler/benim").status_code == 401


def test_gecikmis_listesi(client, veri, gecikmis_odunc):
    odunc_ver(client, veri, "nusha2", uye="uye2")  # gecikmemiş
    r = client.get("/oduncler", params={"gecikmis": "true"}, headers=veri["baslik"]["kutuphaneci"])
    assert r.status_code == 200
    assert [o["id"] for o in r.json()] == [gecikmis_odunc]
    assert r.json()[0]["gecikmis"] is True


def test_uye_tum_oduncleri_goremez_403(client, veri):
    assert client.get("/oduncler", headers=veri["baslik"]["uye1"]).status_code == 403


def test_sure_uzatma_bir_kez(client, veri):
    odunc = odunc_ver(client, veri, "nusha2").json()
    b = veri["baslik"]["uye1"]
    r = client.post(f"/oduncler/{odunc['id']}/uzat", headers=b)
    assert r.status_code == 200 and r.json()["uzatildi"] is True
    assert r.json()["sonIadeTarihi"] > odunc["sonIadeTarihi"]
    assert client.post(f"/oduncler/{odunc['id']}/uzat", headers=b).status_code == 409


def test_baskasinin_oduncunu_uzatamaz_403(client, veri):
    odunc = odunc_ver(client, veri, "nusha2", uye="uye1").json()
    r = client.post(f"/oduncler/{odunc['id']}/uzat", headers=veri["baslik"]["uye2"])
    assert r.status_code == 403


def test_bekleyen_rezervasyon_varsa_uzatilamaz(client, veri):
    odunc = odunc_ver(client, veri, "nusha2", uye="uye1").json()
    client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=veri["baslik"]["uye2"])
    r = client.post(f"/oduncler/{odunc['id']}/uzat", headers=veri["baslik"]["uye1"])
    assert r.status_code == 409


def test_gecikmis_odunc_uzatilamaz(client, veri, gecikmis_odunc):
    r = client.post(f"/oduncler/{gecikmis_odunc}/uzat", headers=veri["baslik"]["uye1"])
    assert r.status_code == 409
