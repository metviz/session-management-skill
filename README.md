# 🧠 session-management — Claude Code Skill

> Never lose your AI session context again. Checkpoint your work, leave a `handoff.md` for the next session, resume seamlessly, and get warned before your context window runs out.

A **Claude Code skill** that persists project state across sessions using local JSON checkpoints and a structured `handoff.md`. Built for long-running projects — bioinformatics pipelines, app development, research workflows — where continuity between AI sessions matters.

> 💡 **Works standalone or alongside GSD** — see [comparison below](#-vs-gsd-get-shit-done).

---

## ✨ Features

| Feature | Description |
|---|---|
| 📌 Append-only checkpoints | Every save adds a new entry — nothing is ever overwritten |
| ⚠️ Context window monitor | Warns at 80% usage and suggests saving before cutoff |
| 🧹 Temp file cleanup | Optionally delete plots, exports, scratch files at checkpoint time |
| 🤝 `handoff.md` | Six fixed sections: goal, state, files, changes, dead ends, next step — so the next session never repeats a ruled-out approach |
| 📄 Transcript archive | Copies a Claude Code `/export` transcript into `~/.ai_memory/transcripts/<project>/` — the original is never moved |
| 🖥️ Shell history (opt-in) | Stores the last 50 shell commands in the checkpoint when you pass `capture_history=True` |
| 📖 Session summary | Human-readable history to brief Claude when resuming |
| 🗂️ Per-project isolation | Separate memory file per project name |

---

## 📦 Install

**Option A — Clone directly into your Claude skills folder:**
```bash
git clone https://github.com/metviz/session-management-skill ~/.claude/skills/session_management
```

**Option B — Unzip from `.skill` file:**
```bash
mkdir -p ~/.claude/skills
unzip session_management.skill -d ~/.claude/skills/
```

Claude Code picks it up automatically on the next session — no config needed.

---

## 🚀 Usage

```python
from scripts.session_continue import SessionContinue

sc = SessionContinue(project_name="MyProject")

# 1. Check context window health
sc.check_context(current_usage_pct=85)
# ⚠️  Context window at 85% (threshold: 80%)
# Recommend saving a checkpoint now for smooth session continuity.

# 2. Save a checkpoint
sc.update_checkpoint(
    notes="Completed GWAS parser optimization; fixed edge case in VCF reader.",
    skills=["R-squared filtering", "Flutter state management"],
    files_to_cleanup=["temp_plot.png", "scratch_output.csv"]
)
# → Memory synced (3 checkpoints). Session ready for restart.

# 3. Resume — print summary to brief Claude
print(sc.summary())

# 4. Leave a handoff.md for the next session
sc.write_handoff(
    goal="Ship GWAS parser that handles multi-allelic sites.",
    current_state="Parser passes 41/43 tests; multi-allelic split still wrong.",
    files=["parser/vcf.py — split logic", "tests/test_vcf.py"],
    changed=["Rewrote split_alleles() to iterate ALT fields"],
    failed={"Regex-based ALT split": "breaks on symbolic alleles like <DEL>"},
    next_step="Fix genotype index remap in split_alleles().",
)
```

`handoff.md` always has the same six sections, so a fresh session knows where to look:

| # | Section | Holds |
|---|---------|-------|
| 01 | THE GOAL | What "done" means |
| 02 | CURRENT STATE | What works / what is broken now |
| 03 | FILES INVOLVED | Paths that matter, and why |
| 04 | WHAT CHANGED | Edits made this session |
| 05 | WHAT FAILED + WHY | `✗ DEAD END` per abandoned approach, with reason — `RULED OUT` |
| 06 | NEXT STEP | One next action + a `DO NOT REPEAT` list |

---

## 💬 Claude Trigger Phrases

Claude Code activates this skill automatically when you say:

- `"save my session"` / `"checkpoint progress"`
- `"resume where I left off"` / `"don't lose my context"`
- `"sync memory"` / `"log what I've done"`
- `"write a handoff"` / `"handoff.md"`
- Context window reaches **80%+**

---

## 📁 File Structure

```
~/.claude/skills/session_management/
├── SKILL.md                  # Skill definition + Claude instructions
├── README.md                 # This file
├── .gitignore
└── scripts/
    └── session_continue.py   # Core implementation
```

Checkpoints are stored at:
```
~/.ai_memory/<project_name>_memory.json
~/.ai_memory/transcripts/<project_name>/     # archived /export transcripts
```

The handoff is written into the directory you run from (override with `path=`):
```
<your project>/handoff.md
```

Each checkpoint entry looks like:
```json
{
    "timestamp": "2026-04-15T10:32:00.123456",
    "notes": "Optimized GWAS parser; added Flutter UI hooks.",
    "skills_acquired": ["R-squared filtering", "Flutter state management"],
    "project": "VarViz_Dev"
}
```

A generated `handoff.md` looks like:
```markdown
# HANDOFF — VarViz_Dev

## 01. THE GOAL
Ship GWAS parser that handles multi-allelic sites.

## 02. CURRENT STATE
Parser passes 41/43 tests; multi-allelic split still wrong.

## 03. FILES INVOLVED
- parser/vcf.py — split logic
- tests/test_vcf.py

## 04. WHAT CHANGED
- Rewrote split_alleles() to iterate ALT fields

## 05. WHAT FAILED + WHY
- ✗ DEAD END: Regex-based ALT split
  - WHY: breaks on symbolic alleles like <DEL>
  - RULED OUT

## 06. NEXT STEP
Fix genotype index remap in split_alleles().

**DO NOT REPEAT:**
- Regex-based ALT split
```

To resume, tell Claude: *"Read handoff.md and continue from 06."*

### After saving: free up context

Once a checkpoint or handoff is written, Claude offers a restart option instead of stopping silently. You choose — Claude only suggests:

| Option | What it does | Use when |
|--------|--------------|----------|
| `/compact` | Summarizes the conversation in place; session continues | Work continues on the same task |
| `/clear` | Wipes context; then *"Read handoff.md and continue from 06."* | Switching tasks, or context is polluted |
| New session (`claude`), or `claude --continue` / `/resume` | Fresh process, or reopen a past conversation | Ending for the day |

Claude also offers any other session-restart skills you have installed (e.g. `/context-save` + `/context-restore`, GSD's `/gsd-pause-work` + `/gsd-resume-work`).

---

## 🔒 Nothing is Ever Lost

- Checkpoints are **append-only** — the file only grows
- Files are deleted **only** if explicitly passed to `files_to_cleanup`
- `handoff.md` is overwritten on each write (it describes *now*), but every handoff is also appended to the checkpoint log under `extra.handoff`
- Saving at 80% context is a precaution, not a reset — you keep working after
- Think of it like `git commit` mid-feature: preserved, continuable

---

## 🛠️ API Reference

### `SessionContinue(project_name)`
Initialize for a named project. Creates `~/.ai_memory/<project>_memory.json`.

### `.check_context(current_usage_pct, threshold=80)`
Prints a warning and ready-to-run snippet if usage ≥ threshold.

### `.update_checkpoint(notes, skills, files_to_cleanup=None, extra=None, transcript_path=None, capture_history=False)`
Appends a checkpoint entry. Optionally deletes temp files.
- `transcript_path` — path to a Claude Code `/export` file. A copy is archived and its location stored in the entry as `transcript_archive`. A missing file prints a warning; the checkpoint is still saved.
- `capture_history` — if `True`, stores the last 50 commands from `~/.bash_history` or `~/.zsh_history` as `shell_history`. **Off by default: shell history can contain secrets typed on the command line.** Review before sharing the memory file.

### `.archive_transcript(transcript_path)`
Copies a transcript into the archive on its own. Returns the archived path, or `None` if the source is missing.

### `.list_transcripts()`
Returns the paths of all archived transcripts for this project, oldest first.

### `.capture_shell_history(last_n=50)`
Returns the most recent shell commands as a list (empty if no history file is readable).

### `.write_handoff(goal, current_state, files, changed, failed, next_step, do_not_repeat=None, path="handoff.md")`
Writes the six-section `handoff.md` and appends the same fields to the checkpoint log. Returns the file's absolute path.
- `failed` — dict of `{approach tried: why it failed}`; each becomes a `✗ DEAD END … RULED OUT` entry.
- `do_not_repeat` — defaults to the approaches in `failed`; pass a list to add anything else the next session must not retry.

### `.summary(last_n=5, show_history=False)`
Returns a formatted string of the last N checkpoints — paste into Claude to resume. Shows the archived transcript path when there is one; `show_history=True` adds the last 10 captured shell commands per entry.

### `.latest()`
Returns the most recent checkpoint dict, or `None`.

### `.load_history(last_n=None)`
Returns the full checkpoint list, optionally trimmed to last N entries.

---

## ⚔️ vs GSD (Get Shit Done)

[GSD](https://github.com/gsd-build/get-shit-done) is a popular full-scale spec-driven development system for Claude Code (53k ⭐). It also deals with context rot — but differently. Here's how they compare:

| | `session-management` (this) | GSD's `/clear` approach |
|---|---|---|
| **What it does** | Saves state to disk before context fills | Wipes context window completely |
| **After clearing** | `sc.summary()` reloads from `~/.ai_memory/` | `/gsd-resume-work` reloads from `.planning/` files |
| **State storage** | JSON checkpoint outside the project + `handoff.md` inside it | `STATE.md`, `ROADMAP.md`, `HANDOFF.json` inside `.planning/` |
| **Requires GSD?** | ❌ Fully standalone | ✅ Needs full GSD install |
| **Tracks skills learned** | ✅ | ❌ |
| **Cross-project memory** | ✅ Isolated per project name | ❌ Per-project only |
| **Install size** | One ~350-line file, Python stdlib only | Full npm package, 30+ commands |
| **Works with any project** | ✅ Drop in anywhere | ✅ But needs GSD workflow |

### How GSD handles context

GSD's own docs recommend: *"Clear your context window between major commands: `/clear` in Claude Code. GSD is designed around fresh contexts — every subagent gets a clean 200K window. If quality is dropping in the main session, clear and use `/gsd-resume-work` or `/gsd-progress` to restore state."*

The difference: `/clear` in GSD only works safely **because** GSD's planning files exist. Without them, clearing means starting from scratch.

### Using both together ✅

They're complementary, not competing. GSD even has **project skills awareness** — its agents automatically discover and load skills from your project. That means you can drop `session-management` into a GSD project and it gets picked up automatically.

**Recommended pattern with GSD:**
```bash
# Before running /clear between phases:
sc.update_checkpoint(
    notes="Finished phase 2 — auth flow complete.",
    skills=["JWT handling", "httpOnly cookies"]
)
sc.write_handoff(...)   # if the phase is unfinished

# Now safely clear
/clear

# Resume with GSD
/gsd-resume-work
```

This gives you **two layers of recovery**: GSD's planning files + your own portable checkpoint that survives outside any specific project or tool.

---

## 📄 License

MIT — use freely, modify as needed.
