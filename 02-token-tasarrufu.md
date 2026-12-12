# 02 - Token Tasarrufu

Kalite siniri: tasarruf icin asla tahmin yurutulmez; gereken dosya okunur, gereken test calisir.

## 2.1 Baglam yonetimi

### Oturum karari satiri
- Ne: First message of every new request states `Oturum karari: ~N cagri, esik M -> devam / yeni oturum (neden)`.
- Neden: The decision was being made silently with no estimate; the user could not see or correct it. The fixed format lets a script compare estimate vs actual.
- Nasil: Rule in AGENTS.md "Session Decision"; `context_guard.py` supplies M; `token_report.py` parses the line.
- Kanit: Calibration table in `reports/calibration.csv` (DBS).
- Bagimlilik: Genel (rule) + Claude Code (hook).
- Durum: Aktif.

### Baglam esigi notu
- Ne: On each new prompt, if context > 110k, inject a ~80-token `[baglam]` note with the call threshold; warn the user when the cache went cold.
- Neden: Model cannot see its own context size; a threshold turns "is it big?" into a number.
- Nasil: `scriptler/dbs-ornek/context_guard.py` (UserPromptSubmit).
- Kanit: Hook notes' running cost measured at 0.05% of total.
- Bagimlilik: Claude Code.
- Durum: Aktif.

### Devir notu (handoff)
- Ne: When splitting or switching sessions, a <= ~1500-token note with goal, decisions (not re-litigated), exact files/lines, read list, don'ts, verification.
- Neden: A weak note makes the new session re-explore and spend more than it saved.
- Nasil: `sablonlar/SESSION_HANDOFF.md` (template + 4-question pre-send check). Start with `fresh` context.
- Bagimlilik: Genel.
- Durum: Aktif.

### Bolme kurali
- Ne: Propose splitting at ~40+ estimated calls with independent parts (different files, no ordering, no shared results). Verification step is never split.
- Bagimlilik: Genel.
- Durum: Aktif.

### Cikmazdan geri donus
- Ne: When a failed approach filled context with large outputs, rewind to before it (`/rewind`) instead of continuing or compacting.
- Bagimlilik: Claude Code (concept: restart from a checkpoint).
- Durum: Aktif.

## 2.2 Okuma disiplini

### Proje haritasi, bolum bazli okuma
- Ne: `PROJECT_MAP.md` holds only what code does not show easily (scope rules, domain rules, module -> file lists, open decisions, risks). Agent reads core sections 1-7 + only the matching module block via one `sed` command.
- Neden: Full map read every task ~19.6 KB; core + one module ~8.5 KB.
- Nasil: `sablonlar/PROJECT_MAP.dbs-cekirdek.md`; module headings `###` with unique first word so `sed -n -e '/^### Name/,/^##/p'` works.
- Kanit: Audit: 187 paths, none stale; median 1 exploration call before editing.
- Bagimlilik: Genel.
- Durum: Aktif.

### Haritada olmayacaklar
- Ne: Routes, model fields, schema are NOT in the map; get them from code (`php artisan route:list`, etc. listed in map section 2).
- Neden: Copied facts go stale; code is the source of truth.
- Bagimlilik: Genel.

### Once ara, sonra satir araligi oku
- Ne: `rg -n` to locate, then read only that range; parallel independent reads in one message; never re-read a file to verify an edit.
- Bagimlilik: Genel.
- Durum: Aktif.

### Okunmayacak klasorler
- Ne: `vendor/`, `node_modules/`, build/cache dirs are off-limits; logs only for debugging; DB file only when contents are needed.
- Bagimlilik: Genel (paths per stack).

## 2.3 Cikti kontrolu

### Buyuk Bash ciktisini kirpma
- Ne: Bash output > 4k tokens is replaced with head 40 / tail 80 lines + path to full text on disk. `# full-output` in the command skips it. If the file cannot be written, nothing is trimmed (no info loss).
- Nasil: `scriptler/dbs-ornek/output_guard.py` (PostToolUse, `updatedToolOutput`). Other tools get a ~50-token warning note.
- Kanit: Large outputs were inflating context permanently (paid on every later call).
- Bagimlilik: Claude Code (elsewhere: instruct `| tail -n 30`).
- Durum: Aktif.

### Test ciktisi
- Ne: Run `--filter` first, full suite once; report only summary lines.
- Bagimlilik: Genel.

### Kendi scriptlerinin ciktisi ozet olsun
- Ne: Project QA scripts print a deduplicated summary (one line per page + finding type, max 25 groups); full detail goes to a JSON file.
- Kanit: An 81-finding browser QA run could push 10k+ tokens into context; summary is a few hundred.
- Bagimlilik: Genel.

## 2.4 Delegasyon

### Ucuz modelde salt-okuma arama ajani
- Ne: Broad sweeps ("where is this used", many files) go to a project `Explore` agent on Sonnet with `omitClaudeMd: true` and project read rules in its body; only the conclusion returns.
- Nasil: `sablonlar/Explore.agent.md`. Pass `model: opus` only for analysis-heavy research.
- Kanit: Explore previously ran on Opus and grew cost/context.
- Bagimlilik: Claude Code (concept: separate cheap chat for search).
- Durum: Aktif.

### Alt ajan / oturum talimatlari Ingilizce
- Ne: Sub-agent prompts and session briefs are English; brief starts with "Reply to the user in Turkish."
- Kanit: ~4000 units saved per handoff (est., brief ~1500 -> ~1000 tokens).
- Bagimlilik: Genel.

## 2.5 Model ve efor

- Pick model / fast mode at session start (mid-session switch rewrites cache).
- Suggest low effort for mechanical work (renames, doc/config edits); default for design and debugging.

## 2.6 Talimat dili ve boyutu

### Ajan dosyalari Ingilizce
- Ne: `AGENTS.md`, `PROJECT_MAP.md`, skills in English; user-facing language rule stays ("reply in Turkish"); Turkish UI strings and domain terms kept verbatim.
- Neden: These load into context on every call / every relevant task; English is fewer tokens.
- Kanit: Skill files ~25% fewer tokens (est., not tokenizer-measured).
- Bagimlilik: Genel.

### Ilgisiz skill ve baglayicilari kapatma
- Ne: 28 unrelated skills set to `off` / `name-only` / `user-invocable-only`; unused connectors (e.g. claude.ai Docs) disabled per project.
- Neden: Every skill description and tool schema is fixed load in every call.
- Nasil: `.claude/settings.local.json` (machine-local).
- Bagimlilik: Claude Code.

## 2.7 Yazma

- Small changes with `Edit`; whole-file `Write` only for new files or mostly-changed files (output costs 5x).

## 2.8 Tarayici

- Verify with page text / accessibility tree / find; screenshots only when a visual decision is needed, at half scale. Chain steps in one batch call.
- Design: present 3 versions side by side on one page in one preview.

## 2.9 Bellek

- Ne: Save a non-obvious fact to persistent memory (or the project map if it is map info) when rediscovering it would cost 3+ calls.
- Kanit: ~30 tokens per call for the rule; memory plugins rejected (see `10-vazgecilenler.md`).
- Bagimlilik: Genel.
