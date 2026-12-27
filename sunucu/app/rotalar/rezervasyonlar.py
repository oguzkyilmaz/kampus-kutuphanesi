"""Rezervasyon rotaları: hepsi üyeye özel, iptalde sahiplik denetimi (O3)."""

from fastapi import APIRouter, Depends, Response, status

from app.bagimliliklar import get_servis, uye_gerekli
from app.modeller import RezervasyonCikti, RezervasyonGirdi
from app.orm_modeller import KullaniciDB
from app.servis import KutuphaneServisi

router = APIRouter(prefix="/rezervasyonlar", tags=["rezervasyonlar"])


@router.get("/benim", response_model=list[RezervasyonCikti])
def benim_rezervasyonlarim(
    kullanici: KullaniciDB = Depends(uye_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
):
    return servis.kullanici_rezervasyonlari(kullanici.id)


@router.post("", response_model=RezervasyonCikti, status_code=status.HTTP_201_CREATED)
def rezervasyon_ekle(
    veri: RezervasyonGirdi,
    kullanici: KullaniciDB = Depends(uye_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
):
    return servis.rezervasyon_ekle(veri.kitap_id, kullanici)


@router.delete("/{rez_id}", status_code=status.HTTP_204_NO_CONTENT)
def rezervasyon_iptal(
    rez_id: int,
    kullanici: KullaniciDB = Depends(uye_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
):
    servis.rezervasyon_iptal(rez_id, kullanici)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
