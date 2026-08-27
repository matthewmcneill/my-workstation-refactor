"""Real-time streaming Terraform execution log widget with syntax and status colouring."""

import re
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import Label, RichLog


class TerraformLog(Widget):
    """RichLog wrapper with syntax colouring for Terraform streaming execution."""

    DEFAULT_CSS = """
    TerraformLog {
        height: 1fr;
        min-height: 10;
        border: solid $accent;
        background: $surface;
    }
    #tf-log-summary {
        dock: bottom;
        height: 1;
        background: $panel;
        color: $text-muted;
        padding: 0 1;
    }
    """

    def __init__(self, id: str | None = None, auto_scroll: bool = True) -> None:
        super().__init__(id=id)
        self.auto_scroll = auto_scroll
        self.add_count = 0
        self.change_count = 0
        self.destroy_count = 0

    def compose(self) -> ComposeResult:
        yield RichLog(
            id="tf-rich-log",
            highlight=False,
            markup=True,
            auto_scroll=self.auto_scroll,
        )
        yield Label("Plan: 0 to add, 0 to change, 0 to destroy", id="tf-log-summary")

    def write_line(self, line: str) -> None:
        """Process and write a line of output to the log with contextual markup."""
        clean_line = line.rstrip("\r\n")
        if not clean_line:
            return

        # Check for Plan summary
        plan_match = re.search(
            r"Plan:\s*(\d+)\s*to add,\s*(\d+)\s*to change,\s*(\d+)\s*to destroy",
            clean_line,
        )
        if plan_match:
            self.add_count = int(plan_match.group(1))
            self.change_count = int(plan_match.group(2))
            self.destroy_count = int(plan_match.group(3))
            self._update_summary(
                f"[bold cyan]Plan:[/] [green]{self.add_count} to add[/], "
                f"[yellow]{self.change_count} to change[/], "
                f"[red]{self.destroy_count} to destroy[/]"
            )

        # Check for Apply complete
        apply_match = re.search(
            r"Apply complete!\s*Resources:\s*(\d+)\s*added,\s*(\d+)\s*changed,\s*(\d+)\s*destroyed",
            clean_line,
        )
        if apply_match:
            self._update_summary(
                f"[bold green]Apply complete![/] Resources: "
                f"[green]{apply_match.group(1)} added[/], "
                f"[yellow]{apply_match.group(2)} changed[/], "
                f"[red]{apply_match.group(3)} destroyed[/]"
            )

        # Format line with color coding
        formatted = self._format_line(clean_line)

        try:
            log_widget = self.query_one("#tf-rich-log", RichLog)
            log_widget.write(formatted)
        except Exception:
            pass

    def _format_line(self, line: str) -> str:
        """Apply color markup to standard Terraform output patterns."""
        # Escape brackets that might be interpreted as markup
        safe_line = line.replace("[", "\\[").replace("]", "\\]")

        stripped = line.strip()
        if stripped.startswith("+") or "will be created" in line:
            return f"[green]{safe_line}[/green]"
        if stripped.startswith("-") or "will be destroyed" in line:
            return f"[red]{safe_line}[/red]"
        if stripped.startswith("~") or "will be updated in-place" in line:
            return f"[yellow]{safe_line}[/yellow]"
        if stripped.startswith("Error:") or "Error:" in line or "FAILED" in line:
            return f"[bold red]{safe_line}[/bold red]"
        if stripped.startswith("Apply complete!"):
            return f"[bold green]{safe_line}[/bold green]"
        if stripped.startswith("Plan:"):
            return f"[bold cyan]{safe_line}[/bold cyan]"
        if stripped.startswith("Acquiring state lock") or stripped.startswith("Releasing state lock"):
            return f"[dim]{safe_line}[/dim]"

        return safe_line

    def _update_summary(self, markup_text: str) -> None:
        try:
            summary = self.query_one("#tf-log-summary", Label)
            summary.update(markup_text)
        except Exception:
            pass

    def clear_log(self) -> None:
        """Clear log entries and reset counters."""
        self.add_count = 0
        self.change_count = 0
        self.destroy_count = 0
        try:
            log_widget = self.query_one("#tf-rich-log", RichLog)
            log_widget.clear()
            summary = self.query_one("#tf-log-summary", Label)
            summary.update("Plan: 0 to add, 0 to change, 0 to destroy")
        except Exception:
            pass
