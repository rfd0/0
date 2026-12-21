import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# --- Configuration ---
OWNER = "rfd0"
REPO = "0"
BRANCH = "0"
REMOTE_FILE_PATH = "0.m3u"
FOLDER_PATH = Path(r"D:\APKs\Laptop APKs\M3U")
SOURCE_FILE_PATH = FOLDER_PATH / "master_12182026.m3u"
COMMIT_MESSAGE = "Publish final 0.m3u playlist (8,592 streams)"


def get_credentials():
  username = (
      os.environ.get("GITHUB_USER")
      or os.environ.get("GH_USER")
      or ""
  ).strip()
  token = (
      os.environ.get("GITHUB_M3U_TOKEN")
      or os.environ.get("GITHUB_TOKEN")
      or os.environ.get("GH_TOKEN")
      or os.environ.get("GITHUB_PAT")
      or ""
  ).strip()

  if not token or token == "your_token_here":
    print(
        "Error: Valid GitHub token not found in environment variables"
        " (GITHUB_M3U_TOKEN, GITHUB_TOKEN, GH_TOKEN, or GITHUB_PAT)."
    )
    sys.exit(1)

  return username, token


def github_request(method, url, token, username="", data=None, allow_404=False):
  headers = {
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "m3u-updater-script",
  }

  if token.startswith("github_pat_") or not username:
    headers["Authorization"] = f"Bearer {token}"
  else:
    raw_auth = f"{username}:{token}".encode("utf-8")
    headers["Authorization"] = (
        f"Basic {base64.b64encode(raw_auth).decode('ascii')}"
    )

  body = json.dumps(data).encode("utf-8") if data is not None else None
  req = urllib.request.Request(url, data=body, headers=headers, method=method)

  try:
    with urllib.request.urlopen(req) as resp:
      return json.loads(resp.read().decode("utf-8"))
  except urllib.error.HTTPError as e:
    if allow_404 and e.code == 404:
      return None
    err_body = e.read().decode("utf-8", errors="replace")
    print(f"GitHub API Error ({e.code}) on {method} {url}: {err_body}")
    sys.exit(1)


def download_raw_bytes(raw_url: str, token: str = "") -> bytes:
  # Append a timestamp query param to bypass stale CDN caches right after upload
  cache_busted_url = f"{raw_url}?t={int(time.time())}"
  headers = {
      "User-Agent": "m3u-updater-script",
      "Cache-Control": "no-cache",
  }
  if token:
    headers["Authorization"] = f"Bearer {token}"

  req = urllib.request.Request(cache_busted_url, headers=headers, method="GET")
  with urllib.request.urlopen(req) as resp:
    return resp.read()


def main():
  if not SOURCE_FILE_PATH.is_file():
    print(f"Error: Source file not found at: {SOURCE_FILE_PATH}")
    sys.exit(1)

  username, token = get_credentials()
  local_bytes = SOURCE_FILE_PATH.read_bytes()

  api_url = (
      f"https://api.github.com/repos/{OWNER}/{REPO}/contents/{REMOTE_FILE_PATH}"
  )
  raw_url = (
      f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{BRANCH}/{REMOTE_FILE_PATH}"
  )

  existing = github_request(
      "GET", f"{api_url}?ref={BRANCH}", token, username, allow_404=True
  )
  sha = existing.get("sha") if existing else None

  encoded_content = base64.b64encode(local_bytes).decode("ascii")

  payload = {
      "message": COMMIT_MESSAGE,
      "content": encoded_content,
      "branch": BRANCH,
  }
  if sha:
    payload["sha"] = sha

  result = github_request("PUT", api_url, token, username, data=payload)
  commit_url = result.get("commit", {}).get("html_url", "")
  print(
      f"Uploaded '{SOURCE_FILE_PATH}' to '{OWNER}/{REPO}'"
      f" ({BRANCH}:{REMOTE_FILE_PATH})!"
  )
  if commit_url:
    print(f"Commit: {commit_url}")
  print(f"Raw URL: {raw_url}")

  # Download back from GitHub and verify byte-for-byte match
  try:
    remote_bytes = download_raw_bytes(raw_url, token=token)
  except urllib.error.HTTPError as e:
    err_body = e.read().decode("utf-8", errors="replace")
    print(f"Verification download failed ({e.code}): {err_body}")
    sys.exit(1)

  if local_bytes == remote_bytes:
    print(
        f"Verified: Remote '{REMOTE_FILE_PATH}' matches"
        f" '{SOURCE_FILE_PATH}' byte-for-byte ({len(local_bytes)} bytes)."
    )
  else:
    print("WARNING: Mismatch between local file and downloaded GitHub file!")
    print(f"  Local size : {len(local_bytes)} bytes")
    print(f"  Remote size: {len(remote_bytes)} bytes")
    sys.exit(1)


if __name__ == "__main__":
  main()