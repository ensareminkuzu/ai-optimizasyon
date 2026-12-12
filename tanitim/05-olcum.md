# 05 - Ölçüm

Kanıtı olmayan kural, talimat dosyasını şişirir. Her kural ya bir ölçüme dayanarak eklendi ya da sonradan ölçüldü. İşe yaramayan kural kaldırılır ya da değiştirilir.

## 5.1 İstek bazında maliyet raporu (`token_report.py`)

Her yanıtın sonunda arka planda (async) çalışan bir hook. Tahmin değil, **gerçek API kullanım sayaçlarını** okur. Claude Code transcript'i (`.jsonl`) her çağrının input, cache okuma, cache yazma ve output sayılarını tutuyor.

Ürettiği dosyalar:
- **`reports/<oturum>.md`:** Her istek için ayrı bir bölüm.
  - Adım özeti: anlama + plan, okuma/arama, kod yazma, test/derleme, tarayıcı, alt ajan, görev listesi, cevap yazma, bağlam sıkıştırma. Her adımın çağrı sayısı ve birim maliyeti.
  - Ardından her API çağrısı, kullandığı araçlar ve sonuç boyutuyla birlikte.
- **`reports/<oturum>.csv`:** Çağrı başına bir satır, analiz için.
- **`reports/index.csv`:** Tüm oturumlardaki her istek tek satırda.
- **`reports/calibration.csv`:** Karar satırındaki tahmin ile gerçek çağrı sayısının karşılaştırması (bkz. `01` 1.5).

Raporlar prompt alıntıları içerdiği için git'e girmez.

Bu rapor bana şunları gösterdi:
- Maliyetin %62-65'inin cache okuma olduğunu
- Büyük araç çıktılarının bağlamı kalıcı olarak büyüttüğünü
- Explore ajanının pahalı modelde çalıştığını
- Bazı isteklerde değişiklik kaydının hiç yazılmadığını

Bu bulguların her biri bir kurala ya da hook'a dönüştü.

Script: [scriptler/token_report.py](scriptler/token_report.py)

## 5.2 Dönem karşılaştırması

Ayrı bir script (bu klasörde yok, mantığı aşağıda) bir kuralın işe yarayıp yaramadığını ölçüyor:
1. Token kurallarını ya da araçlarını değiştiren her commit bir **dönem** başlatır.
2. Transcript'lerdeki her istek, yapıldığı tarihteki döneme yerleştirilir ve kaba bir iş türüne ayrılır (UI, meta, uygulama).
3. Her dönem için çağrı başına birim, çağrı başına bağlam, cache yazma ve output payı, istek başına çağrı sayısı ve alt ajan maliyeti yazılır. Hook notlarının toplam maliyeti de ayrıca hesaplanır.

Bunun çalışması için araç değişiklikleri ayrı commit'lerle (`chore:`/`docs:`) atılmalı.

## 5.3 Ölçülen sonuçlar

| Metrik | Önce | Sonra |
| --- | --- | --- |
| Çağrı başına birim | 34.5k | ~22-25k |
| Çağrı başına bağlam | ~201-229k | ~125-150k |
| Hook notlarının toplam maliyete eklediği | - | %0.05 |
| Önlenebilir yeniden keşfin toplam maliyetteki payı | - | ~%1-1.5 (harita sayesinde düşük) |
| Değişiklik kaydı olmayan düzenleme istekleri | 50'de 14 | hook eklendi |

**Dikkat: bu tablo çağrı başına.** Çağrı başına maliyetin düşmesi, iş başına maliyetin aynı oranda düştüğünü kanıtlamaz. Eskiden 10 çağrıda biten bir iş artık 16 çağrıda bitiyorsa kazanç kaybolur. Dönem karşılaştırması istek başına çağrı sayısını da hesaplıyor ama bu tabloda yer almıyor. Kendi ölçümünde **istek (iş) başına toplam birimi** de karşılaştır; asıl hedef bu. Ham ölçüm verisi proje kayıtlarına bağlı olduğu için klasörde paylaşılmadı.

## 5.4 Ölçüm alışkanlıkları

- Bir araç değişikliğinden hemen sonra değil, **birkaç gerçek işten sonra** ölç.
- Yalnızca tahmin edilen etkiyi "ölçülmedi" diye işaretle. Örnek: "İngilizce talimat ~%25 daha az token (tahmin)".
- Sabit yükü (yeni oturumun ilk çağrısındaki bağlam) her yeni eklentiden sonra kontrol et.
- Tahmin ve gerçek çağrı sayısı tablosuna bakarak iş büyüklüğü tablosunu güncelle.
