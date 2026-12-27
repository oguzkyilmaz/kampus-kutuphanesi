"""Uygulama giriş noktası: FastAPI nesnesi, ara katmanlar ve router'lar."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import orm_modeller  # noqa: F401  (modellerin Base'e kaydı için içe aktarılır)
from app.rotalar import auth, kitaplar, oduncler, rezervasyonlar, uyeler
from app.veritabani import Base, engine

# create_all yalnızca eksik tabloları oluşturur, var olan tabloya sütun eklemez:
# model değişirse kutuphane.db silinip tohum yeniden çalıştırılmalı.
Base.metadata.create_all(engine)

app = FastAPI(title="Kampüs Kütüphanesi API", version="1.0.0")

# Tarayıcı, Vite'ın origin'inden (5173) bu API'ye (8000) yapılan isteğin cevabını
# ancak sunucu izin verirse okur. "*" yerine yalnızca geliştirme adresi verilir.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def guvenlik_basliklari(request: Request, call_next):
    """E3: Her cevaba tarayıcıyı sıkılaştıran başlıklar eklenir."""
    cevap = await call_next(request)
    cevap.headers["X-Content-Type-Options"] = "nosniff"  # MIME türü tahmin edilmesin
    cevap.headers["X-Frame-Options"] = "DENY"  # sayfa başka sitede iframe'e gömülemesin
    cevap.headers["Referrer-Policy"] = "no-referrer"
    return cevap


@app.exception_handler(Exception)
async def beklenmeyen_hata(_request: Request, _exc: Exception) -> JSONResponse:
    """Yakalanmamış bir hata istemciye traceback/SQL sızdırmaz; sabit bir 500 döner."""
    return JSONResponse(status_code=500, content={"detail": "Beklenmeyen bir hata oluştu"})


@app.exception_handler(OverflowError)
async def cok_buyuk_sayi(_request: Request, _exc: OverflowError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": "Sayı çok büyük"})


@app.get("/")
def kok() -> dict[str, str]:
    return {"mesaj": "Kampüs Kütüphanesi API. Belgeler: /docs"}


app.include_router(auth.router)
app.include_router(kitaplar.router)
app.include_router(oduncler.router)
app.include_router(rezervasyonlar.router)
app.include_router(uyeler.router)
