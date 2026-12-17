# Kestirimci Bakım: RPA + Makine Öğrenmesi ile Otomatik Arıza Uyarı Sistemi

Üretim hattındaki makinelerin sensör verisinden **bir sonraki saatin değerini tahmin eden** ve arıza
yaklaşırken **bakım ekibine otomatik e-posta uyarısı gönderen** bir kestirimci bakım (PdM) prototipi.

> DEÜ Endüstri Mühendisliği **END4715 Modern Üretim Sistemleri** dersi dönem projesi kapsamında geliştirildi.
> Proje, Patrício, Varela ve Silveira'nın (2025) *Applied Sciences* dergisinde yayımlanan SIRPM modelini
> (RPA + ML ile sürdürülebilir kestirimci bakım) temel alır ve modeli çalışan bir prototiple uygular.

![Prototip mimarisi](cikti/sekil_mimari_prototip.png)

## Ne yapıyor?

1. **Veri (IoT):** Bir ambalaj tesisindeki 3 makine (kağıt kesme: titreşim, hidrolik pres: basınç, flekso baskı:
   sıcaklık) için 12 aylık saatlik sensör akışı üretilir. Eksik ölçüm, sivri sensör hatası ve arıza öncesi bozulma trendleri içerir.
2. **Bot-1 (RPA, veri toplama):** Sensör akışını saatlik olarak SQL veritabanına (SQLite) aktarır.
3. **Ön işleme:** Doğrusal enterpolasyon, Hampel tipi aykırı değer temizliği ve zaman serisi özellikleri.
4. **Makine öğrenmesi:** Makine başına bir CART regresyon ağacı (GridSearchCV + TimeSeriesSplit) bir sonraki saatin değerini tahmin eder.
5. **Bot-2 (RPA, karar ve uyarı):** Tahmini alarm eşikleriyle karşılaştırır. Sınır dışıysa olası nedeni de içeren
   **bakım ekibine e-posta** üretir ([`cikti/outbox_eml/`](cikti/outbox_eml/)). Gerçekleşen değerle tahmini karşılaştırıp geri bildirim kaydeder.
6. **Sürekli öğrenme:** Her canlı ay başında model o ana kadarki veriyle yeniden eğitilir.
7. **KPI:** MTBF, MTTR, plansız duruş ve maliyet, uygulama öncesi ve sonrası olarak hesaplanır.

## Sonuçlar (canlı dönem: 7-12. ay, 90 arıza)

| Metrik | Değer |
|---|---|
| Gönderilen otomatik e-posta | 77 (76 doğru, 1 yanlış alarm) |
| Önceden uyarılan arıza | 61 / 90 (yakalama %67,8, kesinlik %98,7) |
| Ortalama erken uyarı süresi | 3,3 saat (yalnız eşik izlemede 2,7 saat) |

![KPI önce/sonra](cikti/sekil_kpi_once_sonra.png)

| KPI (aylık) | Önce | Sonra |
|---|---|---|
| Plansız arıza | 15 | 4,8 |
| MTBF | 23,5 sa | 72,8 sa |
| MTTR | 12 sa | 6,6 sa |
| Plansız duruş | 180 sa | 58 sa |

Örnek otomatik uyarı e-postası:

```
Subject: [SIRPM UYARI] Kagit Kesme Makinesi - Titresim tahmini sinir disi
Makine      : Kagit Kesme Makinesi (M1_Kesme)
Tahmin      : 1.50 mm/s  (hedef saat: 2025-07-11 11:00)
Ideal aralik: 1.0-1.3 mm/s
Durum       : Titresim ust alarm esigi (1.5 mm/s) asildi
Olasi neden : asiri asinma / eksen kacikligi
Ariza gerceklesmeden onleyici bakim planlayiniz.
```

## Geliştirme sırasında bulunan ve düzeltilen iki hata

- **Aykırı değer filtresi**, bakım sonrası oluşan gerçek seviye değişimini sivri hata sanıp seriyi bozuyordu.
  İki yönlü (önceki ve sonraki komşulara bakan) Hampel kuralına geçildi.
- **Model hedefi** doğrudan seviye iken ağaç, alarm bölgesindeki tepeleri yumuşatıyordu (titreşimde 30 arızanın yalnızca 3'ü yakalanıyordu).
  Hedef "bir sonraki saatteki değişim" olarak değiştirildi.

## Sınırlar

- Veri **sentetiktir**; makaledeki vaka verisi değildir. Sonuçlar makaleyi doğrulamaz, mekanizmanın nasıl çalıştığını gösterir.
- Önce/sonra karşılaştırması simülasyondur; uyarı gelen arızanın önleyici bakımla önlendiği varsayılır (iyimser).
- UiPath yerine Python botları kullanılmıştır; gerçek e-posta gönderimi yerine `.eml` dosyaları üretilir (Outlook ile açılabilir).

## Çalıştırma

```bash
pip install -r requirements.txt
python run_live.py          # simülasyon + eğitim + 6 aylık canlı döngü (~2 dk)
python kpi.py               # KPI'lar ve grafikler
python rapor_sekilleri.py   # mimari diyagramlar ve istatistikler
```

Çıktılar `cikti/` klasörüne yazılır.

## Kaynak

Patrício, L., Varela, L. ve Silveira, Z. (2025). Proposal for a sustainable model for integrating robotic process
automation and machine learning in failure prediction and operational efficiency in predictive maintenance.
*Applied Sciences, 15*(2), 854.

---
**Arda Akar** · Endüstri Mühendisliği, Dokuz Eylül Üniversitesi
