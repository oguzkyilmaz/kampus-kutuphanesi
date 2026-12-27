import { Link } from 'react-router';

export function BulunamadiSayfasi() {
  return (
    <section className="bolum">
      <h1>Sayfa bulunamadı</h1>
      <p>
        Aradığın sayfa yok. <Link to="/">Kataloğa dön</Link>.
      </p>
    </section>
  );
}
