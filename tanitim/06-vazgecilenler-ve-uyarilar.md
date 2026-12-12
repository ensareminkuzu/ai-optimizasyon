# 06 - Bilerek Yapılmayanlar, Sınırlar ve Taşıma

## 6.1 Bilerek yapılmayanlar

| Ne | Neden yapılmadı | Alınan kısım |
| --- | --- | --- |
| Hafıza eklentileri (claude-mem, claude-mem-lite, claude-remember) | Her oturuma 2-6k token, ek model çağrıları, arka planda çalışan bir servis ve gizli bilgi kaydetme riski. Projede ya net zararlı ya da başabaş çıktılar | Yalnızca fikri: "önemli bilgiyi oturum bitmeden kalıcı yere yaz" (bkz. `03` 3.5) |
| LSP / semantik kod araçları (Serena vb.), otomatik repo haritası | Önlenebilir yeniden keşif toplam maliyetin ~%1-1.5'iydi, düzenleme öncesi keşif medyanı 1 çağrı. Asıl risk haritanın eskimesiydi, o da denetim scriptiyle çözüldü | - |
| Bağımlılık klasörü okumasını engelleyen hook | Gözlemlenen tüm `vendor/` okumaları bilinçli hata ayıklamaydı. Engel yalnızca sürtünme eklerdi | Okuma kuralı yazılı kaldı |
| Haritaya route, model alanı ve şema yazmak | Kopyalanan bilgi eskiyor | Bunun yerine bunları koddan alan komutlar |
| Bağlam uyarısını tur sonunda (Stop) kullanıcıya vermek | Karar anında modelin elinde değildi | Uyarı prompt girişine taşındı (UserPromptSubmit), soğuk cache durumu eklendi |

## 6.2 Sınırlar ve uyarılar

- **Rakamlar tek bir projeden geliyor.** Tek bir harness (Claude Code masaüstü), tek bir kullanıcı, yaklaşık iki haftalık kullanım. Eşikler, oturum açılış maliyeti ve iş büyüklükleri senin ortamında farklı olabilir.
- **Token tahminleri kaba:** Karakter / 4. Türkçe metinde gerçek değer biraz daha yüksek.
- **Hook'lar yalnızca kurulumdan sonra açılan oturumlarda çalışır.**
- **Her araç çağrısında hook çalışmasının bir maliyeti var:** Yaklaşık 50 ms'lik bir Python çalışması.
- **Bash ile yazılan dosyalar:** Düzenleme sonrası çalışan hook'lar (harita denetimi gibi) bunları görmez. Bu durumda kontrol elle çalıştırılır.
- **Kesin sınırlar:** Ajan gizli değerleri (şifre, anahtar, `.env`) belleğe, notlara ya da devir notuna yazmaz; bu bir talimat kuralıdır, scriptler maskeleme yapmaz. İstisna: `output_guard.py` komut çıktısını olduğu gibi diske kaydeder, `token_report.py` istek metinlerinin başını rapora yazar. Bu yüzden raporlar ve çıktı dosyaları git dışında tutulur ve paylaşılmaz.

## 6.3 Başka bir harness'a taşıma

İlkeler aynı kalıyor, yalnızca uygulama değişiyor.

| Kavram | Claude Code'da | Yoksa ne yapılır |
| --- | --- | --- |
| Her çağrıda yüklenen kurallar | `CLAUDE.md` / `AGENTS.md` | Harness'ın kural dosyası (`.cursorrules`, Codex `AGENTS.md`, sistem promptu) |
| İhtiyaç olunca okunan yöntemler | Skill'ler | Ayrı dokümanlar + kural dosyasında "X işinde docs/X.md oku" satırı |
| Kalıcı bellek | Bellek klasörü + indeks | Ajanın güncellediği bir `docs/NOTES.md` |
| Ucuz arama işçisi | Alt ajan (sonnet) | Ucuz modelle ayrı sohbet, yalnızca sonucu yapıştır |
| Çıktı kırpma | PostToolUse hook | Kural: her komutu `tail`/`head` ile çalıştır; testler için sarmalayıcı script |
| Bağlam eşiği notu | UserPromptSubmit hook | Harness'ın bağlam göstergesine bak, `01`'deki tabloyu elle uygula |
| Değişiklik kaydı hatırlatıcısı | Stop hook | Git pre-commit hook'u ya da kural dosyasında bitiş kontrol listesi |
| Maliyet raporu | Transcript + `token_report.py` | Harness'ın kullanım dışa aktarımı ya da sağlayıcı konsolu; okuyucuyu uyarla |
| Oturum bölme / devir | Yeni oturum + devir notu | Yeni sohbet + şablondan devir notu |
| Geri sarma | `/rewind` | Son iyi devir notundan yeni sohbet |

Taşımadan önce üç soru sor:
1. **Harness prompt caching yapıyor mu?** Yapmıyorsa kısa oturum daha da önemli.
2. **Her çağrıda araç tanımları yeniden gönderiliyor mu?** Gönderiliyorsa MCP/eklenti sayısı doğrudan sabit yük demek.
3. **Yeni bir oturumun ilk çağrısında bağlam ne kadar?** Eşik tablosu ancak bu ölçüldükten sonra güvenilir.
