# 11 - Dis Kaynak Kararlari

Dis kaynaklardan (Anthropic dokumanlari, bloglar, skill/plugin depolari) birebir metin aktarilmaz. Bir kaynak birlikte degerlendirilir, karar verilir ve yalniz karar buraya yazilir.

## Surec

1. Kaynagi oku; neyi iddia ettigini 2-3 maddeyle ozetle.
2. `06-talimat-yonetimi.md` "Ilk degerlendirme sorulari" ile tart.
3. Kullaniciyla karara bagla: Alindi / Kismen alindi / Alinmadi.
4. Asagidaki formatla kaydet; alinan kisim ilgili bolume (`02`, `03`...) madde olarak eklenir.

## Format

```
### <Kaynak adi> (<link veya yer>)
- Tarih: YYYY-MM-DD
- Karar: Alindi | Kismen alindi | Alinmadi
- Alinan: <ne, hangi bolume>
- Alinmayan ve nedeni: <...>
```

## Kayitlar

### Anthropic fiyat yapisi (prompt caching)
- Tarih: 2026-12-12
- Karar: Alindi
- Alinan: Relative weights (cache read 0.1, writes 1.25 / 2, output 5) as the unit base of `01-maliyet-modeli.md` and all reports.
- Alinmayan ve nedeni: -

### Hafiza eklentileri
- Karar: Kismen alindi (yalniz fikir). Ayrinti: `10-vazgecilenler.md`.
