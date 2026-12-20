import os
import sys
from pathlib import Path

CACHE_ENV = "QUANTKLD_CACHE"


def platform_cache_base(platform: str) -> Path:
    if platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        return (Path(local) if local else Path.home() / "AppData" / "Local") / "quantkld" / "Cache"
    if platform == "darwin":
        return Path.home() / "Library" / "Caches" / "quantkld"
    xdg = os.environ.get("XDG_CACHE_HOME")
    return (Path(xdg) if xdg else Path.home() / ".cache") / "quantkld"


def cache_root(platform: str = sys.platform) -> Path:
    configured = os.environ.get(CACHE_ENV)
    if configured:
        return Path(configured)
    return platform_cache_base(platform)
