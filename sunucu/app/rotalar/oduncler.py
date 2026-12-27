"""Ödünç rotaları: verme/iade kütüphaneciye, "benim" ve uzatma üyeye özel."""

from fastapi import APIRouter, Depends, Query, status

from app.bagimliliklar import get_servis, kutuphaneci_gerekli, uye_gerekli
from app.modeller import OduncCikti, OduncGirdi
from app.orm_modeller import KullaniciDB
from app.servis import KutuphaneServisi

router = APIRouter(prefix="/oduncler", tags=["oduncler"])


# /benim, /{odunc_id}/... rotalarından önce gelir (bkz. kitaplar.py'deki not).
@router.get("/benim", response_model=list[OduncCikti])
def benim_oduncum(
    kullanici: KullaniciDB = Depends(uye_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
):
    # Kimin ödünçleri döneceği URL'den değil token'dan gelir: başkasınınkini isteyemezsin.
    return servis.kullanici_oduncleri(kullanici.id)


@router.get("", response_model=list[OduncCikti], dependencies=[Depends(kutuphaneci_gerekli)])
def oduncleri_listele(
    gecikmis: bool = False,
    aktif: bool = False,
    sayfa: int = Query(default=1, ge=1),
    boyut: int = Query(default=20, ge=1, le=100),
    servis: KutuphaneServisi = Depends(get_servis),
):
    return servis.oduncleri_listele(gecikmis, aktif, sayfa, boyut)


@router.post(
    "",
    response_model=OduncCikti,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(kutuphaneci_gerekli)],
)
def odunc_ver(veri: OduncGirdi, servis: KutuphaneServisi = Depends(get_servis)):
    return servis.odunc_ver(veri)


@router.post(
    "/{odunc_id}/iade",
    response_model=OduncCikti,
    dependencies=[Depends(kutuphaneci_gerekli)],
)
def iade_al(odunc_id: int, servis: KutuphaneServisi = Depends(get_servis)):
    return servis.iade_al(odunc_id)


@router.post("/{odunc_id}/uzat", response_model=OduncCikti)
def odunc_uzat(
    odunc_id: int,
    kullanici: KullaniciDB = Depends(uye_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
):
    return servis.odunc_uzat(odunc_id, kullanici)
