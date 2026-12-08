"""Streamlit arayüzü: giriş, firma paneli, muhasebeci paneli.

Çalıştır (proje klasöründen):  streamlit run ui/streamlit_app.py
"""
import sys
from datetime import date, datetime
from html import escape
from pathlib import Path

# ui/ klasöründen çalıştırınca "app" paketini bulabilmek için proje kökünü ekle
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.akis import devam, sor  # noqa: E402
from app.bildirim import kuyrugu_isle, kuyrukta_bekleyenler, n8n_calisiyor  # noqa: E402
from app.config import BUGUN, GECIKME_ZAMMI_AYLIK  # noqa: E402
from app.emirler import konu_degisti_mi, teklif_onayi, teklif_var_mi  # noqa: E402
from app.db import (KILIT_DAKIKA, YONLER, GirisKilitli, bekleyen_talepler, calistir, erisilebilir_firma,  # noqa: E402
                    firma_bilgisi, firma_talepleri, firmalar, giris_durumu, kayitli_eposta, kullanici_dogrula,
                    planli_islem_ekle, planli_islem_sil, planli_islemler, talep_karar, yukumlulukler)
from app.kayit import AYLAR, AYLIK_TURLER, donem_tr, tarih_tr, tl  # noqa: E402
from app.onay import firma_dosyasi_ac, onay_ver, son_denetim, talep_gonder  # noqa: E402
from app.analiz import (cari_ekstre, cari_ozet, gostergeler, senaryo, takvim_olaylari, uyarilar,  # noqa: E402
                        yaslandirma)
from app.nakit import DURUMLAR, KODLAR, donem_aylari, hareketler, nakit_akis_tablosu  # noqa: E402
from app.rapor import dosya_adi, rapor_pdf, secilebilir_aylar, varsayilan_ay  # noqa: E402
from app.alacak import acik_alacaklar, musteri_performansi  # noqa: E402
from app.alacak import ozet as alacak_ozeti, yaslandirma as alacak_yaslandirma  # noqa: E402
from ui.analiz_gorunum import (ANALIZ_CSS, ay_adi, cari_html, saglik_html, senaryo_grafigi,  # noqa: E402
                               takvim_html, uyarilar_html, yaslandirma_html, yaslandirma_tablo_html)
from ui.grafik import PENCERELER, aylik_tablo, gider_dagilimi, grafik, kisa_tl  # noqa: E402
from ui.tablolar import ay_etiketi, excel_raporu, hareket_tablosu, nakit_html, portfoy_html  # noqa: E402
from ui.amblem import PNG_YOLU, amblem_svg  # noqa: E402

st.set_page_config(page_title="Paynora · Firmanıza Özel Muhasebe Asistanı", page_icon=str(PNG_YOLU), layout="wide",
                   initial_sidebar_state="expanded")

# (düğme yazısı, asistana giden soru): kısa yazılar yazma alanının üstüne iki satırda sığar
ONERILER = [("Bu ayın ödemeleri", "Bu ay toplam ne kadar vergi ve prim ödeyeceğim?"),
            ("Gecikmiş ödemeler", "Gecikmiş ödemem var mı?"),
            ("Sağlık puanım", "Finansal sağlık puanım kaç?"),
            ("En iyi müşterim", "En çok satış yaptığım müşteri kim?"),
            ("Satış %10 düşerse?", "Satışlar %10 düşerse 6 ay sonra durumum ne olur?"),
            ("Muhtasarımı e-postala", "Son muhtasar beyannamemi e-postama gönder.")]
ASISTAN_AVATAR, KULLANICI_AVATAR = ":material/support_agent:", ":material/person:"

# ---------- GÖRÜNÜM (CSS) ----------
# Sade kurumsal tema: lacivert ana renk, gri zemin, ince çerçeveli kartlar, degrade/emoji yok.
# st.container(key="x") öğesi sayfada "st-key-x" sınıfını alır; kartları bu sınıflarla biçimliyoruz.
st.markdown("""
<style>
:root { --brand:#12355b; --ink:#1f2937; --muted:#6b7280; --line:#e2e6ec; --bg:#f4f6f9;
        --good:#1a7f37; --bad:#b42318; --warn:#9a6700; }
.stApp { background: var(--bg); }
.block-container { padding-top: 1rem; padding-bottom: .75rem; max-width: 1420px; }
[data-testid="stHeader"] { background: transparent; }
.sayisal { font-variant-numeric: tabular-nums; }

/* Sayfa başlığı */
.ust-bar { background:#fff; border:1px solid var(--line); border-top:3px solid var(--brand); border-radius:8px;
           padding:10px 20px; margin-bottom:14px; display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap; }
.ust-bar .ust-etiket { color:var(--muted); font-size:.72rem; font-weight:600; letter-spacing:.08em; text-transform:uppercase; }
.ust-bar .unvan { font-size:1.25rem; font-weight:700; color:var(--ink); line-height:1.25; }
.ust-bar .meta { color:var(--muted); font-size:.86rem; margin-top:2px; }
.ust-bar .sag { text-align:right; color:var(--muted); font-size:.85rem; line-height:1.5; }
.ust-bar .sag b { color:var(--ink); font-weight:600; }

/* Özet kartları */
.kpi { background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px 16px; height:100%; }
.kpi .etiket { color:var(--muted); font-size:.72rem; font-weight:600; letter-spacing:.07em; text-transform:uppercase; }
.kpi .deger { color:var(--ink); font-size:1.45rem; font-weight:700; margin-top:4px; font-variant-numeric:tabular-nums; }
.kpi .alt { color:var(--muted); font-size:.83rem; margin-top:2px; }
.kpi.kotu { border-left:3px solid var(--bad); } .kpi.kotu .deger { color:var(--bad); }
.kpi.iyi { border-left:3px solid var(--good); } .kpi.iyi .deger { color:var(--good); }

/* Kartlar */
.st-key-asistan_kart, .st-key-grafik_kart, .st-key-yaklasan_kart, .st-key-alt_kart, .st-key-giris_kart,
.st-key-uyari_kart, .st-key-takvim_kart, .st-key-dosya_kart, .st-key-saglik_kart {
    background:#fff; border:1px solid var(--line); border-radius:8px; padding:18px 20px; }
.st-key-asistan_kart, .st-key-dosya_kart { border-top:3px solid var(--brand); }
/* Üst menü sekmeleri: sekme içerikleri beyaz kart (Genel bakış kendi kartlarını çizer) */
[class*="st-key-sekme_"] { background:#fff; border:1px solid var(--line); border-radius:8px; padding:18px 20px; }
.st-key-ana_sekmeler [role="tab"] p { font-size:.9rem; font-weight:600; }
.st-key-ana_sekmeler [role="tab"] [data-testid="stIconMaterial"] { font-size:1.1rem !important; }
/* Dar ekranda (yan menü açıkken) sekmeler yana kaymak yerine ikinci satıra insin */
.st-key-ana_sekmeler [role="tablist"] { gap:2px 14px; flex-wrap:wrap; overflow:visible; }
.st-key-dosya_bandi { background:#fff7df; border:1px solid #f0d58c; border-radius:8px; padding:8px 14px; }
.st-key-dosya_bandi p { margin:0; color:#5c4a00; font-size:.9rem; }
.kunye { display:grid; grid-template-columns:auto 1fr; gap:6px 16px; font-size:.88rem; margin:6px 0 4px; }
.kunye .s { color:var(--muted); } .kunye .d { color:var(--ink); font-weight:600; }
.kart-bas { display:flex; justify-content:space-between; align-items:flex-start; gap:12px;
            border-bottom:1px solid var(--line); padding-bottom:12px; }
.kart-bas .baslik { font-size:1.05rem; font-weight:700; color:var(--ink); }
.kart-bas .aciklama { color:var(--muted); font-size:.84rem; margin-top:2px; }
.rozet { font-size:.72rem; font-weight:600; padding:3px 9px; border-radius:4px; border:1px solid var(--line);
         color:var(--muted); white-space:nowrap; letter-spacing:.02em; }
.rozet.yesil { color:var(--good); border-color:#b9dfc3; background:#f1f8f3; }
.rozet.kirmizi { color:var(--bad); border-color:#f2c4c0; background:#fdf3f2; }
.bolum-etiket { color:var(--muted); font-size:.72rem; font-weight:600; letter-spacing:.07em; text-transform:uppercase;
                margin:4px 0 2px; }

/* Asistan (afiş tasarımı): turkuaz simgeli başlık, beyaz zemin; sağda lacivert (siz), solda açık gri (asistan)
   yuvarlak baloncuklar; cevabın altında renkli etiketler (kaynak, onay, güvenlik). Kullanıcı mesajı içine gizli
   .balon-ben işareti konur (Streamlit iki rolü sayfada ayırt etmiyor), CSS :has() ile sağa yaslanır. */
.st-key-asistan_kart { border-radius:18px !important; border-top:1px solid var(--line) !important;
                       box-shadow:0 10px 30px rgba(18,53,91,.10); }
.st-key-sohbet_kutu { background:#fff; border:none; padding:6px 2px !important; }
.st-key-sohbet_kutu [data-testid="stChatMessageAvatarCustom"] { display:none; }
.st-key-sohbet_kutu [data-testid="stChatMessage"] {
    background:#f5f7fa !important; border:1px solid #e6eaf0 !important; border-radius:14px;
    padding:10px 14px !important; width:fit-content; max-width:88%; gap:0; margin:0 0 10px 0; }
.st-key-sohbet_kutu [data-testid="stChatMessage"]:has(.balon-ben) {
    background:#12355b !important; border-color:#12355b !important; margin:0 0 10px auto; padding:8px 16px !important; }
.st-key-sohbet_kutu [data-testid="stChatMessage"]:has(.balon-ben) * { color:#fff !important; }
.st-key-sohbet_kutu [data-testid="stChatMessageContent"] { color:#1f2937; }
.st-key-sohbet_kutu [data-testid="stChatMessageContent"] p,
.st-key-sohbet_kutu [data-testid="stChatMessageContent"] li { font-size:.93rem; line-height:1.5; }
.st-key-sohbet_kutu [data-testid="stChatMessageContent"] [data-testid="stVerticalBlock"] { gap:4px; }
/* Cevap altındaki etiketler */
.etiketler { display:flex; flex-wrap:wrap; gap:6px; margin-top:4px; }
.cip { font-size:.72rem; font-weight:600; padding:2px 8px; border-radius:5px; border:1px solid; white-space:nowrap; }
.cip.yesil { color:#0f7b5f; background:#e8f7f1; border-color:#b5e5d3; }
.cip.gri { color:#4b5563; background:#fff; border-color:#e2e6ec; font-weight:500; }
.cip.sari { color:#8a5a00; background:#fff6dd; border-color:#f1d68c; }
.cip.kirmizi { color:#b42318; background:#fdf1f0; border-color:#f4c7c2; }
.cip.mor { color:#5b3fc4; background:#f2efff; border-color:#d6ccfb; }
/* Streamlit yalnız-HTML markdown kutusuna -16px alt boşluk veriyor: etiket satırı baloncuğun dışına taşıyordu */
.st-key-sohbet_kutu [data-testid="stMarkdownContainer"]:has(> .etiketler) { margin-bottom:0 !important; }
/* Onay düğmeleri baloncuğun içinde: Evet yeşil, Hayır beyaz */
.st-key-onay_dugmeleri { gap:8px !important; margin-top:4px; }
.st-key-onay_dugmeleri > div { width:auto !important; flex:0 0 auto !important; }
.st-key-onay_dugmeleri button { min-height:0 !important; padding:4px 16px !important; border-radius:7px !important; }
.st-key-evet button { background:#16a37a !important; border-color:#16a37a !important; }
.st-key-evet button * { color:#fff !important; font-weight:600; }
.st-key-hayir button { background:#fff !important; border:1px solid #d6dbe3 !important; }
/* Sohbet başlığı: turkuaz kare simge + ad + durum, sağda firma etiketi */
.sohbet-bas { display:flex; align-items:center; gap:12px; padding:2px 0 14px; border-bottom:1px solid #eef1f5;
              margin-bottom:6px; }
.sohbet-bas .ad { font-weight:700; color:var(--ink); font-size:1.05rem; line-height:1.2; }
.sohbet-bas .durum { color:#0f9f6e; font-size:.8rem; font-weight:500; }
.sohbet-bas .durum.bekliyor { color:var(--warn); }
.sohbet-bas .firma { margin-left:auto; font-size:.78rem; color:#4b5563; border:1px solid #e2e6ec; border-radius:7px;
                     padding:4px 10px; white-space:nowrap; }
/* Yazma alanı ve hazır sorular yuvarlak */
.st-key-asistan_kart [data-testid="stChatInput"] > div { border-radius:24px !important; }
.st-key-oneriler button { border-radius:16px !important; }
/* Asistan (giriş kutusu dahil) ilk ekrana sığsın: sohbet alanının yüksekliği ekran boyuna göre.
   Streamlit sabit yüksekliği kutunun üst katmanına (stLayoutWrapper) flex ile verir; onu eziyoruz. */
[data-testid="stLayoutWrapper"]:has(> .st-key-sohbet_kutu) {
    flex:0 0 max(200px, calc(100vh - 577px)) !important; height:max(200px, calc(100vh - 577px)) !important; }
/* Tek ekran: tablo kutularının yüksekliği pencereye göre (ekran_kutusu; 900px yüksekte ölçülerek ayarlandı).
   Streamlit sabit yüksekliği kutunun üst katmanına (stLayoutWrapper) verir; onu eziyoruz. */
/* Titreme düzeltmesi: kutunun kendi kaydırma çubuğu yok (tablo zaten kendi içinde kayar). overflow:auto iken
   tablo kutuyu doldurunca çubuk çıkıyor -> tablo küçülüyor -> çubuk kayboluyor -> tablo büyüyor döngüsü oluyordu. */
[class*="st-key-tablo_"] { overflow:hidden !important; }
[data-testid="stLayoutWrapper"]:has(> .st-key-tablo_hareket) { flex:0 0 max(200px, calc(100vh - 517px)) !important;
    height:max(200px, calc(100vh - 517px)) !important; }
[data-testid="stLayoutWrapper"]:has(> .st-key-tablo_yukumluluk) { flex:0 0 max(180px, calc(100vh - 496px)) !important;
    height:max(180px, calc(100vh - 496px)) !important; }
[data-testid="stLayoutWrapper"]:has(> .st-key-tablo_ekstre) { flex:0 0 max(150px, calc(100vh - 677px)) !important;
    height:max(150px, calc(100vh - 677px)) !important; }
/* Planlı kayıtlar: üstte form şeridi, altta tablo (yükseklik pencereye göre) */
.st-key-planli_form_kart { background:linear-gradient(180deg, #f3fbfa, #f7f9fc); border:1px solid #d5efeb;
    border-radius:12px; padding:14px 18px 6px !important; margin-bottom:6px; }
.planli-form-bas { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.planli-form-bas b { color:var(--ink); font-size:1.02rem; }
.planli-form-bas .aciklama { color:var(--muted); font-size:.84rem; }
[data-testid="stLayoutWrapper"]:has(> .st-key-tablo_planli) { flex:0 0 max(150px, calc(100vh - 579px)) !important;
    height:max(150px, calc(100vh - 579px)) !important; }
/* Senaryo grafiği pencereye göre (grafik height="container"); takvim ve nakit tablosu ölçü değişkenleri */
.st-key-sekme_senaryo [data-testid="stVegaLiteChart"] { height:clamp(200px, calc(100vh - 565px), 600px) !important; }
.st-key-sekme_takvim { --takvim-ust:403px; }
.st-key-sekme_nakit { --nakit-ust:325px; }
/* Ana sekmeler sığmazsa alt satıra iner; Streamlit'in kaydırma okları gereksiz (tam dolu şeritte yuvarlama farkıyla
   çıkıp "Talepler"i kesiyordu) */
.st-key-ana_sekmeler [data-testid="stTabsScrollRight"], .st-key-ana_sekmeler [data-testid="stTabsScrollLeft"] {
    display:none !important; }
/* Alacaklar: başlık satırındaki CSV düğmesi ince (tablo yukarıda başlasın) */
.st-key-sekme_alacak [data-testid="stDownloadButton"] button { min-height:28px; padding-top:0; padding-bottom:0; }
/* Üst sıkılaştırma (asistan dikeyde uzun görünsün): başlık sayfanın üstüne yakın, başlık-menü-kartlar arası dar */
.block-container { padding-top:.3rem !important; }
.ust-bar { margin-top:-12px; margin-bottom:8px !important; }
.st-key-ana_sekmeler > [data-testid="stTabs"] > div > [data-testid="stTabPanel"] { padding-top:2px !important; }
/* Genel bakış sağ sütun (Uyarılar / Yaklaşanlar sekmeleri) asistan kartıyla aynı boyda; içerik kendi içinde kayar */
.st-key-sag_sekmeler [role="tabpanel"] { height:max(425px, calc(100vh - 352px)); overflow-y:auto; overflow-x:hidden;
    padding-right:4px; }
/* Gelir–Gider tek ekran: grafik yüksekliği pencereye göre (üst bar + menü + başlık + özet ≈ 507px),
   sağdaki gider dağılımı da aynı yükseklikte kendi içinde kayar */
.st-key-grafik_kart [data-testid="stVegaLiteChart"] { height:clamp(190px, calc(100vh - 468px), 600px) !important; }
.st-key-grafik_kart [role="tabpanel"] { height:clamp(170px, calc(100vh - 438px), 630px); overflow-y:auto;
    overflow-x:hidden; }
.st-key-oneriler button { background:#fff !important; border:1px solid var(--line) !important;
                          color:var(--ink) !important; min-height:0 !important; padding:3px 9px !important; }
.st-key-oneriler button:hover { border-color:var(--brand) !important; color:var(--brand) !important; }
.st-key-oneriler button p { font-size:.8rem !important; white-space:nowrap; }
/* Hazır sorular yazma alanının hemen üstünde sabit (sohbetle birlikte kaymaz); kısa yazılar iki satıra sığar */
.st-key-oneriler { flex-wrap:wrap !important; gap:6px !important; padding:2px 0 4px; }
.st-key-oneriler > div { flex:0 0 auto !important; width:auto !important; }

/* Gelir–gider özeti ve dağılım */
.ozet3 { display:grid; grid-template-columns:repeat(3, 1fr); border:1px solid var(--line); border-radius:6px; margin:12px 0 6px; }
.ozet3 > div { padding:9px 10px; min-width:0; } .ozet3 > div + div { border-left:1px solid var(--line); }
.ozet3 .e { color:var(--muted); font-size:.76rem; font-weight:600; letter-spacing:.06em; text-transform:uppercase; }
.ozet3 .d { color:var(--ink); font-weight:700; font-size:1.05rem; font-variant-numeric:tabular-nums; white-space:nowrap; }
.ozet3 .d.iyi { color:var(--good); } .ozet3 .d.kotu { color:var(--bad); }
.dagilim .satir { padding:6px 0; font-size:.84rem; color:var(--ink); }
.dagilim .ust { display:flex; justify-content:space-between; gap:10px; margin-bottom:4px; }
.dagilim .ust .t { font-variant-numeric:tabular-nums; font-weight:600; }
.dagilim .ust .o { color:var(--muted); font-weight:400; margin-left:8px; }
.dagilim .cubuk { height:6px; background:#eef1f5; border-radius:2px; overflow:hidden; }
.dagilim .cubuk span { display:block; height:100%; background:#e34948; border-radius:2px; }

/* Yaklaşan ödemeler */
.odeme { display:grid; grid-template-columns:1fr auto; gap:1px 12px; padding:9px 0; border-bottom:1px solid var(--line); }
.odeme:last-child { border-bottom:none; }
.odeme .tur { font-weight:600; color:var(--ink); font-size:.9rem; }
.odeme .tutar { font-weight:600; color:var(--ink); text-align:right; font-variant-numeric:tabular-nums; font-size:.9rem; }
.odeme .tarih { color:var(--muted); font-size:.8rem; }
.odeme .kalan { font-size:.78rem; text-align:right; color:var(--muted); }
.odeme .kalan.kotu { color:var(--bad); font-weight:600; } .odeme .kalan.uyari { color:var(--warn); font-weight:600; }
.odeme .tutar.giris { color:var(--good); } .odeme .kalan.iyi { color:var(--good); }
.st-key-yaklasan_ekle button { margin-top:10px; border-style:dashed !important; color:var(--brand) !important; }
/* Yan menüde en belirgin düğme: planlı kayıt her an eklenebilsin (koyu zeminde beyaz) */
[data-testid="stSidebar"] .st-key-yan_planli button { background:#fff !important; border-color:#fff !important; }
[data-testid="stSidebar"] .st-key-yan_planli button:hover { background:#e8eef5 !important; }
[data-testid="stSidebar"] .st-key-yan_planli button * { color:var(--brand) !important; font-weight:700 !important; }

/* Yan menü (lacivert) */
[data-testid="stSidebar"] { background:var(--brand); }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] div,
[data-testid="stSidebar"] small { color:#dbe4ee; }
[data-testid="stSidebar"] button { background:transparent !important; border:1px solid rgba(255,255,255,.35) !important; }
[data-testid="stSidebar"] button:hover { background:rgba(255,255,255,.08) !important; }
.yan-logo { display:flex; align-items:center; gap:10px; padding-bottom:16px; border-bottom:1px solid rgba(255,255,255,.15); }
.yan-logo .ad { font-weight:700; color:#fff !important; font-size:1rem; line-height:1.15; }
.yan-logo .alt { font-size:.72rem; color:#9fb3c8 !important; }
.yan-bolum { font-size:.68rem; font-weight:600; text-transform:uppercase; letter-spacing:.09em; color:#9fb3c8 !important;
             margin:20px 0 6px; }
.yan-satir { display:flex; justify-content:space-between; gap:10px; font-size:.84rem; padding:3px 0; }
.yan-satir .s { color:#9fb3c8 !important; } .yan-satir .d { color:#fff !important; text-align:right; }

/* ================= GÖRÜNÜM İYİLEŞTİRMESİ (afiş diliyle) =================
   Yalnızca renk, gölge, köşe ve vurgu; hiçbir öğenin yeri değişmez. Aşağıdaki kurallar yukarıdakileri ezer. */
:root { --teal:#14b8a6; --teal-k:#0f766e; --kenar:#e6ebf2;
        --golge:0 1px 2px rgba(16,24,40,.04), 0 8px 24px rgba(18,53,91,.07); }
.stApp { background:radial-gradient(1200px 420px at 0% 0%, rgba(20,184,166,.07), transparent 60%),
                    radial-gradient(900px 380px at 100% 0%, rgba(29,79,134,.07), transparent 60%), #f2f5f9; }

/* Üst bar: lacivert geçiş + turkuaz parıltı */
.ust-bar { background:linear-gradient(120deg, #0d2744 0%, #12355b 55%, #1b4d7e 100%); border:none; border-radius:16px;
           padding:11px 24px; box-shadow:0 10px 28px rgba(13,39,68,.22); position:relative; overflow:hidden; }
.ust-bar::after { content:""; position:absolute; right:-80px; top:-120px; width:320px; height:320px; border-radius:50%;
                  background:radial-gradient(circle, rgba(20,184,166,.35), transparent 65%); pointer-events:none; }
.ust-bar > div { position:relative; z-index:1; }
.ust-bar .ust-etiket { display:inline-block; color:#5eead4; background:rgba(20,184,166,.14); border:1px solid rgba(94,234,212,.3);
                       padding:1px 10px; border-radius:999px; margin-bottom:3px; }
.ust-bar .unvan { color:#fff; font-size:1.4rem; letter-spacing:-.01em; line-height:1.2; }
.ust-bar .meta { color:#b6c6d9; }
.ust-bar .sag { color:#b6c6d9; }
.ust-bar .sag b { color:#fff; font-size:.95rem; }

/* Ana sekmeler: beyaz şerit içinde hap düğmeler, seçili sekme lacivert */
.st-key-ana_sekmeler [role="tablist"]:not([role="tabpanel"] [role="tablist"]) {
    background:#fff; border:1px solid var(--kenar); border-radius:16px; padding:6px; gap:4px 2px !important;
    box-shadow:var(--golge); border-bottom:1px solid var(--kenar) !important; }
.st-key-ana_sekmeler [role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"] {
    border-radius:10px; padding:9px 5px !important; border:none !important; box-shadow:none !important;
    transition:background .15s; flex:1 1 auto; justify-content:center; }
.st-key-ana_sekmeler [role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"]:hover { background:#eef3f9; }
.st-key-ana_sekmeler [role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"][aria-selected="true"] {
    background:linear-gradient(135deg, #12355b, #1b4d7e); }
.st-key-ana_sekmeler [role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"][aria-selected="true"] * {
    color:#fff !important; }
.st-key-ana_sekmeler [role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"]::after,
.st-key-ana_sekmeler [role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"]::before { display:none !important; }

/* Özet kartları: üstte renkli vurgu çizgisi, gölge, büyük rakam */
.kpi { border:1px solid var(--kenar); border-radius:14px; padding:14px 18px; box-shadow:var(--golge);
       position:relative; overflow:hidden; transition:transform .15s, box-shadow .15s; }
.kpi:hover { transform:translateY(-2px); box-shadow:0 2px 4px rgba(16,24,40,.05), 0 14px 30px rgba(18,53,91,.10); }
.kpi::before { content:""; position:absolute; left:0; right:0; top:0; height:4px;
               background:linear-gradient(90deg, var(--teal), #38bdf8); }
.kpi.kotu, .kpi.iyi { border-left:1px solid var(--kenar); }
.kpi.kotu::before { background:linear-gradient(90deg, #ef4444, #f97316); }
.kpi.iyi::before { background:linear-gradient(90deg, #16a34a, #14b8a6); }
.kpi .deger { font-size:1.6rem; letter-spacing:-.015em; margin-top:6px; }

/* Kartlar: yuvarlak köşe + yumuşak gölge; başlığın yanında turkuaz çizgi */
.st-key-asistan_kart, .st-key-grafik_kart, .st-key-yaklasan_kart, .st-key-alt_kart, .st-key-giris_kart,
.st-key-uyari_kart, .st-key-takvim_kart, .st-key-dosya_kart, .st-key-saglik_kart, [class*="st-key-sekme_"] {
    border:1px solid var(--kenar) !important; border-radius:16px !important; box-shadow:var(--golge); }
.st-key-asistan_kart { box-shadow:0 2px 4px rgba(16,24,40,.04), 0 14px 34px rgba(18,53,91,.10); }
.kart-bas .baslik::before { content:""; display:inline-block; width:4px; height:15px; border-radius:2px; margin-right:9px;
                            vertical-align:-2px; background:linear-gradient(180deg, var(--teal), var(--teal-k)); }
.kart-bas { border-bottom-color:#eef1f5; }
.rozet { border-radius:999px; padding:3px 10px; }
.uyari-kutu { border-radius:12px !important; }
.odeme { border-radius:8px; padding-left:6px; padding-right:6px; transition:background .12s; }
.odeme:hover { background:#f6f9fc; }
.ozet3 { border-radius:12px; border-color:var(--kenar); background:#fbfcfe; }

/* Düğmeler */
.stButton button, .stDownloadButton button { border-radius:10px !important; }
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
    background:linear-gradient(135deg, #12355b, #1b4d7e) !important; border:none !important; }
.st-key-oneriler button:hover { border-color:var(--teal) !important; color:var(--teal-k) !important; background:#f0fdfa !important; }

/* Yan menü: lacivert geçiş, turkuaz logo */
[data-testid="stSidebar"] { background:linear-gradient(180deg, #0d2744 0%, #12355b 55%, #174673 100%); }
[data-testid="stSidebar"] button { border-radius:10px !important; }
[data-testid="stSidebar"] .st-key-yan_planli .stButton button { background:#fff !important; border:none !important;
    box-shadow:0 6px 16px rgba(0,0,0,.18); }
[data-testid="stSidebar"] .st-key-yan_planli .stButton button:hover { background:#e9fbf8 !important; }
/* Yan menü aylık rapor: koyu zeminde yarı saydam ay seçim kutusu + altında PDF düğmesi */
.st-key-yan_rapor_kutu { gap:8px !important; }
/* Streamlit 1.67 seçim kutusu react-aria ComboBox: kutu [role="group"], yazı <input> */
.st-key-yan_rapor_kutu [data-testid="stSelectbox"] [role="group"] { background:rgba(255,255,255,.08) !important;
    border:1px solid rgba(255,255,255,.35) !important; border-radius:10px !important; cursor:pointer; }
.st-key-yan_rapor_kutu [data-testid="stSelectbox"] [role="group"]:hover { background:rgba(255,255,255,.14) !important; }
.st-key-yan_rapor_kutu [data-testid="stSelectbox"] input { color:#fff !important; -webkit-text-fill-color:#fff;
    font-weight:600; cursor:pointer; }
.st-key-yan_rapor_kutu [data-testid="stSelectbox"] button { border:none !important; background:transparent !important; }
.st-key-yan_rapor_kutu [data-testid="stSelectbox"] svg { color:#5eead4 !important; }
/* Özet kartlar alçak (asistan dikeyde uzun olsun): dar iç boşluk, değer biraz küçük, alt satır tek satır */
.kpi { min-height:0; height:auto !important; padding:9px 16px 6px !important; margin-bottom:0 !important; }
/* Streamlit yalnız-HTML markdown kutusuna -1rem alt boşluk veriyor: satır kartı 17px kısa sayıp asistanın üstüne
   bindiriyordu (eskiden min-height:100px bunu örtüyordu) */
[data-testid="stMarkdownContainer"]:has(> .kpi) { margin-bottom:0 !important; }
[data-testid="stColumn"]:has(.kpi) *:has(.kpi) { height:auto !important; }
/* Genel bakış: özet kartlar sekme şeridine yapışmasın (Alacaklar'daki kartlar kendi kartının içinde) */
[data-testid="stHorizontalBlock"]:has(.kpi):not(.st-key-sekme_alacak [data-testid="stHorizontalBlock"]) { margin-top:6px; }
.kpi .deger { font-size:1.35rem !important; margin-top:0 !important; line-height:1.2; }
.kpi .alt { margin-top:0; font-size:.8rem; line-height:1.3; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
/* Aynı satırdaki özet kartları eşit boyda: kartın üst katmanları sütun yüksekliğini doldurur */
[data-testid="stColumn"]:has(.kpi) *:has(> .kpi), [data-testid="stColumn"]:has(.kpi) *:has(.kpi) { height:100%; }

.yan-not { color:#8fa3bb !important; font-size:.72rem; line-height:1.45; margin-top:14px; text-align:center; }

/* ================= GİRİŞ EKRANI =================
   Üstte panelin üst barıyla AYNI turkuaz yansımalı lacivert şerit (alt köşeleri yuvarlak, silik ızgara deseni),
   altı açık gri; giriş kartı ortada ve şeridin üstüne biner. Şerit .stApp::before katmanıdır (içeriğin arkasında).
   :has(.st-key-giris_kart) yalnızca giriş ekranında eşleşir; panel sayfaları etkilenmez. */
.stApp:has(.st-key-giris_kart) { background:#eef2f7; }
.stApp:has(.st-key-giris_kart)::before {
    /* Dökülmüş boya lekesi: panelin üst barıyla aynı renk (lacivert geçiş + sağ üstte turkuaz yansıma);
       şekli <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 860' preserveAspectRatio='none'><path d='M0 0H1440V500C1418 590 1360 640 1270 615C1190 592 1160 676 1070 698C985 718 960 640 885 652C810 664 800 770 712 778C622 786 604 694 528 684C452 674 432 742 352 738C270 734 258 624 176 612C104 602 58 668 0 646Z'/><ellipse cx='1168' cy='742' rx='22' ry='20'/><ellipse cx='1238' cy='700' rx='11' ry='10'/><ellipse cx='232' cy='700' rx='16' ry='15'/><ellipse cx='118' cy='690' rx='8' ry='8'/></svg> maskesi verir — dalgalı alt kenar, yuvarlak taşmalar, yanda küçük damlalar. Kartın altına kadar iner. */
    content:""; position:absolute; left:0; right:0; top:0; height:max(86vh, 640px); z-index:0; pointer-events:none;
    background:
        radial-gradient(640px 440px at 84% 6%, rgba(20,184,166,.42), transparent 66%),
        radial-gradient(380px 120px at 28% 62%, rgba(255,255,255,.05), transparent 70%),
        linear-gradient(120deg, #0d2744 0%, #12355b 55%, #1b4d7e 100%);
    -webkit-mask-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 860' preserveAspectRatio='none'><path d='M0 0H1440V500C1418 590 1360 640 1270 615C1190 592 1160 676 1070 698C985 718 960 640 885 652C810 664 800 770 712 778C622 786 604 694 528 684C452 674 432 742 352 738C270 734 258 624 176 612C104 602 58 668 0 646Z'/><ellipse cx='1168' cy='742' rx='22' ry='20'/><ellipse cx='1238' cy='700' rx='11' ry='10'/><ellipse cx='232' cy='700' rx='16' ry='15'/><ellipse cx='118' cy='690' rx='8' ry='8'/></svg>"); mask-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 860' preserveAspectRatio='none'><path d='M0 0H1440V500C1418 590 1360 640 1270 615C1190 592 1160 676 1070 698C985 718 960 640 885 652C810 664 800 770 712 778C622 786 604 694 528 684C452 674 432 742 352 738C270 734 258 624 176 612C104 602 58 668 0 646Z'/><ellipse cx='1168' cy='742' rx='22' ry='20'/><ellipse cx='1238' cy='700' rx='11' ry='10'/><ellipse cx='232' cy='700' rx='16' ry='15'/><ellipse cx='118' cy='690' rx='8' ry='8'/></svg>");
    -webkit-mask-size:100% 100%; mask-size:100% 100%; -webkit-mask-repeat:no-repeat; mask-repeat:no-repeat; }
.stApp:has(.st-key-giris_kart) [data-testid="stAppViewContainer"] { z-index:1; }
.stApp:has(.st-key-giris_kart) .block-container { padding-top:max(6vh, 2rem); max-width:640px; }
/* Marka bloğu (sunum için büyütüldü): büyük amblem + arkasında turkuaz ışıma, degrade "Paynora",
   turkuaz alt başlık, kilit simgeli "hap" içinde gizlilik notu. Dar ekranda alt alta ortalanır. */
.giris-ust-marka { display:flex; align-items:center; justify-content:center; gap:22px; margin:4px 0 34px; }
.giris-ust-marka .marka-amblem { position:relative; flex:0 0 auto; display:flex; }
.giris-ust-marka .marka-amblem::before { content:""; position:absolute; inset:-26px; border-radius:50%; z-index:0;
    background:radial-gradient(closest-side, rgba(45,212,191,.55), rgba(45,212,191,.18) 55%, rgba(45,212,191,0)); }
.giris-ust-marka .marka-amblem svg { position:relative; z-index:1; }
.giris-ust-marka b { display:table; font-size:2.6rem; font-weight:800; letter-spacing:-.025em; line-height:1.05;
    background:linear-gradient(100deg, #ffffff 0%, #ffffff 35%, #5eead4 100%);
    -webkit-background-clip:text; background-clip:text; color:transparent; }
.giris-ust-marka em { display:block; font-style:normal; color:#5eead4; font-size:1.08rem; font-weight:700;
                      letter-spacing:.015em; margin-top:4px; }
.giris-ust-marka span { display:inline-flex; align-items:center; gap:7px; margin-top:11px; padding:5px 13px 5px 10px;
    color:#d5e2f0; font-size:.84rem; border-radius:999px; background:rgba(255,255,255,.08);
    border:1px solid rgba(255,255,255,.16); backdrop-filter:blur(4px); }
.giris-ust-marka span svg { flex:0 0 auto; color:#5eead4; filter:none; }
/* Blok, 540px'lik giriş sütunundan geniş: ortalanıp taşabilsin (yazı kapsülü tek satır kalsın) */
.giris-ust-marka { width:min(680px, calc(100vw - 32px)); margin-left:50%; translate:-50% 0; }
@media (max-width:560px) {
    .giris-ust-marka { flex-direction:column; text-align:center; gap:14px; }
    .giris-ust-marka b { font-size:2.2rem; margin:0 auto; }
}
.giris-ust-marka svg, .sohbet-bas svg, .yan-logo svg { flex:0 0 auto; filter:drop-shadow(0 6px 14px rgba(0,0,0,.22)); }
/* Koyu zeminde amblem kaybolmasın: ince beyaz hale (köşe yarıçapı = boyutun 16/64'ü) */
.giris-ust-marka .marka-amblem svg { border-radius:21px; filter:none;
    box-shadow:0 0 0 2px rgba(255,255,255,.35), 0 14px 32px rgba(0,0,0,.4); }
.yan-logo svg { border-radius:9.5px; filter:none;
    box-shadow:0 0 0 1.5px rgba(255,255,255,.3), 0 6px 14px rgba(0,0,0,.35); }
.giris-bilgi { display:flex; flex-wrap:wrap; justify-content:center; gap:8px 22px; margin-top:26px; }
.giris-bilgi span { color:#5b6b80; font-size:.9rem; }
.giris-bilgi span::before { content:"✓"; color:#0f9f8a; font-weight:700; margin-right:6px; }
.giris-not { color:#9aa5b4; font-size:.8rem; text-align:center; margin-top:12px; }

/* Giriş kartı */
.st-key-giris_kart { background:#fff; border:1px solid var(--kenar) !important; border-radius:22px !important;
                     padding:46px 46px 34px !important; box-shadow:0 2px 6px rgba(16,24,40,.04), 0 24px 60px rgba(18,53,91,.14) !important; }
.st-key-giris_kart { position:relative; overflow:hidden; }
.st-key-giris_kart::before { content:""; position:absolute; left:0; right:0; top:0; height:4px;
                             background:linear-gradient(90deg, #14b8a6, #38bdf8); }
.st-key-giris_kart [data-testid="stTextInputRootElement"]:focus-within { border-color:#14b8a6 !important;
    box-shadow:0 0 0 3px rgba(20,184,166,.15); background:#fff; }
.st-key-giris_kart [data-testid="stFormSubmitButton"] button {
    background:linear-gradient(120deg, #0d2744 0%, #12355b 55%, #1b4d7e 100%) !important; border:none !important; }
.st-key-giris_kart [data-testid="stFormSubmitButton"] button:hover { filter:brightness(1.12); }
.giris-baslik { font-size:2.05rem; font-weight:800; color:var(--ink); letter-spacing:-.02em; line-height:1.15; }
.giris-alt { color:var(--muted); font-size:1.02rem; margin:8px 0 20px; }
.st-key-giris_kart [data-testid="stTextInput"] label p { font-weight:600; color:#374151; font-size:.95rem; }
.st-key-giris_kart [data-testid="stTextInputRootElement"] { border-radius:12px !important; min-height:54px;
                                                             background:#f7f9fc; }
.st-key-giris_kart [data-testid="stFormSubmitButton"] button { min-height:54px; border-radius:12px !important;
    font-weight:700; box-shadow:0 10px 22px rgba(18,53,91,.25); margin-top:10px; }
.st-key-giris_kart [data-testid="stFormSubmitButton"] button p { font-size:1.05rem; }
.st-key-giris_kart [data-testid="stTextInputRootElement"] input { font-size:1rem; }
.giris-ayrac { display:flex; align-items:center; gap:12px; color:#9aa5b4; font-size:.88rem; margin:12px 0 10px; }
.giris-ayrac::before, .giris-ayrac::after { content:""; flex:1; height:1px; background:#e6ebf2; }
.st-key-demo_hesaplar { flex-wrap:wrap !important; justify-content:center; }
.st-key-demo_hesaplar > div { flex:0 0 auto !important; width:auto !important; }
.st-key-demo_hesaplar button { border-radius:999px !important; background:#f7f9fc !important; border:1px solid #e3e8ef !important;
                               min-height:42px; padding:6px 18px !important; }
.st-key-demo_hesaplar button:hover { border-color:var(--teal) !important; background:#f0fdfa !important; }
.st-key-demo_hesaplar button p { font-size:.95rem !important; color:#1f2937; }
.giris-guven { color:#8a96a6; font-size:.84rem; line-height:1.55; margin-top:18px; text-align:center; }
.st-key-giris_kart [data-testid="InputInstructions"] { display:none; }  /* "Press Enter to submit form" */
.giris-guven code { background:#f1f4f8; color:#12355b; padding:1px 6px; border-radius:5px; font-size:.84rem; }
@media (max-width:560px) {  /* telefonda geniş iç boşluk kartı sıkıştırıyordu */
    .st-key-giris_kart { padding:30px 22px 24px !important; }
    .giris-baslik { font-size:1.7rem; }
}
</style>
""", unsafe_allow_html=True)


def html(metin):
    st.markdown(metin, unsafe_allow_html=True)


def bugun_tr():
    """Üst bardaki tarih. Gerçek gün kullanılıyorsa (BUGUN .env'de sabitlenmemişse) saat de yazılır;
    saat ust_bar fragment'ı ile kendiliğinden güncellenir."""
    g = date.fromisoformat(BUGUN)
    metin = f"{g.day} {AYLAR[g.month - 1]} {g.year}"
    simdi = datetime.now()
    return f"{metin} · {simdi:%H:%M}" if g == simdi.date() else metin


# st.fragment(run_every=...): yalnızca bu fonksiyon 10 sn'de bir yeniden çizilir (sayfanın geri kalanı ve
# asistan etkilenmez), böylece saat dakika değişiminden en geç 10 sn sonra güncellenir.
@st.fragment(run_every="10s")
def ust_bar(etiket, unvan, meta, ad):
    html(f'<div class="ust-bar"><div><div class="ust-etiket">{escape(etiket)}</div>'
         f'<div class="unvan">{escape(unvan)}</div><div class="meta">{escape(meta)}</div></div>'
         f'<div class="sag"><b>{bugun_tr()}</b><br>{escape(ad)}</div></div>')


def kpi(kolon, etiket, deger, alt="", ton=""):
    kolon.markdown(f'<div class="kpi {ton}"><div class="etiket">{etiket}</div>'
                   f'<div class="deger">{deger}</div><div class="alt">{alt or "&nbsp;"}</div></div>',
                   unsafe_allow_html=True)


def kart_basligi(baslik, aciklama="", rozet="", rozet_ton=""):
    sag = f'<span class="rozet {rozet_ton}">{rozet}</span>' if rozet else ""
    html(f'<div class="kart-bas"><div><div class="baslik">{baslik}</div>'
         f'<div class="aciklama">{aciklama}</div></div>{sag}</div>')


def tablo_yuksekligi(satir):
    """Tüm satırları iç kaydırma olmadan gösteren st.dataframe yüksekliği: başlık + satırlar 35px; tablo bileşeni
    altta ~13px kendi boşluğunu da ister (ölçüldü), yoksa son satır yarım kalıp iç kaydırma çıkıyor."""
    return 35 * (satir + 1) + 17


def ekran_kutusu(anahtar, yukseklik):
    """Tablo kutusu: içindeki st.dataframe(height="stretch") kutuyu doldurur. Kutunun yüksekliği CSS'te ekran
    boyuna göre ezilir (st-key-tablo_<anahtar>); böylece sekme aşağı kaydırmadan tek ekrana sığar."""
    return st.container(height=yukseklik, border=False, key=f"tablo_{anahtar}")


def csv_indir(df, dosya, etiket="CSV indir"):
    st.download_button(etiket, df.to_csv(index=False).encode("utf-8-sig"), file_name=dosya, mime="text/csv",
                       icon=":material/download:", type="tertiary")


# ---------- 1) GİRİŞ ----------
# Demo hesapları (kurgusal firmalar): giriş kartındaki düğmeler e-posta ve şifreyi doldurur (sunumda hız için)
DEMO_SIFRE = "Demo2026!"
DEMO_HESAPLAR = [("Demo Gıda", "Firma", "gida@demo.local"), ("Demo Yazılım", "Firma", "yazilim@demo.local"),
                 ("Demo Tekstil", "Firma", "tekstil@demo.local"), ("Muhasebeci", "Onay paneli", "muhasebe@demo.local")]

def demo_doldur(eposta):
    """Demo düğmesi: form alanlarını doldurur (callback; form çizilmeden önce çalışır)."""
    st.session_state.giris_eposta = eposta
    st.session_state.giris_sifre = DEMO_SIFRE


def giris_ekrani():
    """Kurumsal giriş ekranı: üstte lacivert şerit (logo + ad), altı açık gri; giriş kartı ortada ve şeridin
    üstüne biner; kartın altında kısa bilgi. (Tamamen lacivert sayfa ağır duruyordu.)"""
    kilit = ('<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
             'stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2.5"/>'
             '<path d="M8 11V7.5a4 4 0 0 1 8 0V11"/></svg>')
    html(f'<div class="giris-ust-marka"><div class="marka-amblem">{amblem_svg(84, "pyn-giris")}</div><div><b>Paynora</b>'
         '<em>Firmanıza Özel Muhasebe Asistanı</em>'
         f'<span>{kilit}Yapay zekâ bu bilgisayarda çalışır; verileriniz dışarı çıkmaz.</span></div></div>')
    with st.container(key="giris_kart"):
        html('<div class="giris-baslik">Tekrar hoş geldiniz</div>'
             '<div class="giris-alt">Firma ya da muhasebeci hesabınızla giriş yapın.</div>')
        with st.form("giris", border=False):
            eposta = st.text_input("E-posta", placeholder="ornek@demo.local", key="giris_eposta")
            sifre = st.text_input("Şifre", type="password", placeholder="••••••••", key="giris_sifre")
            if st.form_submit_button("Giriş yap", type="primary", width="stretch", icon=":material/login:"):
                try:  # deneme sınırı db.kullanici_dogrula'da (veritabanında sayılır)
                    kullanici = kullanici_dogrula(eposta, sifre)
                except GirisKilitli as e:
                    st.error(str(e), icon=":material/lock_clock:")
                    st.stop()
                if kullanici:
                    st.session_state.kullanici = kullanici
                    st.session_state.mesajlar = []
                    st.rerun()
                else:
                    kalan, _ = giris_durumu(eposta)
                    st.error("E-posta veya şifre hatalı." + (f" {kalan} deneme hakkınız kaldı; sonra hesap "
                             f"{KILIT_DAKIKA} dakika kilitlenir." if 0 < kalan <= 2 else ""))
        html('<div class="giris-ayrac"><span>veya demo hesabıyla deneyin</span></div>')
        # Yazısı kadar genişleyen, sığmazsa alt satıra inen düğmeler (dar ekranda yazı kesilmesin)
        with st.container(horizontal=True, gap="small", key="demo_hesaplar"):
            for ad, rol, adres in DEMO_HESAPLAR:
                st.button(ad, key=f"demo_{adres}", on_click=demo_doldur, args=(adres,),
                          help=f"{rol} · {adres} hesabını doldurur")
        html(f'<div class="giris-guven">Demo şifresi: <code>{DEMO_SIFRE}</code> · 5 hatalı denemede hesap '
             f'{KILIT_DAKIKA} dakika kilitlenir · Uygulama yalnızca bu bilgisayardan açılır.</div>')
    html('<div class="giris-bilgi"><span>Kaynağı gösterilen cevaplar</span><span>Muhasebeci onaylı işlemler</span>'
         '<span>Tamamen yerel · veriler bu bilgisayarda kalır</span></div>'
         '<div class="giris-not">Demo prototip — tüm firmalar, kişiler ve rakamlar kurgusaldır.</div>')


# ---------- 2a) KULLANICININ KENDİ EKLEDİĞİ PLANLI ÖDEME / TAHSİLATLAR ----------
def planli_formu(k, firma_id, anahtar, yatay=False):
    """Planlı ödeme/tahsilat formu (sekmede ve 'Planlı kayıt ekle' penceresinde aynı form).
    yatay=True (Planlı kayıtlar sekmesi): tür üstte, alanlar ve düğme tek satırda.
    Doğrulama db.planli_islem_ekle'de; sonuç mesajı bir sonraki çizimde gösterilir. Eklendiyse True."""
    with st.form(anahtar, clear_on_submit=True, border=False):
        yon = st.radio("Tür", list(YONLER), format_func=YONLER.get, horizontal=True,
                       label_visibility="collapsed" if yatay else "visible")
        if yatay:
            c1, c2, c3, c4, c5 = st.columns([1, 1, 2, 1.6, 0.95], vertical_alignment="bottom")
            tarih = c1.date_input("Tarih", value=date.fromisoformat(BUGUN), format="DD.MM.YYYY")
            tutar = c2.number_input("Tutar (TL)", min_value=0.0, step=100.0, format="%.2f")
            aciklama = c3.text_input("Açıklama", placeholder="ör. Aralık kirası, X müşterisi faturası")
            karsi = c4.text_input("Karşı taraf (isteğe bağlı)", placeholder="ör. Ev sahibi, ABC Ltd.")
            dugme = c5
        else:
            c1, c2 = st.columns(2)
            tarih = c1.date_input("Tarih", value=date.fromisoformat(BUGUN), format="DD.MM.YYYY")
            tutar = c2.number_input("Tutar (TL)", min_value=0.0, step=100.0, format="%.2f")
            aciklama = st.text_input("Açıklama", placeholder="ör. Aralık kirası, X müşterisi faturası")
            karsi = st.text_input("Karşı taraf (isteğe bağlı)", placeholder="ör. Ev sahibi, ABC Ltd.")
            dugme = st
        if dugme.form_submit_button("Kaydı ekle", type="primary", icon=":material/add:", width="stretch" if yatay
                                    else "content"):
            try:
                no = planli_islem_ekle(firma_id, k["id"], yon, tarih.isoformat(), tutar, aciklama, karsi)
                st.session_state.planli_mesaj = ("success", f"Planlı kayıt eklendi (#{no}): {tarih.strftime('%d.%m.%Y')}"
                                                 f" · {tl(tutar)} · {aciklama}. Yaklaşan listesinde ve grafikte "
                                                 "görünür; asistana da sorabilirsiniz.")
                return True
            except ValueError as e:
                st.error(f"Eklenemedi: {e}")
    return False


@st.dialog("Planlı ödeme / tahsilat ekle")
def planli_penceresi(k, firma_id):
    """Sayfanın her yerinden (yan menü, Yaklaşan kartı) açılan ekleme penceresi: sekmeyi aramaya gerek kalmaz."""
    st.caption("Kira, kredi taksiti, müşteriden beklenen ödeme gibi kendi kayıtlarınız. Eklediğiniz kayıt "
               "yaklaşan ödemelerde, gelir–gider grafiğinde ve asistanın cevaplarında yer alır.")
    if planli_formu(k, firma_id, "planli_ekle_pencere"):
        st.rerun()


def planli_bolumu(k, firma_id, salt_okunur=False):
    """Form -> db.planli_islem_ekle (doğrulama orada) -> planli_islemler tablosu.
    Eklenen kayıtlar sohbetten sorulabilir ve gelir–gider grafiğine de yansır.
    salt_okunur (muhasebeci görünümü): yalnızca liste; ekleme formu ve silme yok."""
    if salt_okunur:
        kayitlar = planli_islemler(firma_id)
        st.caption("Firmanın eklediği planlı ödeme ve tahsilatlar · muhasebeci görünümünde değiştirilemez.")
        if kayitlar:
            st.dataframe(pd.DataFrame([{"No": r["id"], "Tür": YONLER[r["yon"]], "Tarih": tarih_tr(r["tarih"]),
                                        "Tutar": tl(r["tutar_tl"]), "Açıklama": r["aciklama"],
                                        "Karşı taraf": r["karsi_taraf"] or ""} for r in kayitlar]),
                         hide_index=True, width="stretch")
        else:
            st.caption("Firma henüz planlı kayıt eklememiş.")
        return
    # Üstte yeni kayıt formu (açık zeminli şerit, alanlar tek satırda), altta kayıtlar tablosu
    with st.container(key="planli_form_kart"):
        html('<div class="planli-form-bas"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#14b8a6" '
             'stroke-width="2.4" stroke-linecap="round"><circle cx="12" cy="12" r="9.5"/><path d="M12 7.5v9M7.5 12h9"/>'
             '</svg>'
             '<b>Yeni planlı kayıt</b><span class="aciklama">Kira, kredi taksiti, müşteriden beklenen ödeme… '
             'Eklediğiniz kayıt grafikte, yaklaşanlarda ve asistanın cevaplarında yer alır.</span></div>')
        if planli_formu(k, firma_id, "planli_ekle", yatay=True):
            st.rerun()
    kayitlar = planli_islemler(firma_id)
    html(f'<div class="bolum-etiket">Kayıtlarım{f" · {len(kayitlar)}" if kayitlar else ""}</div>')
    if not kayitlar:
        st.caption("Henüz kayıt eklemediniz.")
        return
    df = pd.DataFrame([{"No": r["id"], "Tür": YONLER[r["yon"]], "Tarih": tarih_tr(r["tarih"]),
                        "Tutar": tl(r["tutar_tl"]), "Açıklama": r["aciklama"],
                        "Karşı taraf": r["karsi_taraf"] or ""} for r in kayitlar])
    with ekran_kutusu("planli", 260):
        st.dataframe(df, hide_index=True, width="stretch", height="stretch")
    # silme satırı (tablonun altında)
    c1, c2, c3, _ = st.columns([2.4, 0.7, 0.7, 2], vertical_alignment="bottom")
    sec = c1.selectbox("Silinecek kayıt", [r["id"] for r in kayitlar],
                       format_func=lambda i: next(f"#{r['id']} · {tarih_tr(r['tarih'])} · {r['aciklama']}"
                                                  for r in kayitlar if r["id"] == i))
    if c2.button("Sil", icon=":material/delete:", width="stretch"):
        planli_islem_sil(sec, firma_id)  # yalnızca kendi firmasının kaydı silinir
        st.session_state.planli_mesaj = ("success", f"Planlı kayıt #{sec} silindi.")
        st.rerun()
    with c3:
        csv_indir(df, "planli_kayitlar.csv", "CSV")


# ---------- 2b) ASİSTAN (sohbet) ----------
def sohbet_temizle():
    st.session_state.mesajlar = []
    st.session_state.bekleyen = None
    st.session_state.thread_id = None
    st.session_state.teklif = None


def etiketler_html(m):
    """Cevabın altındaki renkli etiketler (afişteki gibi): kaynak türü, onay durumu, güvenlik.
    Ayrıntılı yol/kaynak bilgisi etiketin üzerine gelince görünür (title)."""
    arac, kaynaklar, metin = m.get("arac", ""), m.get("kaynaklar") or [], m.get("metin", "")
    bekleyen = m.get("bekleyen") or {}
    ayrinti = escape(f"Yol: {arac or '—'} · Kaynak: {', '.join(kaynaklar) or '—'}")
    e = []
    if bekleyen:
        if bekleyen.get("tur") == "onay":
            e.append(("sari", "Muhasebeci onayına gidecek" if "Muhasebeci onayına gidecek" in metin
                      else "Onaylarsanız kaydedilir"))
        else:
            e.append(("sari", "Cevabınız bekleniyor"))
    elif arac in ("sql", "sorgula"):
        e.append(("yesil", "Kaynak: kayıtlarınız · SQL" if kaynaklar else "Kayıtlarınızda arandı"))
    elif arac == "rag":
        e.append(("mor", "Kaynak: belgeler" if kaynaklar else "Belgelerde arandı"))
        e += [("gri", k) for k in kaynaklar[:2]]
    elif arac == "talep":
        e.append(("sari", "Muhasebeci onayına iletildi"))
    elif arac == "kayit":
        e.append(("yesil", "Planlı kayıt eklendi"))
    elif arac == "ret":
        if "firma" in metin.lower() and "kendi" in metin.lower():
            e.append(("kirmizi", "Firma verisi korunur"))
        elif "Ödeme yapamam" in metin:
            e.append(("kirmizi", "Para hareketi yapılmaz"))
        else:
            e.append(("gri", "Kapsam dışı"))
    elif arac == "iptal":
        e.append(("gri", "Hiçbir kayıt oluşturulmadı"))
    elif m.get("kaynak"):  # eski oturumdan kalan mesaj
        e.append(("gri", m["kaynak"]))
    if "gecikme zammı" in metin.lower():
        e.append(("gri", f"Aylık %{GECIKME_ZAMMI_AYLIK:g}".replace(".", ",")))
    if not e:
        return ""
    return '<div class="etiketler">' + "".join(
        f'<span class="cip {ton}" title="{ayrinti}">{escape(yazi)}</span>' for ton, yazi in e) + "</div>"


def balon(m, onay_dugmeleri=False):
    """Tek sohbet baloncuğu. Kullanıcı baloncuğuna gizli .balon-ben işareti konur (CSS sağa yaslar, lacivert yapar).
    onay_dugmeleri: asistan onay bekliyorsa Evet/Hayır baloncuğun içinde çıkar; tıklanan cevap döner."""
    ben = m["rol"] == "user"
    secim = None
    with st.chat_message(m["rol"], avatar=KULLANICI_AVATAR if ben else ASISTAN_AVATAR):
        if ben:
            html('<span class="balon-ben"></span>')
        st.write(m["metin"])
        if not ben:
            etiket = etiketler_html(m)
            if etiket:
                html(etiket)
        if onay_dugmeleri:
            with st.container(horizontal=True, key="onay_dugmeleri"):
                if st.button("Evet", key="evet"):
                    secim = "evet"
                if st.button("Hayır", key="hayir"):
                    secim = "hayır"
    return secim


def asistan_bolumu(k, firma_id):
    with st.container(key="asistan_kart"):
        bekleyen = st.session_state.get("bekleyen")
        durum = ('<div class="durum bekliyor">● cevabınızı bekliyor</div>' if bekleyen
                 else '<div class="durum">● çevrimiçi · yerel model</div>')
        firma_adi = firma_bilgisi(firma_id).get("unvan", "").replace(" Şti.", "")
        html(f'<div class="sohbet-bas">{amblem_svg(42, "pyn-sohbet")}<div><div class="ad">'
             f'Paynora</div>{durum}</div><div class="firma">{escape(firma_adi)}</div></div>')

        soru = None
        kutu = st.container(height=640, border=False, key="sohbet_kutu", autoscroll=True)
        with kutu:
            if not st.session_state.mesajlar:
                balon({"rol": "assistant", "metin": f"Merhaba, {k['ad']}. Ödemeleriniz, vergi ve primleriniz, maaşlar, "
                       "faturalar ve planladığınız tahsilatlar hakkında soru sorabilirsiniz; finansal sağlık "
                       "puanınızı, müşteri dağılımınızı ve “satışlar düşerse ne olur?” gibi senaryoları da "
                       "sorabilirsiniz. Yazma alanının üstündeki hazır sorulardan biriyle başlayabilir ya da kendi "
                       "sorunuzu yazabilirsiniz."})
            son = len(st.session_state.mesajlar) - 1
            for i, m in enumerate(st.session_state.mesajlar):  # önceki mesajları yeniden çiz
                onayda = i == son and bekleyen and bekleyen.get("tur") == "onay" and m["rol"] == "assistant"
                soru = balon(m, onay_dugmeleri=onayda) or soru

        # Hazır sorular sohbet kutusunun DIŞINDA, yazma alanının hemen üstünde sabit: önceden kutunun içinde
        # son mesajın altındaydı; yeni mesaj yazılınca cevap gelene kadar mesajların üstünde kalıyordu.
        # Asistan bir soru sorduysa (LangGraph interrupt) sonraki mesaj o soruya CEVAP olarak gider.
        # Onay sorusunda Evet/Hayır baloncuğun içindedir (yukarıda).
        with st.container(horizontal=True, gap="small", key="oneriler"):
            if bekleyen and bekleyen.get("tur") != "onay":
                if st.button("Vazgeç", key="vazgec", icon=":material/undo:"):
                    soru = "vazgeç"
            elif not bekleyen:
                if st.session_state.mesajlar:  # şeridin başında: yana kaydırmadan görünsün
                    st.button("Temizle", key="temizle", icon=":material/restart_alt:", help="Sohbeti temizle",
                              on_click=sohbet_temizle)
                for i, (etiket, oneri) in enumerate(ONERILER):
                    if st.button(etiket, key=f"oneri_{i}", help=oneri):
                        soru = oneri

        ipucu = "Cevabınızı yazın (iptal için: vazgeç)" if bekleyen else "Sorunuzu yazın…"
        yazilan = st.chat_input(ipucu, key="sohbet_girdi")
        soru = yazilan or soru

        if soru:
            # Önceki cevap görüşme talebi teklif ettiyse "oluştur / evet" o teklife onaydır (yeni thread
            # önceki cevabı bilmez); ekranda kullanıcının yazdığı, akışa açık emir gider.
            teklif = st.session_state.pop("teklif", None)
            akisa = (None if bekleyen else teklif_onayi(soru, teklif)) or soru
            on_not = ""
            # Asistan cevap beklerken YENİ bir soru yazıldıysa: yarım işi kapat (kayıt oluşmaz), soruyu cevapla
            if bekleyen and konu_degisti_mi(bekleyen, soru):
                devam("vazgeç", st.session_state.thread_id)
                bekleyen, on_not = None, "_Yarım kalan işlemi iptal ettim._\n\n"
            st.session_state.mesajlar.append({"rol": "user", "metin": soru})
            with kutu:
                balon(st.session_state.mesajlar[-1])
                with st.chat_message("assistant", avatar=ASISTAN_AVATAR):
                    with st.spinner("yazıyor…"):
                        if bekleyen:  # KALDIĞI YERDEN devam (Command(resume=...))
                            s = devam(soru, st.session_state.thread_id)
                        else:         # yeni soru, yeni thread
                            s = sor(akisa, firma_id, k["id"])
                    s["cevap"] = on_not + s["cevap"]
                    st.write(s["cevap"])
            st.session_state.mesajlar.append({"rol": "assistant", "metin": s["cevap"], "arac": s["arac"],
                                              "kaynaklar": list(s["kaynaklar"]), "bekleyen": s["bekleyen"]})
            st.session_state.bekleyen = s["bekleyen"]
            st.session_state.thread_id = s["thread_id"] if s["bekleyen"] else None
            if not s["bekleyen"] and teklif_var_mi(s["cevap"]):
                st.session_state.teklif = soru  # konu: teklifi doğuran soru
            st.rerun()  # butonlar / ipucu güncel duruma göre yeniden çizilsin


# ---------- 2c) GELİR–GİDER ----------
def ozet_html(df):
    gelir, gider = df["gelir"].sum(), df["gider"].sum()
    net = gelir - gider
    ton = "iyi" if net >= 0 else "kotu"
    return (f'<div class="ozet3"><div><div class="e">Toplam gelir</div><div class="d">{tl(gelir)}</div></div>'
            f'<div><div class="e">Toplam gider</div><div class="d">{tl(gider)}</div></div>'
            f'<div><div class="e">Net ({"artı" if net >= 0 else "eksi"})</div>'
            f'<div class="d {ton}">{"+" if net > 0 else ""}{tl(net)}</div></div></div>')


def dagilim_html(satirlar):
    return '<div class="dagilim">' + "".join(
        f'<div class="satir"><div class="ust"><span>{escape(k)}</span><span class="t">{tl(t)}'
        f'<span class="o">%{o * 100:.0f}</span></span></div>'
        f'<div class="cubuk"><span style="width:{o * 100:.1f}%"></span></div></div>'
        for k, t, o in satirlar) + "</div>"


def grafik_bolumu(firma_id, df, pencere):
    """Gelir–Gider sekmesi TEK EKRANA sığar (aşağı kaydırma yok): üstte başlık + dönem seçimi yan yana,
    altında özet şerit; solda grafik (yüksekliği ekran boyuna göre CSS ile), sağda gider dağılımı / tablo."""
    with st.container(key="grafik_kart"):
        net = df["net"].sum() if not df.empty else 0
        bas, sec = st.columns([1.35, 1], vertical_alignment="center")
        with bas:
            kart_basligi("Gelir – Gider", "Aylık para girişi, çıkışı ve net durum",
                         ("Artıda" if net >= 0 else "Ekside") if not df.empty else "",
                         "yesil" if net >= 0 else "kirmizi")
        with sec:
            st.segmented_control("Dönem", list(PENCERELER), default="Son 3 ay", key="pencere", required=True,
                                 label_visibility="collapsed", width="stretch")
        if df.empty:
            st.info("Bu dönem için gelir/gider kaydı yok.")
            return
        html(ozet_html(df))
        sol, sag = st.columns([2.2, 1], gap="large")
        with sol:
            st.altair_chart(grafik(df), width="stretch")
            st.caption("Açık renkli çubuklar planlanan aylardır · ayrıntı için çubuğun üzerine gelin",
                       help="Gelir: müşteri tahsilatları (tahsil günü; tahsil edilmemiş fatura vadesinin ayında) ve "
                            "planlı tahsilatlar. Gider: alış faturaları, net maaşlar, vergi/prim ve planlı ödemeler.")
        with sag:
            t1, t2 = st.tabs(["Gider dağılımı", "Tablo"])
            with t1:
                html(dagilim_html(gider_dagilimi(firma_id, set(df["ay"]))))
            with t2:
                tablo = df[["etiket", "Gelir ", "Gider ", "Net "]].rename(
                    columns={"etiket": "Ay", "Gelir ": "Gelir", "Gider ": "Gider", "Net ": "Net"})
                st.dataframe(tablo, hide_index=True, width="stretch")
                csv_indir(tablo, f"gelir_gider_{pencere.lower().replace(' ', '_')}.csv")


# ---------- 2d) YAKLAŞAN ÖDEMELER ----------
def yaklasan_bolumu(firma_id, satirlar, k=None):
    """Ödenmemiş yükümlülükler + kullanıcının planlı ödeme ve tahsilatları, en yakın tarihten (gecikenler en
    üstte). k verilirse (firma yetkilisi) kartın altında 'Planlı kayıt ekle' düğmesi çıkar."""
    bugun = date.fromisoformat(BUGUN)
    kalemler = [(s["son_odeme_tarihi"], s["tur"], donem_tr(s["donem"]), s["tutar_tl"], "Gider")
                for s in satirlar if s["durum"] != "Ödendi"]
    kalemler += [(p["tarih"], p["aciklama"], "Planlı tahsilat" if p["yon"] == "Gelir" else "Planlı ödeme",
                  p["tutar_tl"], p["yon"]) for p in planli_islemler(firma_id) if p["tarih"] >= BUGUN]
    kalemler.sort()
    with st.container(key="yaklasan_kart"):
        kart_basligi("Yaklaşan ödeme ve tahsilatlar", "Vergi/prim borçları ve sizin eklediğiniz planlı kayıtlar",
                     f"{len(kalemler)} kalem" if kalemler else "")
        if not kalemler:
            st.caption("Bekleyen ödeme ya da tahsilat yok.")
        parcalar = []
        for tarih, tur, aciklama, tutar, yon in kalemler[:6]:
            gun = (date.fromisoformat(tarih) - bugun).days
            if gun < 0:
                kalan, ton = f"{-gun} gün gecikti", "kotu"
            elif gun == 0:
                kalan, ton = "Bugün", "uyari"
            else:
                kalan, ton = f"{gun} gün kaldı", "uyari" if gun <= 7 else ""
            if yon == "Gelir":  # tahsilat: para GİRİŞİ, yeşil ve "+" ile
                ton = "iyi"
            parcalar.append(f'<div class="odeme"><div class="tur">{escape(tur)}</div>'
                            f'<div class="tutar{" giris" if yon == "Gelir" else ""}">'
                            f'{"+" if yon == "Gelir" else ""}{tl(tutar)}</div>'
                            f'<div class="tarih">{escape(aciklama)} · {"Tarih" if yon == "Gelir" else "Son tarih"} '
                            f'{tarih_tr(tarih)}</div><div class="kalan {ton}">{kalan}</div></div>')
        if parcalar:
            html("".join(parcalar))
        if len(kalemler) > 6:
            st.caption(f"+{len(kalemler) - 6} kalem daha · tamamı Hareketler ve Planlı kayıtlar sekmelerinde")
        if k:  # firma yetkilisi: listenin altında hızlı ekleme (pencere açılır)
            if st.button("Planlı ödeme / tahsilat ekle", key="yaklasan_ekle", icon=":material/add_circle:",
                         width="stretch"):
                planli_penceresi(k, firma_id)


# ---------- 2e) NAKİT AKIŞ TABLOSU ve HAREKET DÖKÜMÜ (hocanın Excel'i: N.AKIŞI ve HAREKET sayfaları) ----------
NAKIT_PENCERE = {"Son 3 ay": 3, "Son 6 ay": 6, "Tümü": None}


def nakit_bolumu(k, liste):
    c1, c2, c3 = st.columns([1.6, 1, 1], vertical_alignment="center")
    secim = c1.segmented_control("Nakit dönemi", list(NAKIT_PENCERE), default="Son 6 ay", key="nakit_pencere",
                                 required=True, label_visibility="collapsed")
    kirilim = c2.toggle("Müşteri / satıcı kırılımı", value=True, key="nakit_kirilim")
    aylar = donem_aylari(liste, NAKIT_PENCERE[secim or "Son 6 ay"])
    if not aylar:
        st.caption("Henüz hareket yok.")
        return
    satirlar = nakit_akis_tablosu(liste, aylar)
    with c3:
        st.download_button("Excel olarak indir", excel_raporu(k["unvan"], satirlar, aylar, liste),
                           file_name=f"nakit_akis_{k['firma_id']}_{BUGUN}.xlsx", icon=":material/table_view:",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           width="stretch")
    html(nakit_html(satirlar, aylar, kirilim))
    st.caption(f"TL, kuruşlar yuvarlanmıştır · Ödemeler eksi (kırmızı) · {ay_etiketi(aylar[0])} – "
               f"{ay_etiketi(aylar[-1])} · “Plan”: bekleyen ve planlı kayıtlar",
               help="Excel dosyasında kuruşlu tutarlar, hareket dökümü ve kod listesi de vardır.")


def hareket_bolumu(k, liste):
    aylar = sorted({h["ay"] for h in liste}, reverse=True)
    c1, c2, c3, c4 = st.columns([1, 1, 1.4, 1.4])
    ay = c1.selectbox("Ay", ["Tümü"] + aylar, format_func=lambda a: a if a == "Tümü" else ay_etiketi(a),
                      key="hareket_ay")
    yon = c2.selectbox("Yön", ["Tümü", "Giriş", "Çıkış"], key="hareket_yon")
    kodlar = c3.multiselect("Kalem", list(KODLAR), format_func=lambda x: f"{x} · {KODLAR[x][0]}",
                            placeholder="Tüm kalemler", key="hareket_kod")
    ara = c4.text_input("Ara", placeholder="Firma, işlem, açıklama…", key="hareket_ara").strip().lower()
    secili = [h for h in liste
              if (ay == "Tümü" or h["ay"] == ay) and (yon == "Tümü" or h["yon"] == yon)
              and (not kodlar or h["kod"] in kodlar)
              and (not ara or ara in f"{h['islem']} {h['karsi_taraf']} {h['kalem']}".lower())]
    giris = sum(h["tutar"] for h in secili if h["yon"] == "Giriş")
    cikis = sum(h["tutar"] for h in secili if h["yon"] == "Çıkış")
    html(f'<div class="ozet3" style="grid-template-columns:repeat(4,1fr)">'
         f'<div><div class="e">Kayıt</div><div class="d">{len(secili)}</div></div>'
         f'<div><div class="e">Giriş</div><div class="d">{tl(giris)}</div></div>'
         f'<div><div class="e">Çıkış</div><div class="d">{tl(cikis)}</div></div>'
         f'<div><div class="e">Net</div><div class="d {"iyi" if giris >= cikis else "kotu"}">'
         f'{"+" if giris > cikis else ""}{tl(giris - cikis)}</div></div></div>')
    if not secili:
        st.caption("Seçilen filtrelere uyan hareket yok.")
        return
    renk = {"Gecikti": "color:#b42318;font-weight:600", "Bekliyor": "color:#9a6700;font-weight:600",
            "Plan": "color:#52606d;font-style:italic", "Gerçekleşti": "color:#1a7f37"}
    df = pd.DataFrame(hareket_tablosu(secili))
    with ekran_kutusu("hareket", 430):
        st.dataframe(df.style.map(lambda d: renk.get(d, ""), subset=["Durum"])
                     .map(lambda d: "color:#b42318" if d else "", subset=["Çıkış"]),
                     hide_index=True, width="stretch", height="stretch",
                     column_config={"Giriş": st.column_config.TextColumn(alignment="right", width="small"),
                                    "Çıkış": st.column_config.TextColumn(alignment="right", width="small"),
                                    "Tarih": st.column_config.TextColumn(width="small"),
                                    "Vade": st.column_config.TextColumn(width="small"),
                                    "Kod": st.column_config.NumberColumn(width="small", help=" · ".join(
                                        f"{k} {v[0]}" for k, v in KODLAR.items())),
                                    "Durum": st.column_config.TextColumn(width="small")})
    st.caption("Durum: " + " · ".join(DURUMLAR) + " — “Plan”: ileri tarihli ya da sizin eklediğiniz planlı kayıt. "
               "Excel dosyasında (Nakit akış sekmesindeki düğme) bu döküm filtrelenebilir ve toplamlıdır.")


def yukumluluk_bolumu(firma_id, satirlar):
    """Vergi ve prim borçları (eskiden ayrı 'Yükümlülükler' sekmesi; artık Hareketler'in alt sekmesi)."""
    html('<div class="bolum-etiket">Ödenmemiş vergi ve prim borçlarının yaşlandırması</div>')
    html(yaslandirma_html(yaslandirma(firma_id)))
    df_y = pd.DataFrame([{"Tür": s["tur"], "Dönem": donem_tr(s["donem"]), "Tutar": tl(s["tutar_tl"]),
                          "Son ödeme": tarih_tr(s["son_odeme_tarihi"]), "Durum": s["durum"],
                          "Ödeme tarihi": tarih_tr(s["odeme_tarihi"])} for s in satirlar])
    renk = {"Gecikti": "color:#b42318;font-weight:600", "Bekliyor": "color:#9a6700;font-weight:600",
            "Ödendi": "color:#1a7f37"}
    with ekran_kutusu("yukumluluk", 380):
        st.dataframe(df_y.style.map(lambda d: renk.get(d, ""), subset=["Durum"]),
                     hide_index=True, width="stretch", height="stretch")
    csv_indir(df_y, "yukumlulukler.csv")


# ---------- 2f) ÖDEME TAKVİMİ, CARİ HESAPLAR, FİNANSAL SAĞLIK, SENARYO (app/analiz.py) ----------
def firma_kisa_adi(unvan):
    """'Demo Gıda Ltd. Şti.' -> 'Gıda' (takvimde yer kazanmak için)."""
    parca = unvan.replace("(", " ").split()
    return parca[1] if len(parca) > 1 and parca[0] == "Demo" else parca[0]


def takvim_bolumu(firma_idler, anahtar, kisa_adlar=None):
    olaylar = takvim_olaylari(firma_idler)
    aylar = sorted({o["tarih"][:7] for o in olaylar} | {BUGUN[:7]})
    c1, c2 = st.columns([1, 3], vertical_alignment="center")
    ay = c1.selectbox("Ay", aylar, index=aylar.index(BUGUN[:7]), format_func=ay_adi, key=f"{anahtar}_ay",
                      label_visibility="collapsed")
    ayin = [o for o in olaylar if o["tarih"][:7] == ay]
    odenecek = [o for o in ayin if o["durum"] in ("Bekliyor", "Gecikti", "Plan")]
    geciken = sum(1 for o in ayin if o["durum"] == "Gecikti")
    c2.markdown(f"**{len(ayin)} kayıt** · ödenmemiş {tl(round(sum(o['tutar'] for o in odenecek), 2))}"
                + (f" · <span style='color:#b42318;font-weight:700'>{geciken} gecikmiş</span>" if geciken else ""),
                unsafe_allow_html=True)
    html(takvim_html(int(ay[:4]), int(ay[5:]), ayin, kisa_adlar))
    st.caption("Kutucuklar son ödeme günleridir; üzerine gelince ayrıntı görünür. Lacivert çerçeve: bugün.")


def _gun_metni(gun):
    return f"{gun} gün gecikti" if gun > 0 else ("Bugün vadesi" if gun == 0 else f"{-gun} gün kaldı")


def alacak_bolumu(firma_id):
    """Alacak takibi (app/alacak.py): açık satış faturaları, yaşlandırma, müşteri bazında tahsil süresi."""
    o = alacak_ozeti(firma_id)
    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, "Açık alacak", tl(o["acik_tutar"]), f"{o['acik_adet']} fatura henüz tahsil edilmedi")
    kpi(c2, "Vadesi geçen", tl(o["vadesi_gecen_tutar"]),
        f"{o['vadesi_gecen_adet']} fatura · en eskisi {o['en_uzun_gecikme']} gün" if o["vadesi_gecen_adet"]
        else "Vadesi geçen alacak yok", "kotu" if o["vadesi_gecen_adet"] else "iyi")
    kpi(c3, "Ortalama tahsil süresi", "—" if o["ort_tahsil_gun"] is None else f"{o['ort_tahsil_gun']:.0f} gün",
        "" if o["zamaninda_oran"] is None else f"Vadesinde ödenen fatura %{o['zamaninda_oran'] * 100:.0f}")
    kpi(c4, "Alacak devir süresi", "—" if o["dso_gun"] is None else f"{o['dso_gun']:.0f} gün",
        "Kaç günlük satış henüz kasada değil")
    html('<div class="bolum-etiket">Alacak yaşlandırması (tahsil edilmemiş satış faturaları)</div>')
    html(yaslandirma_html(alacak_yaslandirma(firma_id), "fatura"))
    # Tablolar TÜM satırları gösterir (iç kaydırma yok): yükseklik satır sayısından; CSV düğmesi başlık satırında,
    # hesap açıklaması başlığın ipucunda (alttaki açıklama ve düğme satırı kaldırılarak yer açıldı)
    sol, sag = st.columns([1, 1.15], gap="medium")
    with sol:
        acik = acik_alacaklar(firma_id)
        df = pd.DataFrame([{"Fatura": a["id"], "Müşteri": a["musteri"], "Vade": tarih_tr(a["vade"]),
                            "Tutar": tl(a["tutar"]), "Durum": _gun_metni(a["gecikme_gun"])} for a in acik])
        e1, e2 = st.columns([1, 0.42], vertical_alignment="center")
        e1.html('<div class="bolum-etiket" style="margin:0">Açık alacaklar</div>')
        if acik:
            with e2:
                csv_indir(df, "acik_alacaklar.csv")
            with ekran_kutusu("alacak", tablo_yuksekligi(len(df))):
                st.dataframe(df.style.map(lambda d: "color:#b42318;font-weight:600" if "gecikti" in str(d) else "",
                                          subset=["Durum"]), hide_index=True, width="stretch", height="stretch")
        else:
            st.caption("Tahsil edilmemiş satış faturası yok.")
    with sag:
        aciklama = ("Ortalama tahsil: fatura tarihinden tahsile geçen gün. Ortalama gecikme: vadeden sonra geçen gün "
                    "(vadeden önce ödenen 0). Alacak devir süresi: açık alacak / son 90 günün günlük ortalama satışı. "
                    "Nakit akışında satış parası tahsil günü girer; tahsil edilmemiş fatura vadesinde Bekliyor/Gecikti "
                    "görünür.")
        e1, _ = st.columns([1, 0.42], vertical_alignment="center")
        e1.html(f'<div class="bolum-etiket" style="margin:0;cursor:help" title="{escape(aciklama)}">Müşteriler ne kadar '
                'sürede ödüyor? <span style="color:var(--teal)">ⓘ</span></div>')
        mp = musteri_performansi(firma_id)
        df_m = pd.DataFrame([{
            "Müşteri": m["musteri"], "Açık": tl(m["acik"]) if m["acik"] else "–",
            "Vadesi geçen": tl(m["vadesi_gecen"]) if m["vadesi_gecen"] else "–",
            "Ort. tahsil": "—" if m["ort_tahsil_gun"] is None else f"{m['ort_tahsil_gun']:.0f} gün",
            "Ort. gecikme": "—" if m["ort_gecikme_gun"] is None else f"{m['ort_gecikme_gun']:.0f} gün",
            "Vadesinde": "—" if m["zamaninda_oran"] is None else f"%{m['zamaninda_oran'] * 100:.0f}"} for m in mp])
        with ekran_kutusu("musteri", tablo_yuksekligi(len(df_m))):
            st.dataframe(df_m.style.map(lambda d: "color:#b42318;font-weight:600" if d not in ("–", "") else "",
                                        subset=["Vadesi geçen"]), hide_index=True, width="stretch", height="stretch")
    # Tablolar sayfanın altına kadar uzar (kart ekranı doldurur); en az bütün satırları gösterecek boyda kalır.
    # Sol tablo başlık satırındaki CSV düğmesi yüzünden 11px aşağıda başlar: alt kenarlar hizalı olsun diye ayrı pay.
    en_az_a = tablo_yuksekligi(len(acik)) if acik else 0
    en_az_m = tablo_yuksekligi(len(df_m))
    st.html(f"""<style>
[data-testid="stLayoutWrapper"]:has(> .st-key-tablo_alacak) {{ flex:0 0 max({en_az_a}px, calc(100vh - 524px)) !important;
    height:max({en_az_a}px, calc(100vh - 524px)) !important; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-tablo_musteri) {{ flex:0 0 max({en_az_m}px, calc(100vh - 513px)) !important;
    height:max({en_az_m}px, calc(100vh - 513px)) !important; }}
</style>""")


def cari_bolumu(firma_id):
    # Tür seçimi solda, dönem seçimi sağ kenarda (aynı satırın iki ucunda)
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center",
                      key="cari_ust"):
        tur = st.segmented_control("Cari türü", ["Müşteriler", "Satıcılar"], default="Müşteriler", key="cari_tur",
                                   required=True, label_visibility="collapsed")
        donem = st.segmented_control("Cari dönemi", ["Son 6 ay", "Tümü"], default="Son 6 ay", key="cari_donem",
                                     required=True, label_visibility="collapsed")
    kod = 10 if tur == "Müşteriler" else 58
    liste = cari_ozet(firma_id, kod, 6 if donem == "Son 6 ay" else None)
    if not liste:
        st.caption("Bu dönemde kayıt yok.")
        return
    html(cari_html(liste, "Müşteri" if kod == 10 else "Satıcı"))
    if kod == 10 and liste[0]["pay"] >= 0.35:
        st.warning(f"Satışların %{liste[0]['pay'] * 100:.0f}'i {liste[0]['karsi_taraf']} firmasından: "
                   "tek müşteriye bağımlılık tahsilat riskini artırır.", icon=":material/warning:")
    st.write("")
    secim = st.selectbox("Cari hesap ekstresi", [c["karsi_taraf"] for c in liste], key="cari_secim")
    ekstre = cari_ekstre(firma_id, secim)
    with ekran_kutusu("ekstre", 260):
        st.dataframe([{"Tarih": tarih_tr(e["tarih"]), "İşlem": e["islem"], "Tutar": tl(e["tutar"]),
                       "Yürüyen toplam": tl(e["bakiye"])} for e in ekstre], hide_index=True, width="stretch",
                     height="stretch",
                     column_config={"Tutar": st.column_config.TextColumn(alignment="right"),
                                    "Yürüyen toplam": st.column_config.TextColumn(alignment="right")})


def saglik_bolumu(firma_id):
    g = gostergeler(firma_id)
    html(saglik_html(g))
    st.caption(f"Son {g['ay_sayisi']} ayın gerçekleşen hareketlerinden hesaplanan demo göstergedir.",
               help="Kurallarla hesaplanır; resmî bir kredi notu ya da derecelendirme değildir. Planlı kayıtlar dahil "
                    "edilmez.")


def senaryo_bolumu(firma_id):
    c1, c2, c3, c4 = st.columns(4)
    satis = c1.slider("Satış değişimi (%)", -50, 50, 0, 5, key="sen_satis")
    alis = c2.slider("Satıcı maliyeti (%)", -50, 50, 0, 5, key="sen_alis")
    kisi = c3.slider("Personel değişimi (kişi)", -5, 10, 0, 1, key="sen_kisi")
    ay = c4.select_slider("Projeksiyon", [3, 6, 12], value=6, format_func=lambda x: f"{x} ay", key="sen_ay")
    s = senaryo(firma_id, satis, alis, kisi, ay)
    son = s["aylar"][-1]
    fark = s["fark"]
    html(f'<div class="ozet3"><div><div class="e">Bugün birikmiş nakit</div><div class="d">{tl(s["birikmis"])}</div>'
         f'</div><div><div class="e">{ay} ay sonra · mevcut gidişat</div><div class="d">'
         f'{tl(son["kumulatif_mevcut"])}</div></div><div><div class="e">{ay} ay sonra · senaryo</div>'
         f'<div class="d {"iyi" if fark >= 0 else "kotu"}">{tl(son["kumulatif_senaryo"])} '
         f'<small>({"+" if fark > 0 else ""}{kisa_tl(fark)})</small></div></div></div>')
    st.altair_chart(senaryo_grafigi(s), width="stretch")
    st.caption(f"Taban: {', '.join(ay_adi(a) for a in s['taban_aylar'])} ortalaması · {s['calisan']} çalışan · "
               "Tahmindir.", help="Varsayımlar: KDV satışla, SGK ve muhtasar maaşla orantılı değişir; geçici vergi "
               "son 6 ayın aylık ortalaması; planlı kayıtlar kendi aylarına eklenir.")


# ---------- 2) FİRMA PANELİ ----------
# ---------- 2f) AYLIK YÖNETİCİ RAPORU (PDF) ----------
def rapor_dugmesi(firma_id, ay, anahtar, etiket="PDF raporu indir", tip="secondary"):
    """PDF tıklanınca üretilir (callable): her sayfa yenilemesinde boşuna hesaplanmaz. Rakamlar app/rapor.py'de
    panelle aynı fonksiyonlardan gelir."""
    st.download_button(etiket, lambda: rapor_pdf(firma_id, ay), file_name=dosya_adi(firma_id, ay),
                       mime="application/pdf", icon=":material/picture_as_pdf:", key=anahtar, type=tip,
                       width="stretch")


RAPOR_ICERIGI = ("3 sayfalık yönetici özeti: ayın tahsilat/ödeme/net özeti, dikkat edilmesi gerekenler, "
                 "6 ay gelir–gider grafiği, en büyük müşteri ve satıcılar, nakit akış tablosu, sağlık puanı, "
                 "geciken ve yaklaşan ödemeler, açık alacaklar. Rakamlar paneldekiyle aynı fonksiyonlardan "
                 "hesaplanır; yapay zekâ modeli rakam üretmez.")


def yan_rapor_bolumu(firma_id):
    """Yan menüde aylık rapor: ay seçilir, o ayın PDF'i indirilir (eskiden üst menüde ayrı 'Rapor' sekmesiydi)."""
    with st.container(key="yan_rapor_kutu"):
        ay = st.selectbox("Rapor ayı", secilebilir_aylar(), format_func=donem_tr, key="rapor_ayi",
                          label_visibility="collapsed")
        st.download_button(f"{donem_tr(ay)} raporu (PDF)", lambda: rapor_pdf(firma_id, ay),
                           file_name=dosya_adi(firma_id, ay), mime="application/pdf",
                           icon=":material/picture_as_pdf:", key="yan_rapor", width="stretch", help=RAPOR_ICERIGI)


# ---------- 2g) MUHASEBECİ GÖRÜNÜMÜ: müşteri firmanın dosyasını aç (salt okunur) ----------
FIRMAYA_OZEL_ANAHTARLAR = ("cari_secim", "hareket_ay", "hareket_kod", "hareket_ara")  # seçenekleri firmaya göre


def dosya_ac(k, firma_id):
    """Yetki + denetim kaydı app/onay.firma_dosyasi_ac'ta; burada yalnızca oturum durumu."""
    try:
        firma_dosyasi_ac(k, firma_id)
    except PermissionError as e:
        st.session_state.onay_mesaji = ("error", str(e))
        return
    for a in FIRMAYA_OZEL_ANAHTARLAR:  # önceki firmanın filtreleri yeni firmaya taşınmasın
        st.session_state.pop(a, None)
    st.session_state.acik_firma = firma_id


def portfoye_don():
    st.session_state.pop("acik_firma", None)
    for a in FIRMAYA_OZEL_ANAHTARLAR:
        st.session_state.pop(a, None)


def muhasebeci_bandi(unvan):
    with st.container(key="dosya_bandi"):
        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        c1.markdown(f":material/visibility: **Muhasebeci görünümü · salt okunur** — {escape(unvan)} panelini "
                    "firmanın gördüğü gibi görüyorsunuz. Asistan ve kayıt ekleme bu görünümde kapalıdır; "
                    "dosyanın açılışı denetim kaydına yazıldı.")
        c2.button("Portföye dön", icon=":material/arrow_back:", key="portfoye_don", on_click=portfoye_don,
                  width="stretch")


def firma_dosyasi_bolumu(firma_id, firma):
    """Muhasebeci görünümünde asistanın yerine: künye, iletişim, sağlık puanı, talepler, rapor."""
    with st.container(key="dosya_kart"):
        talepler = firma_talepleri(firma_id)
        bekleyen = sum(1 for t in talepler if t["durum"] == "Onay bekliyor")
        kart_basligi("Firma dosyası", "Künye, iletişim, finansal durum ve talepler",
                     f"{bekleyen} talep onay bekliyor" if bekleyen else "Salt okunur", "kirmizi" if bekleyen else "")
        satir = [("Unvan", firma.get("unvan")), ("Tür", firma.get("tur")), ("Sektör", firma.get("sektor")),
                 ("Vergi No", firma.get("vergi_no")), ("Çalışan", firma.get("calisan_sayisi")),
                 ("Kayıtlı e-posta", kayitli_eposta(firma_id))]
        html('<div class="kunye">' + "".join(f'<span class="s">{a}</span><span class="d">{escape(str(d))}</span>'
                                             for a, d in satir if d) + "</div>")
        g = gostergeler(firma_id)
        c1, c2 = st.columns(2)
        kpi(c1, "Finansal sağlık", f"{g['puan']} / 100", g["etiket"],
            "iyi" if g["puan"] >= 60 else "kotu" if g["puan"] < 40 else "")
        kpi(c2, "Nakit dayanıklılığı", f"{g['karsilama_ay']:.1f} ay".replace(".", ","),
            f"Birikmiş {kisa_tl(g['birikmis'])}")
        html('<div class="bolum-etiket">Talepler</div>')
        if talepler:
            st.dataframe(pd.DataFrame(talepler).rename(columns={
                "id": "No", "talep": "Talep", "durum": "Durum", "olusturma_tarihi": "Oluşturma"}),
                hide_index=True, width="stretch", height=260)
        else:
            st.caption("Firmanın talebi yok.")
        rapor_dugmesi(firma_id, varsayilan_ay(), "dosya_rapor", f"{donem_tr(varsayilan_ay())} raporu (PDF)")


def firma_paneli(k, goruntulenen=None):
    """Firma yetkilisi: kendi paneli. Muhasebeci (goruntulenen verilirse): o firmanın paneli, salt okunur.
    Kural 2: firma yetkilisinde firma_id OTURUMDAN gelir; muhasebecide yetki ana akışta erisilebilir_firma ile
    denetlenir."""
    salt_okunur = goruntulenen is not None and k["rol"] == "muhasebeci"
    firma_id = goruntulenen if salt_okunur else k["firma_id"]
    firma = firma_bilgisi(firma_id)
    g = {**k, "firma_id": firma_id, "unvan": firma.get("unvan", firma_id)}  # görüntülenen firma
    if salt_okunur:
        muhasebeci_bandi(g["unvan"])
        st.write("")
    meta = " · ".join(x for x in [firma.get("tur"), firma.get("sektor"),
                                  f"Vergi No {firma['vergi_no']}" if firma.get("vergi_no") else ""] if x)
    etiket = "Müşteri dosyası · salt okunur" if salt_okunur else "Genel bakış"
    ust_bar(etiket, g["unvan"], meta, k["ad"])

    mesaj = st.session_state.pop("planli_mesaj", None)  # planlı kayıt eklendi/silindi: her yerden görünsün
    if mesaj:
        st.toast(mesaj[1], icon=":material/check_circle:")
    satirlar = yukumlulukler(firma_id)
    bu_ay = [s for s in satirlar if s["son_odeme_tarihi"][:7] == BUGUN[:7] and s["durum"] != "Ödendi"]
    geciken = [s for s in satirlar if s["durum"] == "Gecikti"]
    yaklasan = sorted((s for s in satirlar if s["durum"] != "Ödendi" and s["son_odeme_tarihi"] >= BUGUN),
                      key=lambda s: s["son_odeme_tarihi"])
    pencere = st.session_state.get("pencere") or "Son 3 ay"
    df = aylik_tablo(firma_id, pencere)

    # Üst menü: her bölüm kendi sekmesinde; "Genel bakış" = özet kartlar + asistan + uyarılar + yaklaşanlar.
    # (Eskiden grafik ve sağlık kartı ana sayfada, diğer bölümler sayfanın altındaki sekmelerdeydi.)
    with st.container(key="ana_sekmeler"):
        (s_genel, s_gg, s_saglik, s_senaryo, s_nakit, s_hareket, s_takvim, s_cari, s_alacak, s_planli,
         s_talep) = st.tabs([
            ":material/dashboard: Genel bakış", ":material/bar_chart: Gelir – Gider",
            ":material/monitor_heart: Sağlık", ":material/tune: Senaryo", ":material/table_chart: Nakit akış",
            ":material/list_alt: Hareketler", ":material/calendar_month: Takvim", ":material/groups: Cariler",
            ":material/request_quote: Alacaklar",
            ":material/event: Planlı kayıtlar", ":material/outgoing_mail: Talepler"])
    with s_genel:
        ozet_kartlari(firma_id, bu_ay, geciken, yaklasan, df, pencere)
        sol, sag = st.columns([1.25, 1], gap="medium")
        with sol:  # asistan sayfa açılır açılmaz görünür (yüksekliği ekrana göre CSS ile ayarlanır)
            if salt_okunur:  # muhasebeci firma adına soru sormaz / talep oluşturmaz
                firma_dosyasi_bolumu(firma_id, firma)
            else:
                asistan_bolumu(k, firma_id)
        with sag, st.container(key="sag_sekmeler"):
            # Tek ekrana sığsın diye Uyarılar ve Yaklaşanlar alt alta değil, iki sekme (her biri kendi içinde kayar)
            liste_u = uyarilar(firma_id)
            onemli = sum(u["seviye"] in ("kritik", "uyari") for u in liste_u)
            s_uyari, s_yakl = st.tabs([f":material/warning: Uyarılar ({onemli})" if onemli else ":material/check_circle: Uyarılar",
                                       ":material/event_upcoming: Yaklaşan ödeme ve tahsilatlar"])
            with s_uyari, st.container(key="uyari_kart"):
                kart_basligi("Uyarılar", "Dikkat etmeniz gerekenler",
                             f"{onemli} önemli" if onemli else "Sorun yok",
                             "kirmizi" if any(u["seviye"] == "kritik" for u in liste_u) else "yesil")
                st.write("")
                html(uyarilar_html(liste_u))
            with s_yakl:
                yaklasan_bolumu(firma_id, satirlar, None if salt_okunur else k)
    with s_gg:
        grafik_bolumu(firma_id, df, pencere)
    with s_saglik:
        with st.container(key="sekme_saglik"):
            kart_basligi("Finansal sağlık", "Puan, bileşenleri ve ayrıntılı göstergeler")
            st.write("")
            saglik_bolumu(firma_id)
    with s_senaryo:
        with st.container(key="sekme_senaryo"):
            kart_basligi("Senaryo", "“Satışlar düşerse ne olur?” — varsayımları değiştirip birikmiş nakdi görün")
            st.write("")
            senaryo_bolumu(firma_id)
    liste = hareketler(firma_id)
    with s_nakit:
        with st.container(key="sekme_nakit"):
            nakit_bolumu(g, liste)
    with s_hareket:  # Hareketler + Yükümlülükler tek sekmede (ikisi de para çıkışı dökümüydü; kullanıcı istedi)
        with st.container(key="sekme_hareket"):
            h_tum, h_vergi = st.tabs([":material/list_alt: Tüm hareketler",
                                      ":material/receipt_long: Vergi ve prim borçları"])
            with h_tum:
                hareket_bolumu(g, liste)
            with h_vergi:
                yukumluluk_bolumu(firma_id, satirlar)
    with s_takvim:
        with st.container(key="sekme_takvim"):
            takvim_bolumu([firma_id], "firma_takvim")
    with s_cari:
        with st.container(key="sekme_cari"):
            cari_bolumu(firma_id)
    with s_alacak:
        with st.container(key="sekme_alacak"):
            alacak_bolumu(firma_id)
    with s_planli:
        with st.container(key="sekme_planli"):
            planli_bolumu(k, firma_id, salt_okunur)
    with s_talep:
        with st.container(key="sekme_talep"):
            talepler = firma_talepleri(firma_id)
            if talepler:
                st.dataframe(pd.DataFrame(talepler).rename(columns={
                    "id": "No", "talep": "Talep", "durum": "Durum", "olusturma_tarihi": "Oluşturma"}),
                    hide_index=True, width="stretch")
            else:
                st.caption("Henüz talebiniz yok.")


def ozet_kartlari(firma_id, bu_ay, geciken, yaklasan, df, pencere):
    """Genel bakışın üstündeki 4 özet kart (tam genişlik, tek satır)."""
    c1, c2, c3, c4 = st.columns(4)
    if bu_ay:
        kpi(c1, "Bu ay ödenecek", tl(sum(s["tutar_tl"] for s in bu_ay)), f"{len(bu_ay)} ödeme")
    else:  # ay başı: beyannameler henüz verilmedi, tahakkuk yok -> son 3 dönem ortalamasıyla tahmin
        tahmin = 0.0
        for tur in AYLIK_TURLER:
            gecmis = calistir("donem_gecmisi", firma_id, tur)
            # her tür ayrı yuvarlanır (asistanın tahmin cevabıyla kuruşu kuruşuna aynı toplam)
            tahmin += round(sum(s["tutar_tl"] for s in gecmis) / len(gecmis), 2) if gecmis else 0
        kpi(c1, "Bu ay ödenecek", f"≈ {tl(round(tahmin, 2))}" if tahmin else tl(0),
            "Tahmini · beyannameler henüz verilmedi" if tahmin else "Bu ay ödeme yok")
    kpi(c2, "Geciken ödeme", len(geciken),
        tl(sum(s["tutar_tl"] for s in geciken)) if geciken else "Gecikme yok", "kotu" if geciken else "")
    # En yakın ödeme: vergi/prim son tarihi ya da kullanıcının planlı ödemesi (ay başında vergi kaydı olmaz)
    adaylar = [(s["son_odeme_tarihi"], s["tur"], s["tutar_tl"]) for s in yaklasan]
    adaylar += [(p["tarih"], p["aciklama"], p["tutar_tl"]) for p in planli_islemler(firma_id)
                if p["yon"] == "Gider" and p["tarih"] >= BUGUN]
    if adaylar:
        tarih, ad, tutar = min(adaylar)
        kpi(c3, "En yakın ödeme", tarih_tr(tarih), f"{ad} · {tl(tutar)}")
    else:
        kpi(c3, "En yakın ödeme", "—", "Bekleyen ödeme yok")
    if not df.empty:
        net = df["net"].sum()
        kpi(c4, f"Net durum · {pencere.lower()}", ("+" if net > 0 else "") + kisa_tl(net),
            "Gelir giderden fazla" if net >= 0 else "Gider gelirden fazla", "iyi" if net >= 0 else "kotu")
    else:
        kpi(c4, f"Net durum · {pencere.lower()}", "—", "Bu dönem kayıt yok")


# ---------- 3) MUHASEBECİ PANELİ ----------
def onayla(talep_id, muhasebeci_id):
    """İNSAN ONAYI -> tek kullanımlık token -> token'la gönderim (app/onay.py, atölye d7_store).
    Token yalnızca bu güvenilir kodda üretilir ve hemen kullanılır; ekranda/modelde görünmez."""
    try:
        token = onay_ver(talep_id, muhasebeci_id)
        sonuc = talep_gonder(talep_id, token)
    except (PermissionError, ValueError) as e:
        return ("error", f"#{talep_id} onaylanamadı: {e}")
    if not sonuc["ok"]:
        return ("error", f"#{talep_id} gönderime alınamadı: {sonuc['hata']}")
    # Onaydan SONRA e-postayı n8n gönderir (app/bildirim.py). n8n kapalıysa gönderim kuyrukta kalır.
    sonuclar = kuyrugu_isle(talep_id)
    if not sonuclar:  # zaten gönderilmiş (tekrar istek)
        return ("info", f"#{talep_id} daha önce işlenmiş; yeni e-posta gönderilmedi.")
    r = sonuclar[0]
    if r["ok"]:
        return ("success", f"#{talep_id} onaylandı ve e-posta n8n ile gönderildi → {r['eposta']}")
    return ("warning", f"#{talep_id} onaylandı, ama e-posta henüz gönderilemedi: {r['hata']}. "
                       "Gönderim kaybolmadı; aşağıdaki “E-posta kuyruğu” bölümünden tekrar deneyebilirsiniz.")


def kuyruk_bolumu():
    """Onaylanmış ama e-postası henüz gitmemiş talepler (n8n kapalıyken onaylananlar)."""
    bekleyen = kuyrukta_bekleyenler()
    acik = n8n_calisiyor()
    with st.container(key="yaklasan_kart"):
        kart_basligi("E-posta kuyruğu", "Onaylanmış, e-postası n8n ile gönderilmeyi bekleyen talepler",
                     "n8n açık" if acik else "n8n kapalı", "yesil" if acik else "kirmizi")
        if not bekleyen:
            st.caption("Kuyrukta bekleyen e-posta yok.")
            return
        st.dataframe([{"Talep": f"#{b['talep_id']}", "Firma": b["unvan"], "Özet": b["ozet"],
                       "Alıcı": b["eposta"] or "kayıtlı adres", "Onay zamanı": b["tarih"]} for b in bekleyen],
                     hide_index=True, width="stretch")
        if not acik:
            st.caption("n8n kapalı. Başlatmak için proje klasöründe: bash n8n/baslat.sh")
        if st.button(f"Kuyruktaki {len(bekleyen)} e-postayı gönder", icon=":material/send:", type="primary",
                     disabled=not acik):
            sonuclar = kuyrugu_isle()
            basarili = sum(r["ok"] for r in sonuclar)
            hatalar = [f"#{r['talep_id']}: {r['hata']}" for r in sonuclar if not r["ok"]]
            st.session_state.onay_mesaji = (("success" if not hatalar else "warning"),
                                            f"{basarili} e-posta gönderildi." + (" Gönderilemeyen: " +
                                                                                  "; ".join(hatalar) if hatalar else ""))
            st.rerun()


def firma_portfoyu(talepler, k):
    """Muhasebecinin tüm müşteri firmaları tek tabloda (rakamlar SQL'den; firma panelindekilerle aynı fonksiyonlar)."""
    bugun = date.fromisoformat(BUGUN)
    satirlar = []
    for fid in firmalar():
        f = firma_bilgisi(fid)
        y = yukumlulukler(fid)
        bu_ay = [s for s in y if s["son_odeme_tarihi"][:7] == BUGUN[:7] and s["durum"] != "Ödendi"]
        geciken = [s for s in y if s["durum"] == "Gecikti"]
        yakin = sorted((s for s in y if s["durum"] != "Ödendi" and s["son_odeme_tarihi"] >= BUGUN),
                       key=lambda s: s["son_odeme_tarihi"])
        df = aylik_tablo(fid, "Son 3 ay")
        net = df["net"].sum() if not df.empty else 0
        gun = (date.fromisoformat(yakin[0]["son_odeme_tarihi"]) - bugun).days if yakin else None
        if geciken:
            durum, ton = f"{len(geciken)} gecikme", "kirmizi"
        elif gun is not None and gun <= 7:
            durum, ton = f"{gun} gün içinde ödeme", "sari"
        else:
            durum, ton = "Sorunsuz", "yesil"
        satirlar.append({
            "unvan": f.get("unvan", fid), "sektor": f.get("sektor"), "calisan": f.get("calisan_sayisi") or "–",
            "bu_ay": f"{tl(sum(s['tutar_tl'] for s in bu_ay))} <small>({len(bu_ay)})</small>",
            "geciken": (f'<span style="color:#b42318;font-weight:600">{tl(sum(s["tutar_tl"] for s in geciken))}'
                        f"</span> <small>({len(geciken)})</small>") if geciken else "–",
            "en_yakin": (f"{tarih_tr(yakin[0]['son_odeme_tarihi'])} · {yakin[0]['tur']}") if yakin else "–",
            "net": (f'<span style="color:{"#1a7f37" if net >= 0 else "#b42318"};font-weight:600">'
                    f'{"+" if net > 0 else ""}{kisa_tl(net)}</span>'),
            "talep": sum(1 for t in talepler if t["unvan"] == f.get("unvan")) or "–",
            "durum": durum, "ton": ton})
    with st.container(key="grafik_kart"):
        kart_basligi("Firma portföyü", "Tüm müşteri firmalarınızın ödeme durumu tek bakışta",
                     f"{len(satirlar)} firma")
        st.write("")
        html(portfoy_html(satirlar))
        st.caption("Net (son 3 ay): gelir − gider (satış/alış faturaları, net maaş, vergi/prim, planlı kayıtlar). "
                   "Durum: gecikmiş ödeme varsa kırmızı, 7 gün içinde son tarih varsa sarı.")
        fids = firmalar()
        c1, c2, c3, c4 = st.columns([1.6, 1, 1, 1], vertical_alignment="bottom")
        fid = c1.selectbox("Firma", fids, key="muh_rapor_firma",
                           format_func=lambda f: firma_bilgisi(f).get("unvan", f))
        c2.button("Paneli aç", icon=":material/folder_open:", key="firma_ac", type="primary", width="stretch",
                  on_click=lambda: dosya_ac(k, st.session_state.muh_rapor_firma),  # tıklama anındaki seçim
                  help="Firmanın panelini salt okunur açar (denetime kaydedilir)")
        ay = c3.selectbox("Rapor ayı", secilebilir_aylar(), format_func=donem_tr, key="muh_rapor_ayi")
        with c4:
            rapor_dugmesi(fid, ay, "muh_rapor_indir", "PDF indir")


def muhasebeci_paneli(k):
    talepler = bekleyen_talepler()
    ust_bar("Muhasebeci paneli", "Onay kuyruğu",
            "Asistanın firmalardan topladığı işlem talepleri; onaylanmadan hiçbiri yapılmaz.", k["ad"])
    st.write("")
    kuyrukta = len(kuyrukta_bekleyenler())
    c1, c2, c3, _ = st.columns([1, 1, 1, 1])
    kpi(c1, "Bekleyen talep", len(talepler), "Onayınızı bekliyor", "kotu" if talepler else "")
    kpi(c2, "Firma", len({t["unvan"] for t in talepler}), "Talebi olan firma sayısı")
    kpi(c3, "E-posta kuyruğu", kuyrukta, "Gönderilmeyi bekliyor" if kuyrukta else "Bekleyen e-posta yok",
        "kotu" if kuyrukta else "")
    st.write("")

    mesaj = st.session_state.pop("onay_mesaji", None)  # st.rerun sonrası sonucu göster
    if mesaj:
        getattr(st, mesaj[0])(mesaj[1])
    firma_portfoyu(talepler, k)
    st.write("")
    with st.container(key="takvim_kart"):
        kart_basligi("Vergi takvimi ve yaşlandırma", "Tüm firmaların son ödeme günleri ve ödenmemiş borçları")
        ta, ty = st.tabs([":material/calendar_month: Vergi takvimi (tüm firmalar)",
                          ":material/hourglass_bottom: Yaşlandırma"])
        fids = firmalar()
        with ta:
            takvim_bolumu(fids, "muh_takvim", {f: firma_kisa_adi(firma_bilgisi(f).get("unvan", f)) for f in fids})
        with ty:
            html('<div class="bolum-etiket">Vergi ve prim borçları (ödenmemiş)</div>')
            html(yaslandirma_tablo_html([(firma_bilgisi(f).get("unvan", f), yaslandirma(f)) for f in fids]))
            html('<div class="bolum-etiket" style="margin-top:14px">Müşteri alacakları (tahsil edilmemiş satış '
                 'faturaları)</div>')
            html(yaslandirma_tablo_html([(firma_bilgisi(f).get("unvan", f), alacak_yaslandirma(f)) for f in fids]))
            st.caption("Vergi/prim: son ödeme gününden, alacak: fatura vadesinden bugüne geçen süreye göre gruplanmıştır.")
    st.write("")
    with st.container(key="alt_kart"):
        kart_basligi("Bekleyen talepler", "Her talebi inceleyip onaylayın ya da reddedin",
                     f"{len(talepler)} talep")
        if not talepler:
            st.info("Onay bekleyen talep yok.")
        for t in talepler:
            with st.container(border=True):
                c1, c2 = st.columns([4, 1.3], vertical_alignment="center")
                with c1:
                    st.markdown(f"**#{t['id']} · {t['unvan']}**")
                    if t.get("ozet"):  # muhasebeci NE onayladığını açıkça görür
                        st.markdown(t["ozet"])
                        st.caption(f"Firmanın yazdığı: “{t['talep_metni']}” · {t['olusturma_tarihi']}")
                    else:  # eski (emir bilgisi olmayan) talepler
                        st.write(t["talep_metni"])
                        st.caption(t["olusturma_tarihi"])
                with c2:
                    if st.button("Onayla", key=f"onay_{t['id']}", type="primary", icon=":material/check:",
                                 width="stretch"):
                        st.session_state.onay_mesaji = onayla(t["id"], k["id"])
                        st.rerun()
                    if st.button("Reddet", key=f"red_{t['id']}", icon=":material/close:", width="stretch"):
                        talep_karar(t["id"], "Reddedildi", k["id"])
                        st.session_state.onay_mesaji = ("info", f"#{t['id']} reddedildi; hiçbir işlem yapılmadı.")
                        st.rerun()

    st.write("")
    kuyruk_bolumu()

    st.write("")
    with st.expander("Denetim kaydı (son 15 olay)", icon=":material/history:"):
        kayitlar = son_denetim(15)
        if kayitlar:
            st.dataframe([{"Talep": d["talep_id"], "Olay": d["olay"], "Ayrıntı": d["detay"], "Zaman": d["tarih"]}
                          for d in kayitlar], hide_index=True, width="stretch")
        else:
            st.caption("Henüz kayıt yok.")


# ---------- YAN MENÜ ----------
def yan_menu(k):
    with st.sidebar:
        html(f'<div class="yan-logo">{amblem_svg(38, "pyn-yan")}<div><div class="ad">Paynora</div>'
             '<div class="alt">Firmanıza özel muhasebe asistanı</div></div></div>')
        html('<div class="yan-bolum">Kullanıcı</div>'
             f'<div class="yan-satir"><span class="d" style="text-align:left">{escape(k["ad"])}</span></div>'
             f'<div class="yan-satir"><span class="s">{escape(k["eposta"])}</span></div>'
             f'<div class="yan-satir"><span class="s">Rol</span><span class="d">'
             f'{"Muhasebeci" if k["rol"] == "muhasebeci" else "Firma yetkilisi"}</span></div>')
        if k["rol"] != "muhasebeci":
            f = firma_bilgisi(k["firma_id"])
            satir = [("Unvan", f.get("unvan")), ("Tür", f.get("tur")), ("Sektör", f.get("sektor")),
                     ("Vergi No", f.get("vergi_no")), ("Çalışan", f.get("calisan_sayisi"))]
            html('<div class="yan-bolum">Firma</div>' + "".join(
                f'<div class="yan-satir"><span class="s">{a}</span><span class="d">{escape(str(d))}</span></div>'
                for a, d in satir if d))
            html('<div class="yan-bolum">Hızlı işlem</div>')
            if st.button("Planlı kayıt ekle", key="yan_planli", icon=":material/add_circle:", type="primary",
                         width="stretch", help="Kira, taksit, beklenen müşteri ödemesi gibi kendi kayıtlarınızı ekleyin"):
                planli_penceresi(k, k["firma_id"])
            html('<div class="yan-bolum">Aylık rapor</div>')
            yan_rapor_bolumu(k["firma_id"])
        elif st.session_state.get("acik_firma"):
            html('<div class="yan-bolum">Açık dosya</div>'
                 f'<div class="yan-satir"><span class="d" style="text-align:left">'
                 f'{escape(firma_bilgisi(st.session_state.acik_firma).get("unvan", ""))}</span></div>')
            st.button("Portföye dön", icon=":material/arrow_back:", key="yan_portfoy", on_click=portfoye_don,
                      width="stretch")
        html('<div class="yan-bolum">Oturum</div>')
        if st.button("Çıkış yap", icon=":material/logout:", width="stretch"):
            st.session_state.clear()
            st.rerun()
        html('<div class="yan-not">Demo prototip · tüm firmalar ve rakamlar kurgusaldır · '
             'veriler bu bilgisayarda işlenir</div>')


# ---------- ANA AKIŞ ----------
if "kullanici" not in st.session_state:
    giris_ekrani()
else:
    k = st.session_state.kullanici
    yan_menu(k)
    if k["rol"] == "muhasebeci":
        acik = st.session_state.get("acik_firma")
        if acik and erisilebilir_firma(k, acik):  # her çizimde yeniden denetlenir
            firma_paneli(k, goruntulenen=acik)
        else:
            st.session_state.pop("acik_firma", None)
            muhasebeci_paneli(k)
    else:
        firma_paneli(k)
