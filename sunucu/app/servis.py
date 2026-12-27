"""İş kuralları katmanı: rotalar yalnızca bu sınıfı çağırır, SQL'i burası bilir.

Rotaları ince tutmak iki işe yarar: kurallar tek yerde toplanır ve aynı kural
(ör. "ödünç limiti 3") birden fazla rotadan çağrılsa bile tek kez yazılır.
"""

from datetime import datetime, timedelta

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.bildirim import bildirimler
from app.veritabani import kucult
from app.modeller import (
    KitapCikti,
    KitapDetayCikti,
    KitapGirdi,
    NushaCikti,
    NushaDurumGirdi,
    NushaGirdi,
    OduncCikti,
    OduncGirdi,
    RezervasyonCikti,
)
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB, RezervasyonDB

ODUNC_GUN = 14
UZATMA_GUN = 7
AKTIF_ODUNC_LIMITI = 3
AKTIF_REZERVASYON = ("bekliyor", "hazir")


def simdi_iso() -> str:
    # ISO 8601 metinler alfabetik sırayla karşılaştırıldığında zaman sırasını verir;
    # bu yüzden "son_iade_tarihi < simdi" doğrudan SQL'de çalışır.
    return datetime.now().isoformat(timespec="seconds")


def hata(kod: int, mesaj: str) -> HTTPException:
    return HTTPException(status_code=kod, detail=mesaj)


def kitap_cikti(kitap: KitapDB) -> KitapCikti:
    nushalar = [n for n in kitap.nushalar if not n.arsivlendi]
    rafta = sum(n.durum == "rafta" for n in nushalar)
    return KitapCikti(
        id=kitap.id,
        baslik=kitap.baslik,
        yazar=kitap.yazar,
        isbn=kitap.isbn,
        yayin_yili=kitap.yayin_yili,
        kategori=kitap.kategori,
        nusha_sayisi=len(nushalar),
        rafta_sayisi=rafta,
        musait_sayisi=max(0, rafta - sum(x.durum == "hazir" for x in kitap.rezervasyonlar)),
    )


def odunc_cikti(odunc: OduncDB) -> OduncCikti:
    return OduncCikti(
        id=odunc.id,
        nusha_id=odunc.nusha_id,
        kullanici_id=odunc.kullanici_id,
        alis_tarihi=odunc.alis_tarihi,
        son_iade_tarihi=odunc.son_iade_tarihi,
        iade_tarihi=odunc.iade_tarihi,
        durum=odunc.durum,
        uzatildi=odunc.uzatildi,
        kitap_id=odunc.nusha.kitap_id,
        kitap_baslik=odunc.nusha.kitap.baslik,
        barkod=odunc.nusha.barkod,
        kullanici_adi=odunc.kullanici.kullanici_adi,
        gecikmis=odunc.durum == "aktif" and odunc.son_iade_tarihi < simdi_iso(),
    )


def rezervasyon_cikti(rez: RezervasyonDB) -> RezervasyonCikti:
    return RezervasyonCikti(
        id=rez.id,
        kitap_id=rez.kitap_id,
        kullanici_id=rez.kullanici_id,
        olusturma_zamani=rez.olusturma_zamani,
        durum=rez.durum,
        kitap_baslik=rez.kitap.baslik,
    )


class KutuphaneServisi:
    def __init__(self, db: Session, arka_plan: BackgroundTasks):
        self.db = db
        self.arka_plan = arka_plan

    def _rafta_sayisi(self, kitap_id: int) -> int:
        return self.db.scalar(select(func.count()).select_from(NushaDB).where(
            NushaDB.kitap_id == kitap_id, NushaDB.durum == "rafta", ~NushaDB.arsivlendi)) or 0

    def _hazirlar(self, kitap_id: int) -> list[RezervasyonDB]:
        return list(self.db.scalars(select(RezervasyonDB).where(
            RezervasyonDB.kitap_id == kitap_id, RezervasyonDB.durum == "hazir"
        ).order_by(RezervasyonDB.olusturma_zamani, RezervasyonDB.id)))

    def _sirayi_guncelle(self, kitap_id: int) -> None:
        """'hazir' sayısı raftaki nüsha sayısını aşmaz; yer açılınca sıradaki 'hazir' olur."""
        rafta, hazirlar = self._rafta_sayisi(kitap_id), self._hazirlar(kitap_id)
        for rez in hazirlar[rafta:]:
            rez.durum = "bekliyor"
        if rafta <= len(hazirlar):
            return
        for rez in self.db.scalars(select(RezervasyonDB).where(
            RezervasyonDB.kitap_id == kitap_id, RezervasyonDB.durum == "bekliyor"
        ).order_by(RezervasyonDB.olusturma_zamani, RezervasyonDB.id).limit(rafta - len(hazirlar))).all():
            rez.durum = "hazir"
            self.arka_plan.add_task(bildirimler.gonder, rez.kullanici_id, {
                "tur": "rezervasyon_hazir", "rezervasyonId": rez.id,
                "kitapId": kitap_id, "kitapBaslik": rez.kitap.baslik})

    def _kaydet(self, cakisma_mesaji: str) -> None:
        """commit'i IntegrityError'a karşı korur: UNIQUE ihlali 500 değil 409 olur.

        rollback şarttır: hata sonrası Session "yarım" kalır ve sonraki sorgular da patlar.
        """
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise hata(status.HTTP_409_CONFLICT, cakisma_mesaji) from None

    # ---------------- Kitaplar ----------------

    def kitaplari_listele(
        self, kategori: str | None, q: str | None, sayfa: int, boyut: int
    ) -> list[KitapCikti]:
        stmt = (select(KitapDB).where(~KitapDB.arsivlendi)
                .options(selectinload(KitapDB.nushalar), selectinload(KitapDB.rezervasyonlar)))
        if kategori:
            stmt = stmt.where(KitapDB.kategori == kategori)
        if q:
            # E4: .contains() parametreli LIKE '%q%' üretir; kullanıcı girdisi SQL'e
            # metin olarak yapıştırılmadığı için SQL enjeksiyonu yapılamaz.
            stmt = stmt.where(or_(*(func.kucult(s).contains(kucult(q), autoescape=True)
                                  for s in (KitapDB.baslik, KitapDB.yazar))))
        stmt = stmt.order_by(KitapDB.baslik).offset((sayfa - 1) * boyut).limit(boyut)
        return [kitap_cikti(k) for k in self.db.scalars(stmt)]

    def kategorileri_listele(self) -> list[str]:
        stmt = select(KitapDB.kategori).where(~KitapDB.arsivlendi).distinct().order_by(KitapDB.kategori)
        return list(self.db.scalars(stmt))

    def _kitap_bul(self, kitap_id: int) -> KitapDB:
        kitap = self.db.get(KitapDB, kitap_id)
        if kitap is None or kitap.arsivlendi:
            raise hata(status.HTTP_404_NOT_FOUND, "Kitap bulunamadı")
        return kitap

    def kitap_getir(self, kitap_id: int) -> KitapDetayCikti:
        kitap = self._kitap_bul(kitap_id)
        ozet = kitap_cikti(kitap)
        nushalar = [NushaCikti.model_validate(n) for n in kitap.nushalar if not n.arsivlendi]
        return KitapDetayCikti(**ozet.model_dump(), nushalar=nushalar)

    def kitap_ekle(self, veri: KitapGirdi) -> KitapCikti:
        # Arşivdeki bir ISBN yeniden eklenirse eski kayıt geri açılır.
        kitap = self.db.scalar(select(KitapDB).where(KitapDB.isbn == veri.isbn, KitapDB.arsivlendi))
        if kitap is None:
            kitap = KitapDB()
            self.db.add(kitap)
        for alan, deger in veri.model_dump().items():
            setattr(kitap, alan, deger)
        kitap.arsivlendi = False
        self._kaydet("Bu ISBN ile kayıtlı bir kitap zaten var")
        self.db.refresh(kitap)
        return kitap_cikti(kitap)

    def kitap_guncelle(self, kitap_id: int, veri: KitapGirdi) -> KitapCikti:
        kitap = self._kitap_bul(kitap_id)
        for alan, deger in veri.model_dump().items():
            setattr(kitap, alan, deger)
        self._kaydet("Bu ISBN ile kayıtlı bir kitap zaten var")
        self.db.refresh(kitap)
        return kitap_cikti(kitap)

    def kitap_sil(self, kitap_id: int) -> None:
        kitap = self._kitap_bul(kitap_id)
        if any(n.durum == "oduncte" for n in kitap.nushalar):
            raise hata(status.HTTP_409_CONFLICT, "Aktif ödüncü olan kitap silinemez")
        if any(n.oduncler for n in kitap.nushalar):
            # Z4: ödünç kayıtları kalsın diye kitap silinmez, arşivlenir.
            kitap.arsivlendi = True
            for n in kitap.nushalar:
                n.arsivlendi = True
            for rez in kitap.rezervasyonlar:
                if rez.durum in AKTIF_REZERVASYON:
                    rez.durum = "iptal"
        else:
            self.db.delete(kitap)
        self.db.commit()

    # ---------------- Nüshalar ----------------

    def nusha_ekle(self, kitap_id: int, veri: NushaGirdi) -> NushaCikti:
        self._kitap_bul(kitap_id)
        nusha = self.db.scalar(select(NushaDB).where(
            NushaDB.kitap_id == kitap_id, NushaDB.barkod == veri.barkod, NushaDB.arsivlendi))
        if nusha is None:
            nusha = NushaDB(kitap_id=kitap_id, barkod=veri.barkod)
            self.db.add(nusha)
        nusha.durum, nusha.arsivlendi = "rafta", False
        self._kaydet("Bu barkod başka bir nüshada kullanılıyor")
        self._sirayi_guncelle(kitap_id)
        self.db.commit()
        self.db.refresh(nusha)
        return NushaCikti.model_validate(nusha)

    def _nusha_bul(self, nusha_id: int) -> NushaDB:
        nusha = self.db.get(NushaDB, nusha_id)
        if nusha is None or nusha.arsivlendi:
            raise hata(status.HTTP_404_NOT_FOUND, "Nüsha bulunamadı")
        return nusha

    def nusha_guncelle(self, nusha_id: int, veri: NushaGirdi) -> NushaCikti:
        nusha = self._nusha_bul(nusha_id)
        nusha.barkod = veri.barkod
        self._kaydet("Bu barkod başka bir nüshada kullanılıyor")
        return NushaCikti.model_validate(nusha)

    def nusha_sil(self, nusha_id: int) -> None:
        nusha = self._nusha_bul(nusha_id)
        if nusha.durum == "oduncte":
            raise hata(status.HTTP_409_CONFLICT, "Ödünçteki nüsha silinemez")
        kitap_id = nusha.kitap_id
        if nusha.oduncler:
            nusha.arsivlendi = True
        else:
            self.db.delete(nusha)
        self.db.flush()
        self._sirayi_guncelle(kitap_id)
        self.db.commit()

    def nusha_barkodla_bul(self, barkod: str) -> NushaCikti:
        nusha = self.db.scalar(select(NushaDB).where(NushaDB.barkod == barkod, ~NushaDB.arsivlendi))
        if nusha is None:
            raise hata(status.HTTP_404_NOT_FOUND, "Bu barkodla nüsha bulunamadı")
        return NushaCikti.model_validate(nusha)

    def nusha_durum_guncelle(self, nusha_id: int, veri: NushaDurumGirdi) -> NushaCikti:
        nusha = self._nusha_bul(nusha_id)
        # 'oduncte' durumuna yalnızca ödünç verme işlemi geçirebilir; elle değişirse
        # nüsha durumu ile ödünç kayıtları birbirini tutmaz.
        if nusha.durum == "oduncte" or veri.durum == "oduncte":
            raise hata(
                status.HTTP_409_CONFLICT,
                "Ödünç durumu yalnızca ödünç verme / iade ile değişir",
            )
        nusha.durum = veri.durum
        self._sirayi_guncelle(nusha.kitap_id)
        self.db.commit()
        return NushaCikti.model_validate(nusha)

    # ---------------- Ödünçler ----------------

    def _aktif_odunc_sayisi(self, kullanici_id: int) -> int:
        stmt = select(func.count()).select_from(OduncDB).where(
            OduncDB.kullanici_id == kullanici_id, OduncDB.durum == "aktif"
        )
        return self.db.scalar(stmt) or 0

    def odunc_ver(self, veri: OduncGirdi) -> OduncCikti:
        """Z3 + Z5: denetimler, nüsha güncellemesi ve ödünç kaydı tek transaction'dadır."""
        nusha = self._nusha_bul(veri.nusha_id)
        uye = self.db.get(KullaniciDB, veri.kullanici_id)
        if uye is None or uye.rol != "uye":
            raise hata(status.HTTP_404_NOT_FOUND, "Üye bulunamadı")
        if nusha.durum != "rafta":
            raise hata(status.HTTP_409_CONFLICT, "Nüsha rafta değil")
        if self._aktif_odunc_sayisi(uye.id) >= AKTIF_ODUNC_LIMITI:
            raise hata(status.HTTP_409_CONFLICT, "Ödünç limiti dolu (en fazla 3)")

        ayrilan = self._hazirlar(nusha.kitap_id)
        if len(ayrilan) >= self._rafta_sayisi(nusha.kitap_id) and uye.id not in {x.kullanici_id for x in ayrilan}:
            raise hata(status.HTTP_409_CONFLICT, "Bu nüsha sıradaki üye için ayrıldı")

        simdi = datetime.now()
        nusha.durum = "oduncte"
        odunc = OduncDB(
            nusha_id=nusha.id,
            kullanici_id=uye.id,
            alis_tarihi=simdi.isoformat(timespec="seconds"),
            son_iade_tarihi=(simdi + timedelta(days=ODUNC_GUN)).isoformat(timespec="seconds"),
            iade_tarihi=None,
            durum="aktif",
        )
        self.db.add(odunc)

        # Üyenin bu kitap için açık rezervasyonu varsa artık amacına ulaşmıştır.
        for rez in self.db.scalars(
            select(RezervasyonDB).where(
                RezervasyonDB.kitap_id == nusha.kitap_id,
                RezervasyonDB.kullanici_id == uye.id,
                RezervasyonDB.durum.in_(AKTIF_REZERVASYON),
            )
        ):
            rez.durum = "tamamlandi"

        self._kaydet("Bu nüsha zaten ödünçte")
        self.db.refresh(odunc)
        return odunc_cikti(odunc)

    def _odunc_bul(self, odunc_id: int) -> OduncDB:
        odunc = self.db.get(OduncDB, odunc_id)
        if odunc is None:
            raise hata(status.HTTP_404_NOT_FOUND, "Ödünç kaydı bulunamadı")
        return odunc

    def iade_al(self, odunc_id: int) -> OduncCikti:
        """Z4: kayıt silinmez, iade_edildi olur. Sıradaki rezervasyon hazır olur (E1)."""
        odunc = self._odunc_bul(odunc_id)
        if odunc.durum != "aktif":
            raise hata(status.HTTP_409_CONFLICT, "Bu ödünç zaten iade edilmiş")
        odunc.durum = "iade_edildi"
        odunc.iade_tarihi = simdi_iso()
        odunc.nusha.durum = "rafta"

        self._sirayi_guncelle(odunc.nusha.kitap_id)
        self.db.commit()
        return odunc_cikti(odunc)

    def oduncleri_listele(
        self, gecikmis: bool, sadece_aktif: bool, sayfa: int, boyut: int
    ) -> list[OduncCikti]:
        stmt = select(OduncDB)
        if gecikmis:
            stmt = stmt.where(OduncDB.durum == "aktif", OduncDB.son_iade_tarihi < simdi_iso())
        elif sadece_aktif:
            stmt = stmt.where(OduncDB.durum == "aktif")
        stmt = stmt.order_by(OduncDB.son_iade_tarihi).offset((sayfa - 1) * boyut).limit(boyut)
        return [odunc_cikti(o) for o in self.db.scalars(stmt)]

    def kullanici_oduncleri(self, kullanici_id: int) -> list[OduncCikti]:
        stmt = (
            select(OduncDB)
            .where(OduncDB.kullanici_id == kullanici_id)
            .order_by(OduncDB.durum, OduncDB.alis_tarihi.desc())
        )
        return [odunc_cikti(o) for o in self.db.scalars(stmt)]

    def odunc_uzat(self, odunc_id: int, kullanici: KullaniciDB) -> OduncCikti:
        """E5: rezervasyonu olmayan, gecikmemiş bir ödünç bir kez 7 gün uzatılabilir."""
        odunc = self._odunc_bul(odunc_id)
        if odunc.kullanici_id != kullanici.id:
            raise hata(status.HTTP_403_FORBIDDEN, "Yalnızca kendi ödüncünüzü uzatabilirsiniz")
        if odunc.durum != "aktif":
            raise hata(status.HTTP_409_CONFLICT, "İade edilmiş ödünç uzatılamaz")
        if odunc.uzatildi:
            raise hata(status.HTTP_409_CONFLICT, "Bu ödünç zaten bir kez uzatıldı")
        if odunc.son_iade_tarihi < simdi_iso():
            raise hata(status.HTTP_409_CONFLICT, "Gecikmiş ödünç uzatılamaz")
        bekleyen = self.db.scalar(
            select(func.count())
            .select_from(RezervasyonDB)
            .where(
                RezervasyonDB.kitap_id == odunc.nusha.kitap_id,
                RezervasyonDB.durum == "bekliyor",
            )
        )
        if bekleyen:
            raise hata(status.HTTP_409_CONFLICT, "Bu kitabı bekleyen bir üye var, uzatılamaz")

        yeni_son = datetime.fromisoformat(odunc.son_iade_tarihi) + timedelta(days=UZATMA_GUN)
        odunc.son_iade_tarihi = yeni_son.isoformat(timespec="seconds")
        odunc.uzatildi = True
        self.db.commit()
        return odunc_cikti(odunc)

    # ---------------- Rezervasyonlar ----------------

    def rezervasyon_ekle(self, kitap_id: int, kullanici: KullaniciDB) -> RezervasyonCikti:
        """Z6: rafta nüsha varsa ya da üyenin zaten açık rezervasyonu varsa 409."""
        kitap = self._kitap_bul(kitap_id)
        if self._rafta_sayisi(kitap_id) > len(self._hazirlar(kitap_id)):
            raise hata(
                status.HTTP_409_CONFLICT,
                "Rafta nüsha var; rezervasyon yerine kütüphaneden ödünç alabilirsiniz",
            )
        if not any(n.durum != "kayip" and not n.arsivlendi for n in kitap.nushalar):
            raise hata(status.HTTP_409_CONFLICT, "Sıraya girilebilecek nüsha yok")
        elinde = self.db.scalar(
            select(func.count())
            .select_from(OduncDB)
            .join(NushaDB)
            .where(
                NushaDB.kitap_id == kitap_id,
                OduncDB.kullanici_id == kullanici.id,
                OduncDB.durum == "aktif",
            )
        )
        if elinde:
            raise hata(status.HTTP_409_CONFLICT, "Bu kitabın bir nüshası zaten sizde")
        mevcut = self.db.scalar(
            select(RezervasyonDB).where(
                RezervasyonDB.kitap_id == kitap_id,
                RezervasyonDB.kullanici_id == kullanici.id,
                RezervasyonDB.durum.in_(AKTIF_REZERVASYON),
            )
        )
        if mevcut is not None:
            raise hata(status.HTTP_409_CONFLICT, "Bu kitap için zaten sıradasınız")

        rez = RezervasyonDB(
            kitap_id=kitap_id,
            kullanici_id=kullanici.id,
            olusturma_zamani=simdi_iso(),
            durum="bekliyor",
        )
        self.db.add(rez)
        self.db.commit()
        self.db.refresh(rez)
        return rezervasyon_cikti(rez)

    def rezervasyon_iptal(self, rez_id: int, kullanici: KullaniciDB) -> None:
        rez = self.db.get(RezervasyonDB, rez_id)
        if rez is None:
            raise hata(status.HTTP_404_NOT_FOUND, "Rezervasyon bulunamadı")
        if rez.kullanici_id != kullanici.id:
            raise hata(status.HTTP_403_FORBIDDEN, "Başkasının rezervasyonunu iptal edemezsiniz")
        if rez.durum not in AKTIF_REZERVASYON:
            raise hata(status.HTTP_409_CONFLICT, "Bu rezervasyon zaten kapanmış")
        rez.durum = "iptal"
        self._sirayi_guncelle(rez.kitap_id)
        self.db.commit()

    def kullanici_rezervasyonlari(self, kullanici_id: int) -> list[RezervasyonCikti]:
        stmt = (
            select(RezervasyonDB)
            .where(RezervasyonDB.kullanici_id == kullanici_id)
            .order_by(RezervasyonDB.olusturma_zamani.desc())
        )
        return [rezervasyon_cikti(r) for r in self.db.scalars(stmt)]

    # ---------------- Üyeler ----------------

    def uyeleri_listele(self) -> list[KullaniciDB]:
        stmt = select(KullaniciDB).where(KullaniciDB.rol == "uye").order_by(KullaniciDB.kullanici_adi)
        return list(self.db.scalars(stmt))
