import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { hataMetni } from '../api/istemci.ts';
import { useOturum } from '../hooks/useOturum.ts';

export function KayitSayfasi() {
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [sifreTekrar, setSifreTekrar] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const { kayitOl } = useOturum();
  const navigate = useNavigate();

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (sifre !== sifreTekrar) {
      setHata('Şifreler eşleşmiyor.');
      return;
    }
    setHata(null);
    setGonderiliyor(true);
    try {
      await kayitOl(kullaniciAdi.trim(), sifre);
      navigate('/hesabim', { replace: true });
    } catch (err) {
      setHata(hataMetni(err)); // ör. 409 "Bu kullanıcı adı zaten alınmış"
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <section className="bolum dar">
      <h1>Kayıt ol</h1>
      <form className="form kart" onSubmit={submitEt}>
        <label>
          Kullanıcı adı
          <input
            required
            minLength={3}
            maxLength={30}
            pattern="[a-zA-Z0-9_.]+"
            title="Harf, rakam, alt çizgi ve nokta"
            autoComplete="username"
            value={kullaniciAdi}
            onChange={(e) => setKullaniciAdi(e.target.value)}
          />
        </label>
        <label>
          Şifre (en az 8 karakter)
          <input
            required
            type="password"
            minLength={8}
            maxLength={72}
            autoComplete="new-password"
            value={sifre}
            onChange={(e) => setSifre(e.target.value)}
          />
        </label>
        <label>
          Şifre (tekrar)
          <input
            required
            type="password"
            autoComplete="new-password"
            value={sifreTekrar}
            onChange={(e) => setSifreTekrar(e.target.value)}
          />
        </label>
        {hata && <p className="form-hata" role="alert">{hata}</p>}
        <button type="submit" disabled={gonderiliyor}>
          {gonderiliyor ? 'Kaydediliyor…' : 'Kayıt ol'}
        </button>
        <p>
          Zaten üye misin? <Link to="/giris">Giriş yap</Link>
        </p>
      </form>
    </section>
  );
}
