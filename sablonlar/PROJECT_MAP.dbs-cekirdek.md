# DBS Project Map

Last updated: 2026-12-12

Short, durable project map. Lists that can be generated from code at any time (routes, fields, migrations) are not kept here; get them fresh with the commands below. Change history is in `CHANGELOG.md` and Git commits. UI rules are in `docs/UI_SYSTEM.md`.

## 1. Summary

DBS is a Laravel-based association information system (Dernek Bilgi Sistemi) for the Kizilelma Search and Rescue Association (Kizilelma Arama Kurtarma Dernegi):

- Organization and branch management
- Members/users, profiles, encrypted identity fields, one-time admin login link
- Operations: auto-generated code, invitation accept/decline, per-day attendance, completion
- Daily attendance points and leaderboard
- Certificate upload and admin/branch approve-reject (with rejection reason)
- Inventory CRUD
- Logo-branded XLSX/PDF exports: operation personnel manifest (AFAD), inventory list (Kizilelma)

Stack: PHP ^8.3, Laravel ^13, Spatie Permission ^7.3, SimpleXLSXGen ^1.5, Dompdf 3.1.6 (pinned), Blade + Tailwind 4 + Vite + vanilla JS, Lucide. Default DB: `database/database.sqlite`. Timezone: `Europe/Istanbul`.

Commands:

| Task | Command |
| --- | --- |
| Test | `php artisan test` (or `composer test`) |
| Browser QA | `composer ui-check` (`-- --focus=leaderboard`, `--port=`, `--keep`) |
| Format | `vendor\bin\pint` |
| Frontend build | `npm run build` |
| Blade compile check | `php artisan view:cache` |
| Development | `composer dev` |

## 2. Getting Current Info from Code

Not kept in the map; fetch with a command when needed:

| Need | Command / source |
| --- | --- |
| All routes, middleware | `php artisan route:list` (narrow with `--path=operations`, `--name=branch.`) |
| Model fields, casts, relations | `php artisan model:show Operation` or `app/Models/*.php` |
| Table schema | `rg -n -e "Schema::" -e "table->" database/migrations` |
| Usage of a model | `rg -n -e "ModelName" -e "table_name" app routes resources database` |
| Route -> view link | `rg -n -e "route\('name" -e "view\('name" app resources routes` |
| File list | `rg --files -g '!vendor/**' -g '!storage/**' -g '!bootstrap/cache/**' -g '!node_modules/**'` |
| Seed accounts | `database/seeders/RolesAndAdminSeeder.php`, `DemoDataSeeder.php` |

Do not read: `vendor/**`, `node_modules/**`, `storage/framework/**`, `bootstrap/cache/**`, `storage/app/public/**` (user uploads), `storage/logs/**` (debugging only), `database/database.sqlite`, `.env`.

## 3. Roles, Scope and Authorization

Roles (Spatie): `admin`, `branch`, `user`. Middleware: `auth`, `role:<role>` (`EnsureUserHasRole`), `force_password_change`.

| Role | Scope |
| --- | --- |
| admin | Global: all organizations, branches, users, operations, certificates, inventory |
| branch | Own `organization_id + branch_id`; inventory by `branch_id` |
| user | Own record; operations via `Operation::visibleToUser()` (own `organization_id + branch_id`) |

Rules:

- Every record from route model binding is scope-checked in the backend; out of scope = 403. Existing examples: `BranchUserController::authorizeBranchUser`, `CertificateReviewService::canReview`, branch operation/inventory controller checks.
- List filters and exports use the same scope query; never rely on frontend hiding alone.
- Login and password-change rules: module "Auth / Password".

## 4. Shared Files and Path Shorthand

Path shorthand: controller names are under `app/Http/Controllers/`; view paths (`admin/`, `branch/`, `partials/`, `components/` etc.) are under `resources/views/`; `x/*` = all files in that folder. JS/CSS are single files (`resources/js/app.js`, `resources/css/app.css`): find the listed selector/comment with `rg -n`. `Test:` = `php artisan test tests/Feature/<File>.php --filter="<key>"`.

Shared by all modules:

- `routes/web.php` (all routes; routes shared by admin+branch are in the `$managementRoutes` closure), `routes/console.php` and `welcome.blade.php` (`/`, Laravel default), `Controller.php`
- `config/filesystems.php` (`public`/`local` disks), `config/permission.php` (Spatie); other `config/*` are Laravel defaults
- Shell, `components/*`, `resources/css/app.css`, palettes: module "Menu / UI"
- Shared `resources/js/app.js`: `[data-profile]` (tabs: profile, member/branch/operation detail), `form[data-live-search]`, `form[data-auto-submit]`, `#organization_id` -> `#branch_id`, `#confirm-dialog`, `[data-toast]`

## 5. How to Read / Module Index

Sections 1-7 are the core: always read. Section 8 has one block per module (rules not obvious from code + files to open + tests): read only the matching blocks. Section 9 only when editing this map. Command: `AGENTS.md` step 2.

Cross-cutting work (all lists/tables/forms, shell): read `Menu` plus every affected module block, not only the closest one.

Module names (the `/^### <Name>/` pattern): `Auth`, `Users`, `Operations`, `Leaderboard`, `Certificates`, `Branches`, `Dashboard`, `List Sorting`, `Duty Roles`, `Dues`, `Inventory`, `Exports`, `Menu`, `Skills`, `Tests`.

## 6. Open Decisions

Do not do broad refactors until these are settled:

1. No call notification: members see calls only in the panel/dashboard (no email/SMS infrastructure).
2. Should `force_password_change` apply to the branch/admin route groups?
3. Should the legacy points structure (`operation_points`, `OperationPoint`, `OperationPointLedger`) be deleted?
4. Certificate file policy: no file type restriction (`file|max:10240`), files reachable by public URL.
5. The dues amount is not compared with the receipt amount; checking it is up to the approver.
6. Inventory is fully manual; will barcode/QR/integration be wanted?

## 7. Known Risks and Missing Tests

- Race condition in operation code generation (unique catches it, no retry).
- Report logos: XLSX package integrity is tested; PDF logo appearance is not tested automatically.
- Not all tenant security scenarios are tested. Suggested: a branch cannot see another branch's users/certificates; a used/expired login token fails; out-of-scope `/operations/{id}` returns 403; a user cannot withdraw another user's certificate; the code sequence increments for the same day/org/branch; force password change blocks protected routes.
- README is still the Laravel default; the `composer.json` name is `laravel/laravel`.
- No middleware for security headers (CSP, X-Frame-Options, nosniff, Referrer-Policy).
- `Model::preventLazyLoading()` is off; N+1 issues are not caught in development (check the tests before enabling it).
- `composer audit` previously showed security advisories for locked dependencies; a controlled update is separate work.

## 8. Modules
## 9. Maintaining This Map

- Write here only what is not easy to get from code: scope rules, domain rules, module -> file lists, open decisions, risks.
- Keep this file in English; Turkish UI strings stay verbatim.
- Domain rules go at the top of the matching section 8 block; rules for every module go in section 3.
- A new file goes into its module block; a new module gets a new `###` block in section 8 and its name in the section 5 index. Only module headings use `###`, and each name's first word stays unique (the read command matches it).
- Handoff notes refer to modules by their section 8 heading names; details in `docs/SESSION_HANDOFF.md`.
- When a decision is resolved, remove it from "Open Decisions" and, if needed, write it as a rule in section 3 or the module block.
- Change records go in `CHANGELOG.md`.
- `scripts/map_check.py` (listed paths must exist; every app/routes/views/tests/seeders/factories/config file must be in a block) runs via the `map_guard.py` hook after Edit/Write; for files written with Bash, run `composer map-check` by hand.
