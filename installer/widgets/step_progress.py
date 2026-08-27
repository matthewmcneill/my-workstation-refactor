"""Step progress indicator widget for multi-step wizard workflows."""

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Center, Horizontal
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Static


class StepProgress(Widget):
    """Horizontal wizard step progress indicator."""

    DEFAULT_CSS = """
    StepProgress {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $secondary;
    }
    #step-progress-text {
        width: 100%;
        text-align: center;
        padding-top: 1;
    }
    """

    current_step: reactive[int] = reactive(0)

    def __init__(
        self,
        steps: list[str] | None = None,
        current_step: int = 0,
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self.steps = steps or []
        self.current_step = current_step

    def compose(self) -> ComposeResult:
        yield Static(self._render_progress(), id="step-progress-text")

    def _render_progress(self) -> Text:
        """Render Rich Text string for the step progression."""
        result = Text()
        if not self.steps:
            return result

        for i, step_name in enumerate(self.steps):
            if i > 0:
                result.append("  →  ", style="dim")

            if i < self.current_step:
                # Completed
                result.append("● ", style="bold green")
                result.append(step_name, style="green")
            elif i == self.current_step:
                # Active
                result.append("◉ ", style="bold cyan")
                result.append(step_name, style="bold underline cyan")
            else:
                # Pending
                result.append("○ ", style="dim")
                result.append(step_name, style="dim")

        return result

    def watch_current_step(self, new_step: int) -> None:
        try:
            static_lbl = self.query_one("#step-progress-text", Static)
            static_lbl.update(self._render_progress())
        except Exception:
            pass

    def set_step(self, step_index: int) -> None:
        """Set active step index (0-indexed)."""
        self.current_step = max(0, min(step_index, len(self.steps) - 1))

    def next_step(self) -> None:
        """Advance to the next step."""
        if self.current_step < len(self.steps) - 1:
            self.current_step += 1

    def prev_step(self) -> None:
        """Go back to previous step."""
        if self.current_step > 0:
            self.current_step -= 1
