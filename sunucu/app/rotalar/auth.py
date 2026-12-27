"""Kayıt ve giriş rotaları (O1)."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.bagimliliklar import mevcut_kullanici
from app.guvenlik import giris_sinirlayici, sifre_dogrula, sifre_ozetle, token_uret
from app.modeller import KayitGirdi, KullaniciCikti, Token
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/kayit", response_model=KullaniciCikti, status_code=status.HTTP_201_CREATED)
def kayit(veri: KayitGirdi, db: Session = Depends(get_db)) -> KullaniciCikti:
    # Rol istemciden alınmaz: herkes 'uye' olarak kaydolur. Aksi hâlde biri
    # {"rol": "kutuphaneci"} göndererek kendini yetkili yapabilirdi.
    kullanici = KullaniciDB(
        kullanici_adi=veri.kullanici_adi,
        sifre_ozeti=sifre_ozetle(veri.sifre),
        rol="uye",
    )
    db.add(kullanici)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu kullanıcı adı zaten alınmış") from None
    db.refresh(kullanici)
    return KullaniciCikti.model_validate(kullanici)


@router.post("/token", response_model=Token)
def token(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> Token:
    """OAuth2 password akışı: gövde JSON değil form-encoded'dır (username/password)."""
    ip = request.client.host if request.client else "bilinmiyor"
    if not giris_sinirlayici.izin_var_mi(ip):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Çok fazla giriş denemesi. Bir dakika sonra tekrar deneyin.",
        )
    kullanici = db.scalar(select(KullaniciDB).where(KullaniciDB.kullanici_adi == form.username))
    # Kullanıcı yok ile şifre yanlış aynı mesajı verir: hangi adların kayıtlı
    # olduğu dışarıdan öğrenilemez.
    if kullanici is None or not sifre_dogrula(form.password, kullanici.sifre_ozeti):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Kullanıcı adı ya da şifre hatalı",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=token_uret(kullanici))


@router.get("/ben", response_model=KullaniciCikti)
def ben(kullanici: KullaniciDB = Depends(mevcut_kullanici)) -> KullaniciCikti:
    """Token'ın kime ait olduğunu döner; ön yüz girişten sonra bununla kullanıcıyı öğrenir."""
    return KullaniciCikti.model_validate(kullanici)
