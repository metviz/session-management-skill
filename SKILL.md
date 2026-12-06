---
name: session-management
description: >
  Persist and resume AI-assisted development sessions across restarts using structured JSON
  checkpoints. Use this skill whenever a user wants to save progress between Claude Code sessions,
  checkpoint a project state, resume work from a previous session, track skills or milestones
  acquired during development, clean up temp files after a session, or avoid losing context
  when switching tasks. Trigger on phrases like "save my session", "checkpoint progress",
  "resume where I left off", "don't lose my context", "write a handoff", "handoff.md", "sync memory", "log what I've done",
  or any mention of session continuity, project memory, or inter-session state.
---

# Session Management Skill

Saves and restores project-level context across Claude Code sessions using local JSON checkpoints.
Designed for long-running projects (bioinformatics pipelines, apps in development, research workflows)
where continuity between AI sessions matters.

---

## When to Use

- User is ending a session and wants to preserve state
- User is starting a new session and wants to resume from a checkpoint
- User wants to log milestones, notes, or newly acquired skills
- User wants a `handoff.md` so the next session knows the goal, state, dead ends, and next step
- User wants to clean up temp files (plots, exports, scratch outputs) after a task
- User is working across multiple projects and needs isolated memory per project

---

## How It Works

Checkpoints are stored in `~/.ai_memory/<project_name>_memory.json` as an append-only JSON array.
Each entry captures a timestamp, freeform notes, and a list of skills or milestones acquired.
Optional temp file cleanup runs at checkpoint time.

---

## Core Script

The canonical implementation lives at `scripts/session_continue.py` in this skill folder.
Copy it into the user's project or run it directly.

```python
# Minimal usage
from session_continue import SessionContinue

sc = SessionContinue(project_name="MyProject")
sc.update_checkpoint(
    notes="Completed feature X; fixed edge case in parser.",
    skills=["Async I/O patterns", "Pandas groupby optimization"],
    files_to_cleanup=["temp_plot.png", "scratch_output.csv"]
)
```

---

## Workflow

### 1. Saving a Checkpoint

Call `update_checkpoint()` with:
- `notes` (str): Summary of what was accomplished this session
- `skills` (list[str]): New techniques, patterns, or knowledge gained
- `files_to_cleanup` (list[str], optional): Temp files to delete
- `transcript_path` (str, optional): Path to a Claude Code `/export` file. A copy is
  archived under `~/.ai_memory/transcripts/<project>/`; the original is never moved.
  Suggest the user run `/export` first when they want the full transcript kept.
- `capture_history` (bool, default `False`): Store the last 50 shell commands in the
  checkpoint. Only enable when the user asks — shell history can contain secrets.

Returns: `"Memory synced. Session ready for restart."`

### 2. Reading Previous Checkpoints

```python
import json, os

project = "MyProject"
path = os.path.expanduser(f"~/.ai_memory/{project}_memory.json")

with open(path) as f:
    history = json.load(f)

for entry in history[-3:]:  # last 3 sessions
    print(entry["timestamp"], "—", entry["notes"])
```

### 3. Resuming in a New Session

At the start of a session, load the latest checkpoint and paste it into your first message:

```python
sc = SessionContinue(project_name="MyProject")
# Read and print last entry to share with Claude
import json, os
path = os.path.expanduser("~/.ai_memory/MyProject_memory.json")
with open(path) as f:
    last = json.load(f)[-1]
print(last)
```

Then tell Claude: *"Here's my last checkpoint — pick up from here."*

### 4. Writing a Handoff (`handoff.md`)

A checkpoint records *what happened*. A handoff tells the next session *what to do and
what not to waste time on*. Write one whenever a session ends with work unfinished, or
when context is running out.

```python
sc.write_handoff(
    goal="Ship GWAS parser that handles multi-allelic sites.",
    current_state="Parser passes 41/43 tests; multi-allelic split still wrong.",
    files=["parser/vcf.py — split logic", "tests/test_vcf.py"],
    changed=["Rewrote split_alleles() to iterate ALT fields"],
    failed={"Regex-based ALT split": "breaks on symbolic alleles like <DEL>"},
    next_step="Fix genotype index remap in split_alleles().",
)
```

This writes `handoff.md` in the current directory with exactly these sections:

```markdown
## 01. THE GOAL            — the end result we are after, in one or two sentences
## 02. CURRENT STATE       — what works, what is broken, right now
## 03. FILES INVOLVED      — every path that matters, with why
## 04. WHAT CHANGED        — edits made this session
## 05. WHAT FAILED + WHY   — each entry: ✗ DEAD END: <approach> / WHY: <reason> / RULED OUT
## 06. NEXT STEP           — the single next action, then a DO NOT REPEAT list
```

Rules when filling it in:

- **01** states the goal, not the task list. A reader with no context must know what "done" means.
- **05** is mandatory even when empty. Every approach that was tried and abandoned goes here
  with the reason — this is what stops the next session from re-running the same dead end.
- **06** is ONE next step. `do_not_repeat` defaults to the approaches in `failed`; pass it
  explicitly to add other things to avoid (e.g. "do not re-run the 40-min full test suite").
- `handoff.md` is overwritten each time (it describes *now*); the same fields are appended
  to the JSON log under `extra.handoff`, so older handoffs are never lost.

To resume: tell Claude *"Read handoff.md and continue from 06."*

### 5. After Saving: Offer a Restart

Once a checkpoint or handoff is written, do not stop silently. Offer the user a way to
free up context, and let them pick — never run any of these unprompted:

| Option | What it does | Offer when |
|--------|--------------|------------|
| `/compact` | Summarizes the conversation in place; session continues | Work continues on the same task |
| `/clear` | Wipes context; start fresh, then *"Read handoff.md and continue from 06."* | Task is switching, or context is badly polluted |
| New session (`claude`), or `claude --continue` / `/resume` | Fresh process, or reopen a past conversation | Ending for the day |

Also offer any other session-restart skills installed in the environment (check the
available-skills list — e.g. `/context-save` + `/context-restore`, `/gsd-pause-work` +
`/gsd-resume-work`, `/remember`). Only name skills that are actually present.

Say something like:

> ✅ Checkpoint saved, `handoff.md` written. Want to free up context?
> `/compact` to keep going here, or `/clear` and resume from `handoff.md`.

`/compact` and `/clear` are user-typed commands — Claude cannot invoke them, only suggest them.

---

## File Structure

```
~/.ai_memory/
├── <project_name>_memory.json   # Append-only checkpoint log
└── transcripts/<project_name>/  # Archived /export transcripts (copies)

<your project>/
└── handoff.md                   # Latest handoff (overwritten; history kept in the JSON log)
```

Each checkpoint entry:
```json
{
    "timestamp": "2025-04-15T10:32:00.123456",
    "notes": "Optimized GWAS parser; added Flutter UI hooks.",
    "skills_acquired": ["Advanced R-squared filtering", "Flutter state management"],
    "project": "VarViz_Dev"
}
```

---

## Context Window Monitoring

Claude Code exposes the current context usage as a percentage. When usage crosses **80%**, Claude should proactively suggest running a checkpoint before the session degrades or gets cut off.

### What Claude should do at ≥ 80%

When you notice context is at or above 80%, pause and say:

> ⚠️ **Context window is at [X]% — recommend saving a checkpoint now.**
> Run `sc.update_checkpoint(...)` to preserve your session state before continuing.
> This ensures smooth continuity if the session needs to restart.

Then offer to generate the checkpoint call with notes pre-filled from the current session,
and to write `handoff.md` (see Workflow step 4) if work is unfinished. After saving,
offer `/compact` and the other restart options (see Workflow step 5).

### Nothing is lost — here's why

- Checkpoints are **append-only**: each save adds a new entry, nothing is ever overwritten
- The only files ever deleted are those you explicitly pass to `files_to_cleanup`
- Your full history accumulates in `~/.ai_memory/<project>_memory.json` indefinitely
- Saving a checkpoint early (at 80%) is a precaution, not a reset — you can keep working after

### Checking context usage in Claude Code

Claude Code surfaces context percentage in the UI. You can also ask Claude directly:
> *"What's your current context usage?"*

If it's above 80%, treat it as a nudge to checkpoint.

---

## Tips

- Use **descriptive project names** (`VarViz_Dev`, `BioSeq_Pipeline`) to isolate memory per project
- Call `update_checkpoint()` before every session end — treat it like a git commit message
- The `files_to_cleanup` param is ideal for matplotlib exports, test renders, or temp CSVs
- For long projects, periodically read back the full history to brief Claude on accumulated context
- You can store the script anywhere; it has no dependencies beyond Python stdlib

---

## Reference Script

See `scripts/session_continue.py` for the full implementation. Read it if you need to:
- Modify the storage schema
- Add new fields to the checkpoint payload
- Port to a different storage backend (SQLite, cloud, etc.)
