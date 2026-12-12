# 03 - Delegasyon, Model Seçimi, Talimat Dili ve Sabit Yük

## 3.1 Ucuz modelde arama ajanı (Explore)

### Problem
"Bu fonksiyon nerede kullanılıyor?", "bu isimlendirme hangi dosyalarda var?" gibi geniş taramalar onlarca dosya okutur. Ana oturumda yapılırsa bütün bu okumalar bağlama girer ve kalıcı olarak ödenir. Üstelik ana model pahalı modelse (Opus) okuma da pahalıya gelir.

### Çözüm
Projeye özel, **salt okuma yapan** bir alt ajan tanımlandı:
- **Model:** `sonnet`, yani daha ucuz model. Analiz ağırlıklı araştırmalarda çağrıyı yapan ana ajan bu ayarı `model: opus` ile geçersiz kılabilir.
- **`omitClaudeMd: true`:** Alt ajan projenin uzun kural dosyasını yüklemez. Yalnızca kendi gövdesindeki kısa okuma kurallarını kullanır.
- **Kurallar:**
  - Hiçbir dosyayı değiştirmez, durum değiştiren komut (commit, install, migrate) çalıştırmaz.
  - Yasak klasörleri okumaz.
  - Önce arar, sonra yalnızca gereken satır aralığını okur.
- **Rapor formatı:**
  - Önce sonucu verir, sonra kanıtları `dosya:satır` biçiminde, her birine kısa notla listeler.
  - Dosya dökümü yapmaz.
  - Neyi kontrol etmediğini açıkça söyler.

Ana bağlama yalnızca birkaç yüz token'lık sonuç döner, onlarca okumanın kendisi dönmez.

- **Ölçüm:** Önceden Explore ana modelde (Opus) çalışıyordu ve hem maliyeti hem bağlamı büyütüyordu.
- **Şablon:** [sablonlar/Explore.template.md](sablonlar/Explore.template.md) (Claude Code'da `.claude/agents/Explore.md`)
- **Alt ajan desteği yoksa:** Aramayı ucuz bir modelle ayrı bir sohbette yap, yalnızca sonucu ana sohbete yapıştır.

## 3.2 Model ve efor seçimi

- **Model ve fast mode oturum başında seçilir.** Oturum ortasında değiştirmek tüm cache'i yeniden yazdırır (~2 × bağlam).
- **Efor (effort)** 5.5 modellerinde cache'i bozmadan değiştirilebiliyor:
  - Mekanik işlerde (yeniden adlandırma, doküman ya da ayar düzenleme) ajan kullanıcıya düşük efor önerir.
  - Tasarım ve hata ayıklamada varsayılan efor kalır.

## 3.3 Ajan dosyalarını İngilizce yazma

- **Ne:** Her çağrıda yüklenen ya da her ilgili işte okunan dosyalar İngilizce yazılır: kural dosyası (`AGENTS.md`), proje haritası, skill'ler, alt ajan talimatları ve devir notları.
- **Ne değişmez:**
  - Kullanıcıya cevap dili ("Always reply to the user in Turkish").
  - Türkçe arayüz metinleri ve alan terimleri ("Tamamlandı", "Gelebilirim"). Bunlar dosyalarda aynen korunur.
- **Neden:** Türkçe metin, aynı içerikteki İngilizceden belirgin şekilde daha fazla token tutar. Her çağrıda yüklenen bir dosyada bu fark her çağrıda ödenir.
- **Ölçüm:** Skill dosyalarında ~%25 daha az token (tahmin, tokenizer ile ölçülmedi). Devir notunda ~1500'den ~1000 token'a.
- **Dikkat:** İngilizce talimat, çıktı dilini de İngilizceye kaydırabilir. Raporu Türkçe olması gereken skill'lere açıkça "The report is written in Turkish" satırı eklendi. Skill açıklamasında (`description`) Türkçe tetik ifadeleri tırnak içinde korunur, örneğin "uygulama güvenli mi". Böylece Türkçe istekler skill'i yine tetikler.

## 3.4 Sabit yükü azaltma: kullanılmayan skill ve bağlayıcılar

### Problem
Yüklü her skill'in açıklaması ve her bağlayıcının (MCP sunucusu, connector) araç tanımları **her çağrıda** bağlama girer. 30 ilgisiz skill ve birkaç bağlayıcı, hiçbir iş yapmadan binlerce token'lık sabit yük demek.

### Çözüm
Proje bazında, makineye özel ayar dosyasıyla (`.claude/settings.local.json`, git dışı) 28 ilgisiz skill üç seviyeden biriyle kısıtlandı:
- `off`: Tamamen kapalı. Bu projede hiç kullanılmayan alanlar: Office, Google, sunum, takvim.
- `name-only`: Yalnızca adı görünür, açıklaması yüklenmez. Gerekirse yine çağrılabilir.
- `user-invocable-only`: Yalnızca kullanıcı çağırabilir, ajan kendiliğinden kullanmaz.

Bu projede kullanılmayan bağlayıcılar (örneğin doküman servisi) da kapatıldı.

**Kontrol yöntemi:** Yeni bir oturum açıp ilk çağrının bağlam boyutuna bak. Bu senin sabit yükün. Her eklenti için "bu, her çağrıya X token eklemeye değer mi?" sorusunu sor.

## 3.5 Kalıcı bellek

- **Kural:** Kodda görünmeyen ve yeniden keşfi 3 ya da daha fazla çağrı tutacak bir bilgi, oturum bitmeden kalıcı belleğe yazılır. Proje haritasına aitse haritaya yazılır.
- **Yazılmayanlar:**
  - Koddan ya da git geçmişinden zaten çıkan bilgiler.
  - Şifreler ve anahtarlar. Bunların yerine nerede tutulduğu yazılır.
- **Maliyet:** Kural her çağrıda ~30 token.
- **Neden eklenti değil:** Bkz. `06`. Hafıza eklentileri her oturuma 2-6k token ekliyordu.

Bellekte duran iki örnek kural, kullanıcı geri bildiriminden geldi:
- **Tasarım onayı:** Yeni ekranda ya da büyük yeniden tasarımda 3 versiyon sunulur, onay alınmadan kod yazılmaz (küçük düzeltmeler hariç, bkz. `04` 4.4).
- **Skill kabul kuralı:** Bkz. `04`.
