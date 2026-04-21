#!/usr/bin/env python3
"""
publish_firmware.py — đẩy firmware.bin lên Firebase cho webapp OTA.

Có 2 chế độ auth, pick theo file nào anh cung cấp:

  A) Database Secret (nhanh — chỉ cập nhật /firmware/latest, anh upload .bin tay)
     - Đặt secret vào env:  set FIREBASE_DB_SECRET=xxxxxxxxxxxxx
     - Hoặc lưu vào         tools/.firebase_secret  (1 dòng)
     - Chạy: python tools/publish_firmware.py 6.3.0 <STORAGE_URL>

  B) Service Account JSON (full auto — upload .bin + RTDB)
     - Lưu JSON vào:        tools/nova-s3-admin.json
     - Cần:                 pip install firebase-admin
     - Chạy: python tools/publish_firmware.py 6.3.0

Script tự tính sha256 + size từ .pio/build/esp32-s3/firmware.bin
"""
import os, sys, json, hashlib, pathlib, urllib.request

ROOT      = pathlib.Path(__file__).resolve().parent.parent
BIN       = ROOT / "04_FIRMWARE_SRC" / ".pio" / "build" / "esp32-s3" / "firmware.bin"
SECRET_F  = ROOT / "tools" / ".firebase_secret"
SVCJSON   = ROOT / "tools" / "nova-s3-admin.json"
DB_URL    = "https://nova-s3-default-rtdb.asia-southeast1.firebasedatabase.app"
STORAGE   = "nova-s3.firebasestorage.app"

def die(msg, code=1):
    print("ERR:", msg); sys.exit(code)

def compute_meta(version, url, notes):
    if not BIN.exists():
        die(f"firmware.bin not found: {BIN} — chạy 'pio run' trước.")
    data = BIN.read_bytes()
    sha  = hashlib.sha256(data).hexdigest()
    size = len(data)
    print(f"[meta] file={BIN.name}  size={size}  sha256={sha[:16]}...")
    return {
        "version": version,
        "url":     url,
        "size":    size,
        "sha256":  sha,
        "notes":   notes or f"Nova S3 firmware v{version}",
    }

# ── Mode A: Database Secret via REST ────────────────────────────────
def read_secret():
    env = os.environ.get("FIREBASE_DB_SECRET")
    if env: return env.strip()
    if SECRET_F.exists(): return SECRET_F.read_text(encoding="utf-8").strip()
    return None

def publish_via_secret(meta, secret):
    u = f"{DB_URL}/firmware/latest.json?auth={secret}"
    req = urllib.request.Request(u, data=json.dumps(meta).encode(), method="PUT",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        body = r.read().decode()
    print(f"[rtdb] PUT /firmware/latest -> {body}")
    print("[ok] Webapp sẽ thấy bản mới ngay trong lần bấm 'Kiểm tra'.")

# ── Mode B: Service Account (full auto) ─────────────────────────────
def publish_via_service_account(version, notes):
    try:
        import firebase_admin
        from firebase_admin import credentials, storage, db
    except ImportError:
        die("thiếu firebase-admin — chạy: pip install firebase-admin")
    if not SVCJSON.exists():
        die(f"service account không thấy: {SVCJSON}")
    cred = credentials.Certificate(str(SVCJSON))
    app  = firebase_admin.initialize_app(cred, {
        "databaseURL":    DB_URL,
        "storageBucket":  STORAGE,
    })
    # upload .bin
    bucket   = storage.bucket()
    obj_name = f"firmware/nova_s3_v{version}.bin"
    blob     = bucket.blob(obj_name)
    blob.upload_from_filename(str(BIN), content_type="application/octet-stream")
    blob.make_public()
    url = blob.public_url
    print(f"[storage] uploaded -> {url}")
    meta = compute_meta(version, url, notes)
    db.reference("firmware/latest").set(meta)
    print("[rtdb] /firmware/latest set.")
    print("[ok] Webapp sẽ thấy bản mới ngay trong lần bấm 'Kiểm tra'.")

# ── Main ────────────────────────────────────────────────────────────
def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  A) python tools/publish_firmware.py <version> <storage_url> [notes]")
        print("  B) python tools/publish_firmware.py <version> [notes]   (needs service account)")
        sys.exit(0)
    version = sys.argv[1]
    secret  = read_secret()

    if SVCJSON.exists():
        notes = sys.argv[2] if len(sys.argv) > 2 else None
        publish_via_service_account(version, notes)
    elif secret:
        if len(sys.argv) < 3:
            die("mode secret cần <storage_url> (anh upload .bin tay trước)")
        url   = sys.argv[2]
        notes = sys.argv[3] if len(sys.argv) > 3 else None
        meta  = compute_meta(version, url, notes)
        publish_via_secret(meta, secret)
    else:
        die("Chưa có auth — đặt FIREBASE_DB_SECRET, tạo tools/.firebase_secret, hoặc tools/nova-s3-admin.json")

if __name__ == "__main__":
    main()
