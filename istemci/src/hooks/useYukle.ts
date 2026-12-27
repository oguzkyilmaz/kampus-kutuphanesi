import { useCallback, useEffect, useState } from 'react';
import { hataMetni } from '../api/istemci.ts';

// Discriminated union: durum.tur === 'basarili' denetiminden sonra durum.veri'ye
// erişmek güvenlidir; TypeScript diğer dallarda veri olmadığını bilir.
export type YuklemeDurumu<T> =
  | { tur: 'yukleniyor' }
  | { tur: 'hata'; mesaj: string }
  | { tur: 'basarili'; veri: T };

// cagri: AbortSignal alıp Promise döndüren fonksiyon. bagimliliklar değişince
// (ör. sayfa numarası) yeniden çalışır ve önceki istek iptal edilir; böylece geç
// gelen eski cevap yeni veriyi ezemez. yenile(): bir işlemden sonra (ör. iade)
// aynı veriyi tekrar çekmek için.
export function useYukle<T>(
  cagri: (signal: AbortSignal) => Promise<T>,
  bagimliliklar: unknown[],
): [YuklemeDurumu<T>, () => void] {
  const [durum, setDurum] = useState<YuklemeDurumu<T>>({ tur: 'yukleniyor' });
  const [sayac, setSayac] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setDurum((onceki) => (onceki.tur === 'basarili' && sayac > 0 ? onceki : { tur: 'yukleniyor' }));

    cagri(controller.signal)
      .then((veri) => setDurum({ tur: 'basarili', veri }))
      .catch((hata: unknown) => {
        if (hata instanceof DOMException && hata.name === 'AbortError') return;
        setDurum({ tur: 'hata', mesaj: hataMetni(hata) });
      });

    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...bagimliliklar, sayac]);

  const yenile = useCallback(() => setSayac((s) => s + 1), []);
  return [durum, yenile];
}
