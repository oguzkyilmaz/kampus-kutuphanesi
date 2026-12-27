import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router';
import type { Rol } from '../tipler.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { Yukleniyor } from './Durumlar.tsx';

interface Props {
  children: ReactNode;
  rol?: Rol;
}

// Giriş yoksa /giris'e yönlendirir (401'in arayüzdeki karşılığı); rol uymuyorsa
// "yetkiniz yok" gösterir (403'ün karşılığı). Bu yalnızca kullanıcı deneyimidir:
// asıl yetki denetimi sunucudadır, bu bileşen atlansa bile API 401/403 döner.
export function KorumaliRota({ children, rol }: Props) {
  const { kullanici, yukleniyor } = useOturum();
  const konum = useLocation();

  if (yukleniyor) return <Yukleniyor metin="Oturum denetleniyor…" />;

  if (!kullanici) {
    // Girişten sonra kullanıcıyı geldiği sayfaya geri götürmek için konumu taşırız.
    return <Navigate to="/giris" replace state={{ geri: konum.pathname }} />;
  }

  if (rol && kullanici.rol !== rol) {
    return (
      <section className="bolum">
        <h1>Yetkiniz yok</h1>
        <p>Bu sayfa yalnızca {rol === 'kutuphaneci' ? 'kütüphaneciler' : 'üyeler'} içindir.</p>
      </section>
    );
  }

  return <>{children}</>;
}
