"""Dataset download and local TTL caching for Karnataka rainfall data."""

import argparse
import os
from pathlib import Path
import shutil
import sys
import time
import requests

DEFAULT_CACHE_PATH = Path("data/cached_karnataka_rainfall.csv")
DEFAULT_SAMPLE_PATH = Path("data/karnataka_rainfall_sample.csv")


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        if k.strip() and k.strip() not in os.environ:
            os.environ[k.strip()] = v.strip().strip('"').strip("'")


def fetch_and_cache(
    cache_path: Path,
    fallback_sample_path: Path,
    api_key: str = "",
    resource_id: str = "",
    ttl_hours: float = 24.0,
    force: bool = False,
    session: requests.Session | None = None,
) -> tuple[Path, str]:
    """Return `(csv_path, source)` where source is `'cache'`, `'live'`, or `'sample'`."""
    if not force and cache_path.is_file():
        age_hours = (time.time() - cache_path.stat().st_mtime) / 3600.0
        if age_hours <= ttl_hours:
            return cache_path, "cache"

    if api_key.strip() and resource_id.strip():
        url = (
            f"https://api.data.gov.in/resource/{resource_id.strip()}"
            f"?api-key={api_key.strip()}&format=csv&limit=1000"
        )
        sess = session or requests.Session()
        try:
            resp = sess.get(url, timeout=15)
            resp.raise_for_status()
            if resp.text.strip():
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(resp.text, encoding="utf-8")
                return cache_path, "live"
        except requests.RequestException:
            # Fall back to bundled sample cache cleanly
            pass

    if not fallback_sample_path.is_file():
        raise FileNotFoundError(f"Sample dataset not found: {fallback_sample_path}")

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(fallback_sample_path, cache_path)
    return cache_path, "sample"


def main(argv: list[str] | None = None) -> int:
    _load_dotenv(Path.cwd() / ".env")
    parser = argparse.ArgumentParser(prog="open-data-fetch", description="Download & cache Karnataka rainfall CSV.")
    parser.add_argument("--out", default=str(DEFAULT_CACHE_PATH), help="Cache CSV output path.")
    parser.add_argument("--sample", default=str(DEFAULT_SAMPLE_PATH), help="Fallback bundled CSV path.")
    parser.add_argument("--force", action="store_true", help="Ignore TTL and refresh cache.")
    args = parser.parse_args(argv)

    ttl = float(os.environ.get("CACHE_TTL_HOURS", "24") or 24)
    path, source = fetch_and_cache(
        cache_path=Path(args.out),
        fallback_sample_path=Path(args.sample),
        api_key=os.environ.get("DATA_GOV_API_KEY", ""),
        resource_id=os.environ.get("DATA_GOV_RESOURCE_ID", ""),
        ttl_hours=ttl,
        force=args.force,
    )
    print(f"Dataset ready ({source}) -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
