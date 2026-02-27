import os
import sys

APP_NAME = "Portable X"
APP_AUTHOR = "Jacob Nathan"

VERSION_FILE_NAME = "version.txt"
DEFAULT_APP_VERSION = "1.3.1"

# GitHub update source (optional).
# You can override this at runtime via settings.ini:
#   [Updates]
#   Repo = owner/repo
DEFAULT_GITHUB_REPO = "JNathan34/Portable-X"

DEFAULT_UPDATE_CHECK_INTERVAL_HOURS = 24

# Optional GitHub token for private repos (NOT recommended to hardcode).
# Prefer using:
# - PORTABLEX_GITHUB_TOKEN env var, or
# - PortableApps\PortableX\Data\github_token.txt
# If you still want it compiled into the exe, set this before building.
DEFAULT_GITHUB_TOKEN = ""

# Ownership verification (optional but can be enforced by main.py).
# If enabled, the app requires an ownership token that can access this repo.
# Keep this repo private if you want the token check to act as an "ownership" gate.
OWNERSHIP_GITHUB_REPO = DEFAULT_GITHUB_REPO
OWNERSHIP_CACHE_DAYS = 7
OWNERSHIP_TOKEN_FILENAME = "ownership_token.txt"
BLOCK_OWNERSHIP_TOKEN_MATCHES_UPDATE_TOKEN = True


def get_base_dir():
    # When frozen, assets live alongside the .exe.
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def read_version_file(base_dir=None):
    base_dir = base_dir or get_base_dir()
    candidates = [
        os.path.join(base_dir, VERSION_FILE_NAME),
        os.path.join(base_dir, "_internal", VERSION_FILE_NAME),
    ]
    for path in candidates:
        try:
            with open(path, "r", encoding="utf-8") as f:
                value = f.read().strip()
            if value:
                return value
        except Exception:
            continue
    return ""


def get_app_version(base_dir=None):
    return read_version_file(base_dir) or DEFAULT_APP_VERSION


def get_app_display_name(version=None):
    version = version or get_app_version()
    return f"{APP_NAME} v{version}"


def get_app_about_text(version=None):
    version = version or get_app_version()
    return f"Version: {version}\nAuthor: {APP_AUTHOR}"


# Convenience constants (computed once at import time).
APP_VERSION = get_app_version()
APP_DISPLAY_NAME = get_app_display_name(APP_VERSION)
APP_ABOUT_TEXT = get_app_about_text(APP_VERSION)
