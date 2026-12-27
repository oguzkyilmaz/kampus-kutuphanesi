import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { benimOdunclerim, benimRezervasyonlarim, rezervasyonIptal, sureUzat } from '../api/oduncler.ts';
import { hataMetni } from '../api/istemci.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { useYukle } from '../hooks/useYukle.ts';
import { REZERVASYON_GUNCELLENDI } from '../hooks/useBildirimler.ts';
import { BosDurum, HataMesaji, Yukleniyor } from '../bilesenler/Durumlar.tsx';
import { tarihGoster } from '../bilesenler/tarih.ts';
import type { RezervasyonDurumu } from '../tipler.ts';

const REZ_DURUM_ADI: Record<RezervasyonDurumu, string> = {
  bekliyor: 'Sırada',
  hazir: 'Hazır, alabilirsiniz',
  iptal: 'İptal edildi',
  tamamlandi: 'Teslim alındı',
};

export function HesabimSayfasi() {
  // KorumaliRota bu sayfayı yalnızca giriş yapmış üyeye açar; token burada doludur.
  const { kullanici, token } = useOturum();
  const t = token ?? '';
  // Ödünçler ve rezervasyonlar iki ayrı istekle, birbirini beklemeden çekilir.
  const [oduncler, odunculeriYenile] = useYukle((s) => benimOdunclerim(t, s), [t]);
  const [rezervasyonlar, rezervasyonlariYenile] = useYukle((s) => benimRezervasyonlarim(t, s), [t]);
  const [hata, setHata] = useState<string | null>(null);

  // Canlı bildirim gelince (rezervasyon 'hazir' oldu) liste sayfa yenilenmeden güncellenir.
  useEffect(() => {
    window.addEventListener(REZERVASYON_GUNCELLENDI, rezervasyonlariYenile);
    return () => window.removeEventListener(REZERVASYON_GUNCELLENDI, rezervasyonlariYenile);
  }, [rezervasyonlariYenile]);

  async function uzat(id: number) {
    try {
      setHata(null);
      await sureUzat(id, t);
      odunculeriYenile();
    } catch (e) {
      setHata(hataMetni(e));
    }
  }

  async function iptalEt(id: number) {
    try {
      setHata(null);
      await rezervasyonIptal(id, t);
      rezervasyonlariYenile();
    } catch (e) {
      setHata(hataMetni(e));
    }
  }

  return (
    <section className="bolum">
      <h1>Hesabım</h1>
      <p>Hoş geldin, {kullanici?.kullaniciAdi}. En fazla 3 kitabı aynı anda ödünç alabilirsin.</p>
      {hata && <HataMesaji mesaj={hata} />}

      <div className="kart">
        <h2>Ödünçlerim</h2>
        {oduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {oduncler.tur === 'hata' && <HataMesaji mesaj={oduncler.mesaj} />}
        {oduncler.tur === 'basarili' &&
          (oduncler.veri.length === 0 ? (
            <BosDurum metin="Henüz ödünç aldığın bir kitap yok." />
          ) : (
            <table className="tablo">
              <thead>
                <tr>
                  <th scope="col">Kitap</th>
                  <th scope="col">Alış</th>
                  <th scope="col">Son iade</th>
                  <th scope="col">Durum</th>
                  <th scope="col">İşlem</th>
                </tr>
              </thead>
              <tbody>
                {oduncler.veri.map((o) => (
                  <tr key={o.id} className={o.gecikmis ? 'gecikmis' : undefined}>
                    <td>
                      <Link to={`/kitaplar/${o.kitapId}`}>{o.kitapBaslik}</Link>
                    </td>
                    <td>{tarihGoster(o.alisTarihi)}</td>
                    <td>{tarihGoster(o.sonIadeTarihi)}</td>
                    <td>
                      {o.durum === 'iade_edildi' ? (
                        <span className="rozet rozet-rafta">İade edildi</span>
                      ) : o.gecikmis ? (
                        <span className="rozet rozet-gecikmis">Gecikmiş!</span>
                      ) : (
                        <span className="rozet rozet-oduncte">Sende</span>
                      )}
                    </td>
                    <td>
                      {o.durum === 'aktif' && !o.uzatildi && !o.gecikmis && (
                        <button type="button" className="ikincil kucuk" onClick={() => uzat(o.id)}>
                          7 gün uzat
                        </button>
                      )}
                      {o.uzatildi && o.durum === 'aktif' && <small>Uzatıldı</small>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ))}
      </div>

      <div className="kart">
        <h2>Rezervasyonlarım</h2>
        {rezervasyonlar.tur === 'yukleniyor' && <Yukleniyor />}
        {rezervasyonlar.tur === 'hata' && <HataMesaji mesaj={rezervasyonlar.mesaj} />}
        {rezervasyonlar.tur === 'basarili' &&
          (rezervasyonlar.veri.length === 0 ? (
            <BosDurum metin="Rezervasyonun yok. Tüm nüshaları ödünçte olan bir kitabı katalogdan rezerve edebilirsin." />
          ) : (
            <ul className="liste">
              {rezervasyonlar.veri.map((r) => (
                <li key={r.id}>
                  <Link to={`/kitaplar/${r.kitapId}`}>{r.kitapBaslik}</Link>
                  <span className={`rozet rozet-rez-${r.durum}`}>{REZ_DURUM_ADI[r.durum]}</span>
                  <small>{tarihGoster(r.olusturmaZamani)}</small>
                  {(r.durum === 'bekliyor' || r.durum === 'hazir') && (
                    <button type="button" className="ikincil kucuk" onClick={() => iptalEt(r.id)}>
                      İptal et
                    </button>
                  )}
                </li>
              ))}
            </ul>
          ))}
      </div>
    </section>
  );
}
