"""Validation and derivation logic for user inputs and identities."""

import re

ARGOLIS_ALLOWED_DOMAINS = (
    "@gcp.altostrat.com",
    "@googlecloud.corp-partner.google.com",
)

_WORKSTATION_ID_REGEX = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")


def validate_argolis_email(email: str) -> tuple[bool, str]:
    """Validate that the given email is an Argolis identity.

    Allowed domains:
      - @gcp.altostrat.com
      - @googlecloud.corp-partner.google.com

    Returns:
        tuple[bool, str]: (is_valid, error_message)
    """
    clean_email = email.strip()
    if not clean_email:
        return False, "Email address cannot be empty."

    if "@" not in clean_email or clean_email.startswith("@"):
        return False, "Invalid email address format."

    if not any(clean_email.endswith(domain) for domain in ARGOLIS_ALLOWED_DOMAINS):
        return (
            False,
            f"'{clean_email}' is not a valid Argolis identity. "
            "Allowed domains: @gcp.altostrat.com, @googlecloud.corp-partner.google.com",
        )

    return True, ""


def validate_workstation_id(name: str) -> tuple[bool, str]:
    """Validate workstation resource name identifier.

    Rules:
      - Lowercase alphanumeric characters and hyphens only
      - Cannot start or end with a hyphen
      - Maximum length of 20 characters
      - Non-empty

    Returns:
        tuple[bool, str]: (is_valid, error_message)
    """
    clean_name = name.strip()
    if not clean_name:
        return False, "Workstation ID cannot be empty."

    if len(clean_name) > 20:
        return False, f"Workstation ID is too long ({len(clean_name)} chars). Maximum length is 20 characters."

    if not _WORKSTATION_ID_REGEX.match(clean_name):
        return (
            False,
            "Workstation ID must be lowercase alphanumeric with hyphens, "
            "and cannot start or end with a hyphen.",
        )

    return True, ""


def derive_workstation_id(display_name: str) -> str:
    """Derive a valid workstation ID from a human-readable display name.

    Converts to lowercase, replaces spaces and underscores with hyphens,
    strips invalid characters, collapses consecutive hyphens, and truncates to 20 chars.

    Returns:
        str: Derived workstation ID (guaranteed valid format, or empty if no valid characters).
    """
    if not display_name:
        return ""

    # Convert to lowercase
    s = display_name.lower()
    # Replace spaces and underscores with hyphens
    s = re.sub(r"[\s_]+", "-", s)
    # Strip any characters other than a-z, 0-9, and hyphen
    s = re.sub(r"[^a-z0-9-]", "", s)
    # Collapse multiple hyphens
    s = re.sub(r"-+", "-", s)
    # Strip leading and trailing hyphens
    s = s.strip("-")
    # Truncate to 20 characters
    s = s[:20]
    # Re-strip trailing hyphens after truncation
    s = s.rstrip("-")

    return s
