import { useEffect, useState } from 'react';
import { TABAN_URL } from '../api/istemci.ts';

export const REZERVASYON_GUNCELLENDI = 'rezervasyon-guncellendi';

export interface Bildirim {
  id: number;
  metin: string;
  kitapId: number;
}

interface SunucuMesaji {
  tur: string;
  rezervasyonId: number;
  kitapId: number;
  kitapBaslik: string;
}

// E1: Üye giriş yapmışsa sunucuya bir WebSocket açar; iade sonrası rezervasyonu
// 'hazir' olunca gelen mesajı bildirim listesine ekler. Token değişince (çıkış/giriş)
// eski bağlantı kapatılıp yenisi açılır.
export function useBildirimler(token: string | null, aktif: boolean) {
  const [bildirimler, setBildirimler] = useState<Bildirim[]>([]);

  useEffect(() => {
    if (!token || !aktif) return;
    // Tarayıcı WebSocket'e başlık ekleyemez; token sorgu parametresiyle gider.
    const wsUrl = `${TABAN_URL.replace(/^http/, 'ws')}/ws?token=${encodeURIComponent(token)}`;
    const ws = new WebSocket(wsUrl);
    ws.onmessage = (olay) => {
      const mesaj = JSON.parse(olay.data as string) as SunucuMesaji;
      if (mesaj.tur === 'rezervasyon_hazir') {
        // Açık olan sayfa (ör. Hesabım) listesini yenileyebilsin diye duyurulur.
        window.dispatchEvent(new Event(REZERVASYON_GUNCELLENDI));
        setBildirimler((liste) => [
          ...liste,
          {
            id: mesaj.rezervasyonId,
            metin: `"${mesaj.kitapBaslik}" için rezervasyonunuz hazır. Kütüphaneden alabilirsiniz.`,
            kitapId: mesaj.kitapId,
          },
        ]);
      }
    };
    return () => {
      ws.close();
      setBildirimler([]); // çıkışta önceki kullanıcının bildirimi ekranda kalmasın
    };
  }, [token, aktif]);

  function kapat(id: number) {
    setBildirimler((liste) => liste.filter((b) => b.id !== id));
  }

  return { bildirimler, kapat };
}
