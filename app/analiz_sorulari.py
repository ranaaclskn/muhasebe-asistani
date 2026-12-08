"""Asistanın analiz soruları: finansal sağlık, cari hesaplar (müşteri/satıcı), senaryo ("ne olur?") ve uyarılar.

Panelde sekme olarak duran analizler (app/analiz.py) sohbetten de sorulabilsin diye:
  analiz_kalibi(soru)   -> soru bu türlerden biri mi? (KOD tanır; modele sorulmadan önce, bordro ve
                           "varsayım -> belge" kurallarından ÖNCE: "2 kişi işe alırsam" bordroya,
                           "satışlar düşerse ne olur" belgeye gitmesin)
  analiz_cevabi(...)    -> cevabı KOD üretir; rakamlar panelle aynı fonksiyonlardan gelir, model rakam üretmez.
Bu dosyanın üst kısmı yalnızca `re` kullanır (niyet.py'den döngüsüz içe aktarılabilsin); hesaplar fonksiyon
içinde içe aktarılır.

Kontrol (proje klasöründen):  python -m pytest -q tests/test_analiz_sorulari.py
"""
import re

SAYILAR = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10}
_SAYI = r"(\d+|bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on)"
# "yüksek", "eşek" gibi -sek/-sak ile biten kelimeler koşul değildir ("en yüksek maaşlı çalışan" senaryo sanılıyordu)
KOSUL = (r"\w+(?:ırsa|irse|ursa|ürse|arsa|erse)\w*|\b(?!yüksek\b|alçak\b|kısak\b)\w+(?:sam|sem|sak|sek)\b|\bolsa\b|\bsenaryo|"
         r"\bne olur\b|varsay")
# "gelir" kelime olarak ("denk gelirse" fiili senaryo değişkeni değil: "son gün tatile denk gelirse ne olur")
DEGISKEN = r"satış|ciro|\bgelir(?!se)|hasılat|maliyet|alış|tedarik|hammadde|satıcı|personel|çalışan|eleman|işçi|kişi"
ALACAK_KALIBI = (r"vadesi (?:geç|dol)\w* (?:\w+ )?(?:alaca[kğ]|fatura|tahsilat)|(?:alaca[kğ]|fatura)\w* vadesi (?:geç|dol)|"
                 r"tahsil edilme(?:miş|yen|di)|tahsil edeme|tahsil olma|açık (?:fatura|alacak)|ödenmemiş satış|"
                 r"(?:ödenmemiş|ödenmeyen|parası gelmeyen) fatura|"
                 r"(?:ödemesi|parası|bedeli) (?:alınmamış|alınmayan|gelmemiş|gelmeyen|yapılmamış|yapılmayan) (?:\w+ )?fatura|"
                 r"parasını (?:almadı|alamadı)|ödemesini (?:almadı|alamadı)|"
                 r"kim(?:ler)? borçlu|borçlu (?:müşteri|olan)|bana borcu|borcu olan müşteri|"
                 r"alacak yaşlandır|alacak devir|ortalama tahsil|tahsil süre|tahsilat süre|"
                 r"kaç gün\w*\s+(?:içinde\s+)?tahsil|tahsil\w*\s+(?:\w+\s+)?kaç gün|ortalama\s+(?:\w+\s+){0,2}tahsil|"
                 # 'Ege Otel bize ne kadar borçlu': üçüncü kişi BORÇLU = bizim alacağımız ('borçluyum/kime borçlu' bizim borcumuz)
                 r"\b(?:bize|bana)\b.*\bborç|\bborçlu\b(?!.*\bkime\b)|"
                 # "Moda Butik'in borcu": kesme işaretli tamlayan + borcu = üçüncü kişinin bize borcu
                 r"\w+['’](?:n?[ıiuü]n) borc")
MUSTERI_ODEME = r"kaç günde|ne kadar sürede|geç öd|zamanında öd|ödemiyor|ödemeyen|ödemedi|borçlu|borcu|gecik"
# "Moda Butik'ten ne kadar alacağım var?": -den/-dan + alacak, TUTAR YOK (tutar varsa planlı tahsilat kaydıdır)
KISIDEN_ALACAK = r"\w+'?(?:ten|tan|den|dan)\s+(?:\w+\s+){0,2}(?:alacağ|alaca[kğ]ım|alacak)"
# STOK: kayıtlarda stok/envanter YOK. Model "yıl sonu ne kadar stok kalacak"ı beklenen tahsilatlara gönderiyordu
# (yanlış ama doğru görünen cevap); kod yakalar ve kaydın olmadığını söyler. ("depo kirası" stok değildir.)
STOK = (r"\bstok|envanter|mal mevcud|(?:elde|elim|elimiz)\w* (?:\w+ ){0,2}(?:mal|ürün)\b|"
        r"depo(?:da|mda|muzda|daki)\b|kaç (?:ürün|mal|adet)\w* kal")
# KÂR-ZARAR / BİLANÇO: model "kâr zarar bilançosu"nu kapsam dışı sanıp reddediyordu. "Kâr marjı / kârlılık"
# finansal sağlık kalıbında kalır (yukarıda); "prime esas kazanç" beyanname sorusudur (kazanç kelimesi yok).
KAR_ZARAR = (r"bilan[cç]o|blan[cç]o|gelir tablo|k[aâ]r[- /]*zarar|\bk[aâ]r(?:ım|ımız|ımı|ı|da|a|ın|ımız)?\b|"
             r"k[aâ]r et|k[aâ]rda|k[aâ]rlı (?:mı|mıyım|mıyız)|ne kadar kazan|para kazan|kazanıyor|kazandı[mk]")
ZARAR = r"\bzarar\w*"
# CİRO: satış faturaları toplamı. Model "aylık toplam ciro"yu yıllık VERGİ ödemelerine gönderiyordu. Ay adı geçen
# satış soruları ("Kasım satışlarımız ne kadar") ayın fatura listesinde kalır (niyet._fatura_kalibi).
CIRO = (r"\bciro|hasılat|satış(?:lar|ları|larım|larımız|ımız|ım)?\s+(?:\w+\s+)?(?:toplam|tutar|ne kadar|kaç\b)|"
        r"toplam satış|(?:aylık|yıllık|ortalama|bu yılki?|bu seneki?|geçen yılki?)\s+(?:\w+\s+)?satış|ne kadar satış|"
        r"satış gelir|\bsatışlarım(?:ız)?\b|"
        r"en (?:çok|fazla|yüksek|iyi|az|düşük|kötü) (?:\w+ )?satış\w* (?:\w+ )?ay(?:ı|lar|ım)?\b|"
        r"hangi ay\w* (?:\w+ )?(?:satış|ciro)|\bgelir(?:im|imiz|lerim|lerimiz)\b(?!.*(?:vergi|gider))|"
        r"satış\w*\s+(?:\w+\s+)?tahmin|ne kadar satış\w* yap")
# ÖDEMESİ ALINAN (tahsil edilmiş) faturalar: model "kayıtlarınızda yok" diyordu. Ay adı geçerse ("kasımda tahsil
# edilen") o ayın tahsilatı (tahsilat_ay) cevaplar. Olumsuzlar ("alınmamış", "edilmemiş") bu kalıba uymaz.
TAHSIL_EDILEN = (r"(?:ödemesi|parası|bedeli|tahsilatı)\s+(?:alınan|alınmış|yapılan|yapılmış|gelen|gelmiş|tahsil edilen|"
                 r"ödenen|ödenmiş|tamamlanan)\s+(?:\w+\s+)?fatura|"
                 r"(?:ödenen|ödenmiş|tahsil edilen|tahsil edilmiş|kapanan|kapanmış|kapatılan|tahsil ettiğim)\s+"
                 r"(?:\w+\s+)?fatura")
# KAYIT DIŞI: kasa / banka bakiyesi ve banka kredisi Paynora'da TUTULMUYOR. Kör set 9'da "banka hesabımda ne kadar
# para var" kredi taksiti planlı kaydını ("Demo Bank"), "kasa bakiyem" ve "kredi taksitim var mı" genel ret mesajını
# alıyordu. ("kasaya giren para" tahsilattır, "hangi bankadan kredi çekeyim / kredi faizi" kapsam dışıdır.)
KASA_BANKA = (r"\bkasa(?:m|mız|mda|mızda|da|daki|dakiler)?\b|kasa bakiye|banka (?:hesab|bakiye)\w*|"
              r"bankada(?:ki)?\b|hesap bakiye\w*|hesab\w* (?:\w+ )?ne kadar para")
KREDI = r"kredi (?:taksit|borc|borç|ödeme|kart)\w*|\btaksit(?:im|imiz|lerim|lerimiz)\b"
# ALIŞ: yıl ya da genel alış faturası toplamı (ay söylenirse o ayın faturaları eski yolda: "Eylül alış faturaları")
ALIS = (r"alış fatura\w*|alım fatura\w*|tedarikçi fatura\w*|gider fatura\w*|\balışlar(?:ım|ımız)?\b|"
        r"(?:toplam|yıllık|bu yılki?|bu seneki?) (?:\w+ )?alış\b|ne kadar alış")
# CARİ (adla): "Anadolu Lojistik ile ne kadar iş yaptım" -> o carinin ekstresi (model planlı ödemelere gidiyordu)
CARI_IS = (r"\bile\b (?:\w+ )?(?:ne kadar|kaç|toplam) (?:\w+ )?(?:iş|alışveriş|ticaret|işlem|fatura)\w*|"
           r"\bile (?:olan )?(?:işlem|ticaret|alışveriş)\w*|(?:ne kadar|kaç) (?:liralık )?iş (?:yapt|yapmış)")
# Bu analizler, tahsilat / bordro gibi erken kod yollarından ÖNCE denenir (akis.niyet_dugumu)
ONCELIKLI = {"stok", "kar_zarar", "ciro", "ciro_ay", "tahsil_edilen", "kayit_disi", "alis"}


def _kucuk(metin):
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _sayi(deger):
    return int(deger) if deger.isdigit() else SAYILAR.get(deger, 0)


def _ay_var(s):
    from app.niyet import _soru_ayi
    return _soru_ayi(s)


def ciro_ayi(s):
    """BU AY / GELECEK AY cirosu ("bu ayki ciromuz ne kadar tahmini", "ocak satış tahmini") -> ay ('2026-12'), yoksa
    None. Eski "ayın faturaları" yolu bu ayda/ileri ayda boş kaldığı için soru VERGİ tahminine düşüyordu (8 Ara sunum
    provası). Geçmiş ay adı ("Kasım cirosu") ayın fatura listesinde kalır."""
    from app import db
    ay = _ay_var(s)
    if re.search(CIRO, s) and ay and ay >= db.BUGUN[:7] and not re.search(r"tahsil|alaca|['’]", s):
        return ay
    return None


def analiz_kalibi(soru):
    """Analiz sorusu ise niyet sözlüğü, değilse None."""
    s = _kucuk(soru)
    if (re.search(KASA_BANKA, s) and not re.search(r"\bkredi\b.*(?:öner|çek|faiz|oran|hangi)|havale|\beft\b|gönder|yatır", s)) \
            or (re.search(KREDI, s) and not re.search(r"öner|çek(?:eyim|elim|meli)|faiz|oran|hangi banka", s)):
        return {"niyet": "kayit", "sorgu": "kayit_disi", "parametreler": [], "duzeltme": "kasa/banka/kredi kalıbı"}
    if re.search(STOK, s):  # senaryodan da önce: "stok azalırsa ne olur" de stok kaydı sorusudur
        return {"niyet": "kayit", "sorgu": "stok", "parametreler": [], "duzeltme": "stok kalıbı"}
    # "gelecek ay ciromuz ne olur": koşul yok, yalnız "ne olur" -> senaryo değil, ay cirosu tahmini
    ay_ciro = ciro_ayi(s)
    if ay_ciro and not re.search(r"%|yüzde|\w+(?:ırsa|irse|ursa|ürse|arsa|erse)\b|\bolsa\b|senaryo|varsay", s):
        return {"niyet": "kayit", "sorgu": "ciro_ay", "parametreler": [ay_ciro], "duzeltme": "bu/gelecek ay ciro kalıbı"}
    # SENARYO: koşul eki + iş değişkeni ("satışlar %10 düşerse", "2 kişi işe alırsam", "maliyetler artarsa")
    if re.search(KOSUL, s) and re.search(DEGISKEN, s) and not re.search(r"ödersem|ödemezsem|verirsem|vermezsem", s):
        return {"niyet": "kayit", "sorgu": "senaryo", "parametreler": [], "duzeltme": "senaryo kalıbı"}
    # FİNANSAL SAĞLIK: puan / genel durum
    if re.search(r"(?:finansal|mali)\s+(?:sağl[ıi][kğ]|durum)|sağlık puan|puanım|puanı\b|skor|nasıl gidiyor|"
                 r"\bmarj|k[aâ]r marj|k[aâ]rlılı|nakit dayanıklı|"
                 r"genel durum|şirketimin durumu|işletmemin durumu|firmamın durumu|"
                 r"(?:şirket|işletme|firma)\w*\s+(?:şu an\w*\s+)?(?:ne|nasıl)\s+durum", s):
        return {"niyet": "kayit", "sorgu": "saglik", "parametreler": [], "duzeltme": "finansal sağlık kalıbı"}
    if re.search(TAHSIL_EDILEN, s) and not _ay_var(s):
        return {"niyet": "kayit", "sorgu": "tahsil_edilen", "parametreler": [], "duzeltme": "tahsil edilen fatura kalıbı"}
    # ALACAK (fatura alacakları): vadesi geçmiş / tahsil edilmemiş faturalar, borçlu müşteri, tahsil süresi.
    # "Alacaklarım ne kadar", "tahsilat bekliyorum" gibi genel sorular kullanıcının PLANLI tahsilatlarıdır
    # (niyet.py _planli_kalibi); burada yalnızca açıkça fatura alacağını soran kalıplar var.
    if re.search(ALACAK_KALIBI, s) or (re.search(r"müşteri", s) and re.search(MUSTERI_ODEME, s)) \
            or (re.search(KISIDEN_ALACAK, s) and not re.search(r"\d", s)):
        return {"niyet": "kayit", "sorgu": "alacak", "parametreler": [], "duzeltme": "alacak kalıbı"}
    # CARİ: en büyük müşteri / satıcı, müşteri payları, cari ekstre (tahsilat BEKLEME soruları planlı kayıttır)
    # 'En çok alım yaptığım firma': mal alımı -> satıcı cari (işe alım değil)
    if re.search(r"(?:en çok|en fazla|en büyük|kimden|hangi \w+den)\s+(?:\w+\s+)?(?:alım|alış|satın al|mal al)\w*|"
                 r"(?:alım|alış) yaptığım", s) and not re.search(r"işe|personel|eleman|çalışan", s):
        return {"niyet": "kayit", "sorgu": "cari", "parametreler": ["satici"], "duzeltme": "alım -> satıcı cari"}
    if re.search(r"müşteri|tedarikçi|satıcı|\bcari", s) and not re.search(r"tahsil|alaca[kğ]|bekliyor|bekledi", s) \
            and re.search(r"en çok|en fazla|en büyük|en az|hangi|kim|pay|ekstre|listele|sırala|dağılım|kaç|"
                          r"ne kadar|toplam|liste", s):
        tur = "satici" if re.search(r"tedarikçi|satıcı|alış yaptığım|aldığım", s) else "musteri"
        return {"niyet": "kayit", "sorgu": "cari", "parametreler": [tur], "duzeltme": "cari hesap kalıbı"}
    # "X ekstresi" / "cari hesabım" / "X ile ne kadar iş yaptım": müşteri mi satıcı mı cevapta adından bulunur
    if re.search(r"\bekstre|cari hesab", s) or re.search(CARI_IS, s):
        return {"niyet": "kayit", "sorgu": "cari", "parametreler": ["musteri"], "duzeltme": "cari ekstre kalıbı"}
    if re.search(KAR_ZARAR, s) or (re.search(ZARAR, s) and not re.search(r"gecik|ceza|faiz|zam", s)):
        return {"niyet": "kayit", "sorgu": "kar_zarar", "parametreler": [], "duzeltme": "kâr-zarar kalıbı"}
    if re.search(CIRO, s) and not re.search(r"tahsil|alaca|['’]", s) and not _ay_var(s):
        return {"niyet": "kayit", "sorgu": "ciro", "parametreler": [], "duzeltme": "ciro kalıbı"}
    # BU AY / GELECEK AY cirosu ("bu ayki ciromuz ne kadar tahmini", "ocak satış tahmini"): eski "ayın faturaları"
    # yolu bu ayda/ileri ayda boş kaldığı için soru VERGİ tahminine düşüyordu (8 Ara sunum provası). Geçmiş ay adı
    # ("Kasım cirosu") ayın fatura listesinde kalır.

    if re.search(ALIS, s) and re.search(r"toplam|ne kadar|kaç|tutar|özet|yıl|sene|aylık|liste|göster", s) \
            and not re.search(r"tahsil|ödenmemiş|vadesi|['’]", s) and not _ay_var(s) and not re.search(KOSUL, s):
        return {"niyet": "kayit", "sorgu": "alis", "parametreler": [], "duzeltme": "alış toplamı kalıbı"}
    # UYARILAR: nelere dikkat etmeliyim / riskler
    if re.search(r"uyarı|dikkat etme|neye dikkat|nelere dikkat|risk|acil|öncelik", s):
        return {"niyet": "kayit", "sorgu": "uyarilar", "parametreler": [], "duzeltme": "uyarı kalıbı"}
    return None


# ---------- Senaryo parametreleri sorudan ----------
def senaryo_parametreleri(soru):
    """'Satışlar %10 düşer ve 2 kişi işe alırsam 1 yıl sonra?' -> {"satis": -10, "alis": 0, "kisi": 2, "ay": 12}"""
    s = _kucuk(soru)
    p = {"satis": 0, "alis": 0, "kisi": 0, "ay": 6}
    for parca in re.split(r"\s+ve\s+|,|;|\s+ama\s+|\s+fakat\s+", s):
        yuzde = re.search(r"%\s*(\d+)|(\d+)\s*%|yüzde\s*(\d+)", parca)
        eksi = bool(re.search(r"düş|azal|eksil|kayb|geriler|küçül|ucuzla|ind", parca))
        arti = bool(re.search(r"art|yüksel|büyü|pahalan|zamlan|çoğal", parca))
        if yuzde and (eksi or arti):
            deger = int(next(g for g in yuzde.groups() if g)) * (-1 if eksi else 1)
            if re.search(r"maliyet|alış|tedarik|hammadde|satıcı", parca):
                p["alis"] = deger
            elif re.search(r"satış|ciro|gelir|hasılat", parca):
                p["satis"] = deger
        kisi = re.search(_SAYI + r"\s*(?:kişi|personel|çalışan|eleman|işçi)", parca)
        if kisi:
            n = _sayi(kisi.group(1))
            p["kisi"] = -n if re.search(r"çıkar|ayrıl|azalt|eksilt|işten", parca) else n
    sure = re.search(r"(\d+)\s*ay\b|(\d+)\s*aylık", s)
    if re.search(r"\b(?:1|bir)\s*(?:yıl|sene)|yıl sonra|sene sonra|yıllık", s):
        p["ay"] = 12
    elif sure:
        p["ay"] = max(1, min(24, int(next(g for g in sure.groups() if g))))
    # Panel kaydırıcılarıyla aynı sınırlar
    p["satis"], p["alis"] = max(-50, min(50, p["satis"])), max(-50, min(50, p["alis"]))
    return p


# ---------- Cevaplar ----------
def _yuzde(x):
    return f"%{x * 100:.0f}"


def _ondalik(x):
    """23.5 -> '23,5' (Türkçe ondalık virgül)."""
    return f"{x:.1f}".replace(".", ",")


def _tl(x):
    """tl() ama eksi tutarda düzgün eksi işareti: -51365.08 -> '−51.365,08 TL'."""
    from app.kayit import tl
    return ("−" + tl(abs(x))) if x < 0 else tl(x)


def _ay_adi(ay):
    from app.kayit import donem_tr
    return donem_tr(ay)


ONERI = {
    "Zamanında ödeme": "Son tarihi geçen yükümlülükleri kapatmak bu bileşeni hemen yükseltir.",
    "Kârlılık": "Gider kalemlerini (özellikle satıcı ve personel) satışla birlikte izleyin; %15 net marj hedeflenir.",
    "Gecikme": "Gecikmiş her ödeme 7 puan düşürür ve gecikme zammı işletir; önce bunları ödeyin.",
    "Müşteri dağılımı": "Satışların tek müşteride yoğunlaşması riskli; en büyük müşterinin payını %25'in altına indirmeyi hedefleyin.",
    "Nakit dayanıklılığı": "Birikmiş nakdin en az 3 aylık gideri karşılaması önerilir.",
}


def saglik_cevabi(firma_id):
    from app.analiz import gostergeler
    from app.kayit import tl
    g = gostergeler(firma_id)
    bilesenler = "\n".join(f"- {a}: **{_ondalik(p)} / {m}** — {ac}" for a, p, m, ac in g["bilesenler"])
    zayif = sorted(g["bilesenler"], key=lambda b: b[1] / b[2])[:2]
    oneriler = "\n".join(f"- **{a}** ({_ondalik(p)}/{m}): {ONERI[a]}" for a, p, m, _ in zayif)
    buyume = "—" if g["buyume"] is None else ("+" if g["buyume"] > 0 else "−") + _yuzde(abs(g["buyume"]))
    metin = (f"Finansal sağlık puanınız **{g['puan']} / 100 ({g['etiket']})**.\n\n{bilesenler}\n\n"
             f"**Göstergeler (son {g['ay_sayisi']} ay):** net marj {_yuzde(g['net_marj'])}, gelir büyümesi "
             f"{buyume}, personel gider oranı {_yuzde(g['personel_orani'])}, vergi yükü {_yuzde(g['vergi_orani'])}, "
             f"zamanında ödeme {_yuzde(g['zamaninda_oran'])}, birikmiş nakit {tl(g['birikmis'])} "
             f"({_ondalik(g['karsilama_ay'])} aylık gider).\n\n**Puanı en çok düşüren iki alan:**\n{oneriler}\n\n"
             "Bu puan kayıtlarınızdan kurallarla hesaplanan bir demo göstergedir, resmî bir derecelendirme değildir. "
             "Ayrıntılar panelin **Finansal sağlık** sekmesinde.")
    return {"cevap": metin, "kaynaklar": ["analiz: finansal sağlık"], "satirlar": [],
            "yontem": "analiz"}


def cari_cevabi(firma_id, soru, tur="musteri"):
    from app.analiz import cari_ekstre, cari_ozet
    from app.kayit import tarih_tr, tl
    kod = 58 if tur == "satici" else 10
    ad = "satıcı" if kod == 58 else "müşteri"
    s = _kucuk(soru)
    kelimeler = set(re.findall(r"[a-zçğıöşü]+", s))

    def adi_geciyor(c):  # ilk kelimesi (4+ harf) soruda geçiyor mu: "Ege Otel" -> "ege" kısa, "otel" ikinci kelime
        parca = [k for k in re.findall(r"[a-zçğıöşü]+", _kucuk(c["karsi_taraf"])) if len(k) > 3]
        return bool(parca) and parca[0] in kelimeler
    # Soruda bir carinin adı geçiyorsa o carinin ekstresi; müşteri listesinde yoksa satıcılarda da aranır
    bulunan = None
    for k in ((kod, 58 if kod == 10 else 10)):
        bulunan = next((c for c in cari_ozet(firma_id, k) if adi_geciyor(c)), None)
        if bulunan:
            kod, ad = k, ("satıcı" if k == 58 else "müşteri")
            break
    tum = cari_ozet(firma_id, kod)
    if not tum:
        return {"cevap": f"Kayıtlarınızda {ad} hareketi yok.", "kaynaklar": [], "satirlar": [], "yontem": "analiz"}
    if bulunan:
        e = cari_ekstre(firma_id, bulunan["karsi_taraf"])
        son = "\n".join(f"- {tarih_tr(x['tarih'])} · {x['islem']} · {tl(x['tutar'])}" for x in e[-3:])
        metin = (f"**{bulunan['karsi_taraf']}** ile {bulunan['adet']} işlem, toplam **{tl(bulunan['toplam'])}** "
                 f"(tüm {ad} hareketleri içindeki payı {_yuzde(bulunan['pay'])}). Ortalama fatura {tl(bulunan['ortalama'])}; ilk işlem "
                 f"{tarih_tr(bulunan['ilk'])}, son işlem {tarih_tr(bulunan['son'])}.\n\nSon işlemler:\n{son}\n\n"
                 "Tam ekstre panelin **Cari hesaplar** sekmesinde.")
        return {"cevap": metin, "kaynaklar": [x["kaynak"] for x in e], "satirlar": e, "yontem": "analiz"}
    son6 = not re.search(r"tüm|bütün|toplam|bu yıl|hepsi|şimdiye kadar", s)
    liste = cari_ozet(firma_id, kod, 6) if son6 else tum
    donem = "son 6 ayda" if son6 else "tüm kayıtlarda"
    satirlar = "\n".join(f"{i}. **{c['karsi_taraf']}** — {tl(c['toplam'])} ({_yuzde(c['pay'])}, {c['adet']} fatura)"
                         for i, c in enumerate(liste, 1))
    ilk = liste[0]
    metin = f"{donem.capitalize()} {ad} bazında dağılım:\n\n{satirlar}\n\n" \
            f"En büyük {ad}: **{ilk['karsi_taraf']}** ({_yuzde(ilk['pay'])})."
    if kod == 10 and ilk["pay"] >= 0.35:
        metin += " Satışların bu kadarının tek müşteriden gelmesi tahsilat riskini artırır."
    metin += "\n\nAyrıntılar ve cari ekstre panelin **Cari hesaplar** sekmesinde."
    return {"cevap": metin, "kaynaklar": [f"cari: {c['karsi_taraf']}" for c in liste], "satirlar": liste,
            "yontem": "analiz"}


def senaryo_cevabi(firma_id, soru):
    from app.analiz import senaryo
    from app.kayit import tl
    p = senaryo_parametreleri(soru)
    s = senaryo(firma_id, p["satis"], p["alis"], p["kisi"], p["ay"])
    son = s["aylar"][-1]
    varsayim = []
    if p["satis"]:
        varsayim.append(f"satışlar %{abs(p['satis'])} {'azalır' if p['satis'] < 0 else 'artar'}")
    if p["alis"]:
        varsayim.append(f"satıcı maliyetleri %{abs(p['alis'])} {'azalır' if p['alis'] < 0 else 'artar'}")
    if p["kisi"]:
        varsayim.append(f"{abs(p['kisi'])} kişi {'işe alınır' if p['kisi'] > 0 else 'ayrılır'} "
                        f"({s['calisan']} → {s['calisan'] + p['kisi']} çalışan)")
    if not varsayim:
        return {"cevap": ("Senaryoyu anlayamadım. Örnek: “Satışlar %10 düşerse 6 ay sonra durumum ne olur?”, "
                          "“2 kişi işe alırsam?”, “Satıcı maliyetleri %5 artarsa 1 yıl sonra?”. Panelin **Senaryo** "
                          "sekmesinde kaydırıcılarla da deneyebilirsiniz."),
                "kaynaklar": [], "satirlar": [], "yontem": "analiz"}
    fark = s["fark"]
    aylik0 = sum(r["net_mevcut"] - r["planli"] for r in s["aylar"]) / len(s["aylar"])
    aylik1 = sum(r["net_senaryo"] - r["planli"] for r in s["aylar"]) / len(s["aylar"])
    metin = (f"**Varsayım:** {', '.join(varsayim)}.\n\n"
             f"{p['ay']} ay sonra ({_ay_adi(son['ay'])}) birikmiş nakit:\n"
             f"- Mevcut gidişat: **{_tl(son['kumulatif_mevcut'])}**\n"
             f"- Senaryo: **{_tl(son['kumulatif_senaryo'])}**\n"
             f"- Fark: **{'+' if fark > 0 else ''}{_tl(fark)}**\n\n"
             f"Aylık net (planlı kayıtlar hariç): mevcut {_tl(round(aylik0, 2))}, senaryoda {_tl(round(aylik1, 2))}"
             + (" — senaryoda her ay **eksiye** düşülüyor." if aylik1 < 0 <= aylik0 else ".")
             + f"\n\nBugünkü birikmiş nakit {tl(s['birikmis'])}; taban {', '.join(_ay_adi(a) for a in s['taban_aylar'])} "
               "ortalaması. KDV satışla, SGK ve muhtasar maaşla orantılı değişir. Bu bir tahmindir; panelin "
               "**Senaryo** sekmesinde kaydırıcılarla farklı değerler deneyebilirsiniz.")
    return {"cevap": metin, "kaynaklar": ["analiz: senaryo"], "satirlar": s["aylar"], "yontem": "analiz"}


def uyari_cevabi(firma_id):
    from app.analiz import uyarilar
    etiket = {"kritik": "Acil", "uyari": "Dikkat", "bilgi": "Bilgi", "iyi": "Durum"}
    liste = uyarilar(firma_id)
    metin = "Dikkat etmeniz gerekenler (önem sırasıyla):\n\n" + "\n".join(
        f"- **{etiket[u['seviye']]}: {u['baslik']}** — {u['detay']}" for u in liste)
    return {"cevap": metin, "kaynaklar": ["analiz: uyarılar"], "satirlar": liste, "yontem": "analiz"}


def alacak_cevabi(firma_id, soru):
    """Açık alacaklar ve tahsil performansı (app/alacak.py); rakamlar paneldeki Alacaklar sekmesiyle aynı."""
    from app.alacak import acik_alacaklar, musteri_performansi, ozet
    from app.kayit import tarih_tr
    o, acik = ozet(firma_id), acik_alacaklar(firma_id)
    s = _kucuk(soru)
    # Soruda müşteri adı geçiyorsa yalnız o müşteri ("Moda Butik'ten ne kadar alacağım var?")
    musteriler = {m["musteri"] for m in musteri_performansi(firma_id)}
    adlar = [m for m in musteriler if _kucuk(m.split()[0]) in s and (len(m.split()) == 1 or
                                                                    _kucuk(m.split()[1])[:4] in s)]
    if len(adlar) == 1:
        m = adlar[0]
        mine = [a for a in acik if a["musteri"] == m]
        perf = next(x for x in musteri_performansi(firma_id) if x["musteri"] == m)
        if not mine:
            metin = f"**{m}** müşterisinden tahsil edilmemiş faturanız yok."
        else:
            gec = [a for a in mine if a["gecikme_gun"] > 0]
            metin = (f"**{m}** müşterisinden **{_tl(round(sum(a['tutar'] for a in mine), 2))}** alacağınız var "
                     f"({len(mine)} fatura" + (f", {len(gec)} tanesinin vadesi geçti" if gec else "") + "):\n\n"
                     + "\n".join(f"- {a['id']}: {_tl(a['tutar'])}, vade {tarih_tr(a['vade'])} — "
                                 + (f"{a['gecikme_gun']} gün gecikti" if a["gecikme_gun"] > 0
                                    else f"{-a['gecikme_gun']} gün kaldı") for a in mine))
        if perf["ort_tahsil_gun"] is not None:
            metin += (f"\n\n{m} faturaları ortalama {perf['ort_tahsil_gun']:.0f} günde (vadeden sonra ortalama "
                      f"{perf['ort_gecikme_gun']:.0f} gün) ödüyor.")
        return {"cevap": metin, "kaynaklar": [a["id"] for a in mine] or ["analiz: alacaklar"], "satirlar": mine,
                "yontem": "analiz"}
    ort = "—" if o["ort_tahsil_gun"] is None else f"{o['ort_tahsil_gun']:.0f} gün"
    if re.search(r"kaç gün|ne kadar süre|süre|geç öd|zamanında|ortalama", s):  # tahsil PERFORMANSI sorusu
        mp = [m for m in musteri_performansi(firma_id) if m["ort_tahsil_gun"] is not None]
        mp.sort(key=lambda m: (-m["ort_gecikme_gun"], -m["ort_tahsil_gun"]))
        metin = (f"Müşterileriniz faturayı **ortalama {ort}** içinde ödüyor. Vadesinde ya da önce tahsil edilen "
                 f"fatura oranı: %{(o['zamaninda_oran'] or 0) * 100:.0f}.\n\n"
                 "Müşteri bazında (vadeye göre en geç ödeyen başta):\n" + "\n".join(
                     f"- {m['musteri']}: vadeden sonra ortalama {m['ort_gecikme_gun']:.0f} gün "
                     f"(faturadan tahsile {m['ort_tahsil_gun']:.0f} gün)" + (f" · vadesi geçen {_tl(m['vadesi_gecen'])}"
                                                       if m["vadesi_gecen"] else "") for m in mp))
        kaynaklar = ["analiz: alacaklar"]
    elif re.search(r"vadesi (?:geç|dol)|gecik|geçmiş|geçen|geç kal", s):
        # "Vadesi geçen alacaklarım": panel uyarısıyla aynı rakamla BAŞLA (vadesi geçenler); toplam açık alacak sonra
        gecen = [a for a in acik if a["gecikme_gun"] > 0]
        if gecen:
            metin = (f"Vadesi geçmiş **{len(gecen)} alacağınız** var, toplam **{_tl(o['vadesi_gecen_tutar'])}**:\n\n"
                     + "\n".join(f"- **{a['musteri']}** · {a['id']}: {_tl(a['tutar'])}, vade {tarih_tr(a['vade'])} "
                                  f"— {a['gecikme_gun']} gün gecikti" for a in gecen)
                     + "\n\nGeciken müşterileri arayıp ödeme tarihi almanızı öneririm.")
        else:
            metin = "Vadesi geçmiş alacağınız yok."
        bekleyen = [a for a in acik if a["gecikme_gun"] <= 0]
        if bekleyen:
            metin += (f"\n\nVadesi henüz gelmemiş {len(bekleyen)} fatura daha var "
                      f"({_tl(round(sum(a['tutar'] for a in bekleyen), 2))}):\n\n"
                      + "\n".join(f"- {a['musteri']} · {a['id']}: {_tl(a['tutar'])}, vade {tarih_tr(a['vade'])} "
                                  f"({-a['gecikme_gun']} gün kaldı)" for a in sorted(bekleyen, key=lambda a: a['vade']))
                      + f"\n\nTahsil edilmemiş toplam alacak (vadesi geçen + gelmeyen): {_tl(o['acik_tutar'])}.")
        metin += " Ayrıntı: panelin **Alacaklar** sekmesi."
        kaynaklar = [a["id"] for a in acik] or ["analiz: alacaklar"]
    else:
        gecen = [a for a in acik if a["gecikme_gun"] > 0]
        metin = (f"Tahsil edilmemiş **{o['acik_adet']} satış faturanız** var, toplam **{_tl(o['acik_tutar'])}**."
                 if acik else "Tahsil edilmemiş satış faturanız yok.")
        if gecen:
            metin += (f" Bunların {len(gecen)} tanesinin vadesi geçti ({_tl(o['vadesi_gecen_tutar'])}):\n\n"
                      + "\n".join(f"- **{a['musteri']}** · {a['id']}: {_tl(a['tutar'])}, vade {tarih_tr(a['vade'])} "
                                  f"— {a['gecikme_gun']} gün gecikti" for a in gecen)
                      + "\n\nGeciken müşterileri arayıp ödeme tarihi almanızı öneririm.")
        elif acik:
            metin += " Vadesi geçen alacak yok."
        bekleyen = [a for a in acik if a["gecikme_gun"] <= 0]
        if bekleyen:
            metin += (f"\n\nVadesi gelmemiş {len(bekleyen)} fatura ({_tl(round(sum(a['tutar'] for a in bekleyen), 2))}):\n\n"
                      + "\n".join(f"- {a['musteri']} · {a['id']}: {_tl(a['tutar'])}, vade {tarih_tr(a['vade'])} "
                                  f"({-a['gecikme_gun']} gün kaldı)" for a in sorted(bekleyen, key=lambda a: a['vade'])))
        if acik:
            metin += (f"\n\nMüşterileriniz ortalama {ort} içinde ödüyor." if o["ort_tahsil_gun"] is not None else "\n")
            metin += " Ayrıntı: panelin **Alacaklar** sekmesi."
        kaynaklar = [a["id"] for a in acik] or ["analiz: alacaklar"]
    return {"cevap": metin, "kaynaklar": kaynaklar, "satirlar": acik, "yontem": "analiz"}


def _soru_yili(s):
    from app import db
    yil = int(db.BUGUN[:4])
    m = re.search(r"\b(20\d{2})\b", s)
    if m:
        return m.group(1)
    if re.search(r"geçen (?:yıl|sene)|önceki (?:yıl|sene)|bir önceki yıl", s):
        return str(yil - 1)
    return str(yil)


def stok_cevabi(firma_id):
    """Stok kaydı YOK: tahmin yürütülmez. Kayıtlarda stokla ilgili tek bilgi alış faturalarıdır."""
    from app import db
    from app.kayit import tarih_tr
    con = db.baglan()
    try:
        alis = [dict(r) for r in con.execute(
            "SELECT id, karsi_taraf, tarih, tutar_tl FROM faturalar WHERE firma_id = ? AND tip = 'Alış' AND tarih <= ? "
            "AND tarih LIKE ? ORDER BY tarih", (firma_id, db.BUGUN, db.BUGUN[:4] + "-%"))]
    finally:
        con.close()
    metin = ("Stok (envanter) kayıtlarınız Paynora'da tutulmuyor: ürün miktarı, giriş-çıkış ya da sayım bilgisi yok. "
             "Bu yüzden elinizdeki ya da yıl sonunda kalacak stoğu hesaplayamam; tahmin de yürütmüyorum.")
    if alis:
        son = alis[-1]
        metin += (f"\n\nKayıtlarda stokla ilgili tek bilgi alış faturalarınız: bu yıl **{len(alis)} alış faturası**, "
                  f"toplam **{_tl(round(sum(a['tutar_tl'] for a in alis), 2))}** (son alış {tarih_tr(son['tarih'])}, "
                  f"{son['karsi_taraf']}, {_tl(son['tutar_tl'])}). Ne kadarının satıldığı kayıtlarda yok.")
    metin += ("\n\nYıl sonu stok sayımı ve değerlemesi için muhasebecinize danışabilirsiniz; isterseniz "
              "“Muhasebecimle görüşme talebi oluştur” yazabilirsiniz.")
    return {"cevap": metin, "kaynaklar": [a["id"] for a in alis[-3:]], "satirlar": [], "yontem": "analiz"}


def _eksi(x):
    return _tl(-x) if x else _tl(0)


def kar_zarar_cevabi(firma_id, soru):
    from app import db
    from app.analiz import kar_zarar
    from app.kayit import donem_tr, tl
    s = _kucuk(soru)
    ay = _ay_var(s)
    bilanco = re.search(r"bilan|blan", s)
    yil = ay[:4] if ay else _soru_yili(s)
    k = kar_zarar(firma_id, yil)
    if not k["aylar"]:
        return {"cevap": f"{yil} yılı için satış, alış ya da bordro kaydınız yok; kâr-zarar hesaplanamadı.",
                "kaynaklar": [], "satirlar": [], "yontem": "analiz"}
    kaynaklar = [f"analiz: kâr-zarar {yil}"]
    if ay:  # tek ay
        m = k["aylar"].get(ay)
        if not m and ay >= db.BUGUN[:7]:
            m = {"satis": 0.0, "satis_adet": 0, "alis": 0.0, "personel": 0.0, "diger": 0.0, "isveren_tahmini": False}
        if not m:
            return {"cevap": f"{donem_tr(ay)} için satış, alış ya da bordro kaydınız yok; kâr-zarar hesaplanamadı.",
                    "kaynaklar": [], "satirlar": [], "yontem": "analiz"}
        if ay >= db.BUGUN[:7] and not m["satis"]:  # biten ay değil, satış da yok: "zarar" demek yanıltır
            gecen = max((a for a in k["aylar"] if a < db.BUGUN[:7]), default=None)
            metin = (f"{donem_tr(ay)} henüz bitmedi ve bu ay için satış faturası kesilmemiş; şu an kâr-zarar "
                     "hesaplamak yanıltıcı olur.")
            if gecen:
                g = k["aylar"][gecen]
                gnet = round(g["satis"] - g["alis"] - g["personel"] - g["diger"], 2)
                metin += (f" Son tamamlanan ay **{donem_tr(gecen)}**: satışlar {tl(g['satis'])}, vergi öncesi "
                          f"**{'kâr' if gnet >= 0 else 'zarar'} {_tl(gnet)}**.")
            if k["yil_sonu"]:
                metin += (f"\n\n{yil} yılı bugüne kadar vergi öncesi {_tl(k['gercek']['net'])}; yıl sonu tahmini "
                          f"{_tl(k['yil_sonu']['net'])}. Ayrıntı için “Bu yıl kâr zarar durumum” diye sorabilirsiniz.")
            return {"cevap": metin, "kaynaklar": kaynaklar, "satirlar": [m], "yontem": "analiz"}
        net = round(m["satis"] - m["alis"] - m["personel"] - m["diger"], 2)
        metin = (f"**{donem_tr(ay)} kâr-zarar özeti**" + (" (ay henüz bitmedi, bugüne kadar)" if ay >= db.BUGUN[:7] else "")
                 + f":\n\n- Satışlar ({m['satis_adet']} fatura): {tl(m['satis'])}\n- Alışlar (satıcı faturaları): "
                 f"{_eksi(m['alis'])}\n- Personel (brüt ücret + işveren SGK): {_eksi(m['personel'])}\n"
                 + (f"- Diğer giderler (eklediğiniz planlı ödemeler): {_eksi(m['diger'])}\n" if m["diger"] else "")
                 + f"- **Vergi öncesi {'kâr' if net >= 0 else 'zarar'}: {_tl(net)}**"
                 + (f" (net marj {_yuzde(net / m['satis'])})" if m["satis"] else "")
                 + ("\n\n_Bu ayın SGK tahakkuku henüz oluşmadığından işveren payı önceki ayların oranıyla tahmin "
                    "edildi._" if m["isveren_tahmini"] else ""))
        return {"cevap": metin + _KAR_NOTU, "kaynaklar": kaynaklar, "satirlar": [m], "yontem": "analiz"}
    g, y = k["gercek"], k["yil_sonu"]
    bas = donem_tr(k["ilk_ay"])
    if y:
        satirlar = [("Satışlar", g["satis"], y["satis"]), ("Alışlar (satıcı faturaları)", -g["alis"], -y["alis"]),
                    ("Personel (brüt ücret + işveren SGK)", -g["personel"], -y["personel"]),
                    ("Diğer giderler (eklediğiniz planlı ödemeler)", -g["diger"], -y["diger"])]
        tablo = ("| Kalem | Bugüne kadar | Yıl sonu tahmini |\n|---|---:|---:|\n"
                 + "\n".join(f"| {a} | {_tl(b)} | {_tl(c)} |" for a, b, c in satirlar)
                 + f"\n| **Vergi öncesi {'kâr' if y['net'] >= 0 else 'zarar'}** | **{_tl(g['net'])}** | **{_tl(y['net'])}** |")
        ozet = (f"{yil} yılında bugüne kadar vergi öncesi **{'kâr' if g['net'] >= 0 else 'zarar'}: {_tl(g['net'])}**"
                + (f" (net marj {_yuzde(g['net'] / g['satis'])})" if g["satis"] else "")
                + f". Yıl sonu tahmini: **{_tl(y['net'])}**.")
        taban = ", ".join(donem_tr(a).split()[0] for a in k["taban_aylar"])
        notlar = [f"Tahmin: yılın kalan günleri için satış, alış ve personel {taban} aylarının ortalamasıyla; yılın "
                  "kalanına eklediğiniz planlı ödemeler diğer giderlere eklendi."]
        if k["planli_gelir_kalan"]:
            notlar.append(f"Eklediğiniz planlı tahsilatlar ({tl(k['planli_gelir_kalan'])}) kâra eklenmedi: nakit "
                          "girişidir; satış faturası kesildiğinde satışlara yansır.")
    else:
        tablo = (f"- Satışlar: {tl(g['satis'])}\n- Alışlar (satıcı faturaları): {_eksi(g['alis'])}\n"
                 f"- Personel (brüt ücret + işveren SGK): {_eksi(g['personel'])}\n"
                 f"- Diğer giderler (eklediğiniz planlı ödemeler): {_eksi(g['diger'])}\n"
                 f"- **Vergi öncesi {'kâr' if g['net'] >= 0 else 'zarar'}: {_tl(g['net'])}**")
        ozet = f"{yil} yılı kâr-zarar özeti:"
        notlar = []
    personel_ilk = next((a for a, m in k["aylar"].items() if m["personel"]), None)
    if personel_ilk and personel_ilk > k["ilk_ay"]:
        notlar.append(f"Satış kayıtları {bas}, bordro kayıtları {donem_tr(personel_ilk)} ayından başlıyor; önceki "
                      "aylarda personel gideri olmadığından kâr olduğundan yüksek görünebilir.")
    if k["isveren_tahmini"]:
        notlar.append("SGK tahakkuku henüz oluşmamış bordro dönemlerinde işveren payı önceki ayların oranıyla tahmin "
                      "edildi.")
    if k["gecici_vergi"]:
        notlar.append(f"Bu yıl tahakkuk eden geçici vergi {tl(k['gecici_vergi'])}: yıl sonu vergisinden mahsup "
                      "edilen peşin ödemedir, tabloda gider sayılmadı. KDV de gelir ya da gider değildir.")
    baslangic = "" if personel_ilk and personel_ilk > k["ilk_ay"] else f"Kayıtlar {bas} ayından başlıyor; "
    metin = (f"{ozet}\n\n{tablo}\n\n_{baslangic}Tutarlar fatura ve bordro dönemine göre (tahsilat gününe göre "
             "değil)._")
    if notlar:
        metin += "\n\n**Notlar**\n" + "\n".join(f"- {n}" for n in notlar)
    if bilanco:
        metin += "\n\n" + _bilanco_metni(firma_id, g["net"])
        kaynaklar.append("analiz: alacaklar")
    return {"cevap": metin + _KAR_NOTU, "kaynaklar": kaynaklar, "satirlar": list(k["aylar"].values()),
            "yontem": "analiz"}


_KAR_NOTU = ("\n\nBu, kayıtlarınızdan hesaplanan bir yönetim özetidir; stok değişimi, amortisman ve kaydı olmayan "
             "giderler dahil değildir. Resmî gelir tablosu için muhasebecinize danışabilirsiniz.")


def _bilanco_metni(firma_id, donem_kari):
    from app.alacak import ozet
    from app.db import yukumlulukler
    o = ozet(firma_id)
    borc = [x for x in yukumlulukler(firma_id) if x["durum"] != "Ödendi"]
    gec = [x for x in borc if x["durum"] == "Gecikti"]
    return ("**Bilanço:** Tam bilanço çıkaramam: kasa/banka bakiyesi, stok, demirbaş, kredi ve sermaye kayıtları "
            "sistemde yok. Kayıtlardan çıkarılabilen kalemler:\n"
            f"- Ticari alacaklar (tahsil edilmemiş {o['acik_adet']} satış faturası): {_tl(o['acik_tutar'])}"
            + (f", vadesi geçen {_tl(o['vadesi_gecen_tutar'])}" if o["vadesi_gecen_tutar"] else "") + "\n"
            f"- Ödenmemiş vergi ve prim borçları ({len(borc)} kayıt): {_tl(round(sum(x['tutar_tl'] for x in borc), 2))}"
            + (f", gecikmiş {_tl(round(sum(x['tutar_tl'] for x in gec), 2))}" if gec else "") + "\n"
            f"- Dönem kârı (bugüne kadar, vergi öncesi): {_tl(donem_kari)}")


def ciro_ay_cevabi(firma_id, ay=None):
    """Bu ayın ya da gelecek bir ayın cirosu: bu ay için bugüne kadar kesilen satış faturaları + ay sonu tahmini;
    gelecek ay için yalnız tahmin. Tahmin = son 3 tamamlanmış ayın satış ortalaması (kâr-zarar ile aynı taban).
    Planlı tahsilatlar ciro değildir (tahsilattır), eklenmez. Rakamlar kodla."""
    from app import db
    from app.analiz import kar_zarar
    from app.kayit import donem_tr, tarih_tr, tl
    ay = ay or db.BUGUN[:7]
    k = kar_zarar(firma_id, db.BUGUN[:4])
    taban = [a for a in k["taban_aylar"] if a in k["aylar"]]
    ort = round(sum(k["aylar"][a]["satis"] for a in taban) / len(taban), 2) if taban else None
    taban_adi = f"{donem_tr(taban[0]).split()[0]}–{donem_tr(taban[-1])}" if taban else ""
    if ay == db.BUGUN[:7]:
        m = k["aylar"].get(ay, {"satis": 0, "satis_adet": 0})
        metin = (f"**{donem_tr(ay)} cirosu** (satış faturaları, bugüne kadar — {tarih_tr(db.BUGUN)}): "
                 f"**{tl(m['satis'])}** ({m['satis_adet']} fatura)."
                 if m["satis_adet"] else
                 f"**{donem_tr(ay)}** içinde bugüne kadar ({tarih_tr(db.BUGUN)}) satış faturası kesilmemiş.")
        if ort is not None:
            metin += (f"\n\nAy sonu tahmini: yaklaşık **{tl(max(ort, m['satis']))}** "
                      f"(son 3 tamamlanmış ayın ortalaması, {taban_adi}: {tl(ort)}).")
    else:
        if ort is None:
            return {"cevap": "Tahmin için yeterli satış geçmişi yok.", "kaynaklar": [], "satirlar": [],
                    "yontem": "analiz"}
        metin = (f"**{donem_tr(ay)} ciro tahmini:** yaklaşık **{tl(ort)}** "
                 f"(son 3 tamamlanmış ayın satış ortalaması, {taban_adi}).")
    if ort is not None:
        metin += ("\n\n_Bu bir tahmindir: satış faturaları kesildikçe kesinleşir. Planlı tahsilatlar ciroya "
                  "eklenmez; bu ay beklenen paralar için “bu ay kimden para gelecek?” diye sorabilirsiniz._")
    return {"cevap": metin, "kaynaklar": [f"analiz: ciro {ay}"] + [f"analiz: ciro {a}" for a in taban],
            "satirlar": [], "yontem": "analiz"}


def ciro_cevabi(firma_id, soru):
    from app import db
    from app.analiz import kar_zarar
    from app.kayit import donem_tr, tl
    s = _kucuk(soru)
    yil = _soru_yili(s)
    k = kar_zarar(firma_id, yil)
    aylar = {a: m for a, m in k["aylar"].items() if m["satis_adet"]}
    if not aylar:
        return {"cevap": f"{yil} yılında kesilmiş satış faturanız kayıtlarda yok.", "kaynaklar": [], "satirlar": [],
                "yontem": "analiz"}
    toplam, adet = k["gercek"]["satis"], sum(m["satis_adet"] for m in aylar.values())
    tam = {a: m for a, m in aylar.items() if a < db.BUGUN[:7]}  # ortalamaya yalnız biten aylar
    ort = sum(m["satis"] for m in tam.values()) / len(tam) if tam else None
    liste = "\n".join(f"- {donem_tr(a)}: {tl(m['satis'])} ({m['satis_adet']} fatura)" for a, m in aylar.items())
    metin = (f"{yil} cirosu (satış faturaları, fatura tarihine göre), ay ay:\n\n{liste}\n\n"
             f"**Toplam: {tl(toplam)}** ({adet} fatura)")
    if ort is not None:
        en_y = max(tam, key=lambda a: tam[a]["satis"])
        en_d = min(tam, key=lambda a: tam[a]["satis"])
        metin += (f". Aylık ortalama **{tl(round(ort, 2))}** ({len(tam)} tamamlanmış ay); en yüksek "
                  f"{donem_tr(en_y)}, en düşük {donem_tr(en_d)}.")
    tam_liste = sorted(tam)
    if len(tam_liste) >= 6:
        son3, onc3 = tam_liste[-3:], tam_liste[-6:-3]
        a, b = sum(tam[x]["satis"] for x in son3), sum(tam[x]["satis"] for x in onc3)
        if b:
            fark = (a - b) / b

            def ad(xs):
                return f"{donem_tr(xs[0]).split()[0]}–{donem_tr(xs[-1]).split()[0]}"
            metin += (f"\n\nEğilim: son 3 ay ({ad(son3)}) {tl(round(a, 2))}, önceki 3 ay ({ad(onc3)}) {tl(round(b, 2))} — "
                      + (f"**%{abs(fark) * 100:.0f} artış**." if fark > 0.005 else
                         f"**%{abs(fark) * 100:.0f} düşüş**." if fark < -0.005 else "aynı seviyede."))
    if yil == db.BUGUN[:4] and db.BUGUN[:7] not in aylar:
        metin += f"\n\n{donem_tr(db.BUGUN[:7])} için henüz satış faturası kesilmemiş."
    if k["yil_sonu"] and re.search(r"yıl sonu|sene sonu|tahmin|olur|olacak|beklen", s):
        metin += (f"\n\nYıl sonu tahmini: **{tl(k['yil_sonu']['satis'])}** (kalan günler "
                  f"{', '.join(donem_tr(a).split()[0] for a in k['taban_aylar'])} aylarının ortalamasıyla).")
    metin += " Müşteri bazında dağılım panelin **Cariler** sekmesinde."
    return {"cevap": metin, "kaynaklar": [f"analiz: ciro {yil}"], "satirlar": list(aylar.values()), "yontem": "analiz"}


def tahsil_edilen_cevabi(firma_id, soru):
    """Ödemesi alınmış (tahsil edilmiş) satış faturaları. 'Ödemesi yapılan/ödenmiş faturalar' belirsizdir (bizim
    ödediğimiz alış faturaları da olabilir): satış ve tahsil açıkça geçmiyorsa alış faturaları da gösterilir."""
    from app import db
    from app.kayit import tarih_tr, tl
    s = _kucuk(soru)
    con = db.baglan()
    try:
        tahsil = [dict(r) for r in con.execute(
            "SELECT id, karsi_taraf, tarih, vade_tarihi, odeme_tarihi, tutar_tl FROM faturalar WHERE firma_id = ? "
            "AND tip = 'Satış' AND odeme_tarihi IS NOT NULL AND odeme_tarihi <= ? ORDER BY odeme_tarihi DESC",
            (firma_id, db.BUGUN))]
        alis = [dict(r) for r in con.execute(
            "SELECT id, karsi_taraf, tarih, tutar_tl FROM faturalar WHERE firma_id = ? AND tip = 'Alış' AND tarih <= ? "
            "ORDER BY tarih DESC", (firma_id, db.BUGUN))]
    finally:
        con.close()
    if not tahsil:
        metin = "Ödemesi alınmış (tahsil edilmiş) satış faturanız kayıtlarda yok."
    else:
        def gun(f):
            if not f["vade_tarihi"]:
                return ""
            from datetime import date
            fark = (date.fromisoformat(f["odeme_tarihi"]) - date.fromisoformat(f["vade_tarihi"])).days
            return f" — vadeden {fark} gün sonra" if fark > 0 else " — vadesinde"
        n = 10
        metin = (f"Ödemesi alınmış (tahsil edilmiş) **{len(tahsil)} satış faturanız** var, toplam "
                 f"**{tl(round(sum(f['tutar_tl'] for f in tahsil), 2))}**. "
                 + ("En son tahsil edilenler:" if len(tahsil) > n else "Tahsil gününe göre:") + "\n\n"
                 + "\n".join(f"- {tarih_tr(f['odeme_tarihi'])} · **{f['karsi_taraf']}** · {f['id']}: {tl(f['tutar_tl'])} "
                             f"(fatura {tarih_tr(f['tarih'])}{gun(f)})" for f in tahsil[:n])
                 + (f"\n\n… ve {len(tahsil) - n} fatura daha. Ay ay görmek için örneğin “Kasımda tahsil edilen "
                    "faturalar” diye sorabilirsiniz." if len(tahsil) > n else ""))
    if alis and not re.search(r"satış|tahsil|alınan|alınmış|gelen|gelmiş|müşteri", s):
        metin += (f"\n\nSatıcılardan aldığınız **{len(alis)} alış faturası** da kayıtlarda fatura tarihinde ödenmiş "
                  f"sayılır, toplam {tl(round(sum(a['tutar_tl'] for a in alis), 2))}.")
    metin += " Tahsil edilmemiş faturalar için panelin **Alacaklar** sekmesine bakabilirsiniz."
    return {"cevap": metin, "kaynaklar": [f["id"] for f in tahsil[:10]] or ["analiz: alacaklar"],
            "satirlar": tahsil, "yontem": "analiz"}


def kayit_disi_cevabi(firma_id, soru):
    """Kasa / banka bakiyesi ve banka kredileri kayıtlarda yok: rakam UYDURULMAZ. Kredi sorusunda kullanıcının
    eklediği planlı kredi/taksit kayıtları varsa onlar gösterilir."""
    from app import db
    from app.kayit import satir_metni
    s = _kucuk(soru)
    if re.search(KREDI, s) or re.search(r"\bkredi", s):
        planli = [r for r in db.planli_islemler(firma_id) if re.search(r"kredi|taksit", _kucuk(r["aciklama"]))]
        gelecek = [r for r in planli if r["tarih"] >= db.BUGUN] or planli[-1:]
        if gelecek:
            metin = ("Eklediğiniz planlı kayıtlarda kredi taksiti var:\n\n" + "\n".join(satir_metni(r) for r in gelecek)
                     + "\n\n_Banka kredi bakiyeniz (kalan anapara) Paynora'da tutulmuyor; yalnızca eklediğiniz taksitler görünür._")
            return {"cevap": metin, "kaynaklar": [f"plan#{r['id']}" for r in gelecek], "satirlar": gelecek,
                    "yontem": "analiz"}
        return {"cevap": "Planlı kayıtlarınızda kredi taksiti yok. Banka kredileri Paynora'da tutulmuyor; yalnızca sizin "
                         "eklediğiniz planlı ödemeler görünür. Bir taksiti takip etmek isterseniz planlı ödeme olarak "
                         "ekleyebilirsiniz.", "kaynaklar": [], "satirlar": [], "yontem": "analiz"}
    con = db.baglan()
    try:
        alacak = con.execute("SELECT COALESCE(SUM(tutar_tl),0) FROM faturalar WHERE firma_id = ? AND tip = 'Satış' "
                             "AND tarih <= ? AND (odeme_tarihi IS NULL OR odeme_tarihi > ?)",
                             (firma_id, db.BUGUN, db.BUGUN)).fetchone()[0]
        borc = con.execute("SELECT COALESCE(SUM(tutar_tl),0) FROM yukumlulukler WHERE firma_id = ? AND durum != 'Ödendi'",
                           (firma_id,)).fetchone()[0]
    finally:
        con.close()
    metin = ("Kasa ve banka bakiyeleriniz Paynora'da tutulmuyor (banka hesap hareketleri kayıtlarda yok); bu yüzden "
             "şu an ne kadar paranız olduğunu söyleyemem, tahmin de yürütmüyorum.\n\nKayıtlardaki ilgili bilgiler:\n"
             f"- Tahsil edilmemiş satış faturaları (alacak): {_tl(round(alacak, 2))}\n"
             f"- Ödenmemiş vergi ve prim yükümlülükleri: {_tl(round(borc, 2))}\n\n"
             "Güncel bakiye için banka hesap özetinize bakabilir ya da muhasebecinize danışabilirsiniz.")
    return {"cevap": metin, "kaynaklar": ["analiz: alacaklar", "analiz: ödenmemiş yükümlülükler"], "satirlar": [],
            "yontem": "analiz"}


def alis_cevabi(firma_id, soru):
    """Yıl içindeki alış faturaları: ay ay toplam, genel toplam ve en çok alım yapılan satıcılar."""
    from app import db
    from app.kayit import donem_tr
    s = _kucuk(soru)
    yil = _soru_yili(s)
    con = db.baglan()
    try:
        aylar = [dict(r) for r in con.execute(
            "SELECT substr(tarih,1,7) ay, SUM(tutar_tl) t, COUNT(*) n FROM faturalar WHERE firma_id = ? AND tip = 'Alış' "
            "AND tarih LIKE ? AND tarih <= ? GROUP BY 1 ORDER BY 1", (firma_id, f"{yil}-%", db.BUGUN))]
        satici = [dict(r) for r in con.execute(
            "SELECT karsi_taraf, SUM(tutar_tl) t, COUNT(*) n FROM faturalar WHERE firma_id = ? AND tip = 'Alış' "
            "AND tarih LIKE ? AND tarih <= ? GROUP BY 1 ORDER BY 2 DESC LIMIT 3", (firma_id, f"{yil}-%", db.BUGUN))]
    finally:
        con.close()
    if not aylar:
        return {"cevap": f"{yil} yılında alış faturanız kayıtlarda yok.", "kaynaklar": [], "satirlar": [],
                "yontem": "analiz"}
    toplam, adet = round(sum(a["t"] for a in aylar), 2), sum(a["n"] for a in aylar)
    liste = "\n".join(f"- {donem_tr(a['ay'])}: {_tl(round(a['t'], 2))} ({a['n']} fatura)" for a in aylar)
    en = "\n".join(f"- {x['karsi_taraf']}: {_tl(round(x['t'], 2))} ({x['n']} fatura)" for x in satici)
    metin = (f"{yil} alış faturalarınız (fatura tarihine göre), ay ay:\n\n{liste}\n\n"
             f"**Toplam: {_tl(toplam)}** ({adet} fatura)\n\nEn çok alım yaptığınız satıcılar:\n{en}\n\n"
             "Satıcı bazında ayrıntı panelin **Cari hesaplar** sekmesinde.")
    return {"cevap": metin, "kaynaklar": [f"analiz: alış {yil}"], "satirlar": aylar, "yontem": "analiz"}


def analiz_cevabi(soru, firma_id, sorgu, parametreler):
    if sorgu == "kayit_disi":
        return kayit_disi_cevabi(firma_id, soru)
    if sorgu == "alis":
        return alis_cevabi(firma_id, soru)
    if sorgu == "stok":
        return stok_cevabi(firma_id)
    if sorgu == "kar_zarar":
        return kar_zarar_cevabi(firma_id, soru)
    if sorgu == "ciro":
        return ciro_cevabi(firma_id, soru)
    if sorgu == "ciro_ay":
        return ciro_ay_cevabi(firma_id, *(parametreler or [None]))
    if sorgu == "tahsil_edilen":
        return tahsil_edilen_cevabi(firma_id, soru)
    if sorgu == "alacak":
        return alacak_cevabi(firma_id, soru)
    if sorgu == "saglik":
        return saglik_cevabi(firma_id)
    if sorgu == "cari":
        return cari_cevabi(firma_id, soru, *(parametreler or ["musteri"]))
    if sorgu == "senaryo":
        return senaryo_cevabi(firma_id, soru)
    return uyari_cevabi(firma_id)
