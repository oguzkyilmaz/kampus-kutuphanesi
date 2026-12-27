import { useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router';
import { kategorileriGetir, kitaplariGetir, SAYFA_BOYUTU } from '../api/kitaplar.ts';
import { useYukle } from '../hooks/useYukle.ts';
import { KitapKarti } from '../bilesenler/KitapKarti.tsx';
import { BosDurum, HataMesaji, Yukleniyor } from '../bilesenler/Durumlar.tsx';

// Kategori, arama ve sayfa URL'de tutulur (?kategori=Roman&sayfa=2): sayfa
// yenilenince ya da bağlantı paylaşılınca aynı görünüm geri gelir.
export function KatalogSayfasi() {
  const [parametreler, setParametreler] = useSearchParams();
  const kategori = parametreler.get('kategori') ?? '';
  const q = parametreler.get('q') ?? '';
  const sayfa = Math.max(1, Number(parametreler.get('sayfa') ?? '1') || 1);

  const [aramaMetni, setAramaMetni] = useState(q);
  const [kitaplar] = useYukle((signal) => kitaplariGetir({ kategori, q, sayfa }, signal), [kategori, q, sayfa]);
  const [kategoriler] = useYukle((signal) => kategorileriGetir(signal), []);

  // Süzgeç değişince sayfa 1'e döner; boş değerler URL'ye yazılmaz.
  function parametreGuncelle(yeni: { kategori?: string; q?: string; sayfa?: number }) {
    const sonuc = new URLSearchParams();
    const k = yeni.kategori ?? kategori;
    const aranan = yeni.q ?? q;
    const s = yeni.sayfa ?? 1;
    if (k) sonuc.set('kategori', k);
    if (aranan) sonuc.set('q', aranan);
    if (s > 1) sonuc.set('sayfa', String(s));
    setParametreler(sonuc);
  }

  function aramaYap(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    parametreGuncelle({ q: aramaMetni.trim() });
  }

  return (
    <section className="bolum">
      <h1>Katalog</h1>

      <div className="suzgecler">
        <form className="arama" role="search" onSubmit={aramaYap}>
          <label className="gorunmez" htmlFor="arama">
            Başlık ya da yazar ara
          </label>
          <input
            id="arama"
            type="search"
            placeholder="Başlık ya da yazar ara…"
            maxLength={100}
            value={aramaMetni}
            onChange={(e) => setAramaMetni(e.target.value)}
          />
          <button type="submit">Ara</button>
        </form>

        <label className="kategori-secici">
          Kategori
          <select value={kategori} onChange={(e) => parametreGuncelle({ kategori: e.target.value })}>
            <option value="">Tümü</option>
            {kategoriler.tur === 'basarili' &&
              kategoriler.veri.map((k) => (
                <option key={k} value={k}>
                  {k}
                </option>
              ))}
          </select>
        </label>
      </div>

      {kitaplar.tur === 'yukleniyor' && <Yukleniyor />}
      {kitaplar.tur === 'hata' && <HataMesaji mesaj={kitaplar.mesaj} />}
      {kitaplar.tur === 'basarili' && (
        <>
          {kitaplar.veri.length === 0 ? (
            <BosDurum metin={q || kategori ? 'Bu süzgeçlerle eşleşen kitap yok.' : 'Katalogda henüz kitap yok.'} />
          ) : (
            <div className="kitap-izgara">
              {kitaplar.veri.map((k) => (
                <KitapKarti key={k.id} kitap={k} />
              ))}
            </div>
          )}

          <nav className="sayfalama" aria-label="Sayfalar">
            <button type="button" className="ikincil" disabled={sayfa <= 1} onClick={() => parametreGuncelle({ sayfa: sayfa - 1 })}>
              ← Önceki
            </button>
            <span>Sayfa {sayfa}</span>
            {/* Dönen liste sayfa boyutundan kısaysa son sayfadayız. */}
            <button
              type="button"
              className="ikincil"
              disabled={kitaplar.veri.length < SAYFA_BOYUTU}
              onClick={() => parametreGuncelle({ sayfa: sayfa + 1 })}
            >
              Sonraki →
            </button>
          </nav>
        </>
      )}
    </section>
  );
}
