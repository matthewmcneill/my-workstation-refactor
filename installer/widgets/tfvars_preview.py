"""Syntax-highlighted preview widget for terraform.tfvars configurations."""

from pathlib import Path
from rich.syntax import Syntax
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label, Static


class TfvarsPreview(Widget):
    """Read-only, syntax-highlighted preview of terraform.tfvars content."""

    DEFAULT_CSS = """
    TfvarsPreview {
        height: auto;
        max-height: 18;
        border: solid $secondary;
        background: $surface;
        padding: 0 1;
    }
    .tfvars-header {
        text-style: bold;
        color: $accent;
        padding: 0 0 1 0;
        border-bottom: solid $secondary;
        margin-bottom: 1;
    }
    #tfvars-content {
        height: auto;
    }
    """

    file_path: reactive[str] = reactive("terraform.tfvars")
    content: reactive[str] = reactive("")

    def __init__(
        self,
        content: str = "",
        file_path: str = "terraform.tfvars",
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self.content = content
        self.file_path = file_path

    def compose(self) -> ComposeResult:
        yield Label(f"📄 {self.file_path}", classes="tfvars-header", id="tfvars-header-label")
        with VerticalScroll():
            yield Static(self._render_highlighted(), id="tfvars-content")

    def _render_highlighted(self) -> Syntax | str:
        if not self.content.strip():
            return "[dim]No configuration loaded.[/dim]"
        return Syntax(
            self.content,
            lexer="terraform" if "terraform" in Syntax.get_theme_names() or True else "hcl",
            theme="github-dark",
            line_numbers=True,
            word_wrap=True,
        )

    def watch_content(self, new_content: str) -> None:
        try:
            content_static = self.query_one("#tfvars-content", Static)
            content_static.update(self._render_highlighted())
        except Exception:
            pass

    def watch_file_path(self, new_path: str) -> None:
        try:
            header = self.query_one("#tfvars-header-label", Label)
            header.update(f"📄 {new_path}")
        except Exception:
            pass

    def update_content(self, content: str, file_path: str | None = None) -> None:
        """Update displayed tfvars content and optional header path."""
        if file_path is not None:
            self.file_path = file_path
        self.content = content

    def load_from_file(self, path: Path | str) -> bool:
        """Load and display content from a file path."""
        p = Path(path)
        if not p.is_file():
            self.update_content("", str(p))
            return False
        try:
            content = p.read_text(encoding="utf-8")
            self.update_content(content, str(p))
            return True
        except Exception:
            self.update_content("", str(p))
            return False
