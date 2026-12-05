"""
session_continue.py — Session Management Skill for Claude Code
--------------------------------------------------------------
Persists project state across AI sessions using local JSON checkpoints.
Store at ~/.ai_memory/<project_name>_memory.json (append-only log).

Usage:
    sc = SessionContinue(project_name="MyProject")

    # Check context health before continuing heavy work
    sc.check_context(current_usage_pct=85)

    sc.update_checkpoint(
        notes="What I did this session.",
        skills=["Skill A", "Skill B"],
        files_to_cleanup=["temp_plot.png"]
    )

    # End of session: leave a handoff.md for the next session
    sc.write_handoff(goal=..., current_state=..., files=[...], changed=[...],
                     failed={"approach": "why it failed"}, next_step=...)

Nothing is ever lost:
    - Checkpoints are append-only; no entry is ever overwritten.
    - Only files explicitly passed to `files_to_cleanup` are deleted.
    - Full history accumulates indefinitely in ~/.ai_memory/<project>_memory.json
"""

import os
import json
from datetime import datetime

# Context window threshold — suggest checkpoint above this level
CONTEXT_WARN_THRESHOLD = 80  # percent


class SessionContinue:
    def __init__(self, project_name: str = "default_project"):
        """
        Initialize session manager for a named project.

        Args:
            project_name: Identifier for this project's memory file.
                          Use consistent names across sessions (e.g., "VarViz_Dev").
        """
        self.project_name = project_name
        self.memory_path = os.path.expanduser(
            f"~/.ai_memory/{project_name}_memory.json"
        )
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        """Creates the memory directory if it doesn't exist."""
        os.makedirs(os.path.dirname(self.memory_path), exist_ok=True)

    def check_context(
        self,
        current_usage_pct: float,
        threshold: float = CONTEXT_WARN_THRESHOLD,
        auto_prompt: bool = True,
    ) -> str:
        """
        Check if context window usage is approaching the limit.
        Prints a warning and optionally suggests a pre-filled checkpoint call
        when usage is at or above the threshold (default: 80%).

        Args:
            current_usage_pct: Current context usage as a percentage (0–100).
            threshold:          Usage level that triggers the warning (default: 80).
            auto_prompt:        If True, print a ready-to-run checkpoint snippet.

        Returns:
            "ok" if below threshold, "warn" if at or above.

        Example:
            sc.check_context(current_usage_pct=85)
            # ⚠️  Context window at 85% (threshold: 80%)
            # Recommend saving a checkpoint now for smooth session continuity.
        """
        if current_usage_pct >= threshold:
            print(
                f"\n⚠️  Context window at {current_usage_pct:.0f}% "
                f"(threshold: {threshold:.0f}%)"
            )
            print(
                "Recommend saving a checkpoint now for smooth session continuity.\n"
                "Nothing will be lost — checkpoints are append-only.\n"
            )
            if auto_prompt:
                print("Run this to save your session:\n")
                print(
                    f'    sc = SessionContinue(project_name="{self.project_name}")\n'
                    f'    sc.update_checkpoint(\n'
                    f'        notes="<describe what you did this session>",\n'
                    f'        skills=["<skill or pattern learned>"],\n'
                    f'        files_to_cleanup=[]  # add temp files if any\n'
                    f'    )\n'
                )
            return "warn"

        remaining = threshold - current_usage_pct
        print(
            f"✓ Context at {current_usage_pct:.0f}% — "
            f"{remaining:.0f}% remaining before checkpoint is recommended."
        )
        return "ok"

    def update_checkpoint(
        self,
        notes: str,
        skills: list[str],
        files_to_cleanup: list[str] | None = None,
        extra: dict | None = None,
    ) -> str:
        """
        Save current session state and optionally clean up temp files.

        Args:
            notes:            Freeform summary of what was done this session.
            skills:           List of techniques/patterns/knowledge acquired.
            files_to_cleanup: Optional list of file paths to delete after saving.
            extra:            Optional dict of additional metadata to store.

        Returns:
            Confirmation string.
        """
        payload = {
            "timestamp": datetime.now().isoformat(),
            "notes": notes,
            "skills_acquired": skills,
            "project": self.project_name,
        }
        if extra:
            payload["extra"] = extra
        # Load existing history (or start fresh)
        history: list[dict] = []
        if os.path.exists(self.memory_path):
            try:
                with open(self.memory_path, "r") as f:
                    history = json.load(f)
            except (json.JSONDecodeError, IOError):
                history = []

        history.append(payload)

        with open(self.memory_path, "w") as f:
            json.dump(history, f, indent=4)

        if files_to_cleanup:
            self._purge_files(files_to_cleanup)

        return f"Memory synced ({len(history)} checkpoints). Session ready for restart."

    def write_handoff(
        self,
        goal: str,
        current_state: str,
        files: list[str],
        changed: list[str],
        failed: dict[str, str],
        next_step: str,
        do_not_repeat: list[str] | None = None,
        path: str = "handoff.md",
    ) -> str:
        """
        Write a handoff.md a fresh session can act on without re-deriving anything.
        Overwrites `path` (it describes *now*); the same fields are appended to the
        JSON checkpoint log, so earlier handoffs are never lost.

        Args:
            goal:          01 — what we are ultimately trying to achieve.
            current_state: 02 — what works / what is broken right now.
            files:         03 — paths that matter (optionally "path — why").
            changed:       04 — what was changed this session.
            failed:        05 — {approach tried: why it failed}. Each is a dead end.
            next_step:     06 — the single next action.
            do_not_repeat: 06 — things the next session must not retry.
                           Defaults to the approaches in `failed`.
            path:          Where to write the file (default: ./handoff.md).

        Returns:
            Absolute path of the written file.
        """
        if do_not_repeat is None:
            do_not_repeat = list(failed)

        def bullets(items: list[str]) -> str:
            return "\n".join(f"- {i}" for i in items) or "- (none)"

        dead_ends = "\n".join(
            f"- ✗ DEAD END: {what}\n  - WHY: {why}\n  - RULED OUT" for what, why in failed.items()
        ) or "- (none)"

        doc = f"""# HANDOFF — {self.project_name}

_Written {datetime.now().isoformat(timespec="seconds")}. Read top to bottom before touching anything._

## 01. THE GOAL

{goal}

## 02. CURRENT STATE

{current_state}

## 03. FILES INVOLVED

{bullets(files)}

## 04. WHAT CHANGED

{bullets(changed)}

## 05. WHAT FAILED + WHY

{dead_ends}

## 06. NEXT STEP

{next_step}

**DO NOT REPEAT:**

{bullets(do_not_repeat)}
"""
        with open(path, "w") as f:
            f.write(doc)

        self.update_checkpoint(
            notes=f"Handoff written: {next_step}",
            skills=[],
            extra={
                "handoff": {
                    "goal": goal,
                    "current_state": current_state,
                    "files": files,
                    "changed": changed,
                    "failed": failed,
                    "next_step": next_step,
                    "do_not_repeat": do_not_repeat,
                }
            },
        )
        return os.path.abspath(path)

    def _purge_files(self, file_list: list[str]) -> None:
        """Delete temp/session-specific files."""
        for file in file_list:
            if os.path.exists(file):
                os.remove(file)
                print(f"Removed artifact: {file}")
            else:
                print(f"Skipped (not found): {file}")

    def load_history(self, last_n: int | None = None) -> list[dict]:
        """
        Load checkpoint history for this project.

        Args:
            last_n: If set, return only the most recent N entries.

        Returns:
            List of checkpoint dicts, oldest first.
        """
        if not os.path.exists(self.memory_path):
            return []
        with open(self.memory_path, "r") as f:
            history = json.load(f)
        if last_n is not None:
            return history[-last_n:]
        return history

    def latest(self) -> dict | None:
        """Return the most recent checkpoint, or None if no history."""
        history = self.load_history()
        return history[-1] if history else None

    def summary(self, last_n: int = 5) -> str:
        """
        Return a human-readable summary of recent checkpoints.
        Useful for briefing Claude at the start of a new session.

        Args:
            last_n: Number of recent entries to include.

        Returns:
            Formatted string summary.
        """
        entries = self.load_history(last_n=last_n)
        if not entries:
            return f"No checkpoints found for project '{self.project_name}'."

        lines = [f"=== {self.project_name} — Last {len(entries)} checkpoint(s) ===\n"]
        for e in entries:
            ts = e.get("timestamp", "unknown time")
            notes = e.get("notes", "")
            skills = ", ".join(e.get("skills_acquired", []))
            lines.append(f"[{ts}]")
            lines.append(f"  Notes : {notes}")
            if skills:
                lines.append(f"  Skills: {skills}")
            lines.append("")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI / quick-test entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Throwaway project name: the self-test must never write into a real project's log
    sc = SessionContinue(project_name="_selftest")

    # Simulate checking context at 85% usage
    print("--- Context Check (85%) ---")
    sc.check_context(current_usage_pct=85)

    print("--- Context Check (60%) ---")
    sc.check_context(current_usage_pct=60)

    print("--- Saving Checkpoint ---")
    result = sc.update_checkpoint(
        notes="Optimized GWAS parser; added Flutter UI hooks.",
        skills=["Advanced R-squared filtering", "Flutter state management"],
        files_to_cleanup=["temp_plot_01.png"],
    )
    print(result)
    print()
    print(sc.summary())

    print("--- Writing Handoff ---")
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        out = sc.write_handoff(
            goal="Ship GWAS parser that handles multi-allelic sites.",
            current_state="Parser passes 41/43 tests; multi-allelic split still wrong.",
            files=["parser/vcf.py — split logic", "tests/test_vcf.py"],
            changed=["Rewrote split_alleles() to iterate ALT fields"],
            failed={"Regex-based ALT split": "breaks on symbolic alleles like <DEL>"},
            next_step="Fix genotype index remap in split_alleles().",
            path=os.path.join(tmp, "handoff.md"),
        )
        text = open(out).read()
        for heading in (
            "## 01. THE GOAL",
            "## 02. CURRENT STATE",
            "## 03. FILES INVOLVED",
            "## 04. WHAT CHANGED",
            "## 05. WHAT FAILED + WHY",
            "## 06. NEXT STEP",
            "✗ DEAD END: Regex-based ALT split",
            "**DO NOT REPEAT:**\n\n- Regex-based ALT split",
        ):
            assert heading in text, heading
        assert sc.latest()["extra"]["handoff"]["next_step"].startswith("Fix genotype")
        print(text)
