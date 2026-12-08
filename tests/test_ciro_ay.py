"""Sunum provası (8 Ara 2026): "bu ayki ciromuz ne kadar tahminii" VERGİ tahminine gidiyordu. Bu ay / gelecek ay
cirosu artık ciro_ay: bu ay için bugüne kadarki satış faturaları + ay sonu tahmini, gelecek ay için tahmin
(son 3 tamamlanmış ayın satış ortalaması). Geçmiş ay ve koşullu sorular eski yollarında kalır."""
import pytest

from app import db
from app.analiz import kar_zarar
from app.analiz_sorulari import analiz_cevabi, analiz_kalibi
from app.kayit import tl

BU_AY = db.BUGUN[:7]


def _sonraki(ay):
    y, a = int(ay[:4]), int(ay[5:])
    return f"{y + (a == 12)}-{a % 12 + 1:02d}"


@pytest.mark.parametrize("soru, ay", [
    ("bu ayki ciromuz ne kadar tahminii", BU_AY),
    ("Bu ay ne kadar ciro yaparız?", BU_AY),
    ("bu ayın satış tahmini", BU_AY),
    ("gelecek ay ciromuz ne olur", _sonraki(BU_AY)),
    ("önümüzdeki ay ne kadar satış yaparız", _sonraki(BU_AY)),
])
def test_bu_ve_gelecek_ay_ciro(soru, ay):
    n = analiz_kalibi(soru)
    assert n and n["sorgu"] == "ciro_ay" and n["parametreler"] == [ay]


@pytest.mark.parametrize("soru, beklenen", [
    ("satışlar %20 düşerse ne olur", "senaryo"),
    ("bu ay satışlar %10 düşerse ne olur", "senaryo"),
    ("ciromuz ne kadar", "ciro"),
])
def test_diger_yollar_bozulmadi(soru, beklenen):
    assert analiz_kalibi(soru)["sorgu"] == beklenen


def test_gecmis_ay_ciro_fatura_listesinde_kalir():
    assert analiz_kalibi("ekim cirosu ne kadardı") is None
    assert analiz_kalibi("bu ay ne kadar vergi ödicem") is None


def test_tahmin_son_uc_ay_ortalamasi():
    k = kar_zarar("F001", db.BUGUN[:4])
    taban = [a for a in k["taban_aylar"] if a in k["aylar"]]
    ort = round(sum(k["aylar"][a]["satis"] for a in taban) / len(taban), 2)
    c = analiz_cevabi("gelecek ay ciro tahmini", "F001", "ciro_ay", [_sonraki(BU_AY)])["cevap"]
    assert tl(ort) in c and "tahmin" in c and "vergi" not in c.lower()
    c = analiz_cevabi("bu ayki ciro", "F001", "ciro_ay", [BU_AY])["cevap"]
    assert "Ay sonu tahmini" in c and "KDV" not in c
