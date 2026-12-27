import { useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { kitapGetir, kitapGuncelle, kitapSil, nushaDurumuDegistir, nushaEkle, nushaBarkodGuncelle, nushaSil } from '../api/kitaplar.ts';
import { rezervasyonYap } from '../api/oduncler.ts';
import { hataMetni } from '../api/istemci.ts';
import { useYukle } from '../hooks/useYukle.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { HataMesaji, Yukleniyor } from '../bilesenler/Durumlar.tsx';
import { KitapFormu } from '../bilesenler/KitapFormu.tsx';
import type { KitapDetay, NushaDurumu } from '../tipler.ts';

const DURUM_ADI: Record<NushaDurumu, string> = { rafta: 'Rafta', oduncte: 'Ödünçte', kayip: 'Kayıp' };

export function KitapDetaySayfasi() {
  const { id } = useParams();
  const kitapId = Number(id);
  const [durum, yenile] = useYukle((signal) => kitapGetir(kitapId, signal), [kitapId]);

  if (!Number.isInteger(kitapId)) return <HataMesaji mesaj="Geçersiz kitap adresi." />;

  return (
    <section className="bolum">
      <Link to="/" className="geri-link">
        ← Kataloğa dön
      </Link>
      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && <KitapIcerik kitap={durum.veri} yenile={yenile} />}
    </section>
  );
}

function KitapIcerik({ kitap, yenile }: { kitap: KitapDetay; yenile: () => void }) {
  const { kullanici, token } = useOturum();
  const [mesaj, setMesaj] = useState<{ tur: 'basari' | 'hata'; metin: string } | null>(null);
  const kutuphaneci = kullanici?.rol === 'kutuphaneci';

  async function rezerveEt() {
    if (!token) return;
    try {
      await rezervasyonYap(kitap.id, token);
      setMesaj({ tur: 'basari', metin: 'Sıraya alındınız. Kitap iade edilince bildirim alacaksınız.' });
    } catch (e) {
      setMesaj({ tur: 'hata', metin: hataMetni(e) }); // ör. 409 "Bu kitap için zaten sıradasınız"
    }
  }

  return (
    <>
      <header className="kitap-baslik">
        <span className="etiket">{kitap.kategori}</span>
        <h1>{kitap.baslik}</h1>
        <p className="yazar">
          {kitap.yazar} · {kitap.yayinYili} · ISBN {kitap.isbn}
        </p>
      </header>

      <div className="kart">
        <h2>Nüshalar</h2>
        <p>
          {kitap.nushaSayisi} nüshanın {kitap.raftaSayisi} tanesi rafta.
        </p>
        <NushaTablosu kitap={kitap} yenile={yenile} duzenlenebilir={kutuphaneci} />

        {kullanici?.rol === 'uye' && kitap.musaitSayisi === 0 && kitap.nushaSayisi > 0 && (
          <button type="button" onClick={rezerveEt}>
            Rezerve et
          </button>
        )}
        {!kullanici && kitap.musaitSayisi === 0 && kitap.nushaSayisi > 0 && (
          <p>
            Rezerve etmek için <Link to="/giris">giriş yapın</Link>.
          </p>
        )}
        {kullanici?.rol === 'uye' && kitap.musaitSayisi > 0 && (
          <p className="ipucu">Rafta nüsha var; kütüphaneye gelerek ödünç alabilirsiniz.</p>
        )}
        {kitap.raftaSayisi > 0 && kitap.musaitSayisi === 0 && (
          <p className="ipucu">Raftaki nüsha sıradaki üyeye ayrıldı.</p>
        )}
        {mesaj && (
          <p className={mesaj.tur === 'basari' ? 'form-basari' : 'form-hata'} role="status">
            {mesaj.metin}
          </p>
        )}
      </div>

      {kutuphaneci && token && <KutuphaneciAraclari kitap={kitap} token={token} yenile={yenile} />}
    </>
  );
}

function NushaTablosu({
  kitap,
  yenile,
  duzenlenebilir,
}: {
  kitap: KitapDetay;
  yenile: () => void;
  duzenlenebilir: boolean;
}) {
  const { token } = useOturum();
  const [hata, setHata] = useState<string | null>(null);

  if (kitap.nushalar.length === 0) return <p className="durum-bos">Bu kitabın henüz nüshası yok.</p>;

  function durumDegistir(nushaId: number, yeni: NushaDurumu) {
    return islem((t) => nushaDurumuDegistir(nushaId, yeni, t));
  }

  function barkodDuzenle(nushaId: number, eski: string) {
    const yeni = window.prompt('Yeni barkod', eski)?.trim();
    if (yeni && yeni !== eski) void islem((t) => nushaBarkodGuncelle(nushaId, yeni, t));
  }

  function sil(nushaId: number, barkod: string) {
    if (window.confirm(`${barkod} barkodlu nüsha silinsin mi?`)) void islem((t) => nushaSil(nushaId, t));
  }

  async function islem(calistir: (t: string) => Promise<unknown>) {
    if (!token) return;
    try {
      setHata(null);
      await calistir(token);
      yenile();
    } catch (e) {
      setHata(hataMetni(e));
    }
  }

  return (
    <>
      <table className="tablo">
        <thead>
          <tr>
            <th scope="col">Barkod</th>
            <th scope="col">Durum</th>
            {duzenlenebilir && <th scope="col">İşlem</th>}
          </tr>
        </thead>
        <tbody>
          {kitap.nushalar.map((n) => (
            <tr key={n.id}>
              <td>{n.barkod}</td>
              <td>
                <span className={`rozet rozet-${n.durum}`}>{DURUM_ADI[n.durum]}</span>
              </td>
              {duzenlenebilir && (
                <td>
                  {n.durum === 'rafta' && (
                    <button type="button" className="ikincil kucuk" onClick={() => durumDegistir(n.id, 'kayip')}>
                      Kayıp işaretle
                    </button>
                  )}
                  {n.durum === 'kayip' && (
                    <button type="button" className="ikincil kucuk" onClick={() => durumDegistir(n.id, 'rafta')}>
                      Bulundu
                    </button>
                  )}
                  <button type="button" className="ikincil kucuk" onClick={() => barkodDuzenle(n.id, n.barkod)}>
                    Düzenle
                  </button>
                  <button type="button" className="tehlike kucuk" onClick={() => sil(n.id, n.barkod)}>
                    Sil
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
      {hata && <p className="form-hata" role="alert">{hata}</p>}
    </>
  );
}

function KutuphaneciAraclari({ kitap, token, yenile }: { kitap: KitapDetay; token: string; yenile: () => void }) {
  const navigate = useNavigate();
  const [barkod, setBarkod] = useState('');
  const [hata, setHata] = useState<string | null>(null);

  async function nushaEkleGonder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    try {
      setHata(null);
      await nushaEkle(kitap.id, barkod.trim(), token);
      setBarkod('');
      yenile();
    } catch (err) {
      setHata(hataMetni(err));
    }
  }

  async function sil() {
    if (!window.confirm(`"${kitap.baslik}" ve tüm nüshaları silinsin mi?`)) return;
    try {
      await kitapSil(kitap.id, token);
      navigate('/');
    } catch (err) {
      setHata(hataMetni(err)); // ör. 409 "Aktif ödüncü olan kitap silinemez"
    }
  }

  return (
    <div className="kart">
      <h2>Kütüphaneci araçları</h2>
      <form className="form satir-form" onSubmit={nushaEkleGonder}>
        <label>
          Yeni nüsha barkodu
          <input required minLength={3} maxLength={40} value={barkod} onChange={(e) => setBarkod(e.target.value)} />
        </label>
        <button type="submit">Nüsha ekle</button>
      </form>
      {hata && <p className="form-hata" role="alert">{hata}</p>}

      <h3>Kitap bilgilerini düzenle</h3>
      <KitapFormu
        baslangic={{
          baslik: kitap.baslik,
          yazar: kitap.yazar,
          isbn: kitap.isbn,
          yayinYili: kitap.yayinYili,
          kategori: kitap.kategori,
        }}
        dugmeMetni="Kaydet"
        gonder={async (girdi) => {
          await kitapGuncelle(kitap.id, girdi, token);
          yenile();
        }}
      />
      <button type="button" className="tehlike" onClick={sil}>
        Kitabı sil
      </button>
    </div>
  );
}
