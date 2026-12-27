import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { kitapEkle, nushaBul } from '../api/kitaplar.ts';
import { iadeAl, oduncleriGetir, oduncVer, uyeleriGetir } from '../api/oduncler.ts';
import { hataMetni } from '../api/istemci.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { useYukle } from '../hooks/useYukle.ts';
import { BosDurum, HataMesaji, Yukleniyor } from '../bilesenler/Durumlar.tsx';
import { KitapFormu } from '../bilesenler/KitapFormu.tsx';
import { tarihGoster } from '../bilesenler/tarih.ts';

export function KutuphaneciPaneli() {
  const { token } = useOturum();
  const t = token ?? '';
  const navigate = useNavigate();
  const [sadeceGecikmis, setSadeceGecikmis] = useState(false);
  const [oduncler, yenile] = useYukle((s) => oduncleriGetir(sadeceGecikmis, t, s), [sadeceGecikmis, t]);
  const [islemHatasi, setIslemHatasi] = useState<string | null>(null);

  async function iade(id: number) {
    try {
      setIslemHatasi(null);
      await iadeAl(id, t);
      yenile();
    } catch (e) {
      setIslemHatasi(hataMetni(e));
    }
  }

  return (
    <section className="bolum">
      <h1>Kütüphaneci paneli</h1>

      <div className="iki-sutun">
        <div className="kart">
          <h2>Ödünç ver</h2>
          <OduncFormu token={t} tamamlandi={yenile} />
        </div>
        <div className="kart">
          <h2>Yeni kitap ekle</h2>
          <KitapFormu
            dugmeMetni="Kitabı ekle"
            gonder={async (girdi) => {
              const kitap = await kitapEkle(girdi, t);
              navigate(`/kitaplar/${kitap.id}`); // nüsha eklemek için detay sayfasına geç
            }}
          />
        </div>
      </div>

      <div className="kart">
        <div className="kart-baslik">
          <h2>{sadeceGecikmis ? 'Gecikmiş ödünçler' : 'Aktif ödünçler'}</h2>
          <label className="anahtar">
            <input type="checkbox" checked={sadeceGecikmis} onChange={(e) => setSadeceGecikmis(e.target.checked)} />
            Yalnızca gecikmişler
          </label>
        </div>
        {islemHatasi && <HataMesaji mesaj={islemHatasi} />}
        {oduncler.tur === 'yukleniyor' && <Yukleniyor />}
        {oduncler.tur === 'hata' && <HataMesaji mesaj={oduncler.mesaj} />}
        {oduncler.tur === 'basarili' &&
          (oduncler.veri.length === 0 ? (
            <BosDurum metin={sadeceGecikmis ? 'Gecikmiş ödünç yok.' : 'Şu anda ödünçte kitap yok.'} />
          ) : (
            <table className="tablo">
              <thead>
                <tr>
                  <th scope="col">Kitap</th>
                  <th scope="col">Barkod</th>
                  <th scope="col">Üye</th>
                  <th scope="col">Son iade</th>
                  <th scope="col">İşlem</th>
                </tr>
              </thead>
              <tbody>
                {oduncler.veri.map((o) => (
                  <tr key={o.id} className={o.gecikmis ? 'gecikmis' : undefined}>
                    <td>
                      <Link to={`/kitaplar/${o.kitapId}`}>{o.kitapBaslik}</Link>
                    </td>
                    <td>{o.barkod}</td>
                    <td>{o.kullaniciAdi}</td>
                    <td>
                      {tarihGoster(o.sonIadeTarihi)}
                      {o.gecikmis && <span className="rozet rozet-gecikmis">Gecikmiş</span>}
                    </td>
                    <td>
                      <button type="button" className="kucuk" onClick={() => iade(o.id)}>
                        İade al
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ))}
      </div>
    </section>
  );
}

// Barkod okutulur, üye seçilir: önce barkodla nüsha bulunur, sonra ödünç verilir.
function OduncFormu({ token, tamamlandi }: { token: string; tamamlandi: () => void }) {
  const [uyeler] = useYukle((s) => uyeleriGetir(token, s), [token]);
  const [barkod, setBarkod] = useState('');
  const [uyeId, setUyeId] = useState('');
  const [sonuc, setSonuc] = useState<{ tur: 'basari' | 'hata'; metin: string } | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  async function gonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!uyeId) {
      setSonuc({ tur: 'hata', metin: 'Bir üye seçin.' });
      return;
    }
    setGonderiliyor(true);
    setSonuc(null);
    try {
      const nusha = await nushaBul(barkod.trim(), token);
      const odunc = await oduncVer(nusha.id, Number(uyeId), token);
      setSonuc({
        tur: 'basari',
        metin: `"${odunc.kitapBaslik}" ${odunc.kullaniciAdi} adlı üyeye verildi. Son iade: ${tarihGoster(odunc.sonIadeTarihi)}.`,
      });
      setBarkod('');
      tamamlandi();
    } catch (err) {
      // 409 ise sunucunun detail metni doğrudan gösterilir: "Nüsha rafta değil", "Ödünç limiti dolu"
      setSonuc({ tur: 'hata', metin: hataMetni(err) });
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <form className="form" onSubmit={gonder}>
      <label>
        Nüsha barkodu
        <input required placeholder="ör. KTU-002-1" value={barkod} onChange={(e) => setBarkod(e.target.value)} />
      </label>
      <label>
        Üye
        <select required value={uyeId} onChange={(e) => setUyeId(e.target.value)}>
          <option value="">Üye seçin…</option>
          {uyeler.tur === 'basarili' &&
            uyeler.veri.map((u) => (
              <option key={u.id} value={u.id}>
                {u.kullaniciAdi} (#{u.id})
              </option>
            ))}
        </select>
      </label>
      {sonuc && (
        <p className={sonuc.tur === 'basari' ? 'form-basari' : 'form-hata'} role="status">
          {sonuc.metin}
        </p>
      )}
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'İşleniyor…' : 'Ödünç ver'}
      </button>
    </form>
  );
}
