import { Link, NavLink, Outlet, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { useBildirimler } from '../hooks/useBildirimler.ts';

// Tüm sayfaların ortak çerçevesi: üstte menü, ortada <Outlet /> (eşleşen sayfa),
// sağ altta canlı bildirimler. Menü role göre değişir.
export function Duzen() {
  const { kullanici, token, cikisYap } = useOturum();
  const navigate = useNavigate();
  const { bildirimler, kapat } = useBildirimler(token, kullanici?.rol === 'uye');

  function cikis() {
    cikisYap();
    navigate('/');
  }

  return (
    <div className="duzen">
      <header className="ust-bar">
        <Link to="/" className="logo">
          Kampüs Kütüphanesi
        </Link>
        <nav aria-label="Ana menü">
          <NavLink to="/" end>
            Katalog
          </NavLink>
          {kullanici?.rol === 'uye' && <NavLink to="/hesabim">Hesabım</NavLink>}
          {kullanici?.rol === 'kutuphaneci' && (
            <NavLink to="/kutuphaneci">Kütüphaneci paneli</NavLink>
          )}
        </nav>
        <div className="oturum">
          {kullanici ? (
            <>
              <span className="kullanici-adi">
                {kullanici.kullaniciAdi}
                <small>{kullanici.rol === 'kutuphaneci' ? 'kütüphaneci' : 'üye'}</small>
              </span>
              <button type="button" className="ikincil" onClick={cikis}>
                Çıkış
              </button>
            </>
          ) : (
            <>
              <NavLink to="/giris">Giriş</NavLink>
              <NavLink to="/kayit" className="dugme-link">
                Kayıt ol
              </NavLink>
            </>
          )}
        </div>
      </header>

      <main className="icerik">
        <Outlet />
      </main>

      <div className="bildirimler" aria-live="polite">
        {bildirimler.map((b) => (
          <div key={b.id} className="bildirim" role="status">
            <Link to={`/kitaplar/${b.kitapId}`}>{b.metin}</Link>
            <button type="button" aria-label="Bildirimi kapat" onClick={() => kapat(b.id)}>
              ×
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
