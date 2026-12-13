# 03 - Kalite

## 3.1 Talimat mimarisi (hangi bilgi nerede)

| Katman | Dosya | Icerik | Ne zaman yuklenir |
| --- | --- | --- | --- |
| Kurallar | `AGENTS.md` (+ `CLAUDE.md`) | How to work: reading, language, session, git, changelog | Every call |
| Harita | `PROJECT_MAP.md` | What code does not show: scope/domain rules, module -> files, open decisions, risks | Core + 1 module per task |
| Alan dokumani | e.g. `docs/UI_SYSTEM.md` | Design decisions, component contracts, pre-delivery checklist | Only for that kind of work |
| Skill | `.claude/skills/*` | Task methods (backend checklist, UI review, security audit) | On demand |
| Bellek | auto-memory | User feedback and non-obvious facts | Index every call |
| Gecmis | `CHANGELOG.md` | History | Never, unless needed |

- Kural: a fact lives in one place; others point to it.
- Agents.md is short and imperative; long procedures go to on-demand docs.

## 3.2 Tahmin etmeme siniri

- Ne: "Never guess to save tokens where unsure; read the needed file, run the needed test."
- Neden: Token rules otherwise push toward skipping verification; wrong code costs more than one read.
- Bagimlilik: Genel.

## 3.3 Dogrulama

- Behavior changes get a related feature test considered.
- Tests: filtered first, full suite once.
- Previewable changes verified in the browser by the agent (text checks first), not left to the user.
- Multi-role / multi-palette / mobile width checks for UI (DBS: contrast 4.5:1 / 3:1 and horizontal overflow measured per page).
- Route-model-bound records: always check organization/branch/owner scope.

## 3.4 Onay kapilari

### 3 tasarim versiyonu
- Ne: Any UI work: apply project design rules, present 3 versions, user picks, no coding before approval.
- Neden: User requirement (2026-12-11); prevents costly redesign loops.
- Bagimlilik: Genel.
- Durum: Aktif.

### Dokunulmayacaklar
- Preserve form action/name/method, CSRF, old input, role checks; UI components do not query data.

## 3.5 Izlenebilirlik

### CHANGELOG zorunlulugu
- Ne: Every code/doc change adds a top entry: changed files, what, why, test/command, notes/risk.
- Nasil: Stop hook `changelog_guard.py` blocks once if files changed this turn but CHANGELOG did not.
- Kanit: Before the hook, 14 of 50 editing prompts had no entry.
- Bagimlilik: Genel (hook: Claude Code).

### Harita guncelligi
- Ne: `map_check.py` verifies every listed path exists and every app file belongs to a module; runs after Edit/Write via `map_guard.py`.
- Kanit: Map was edited in 22 prompts but checked by hand only 7 times.
- Bagimlilik: Proje (script) + Claude Code (hook).

## 3.6 Proje skill'leri

- Backend: rules + finish checklist (validation, scope, roles, tests).
- UI review: accessibility, form, focus, theme, content; output as `file:line` list.
- Security audit: project trust boundaries, OWASP Top 10 checklist, prove-then-refute, report format.
- All adapted from external sources under the adoption rule (`06-talimat-yonetimi.md`); source and skipped parts noted at file end.

### Ask for an existing reference before generating design versions
- Ne: Before producing the 3 design versions for a UI task, ask once whether a reference design, mockup or sibling project already exists.
- Neden: In DBS (login redesign, 2026-12-13) two rounds of 3 hand-built canvas versions (~60 calls, ~100k context) were discarded when the user pointed to a finished login package in another repo and asked for a 1:1 port.
- Nasil: Add the question to the first message of a design task (one line, next to the session decision); if a reference exists, port/adapt it instead of generating versions.
- Kanit: Single observation (DBS login session); porting the reference took ~15 calls after the switch.
- Bagimlilik: Genel
- Durum: Deneme
