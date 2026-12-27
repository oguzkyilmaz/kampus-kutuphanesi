// Sunucunun ISO tarihini (2026-12-20T14:30:00) Türkçe kısa tarihe çevirir: 20 Ara 2026.
export function tarihGoster(iso: string): string {
  return new Date(iso).toLocaleDateString('tr-TR', { day: 'numeric', month: 'short', year: 'numeric' });
}
