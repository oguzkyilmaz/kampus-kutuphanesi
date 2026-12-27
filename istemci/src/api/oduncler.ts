import type { Kullanici, Odunc, Rezervasyon } from '../tipler.ts';
import { istekGonder } from './istemci.ts';

export function benimOdunclerim(token: string, signal?: AbortSignal): Promise<Odunc[]> {
  return istekGonder<Odunc[]>('/oduncler/benim', { token, signal });
}

export function oduncleriGetir(
  sadeceGecikmis: boolean,
  token: string,
  signal?: AbortSignal,
): Promise<Odunc[]> {
  const parametreler = new URLSearchParams(
    sadeceGecikmis ? { gecikmis: 'true' } : { aktif: 'true' },
  );
  parametreler.set('boyut', '100');
  return istekGonder<Odunc[]>(`/oduncler?${parametreler.toString()}`, { token, signal });
}

export function oduncVer(nushaId: number, kullaniciId: number, token: string): Promise<Odunc> {
  return istekGonder<Odunc>('/oduncler', { method: 'POST', govde: { nushaId, kullaniciId }, token });
}

export function iadeAl(oduncId: number, token: string): Promise<Odunc> {
  return istekGonder<Odunc>(`/oduncler/${oduncId}/iade`, { method: 'POST', token });
}

export function sureUzat(oduncId: number, token: string): Promise<Odunc> {
  return istekGonder<Odunc>(`/oduncler/${oduncId}/uzat`, { method: 'POST', token });
}

export function benimRezervasyonlarim(token: string, signal?: AbortSignal): Promise<Rezervasyon[]> {
  return istekGonder<Rezervasyon[]>('/rezervasyonlar/benim', { token, signal });
}

export function rezervasyonYap(kitapId: number, token: string): Promise<Rezervasyon> {
  return istekGonder<Rezervasyon>('/rezervasyonlar', { method: 'POST', govde: { kitapId }, token });
}

export function rezervasyonIptal(rezId: number, token: string): Promise<void> {
  return istekGonder<void>(`/rezervasyonlar/${rezId}`, { method: 'DELETE', token });
}

export function uyeleriGetir(token: string, signal?: AbortSignal): Promise<Kullanici[]> {
  return istekGonder<Kullanici[]>('/uyeler', { token, signal });
}
