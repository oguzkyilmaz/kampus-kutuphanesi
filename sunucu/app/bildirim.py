"""E1: WebSocket ile canlı bildirim.

Her açık sekme bir WebSocket bağlantısıdır; bir kullanıcının birden fazla sekmesi
olabileceği için kullanıcı kimliği -> bağlantı kümesi tutulur. Bellekte tutulur,
yani tek sunucu süreci için çalışır (ders projesi kapsamı için yeterli).
"""

from collections import defaultdict

from fastapi import WebSocket


class BildirimYoneticisi:
    def __init__(self) -> None:
        self._baglantilar: dict[int, set[WebSocket]] = defaultdict(set)

    async def baglan(self, kullanici_id: int, ws: WebSocket) -> None:
        await ws.accept()
        self._baglantilar[kullanici_id].add(ws)

    def ayril(self, kullanici_id: int, ws: WebSocket) -> None:
        self._baglantilar[kullanici_id].discard(ws)

    async def gonder(self, kullanici_id: int, mesaj: dict) -> None:
        for ws in list(self._baglantilar.get(kullanici_id, ())):
            try:
                await ws.send_json(mesaj)
            except Exception:
                # Sekme kapanmış ama ayrılma henüz işlenmemiş olabilir; bağlantıyı bırak.
                self.ayril(kullanici_id, ws)


bildirimler = BildirimYoneticisi()
