"""Workstation base image selector widget with custom and standard image categories."""

from typing import Any

from textual.app import ComposeResult
from textual.message import Message
from textual.widget import Widget
from textual.widgets import Label, OptionList
from textual.widgets.option_list import Option

from installer.core.docker_labels import GOOGLE_STANDARD_IMAGES


class ImageSelector(Widget):
    """OptionList-based image selector categorizing custom and Google predefined images."""

    DEFAULT_CSS = """
    ImageSelector {
        height: auto;
        max-height: 16;
        border: solid $primary;
        padding: 0 1;
        background: $surface;
    }
    .image-selector-title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }
    #image-option-list {
        height: auto;
        max-height: 12;
    }
    """

    class Selected(Message):
        """Emitted when an image is selected."""

        def __init__(self, image_uri: str, image_name: str, is_custom: bool) -> None:
            self.image_uri = image_uri
            self.image_name = image_name
            self.is_custom = is_custom
            super().__init__()

    def __init__(
        self,
        custom_images: list[dict[str, str]] | None = None,
        standard_images: list[dict[str, str]] | None = None,
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self.custom_images = custom_images or []
        self.standard_images = standard_images or GOOGLE_STANDARD_IMAGES
        self._index_to_image: dict[int, dict[str, Any]] = {}

    def compose(self) -> ComposeResult:
        yield Label("Select Base Workstation Image:", classes="image-selector-title")
        yield OptionList(id="image-option-list")

    def on_mount(self) -> None:
        self._populate_options()

    def set_images(
        self,
        custom_images: list[dict[str, str]],
        standard_images: list[dict[str, str]] | None = None,
    ) -> None:
        """Update available images in selector."""
        self.custom_images = custom_images
        if standard_images is not None:
            self.standard_images = standard_images
        self._populate_options()

    def _populate_options(self) -> None:
        try:
            opt_list = self.query_one("#image-option-list", OptionList)
        except Exception:
            return

        opt_list.clear_options()
        self._index_to_image.clear()
        current_idx = 0

        # Custom images section
        if self.custom_images:
            opt_list.add_option(Option("─── Custom Project Images ───", disabled=True))
            for img in self.custom_images:
                prompt = f"✨ {img['name']} ({img.get('description', '')})"
                opt_list.add_option(Option(prompt, id=f"custom_{current_idx}"))
                self._index_to_image[opt_list.option_count - 1] = {
                    "uri": img["uri"],
                    "name": img["name"],
                    "is_custom": True,
                }
                current_idx += 1

        # Standard Google images section
        opt_list.add_option(Option("─── Google Standard Images ───", disabled=True))
        for img in self.standard_images:
            prompt = f"📦 {img['name']} — {img.get('description', '')}"
            opt_list.add_option(Option(prompt, id=f"standard_{current_idx}"))
            self._index_to_image[opt_list.option_count - 1] = {
                "uri": img["uri"],
                "name": img["name"],
                "is_custom": False,
            }
            current_idx += 1

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        """Handle selection and post message."""
        info = self._index_to_image.get(event.option_index)
        if info:
            self.post_message(
                self.Selected(
                    image_uri=info["uri"],
                    image_name=info["name"],
                    is_custom=info["is_custom"],
                )
            )

    def on_option_list_option_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        """Handle highlight and post message for instant reactive updates."""
        info = self._index_to_image.get(event.option_index)
        if info:
            self.post_message(
                self.Selected(
                    image_uri=info["uri"],
                    image_name=info["name"],
                    is_custom=info["is_custom"],
                )
            )
