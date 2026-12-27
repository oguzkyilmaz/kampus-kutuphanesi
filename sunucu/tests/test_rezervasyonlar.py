"""Rezervasyon kuralları, sahiplik denetimi ve WebSocket bildirimi testleri."""


def nusha2_oduncte(client, veri):
    """kitap2'nin tek nüshasını uye1'e ödünç verir; kitap2 artık rezerve edilebilir."""
    return client.post(
        "/oduncler",
        json={"nushaId": veri["nusha2"], "kullaniciId": veri["uye1"]},
        headers=veri["baslik"]["kutuphaneci"],
    ).json()


def test_tokensiz_rezervasyon_401(client, veri):
    assert client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}).status_code == 401


def test_rafta_nusha_varken_rezervasyon_409(client, veri):
    r = client.post("/rezervasyonlar", json={"kitapId": veri["kitap1"]}, headers=veri["baslik"]["uye1"])
    assert r.status_code == 409


def test_rezervasyon_201_ve_ikincisi_409(client, veri):
    nusha2_oduncte(client, veri)
    b = veri["baslik"]["uye2"]
    r = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=b)
    assert r.status_code == 201 and r.json()["durum"] == "bekliyor"
    r2 = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=b)
    assert r2.status_code == 409


def test_elindeki_kitabi_rezerve_edemez_409(client, veri):
    nusha2_oduncte(client, veri)  # kitap2 uye1'de
    r = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=veri["baslik"]["uye1"])
    assert r.status_code == 409
    assert r.json()["detail"] == "Bu kitabın bir nüshası zaten sizde"


def test_olmayan_kitaba_rezervasyon_404(client, veri):
    r = client.post("/rezervasyonlar", json={"kitapId": 999}, headers=veri["baslik"]["uye1"])
    assert r.status_code == 404


def test_kutuphaneci_rezervasyon_yapamaz_403(client, veri):
    r = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=veri["baslik"]["kutuphaneci"])
    assert r.status_code == 403


def test_baskasinin_rezervasyonunu_iptal_403(client, veri):
    nusha2_oduncte(client, veri)
    rez = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=veri["baslik"]["uye2"]).json()
    r = client.delete(f"/rezervasyonlar/{rez['id']}", headers=veri["baslik"]["uye1"])
    assert r.status_code == 403


def test_kendi_rezervasyonunu_iptal_204(client, veri):
    nusha2_oduncte(client, veri)
    b = veri["baslik"]["uye2"]
    rez = client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=b).json()
    assert client.delete(f"/rezervasyonlar/{rez['id']}", headers=b).status_code == 204
    benim = client.get("/rezervasyonlar/benim", headers=b).json()
    assert benim[0]["durum"] == "iptal"


def test_iade_sirdakini_hazir_yapar_ve_bildirim_gider(client, veri):
    odunc = nusha2_oduncte(client, veri)
    b2 = veri["baslik"]["uye2"]
    client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=b2)

    token = b2["Authorization"].removeprefix("Bearer ")
    with client.websocket_connect(f"/ws?token={token}") as ws:
        client.post(f"/oduncler/{odunc['id']}/iade", headers=veri["baslik"]["kutuphaneci"])
        mesaj = ws.receive_json()
    assert mesaj["tur"] == "rezervasyon_hazir"
    assert mesaj["kitapBaslik"] == "Roman Kitabı"
    assert client.get("/rezervasyonlar/benim", headers=b2).json()[0]["durum"] == "hazir"


def test_hazir_rezervasyon_odunc_alininca_tamamlanir(client, veri):
    odunc = nusha2_oduncte(client, veri)
    b2 = veri["baslik"]["uye2"]
    client.post("/rezervasyonlar", json={"kitapId": veri["kitap2"]}, headers=b2)
    client.post(f"/oduncler/{odunc['id']}/iade", headers=veri["baslik"]["kutuphaneci"])
    client.post(
        "/oduncler",
        json={"nushaId": veri["nusha2"], "kullaniciId": veri["uye2"]},
        headers=veri["baslik"]["kutuphaneci"],
    )
    assert client.get("/rezervasyonlar/benim", headers=b2).json()[0]["durum"] == "tamamlandi"
