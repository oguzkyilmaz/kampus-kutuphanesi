"""Rotalara Depends ile enjekte edilen bağımlılıklar: kimlik (401) ve rol (403) zinciri."""

import jwt
from fastapi import BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.guvenlik import token_dogrula
from app.orm_modeller import KullaniciDB
from app.servis import KutuphaneServisi
from app.veritabani import get_db

# Token yoksa OAuth2PasswordBearer kendisi 401 döner; tokenUrl /docs'taki Authorize içindir.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def mevcut_kullanici(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> KullaniciDB:
    """401: "Kim olduğunu kanıtlayamadın" (token yok, bozuk, süresi dolmuş ya da kullanıcı silinmiş)."""
    kimlik_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kimlik doğrulanamadı",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        kullanici_id = int(token_dogrula(token)["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise kimlik_hatasi from None
    kullanici = db.get(KullaniciDB, kullanici_id)
    if kullanici is None:
        raise kimlik_hatasi
    return kullanici


def kutuphaneci_gerekli(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
) -> KullaniciDB:
    """403: "Seni tanıyorum ama bu işleme yetkin yok"."""
    if kullanici.rol != "kutuphaneci":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu işlem kütüphaneciye özeldir")
    return kullanici


def uye_gerekli(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
) -> KullaniciDB:
    if kullanici.rol != "uye":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu işlem üyelere özeldir")
    return kullanici


def get_servis(arka_plan: BackgroundTasks, db: Session = Depends(get_db)) -> KutuphaneServisi:
    return KutuphaneServisi(db, arka_plan)
