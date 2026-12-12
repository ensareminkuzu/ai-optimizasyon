# <Project> Map

<!-- Only what code does not show easily. Agents read sections 1-7 + one section 8 block per task. -->

## 1. Summary

- Stack: <framework, versions, frontend>.
- Purpose: <one or two lines>.

## 2. Getting Current Info from Code

<!-- Commands instead of copied facts: copied facts go stale. -->
- Routes: `<e.g. php artisan route:list --except-vendor>`
- Schema: `<e.g. php artisan db:show / migrations folder>`
- Tests: `<test command> --filter=<Name>`

## 3. Roles, Scope and Authorization

- <Who sees what; ownership/tenant rules every module must respect.>

## 4. Shared Files and Path Shorthand

- <Layouts, shared components, base classes; shorthand used in section 8 (e.g. "C:" = app/Http/Controllers/).>

## 5. How to Read / Module Index

- Read the block(s) matching the request. Cross-cutting work: <shared block> + every affected block.
- Modules: <Auth>, <Users>, <Orders>, ...

## 6. Open Decisions

- <Undecided questions; remove when resolved and write the rule where it belongs.>

## 7. Known Risks and Missing Tests

- <Fragile areas, untested flows.>

## 8. Modules

### <Auth> / <Password>

- Rules: <domain rules for this module>.
- Files: `<controller>`, `<views>`, `<tests>`.

### <Orders>

- Rules: ...
- Files: ...

## 9. Maintaining This Map

- Only module headings use `###`, and each name's first word is unique (the read command matches it).
- A new file goes into its module block; a new module gets a block and an index entry.
- `scripts/map_check.py` (optional) verifies listed paths exist and every app file belongs to a block.
