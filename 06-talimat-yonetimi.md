# 06 - Talimat ve Skill Yonetimi

## Kabul kurali (kesin)

- Nothing is added unquestioned; read the source first.
- "Install" does not mean take all of it: adapt, keep only relevant and useful parts.
- Drop anything that conflicts with project decisions.
- Weigh cost vs benefit: if token cost exceeds the benefit, warn and do not add.
- Keep adapted skills short; note the source and the parts not taken at the end of the file.
- Same rule for this guide: external sources enter only as decisions (`11-dis-kaynak-kararlari.md`).

## Talimat dosyasi yazimi

- Imperative, short bullets; no prose explanations in always-loaded files. The "why" lives here in the guide or in CHANGELOG.
- One fact in one place; other files point to it.
- Mark what is strict ("strict", "never") vs default.
- Give exact commands the agent can run (e.g. the `sed` read command) instead of describing intent.
- Fixed output formats (e.g. the session decision line) when a script must parse them.
- Language block: reply language, file languages, verbatim UI strings.

## Skill tetikleme

- `description` in English; quote the user's native-language trigger phrases inside it (e.g. "uygulama guvenli mi").
- If a skill's output must stay in the user's language, say so explicitly in the skill ("The report is written in Turkish"), otherwise English instructions shift output language.

## Ilk degerlendirme sorulari

1. What problem in this project does it solve? Is there evidence the problem exists?
2. What does it load into every call (tokens)? What does it add per task?
3. Does it duplicate or conflict with an existing rule?
4. Can a 1-line rule capture the useful part instead of a whole tool?
