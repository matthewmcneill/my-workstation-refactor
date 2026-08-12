#!/usr/bin/env python3
"""Resolve the latest Antigravity desktop tarball URL from antigravity.google/download.

Scrapes the official download page and extracts the GCS tarball URL for the
specified platform. No JS execution needed — URLs are in the static HTML.

Usage:
    python3 resolve-antigravity-url.py [--platform linux-x64|linux-arm]

Output (stdout, space-separated):
    <version> <url>
    e.g.: 2.7.1 https://storage.googleapis.com/.../linux-x64/Antigravity.tar.gz

Resolution logic ported from opensnap/antigravity-linux. Simplified to
extract URLs directly from the download page HTML.
"""
import re
import subprocess
import sys
from urllib.parse import unquote

DOWNLOAD_PAGE = "https://antigravity.google/download"


def fetch(url: str) -> str:
    """Fetch URL content using curl (more reliable than urllib for this site)."""
    result = subprocess.run(
        ["curl", "-fsSL", "--compressed", "--retry", "3", url],
        capture_output=True, text=True, timeout=60
    )
    if result.returncode != 0:
        raise SystemExit(f"Failed to fetch {url}: {result.stderr}")
    return result.stdout


def version_from_url(url: str) -> str:
    decoded = unquote(url)
    for pattern in (
        r"/antigravity-hub/([^/]+)/",
        r"/stable/([^/]+)/",
        r"/(\d+\.\d+\.\d+(?:-[^/]+)?)/",
    ):
        m = re.search(pattern, decoded)
        if m:
            return m.group(1).split("-", 1)[0]
    return "unknown"


def main():
    platform = "linux-x64"
    for i, arg in enumerate(sys.argv[1:], 1):
        if arg == "--platform" and i < len(sys.argv) - 1:
            platform = sys.argv[i + 1]

    html = fetch(DOWNLOAD_PAGE)

    # The download page embeds GCS URLs. They may appear with or without the
    # https:// scheme prefix depending on how Astro renders attributes.
    pattern = (
        r"(?:https?://)?storage\.googleapis\.com"
        r"[^\"\'\s<>)]*/" + re.escape(platform) + r"/Antigravity\.tar\.gz"
    )
    matches = re.findall(pattern, html)

    if not matches:
        raise SystemExit(
            f"Could not find Antigravity tarball for {platform} on {DOWNLOAD_PAGE}"
        )

    url = matches[-1]
    # Ensure the URL has the https:// scheme
    if not url.startswith("http"):
        url = "https://" + url

    version = version_from_url(url)
    print(f"{version} {url}")


if __name__ == "__main__":
    main()
