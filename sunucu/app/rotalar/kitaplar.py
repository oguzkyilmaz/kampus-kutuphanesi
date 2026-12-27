"""Katalog rotaları: okuma herkese açık, yazma kütüphaneciye özel."""

from fastapi import APIRouter, Depends, Query, Response, status

from app.bagimliliklar import get_servis, kutuphaneci_gerekli
from app.modeller import (
    KitapCikti,
    KitapDetayCikti,
    KitapGirdi,
    NushaCikti,
    NushaDurumGirdi,
    NushaGirdi,
)
from app.servis import KutuphaneServisi

router = APIRouter(tags=["kitaplar"])


@router.get("/kitaplar", response_model=list[KitapCikti])
def kitaplari_listele(
    kategori: str | None = Query(default=None, max_length=50),
    q: str | None = Query(default=None, max_length=100),  # E3: arama uzunluk sınırı
    sayfa: int = Query(default=1, ge=1),
    boyut: int = Query(default=10, ge=1, le=50),
    servis: KutuphaneServisi = Depends(get_servis),
):
    return servis.kitaplari_listele(kategori, q, sayfa, boyut)


# Sabit yollu rota, /kitaplar/{kitap_id}'den ÖNCE tanımlanmalı: FastAPI rotaları
# sırayla eşler; sonra tanımlansaydı "kategoriler" int'e çevrilemez ve 422 dönerdi.
@router.get("/kitaplar/kategoriler", response_model=list[str])
def kategorileri_listele(servis: KutuphaneServisi = Depends(get_servis)):
    return servis.kategorileri_listele()


@router.get("/kitaplar/{kitap_id}", response_model=KitapDetayCikti)
def kitap_getir(kitap_id: int, servis: KutuphaneServisi = Depends(get_servis)):
    return servis.kitap_getir(kitap_id)


@router.post(
    "/kitaplar",
    response_model=KitapCikti,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(kutuphaneci_gerekli)],
)
def kitap_ekle(veri: KitapGirdi, servis: KutuphaneServisi = Depends(get_servis)):
    return servis.kitap_ekle(veri)


@router.put(
    "/kitaplar/{kitap_id}",
    response_model=KitapCikti,
    dependencies=[Depends(kutuphaneci_gerekli)],
)
def kitap_guncelle(kitap_id: int, veri: KitapGirdi, servis: KutuphaneServisi = Depends(get_servis)):
    return servis.kitap_guncelle(kitap_id, veri)


@router.delete(
    "/kitaplar/{kitap_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(kutuphaneci_gerekli)],
)
def kitap_sil(kitap_id: int, servis: KutuphaneServisi = Depends(get_servis)):
    servis.kitap_sil(kitap_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/kitaplar/{kitap_id}/nushalar",
    response_model=NushaCikti,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(kutuphaneci_gerekli)],
)
def nusha_ekle(kitap_id: int, veri: NushaGirdi, servis: KutuphaneServisi = Depends(get_servis)):
    return servis.nusha_ekle(kitap_id, veri)


@router.get(
    "/nushalar",
    response_model=NushaCikti,
    dependencies=[Depends(kutuphaneci_gerekli)],
)
def nusha_barkodla_bul(
    barkod: str = Query(min_length=1, max_length=40),
    servis: KutuphaneServisi = Depends(get_servis),
):
    """Ödünç formunda barkod okutulunca nüshanın kimliğini bulmak için."""
    return servis.nusha_barkodla_bul(barkod)


@router.patch(
    "/nushalar/{nusha_id}",
    response_model=NushaCikti,
    dependencies=[Depends(kutuphaneci_gerekli)],
)
def nusha_durum_guncelle(
    nusha_id: int, veri: NushaDurumGirdi, servis: KutuphaneServisi = Depends(get_servis)
):
    return servis.nusha_durum_guncelle(nusha_id, veri)


@router.put("/nushalar/{nusha_id}", response_model=NushaCikti, dependencies=[Depends(kutuphaneci_gerekli)])
def nusha_guncelle(nusha_id: int, veri: NushaGirdi, servis: KutuphaneServisi = Depends(get_servis)):
    return servis.nusha_guncelle(nusha_id, veri)


@router.delete("/nushalar/{nusha_id}", status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(kutuphaneci_gerekli)])
def nusha_sil(nusha_id: int, servis: KutuphaneServisi = Depends(get_servis)):
    servis.nusha_sil(nusha_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
