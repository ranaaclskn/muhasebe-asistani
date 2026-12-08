"""Sunum provası (8 Ara 2026): 9 Aralık'ta Demo Tekstil'in ne gelecek tarihli vergi kaydı ne de planlı ödemesi
vardı; "Sıradaki ödememiz nedir?" -> "Bu bilgi kayıtlarınızda yok" diyordu. Artık yasal takvimdeki son günler +
tahmin söylenir, gecikmiş borç en başta hatırlatılır. Tarihi geçmiş bu ayki planlı kayıt da "yok" diye gizlenmez."""
import pytest

from app import kayit

BUGUN = "2026-12-09"
GECIKMIS = {"id": 7, "tur": "SGK primi", "donem": "2026-09", "tutar_tl": 21306.57,
            "son_odeme_tarihi": "2026-11-02", "durum": "Gecikti"}
GECMIS = {"KDV": [14000.0, 15000.0, 14119.33], "Muhtasar": [6800.0, 6900.0, 6839.2], "SGK primi": [21000.0, 21500.0, 21291.28]}
KIRA = {"id": 3, "yon": "Gider", "tarih": "2026-12-06", "tutar_tl": 15500.0, "aciklama": "Atölye kirası (Aralık)",
        "karsi_taraf": "Çarşı İş Hanı"}


@pytest.fixture
def bos_kayitlar(monkeypatch):
    def calistir(sorgu, firma_id, *p):
        if sorgu == "gecikmis":
            return [GECIKMIS]
        if sorgu == "donem_gecmisi":
            return [{"tutar_tl": t} for t in GECMIS[p[0]]]
        return []  # gelecek tarihli ödenmemiş kayıt / planlı ödeme yok
    monkeypatch.setattr(kayit, "BUGUN", BUGUN)
    monkeypatch.setattr(kayit, "calistir", calistir)
    monkeypatch.setattr(kayit, "planli_islemler", lambda firma_id: [KIRA])


def test_siradaki_odeme_yasal_takvimden(bos_kayitlar):
    c = kayit.cevapla_kayit("Sıradaki ödememiz nedir?", "F003", {"sorgu": "en_yakin", "parametreler": []})["cevap"]
    assert "kayıtlarınızda yok" not in c
    assert "28.12.2026" in c and "KDV" in c and "14.373,11 TL" in c  # 26 Aralık Cumartesi: muhtasar da 28'ine kayar
    assert "21.306,57 TL" in c and "gecikmiş" in c


def test_yaklasan_odemeler_uc_tur(bos_kayitlar):
    c = kayit.cevapla_kayit("Yaklaşan ödemelerimiz neler?", "F003",
                            {"sorgu": "yaklasanlar", "parametreler": []})["cevap"]
    assert all(t in c for t in ("KDV", "Muhtasar", "SGK primi", "31.12.2026"))


def test_planli_odeme_yoksa_bu_ayin_gecmisini_soyler(bos_kayitlar):
    c = kayit.cevapla_kayit("planlı ödemelerimiz neler", "F003",
                            {"sorgu": "planli_odemeler", "parametreler": []})["cevap"]
    assert "Bugünden sonra eklediğiniz planlı ödeme yok" in c
    assert "15.500,00 TL" in c and "tarihi geçti" in c
