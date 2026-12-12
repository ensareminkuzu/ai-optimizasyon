# AI Kodlama Ajanında Token Tasarrufu ve Kalite

Bu klasör, bir web projesinde (Laravel, Claude Code, yaklaşık iki haftalık yoğun kullanım) denediğim ve ölçtüğüm yöntemleri anlatıyor. Klasörde neler var:

- Her yöntemin **ne olduğu, neden gerektiği, nasıl çalıştığı ve ne kazandırdığı**
- Kopyalayıp uyarlayabileceğin **şablonlar** (`sablonlar/`)
- Çalışır durumda **hook scriptleri** (`scriptler/`)
- Kendi ajanına "bunlardan hangisi bana uyar?" diye sorabileceğin hazır bir **değerlendirme istemi** (en altta)

## Okuma sırası

| Dosya | Konu |
| --- | --- |
| [01-maliyet-ve-oturum.md](01-maliyet-ve-oturum.md) | Token maliyeti nasıl oluşur, çağrı sayısı nasıl tahmin edilir, yeni oturuma ne zaman geçilir, devir notu |
| [02-okuma-ve-cikti.md](02-okuma-ve-cikti.md) | Proje haritası, okuma kuralları, büyük çıktı kırpma, test ve tarayıcı çıktısı |
| [03-delegasyon-model-dil.md](03-delegasyon-model-dil.md) | Ucuz modelde arama ajanı, model/efor seçimi, talimat dili, skill yükü, bellek |
| [04-kalite.md](04-kalite.md) | Katmanlı talimatlar, doğrulama, onay kapıları, değişiklik kaydı, harita denetimi, skill kabul kuralı |
| [05-olcum.md](05-olcum.md) | Raporlama scriptleri, ölçülen sonuçlar, ölçüm alışkanlığı |
| [06-vazgecilenler-ve-uyarilar.md](06-vazgecilenler-ve-uyarilar.md) | Bilerek yapılmayanlar, sınırlar, başka harness'a taşıma |
| [sablonlar/](sablonlar/) | `AGENTS.md`, `PROJECT_MAP.md`, devir notu, arama ajanı, `settings.json`, `CHANGELOG.md` |
| [scriptler/](scriptler/) | `context_guard`, `output_guard`, `changelog_guard`, `token_report` ve kurulum adımları |

## Tek cümlelik özet

Ajan her çağrıda tüm konuşmayı yeniden okuyor. Bu yüzden asıl kaldıraç kısa cevaplar değil, **kısa bağlam**. Yöntemlerin çoğu bağlama gereksiz bir şey girmesini önlüyor ya da bağlam büyüdüğünde ucuz bir yeni oturuma geçmeyi sağlıyor. Kalite tarafındaki yöntemler ise tasarruf yapılırken doğrulamanın atlanmamasını garanti ediyor.

## Sonuçlar (tek proje, kendi ölçümüm)

| Metrik | Önce | Sonra |
| --- | --- | --- |
| Çağrı başına maliyet (birim, girdi = 1) | 34.5k | ~22-25k |
| Çağrı başına ortalama bağlam (token) | ~200-230k | ~125-150k |
| Maliyette cache okumanın payı | %62-65 | düştü (bağlam kısaldığı için) |
| Hook notlarının toplam maliyete eklediği | - | %0.05 |
| Değişiklik yapıp kayıt düşmeyen istekler | 50'de 14 | hook ile kapandı |
| Haritanın el ile denetlenme oranı | 22 düzenlemede 7 | her düzenlemede otomatik |
| Arayüz işlerinde iş başına medyan maliyet (9 → 14 iş) | 1.33M | 431k |
| Arayüz işlerinde iş başına gerçek düzeltme isteği | 0.22 | 0.29 (fark rastlantı sınırında) |
| Kontrollü deney: kısa, tek işlik oturumda koşu başına maliyet (eski → güncel düzen) | 230k | 231k (fark yok) |

**Bu rakamlar nasıl okunmalı:**
- İlk sekiz satır gerçek kullanımdan gelen bir gözlem; önce ve sonra farklı işler yapıldı.
- Son satır aynı işlerin iki düzenle tekrarlandığı kontrollü bir deney.
- Kurallar kısa, tek işlik oturumlarda tasarruf sağlamadı ve kaliteyi bozmadı. Gözlemdeki büyük kazanç büyük olasılıkla uzun oturumlarda bağlamın kısalmasından geliyor; bu henüz ayrı bir deneyle doğrulanmadı.
- Ayrıntılar ve sınırlar: [05-olcum.md](05-olcum.md) 5.3.

## Hangi yöntem hangi altyapıyı ister?

| Yöntem | Genel (her ajanda) | Hook ister | Alt ajan ister |
| --- | :-: | :-: | :-: |
| Oturum kararı satırı, devir notu, bölme kuralı | ✓ | | |
| Bağlam eşiği notu | | ✓ | |
| Proje haritası, bölüm bölüm okuma | ✓ | | |
| Büyük çıktıyı otomatik kırpma | (kural olarak) | ✓ | |
| Ucuz modelde arama ajanı | (ayrı sohbet olarak) | | ✓ |
| Talimatları İngilizce yazma, skill yükünü azaltma | ✓ | | |
| Değişiklik kaydı hatırlatıcısı, harita denetimi | (kural / git hook) | ✓ | |
| Maliyet raporu | | transcript erişimi | |

---

## Ajanına ver

Bu klasörü (ya da yalnızca bu dosyayı ve `01`-`06` dosyalarını) projenin yanına koy ve ajanına şunu gönder:

```
Read the folder <path to this folder>: README.md first, then 01-06. It describes token-saving and quality practices someone used with an AI coding agent, with measured results, templates (sablonlar/) and hook scripts (scriptler/).

Evaluate each practice for MY current project and MY harness. Do not change any file yet.

1. Inspect briefly first: which harness/model you are; what it supports (always-loaded rules file, hooks and which events, sub-agents with model choice, persistent memory, prompt caching, transcript access); the project's stack and size; existing rules files; test command.
2. Output one table, in my language:
   | Practice | Verdict: Adopt / Adapt / Skip | Why, for this project | Expected gain | Cost (setup + tokens per call) |
   Cover every practice in 01-04, and each script in scriptler/.
3. After the table: the top 3 to do first; anything that needs a measurement before deciding; constants that must be re-measured on my setup (e.g. session switch cost).
4. List which templates/scripts you would copy and what you would change in each.

Be critical: skip what does not pay off for a project of this size, or a harness without the needed feature. Never copy the author's project-specific content. Do not install or add anything until I approve.
```
