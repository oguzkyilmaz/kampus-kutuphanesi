import type { Kullanici } from '../tipler.ts';
import { ApiHatasi, istekGonder, TABAN_URL } from './istemci.ts';

// POST /auth/token: OAuth2 standardı gereği gövde JSON değil form-encoded'dır,
// bu yüzden istekGonder yerine fetch doğrudan kullanılır.
export async function tokenAl(kullaniciAdi: string, sifre: string): Promise<string> {
  const response = await fetch(`${TABAN_URL}/auth/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ username: kullaniciAdi, password: sifre }),
  });
  if (!response.ok) {
    const govde = (await response.json().catch(() => null)) as { detail?: unknown } | null;
    throw new ApiHatasi(response.status, govde?.detail ?? null);
  }
  const veri = (await response.json()) as { access_token: string };
  return veri.access_token;
}

export function kayitOl(kullaniciAdi: string, sifre: string): Promise<Kullanici> {
  return istekGonder<Kullanici>('/auth/kayit', { method: 'POST', govde: { kullaniciAdi, sifre } });
}

export function benKimim(token: string, signal?: AbortSignal): Promise<Kullanici> {
  return istekGonder<Kullanici>('/auth/ben', { token, signal });
}
