---
paths:
  - "docs/**"
  - "**/docs/**"
  - "project.yaml"
  - "**/project.yaml"
---
# Documents zone (status, backlog, decisions, design)

Witness: WITNESS-DOCS

**Owner**: `game-producer` = `docs/BACKLOG.md`, `docs/STATUS.md`, `docs/SESSION.md`, `docs/LOG.md`, `docs/archive/`, `.claude/rules/`. `creative-director` = `docs/DESIGN.md`, `docs/DECISIONS.md`, `docs/pillars.md`. `technical-director` = `docs/adr/`. `game-prototyper` = `docs/prototypes/`. `steam-release-engineer` = `docs/STEAM.md`. `project.yaml`: only the stage gate changes `stage`. Each agent writes its report in `docs/reports/` and its evidence in `docs/evidence/<row>/`.

**Do not touch**: another owner's documents (ask for the change); `docs/archive/` (history); old entries of `docs/SESSION.md` (append-only).

**Pitfalls**
- Read in chunks: documents over 40 KB with `grep -n` or `offset`/`limit`, never whole. After a context compaction, `docs/SESSION.md` first.
- A row enters with finding · data · rule · metric · cost · owner · status; without data or metric, "needs measuring". Label verified / reported / assumed; a SHA is quoted from git, not from memory.
- An agent marked "completed" may still be waiting for its children: look at commits and processes. SubagentHandback delivers ONE report; when resuming, answer with `SendMessage({to:"main"})`.
- The owner only decides money, security, irreversible actions and new products (`project.yaml`); everything else is written down in the decision log.

**Minimum gate after touching the zone**: there is no game gate; check that the quoted paths exist (`ls`) and, if `project.yaml` was touched, that it parses (`ruby -ryaml -e 'YAML.load_file("project.yaml")'`).
