# 01 - Maliyet Modeli ve Oturum Yönetimi

## 1.1 Token maliyeti nasıl oluşur?

Ajanın her adımı bir **API (model) çağrısıdır**: model bir cevap üretir, bu cevapta bir ya da birkaç araç kullanımı (dosya okuma, komut) olabilir, sonuçlar bir sonraki çağrıya girer. Birbirinden bağımsız araçlar tek çağrıda paralel kullanılabilir; bu yüzden araç sayısı ile çağrı sayısı aynı şey değildir. Tek bir isteğin içinde 5-80 çağrı olabilir. Her çağrıda model **konuşmanın tamamını** baştan okur: sistem talimatları, araç tanımları, o ana kadarki tüm mesajlar ve araç çıktıları.

Prompt caching sayesinde daha önce okunmuş kısım ucuza okunur, ama bedava değildir. Anthropic fiyat yapısındaki göreli ağırlıklar (girdi = 1):

| Kalem | Ağırlık | Açıklama |
| --- | ---: | --- |
| Yeni girdi (cache'siz) | 1 | Cache'te olmayan yeni metin |
| Cache okuma | 0.1 | Önceki çağrıda cache'e yazılmış bağlam |
| Cache yazma (5 dk) | 1.25 | Yeni bağlamın cache'e yazılması |
| Cache yazma (1 saat) | 2 | Claude Code masaüstünde kullanılan süre |
| Çıktı (düşünme dahil) | 5 | Modelin yazdığı her şey |

Buna göre bir çağrının yaklaşık maliyeti şöyle hesaplanır:

```
çağrı ≈ 0.1 × bağlam  +  yeni eklenen metin × (1.25-2)  +  5 × çıktı
```

**Ölçüm:** Kendi projemde maliyetin %62-65'i cache okumadan, yani aynı bağlamın her çağrıda yeniden okunmasından geliyordu. Ortalama bağlam ~200k token'dı. Bu durumda tek bir çağrı, hiçbir şey yazmasa bile ~20k birim tutuyor.

**Sonuç:** Konuşmaya giren her satır, sonraki *her* çağrıda yeniden ödeniyor. 10k token'lık bir komut çıktısı sonradan 30 çağrı daha yapılırsa 10k × 0.1 × 30 = **30k birim** ek maliyet demek. Bu yüzden:
- En büyük kaldıraç bağlamı kısa tutmak. Cevapları kısaltmanın etkisi çok daha küçük.
- Büyük bir şey bağlama bir kez girdiyse iki yol var: o oturumu kısa bitirmek ya da yeni oturuma geçmek.

## 1.2 Cache davranışı: iki tuzak

1. **Cache süresi dolar.** Claude Code masaüstünde süre 1 saat. Uzun bir aradan sonraki ilk çağrı tüm bağlamı yeniden yazar, yani ~2 × bağlam birim tutar. 150k'lık bir oturuma 1 saat sonra dönmek tek başına ~300k birim demek.
2. **Model değiştirmek cache'i sıfırlar.** Oturum ortasında model ya da fast mode değiştirilirse tüm bağlam yeniden yazılır (~2 × bağlam). Model oturum başında seçilmeli. Efor (effort) seviyesini değiştirmek ise 5.5 modellerinde cache'i bozmuyor.

## 1.3 Yeni oturuma geçmenin maliyeti

Yeni oturum bedava değil, çünkü sabit bir yükle başlıyor: sistem promptu, araç tanımları, skill listesi, `AGENTS.md`. Kendi ölçümlerim:

| Kalem | Değer |
| --- | --- |
| Yeni oturumun sabit yükü | ~72k token |
| Yeni oturumun açılış maliyeti | ~66k birim |
| Eski oturumda devir notunu yazmak | ~20k birim |
| **Toplam geçiş maliyeti (`SWITCH`)** | **~85k birim** |
| İyi bir devir notuyla yeni oturumun çalışma bağlamı (`BASE_NEW`) | ~90k token |

## 1.4 Eşik formülü: kaç çağrıdan sonra yeni oturum kârlı?

Kalan iş N çağrı sürecekse iki seçeneğin maliyeti:

- **Devam etmek:** N × 0.1 × mevcut bağlam
- **Yeni oturuma geçmek:** SWITCH + N × 0.1 × BASE_NEW

İkisini eşitlersek, cache sıcakken (son yanıttan bu yana 60 dakikadan az geçmişse):

```
N = SWITCH / (0.1 × (bağlam − BASE_NEW))
```

| Mevcut bağlam | 120k | 140k | 160k | 200k | 250k |
| --- | ---: | ---: | ---: | ---: | ---: |
| Eşik (çağrı) | 29 | 17 | 13 | 8 | 6 |

**Örnek:** Bağlam 150k ve yeni iş tahminen 20 çağrı olsun. Eşik 85000 / (0.1 × 60000) ≈ 15 çıkıyor. 20 > 15 olduğu için yeni oturum daha ucuz:
- Devam: 20 × 15k = 300k birim
- Geçiş: 85k + 20 × 9k = 265k birim

**Cache soğuksa** (60 dakikadan uzun ara verildiyse), devam etmenin ilk çağrısı zaten tüm bağlamı yeniden yazacak. Bu yüzden formül değişiyor:

```
N = (SWITCH − 1.9 × bağlam) / (0.1 × (bağlam − BASE_NEW)),   en az 1
```

Bağlam ~45k'ın üstündeyse sonuç hep 1 çıkıyor. Yani uzun bir aradan sonra gelen *yeni* bir iş, hangi büyüklükte olursa olsun, yeni oturumda daha ucuz.

## 1.5 Çağrı sayısı nasıl tahmin ediliyor?

Formülün iki girdisi var: **bağlam** (hook ölçüyor) ve **N** (model tahmin ediyor).

### N'yi kim belirliyor?
Ajanın kendisi, isteğin kapsamına bakarak. Kural dosyasında, geçmiş oturumlardan **ölçülmüş iş büyüklükleri** referans olarak duruyor:

| İş türü | Ölçülen çağrı sayısı |
| --- | ---: |
| Commit / küçük düzeltme | 3-10 |
| Tek rol için tarayıcı testi | 3-14 |
| Küçük özellik + test | ~22 |
| Tek ekran tasarımı (3 versiyon + uygulama) | 15-30 |
| Çok ekranlı yeniden tasarım / birden fazla istek | 60-80 |

Model bu tabloya ve isteğin içeriğine bakarak bir tahmin yapar. Örneğin: "2 dosya okunacak, 3 dosyada düzenleme, 1 test, kapanış → ~10 çağrı".

### Bağlamı kim ölçüyor? (`context_guard.py` hook'u)
Model kendi bağlamının ne kadar büyük olduğunu göremez. Bunu her yeni prompt'ta bir hook ölçer:

1. Hook, transcript'teki son API çağrısının kullanım sayaçlarını okur: input + cache okuma + cache yazma = gerçek bağlam.
2. Bağlam 110k'ın altındaysa hiçbir şey yapmaz. Not eklenmez, token harcanmaz.
3. Üstündeyse formülle eşiği hesaplar ve modele ~80 token'lık kısa bir not ekler: `[context] ~140k tokens, cache warm. If this prompt is a new task estimated at 17+ calls, a new session is cheaper...`
4. Son yanıttan bu yana 60 dakikadan fazla geçmişse soğuk formülü kullanır. Ayrıca kullanıcıya da "bu oturum X dakikadır bekliyordu, bağlam yeniden yazılacak" mesajını gösterir.
5. Bağlam sıkıştırılmışsa (compact) not vermez, çünkü ölçüm yanıltıcı olur.

### Karar satırı
Her yeni istekte ajanın ilk mesajı tek bir satırla başlar:

```
Session decision: ~12 calls, threshold 17 -> continue (follow-up to the current task)
```

- **N < eşik** → devam.
- **N > eşik** → ajan yeni oturum önerir ve iki seçeneğin tahmini maliyetini tek satırda yazar. Karar kullanıcının.
- **Not gelmediyse** (bağlam küçükse) eşik yazılmaz ("none") → devam.
- Not, süren işin parçası olan bir prompt'ta (düzeltme, devam) yok sayılır. Eşik yalnızca *yeni* işler için anlamlı.

Satırın formatı sabit, çünkü bir script (`token_report.py`) bu satırı okuyup tahmini gerçek çağrı sayısıyla karşılaştırıyor (`calibration.csv`). Böylece tahminlerin ne kadar şaştığı ölçülüyor ve iş büyüklüğü tablosu güncellenebiliyor.

**Her istekte yazmak bir kalibrasyon dönemi içindir.** Satır sohbete her seferinde bir satır teknik bilgi ekliyor. İş büyüklüğü tablosu oturduktan sonra (ya da ölçüm scripti yoksa) satırı yalnızca bağlam notu geldiğinde, yani karar gerçekten önemli olduğunda yazdırmak yeterli.

### Yanlış anlaşılmaya açık bir nokta: "kapsam büyükse az çağrıda da yeni oturum önerir mi?"
Doğrudan hayır. Karar yalnızca iki sayıya bakar: N ve eşik. Ama kapsamın etkisi dolaylı yoldan üç şekilde ortaya çıkar:

1. **Büyük çıktılar bağlamı büyütür, eşik düşer.** Örneğin bağlam 120k'dan 200k'ya çıkınca eşik 29'dan 8'e iner. Böylece önceden "devam" denecek 10 çağrılık bir iş artık "yeni oturum" kararına döner. `output_guard.py` hook'u bu büyümenin bir kısmını en baştan engelliyor (bkz. `02`).
2. **Uzun aradan sonra eşik 1'e düşer.** Cache soğuksa, tek çağrılık yeni bir iş bile yeni oturumda daha ucuz çıkar.
3. **Bölme kuralı çağrı sayısından bağımsız tetiklenir.** Toplam tahmin ~40 çağrının üstündeyse ve iş bağımsız parçalara ayrılabiliyorsa, eşik ne olursa olsun ajan işi ayrı oturumlara bölmeyi önerir (bkz. 1.7).

## 1.6 Devir notu (handoff)

Yeni oturuma geçerken kötü bir not, yeni oturuma her şeyi baştan keşfettirir ve tasarruftan fazlasını harcatır. Bu yüzden not bir şablonla yazılıyor: [sablonlar/SESSION_HANDOFF.template.md](sablonlar/SESSION_HANDOFF.template.md). Not ~1500 token'ı geçmemeli ve şu bölümlerden oluşur:

- **Hedef ve bitti tanımı:** Ölçülebilir bir sonuç.
- **Kararlar:** Kullanıcının onayladığı seçimler, kendi ifadesiyle. Reddedilen seçenekler ve nedenleri. Bunlar yeni oturumda yeniden sorgulanmaz.
- **Çalışılacak yer:** Tam dosya yolu ve satır aralığı, her birinin yanında ne değişeceği. Kod dökülmez.
- **Okuma listesi:** Yalnızca bunlar okunur, beklenen okuma sayısı da yazılır.
- **Yapma listesi:** Dokunulmayacak dosyalar ve kapsam dışı işler.
- **Doğrulama:** Test komutu, tarayıcıda hangi sayfa ve rol, giriş bilgisinin nerede olduğu.
- **Eksik bilgi olursa:** Önce listedeki dosyalarda arama yapılır, sonra başlatan oturuma tek soru sorulur. Geniş keşif yapılmaz.

Göndermeden önce dört soruluk bir kontrol yapılır:
1. Yeni oturum yalnızca kural dosyası + harita + bu notla ilk 3 çağrıda düzenlemeye başlayabilir mi?
2. Kararlar ve reddedilenler yazılı mı?
3. Yollar güncel mi?
4. Notta konuşma özeti yerine yalnızca işin gerektirdiği bilgi mi var?

Not İngilizce yazılır (daha az token) ve "Reply to the user in Turkish." satırıyla başlar. Bu, devir başına ~4000 birim tasarruf sağlıyor (tahmin).

## 1.7 Bölme kuralı

- **Böl:** Toplam tahmin ~40+ çağrı ve parçalar bağımsız. Yani farklı dosyalara dokunuyorlar, sıraları önemsiz ve biri diğerinin sonucunu beklemiyor.
- **Bölme:** Aynı dosyalara dokunan, aynı değişiklikte birlikte inmesi gereken ya da birbirine bağlı parçalar. Bunlar tek oturumda kalır ya da sırayla devredilir.
- **Paralel oturumlar aynı klasörde çalışacaksa:**
  - Her not "yalnızca şu dosyalar" der.
  - Commit ve branch değişikliği yapılmaz.
  - Her oturum değişiklik kaydını eklemeden hemen önce dosyayı yeniden okur.
- **Kontrol/test adımı bölünmez.** Parçalar bitince işi başlatan oturumda yapılır.

## 1.8 Çıkmazdan geri dönüş

Başarısız bir deneme bağlamı büyük çıktılarla doldurduysa, devam etmek ya da sıkıştırmak (compact) yerine o denemenin öncesine geri sarmak (`/rewind`) daha ucuz. Sıkıştırma da bir çağrıdır, bilgi kaybettirir ve gereksiz çıktının izini taşımaya devam eder.

## 1.9 Kendi ortamında yeniden ölç

`SWITCH`, `BASE_NEW` ve iş büyüklüğü tablosu benim ortamıma ait. Sabit yük; skill, bağlayıcı ve MCP sayısına göre değişir. Birkaç gerçek iş yaptıktan sonra `token_report.py` raporlarından bu değerleri yeniden hesapla. Harness'ında cache yoksa "devam" ile "yeni oturum" arasındaki fark daha da büyür ve kısa oturumların önemi artar.
