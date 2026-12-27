import { useState, type FormEvent } from 'react';
import type { KitapGirdisi } from '../tipler.ts';
import { hataMetni } from '../api/istemci.ts';

interface Props {
  baslangic?: KitapGirdisi;
  dugmeMetni: string;
  gonder: (girdi: KitapGirdisi) => Promise<void>;
}

const BOS: KitapGirdisi = { baslik: '', yazar: '', isbn: '', yayinYili: 2024, kategori: '' };

// Kontrollü form: her alanın değeri React state'inde durur; ekleme ve düzenleme
// aynı bileşeni kullanır, yalnızca başlangıç değeri ve gönder fonksiyonu değişir.
export function KitapFormu({ baslangic = BOS, dugmeMetni, gonder }: Props) {
  const [girdi, setGirdi] = useState<KitapGirdisi>(baslangic);
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  function alan<K extends keyof KitapGirdisi>(ad: K, deger: KitapGirdisi[K]) {
    setGirdi((onceki) => ({ ...onceki, [ad]: deger }));
  }

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    // İstemci tarafı ön denetim yalnızca hızlı geri bildirim içindir; sunucu
    // aynı kuralları Pydantic ile yeniden denetler (422).
    if (!/^[0-9-]{10,17}X?$/.test(girdi.isbn)) {
      setHata('ISBN 10-17 karakter olmalı ve yalnızca rakam/tire içermeli.');
      return;
    }
    setHata(null);
    setGonderiliyor(true);
    try {
      await gonder(girdi);
      if (baslangic === BOS) setGirdi(BOS);
    } catch (err) {
      setHata(hataMetni(err));
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <form className="form izgara-form" onSubmit={submitEt}>
      <label>
        Başlık
        <input required maxLength={200} value={girdi.baslik} onChange={(e) => alan('baslik', e.target.value)} />
      </label>
      <label>
        Yazar
        <input required maxLength={120} value={girdi.yazar} onChange={(e) => alan('yazar', e.target.value)} />
      </label>
      <label>
        ISBN
        <input required value={girdi.isbn} onChange={(e) => alan('isbn', e.target.value)} />
      </label>
      <label>
        Yayın yılı
        <input
          type="number"
          required
          min={1450}
          max={2100}
          value={girdi.yayinYili}
          onChange={(e) => alan('yayinYili', Number(e.target.value))}
        />
      </label>
      <label>
        Kategori
        <input required maxLength={50} value={girdi.kategori} onChange={(e) => alan('kategori', e.target.value)} />
      </label>
      {hata && <p className="form-hata" role="alert">{hata}</p>}
      <button type="submit" disabled={gonderiliyor}>
        {gonderiliyor ? 'Kaydediliyor…' : dugmeMetni}
      </button>
    </form>
  );
}
