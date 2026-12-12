# AI Optimizasyon Rehberi

Kodlama ajanlariyla (su an Claude Code) calisirken token tasarrufu ve kalite icin yapilanlarin, nedenleriyle birlikte kaydi. Amac: yeni bir bilgisayarda, yeni bir projede ya da farkli bir harness'ta ayni duzeni hizla kurmak.

## Kapsam

- Projelerde denenip karara baglanan uygulamalar (ilk kaynak: DBS projesi, 2026-12).
- Dis kaynaklardan (Anthropic dokumanlari, blog, skill'ler) birebir aktarim **yok**; yalniz birlikte degerlendirilip karara baglananlar girer (bkz. `11-dis-kaynak-kararlari.md`).

## Klasor yapisi

| Dosya | Icerik |
| --- | --- |
| `AJAN_KURULUM.md` | Rehberi yeni ortama entegre edecek ajan icin adim adim yonerge |
| `tanitim/` | Arkadasa gonderilecek ayrintili tanitim klasoru: 6 bolum, genel sablonlar, calisir hook scriptleri, degerlendirme istemi |
| `01-maliyet-modeli.md` | Token maliyetinin nasil olustugu; diger her kuralin "neden"i |
| `02-token-tasarrufu.md` | Baglam, okuma, cikti, delegasyon, model, dil |
| `03-kalite.md` | Talimat mimarisi, dogrulama, onay kapilari, izlenebilirlik |
| `04-otomasyon.md` | Hook'lar: ne yapar, neden, nasil kurulur |
| `05-olcum.md` | Neyi, nasil olcuyoruz; olculen degerler |
| `06-talimat-yonetimi.md` | Skill/talimat kabul kurali, talimat dosyasi yazimi |
| `07-harness-tasima.md` | Kavram -> Claude Code karsiligi -> baska harness'ta ne yapilir |
| `08-kurulum.md` | Yeni makine / yeni proje kontrol listesi |
| `09-guvenlik.md` | Gizli bilgi, commit ve izin kurallari |
| `10-vazgecilenler.md` | Denenip birakilan ya da bilerek yapilmayanlar |
| `11-dis-kaynak-kararlari.md` | Dis kaynaklardan alinan/alinmayan kararlar |
| `sablonlar/` | AGENTS.md, PROJECT_MAP, devir notu, Explore ajani, settings ornekleri |
| `scriptler/` | `rehber_guard.py` (bu rehberin hatirlatici hook'u), `dbs-ornek/` (DBS hook ve olcum scriptleri) |

## Kullanim senaryolari

**1. Kendim sifirdan baslarken.** Yeni ajana su yazilir:

```
Bu klasor benim onceden kullandigim AI optimizasyon rehberim: <klasor yolu>. AJAN_KURULUM.md dosyasindaki adimlari uygula: ortami tani, rehberi incele, bu ortama uyan talimatlari ve yonlendirmeleri bir oneri tablosuyla sun, onayimdan sonra kendine entegre et.
```

**2. Bir arkadasa onerirken.** Yalniz `tanitim/` klasoru gonderilir (zip ya da ayri repo): tek basina okunur, kisisel yol ve proje ayrintisi icermez; sablonlar genel, scriptler projeden bagimsiz. `tanitim/README.md` sonundaki "Ajanina ver" metni arkadasin ajanina "neler mantikli, neler degil" tablosu urettirir. Tanitim, rehberde onemli bir madde degisince guncellenir.

## Nasil okunur

- Yeni makine: `08-kurulum.md`.
- Yeni harness: `01` -> `07` -> ilgili bolum.
- Yeni proje: `08` "Yeni proje" bolumu + `sablonlar/`.

## Madde formati

Her uygulama maddesi su alanlarla yazilir (icerik Ingilizce olabilir):

```
### <Kisa baslik>
- Ne: <what is done>
- Neden: <problem it solves>
- Nasil: <implementation; file/script>
- Kanit: <measurement or observation; "olculmedi" if none>
- Bagimlilik: Genel | Claude Code | Proje (<name>)
- Durum: Aktif | Deneme | Birakildi (<date>)
```

## Guncelleme

- Bir projede token/kalite duzeni degisince (`AGENTS.md`, `CLAUDE.md`, `PROJECT_MAP.md`, `.claude/**`, `docs/SESSION_HANDOFF.md`) `scriptler/rehber_guard.py` tur sonunda bir kez hatirlatir: tekrar kullanilabilir bir ders varsa ilgili bolume madde eklenir, yoksa tek cumleyle gecilir.
- Rehber git ile surumlenir (private GitHub reposu `ai-optimizasyon`); degisiklik gecmisi commit mesajlaridir.

## Dil

Iskelet (basliklar, alan adlari, bu dosya) Turkce ve ASCII; madde icerikleri, sablonlar ve scriptler Ingilizce olabilir. `tanitim/` insan okuru icin duz Turkce (Turkce karakterli); ajan istemi, sablonlar ve script notlari Ingilizce.
