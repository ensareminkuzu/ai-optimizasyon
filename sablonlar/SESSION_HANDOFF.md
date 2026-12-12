# Oturum Bolme ve Devir

Yalniz is bolerken ya da yeni oturuma devrederken okunur. Kisa kural `AGENTS.md` "Oturum Karari" bolumundedir.

## 1. Maliyet modeli (olcum: 2026-12-12)

Birim: input 1, cache okuma 0.1, 1 saatlik cache yazma 2, output 5.

- Her cagri tum baglami yeniden okur: cagri basina ~0.1 x baglam + yeni yazma + output.
- Yeni oturumun sabit yuku ~72k token; acilis ~66k birim, devir notunu yazmak ~20k birim: gecis ~85k birim.
- Iyi bir devir notuyla yeni oturum ~90k baglamla calisir.
- Esik: kalan is N cagridan fazlaysa gecis kazandirir, N = 85k / (0.1 x (baglam - 90k)).

| Mevcut baglam | 120k | 140k | 160k | 200k | 250k |
| --- | ---: | ---: | ---: | ---: | ---: |
| Esik (cagri) | 29 | 17 | 13 | 8 | 6 |

- Cache 1 saatte soguyor: uzun aradan sonra ilk cagri tum baglami yeniden yazar (~2 x baglam birim). Soguk esik N = (85k - 1.9 x baglam) / (0.1 x (baglam - 90k)), en az 1: baglam ~45k ustunde yeni is icin yeni oturum hep daha ucuz.
- Olculen is buyuklukleri: commit/kucuk duzeltme 3-10 cagri, tek rol tarayici testi 3-14, kucuk ozellik + test ~22, tek ekran tasarimi 15-30, cok ekranli yeniden tasarim / coklu istek 60-80.

## 2. Bolme karari

- Bol: toplam tahmin ~40+ cagri ve parcalar bagimsiz (farkli dosyalar, sirasi onemsiz, biri digerinin sonucunu beklemiyor).
- Bolme: ayni dosyalara dokunan, ayni degisiklikte birlikte inmesi gereken ya da birbirinin sonucunu bekleyen parcalar. Bunlar tek oturumda kalir ya da sirayla devredilir (bir parca bitince sonucu not edilip sonraki oturuma verilir).
- Paralel oturumlar ayni klasorde calisir: her not "yalniz su dosyalar" der; commit ve branch degisikligi yok; her oturum `CHANGELOG.md` en ustune kendi kaydini, duzenlemeden hemen once dosyayi yeniden okuyarak ekler.
- Kontrol/test adimi bolunmez; parcalar bitince baslatan oturumda yapilir.

## 3. Devir notu sablonu

Notu gondermeden once her yol ve satir numarasi bu oturumda `rg`/`ls` ile dogrulanir. Kod dokulmez; yol ve satir araligi verilir. Hedef uzunluk <= ~1500 token.

```
# Devir: <kisa baslik>
Baslatan oturum: <local_...>. Tarih: <YYYY-MM-DD>

## Hedef
<1-3 cumle>. Bitti tanimi: <olculebilir sonuc>.

## Kararlar (yeniden sorgulanmaz)
- Kullanicinin onayladigi secimler, kendi ifadesiyle (or. "A2 Arma Siyah Eylem", "T-3 varsayilan").
- Reddedilenler ve nedeni.

## Calisilacak yer
- `yol/dosya.php:120-160` - ne degisecek
- `yol/view.blade.php:40` - ne degisecek

## Okuma listesi (yalniz bunlar)
- PROJECT_MAP.md bolum 8 "<modul>" blogu ve yukaridaki dosyalar. UI ise docs/UI_SYSTEM.md ilgili bolum.
- Beklenen okuma: ~<n> dosya.

## Yapma
- Dokunulmayacak dosyalar / kapsam disi isler. Commit/push yok (istenmediyse).

## Dogrulama
- `php artisan test --filter=<Test>`; gerekiyorsa tam takim bir kez.
- Tarayici: <sayfa yolu>, <rol>; giris bilgisinin nerede oldugu.

## Kapanis
- CHANGELOG.md kaydi; harita bilgisi degistiyse PROJECT_MAP.md.

## Eksik bilgi olursa
- Once listedeki dosyalarda `rg`. Hala eksikse baslatan oturuma tek soru (SendMessage). Genis kesif yapma.
```

## 4. Gondermeden once kontrol

1. Yalniz AGENTS.md + PROJECT_MAP.md + bu not ile ilk 3 cagrida duzenlemeye baslanabilir mi?
2. Kullanici kararlari ve reddedilen secenekler yazili mi? (Devralan oturum bunlari bilmezse yeniden sorar ya da yanlis yapar.)
3. Yollar ve satirlar guncel mi, dogrulama komutu ve rol/sayfa belli mi?
4. Notta gecmis konusma ozeti yerine yalniz isin gerektirdigi bilgi mi var?

Biri "hayir" ise not tamamlanir; eksik not yeni oturuma kesif yaptirir ve tasarruftan fazlasini harcatir.
