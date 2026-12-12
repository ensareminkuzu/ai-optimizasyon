# 10 - Denenip Vazgecilenler / Bilerek Yapilmayanlar

### Hafiza eklentileri (claude-mem, claude-mem-lite, claude-remember)
- Neden yapilmadi: Net harmful or break-even in DBS: 2-6k tokens added to every session, extra Haiku calls, background service, risk of recording secrets.
- Alinan kisim: Only the idea "write important facts to a permanent place before the session ends" (memory rule in `02`).
- Tarih: 2026-12-12.

### Serena / LSP, otomatik repo-map
- Neden yapilmadi: Avoidable re-exploration was only ~1-1.5% of cost; median 1 exploration call before editing. The real risk was manual map going stale, solved by `map_check.py`.
- Tarih: 2026-12-12.

### Okuma engelleme hook'u (vendor vb.)
- Neden yapilmadi: Every observed `vendor/` read was deliberate debugging; a block would only add friction.
- Tarih: 2026-12-12.

### Haritada route / model alani / sema
- Neden yapilmadi: Goes stale; commands to fetch them from code are in map section 2 instead.

### Context uyarisini modele Stop hook ile vermek
- Durum: Replaced. First version warned the user at turn end (120k); moved to UserPromptSubmit so the model gets the threshold when it decides, plus a cold-cache variant.
