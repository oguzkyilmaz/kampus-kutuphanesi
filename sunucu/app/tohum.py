"""Tohum verisi (O9). Çalıştırma: python -m app.tohum

Her rolden hesap, birkaç kategoride kitap, nüshalar, bir aktif, bir gecikmiş
ve bir iade edilmiş ödünç ile bir bekleyen rezervasyon ekler; böylece arayüzün
her ekranı ilk açılışta dolu görünür.
"""

from datetime import datetime, timedelta

from sqlalchemy import select

from app.guvenlik import sifre_ozetle
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB, RezervasyonDB
from app.veritabani import Base, SessionLocal, engine

KITAPLAR = [
    ("Suç ve Ceza", "Fyodor Dostoyevski", "9789750719387", 1866, "Roman"),
    ("Tutunamayanlar", "Oğuz Atay", "9789754700114", 1972, "Roman"),
    ("İnce Memed", "Yaşar Kemal", "9789750807145", 1955, "Roman"),
    ("Kürk Mantolu Madonna", "Sabahattin Ali", "9789753638029", 1943, "Roman"),
    ("Algoritmalara Giriş", "Thomas H. Cormen", "9780262046305", 2022, "Bilgisayar"),
    ("Temiz Kod", "Robert C. Martin", "9780132350884", 2008, "Bilgisayar"),
    ("Python ile Veri Bilimi", "Jake VanderPlas", "9781491912058", 2016, "Bilgisayar"),
    ("Web Tasarımı ve Programlama", "Jon Duckett", "9781118008188", 2011, "Bilgisayar"),
    ("İstatistiğe Giriş", "David Freedman", "9780393929720", 2007, "İstatistik"),
    ("Olasılık Kuramı", "Sheldon Ross", "9780134753119", 2018, "İstatistik"),
    ("Kozmos", "Carl Sagan", "9780345539434", 1980, "Bilim"),
    ("Zamanın Kısa Tarihi", "Stephen Hawking", "9780553380163", 1988, "Bilim"),
]


def tohumla() -> None:
    db = SessionLocal()
    try:
        if db.scalar(select(KullaniciDB).limit(1)) is not None:
            print("Veritabanında zaten veri var; tohumlama atlandı.")
            print("Sıfırdan başlamak için kutuphane.db dosyasını silip tekrar çalıştırın.")
            return

        kutuphaneci = KullaniciDB(
            kullanici_adi="kutuphaneci", sifre_ozeti=sifre_ozetle("kutuphane123"), rol="kutuphaneci"
        )
        ayse = KullaniciDB(kullanici_adi="ayse", sifre_ozeti=sifre_ozetle("uye12345"), rol="uye")
        mehmet = KullaniciDB(kullanici_adi="mehmet", sifre_ozeti=sifre_ozetle("uye12345"), rol="uye")
        db.add_all([kutuphaneci, ayse, mehmet])

        kitaplar = []
        for i, (baslik, yazar, isbn, yil, kategori) in enumerate(KITAPLAR):
            kitap = KitapDB(baslik=baslik, yazar=yazar, isbn=isbn, yayin_yili=yil, kategori=kategori)
            # İlk kitabın tek nüshası var (rezervasyon senaryosu için), diğerlerinin 2.
            nusha_adedi = 1 if i == 0 else 2
            for n in range(1, nusha_adedi + 1):
                kitap.nushalar.append(NushaDB(barkod=f"KTU-{i + 1:03d}-{n}", durum="rafta"))
            kitaplar.append(kitap)
        db.add_all(kitaplar)
        db.flush()  # id'lerin atanması için

        simdi = datetime.now()

        def iso(t: datetime) -> str:
            return t.isoformat(timespec="seconds")

        # 1) Ayşe'de "Suç ve Ceza"nın tek nüshası var (aktif) -> Mehmet rezerve edebilir.
        n1 = kitaplar[0].nushalar[0]
        n1.durum = "oduncte"
        db.add(OduncDB(nusha=n1, kullanici=ayse, alis_tarihi=iso(simdi - timedelta(days=3)),
                       son_iade_tarihi=iso(simdi + timedelta(days=11)), iade_tarihi=None, durum="aktif"))
        # 2) Mehmet'in gecikmiş bir ödüncü var -> kütüphaneci panelinde kırmızı görünür.
        n2 = kitaplar[4].nushalar[0]
        n2.durum = "oduncte"
        db.add(OduncDB(nusha=n2, kullanici=mehmet, alis_tarihi=iso(simdi - timedelta(days=20)),
                       son_iade_tarihi=iso(simdi - timedelta(days=6)), iade_tarihi=None, durum="aktif"))
        # 3) Ayşe'nin geçmişte iade ettiği bir ödünç.
        n3 = kitaplar[1].nushalar[0]
        db.add(OduncDB(nusha=n3, kullanici=ayse, alis_tarihi=iso(simdi - timedelta(days=40)),
                       son_iade_tarihi=iso(simdi - timedelta(days=26)),
                       iade_tarihi=iso(simdi - timedelta(days=30)), durum="iade_edildi"))
        # 4) Mehmet, "Suç ve Ceza" için sırada bekliyor.
        db.add(RezervasyonDB(kitap=kitaplar[0], kullanici=mehmet,
                             olusturma_zamani=iso(simdi - timedelta(days=1)), durum="bekliyor"))

        db.commit()
        print(f"{len(KITAPLAR)} kitap, 3 kullanıcı, 3 ödünç ve 1 rezervasyon eklendi.")
        print("Hesaplar: kutuphaneci / kutuphane123  |  ayse / uye12345  |  mehmet / uye12345")
    finally:
        db.close()


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    tohumla()
