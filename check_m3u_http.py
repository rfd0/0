$pyCode = @'
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from dataclasses import dataclass
from pathlib import Path
import time
import urllib.error
import urllib.request


M3U_PATH = Path(r"D:\APKs\Laptop APKs\M3U\master_20261210_archive_dyn_clean_dedup.m3u")
OUT_DIR = Path(r"D:\APKs\Laptop APKs\M3U\ia_audit\http_check")
ALIVE_M3U_PATH = Path(r"D:\APKs\Laptop APKs\M3U\master_20261210_archive_alive_check.m3u")
REPORT_CSV_PATH = OUT_DIR / "url_http_status.csv"

TIMEOUT_SEC = 5.0
MAX_WORKERS = 32
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) M3UHealthCheck/1.0"


@dataclass
class ProbeResult:
    url: str
    alive: bool
    status_code: str
    elapsed_ms: int
    content_type: str
    final_url: str
    error: str


def _single_request(url: str, method: str, use_range: bool, timeout_sec: float) -> tuple[bool, str, str, str, str]:
    headers = {"User-Agent": USER_AGENT}
    if use_range:
        headers["Range"] = "bytes=0-0"

    req = urllib.request.Request(url, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            code = getattr(resp, "status", None) or resp.getcode() or 200
            ctype = resp.headers.get("Content-Type", "")
            final_url = resp.geturl() or url
            alive = 200 <= int(code) < 400
            return alive, str(code), ctype, final_url, ""
    except urllib.error.HTTPError as exc:
        ctype = exc.headers.get("Content-Type", "") if exc.headers else ""
        final_url = exc.geturl() or url
        return False, str(exc.code), ctype, final_url, str(exc)
    except Exception as exc:
        return False, "ERR", "", url, str(exc)


def probe_url(url: str, timeout_sec: float = TIMEOUT_SEC) -> ProbeResult:
    start = time.perf_counter()

    alive, code, ctype, final_url, err = _single_request(url, "HEAD", use_range=False, timeout_sec=timeout_sec)

    if not alive and code in {"405", "501", "403", "ERR"}:
        r_alive, r_code, r_ctype, r_final, r_err = _single_request(
            url, "GET", use_range=True, timeout_sec=timeout_sec
        )
        if r_alive or r_code != "ERR":
            alive, code, ctype, final_url, err = r_alive, r_code, r_ctype, r_final, r_err

    elapsed_ms = int((time.perf_counter() - start) * 1000)
    return ProbeResult(
        url=url,
        alive=alive,
        status_code=code,
        elapsed_ms=elapsed_ms,
        content_type=ctype,
        final_url=final_url,
        error=err,
    )


def extract_unique_urls(m3u_path: Path) -> list[str]:
    seen: set[str] = set()
    urls: list[str] = []
    with m3u_path.open("r", encoding="utf-8", errors="replace") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            key = line.lower()
            if key not in seen:
                seen.add(key)
                urls.append(line)
    return urls


def write_alive_m3u(m3u_path: Path, alive_m3u_path: Path, alive_urls_lower: set[str]) -> tuple[int, int]:
    out_lines: list[str] = []
    pending: list[str] = []
    kept = 0
    dead = 0

    with m3u_path.open("r", encoding="utf-8", errors="replace") as fh:
        for raw_line in fh:
            line = raw_line.rstrip("\r\n")
            trimmed = line.strip()
            if not trimmed:
                continue

            if trimmed.startswith("#"):
                if trimmed == "#EXTM3U" and not out_lines and not pending:
                    out_lines.append(line)
                else:
                    pending.append(line)
            else:
                if trimmed.lower() in alive_urls_lower:
                    out_lines.extend(pending)
                    pending.clear()
                    out_lines.append(line)
                    kept += 1
                else:
                    dead += 1
                    pending.clear()

    out_lines.extend(pending)
    alive_m3u_path.parent.mkdir(parents=True, exist_ok=True)
    with alive_m3u_path.open("w", encoding="utf-8", newline="\n") as out_fh:
        for item in out_lines:
            out_fh.write(item + "\n")

    return kept, dead


def main() -> None:
    if not M3U_PATH.exists():
        raise FileNotFoundError(f"Input M3U not found: {M3U_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls = extract_unique_urls(M3U_PATH)
    total = len(urls)
    print(f"Probing {total} unique URLs with {MAX_WORKERS} workers (timeout={TIMEOUT_SEC}s)...")

    results_by_url: dict[str, ProbeResult] = {}
    completed = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_map = {executor.submit(probe_url, u, TIMEOUT_SEC): u for u in urls}
        for future in as_completed(future_map):
            res = future.result()
            results_by_url[res.url] = res
            completed += 1
            if completed % 500 == 0 or completed == total:
                print(f"Progress: {completed}/{total}")

    ordered_results = [results_by_url[u] for u in urls]

    with REPORT_CSV_PATH.open("w", encoding="utf-8", newline="") as csv_fh:
        writer = csv.writer(csv_fh)
        writer.writerow(["Url", "Alive", "StatusCode", "ElapsedMs", "ContentType", "FinalUrl", "Error"])
        for r in ordered_results:
            writer.writerow([r.url, r.alive, r.status_code, r.elapsed_ms, r.content_type, r.final_url, r.error])

    alive_lower = {r.url.lower() for r in ordered_results if r.alive}
    kept_count, dead_count = write_alive_m3u(M3U_PATH, ALIVE_M3U_PATH, alive_lower)

    status_counts = Counter(r.status_code for r in ordered_results)
    print("\n=== Status Code Breakdown ===")
    for code, count in status_counts.most_common():
        print(f"  {code:<6} {count}")

    print("\n=== Summary ===")
    print(f"  CheckedUniqueUrls : {len(ordered_results)}")
    print(f"  AliveStreams      : {kept_count}")
    print(f"  DeadOrFailed      : {dead_count}")
    print(f"  ReportCsv         : {REPORT_CSV_PATH}")
    print(f"  AliveM3uFile      : {ALIVE_M3U_PATH}")


if __name__ == "__main__":
    main()
'@

$outFile = "D:\APKs\Laptop APKs\M3U\check_m3u_http.py"
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($outFile, $pyCode, $utf8NoBom)
Get-Item -LiteralPath $outFile | Select-Object FullName, Length | Format-List