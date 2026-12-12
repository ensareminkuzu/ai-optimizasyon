# 04 - Kalite

Token kuralları ajanı "daha az oku, daha az çalıştır" yönüne iter. Kalite kuralları bunun doğrulamayı atlamaya dönüşmesini engeller ve yapılan işi izlenebilir kılar.

## 4.1 Katmanlı talimat yapısı: hangi bilgi nerede?

| Katman | Dosya | İçerik | Ne zaman yüklenir |
| --- | --- | --- | --- |
| Kurallar | `AGENTS.md` (Claude Code'da `CLAUDE.md` de olur) | Nasıl çalışılır: okuma, dil, oturum, git, değişiklik kaydı | Her çağrıda |
| Harita | `PROJECT_MAP.md` | Koddan çıkmayan bilgiler: kapsam, alan kuralları, modül → dosya, açık kararlar | Her işte çekirdek + 1 modül |
| Alan dokümanı | ör. `docs/UI_SYSTEM.md` | Tasarım kararları, bileşen sözleşmeleri, teslim öncesi kontrol listesi | Yalnızca o tür işte |
| Skill | `.claude/skills/*/SKILL.md` | Görev yöntemleri: backend kontrol listesi, UI incelemesi, güvenlik denetimi | İhtiyaç olunca |
| Bellek | kalıcı bellek klasörü | Kullanıcı geri bildirimi, kodda görünmeyen bilgiler | İndeksi her çağrıda |
| Geçmiş | `CHANGELOG.md` | Değişiklik geçmişi | Görev gerektirmedikçe hiç |

İlkeler:
- **Her bilgi tek yerde durur,** diğer dosyalar ona işaret eder. Aynı kural iki yerde olursa biri eskir ve ajan çelişkiyle karşılaşır.
- **Her çağrıda yüklenen dosya kısa ve emir kipindedir.** "Neden" açıklamaları değişiklik kaydında ya da bu tür rehberlerde durur.
- **Niyet yerine çalıştırılacak komut verilir.** "Haritanın ilgili kısmını oku" yerine tam `sed` komutu yazılır.
- **Kesin kurallar işaretlenir** ("strict", "never"), varsayılanlardan ayrılır.

Şablon: [sablonlar/AGENTS.template.md](sablonlar/AGENTS.template.md)

## 4.2 "Tasarruf için tahmin yürütme" sınırı

Kural dosyasındaki en önemli satırlardan biri:

> Never guess to save tokens where unsure; read the needed file, run the needed test.

Yanlış yazılmış kodun düzeltilmesi, bir dosya okumasından her zaman daha pahalıdır. Token kuralları bu sınırın altında kalır.

## 4.3 Doğrulama

- Her davranış değişikliği için ilgili bir test eklenmesi değerlendirilir.
- Testler önce filtreli, en sonda bir kez tam takım halinde çalıştırılır.
- Tarayıcıda görülebilen değişiklikleri **ajan kendisi doğrular,** kullanıcıya "kontrol eder misin" demez.
- Arayüz işlerinde birden fazla eksende ölçüm yapılır:
  - Her rol (admin, şube, üye)
  - Her tema/palet
  - Mobil genişlik (375px)

  Ölçülenler metin kontrastı (4.5:1, büyük metinde 3:1) ve yatay taşma. Örnek: 3 rol × 3 palet × 7-11 sayfa ölçüldü, bir palette 3.7:1'lik soluk metin bulunup düzeltildi.
- Route model binding ile gelen kayıtlarda organizasyon/şube/sahip kapsamı her zaman kontrol edilir.

## 4.4 Onay kapıları

### 3 tasarım versiyonu
Yeni bir ekranda ya da büyük bir yeniden tasarımda şu sıra izlenir (renk, metin, boşluk gibi küçük düzeltmelerde değil):
1. Veri ve akış kararları netleştirilir.
2. Projenin tasarım kuralları kullanılarak **3 farklı versiyon** tek sayfada yan yana gösterilir.
3. Kullanıcı birini seçer.
4. Ancak ondan sonra kod yazılır.

**Neden:** Pahalı yeniden tasarım döngülerini en başta engelliyor. 15-30 çağrılık bir ekranın yanlış yönde kodlanıp baştan yapılması iki katı tutuyor.

### Korunacaklar
Arayüz değişikliklerinde şunlara dokunulmaz:
- Form action/name/method
- CSRF
- Eski girdi (old input)
- Rol kontrolleri

Arayüz bileşenleri veri sorgulamaz.

## 4.5 Zorunlu değişiklik kaydı (`CHANGELOG.md` + `changelog_guard.py`)

### Kural
Her kod ya da doküman değişikliğinde en üste beş alanlı bir kayıt eklenir: değişen dosyalar, ne değişti, neden, test/komut sonucu, notlar/risk. Şablon: [sablonlar/CHANGELOG.template.md](sablonlar/CHANGELOG.template.md)

**Neden bu alanlar:** "Neden" ve "Test" alanları, yeni bir oturumun eski kararı yeniden sorgulamasını ya da doğrulanmamış bir şeyi doğrulanmış sanmasını önlüyor. "Notlar/Risk" alanı, bilerek bırakılan açıkları görünür kılıyor.

### Hook
Kural tek başına yetmedi: 50 düzenleme isteğinin 14'ünde kayıt eksikti. Bunun üzerine tur sonunda çalışan bir hook eklendi:
1. Turun başlangıcını bulur: son *insan* mesajının zamanı. Araç sonuçları ve sistem satırları sayılmaz.
2. O andan sonra değişmiş ve `git status`'ta görünen dosyalara bakar.
3. Aralarında `CHANGELOG.md` yoksa ajanı **bir kez** durdurur: "İş bittiyse kayıt ekle; kullanıcıdan cevap bekleniyorsa tek cümleyle bitir."

**Yanlış alarmı önleyen ayrıntılar:**
- Oturumdan önce kalmış commit'lenmemiş dosyalar sayılmaz.
- Makineye özel ayar dosyaları ve rapor klasörleri sayılmaz.
- Silinen dosyalar sayılmaz.
- Hook ikinci kez tetiklenmez, böylece döngüye girmez.

**Maliyet:** Tetiklendiğinde +1 çağrı.

Script: [scriptler/changelog_guard.py](scriptler/changelog_guard.py). Hook desteği yoksa aynı kontrol bir git pre-commit hook'u ile yapılabilir ("CHANGELOG.md stage edilmiş mi?").

## 4.6 Harita denetimi

Elle tutulan bir haritanın asıl riski zamanla eskimesi. Bir script iki şeyi kontrol ediyor:
- Haritada yazan her yol gerçekten var mı?
- Uygulamadaki her dosya (controller, view, test, seeder, ayar) bir modül bloğunda yer alıyor mu?

Bu script, ilgili alanlarda bir dosya düzenlendiğinde bir hook ile otomatik çalışıyor:
- Sorun yoksa sessiz kalır.
- Sorun varsa ilk 7 sorunu kısa bir not olarak ajana bildirir.
- Aynı sorun listesini aynı oturumda tekrar bildirmez.

**Ölçüm:** Harita 22 istekte düzenlenmişti, ama elle yalnızca 7 kez kontrol edilmişti.

Bu script projeye özel olduğu için bu klasörde yok: dosya yolu kalıpları ve kısaltma kuralları her projede farklı. Mantığı ise basit, kendi projen için ajanına yazdırabilirsin.

## 4.7 Proje skill'leri

Üç skill dışarıdaki kaynaklardan uyarlandı, her biri kısa tutuldu:
- **Backend:** Laravel/Eloquent kuralları, güvenlik, rol kontrolü, test ve bir bitiş kontrol listesi.
- **UI incelemesi:** Erişilebilirlik, form, odak, tema ve içerik kuralları. Bulgular `dosya:satır` listesi olarak raporlanır.
- **Güvenlik denetimi:** Projeye özel güven sınırları, OWASP Top 10 kontrol listesi ve "önce kanıtla, sonra çürütmeyi dene" yöntemi. Rapor formatı sabit.

## 4.8 Skill ve talimat kabul kuralı (kesin)

Dışarıdan bulunan bir skill, eklenti ya da talimat **toptan eklenmez:**

1. Kaynak önce okunur.
2. Yalnızca projeyle ilgili ve faydalı kısımlar alınır, gereksiz kısımlar atılır.
3. Projenin kararlarıyla çelişen kısımlar alınmaz.
4. Maliyet ve fayda tartılır. Token maliyeti faydasına değmiyorsa kullanıcı uyarılır ve eklenmez.
5. Uyarlanan skill kısa tutulur. Dosyanın sonuna kaynağı ve alınmayan kısımlar not edilir.

Değerlendirirken sorulan dört soru:
1. Bu projede hangi problemi çözüyor? O problemin var olduğuna dair kanıt var mı?
2. Her çağrıya kaç token ekliyor? Her işe ne ekliyor?
3. Mevcut bir kuralı tekrarlıyor ya da onunla çelişiyor mu?
4. Faydalı kısım, bir aracın tamamı yerine tek satırlık bir kurala sığar mı?

Bu kural sayesinde örneğin üç hafıza eklentisi kurulmadı, yalnızca fikirleri tek satırlık bir kurala dönüştü (bkz. `06`).
