// Tiplenmiş fetch sarmalayıcısı: her api/*.ts dosyası bunun üzerine kurulur.

// Sunucu adresi .env ile değiştirilebilir (VITE_API_URL); verilmezse yerel geliştirme adresi.
export const TABAN_URL: string = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

// response.ok false ise fırlatılır; çağıran kod e.status === 409 gibi ayrım yapabilir.
export class ApiHatasi extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(`API hatası: ${status}`);
    this.name = 'ApiHatasi';
    this.status = status;
    this.detail = detail;
  }
}

interface IstekSecenekleri {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  govde?: unknown;
  token?: string | null;
  signal?: AbortSignal;
}

export async function istekGonder<T>(
  yol: string,
  { method = 'GET', govde, token, signal }: IstekSecenekleri = {},
): Promise<T> {
  const basliklar: Record<string, string> = {};
  if (govde !== undefined) basliklar['Content-Type'] = 'application/json';
  if (token) basliklar['Authorization'] = `Bearer ${token}`;

  const response = await fetch(`${TABAN_URL}${yol}`, {
    method,
    headers: basliklar,
    body: govde !== undefined ? JSON.stringify(govde) : undefined,
    signal,
  });

  if (!response.ok) {
    // Ağ hatası değil: sunucu cevap üretmiş (401/403/404/409/422). Gövde = hata detayı.
    const govdeJson = (await response.json().catch(() => null)) as { detail?: unknown } | null;
    throw new ApiHatasi(response.status, govdeJson?.detail ?? null);
  }
  if (response.status === 204) {
    return undefined as T; // 204'te gövde yoktur; json() çağırmak hata verir
  }
  return (await response.json()) as T;
}

// Her türlü hatayı kullanıcıya gösterilebilir bir Türkçe metne çevirir.
export function hataMetni(hata: unknown): string {
  if (hata instanceof ApiHatasi) {
    // 409/403/404'te sunucu anlamlı bir metin döner ("Nüsha rafta değil" gibi).
    if (typeof hata.detail === 'string') return hata.detail;
    // 422'de detail bir dizi olur: [{ loc: [...], msg: '...' }]
    if (Array.isArray(hata.detail) && hata.detail.length > 0) {
      const ilk = hata.detail[0] as { loc?: unknown[]; msg?: string };
      const alan = ilk.loc?.[ilk.loc.length - 1];
      return `Geçersiz değer${alan ? ` (${String(alan)})` : ''}: ${(ilk.msg ?? '').replace(/^Value error, /, '')}`;
    }
    return `Sunucu hatası (${hata.status})`;
  }
  if (hata instanceof TypeError) return 'Sunucuya ulaşılamadı. Sunucu çalışıyor mu?';
  return hata instanceof Error ? hata.message : 'Bilinmeyen bir hata oluştu';
}
