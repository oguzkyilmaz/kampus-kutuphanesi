"""İncelemede bulunan hataların geri gelmemesi için testler."""


from app.orm_modeller import KitapDB


def odunc(client, veri, nusha, uye):
    return client.post("/oduncler", json={"nushaId": veri[nusha], "kullaniciId": veri[uye]},
                       headers=veri["baslik"]["kutuphaneci"])


def test_uzun_turkce_sifre_422_ve_401(client, veri):
    assert client.post("/auth/kayit", json={"kullaniciAdi": "uzun", "sifre": "ş" * 40}).status_code == 422
    r = client.post("/auth/token", data={"username": "uye1", "password": "a" * 100})
    assert r.status_code == 401


def test_gecmisi_olan_kitap_arsivlenir_kayit_kalir(client, veri):
    k = veri["baslik"]["kutuphaneci"]
    o = odunc(client, veri, "nusha2", "uye1").json()
    client.post(f"/oduncler/{o['id']}/iade", headers=k)
    yol = f"/kitaplar/{veri['kitap2']}"
    isbn = client.get(yol).json()["isbn"]
    assert client.delete(yol, headers=k).status_code == 204
    assert client.get(yol).status_code == 404
    assert odunc(client, veri, "nusha2", "uye2").status_code == 404
    assert len(client.get("/oduncler/benim", headers=veri["baslik"]["uye1"]).json()) == 1
    yeni = {"baslik": "Geri", "yazar": "Y", "isbn": isbn, "yayinYili": 2000, "kategori": "Roman"}
    assert client.post("/kitaplar", json=yeni, headers=k).json()["id"] == veri["kitap2"]
    n = client.post(f"{yol}/nushalar", json={"barkod": "B2-1"}, headers=k)
    assert n.json()["id"] == veri["nusha2"]


def test_nusha_duzenle_sil_ve_yetki(client, veri):
    k, u = veri["baslik"]["kutuphaneci"], veri["baslik"]["uye1"]
    yol = f"/nushalar/{veri['nusha1b']}"
    assert client.delete(yol, headers=u).status_code == 403
    assert client.put(yol, json={"barkod": "B1-1"}, headers=k).status_code == 409
    assert client.put(yol, json={"barkod": "B1-9"}, headers=k).json()["barkod"] == "B1-9"
    assert client.delete(yol, headers=k).status_code == 204


def test_hazir_rezervasyon_korunur_ve_sira_ilerler(client, veri):
    k, u1, u2 = (veri["baslik"][a] for a in ("kutuphaneci", "uye1", "uye2"))
    client.post("/auth/kayit", json={"kullaniciAdi": "uye3", "sifre": "sifre1234"})
    t = client.post("/auth/token", data={"username": "uye3", "password": "sifre1234"}).json()["access_token"]
    u3 = {"Authorization": f"Bearer {t}"}
    o = odunc(client, veri, "nusha2", "uye1").json()
    rez = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=u2).json()
    client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=u3)
    client.post(f"/oduncler/{o['id']}/iade", headers=k)
    assert odunc(client, veri, "nusha2", "uye1").status_code == 409
    assert client.get("/rezervasyonlar/benim", headers=u3).json()[0]["durum"] == "bekliyor"
    client.delete(f"/rezervasyonlar/{rez['id']}", headers=u2)
    assert client.get("/rezervasyonlar/benim", headers=u3).json()[0]["durum"] == "hazir"


def test_nushasiz_kitaba_rezervasyon_409(client, veri):
    k = veri["baslik"]["kutuphaneci"]
    client.delete(f"/nushalar/{veri['nusha2']}", headers=k)
    r = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=veri["baslik"]["uye1"])
    assert r.status_code == 409


def test_turkce_arama(client, veri):
    for q in ("KİTABI", "kitabı", "kitabi"):
        assert len(client.get("/kitaplar", params={"q": q}).json()) == 1
    assert client.get("/kitaplar", params={"q": "%"}).json() == []


def test_gecersiz_girdiler(client, veri):
    k = veri["baslik"]["kutuphaneci"]
    kitap = {"baslik": "A", "yazar": "B", "isbn": "111-111-111-1", "yayinYili": 2000, "kategori": "C"}
    assert client.post("/kitaplar", json=kitap, headers=k).status_code == 409
    for alan, deger in (("baslik", "   "), ("isbn", "----------")):
        assert client.post("/kitaplar", json={**kitap, alan: deger}, headers=k).status_code == 422
    assert client.get("/kitaplar/99999999999999999999").status_code == 422


def test_ayrilan_nusha_varken_siraya_girilebilir(client, veri):
    k, u2 = veri["baslik"]["kutuphaneci"], veri["baslik"]["uye2"]
    o = odunc(client, veri, "nusha2", "uye1").json()
    client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=u2)
    client.post(f"/oduncler/{o['id']}/iade", headers=k)
    assert client.get(f"/kitaplar/{veri['kitap2']}").json()["musaitSayisi"] == 0
    r = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=veri["baslik"]["uye1"])
    assert r.status_code == 201


def test_eski_isbn_okunurken_500_vermez(client, veri, oturum_fabrikasi):
    db = oturum_fabrikasi()
    db.get(KitapDB, veri["kitap2"]).isbn = "123456789012"
    db.commit()
    db.close()
    assert client.get(f"/kitaplar/{veri['kitap2']}").status_code == 200
