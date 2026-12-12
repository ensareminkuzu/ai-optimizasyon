# 02 - Okuma Disiplini ve Çıktı Kontrolü

Bağlama giren şeylerin büyük kısmı iki kaynaktan gelir: **okunan dosyalar** ve **araç çıktıları**. İkisi de bir kez girdi mi, oturumun sonuna kadar her çağrıda yeniden ödenir (bkz. `01`).

## 2.1 Proje haritası (`PROJECT_MAP.md`)

### Problem
Ajan her yeni oturumda "bu proje nasıl çalışıyor, bu iş hangi dosyalarda" sorusunu baştan keşfeder. Bunun için klasör listeleri, aramalar ve gereğinden fazla dosya okur.

### Çözüm
Tek bir dosyada yalnızca **koddan kolayca çıkmayan** bilgiler durur:
- Yetki ve kapsam kuralları: kim neyi görür, hangi kayıt hangi organizasyona ait.
- Alan kuralları (domain rules): "aidat ayda bir kez", "sertifika süresi 2 yıl" gibi.
- **Modül → dosya listeleri:** Her modülün controller, view, test ve seeder dosyaları.
- Açık kararlar ve bilinen riskler, eksik testler.

Bilerek **yazılmayanlar** route listesi, model alanları ve veritabanı şeması. Bunlar kopyalanınca eskiyor. Haritanın 2. bölümünde bunları koddan alan komutlar duruyor (`php artisan route:list` vb.).

### Bölüm bölüm okuma
Harita 9 bölümden oluşur:
- 1-7: Çekirdek (özet, komutlar, kapsam kuralları, ortak dosyalar, modül indeksi, açık kararlar, riskler)
- 8: Modül blokları
- 9: Bakım kuralları

Ajan tüm dosyayı değil, çekirdeği ve yalnızca işle ilgili modül bloğunu **tek komutla** okur:

```
sed -n -e '1,/^## 8\. Modules/p' -e '/^### Orders/,/^##/p' PROJECT_MAP.md
```

Bunun çalışması için modül başlıkları yalnızca `###` kullanır ve her başlığın ilk kelimesi benzersizdir.

- **Kazanç:** Her işte okunan harita 19.6 KB'tan ~8.5 KB'a indi. Ayrıca İngilizce yazıldığı için daha az token tutuyor.
- **Denetim sonucu:** 187 yolun hiçbiri eskimemişti. Düzenlemeden önceki keşif çağrısı sayısının medyanı 1'di.

Şablon: [sablonlar/PROJECT_MAP.template.md](sablonlar/PROJECT_MAP.template.md)

### Ne zaman gerek yok?
Küçük projelerde (birkaç düzine dosya) harita bakım maliyetine değmeyebilir. Ölçütüm şuydu: önlenebilir yeniden keşif toplam maliyetin anlamlı bir kısmıysa haritayı yaz.

## 2.2 Okuma kuralları

Hepsi kural dosyasında (`AGENTS.md`) kısa maddeler halinde duruyor:

- **Önce ara, sonra satır aralığı oku.** `rg -n "kelime"` ile yeri bul, sonra yalnızca o satır aralığını oku. 2000 satırlık bir dosyayı baştan sona okumak yerine 40 satır.
- **Bağımsız okumaları paralel yap.** Birbirine bağlı olmayan okumalar tek mesajda ya da tek komutta birleştirilir. Her ayrı çağrı tüm bağlamı yeniden okutur.
- **Aynı dosyayı baştan yeniden okuma.** Düzenleme aracı başarısız olursa hata verir, yani düzenlemenin uygulandığını görmek için dosyayı baştan okumak gereksiz. Sonucu kontrol etmek gerekiyorsa `git diff` ya da değişen satır aralığı yeterli; davranışın doğruluğunu testler gösterir.
- **Yasak klasörler:** Bağımlılık klasörleri (`vendor/`, `node_modules/`), cache ve build klasörleri.
- **Koşullu okumalar:** Log dosyaları yalnızca hata ayıklarken okunur. Veritabanı dosyası yalnızca içeriği gerekiyorsa okunur. `.env` gerekmedikçe okunmaz ve içindeki gizli değerler kullanıcıya asla aktarılmaz.
- **Değişiklik kaydı geçmiş bilgisidir.** `CHANGELOG.md` görev gerektirmedikçe okunmaz.

## 2.3 Büyük komut çıktısını kırpma (`output_guard.py`)

### Problem
Bir test takımı, build ya da log komutu 10-30k token döndürebilir. Kural dosyasına "çıktıyı kırp" yazmak yetmiyor, çünkü ajan bunu her zaman yapmıyor. Bir kez giren çıktı da oturum sonuna kadar ödeniyor.

### Çözüm: Her araç çağrısından sonra çalışan bir hook
- **Bash çıktısı ~4000 token'ı aşarsa:**
  1. Çıktının tamamı diske yazılır (`.claude/token-usage/outputs/`, son 20 dosya).
  2. Ajana yalnızca ilk 40 ve son 80 satır gider, ortasında bir not olur: `[... stdout trimmed: 812 lines, ~18k tokens. Full text: <yol> (search it with rg -n; add # full-output to the command to skip trimming) ...]`
  3. Son kısım bilerek daha uzun tutulur, çünkü test özetleri ve hata mesajları sonda olur.
  4. Ajan ortadaki bir kısma ihtiyaç duyarsa dosyada `rg -n` ile arar.
- **Kaçış yolları:**
  - Komutun sonuna `# full-output` eklenirse kırpma yapılmaz.
  - `outputs/` dosyasını okuyan komutlar da kırpılmaz.
  - Dosya yazılamazsa kırpma yapılmaz, böylece bilgi kaybolmaz.
- **Diğer araçlar** (dosya okuma, tarayıcı vb.) için kırpma yapılmaz, yalnızca ~50 token'lık bir uyarı notu eklenir: "bu sonuç her sonraki çağrıda yeniden okunacak; bir dahaki sefere kırp".
- **Sayılmayanlar:** Edit/Write gibi sonucu modele gitmeyen araçlar ve görseller.

Script: [scriptler/output_guard.py](scriptler/output_guard.py). Hook desteği yoksa aynı etki kuralla sağlanabilir: "her komutu `| tail -n 30` ile çalıştır". Ama bu daha az güvenilir.

## 2.4 Test çıktısı

- Önce filtreli çalıştırılır (`--filter=İlgiliTest`). Tam takım en sonda **bir kez** çalıştırılır.
- Geçtiyse yalnızca özet satırları raporlanır ("46 passed, 737 assertions").

## 2.5 Kendi scriptlerinin çıktısı özet olsun

Projede yazdığın QA ve kontrol scriptleri de bağlama girer. Örnek: tarayıcı QA scriptim 81 bulgunun hepsini JSON olarak basıyordu, bu 10k+ token ediyordu. Bunu değiştirdim:
- Konsola artık **tekilleştirilmiş özet** basıyor: sayfa + bulgu türü başına tek satır, tekrar sayısı, en fazla 25 grup.
- Tüm ayrıntı bir dosyaya yazılıyor.
- Sonuç olarak birkaç yüz token, tek çağrıda okunuyor.

Kural: Ajanın çalıştıracağı her script önce özet basmalı, ayrıntıyı dosyaya yazmalı.

## 2.6 Tarayıcıda doğrulama

- Önce **metin tabanlı** doğrulama yapılır: sayfa metni, erişilebilirlik ağacı, öğe arama. Ekran görüntüsü binlerce token tutuyor.
- Ekran görüntüsü yalnızca görsel bir karar gerekiyorsa alınır, o da yarım ölçekte (`scale: 0.5`, yaklaşık 1/4 token).
- Ardışık adımlar (git, tıkla, yaz, kontrol et) tek bir toplu çağrıda zincirlenir.
- Tasarım seçeneklerinde 3 versiyon tek sayfada yan yana, tek önizlemede gösterilir.

## 2.7 Yazma

- Küçük değişiklikler bul-değiştir (`Edit`) ile yapılır. Tüm dosyayı yeniden yazmak (`Write`) yalnızca yeni dosyalarda ya da dosyanın çoğu değişiyorsa kullanılır.
- Neden: Çıktı 5 kat pahalı ve yazılan her şey bağlama da giriyor.
