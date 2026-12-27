import type { Kitap, KitapDetay, KitapGirdisi, Nusha, NushaDurumu } from '../tipler.ts';
import { istekGonder } from './istemci.ts';

export const SAYFA_BOYUTU = 8;

interface KatalogSorgusu {
  kategori: string;
  q: string;
  sayfa: number;
}

export function kitaplariGetir(
  { kategori, q, sayfa }: KatalogSorgusu,
  signal?: AbortSignal,
): Promise<Kitap[]> {
  // URLSearchParams özel karakterleri kodlar: "Bilim & Teknik" sorgu dizesini bozmaz.
  const parametreler = new URLSearchParams({ sayfa: String(sayfa), boyut: String(SAYFA_BOYUTU) });
  if (kategori) parametreler.set('kategori', kategori);
  if (q) parametreler.set('q', q);
  return istekGonder<Kitap[]>(`/kitaplar?${parametreler.toString()}`, { signal });
}

export function kategorileriGetir(signal?: AbortSignal): Promise<string[]> {
  return istekGonder<string[]>('/kitaplar/kategoriler', { signal });
}

export function kitapGetir(id: number, signal?: AbortSignal): Promise<KitapDetay> {
  return istekGonder<KitapDetay>(`/kitaplar/${id}`, { signal });
}

export function kitapEkle(girdi: KitapGirdisi, token: string): Promise<Kitap> {
  return istekGonder<Kitap>('/kitaplar', { method: 'POST', govde: girdi, token });
}

export function kitapGuncelle(id: number, girdi: KitapGirdisi, token: string): Promise<Kitap> {
  return istekGonder<Kitap>(`/kitaplar/${id}`, { method: 'PUT', govde: girdi, token });
}

export function kitapSil(id: number, token: string): Promise<void> {
  return istekGonder<void>(`/kitaplar/${id}`, { method: 'DELETE', token });
}

export function nushaEkle(kitapId: number, barkod: string, token: string): Promise<Nusha> {
  return istekGonder<Nusha>(`/kitaplar/${kitapId}/nushalar`, {
    method: 'POST',
    govde: { barkod },
    token,
  });
}

export function nushaBul(barkod: string, token: string): Promise<Nusha> {
  return istekGonder<Nusha>(`/nushalar?${new URLSearchParams({ barkod }).toString()}`, { token });
}

export function nushaDurumuDegistir(id: number, durum: NushaDurumu, token: string): Promise<Nusha> {
  return istekGonder<Nusha>(`/nushalar/${id}`, { method: 'PATCH', govde: { durum }, token });
}

export function nushaBarkodGuncelle(id: number, barkod: string, token: string): Promise<Nusha> {
  return istekGonder<Nusha>(`/nushalar/${id}`, { method: 'PUT', govde: { barkod }, token });
}

export function nushaSil(id: number, token: string): Promise<void> {
  return istekGonder<void>(`/nushalar/${id}`, { method: 'DELETE', token });
}
