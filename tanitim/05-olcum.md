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

**Dikkat: bu tablo çağrı başına.** Çağrı başına maliyetin düşmesi, iş başına maliyetin aynı oranda düştüğünü kanıtlamaz. Eskiden 10 çağrıda biten bir iş artık 16 çağrıda bitiyorsa kazanç kaybolur. Kendi ölçümünde **istek (iş) başına toplam birimi** de karşılaştır; asıl hedef bu. Ham ölçüm verisi proje kayıtlarına bağlı olduğu için klasörde paylaşılmadı.

Dönem karşılaştırmasının iş başına sonuçları (tüm istekler, 136 istek):

| Metrik | Önce | Sonra |
| --- | --- | --- |
| İstek başına çağrı | 13.5 | ~4.6-6.3 |
| İstek başına medyan birim | 237k | ~52-119k |

İstek başına çağrı sayısı da düştüğü için iş başına kazanç çağrı başına kazançtan büyük. Ama bu tablo tüm iş türlerini karıştırıyor; sonraki isteklerin çoğu araç ayarı olduğu için işler küçülmüş de olabilir. Bu yüzden aynı iş türünde ayrıca ölçüldü.

### Arayüz işleri (aynı iş türü, 14 gerçek arayüz işinden sonra)

Kurallardan önceki dönem ile son dönem (harita denetimi ve değişiklik kaydı hook'larından sonra) karşılaştırması:

| Metrik (arayüz işleri) | Önce (15 istek, 358 çağrı) | Sonra (31 istek, 385 çağrı) |
| --- | --- | --- |
| Çağrı başına birim | 36.2k | 20.4k (-%44) |
| Ortalama bağlam | 253k | 116k (-%54) |
| İstek başına çağrı | 23.9 | 12.4 |
| İstek başına medyan birim | 659k | 154k (-%77) |

- Cache yazma payı arttı (%15.6 → %25.8), çünkü oturumlar daha sık bölündü. Yine de net kazanç.
- İş büyüklükleri dönemler arasında farklı, bu yüzden en güvenli rakam çağrı başına olan (-%44).

### Arayüz işlerinde iş başına maliyet ve kalite

İstek başına rakamlar bir işin birden fazla istekten oluştuğunu hesaba katmıyor. Bu yüzden istekler elle işlere ayrıldı: bir teslim (yaklaşık bir değişiklik kaydı) = bir iş. İşe ait bağlam sıkıştırma devamları, onaylar ve giriş kontrolleri de işe dahil edildi.

Kaliteyi ölçmek için kullanıcının düzeltme istekleri elle işaretlendi:
- **Gerçek düzeltme:** Kullanıcı, ajanın daha önce teslim ettiği işte bir hata ya da karşılanmamış bir istek bildiriyor ("istediğim gibi olmadı", "ilk açılışta kaydırma çıkmasın").
- **Zevk düzeltmesi:** Kullanıcı teslim edilen sonucu beğenmiyor ("bu yazıyı beğenmedim kaldır").

| Metrik (arayüz işleri) | Önce (9 iş, 24 istek, 457 çağrı) | Sonra (14 iş, 33 istek, 396 çağrı) |
| --- | --- | --- |
| İş başına çağrı (medyan) | 54 | 26 (-%52) |
| İş başına birim (medyan) | 1.33M | 431k (-%68) |
| İş başına birim (ortalama) | 1.74M | 577k (-%67) |
| İş başına gerçek düzeltme | 0.22 (2) | 0.29 (4) |
| Zevk düzeltmesi | 2 | 1 |
| Test çalıştırılan iş / son testi geçen | 6/9, 6/6 | 10/13, 10/10 |

- Bu gözlemsel karşılaştırmada iş başına maliyet yaklaşık üçte iki düştü. Ama bunun ne kadarının kurallardan, ne kadarının işlerin küçülmesinden geldiği bu ölçümle ayrılamıyor. Aşağıdaki kontrollü deney, kısa ve tek işlik oturumlarda tasarruf görmedi.
- Kalitede ölçülebilir bir değişiklik yok. 2'ye karşı 4 gerçek düzeltme bu örneklemde rastlantı sınırında: iki katından küçük bir fark bu kadar az işle ayırt edilemez. Yani "kalite düşmedi" değil, "kalite düşüşü görülmedi" demek doğru.
- Önceki "~20 iş" sayısı fazlaydı. Elle sayınca 14 iş (33 istek) çıktı.
- **Bu kontrollü bir deney değil, gözlemsel bir karşılaştırma.** Önce ve sonra farklı işler yapıldı. Önceki işler daha büyük yeniden tasarımlardı (yeni tasarım dili), sonrakiler daha hedefli ekranlar.
- Düzeltmeleri anahtar kelimeyle bulan bir kural, elle işaretlenen 8 düzeltmenin 7'sini buldu ama 2 yanlış eşleşme verdi. Bu yüzden kural yalnızca aday göstermek için kullanılıp etiketler elle konmalı.

### Kontrollü deney: kısa, tek işlik oturumlar

Gözlemsel ölçümde önce ve sonra farklı işler yapıldığı için, aynı işler iki düzenle ayrıca yaptırıldı.

**Düzenek:**
- Aynı kod, aynı istek metni, aynı model. Her koşu yeni bir oturumda başladı ve koşu sırasında kullanıcı hiç yazmadı.
- Yalnızca ajan düzeni farklıydı:
  - **A (eski):** Kurallardan önceki kural dosyası ve harita; hook, arama ajanı ve skill kısıtlaması yok.
  - **B (güncel):** Bu klasördeki yöntemlerin tamamı.
- Her kol, uzak deposu olmayan ayrı bir kopyada çalıştı. Kopya her koşudan önce kod, veritabanı ve proje hafızasıyla birlikte sıfırlandı.
- 2 gerçek iş × 2 kol × 2 koşu yapıldı ve kolların sırası dönüşümlü tutuldu.

| İş | A: koşu başına birim | B: koşu başına birim | B'nin farkı |
| --- | --- | --- | --- |
| Üst paneli sabitleme (CSS) | 231k, 234k (ort. 233k) | 272k, 340k (ort. 306k) | +%31 |
| Dekontu sayfada önizleme (controller, 4 görünüm, test) | 220k, 235k (ort. 228k) | 150k, 162k (ort. 156k) | -%32 |
| İlk çağrıdaki bağlam (sabit yük) | 62k | 58k | -%6 |
| Ortalama bağlam | 79-81k | 67-75k | -%10-15 |

- **Maliyet:** Bu işlerde iki düzen başa baş (koşu başına ortalama 230k'ya karşı 231k). B üst panelde, sayfayı tarayıcıda kaydırarak kontrol ettiği için daha fazla harcadı; çağrı başına yine daha ucuzdu. Dekontta daha az dosya okuyup daha az çağrıda bitirdi.
- **Kalite:** Sekiz koşunun hepsinde testler geçti. Üst panelde dört koşunun kodu birebir aynı çıktı. Dekontta dört çözüm de işlevsel olarak eşit.
  - Kör bir puanlama yapıldı: doğruluk, güvenlik, test, kullanıcı deneyimi ve sadelik, her biri 0-2 puan. Tek değerlendirici vardı ve kollar puanlamadan sonra açıldı.
  - İki çiftte de A 10 üzerinden yarım puan önde çıktı. A'nın daha uzun süren koşuları daha geniş testler (güvenlik testi, yönetici erişimi) ve ekran okuyucu metinleri yazdı.
  - Fark küçük ve rastlantı sınırında, ama maliyet ile titizlik arasında bir takas olabileceğine işaret ediyor.
- **Ne gösteriyor:** Kısa, tek işlik oturumlarda kurallar ölçülebilir bir tasarruf sağlamıyor, kaliteyi de bozmuyor.
- **Ne göstermiyor:** Gözlemsel ölçümdeki büyük iş başına kazancın kaynağı büyük olasılıkla uzun oturumlarda bağlamın küçülmesi (253k → 116k). Bu deneyde bağlam 87k'yı hiç geçmedi, yani o durum test edilmedi. Uzun oturumlu bir deney yapılana kadar bu bir varsayım olarak kalıyor.
- **Sınırlar:** 2 iş ve kol başına 2 koşu var. Bir koşuda, ajanın turu bittikten sonra kullanıcı mesajı gelmişti; ölçüme katılmadı. Değerlendirici, puanlama ölçütlerini yazmadan önce diff'leri görmüştü (hangisinin hangi kola ait olduğunu değil).

### İş türü sınıflandırmasına dikkat

İlk ölçümde arayüz isteklerinin yarısı yanlışlıkla "meta" (kural/araç işi) sayılmıştı ve arayüz işlerinin kurallardan sonra hiç olmadığı sanılmıştı. Sebep: iş türü, istek metnindeki ilk eşleşen anahtar kelimeyle belirleniyordu. Tek başına "oturum" ya da "commit" kelimesi, ya da devir notunda geçen `AGENTS.md`/`CHANGELOG` adları isteği yanlış türe atıyordu. Düzeltme: her türün kaç farklı anahtar kelimeyle eşleştiğini sayıp en yükseğini seçmek.

## 5.4 Ölçüm alışkanlıkları

- Bir araç değişikliğinden hemen sonra değil, **birkaç gerçek işten sonra** ölç.
- Yalnızca tahmin edilen etkiyi "ölçülmedi" diye işaretle. Örnek: "İngilizce talimat ~%25 daha az token (tahmin)".
- Sabit yükü (yeni oturumun ilk çağrısındaki bağlam) her yeni eklentiden sonra kontrol et.
- Tahmin ve gerçek çağrı sayısı tablosuna bakarak iş büyüklüğü tablosunu güncelle.
- Gözlemsel bir kazancı genellemeden önce küçük bir kontrollü denemeyle sına: aynı kod, aynı istek, iki düzen, uzak deposu olmayan ayrı kopyalar. Sonucun hangi durumu kapsadığını da yaz (kısa ya da uzun oturum).
- Tasarruf ölçerken bir kalite göstergesi de ölç (iş başına düzeltme isteği, teslimde test sonucu). Aksi halde tasarrufun kaliteden mi geldiği bilinmez.
- Çağrı başına rakamların yanında **iş başına** rakamları da (istek başına çağrı, istek başına medyan birim) iş türüne göre raporla.
- İş türüne göre rakamlara güvenmeden önce istekleri türleriyle listeleyip birkaçını gözle kontrol et. Anahtar kelimeyle sınıflandırma kolayca yanılır.
