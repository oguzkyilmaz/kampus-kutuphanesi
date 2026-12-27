// Yükleniyor / hata / boş durumları için küçük ortak bileşenler (O7).
// role="status" ve role="alert" ekran okuyuculara değişikliği duyurur.

export function Yukleniyor({ metin = 'Yükleniyor…' }: { metin?: string }) {
  return (
    <p className="durum durum-yukleniyor" role="status">
      {metin}
    </p>
  );
}

export function HataMesaji({ mesaj }: { mesaj: string }) {
  return (
    <p className="durum durum-hata" role="alert">
      {mesaj}
    </p>
  );
}

export function BosDurum({ metin }: { metin: string }) {
  return <p className="durum durum-bos">{metin}</p>;
}
