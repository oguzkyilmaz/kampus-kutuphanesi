"""Üye listesi (kütüphaneci ödünç formunda üye seçmek için) ve bildirim WebSocket'i."""

import jwt
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status

from app.bagimliliklar import get_servis, kutuphaneci_gerekli
from app.bildirim import bildirimler
from app.guvenlik import token_dogrula
from app.modeller import KullaniciCikti
from app.servis import KutuphaneServisi

router = APIRouter(tags=["uyeler"])


@router.get("/uyeler", response_model=list[KullaniciCikti], dependencies=[Depends(kutuphaneci_gerekli)])
def uyeleri_listele(servis: KutuphaneServisi = Depends(get_servis)):
    return servis.uyeleri_listele()


@router.websocket("/ws")
async def bildirim_kanali(ws: WebSocket, token: str = ""):
    """Tarayıcı WebSocket'i Authorization başlığı gönderemez; token sorgu parametresiyle gelir.

    Token geçersizse bağlantı 1008 (politika ihlali) koduyla kapatılır; bu WebSocket
    dünyasındaki 401 karşılığıdır.
    """
    try:
        kullanici_id = int(token_dogrula(token)["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        await ws.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await bildirimler.baglan(kullanici_id, ws)
    try:
        while True:
            await ws.receive_text()  # istemciden mesaj beklemiyoruz; bağlantıyı açık tutar
    except WebSocketDisconnect:
        bildirimler.ayril(kullanici_id, ws)
