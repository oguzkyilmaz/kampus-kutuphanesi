# Kampüs Kütüphanesi Ödünç ve Rezervasyon Sistemi

IST4017 Web Programlama, 2026–2027 Güz dönem projesi (Proje 1).

Üyelerin katalogda arayıp nüsha durumlarını gördüğü, ödünçteki kitaplar için sıraya girdiği;
kütüphanecinin ödünç verdiği, iade aldığı ve gecikmeleri izlediği bir web uygulaması.

- **Ön yüz:** React 19 + TypeScript (Vite), react-router, düz CSS
- **Arka uç:** Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, SQLite
- **Kimlik:** bcrypt + PyJWT, OAuth2 password akışı

```
kampus-kutuphanesi/
├── sunucu/          FastAPI uygulaması (app/) ve pytest testleri (tests/)
├── istemci/         React + TypeScript uygulaması (src/)
└── rapor/           Proje raporu ve ekran görüntüleri
```

## Kurulum

Gereken araçlar: **Python 3.12**, **Node.js 22.22+** (24 LTS önerilir), npm.

### 1. Sunucu

```bash
cd sunucu
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # Windows: copy .env.example .env
```

`.env` içindeki `SECRET_KEY` değerini uzun, rastgele bir değerle değiştirin. Örneğin:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Tohum verisini yükleyip sunucuyu başlatın:

```bash
python -m app.tohum
uvicorn app.main:app --reload
```

API `http://127.0.0.1:8000` adresinde çalışır; etkileşimli belgeler: `http://127.0.0.1:8000/docs`.

### 2. İstemci

Ayrı bir terminalde:

```bash
cd istemci
npm install
npm run dev
```

Uygulama: `http://localhost:5173`

### 3. Testler ve denetimler

```bash
cd sunucu && pytest            # 56 test
cd istemci && npx tsc -b --noEmit && npm run build
```

## Deneme hesapları (tohum verisi)

| Rol | Kullanıcı adı | Şifre |
|---|---|---|
| Kütüphaneci | `kutuphaneci` | `kutuphane123` |
| Üye | `ayse` | `uye12345` |
| Üye | `mehmet` | `uye12345` |

Tohum verisi şunları hazırlar: 5 kategoride 12 kitap. "Suç ve Ceza"nın tek nüshası Ayşe'de,
Mehmet de bu kitap için sırada. Mehmet'in gecikmiş bir ödüncü ve Ayşe'nin iade edilmiş bir
geçmiş ödüncü var. Veritabanını sıfırlamak için `sunucu/kutuphane.db` dosyasını silip
`python -m app.tohum` komutunu yeniden çalıştırın.

## Uç noktalar

| Metot | Yol | Erişim | Açıklama |
|---|---|---|---|
| POST | `/auth/kayit` | Herkes | Üye kaydı (201); aynı ad 409 |
| POST | `/auth/token` | Herkes | Form-encoded giriş, JWT döner; 1 dakikada 10 denemeden sonra 429 |
| GET | `/auth/ben` | Giriş yapmış | Token'ın sahibi |
| GET | `/kitaplar` | Herkes | `kategori`, `q`, `sayfa`, `boyut` |
| GET | `/kitaplar/kategoriler` | Herkes | Kategori listesi |
| GET | `/kitaplar/{id}` | Herkes | Kitap + nüshalar + rafta sayısı |
| POST/PUT/DELETE | `/kitaplar`, `/kitaplar/{id}` | Kütüphaneci | Aktif ödünçlü kitap silinemez (409); geçmişi olan arşivlenir |
| POST | `/kitaplar/{id}/nushalar` | Kütüphaneci | Nüsha ekle (201); aynı barkod 409 |
| GET | `/nushalar?barkod=` | Kütüphaneci | Barkodla nüsha bul |
| PATCH | `/nushalar/{id}` | Kütüphaneci | Nüshayı kayıp/rafta işaretle |
| PUT/DELETE | `/nushalar/{id}` | Kütüphaneci | Barkod düzenle / sil; ödünçteki silinemez (409); geçmişi olan arşivlenir |
| POST | `/oduncler` | Kütüphaneci | `{nushaId, kullaniciId}`; rafta değil / limit dolu 409 |
| POST | `/oduncler/{id}/iade` | Kütüphaneci | İade (200); sıradaki rezervasyon hazır olur |
| GET | `/oduncler?gecikmis=true` | Kütüphaneci | Gecikmiş / aktif ödünçler, sayfalı |
| GET | `/oduncler/benim` | Üye | Yalnızca kendi ödünçleri |
| POST | `/oduncler/{id}/uzat` | Üye (sahibi) | 7 gün uzatma, bir kez |
| POST | `/rezervasyonlar` | Üye | `{kitapId}`; rafta nüsha varsa ya da zaten sıradaysa 409 |
| DELETE | `/rezervasyonlar/{id}` | Üye (sahibi) | İptal (204); başkasınınki 403 |
| GET | `/rezervasyonlar/benim` | Üye | Kendi rezervasyonları |
| GET | `/uyeler` | Kütüphaneci | Ödünç formu için üye listesi |
| WS | `/ws?token=` | Giriş yapmış | Canlı bildirim kanalı |

## Ek puan maddeleri ve nasıl denenir

| Madde | Nasıl denenir |
|---|---|
| **E1 WebSocket bildirimi** | Bir tarayıcıda (ya da gizli pencerede) `mehmet` ile girip Hesabım'da kalın. Başka bir pencerede `kutuphaneci` ile girip panelden Ayşe'nin "Suç ve Ceza" ödüncünü **İade al**'a basın. Mehmet'in ekranına sayfa yenilenmeden bildirim düşer ve rezervasyonu "Hazır" olur. Test: `test_iade_sirdakini_hazir_yapar_ve_bildirim_gider` |
| **E3 Güvenlik sertleştirme** | `/auth/token`'a 1 dakikada 10'dan fazla istek 429 döner. Her cevapta `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` başlıkları bulunur. `q` en fazla 100 karakterdir. Tehdit modeli raporda. Testler: `test_giris_hiz_siniri_429`, `test_guvenlik_basliklari` |
| **E4 Metin araması** | Katalogdaki arama kutusu; başlıkta ve yazarda arar, sayfalama ve kategoriyle birlikte çalışır. Test: `test_metin_aramasi_yazarda_da_arar` |
| **E5 Süre uzatma** | `ayse` ile girip Hesabım'da **7 gün uzat**'a basın. İkinci kez uzatılamaz; kitabı bekleyen biri varsa ya da ödünç gecikmişse 409 döner. Testler: `test_sure_uzatma_bir_kez` ve ilgili 409 testleri |

## Bilinen eksikler

- Bildirim bağlantıları ve giriş hız sınırı sunucu belleğinde tutulur; sunucu yeniden başlayınca sıfırlanır, birden fazla sunucu sürecinde çalışmaz.
- Token 60 dakika geçerlidir; sayfa açıkken süresi dolarsa işlemler "Kimlik doğrulanamadı" hatası verir, yeniden giriş gerekir. Yenileme token'ı (refresh token) yoktur.
- Sıralama SQLite'ın varsayılan karşılaştırmasıyla yapılır; "İ" ile başlayan Türkçe başlıklar listenin sonuna düşer.
- Şema göç aracı (Alembic) kullanılmaz; model değişirse `kutuphane.db` silinip tohum yeniden çalıştırılmalıdır.
