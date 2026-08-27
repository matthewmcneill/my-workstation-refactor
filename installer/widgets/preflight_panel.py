"""Preflight validation checklist panel widget with reactive status indicators."""

from dataclasses import dataclass
from typing import Literal
from textual.app import ComposeResult
from textual.containers import Vertical, VerticalScroll
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label, Static

StatusType = Literal["pending", "running", "pass", "warn", "fail"]

STATUS_ICONS: dict[StatusType, str] = {
    "pending": "⏳",
    "running": "🔄",
    "pass": "✅",
    "warn": "⚠️",
    "fail": "❌",
}

STATUS_CLASSES: dict[StatusType, str] = {
    "pending": "preflight-pending",
    "running": "preflight-running",
    "pass": "preflight-pass",
    "warn": "preflight-warn",
    "fail": "preflight-fail",
}


@dataclass
class PreflightCheckItem:
    """Represents a single check item."""

    key: str
    label: str
    status: StatusType = "pending"
    detail: str = ""


class PreflightCheckRow(Widget):
    """Widget representing a single check item row."""

    DEFAULT_CSS = """
    PreflightCheckRow {
        height: auto;
        layout: horizontal;
        padding: 0 1;
        margin-bottom: 1;
    }
    .check-icon {
        width: 4;
        text-style: bold;
    }
    .check-label {
        width: 1fr;
    }
    .check-detail {
        width: auto;
        color: $text-muted;
    }
    """

    status: reactive[StatusType] = reactive("pending")
    detail: reactive[str] = reactive("")

    def __init__(self, key: str, label: str, status: StatusType = "pending", detail: str = "") -> None:
        super().__init__(id=f"check-row-{key}")
        self.check_key = key
        self.label_text = label
        self.status = status
        self.detail = detail

    def compose(self) -> ComposeResult:
        yield Label(STATUS_ICONS.get(self.status, "⏳"), classes=f"check-icon {STATUS_CLASSES.get(self.status, '')}", id=f"icon-{self.check_key}")
        yield Label(self.label_text, classes="check-label", id=f"label-{self.check_key}")
        yield Label(self.detail, classes="check-detail", id=f"detail-{self.check_key}")

    def watch_status(self, new_status: StatusType) -> None:
        try:
            icon_lbl = self.query_one(f"#icon-{self.check_key}", Label)
            icon_lbl.update(STATUS_ICONS.get(new_status, "⏳"))
            for cls in STATUS_CLASSES.values():
                icon_lbl.remove_class(cls)
            icon_lbl.add_class(STATUS_CLASSES.get(new_status, "preflight-pending"))
        except Exception:
            pass

    def watch_detail(self, new_detail: str) -> None:
        try:
            detail_lbl = self.query_one(f"#detail-{self.check_key}", Label)
            detail_lbl.update(new_detail)
        except Exception:
            pass


class PreflightPanel(Widget):
    """Reusable preflight checklist panel."""

    DEFAULT_CSS = """
    PreflightPanel {
        height: auto;
        border: round $primary;
        padding: 1;
        background: $surface;
    }
    .preflight-title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }
    """

    def __init__(self, title: str = "Preflight Prerequisites", id: str | None = None) -> None:
        super().__init__(id=id)
        self.panel_title = title
        self._items: dict[str, PreflightCheckItem] = {}

    def compose(self) -> ComposeResult:
        yield Label(self.panel_title, classes="preflight-title")
        with VerticalScroll(id="preflight-list"):
            for item in self._items.values():
                yield PreflightCheckRow(
                    key=item.key,
                    label=item.label,
                    status=item.status,
                    detail=item.detail,
                )

    def set_checks(self, checks: list[dict[str, str]]) -> None:
        """Initialize or reset the checks in the panel."""
        self._items.clear()
        for c in checks:
            key = c["key"]
            label = c["label"]
            status = c.get("status", "pending")  # type: ignore
            detail = c.get("detail", "")
            self._items[key] = PreflightCheckItem(key=key, label=label, status=status, detail=detail)  # type: ignore

        try:
            list_container = self.query_one("#preflight-list", VerticalScroll)
            list_container.remove_children()
            for item in self._items.values():
                list_container.mount(
                    PreflightCheckRow(
                        key=item.key,
                        label=item.label,
                        status=item.status,
                        detail=item.detail,
                    )
                )
        except Exception:
            pass

    def update_check(self, key: str, status: StatusType, detail: str = "") -> None:
        """Update the status and detail for a specific check item."""
        if key in self._items:
            self._items[key].status = status
            self._items[key].detail = detail

        try:
            row = self.query_one(f"#check-row-{key}", PreflightCheckRow)
            row.status = status
            row.detail = detail
        except Exception:
            pass

    def all_passed(self) -> bool:
        """Check if all registered checks passed (or warned)."""
        if not self._items:
            return False
        return all(item.status in ("pass", "warn") for item in self._items.values())

    def has_failures(self) -> bool:
        """Check if any checks have failed."""
        return any(item.status == "fail" for item in self._items.values())
