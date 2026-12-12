# Ajan Kurulum Yonergesi

Bu dosya, rehberi yeni bir ortama (yeni makine, yeni proje ya da yeni harness) entegre edecek ajan icindir. Kullanici sana bu klasoru gosterip "incele ve kendine entegre et" dediyse buradan basla.

## Rol ve sinirlar

- You are integrating the owner's own guide into a new setup. Reply to the user in Turkish.
- The guide applies its own adoption rule to itself (`06-talimat-yonetimi.md`): do not copy everything. Take what fits this harness and project; drop the rest and say why.
- `sablonlar/*dbs*` and `scriptler/dbs-ornek/` are reference implementations from one project (DBS, Laravel). Never copy their project-specific content (modules, domain rules, paths, Laravel commands) into another project.
- Change nothing before the user approves the plan in step 4. Do not commit or push unless asked.

## Adimlar

### 1. Ortami tani
Find out and note briefly:
- Harness and model(s); does it support: an always-loaded rules file, on-demand skills/docs, hooks (which events), sub-agents with model choice, persistent memory, prompt caching, a context-size indicator, usage/transcript export?
- Project: stack, size (file count), existing rules files, test command, git status, whether there is a UI.
- New machine only, or new project too?

### 2. Rehberi oku (bu sirayla, yalniz gerekeni)
1. `README.md` (structure, item format).
2. `01-maliyet-modeli.md` (why every rule exists).
3. `07-harness-tasima.md` (map each concept to this harness).
4. `02-token-tasarrufu.md`, `03-kalite.md` (the practices).
5. `10-vazgecilenler.md` (do not re-propose these without new evidence).
6. `08-kurulum.md` (checklist), then only the templates/scripts you plan to use.

### 3. Oneri tablosu hazirla
For every practice in `02` and `03` (and each hook in `04`), one row:

| Uygulama | Karar | Bu ortamda nasil | Neden | Maliyet |
| --- | --- | --- | --- | --- |
| e.g. Output trimming | Uyarla | Rule "pipe to tail" (no hooks here) | Large outputs stay in context | ~20 tokens/call rule |

Karar: `Aynen al` / `Uyarla` / `Alma`. Every `Alma` gets a reason (harness lacks feature, project too small, conflicts with an existing rule...). Mark items that need a measurement before deciding.

### 4. Kullanicidan onay al
Show the table, the list of files you will create/change, and anything machine-local (user settings, memory). Wait for approval; apply the user's edits to the plan.

### 5. Uygula
- Rules file: build from `sablonlar/AGENTS.dbs-ornek.md` structure, with this project's facts only. Keep it short and imperative.
- Project map: only if the project is big enough that re-exploration is a real cost; use the core structure in `sablonlar/PROJECT_MAP.dbs-cekirdek.md`.
- Hooks: port from `scriptler/dbs-ornek/` per `04-otomasyon.md` principles (never block on own error, block at most once, short prefixed notes). Adjust paths and scope lists.
- Register `scriptler/rehber_guard.py` at user level if the harness supports Stop hooks (`04-otomasyon.md`).
- Re-measure cost constants (`01`) once a few real tasks have run; until then use the table as an approximation and say so.

### 6. Dogrula ve raporla
- Run each new hook with a sample input (empty, normal, trigger case); validate settings JSON.
- Open a fresh session (or ask the user to) and confirm the rules load and hooks fire.
- Report in Turkish: what was taken, adapted, skipped (with reasons), what is unverified, and what to measure later.
- If you learned something reusable about a new harness, propose adding it to `07-harness-tasima.md` in the guide's item format.
