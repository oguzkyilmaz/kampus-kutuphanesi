"""Kayıt, giriş, token ve hız sınırı testleri."""


def test_kayit_201_ve_sifre_donmez(client):
    r = client.post("/auth/kayit", json={"kullaniciAdi": "yeni", "sifre": "gizli1234"})
    assert r.status_code == 201
    govde = r.json()
    assert govde["kullaniciAdi"] == "yeni" and govde["rol"] == "uye"
    assert "sifre" not in govde and "sifreOzeti" not in govde


def test_ayni_kullanici_adi_409(client):
    client.post("/auth/kayit", json={"kullaniciAdi": "yeni", "sifre": "gizli1234"})
    r = client.post("/auth/kayit", json={"kullaniciAdi": "yeni", "sifre": "baska1234"})
    assert r.status_code == 409


def test_kisa_sifre_422(client):
    r = client.post("/auth/kayit", json={"kullaniciAdi": "yeni", "sifre": "123"})
    assert r.status_code == 422


def test_giris_ve_ben(client):
    client.post("/auth/kayit", json={"kullaniciAdi": "yeni", "sifre": "gizli1234"})
    r = client.post("/auth/token", data={"username": "yeni", "password": "gizli1234"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    ben = client.get("/auth/ben", headers={"Authorization": f"Bearer {token}"})
    assert ben.status_code == 200 and ben.json()["kullaniciAdi"] == "yeni"


def test_yanlis_sifre_401(client, veri):
    r = client.post("/auth/token", data={"username": "uye1", "password": "yanlis999"})
    assert r.status_code == 401


def test_bozuk_token_401(client):
    r = client.get("/auth/ben", headers={"Authorization": "Bearer bozuk.token.degeri"})
    assert r.status_code == 401


def test_giris_hiz_siniri_429(client, veri):
    for _ in range(10):
        client.post("/auth/token", data={"username": "uye1", "password": "yanlis999"})
    r = client.post("/auth/token", data={"username": "uye1", "password": "sifre1234"})
    assert r.status_code == 429


def test_guvenlik_basliklari(client):
    r = client.get("/")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
