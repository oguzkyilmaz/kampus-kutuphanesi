// Sunucunun Pydantic çıktı modellerinin (app/modeller.py) TypeScript karşılıkları.
// Alan adları camelCase'dir çünkü sunucu to_camel ile camelCase JSON üretir.

export type Rol = 'uye' | 'kutuphaneci';
export type NushaDurumu = 'rafta' | 'oduncte' | 'kayip';
export type OduncDurumu = 'aktif' | 'iade_edildi';
export type RezervasyonDurumu = 'bekliyor' | 'hazir' | 'iptal' | 'tamamlandi';

export interface Kullanici {
  id: number;
  kullaniciAdi: string;
  rol: Rol;
}

export interface KitapGirdisi {
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
}

export interface Kitap extends KitapGirdisi {
  id: number;
  raftaSayisi: number;
  musaitSayisi: number;
  nushaSayisi: number;
}

export interface Nusha {
  id: number;
  kitapId: number;
  barkod: string;
  durum: NushaDurumu;
}

export interface KitapDetay extends Kitap {
  nushalar: Nusha[];
}

export interface Odunc {
  id: number;
  nushaId: number;
  kullaniciId: number;
  alisTarihi: string;
  sonIadeTarihi: string;
  iadeTarihi: string | null;
  durum: OduncDurumu;
  uzatildi: boolean;
  kitapId: number;
  kitapBaslik: string;
  barkod: string;
  kullaniciAdi: string;
  gecikmis: boolean;
}

export interface Rezervasyon {
  id: number;
  kitapId: number;
  kullaniciId: number;
  olusturmaZamani: string;
  durum: RezervasyonDurumu;
  kitapBaslik: string;
}
