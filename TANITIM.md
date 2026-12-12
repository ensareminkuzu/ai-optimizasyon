# AI Kodlama Ajanında Token Tasarrufu ve Kalite: Ne Yaptım, Ne Kazandım

Bu dosya tek başına okunabilir. Bir Laravel projesinde (Claude Code ile, yaklaşık iki haftalık yoğun kullanım) denediğim ve ölçtüğüm yöntemleri anlatır. Sonundaki **"Ajanına ver"** bölümünü kendi yapay zeka ajanına göstererek bunlardan hangilerinin senin projen için mantıklı olduğunu değerlendirtebilirsin.

## Temel fikir

Ajan her çağrıda tüm konuşmayı yeniden okur. Konuşmaya giren her satırın bedeli sonraki her çağrıda tekrar ödenir. Ölçtüğümde maliyetin yaklaşık üçte ikisi, aynı bağlamın tekrar tekrar okunmasından geliyordu. Bu yüzden en büyük kaldıraç kısa cevaplar değil, **kısa bağlam**.

Fiyat ağırlıkları (girdi = 1): cache'ten okuma 0.1, cache'e yazma 1.25-2, çıktı 5.

## Sonuçlar (tek proje, kendi ölçümüm)

| Metrik | Önce | Sonra |
| --- | --- | --- |
| Çağrı başına maliyet (birim) | 34.5k | ~22-25k |
| Çağrı başına bağlam (token) | ~200-230k | ~125-150k |
| Hatırlatıcı notların toplam maliyete etkisi | - | %0.05 |
| Değişiklik yapıp kayıt düşmeyen istekler | 50'de 14 | otomatik hatırlatıcı eklendi |

## Token tasarrufu için yaptıklarım

1. **Yeni oturum mu, devam mı kararı.** Uzun bir oturumda yeni iş gelince ajan tahmini çağrı sayısını ve eşiği tek satırla yazar. Eşiği aşan işler için devir notuyla yeni oturuma geçilir. Örnek eşik: bağlam 140k'daysa 17 çağrıdan uzun işler yeni oturumda daha ucuz. 1 saat bekleyip cache soğuduysa yeni işler neredeyse her zaman yeni oturumda daha ucuz.
2. **Kısa devir notu şablonu.** Yaklaşık 1500 token'lık bir not: hedef, verilmiş kararlar, tam dosya ve satır, okunacaklar, yapılmayacaklar, doğrulama. Kötü bir not, yeni oturuma her şeyi baştan keşfettirir.
3. **Proje haritası.** Koddan kolayca çıkmayan bilgiler tek dosyada durur: yetki kuralları, alan kuralları, hangi modül hangi dosyalardan oluşuyor, açık kararlar. Ajan bunun yalnızca çekirdeğini ve işle ilgili modülü okur (19.6 KB yerine ~8.5 KB). Route ve şema gibi bilgiler haritaya yazılmaz, koddan komutla alınır.
4. **Önce ara, sonra yalnızca o satırları oku.** Aynı dosya tekrar okunmaz. Bağımsız okumalar tek mesajda yapılır.
5. **Büyük komut çıktısını kırpma.** 4k token'ı aşan çıktının yalnızca başı ve sonu ajana gider, tamamı diske yazılır. Testler önce filtreli, en sonda bir kez tam takım halinde çalıştırılır.
6. **Geniş aramaları ucuz modele verme.** "Bu nerede kullanılıyor" gibi taramaları daha ucuz modelde çalışan, salt okuma yapan bir alt ajan yapar. Ana bağlama yalnızca sonuç döner.
7. **Ajan talimatlarını İngilizce yazma.** Her çağrıda yüklenen dosyalar İngilizce olunca daha az token tutar. Ajan kullanıcıya yine Türkçe cevap verir.
8. **Kullanılmayan skill ve bağlayıcıları kapatma.** Her biri her çağrıda sabit yük demek.
9. **Modeli oturum başında seçme.** Oturum ortasında model değiştirmek tüm cache'i yeniden yazdırır.
10. **Tarayıcıda ekran görüntüsü yerine sayfa metniyle doğrulama.** Görsel karar gerekmedikçe ekran görüntüsü alınmaz.

## Kalite için yaptıklarım

1. **Katmanlı talimat yapısı.** Her bilgi tek yerde durur:
   - Her çağrıda yüklenen kısa kural dosyası
   - Proje haritası
   - Yalnızca ilgili işte okunan alan dokümanları (ör. UI sistemi)
   - İhtiyaç olunca çağrılan skill'ler: backend kontrol listesi, UI/erişilebilirlik incelemesi, güvenlik denetimi
2. **"Tasarruf için tahmin yürütme" sınırı.** Emin değilse ajan dosyayı okur, testi çalıştırır.
3. **Onay kapısı.** Arayüz işlerinde önce 3 tasarım versiyonu sunulur, seçim yapılmadan kod yazılmaz.
4. **Zorunlu değişiklik kaydı.** Her değişiklikte değişen dosyalar, ne, neden, test ve risk yazılır. Ajan yazmayı unutursa tur sonunda bir kez uyarılır.
5. **Harita denetimi.** Bir script haritadaki dosyaların var olduğunu ve her dosyanın bir modüle ait olduğunu kontrol eder. Dosya düzenlendikten sonra otomatik çalışır.
6. **Skill kabul kuralı.** Dışarıdan bulunan bir skill ya da talimat toptan eklenmez. Okunur, projeye uyarlanır, gereksiz kısımlar atılır. Token maliyeti faydasına değmiyorsa hiç eklenmez.
7. **Ölçüm.** Her istekten sonra bir script gerçek kullanım sayılarından maliyet raporu çıkarır. Bir başka script de her kural değişikliğinin öncesini ve sonrasını karşılaştırır. Kanıtı olmayan kural kalmaz.

## Bilerek yapmadıklarım

- **Hafıza eklentileri:** Her oturuma 2-6k token, ek model çağrıları, arka plan servisi ve gizli bilgi kaydetme riski getiriyorlardı. Yerine şu kural kondu: önemli bilgi oturum bitmeden kalıcı bir yere yazılır.
- **Otomatik repo haritası ve LSP araçları:** Önlenebilir yeniden keşif, toplam maliyetin yalnızca %1-1.5'i çıktı.
- **Okuma engelleme kuralı:** Engellenecek okumaların hepsi bilinçli hata ayıklamaydı.

## Uyarılar

- Sayılar tek bir projeden ve tek bir harness'tan (Claude Code) geliyor. Sabitler (eşikler, oturum açılış maliyeti) senin ortamında farklı olabilir.
- Otomatik hatırlatıcılar hook desteği ister. Hook yoksa aynı kurallar talimat olarak yazılabilir.

---

## Ajanına ver

Aşağıdaki metni bu dosyayla birlikte kendi ajanına gönder:

```
Read TANITIM.md. It describes token-saving and quality practices someone used with an AI coding agent, with their measured results.
Evaluate each practice for MY current project and MY harness. Do not change any file.

1. First inspect briefly: which harness/model you are, what it supports (rules file, hooks, sub-agents, memory, prompt caching), the project's stack and size, existing rules files.
2. Then output one table, in my language:
   | Practice | Verdict: Adopt / Adapt / Skip | Why, for this project | Expected gain | Cost (setup + tokens per call) |
3. After the table: the top 3 to do first, and anything that needs a measurement before deciding.
Be critical: skip what does not pay off for a project of this size or a harness without the needed feature. Do not install or add anything until I approve.
```
