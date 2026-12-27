import { BrowserRouter, Route, Routes } from 'react-router';
import { OturumProvider } from './context/OturumContext.tsx';
import { Duzen } from './bilesenler/Duzen.tsx';
import { KorumaliRota } from './bilesenler/KorumaliRota.tsx';
import { KatalogSayfasi } from './sayfalar/KatalogSayfasi.tsx';
import { KitapDetaySayfasi } from './sayfalar/KitapDetaySayfasi.tsx';
import { HesabimSayfasi } from './sayfalar/HesabimSayfasi.tsx';
import { KutuphaneciPaneli } from './sayfalar/KutuphaneciPaneli.tsx';
import { GirisSayfasi } from './sayfalar/GirisSayfasi.tsx';
import { KayitSayfasi } from './sayfalar/KayitSayfasi.tsx';
import { BulunamadiSayfasi } from './sayfalar/BulunamadiSayfasi.tsx';

// OturumProvider en dışta: menü (Duzen) dahil her rota oturuma erişebilsin.
export function App() {
  return (
    <BrowserRouter>
      <OturumProvider>
        <Routes>
          <Route element={<Duzen />}>
            <Route index element={<KatalogSayfasi />} />
            <Route path="kitaplar/:id" element={<KitapDetaySayfasi />} />
            <Route path="giris" element={<GirisSayfasi />} />
            <Route path="kayit" element={<KayitSayfasi />} />
            <Route
              path="hesabim"
              element={
                <KorumaliRota rol="uye">
                  <HesabimSayfasi />
                </KorumaliRota>
              }
            />
            <Route
              path="kutuphaneci"
              element={
                <KorumaliRota rol="kutuphaneci">
                  <KutuphaneciPaneli />
                </KorumaliRota>
              }
            />
            <Route path="*" element={<BulunamadiSayfasi />} />
          </Route>
        </Routes>
      </OturumProvider>
    </BrowserRouter>
  );
}
