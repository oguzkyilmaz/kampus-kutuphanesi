"""Katalog testleri: listeleme, filtre, sayfalama, arama ve yönetim."""

YENI_KITAP = {
    "baslik": "Yeni Kitap",
    "yazar": "Biri",
    "isbn": "3333333333",
    "yayinYili": 2024,
    "kategori": "Bilim",
}


def test_ziyaretci_katalogu_gorur(client, veri):
    r = client.get("/kitaplar")
    assert r.status_code == 200
    assert len(r.json()) == 2
    python = next(k for k in r.json() if k["baslik"] == "Python")
    assert python["raftaSayisi"] == 2


def test_kategori_filtresi(client, veri):
    r = client.get("/kitaplar", params={"kategori": "Roman"})
    assert [k["baslik"] for k in r.json()] == ["Roman Kitabı"]


def test_sayfalama(client, veri):
    birinci = client.get("/kitaplar", params={"sayfa": 1, "boyut": 1}).json()
    ikinci = client.get("/kitaplar", params={"sayfa": 2, "boyut": 1}).json()
    assert len(birinci) == 1 and len(ikinci) == 1
    assert birinci[0]["id"] != ikinci[0]["id"]


def test_gecersiz_sayfa_422(client):
    assert client.get("/kitaplar", params={"sayfa": 0}).status_code == 422


def test_metin_aramasi_yazarda_da_arar(client, veri):
    r = client.get("/kitaplar", params={"q": "guido"})
    assert [k["baslik"] for k in r.json()] == ["Python"]


def test_kategoriler_rotasi_kitap_idsi_sanilmaz(client, veri):
    r = client.get("/kitaplar/kategoriler")
    assert r.status_code == 200
    assert r.json() == ["Bilgisayar", "Roman"]


def test_kitap_detayi_nushalarla(client, veri):
    r = client.get(f"/kitaplar/{veri['kitap1']}")
    assert r.status_code == 200
    assert {n["barkod"] for n in r.json()["nushalar"]} == {"B1-1", "B1-2"}


def test_olmayan_kitap_404(client):
    assert client.get("/kitaplar/999").status_code == 404


def test_tokensiz_kitap_ekleme_401(client):
    assert client.post("/kitaplar", json=YENI_KITAP).status_code == 401


def test_uye_kitap_ekleyemez_403(client, veri):
    r = client.post("/kitaplar", json=YENI_KITAP, headers=veri["baslik"]["uye1"])
    assert r.status_code == 403


def test_kutuphaneci_kitap_ve_nusha_ekler(client, veri):
    b = veri["baslik"]["kutuphaneci"]
    r = client.post("/kitaplar", json=YENI_KITAP, headers=b)
    assert r.status_code == 201
    kitap_id = r.json()["id"]
    n = client.post(f"/kitaplar/{kitap_id}/nushalar", json={"barkod": "YENI-1"}, headers=b)
    assert n.status_code == 201 and n.json()["durum"] == "rafta"


def test_ayni_isbn_409(client, veri):
    kopya = {**YENI_KITAP, "isbn": "1111111111"}
    r = client.post("/kitaplar", json=kopya, headers=veri["baslik"]["kutuphaneci"])
    assert r.status_code == 409


def test_ayni_barkod_409(client, veri):
    r = client.post(
        f"/kitaplar/{veri['kitap2']}/nushalar",
        json={"barkod": "B1-1"},
        headers=veri["baslik"]["kutuphaneci"],
    )
    assert r.status_code == 409


def test_aktif_odunclu_kitap_silinemez_409(client, veri, gecikmis_odunc):
    r = client.delete(f"/kitaplar/{veri['kitap1']}", headers=veri["baslik"]["kutuphaneci"])
    assert r.status_code == 409


def test_odunsuz_kitap_silinir_204(client, veri):
    b = veri["baslik"]["kutuphaneci"]
    assert client.delete(f"/kitaplar/{veri['kitap2']}", headers=b).status_code == 204
    assert client.get(f"/kitaplar/{veri['kitap2']}").status_code == 404
