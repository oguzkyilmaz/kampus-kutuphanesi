"""Şifre özetleme (bcrypt), JWT üretme/doğrulama ve giriş hız sınırı."""

import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.ayarlar import get_ayarlar
from app.orm_modeller import KullaniciDB


def sifre_ozetle(sifre: str) -> str:
    # gensalt() her şifreye ayrı tuz üretir; tuz özetin içine gömülü saklanır.
    return bcrypt.hashpw(sifre.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def sifre_dogrula(sifre: str, ozet: str) -> bool:
    if len(sifre.encode("utf-8")) > 72:
        return False
    return bcrypt.checkpw(sifre.encode("utf-8"), ozet.encode("utf-8"))


def token_uret(kullanici: KullaniciDB) -> str:
    ayarlar = get_ayarlar()
    payload = {
        "sub": str(kullanici.id),
        "rol": kullanici.rol,
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=ayarlar.access_token_expire_minutes),
    }
    return jwt.encode(payload, ayarlar.secret_key, algorithm=ayarlar.algorithm)


def token_dogrula(token: str) -> dict:
    """İmza ya da süre geçersizse jwt.InvalidTokenError fırlatır (çağıran 401'e çevirir)."""
    ayarlar = get_ayarlar()
    return jwt.decode(token, ayarlar.secret_key, algorithms=[ayarlar.algorithm])


class HizSinirlayici:
    """E3: Bir IP'den belirli sürede en fazla N giriş denemesine izin verir.

    Kayan pencere: her IP için son denemelerin zamanları bir kuyrukta tutulur,
    pencereden eskiler atılır. Bellekte tutulduğu için sunucu yeniden başlayınca
    sıfırlanır; tek sunuculu bir ders projesi için yeterlidir.
    """

    def __init__(self, en_fazla: int, pencere_saniye: float):
        self.en_fazla = en_fazla
        self.pencere_saniye = pencere_saniye
        self._denemeler: dict[str, deque[float]] = defaultdict(deque)

    def izin_var_mi(self, anahtar: str) -> bool:
        simdi = time.monotonic()
        kuyruk = self._denemeler[anahtar]
        while kuyruk and simdi - kuyruk[0] > self.pencere_saniye:
            kuyruk.popleft()
        if len(kuyruk) >= self.en_fazla:
            return False
        kuyruk.append(simdi)
        return True

    def sifirla(self) -> None:
        self._denemeler.clear()


giris_sinirlayici = HizSinirlayici(en_fazla=10, pencere_saniye=60)
