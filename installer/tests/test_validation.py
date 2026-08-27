"""Unit tests for input and identity validation helpers."""

import pytest
from installer.core.validation import (
    derive_workstation_id,
    validate_argolis_email,
    validate_workstation_id,
)


class TestValidateArgolisEmail:
    """Tests for validate_argolis_email function."""

    @pytest.mark.parametrize(
        "email",
        [
            "user@gcp.altostrat.com",
            "first.last@gcp.altostrat.com",
            "engineer@googlecloud.corp-partner.google.com",
            "developer.test@googlecloud.corp-partner.google.com",
        ],
    )
    def test_valid_argolis_emails(self, email: str) -> None:
        is_valid, msg = validate_argolis_email(email)
        assert is_valid is True
        assert msg == ""

    @pytest.mark.parametrize(
        "email",
        [
            "user@gmail.com",
            "user@google.com",
            "user@altostrat.com",
            "user@corp.google.com",
            "@gcp.altostrat.com",
            "",
            "   ",
            "not-an-email",
        ],
    )
    def test_invalid_argolis_emails(self, email: str) -> None:
        is_valid, msg = validate_argolis_email(email)
        assert is_valid is False
        assert len(msg) > 0


class TestValidateWorkstationId:
    """Tests for validate_workstation_id function."""

    @pytest.mark.parametrize(
        "ws_id",
        [
            "my-ws",
            "ws1",
            "a",
            "workstation-dev-1",
            "a1234567890123456789",  # exactly 20 chars
        ],
    )
    def test_valid_workstation_ids(self, ws_id: str) -> None:
        is_valid, msg = validate_workstation_id(ws_id)
        assert is_valid is True
        assert msg == ""

    @pytest.mark.parametrize(
        "ws_id",
        [
            "MyWorkstation",  # uppercase
            "-leading-hyphen",
            "trailing-hyphen-",
            "has spaces",
            "has_underscores",
            "a123456789012345678901",  # 21 chars (>20)
            "",
            "   ",
            "ws@special!",
        ],
    )
    def test_invalid_workstation_ids(self, ws_id: str) -> None:
        is_valid, msg = validate_workstation_id(ws_id)
        assert is_valid is False
        assert len(msg) > 0


class TestDeriveWorkstationId:
    """Tests for derive_workstation_id function."""

    def test_basic_conversion(self) -> None:
        assert derive_workstation_id("My Workstation") == "my-workstation"

    def test_underscores_and_spaces(self) -> None:
        assert derive_workstation_id("Dev_Workstation 01") == "dev-workstation-01"

    def test_special_characters_stripped(self) -> None:
        assert derive_workstation_id("User's Super (Custom) WS!") == "users-super-custom-w"

    def test_consecutive_hyphens_collapsed(self) -> None:
        assert derive_workstation_id("my---ws") == "my-ws"

    def test_leading_trailing_hyphens_stripped(self) -> None:
        assert derive_workstation_id("-dev-station-") == "dev-station"

    def test_truncation_to_20_chars(self) -> None:
        derived = derive_workstation_id("This Is A Very Long Workstation Display Name")
        assert len(derived) <= 20
        assert not derived.endswith("-")
        assert not derived.startswith("-")

    def test_empty_string(self) -> None:
        assert derive_workstation_id("") == ""
