import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { ApiHatasi, hataMetni } from '../api/istemci.ts';
import { useOturum } from '../hooks/useOturum.ts';

export function GirisSayfasi() {
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const { girisYap } = useOturum();
  const navigate = useNavigate();
  const konum = useLocation();
  // KorumaliRota bizi buraya yönlendirdiyse, girişten sonra o sayfaya döneriz.
  const geri = (konum.state as { geri?: string } | null)?.geri;

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setHata(null);
    setGonderiliyor(true);
    try {
      const k = await girisYap(kullaniciAdi.trim(), sifre);
      navigate(geri ?? (k.rol === 'kutuphaneci' ? '/kutuphaneci' : '/hesabim'), { replace: true });
    } catch (err) {
      setHata(err instanceof ApiHatasi && err.status === 401 ? 'Kullanıcı adı ya da şifre hatalı.' : hataMetni(err));
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <section className="bolum dar">
      <h1>Giriş yap</h1>
      <form className="form kart" onSubmit={submitEt}>
        <label>
          Kullanıcı adı
          <input required autoComplete="username" value={kullaniciAdi} onChange={(e) => setKullaniciAdi(e.target.value)} />
        </label>
        <label>
          Şifre
          <input
            required
            type="password"
            autoComplete="current-password"
            value={sifre}
            onChange={(e) => setSifre(e.target.value)}
          />
        </label>
        {hata && <p className="form-hata" role="alert">{hata}</p>}
        <button type="submit" disabled={gonderiliyor}>
          {gonderiliyor ? 'Giriş yapılıyor…' : 'Giriş yap'}
        </button>
        <p>
          Hesabın yok mu? <Link to="/kayit">Kayıt ol</Link>
        </p>
      </form>
    </section>
  );
}
