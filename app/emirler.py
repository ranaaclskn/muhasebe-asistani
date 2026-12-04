"""Emir istemleri: emir menüsü (EMIRLER) + emri ve alanlarını sorudan çıkarma.

Bilgi istemi (kayit / belge) yalnızca OKUR. Emir istemi (islem) dünyada bir şey DEĞİŞTİRİR
(e-posta gider, kayıt açılır). Bu yüzden emirler de SORGULAR gibi bir menüden seçilir ve
alanlarını model değil KOD çıkarır. E-posta adresi ASLA metinden alınmaz (kayıtlı adres kullanılır).

Kontrol (proje klasöründen):  python -m app.emirler
"""
from datetime import date

from app.config import BUGUN
import re

AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz",
         "ağustos", "eylül", "ekim", "kasım", "aralık"]

# Emir menüsü: model/kullanıcı bu listede olmayan bir işlem yaptıramaz
EMIRLER = {
    "belge_gonder": {"aciklama": "Beyannameyi firmanın KAYITLI e-posta adresine gönder",
                     "alanlar": ["belge_turu", "donem"]},
    "gorusme_talebi": {"aciklama": "Muhasebeciyle görüşme talebi oluştur",
                       "alanlar": []},
    "planli_ekle": {"aciklama": "Kullanıcının kendi planlı ödeme/tahsilat kaydını ekle (kullanıcı onaylar)",
                    "alanlar": ["yon", "tarih", "tutar_tl"]},
                       
}

# Sorudaki kelime -> belgeler tablosundaki dosya türü (F001_KDV_..., F001_MUHSGK_...)
BELGE_TURLERI = [("kdv", "KDV"), ("muhtasar", "MUHSGK"), ("muhsgk", "MUHSGK"),
                 ("prim hizmet", "MUHSGK"), ("sgk", "MUHSGK")]

EKSIK_SORULARI = {
    "belge_turu": "Hangi beyanname: KDV mi, Muhtasar ve prim hizmet (MUHSGK) mi?",
    "donem": "Hangi dönem? (ör. 'Eylül' ya da 'son')",
    "yon": "Bu bir ödeme mi (ödeyeceğim) yoksa tahsilat mı (alacağım)?",
    "tarih": "Hangi tarihte? (ör. 5 Aralık)",
    "tutar_tl": "Tutar ne kadar? (ör. 20.000 TL)",
}


def _kucuk(metin):
    return metin.replace("İ", "i").replace("I", "ı").lower()


def emir_kalibi(soru):
    """Cümle bir EMİR mi? Emir kipindeki fiillere bakar ('gönder', 'iletin', 'oluştur').
    'ne zaman gönderilir' gibi bilgi soruları emir sayılmaz."""
    s = _kucuk(soru)
    return bool(re.search(r"\b(gönder|gönderin|gönderir misin|ilet|iletin|yolla|yollayın|"
                          r"oluştur|oluşturun|ayarla|ayarlayın|kaydet|kaydedin|ekle|ekleyin|not al|not et)\b", s))


def emir_bul(s):
    if re.search(r"kaydet|kaydedin|ekle\b|ekleyin|not al|not et", s):
        return "planli_ekle"
    if re.search(r"görüş|randevu|toplantı|konuşmak|aransın|arasın", s):
        return "gorusme_talebi"
    if re.search(r"gönder|ilet|yolla|mail|e-?posta", s):
        return "belge_gonder"
    return None


def alanlari_cikar(s):
    alanlar = {}
    tur = next((v for k, v in BELGE_TURLERI if k in s), None)
    if tur:
        alanlar["belge_turu"] = tur
    ay = next((i for i, a in enumerate(AYLAR, 1) if re.search(rf"\b{a}", s)), None)
    if ay:
        yil = re.search(r"\b(20\d{2})\b", s)
        alanlar["donem"] = f"{yil.group(1) if yil else BUGUN[:4]}-{ay:02d}"
    elif re.search(r"\bson\b|en son", s):
        alanlar["donem"] = "son"  # akış, firmanın en son beyannamesini veritabanından bulur
    return alanlar

def tutar_cikar(s):
    """'20.000 TL' / '20000 tl' / '1.250,50 TL' / '20 bin lira' -> 20000.0 ; yoksa None"""
    m = re.search(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?\s*(bin)?\s*(tl|lira|₺)", s)
    if not m:
        return None
    deger = int(m.group(1).replace(".", "")) + int((m.group(2) or "0").ljust(2, "0")) / 100
    return round(deger * (1000 if m.group(3) else 1), 2)


SENEYE = r"\bseneye\b|\bgelecek (?:yıl|sene)|\bönümüzdeki (?:yıl|sene)|\bertesi (?:yıl|sene)|\bseneki\b"


def tarih_cikar(s):
    """'05.12.2026' / '5 aralık' / '5 aralık 2026' / 'seneye 5 aralık' / 'yarın' -> 'YYYY-AA-GG' ; yoksa None"""
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(20\d{2})\b", s)
    yil_yazili = True
    if not m and re.search(r"\byarın\b", s):
        return date.fromordinal(date.fromisoformat(BUGUN).toordinal() + 1).isoformat()
    if not m and re.search(r"\bbugün\b", s) and not re.search(rf"\b\d{{1,2}}\s+(?:{'|'.join(AYLAR)})", s):
        return BUGUN
    if not m and re.search(SENEYE, s):  # "seneye 5 aralık" -> gelecek yılın 5 Aralık'ı
        m2 = re.search(rf"\b(\d{{1,2}})\s+({'|'.join(AYLAR)})", s)
        if not m2:
            return None
        try:
            return date(int(BUGUN[:4]) + 1, AYLAR.index(m2.group(2)) + 1, int(m2.group(1))).isoformat()
        except ValueError:
            return None
    if m:
        g, a, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    elif re.search(r"\bayın (\d{1,2})", s):  # "ayın 28'inde" -> bu ayın 28'i (geçtiyse gelecek ayın)
        g = int(re.search(r"\bayın (\d{1,2})", s).group(1))
        y, a, yil_yazili = int(BUGUN[:4]), int(BUGUN[5:7]), False
        if g < int(BUGUN[8:10]):
            y, a = (y + 1, 1) if a == 12 else (y, a + 1)
    else:
        m = re.search(rf"\b(\d{{1,2}})\s+({'|'.join(AYLAR)})", s)
        if not m:
            return None
        yil = re.search(r"\b(20\d{2})\b", s)
        g, a, y = int(m.group(1)), AYLAR.index(m.group(2)) + 1, int(yil.group(1) if yil else BUGUN[:4])
        yil_yazili = bool(yil)
    try:
        sonuc = date(y, a, g)  # 31 Şubat gibi geçersiz tarih -> None
    except ValueError:
        return None
    # Yılı yazılmamış ve bugünden önce kalan tarih ("15 Ocak", bugün Aralık) gelecek yıldır: planlı kayıt geçmişe yazılmasın
    if not yil_yazili and sonuc.isoformat() < BUGUN:
        try:
            sonuc = sonuc.replace(year=sonuc.year + 1)
        except ValueError:
            return None
    return sonuc.isoformat()


def _zamansiz(s):
    """'gelecek yıl/ay/hafta' zaman ifadesidir, 'para gelecek' anlamında değil (yön tahmininde çıkarılır)."""
    return re.sub(r"\bgelecek (?:yıl|sene|ay|hafta)\w*", " ", s)


def yon_cikar(s):
    s = _zamansiz(s)
    if re.search(r"alaca|tahsil|gelecek|ödeme gel|para gel", s):
        return "Gelir"
    if re.search(r"ödeyece|ödeme yapaca|ödenecek|ödemem var|vereceğim", s):
        return "Gider"
    return None

def emir_cikar(soru):
    """'Eylül KDV beyannamemi e-postama gönder' ->
    {'emir': 'belge_gonder', 'alanlar': {'belge_turu': 'KDV', 'donem': '2026-09'}, 'eksik': [], 'eksik_sorusu': None}"""
    s = _kucuk(soru)
    emir = emir_bul(s)
    if not emir:
        return {"emir": None, "alanlar": {}, "eksik": ["emir"],
                "eksik_sorusu": "Ne yapmamı istersiniz? Örneğin: 'Eylül KDV beyannamemi e-postama gönder' "
                                "veya 'Muhasebecimle görüşme talebi oluştur'."}
    if emir == "planli_ekle":  # alanları KOD çıkarır; kullanıcı özeti görüp onaylar
        aday = {"yon": yon_cikar(s), "tarih": tarih_cikar(s), "tutar_tl": tutar_cikar(s)}
        alanlar = {k: v for k, v in aday.items() if v is not None}
        alanlar["aciklama"] = re.sub(r"[,:\s]*\b(kaydet|kaydedin|ekle|ekleyin|not al|not et)\b[,:.\s]*",
                                     " ", soru, flags=re.I).strip(" .,")[:200]
    else:
        alanlar = alanlari_cikar(s) if EMIRLER[emir]["alanlar"] else {}
    if emir == "gorusme_talebi":
        alanlar["konu"] = soru.strip()
    eksik = [a for a in EMIRLER[emir]["alanlar"] if a not in alanlar]
    return {"emir": emir, "alanlar": alanlar, "eksik": eksik,
            "eksik_sorusu": " ".join(EKSIK_SORULARI[a] for a in eksik) or None}


# ---------- Çok adımlı sohbet (atölye 7. gün destek_grafi: soru -> cevap -> sonraki soru) ----------
def alan_cozumle(alan, cevap):
    """Kullanıcının kısa cevabını alan değerine çevir: 'KDV' -> 'KDV', 'Eylül' -> '2026-09',
    '20 bin' -> 20000.0, '5 Aralık' -> '2026-12-05', 'ödeme' -> 'Gider'. Anlaşılmazsa None."""
    s = _kucuk(cevap)
    if alan == "belge_turu":
        return next((v for k, v in BELGE_TURLERI if k in s), None)
    if alan == "donem":
        return alanlari_cikar(s).get("donem")
    if alan == "tarih":
        return tarih_cikar(s)
    if alan == "tutar_tl":  # cevapta 'TL' yazmasa da sayı yeterli ("20000", "20 bin", "1.250,50")
        tutar = tutar_cikar(s) or tutar_cikar(s + " tl")
        return tutar if tutar and tutar > 0 else None
    if alan == "yon":
        s = _zamansiz(s)
        if re.search(r"tahsil|gelir|alaca|gelecek|alınacak", s):
            return "Gelir"
        if re.search(r"ödeme|gider|ödeyece|ödenecek|vereceğim", s):
            return "Gider"
        return None
    return None


def iptal_mi(cevap):
    return bool(re.fullmatch(r"\s*(vazgeç|vazgeçtim|iptal|iptal et|boşver|hayır vazgeç)\s*[.!]?\s*", _kucuk(cevap)))


def evet_mi(cevap):
    return bool(re.fullmatch(r"\s*(evet|e|onay|onaylıyorum|tamam|olur|kaydet|gönder)\s*[.!]?\s*", _kucuk(cevap)))


# Asistanın cevabın sonunda yaptığı teklif ("isterseniz bir görüşme talebi oluşturabilirim").
# Arayüz bu metni görünce teklifi hatırlar; sonraki kısa onay ("oluştur", "evet") açık emre çevrilir.
GORUSME_TEKLIFI = "görüşme talebi oluşturabilirim"
# Cevapsız kalan sorularda (RAG / kayıt yok) "muhasebecinize iletebilirim" de bir tekliftir: "ilet" ona onaydır
TEKLIFLER = (GORUSME_TEKLIFI, "muhasebecinize iletebilirim")


def teklif_var_mi(cevap):
    return any(t in cevap for t in TEKLIFLER)


def teklif_onayi(cevap, onceki_soru):
    """Bir önceki cevaptaki görüşme teklifine kısa onay mı verildi? -> akışa gidecek açık emir; değilse None.
    'oluştur' tek başına hangi işlem olduğunu söylemez; konu da önceki sorudan alınır (talep anlamlı olsun)."""
    if not onceki_soru or not re.fullmatch(r"\s*(evet|e|olur|tamam|isterim|lütfen|yap|oluştur\w*|ilet\w*)"
                                           r"(\s+(lütfen|evet))?\s*[.!]?\s*", _kucuk(cevap)):
        return None
    return f"Muhasebecimle görüşme talebi oluştur. Konu: {onceki_soru}"


_SORU_KALIBI = r"\?|\b(nedir|ne kadar|neler|ne zaman|nasıl|kaç|hangi\w*|var mı|kimden|kime)\b"


def konu_degisti_mi(bekleyen, cevap):
    """Asistan bir şey sorup cevap beklerken kullanıcı YENİ bir soru mu yazdı? ('Hangi beyanname?' sorusuna
    'gecikme zammı oranı nedir' yazınca 3 kez 'Anlayamadım' diyordu.) Bekleyen sorunun cevabı olarak
    anlaşılabiliyorsa (KDV, Eylül, evet...) ya da iptal ise False; arayüz True'da yarım işi kapatıp soruyu cevaplar."""
    s = _kucuk(cevap)
    if not bekleyen or iptal_mi(cevap) or len(s.split()) < 2 or not re.search(_SORU_KALIBI, s):
        return False
    if bekleyen.get("tur") == "onay":
        return not evet_mi(cevap)
    alan = bekleyen.get("alan")
    if alan == "emir":
        return emir_cikar(cevap)["emir"] is None
    return alan_cozumle(alan, cevap) is None


def talep_sorgu_kalibi(soru):
    """'3 numaralı talebim ne durumda', 'taleplerim ne oldu' -> talep DURUM sorgusu (atölye SORGULA kolu).
    'talep oluştur' gibi emirler hariç."""
    s = _kucuk(soru)
    if emir_kalibi(soru):
        return False
    return bool(re.search(r"tale[pb]", s) and re.search(
        r"durum|ne oldu|ne durumda|onaylandı mı|onaylanmış mı|akıbet|nerede|neler|listele|göster|\d", s))


def talep_no_bul(soru):
    """'3 numaralı talep', 'talep 3', '#3', 'talep no 3' -> 3 ; yoksa None"""
    s = _kucuk(soru)
    m = (re.search(r"#\s*(\d+)", s) or re.search(r"\b(\d+)\s*(?:numaralı|nolu|no'lu|no\b|sayılı)", s)
         or re.search(r"tale[pb]\w*\s*(?:no\s*)?:?\s*(\d+)", s))
    return int(m.group(1)) if m else None


def _kontrol():
    testler = [
        ("Eylül KDV beyannamemi e-postama gönder.", "belge_gonder", {"belge_turu": "KDV", "donem": "2026-09"}, []),
        ("Son muhtasar beyannamemi e-postama gönder.", "belge_gonder", {"belge_turu": "MUHSGK", "donem": "son"}, []),
        ("Beyannamemi gönder.", "belge_gonder", {}, ["belge_turu", "donem"]),
        ("ilet", "belge_gonder", {}, ["belge_turu", "donem"]),
        ("Muhasebeciyle görüşme talebi oluştur.", "gorusme_talebi", None, []),
        ("Ekim KDV beyannamemi ali@baska.com adresine gönder", "belge_gonder", {"belge_turu": "KDV", "donem": "2026-10"}, []),
        ("Bana bir şey yap", None, {}, ["emir"]),
    ]
    tamam = True
    for soru, emir, alanlar, eksik in testler:
        r = emir_cikar(soru)
        ok = r["emir"] == emir and r["eksik"] == eksik and (alanlar is None or r["alanlar"] == alanlar)
        ok = ok and "@" not in str(r["alanlar"].get("belge_turu", "")) and "@" not in str(r["alanlar"].get("donem", ""))
        tamam &= ok
        print("OK   " if ok else "HATA ", f"{soru!r:50} -> {r['emir']} {r['alanlar']} eksik={r['eksik']}")
        if r["eksik_sorusu"]:
            print("      soru:", r["eksik_sorusu"])
    for soru, beklenen in [("Beyannamemi e-postama gönder", True), ("Muhasebeciyle görüşme ayarlayın", True),
                           ("KDV beyannamesi ne zaman gönderilir?", False), ("Ekim SGK primi ödendi mi?", False)]:
        ok = emir_kalibi(soru) == beklenen
        tamam &= ok
        print("OK   " if ok else "HATA ", f"emir mi? {soru!r} -> {emir_kalibi(soru)}")
    print("\nSONUÇ:", "Emir çıkarımı GEÇTİ ✅" if tamam else "GEÇMEDİ ❌")


if __name__ == "__main__":
    _kontrol()