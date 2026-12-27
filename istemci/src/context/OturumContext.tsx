import { createContext, useEffect, useState, type ReactNode } from 'react';
import type { Kullanici } from '../tipler.ts';
import { benKimim, kayitOl as kayitOlApi, tokenAl } from '../api/auth.ts';

// Oturum tüm uygulamada gerekir (nav çubuğu, korumalı rotalar, her yetkili istek);
// prop olarak sayfa sayfa taşımak yerine Context ile her bileşene açılır.
export interface OturumBaglami {
  kullanici: Kullanici | null;
  token: string | null;
  yukleniyor: boolean;
  girisYap: (kullaniciAdi: string, sifre: string) => Promise<Kullanici>;
  kayitOl: (kullaniciAdi: string, sifre: string) => Promise<void>;
  cikisYap: () => void;
}

export const OturumContext = createContext<OturumBaglami | null>(null);

const TOKEN_ANAHTARI = 'kutuphane-token';

export function OturumProvider({ children }: { children: ReactNode }) {
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(true);

  // Sayfa yenilenince oturum korunur: kayıtlı token sunucuya sorulur. Süresi
  // dolmuş ya da geçersizse (401) token silinir ve kullanıcı çıkış yapmış sayılır.
  useEffect(() => {
    const kayitli = localStorage.getItem(TOKEN_ANAHTARI);
    if (!kayitli) {
      setYukleniyor(false);
      return;
    }
    const controller = new AbortController();
    benKimim(kayitli, controller.signal)
      .then((k) => {
        setToken(kayitli);
        setKullanici(k);
      })
      .catch((e: unknown) => {
        if (e instanceof DOMException && e.name === 'AbortError') return;
        localStorage.removeItem(TOKEN_ANAHTARI);
      })
      .finally(() => {
        if (!controller.signal.aborted) setYukleniyor(false);
      });
    return () => controller.abort();
  }, []);

  async function girisYap(kullaniciAdi: string, sifre: string): Promise<Kullanici> {
    const yeniToken = await tokenAl(kullaniciAdi, sifre);
    const k = await benKimim(yeniToken);
    localStorage.setItem(TOKEN_ANAHTARI, yeniToken);
    setToken(yeniToken);
    setKullanici(k);
    return k;
  }

  async function kayitOl(kullaniciAdi: string, sifre: string) {
    await kayitOlApi(kullaniciAdi, sifre);
    await girisYap(kullaniciAdi, sifre); // kayıttan sonra ayrıca giriş yaptırmayalım
  }

  function cikisYap() {
    localStorage.removeItem(TOKEN_ANAHTARI);
    setToken(null);
    setKullanici(null);
  }

  return (
    <OturumContext.Provider value={{ kullanici, token, yukleniyor, girisYap, kayitOl, cikisYap }}>
      {children}
    </OturumContext.Provider>
  );
}
