import { Link } from 'react-router';
import type { Kitap } from '../tipler.ts';

export function KitapKarti({ kitap }: { kitap: Kitap }) {
  const rafta = kitap.musaitSayisi > 0;
  return (
    <article className="kitap-karti">
      <span className="etiket">{kitap.kategori}</span>
      <h2>
        <Link to={`/kitaplar/${kitap.id}`}>{kitap.baslik}</Link>
      </h2>
      <p className="yazar">
        {kitap.yazar} · {kitap.yayinYili}
      </p>
      <p className={rafta ? 'musaitlik musait' : 'musaitlik yok'}>
        {rafta
          ? `${kitap.musaitSayisi} / ${kitap.nushaSayisi} nüsha müsait`
          : kitap.nushaSayisi === 0
            ? 'Henüz nüsha yok'
            : kitap.raftaSayisi > 0
              ? 'Raftaki nüsha sıradaki üyeye ayrıldı'
              : 'Müsait nüsha yok'}
      </p>
    </article>
  );
}
