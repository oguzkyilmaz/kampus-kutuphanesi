import { useContext } from 'react';
import { OturumContext } from '../context/OturumContext.tsx';

// Provider dışında çağrılırsa belirsiz bir "null" hatası yerine açık bir mesaj verir.
export function useOturum() {
  const baglam = useContext(OturumContext);
  if (!baglam) {
    throw new Error('useOturum() yalnızca OturumProvider içinde kullanılabilir.');
  }
  return baglam;
}
