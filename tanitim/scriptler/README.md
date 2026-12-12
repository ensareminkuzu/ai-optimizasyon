# Scriptler

Claude Code hook'ları için standart kütüphaneyle yazılmış Python 3 scriptleri. Model notları İngilizce, kod içi açıklamalar Türkçedir (ASCII).

## Ortak davranış

- Kendi hatasında oturumu asla engellemez: `try/except: pass` ve `python -I ... 2>/dev/null || true` ile çalışır.
- Engelleyen Stop hook'u `stop_hook_active` doğruysa hiç çalışmaz. Böylece en fazla bir kez engeller, döngüye girmez.
- Modele giden notlar kısadır (50-80 token) ve önekle başlar: `[context]`, `[output]`, `[changelog]`. Bu sayede toplam maliyetleri ölçülebilir.
- Hook'lar yalnızca kurulumdan sonra açılan oturumlarda etkin olur.

## Kurulum

1. Scriptleri projede `.claude/token-usage/` klasörüne kopyala. `changelog_guard.py` repo kökünü bu konuma göre bulur (`parents[2]`).
2. `../sablonlar/settings.example.json` içeriğini `.claude/settings.json` dosyasına ekle. Dosyada zaten hook varsa birleştir.
3. `.gitignore` dosyasına şu iki satırı ekle: `.claude/token-usage/reports/` ve `.claude/token-usage/outputs/`. Raporlar prompt alıntıları içerir, git'e girmemeli.
4. Yeni bir oturum aç. Büyük çıktılı bir komut çalıştırıp `[output]` notunun gelip gelmediğine bak.

## Dosyalar

### `context_guard.py` (UserPromptSubmit)
- Her yeni prompt'ta transcript'ten son API çağrısının bağlam boyutunu okur: input + cache okuma + cache yazma.
- Bağlam `AGENT_CONTEXT_WARN` (varsayılan 110000) altındaysa sessiz kalır.
- Üstündeyse modele eşik notu ekler: "bu iş N+ çağrı sürecekse yeni oturum daha ucuz".
- Son yanıttan bu yana 60 dakika geçmişse soğuk cache formülünü kullanır ve kullanıcıya da bir mesaj gösterir.
- Bağlam sıkıştırılmışsa (compact) not vermez.
- Ayarlanacak sabitler:
  - `SWITCH` (yeni oturuma geçiş maliyeti, varsayılan 85000)
  - `BASE_NEW` (yeni oturumun çalışma bağlamı, varsayılan 90000)
  - `COLD_MIN` (cache'in soğuduğu kabul edilen süre, varsayılan 60 dk)

### `output_guard.py` (PostToolUse, tüm araçlar)
- **Bash çıktısı `AGENT_OUTPUT_TRIM` (varsayılan 4000 token, karakter/4) eşiğini aşarsa:**
  - Çıktının tamamı `outputs/` klasörüne yazılır (son 20 dosya tutulur).
  - Modele yalnızca ilk 40 ve son 80 satır gider, yanında dosyanın yolu (`updatedToolOutput`).
  - Son kısım bilerek daha uzun tutulur, çünkü test özetleri ve hatalar sonda olur.
  - Komutta `# full-output` yorumu varsa ya da komut `outputs/` dosyasını okuyorsa kırpma yapılmaz.
  - Dosya yazılamazsa da kırpılmaz, bilgi kaybı olmaz.
- **Diğer araçların sonucu `AGENT_OUTPUT_WARN` eşiğini aşarsa:** Yaklaşık 50 token'lık bir uyarı notu eklenir.
- **Sınırlar:**
  - Komut ve çıktı diske **maskelenmeden** yazılır. Çıktıda şifre ya da anahtar olabilecekse `outputs/` klasörünü git dışında tut ve paylaşma.
  - Temizlik yalnızca scriptin kendi yazdığı `YYYYMMDD-HHMMSS-<id>.txt` dosyalarını siler. Yine de `AGENT_OUTPUT_DIR`'i yalnızca bu iş için kullanılan bir klasöre yönlendir.
  - `updatedToolOutput` Claude Code'a özgüdür. Başka bir harness'ın hook çıktı biçimini kontrol etmeden taşıma.
- **Sayılmayanlar:**
  - Edit/Write gibi sonucu modele gitmeyen araçlar
  - Görseller

### `changelog_guard.py` (Stop)
- Tur başlangıcını bulur: transcript'teki son *insan* mesajının zamanı. Tool sonucu, meta ve özet satırları sayılmaz.
- O andan sonra değiştirilmiş (mtime) ve `git status`'ta görünen dosyaları sayar.
- Bunlar arasında `CHANGELOG.md` yoksa modeli bir kez durdurur (`decision: block`).
- Oturum öncesinden kalan commit'lenmemiş dosyalar sayılmaz.
- Sayılmayan yollar `SKIP_PREFIXES` listesinde. Silinen dosyalar bilerek sayılmaz.
- **Sınır:** Değişikliği kimin yaptığını değil, dosyanın ne zaman değiştiğini görür. Ajan çalışırken sen de dosya düzenlersen yanlış uyarı verebilir. Küçük düzeltmelerde kayıt istemiyorsan kuralı ve hook'u kapsamına göre daralt (örneğin yalnızca belirli klasörler).

### `token_report.py` (Stop, async)
- Transcript'teki gerçek kullanım sayaçlarını okur ve `reports/` altına üç dosya yazar:
  - `<oturum>.md`: Prompt bazında rapor. Adım özeti (okuma, düzenleme, test, tarayıcı, alt ajan, cevap) ve araçlarıyla birlikte her API çağrısı.
  - `<oturum>.csv`: Çağrı başına bir satır.
  - `index.csv`: Tüm oturumlardaki prompt'lar.
- "Session decision" / "Oturum karari" satırını bulur ve tahmin ile gerçek çağrı sayısını `calibration.csv` dosyasında karşılaştırır.
- Birimler: input 1, cache okuma 0.1, 5 dk cache yazma 1.25, 1 saat cache yazma 2, output 5.
- Test komutlarını tanıyan desen `bash_step()` içinde. Kendi stack'ine göre genişletebilirsin.
- **Sınırlar:**
  - Raporlara her prompt'un ilk 160 karakteri yazılır. Raporları git dışında tut, paylaşmadan önce gözden geçir.
  - Bir çağrıda birden fazla araç varsa çağrının maliyeti araçlar arasında eşit bölünür. Araç bazlı rakamlar yaklaşıktır, birim toplamları doğrudur.
  - Dolar tutarı yalnızca fiyat oranı bilinen modeller için hesaplanır; bilinmeyenler dolar toplamına 0 olarak girer. Bu yüzden dolar toplamı olduğundan düşük görünebilir, birim toplamını esas al.
  - Transcript biçimi ve fiyat katsayıları Claude Code'a göre. Başka bir harness'ta okuyucuyu ve katsayıları uyarla.
