#!/usr/bin/env python3
"""
github_release.py -- Tao GitHub Release + upload firmware.bin cho webapp OTA.

Cach dung:
  1) Lay Personal Access Token (classic) voi scope `repo` tai:
       https://github.com/settings/tokens
  2) Luu vao file  tools/.github_token  (1 dong)  hoac set env GITHUB_TOKEN
  3) Chay:
       python tools/github_release.py 6.3.0                 # dung repo mac dinh
       python tools/github_release.py 6.3.0 "notes here"
       python tools/github_release.py 6.3.0 --repo owner/name

Script tu:
  - Doc firmware.bin tu 04_FIRMWARE_SRC/.pio/build/esp32-s3/firmware.bin
  - Tinh sha256 + size
  - Tao tag v<version> + release public
  - Upload firmware.bin (name: nova_s3_v<version>.bin)
  - In URL download de paste vao webapp / RTDB
"""
import os, sys, json, hashlib, pathlib, urllib.request, urllib.error

ROOT    = pathlib.Path(__file__).resolve().parent.parent
BIN     = ROOT / "04_FIRMWARE_SRC" / ".pio" / "build" / "esp32-s3" / "firmware.bin"
TOKEN_F = ROOT / "tools" / ".github_token"
DEFAULT_REPO = "hihiqwrqwr-sys/nova-s3-pro"

def die(msg, code=1):
    sys.stderr.write(f"ERR: {msg}\n"); sys.exit(code)

def read_token():
    env = os.environ.get("GITHUB_TOKEN")
    if env: return env.strip()
    if TOKEN_F.exists(): return TOKEN_F.read_text(encoding="utf-8").strip()
    die("Khong tim thay token. Dat GITHUB_TOKEN hoac tao tools/.github_token")

def http(method, url, token, data=None, headers=None, upload=False):
    h = {
        "Authorization": f"Bearer {token}",
        "Accept":        "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent":    "nova-s3-publisher",
    }
    if headers: h.update(headers)
    if data is not None and not upload:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    else:
        body = data
    req = urllib.request.Request(url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode("utf-8", errors="replace")
            return r.status, json.loads(txt) if txt and not upload else txt
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", errors="replace")
        die(f"HTTP {e.code} {method} {url}\n{txt}")

def parse_args():
    repo = DEFAULT_REPO
    pos  = []
    i = 1
    while i < len(sys.argv):
        a = sys.argv[i]
        if a == "--repo" and i + 1 < len(sys.argv):
            repo = sys.argv[i+1]; i += 2; continue
        pos.append(a); i += 1
    if not pos: die("Thieu version. VD: python tools/github_release.py 6.3.0")
    version = pos[0]
    notes   = pos[1] if len(pos) > 1 else None
    return repo, version, notes

def main():
    repo, version, notes = parse_args()
    if not BIN.exists():
        die(f"firmware.bin khong ton tai: {BIN} -- chay 'pio run' truoc.")
    data = BIN.read_bytes()
    size = len(data)
    sha  = hashlib.sha256(data).hexdigest()
    tag  = f"v{version}"
    asset_name = f"nova_s3_v{version}.bin"
    notes = notes or f"Nova S3 firmware {tag}"
    body = (
        f"{notes}\n\n"
        f"sha256: {sha}\n"
        f"size: {size}\n"
    )
    token = read_token()
    print(f"[meta] {BIN.name}  size={size}  sha256={sha[:16]}...")
    print(f"[github] repo={repo}  tag={tag}")

    # 1) Create release (POST /repos/{repo}/releases)
    _, rel = http("POST", f"https://api.github.com/repos/{repo}/releases", token, data={
        "tag_name": tag,
        "name":     tag,
        "body":     body,
        "draft":    False,
        "prerelease": False,
    })
    upload_url = rel["upload_url"].split("{",1)[0]
    print(f"[github] release id={rel['id']}  html={rel['html_url']}")

    # 2) Upload asset (POST upload_url?name=...)
    ul = f"{upload_url}?name={asset_name}"
    _, asset = http("POST", ul, token, data=data, headers={
        "Content-Type": "application/octet-stream",
        "Content-Length": str(size),
    }, upload=True)
    asset_json = json.loads(asset) if isinstance(asset, str) else asset
    dl = asset_json.get("browser_download_url")
    print(f"[github] asset uploaded -> {dl}")
    print("[ok] Webapp se tu lay qua GitHub API khi bam 'Kiem tra'.")

if __name__ == "__main__":
    main()
