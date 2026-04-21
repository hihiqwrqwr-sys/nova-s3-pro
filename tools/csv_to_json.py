"""
csv_to_json.py — Chuyển XE_MAY_FI_ERRORS_FULL.csv → data/ecu_data.json
Output dùng cho LittleFS trên ESP32-S3 Nova S3 Pro.

Lọc:
  - Chỉ Honda, Yamaha, Suzuki (3 brand firmware hỗ trợ)
  - Chỉ mã chuẩn P/C/B/U (bỏ HO-E001, YA-S002... chưa dùng trong firmware)
  - Chuẩn hóa prefix: HO-Pxxxx → Pxxxx, YA-Pxxxx → Pxxxx, SU-Pxxxx → Pxxxx
  - Ưu tiên: Honda > Yamaha > Suzuki nếu cùng mã
  - Key ngắn: "d"=description, "s"=severity (0=Thấp, 1=Trung Bình, 2=Cao)
"""

import csv
import json
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "XE_MAY_FI_ERRORS_FULL.csv")
OUT_DIR  = os.path.join(BASE_DIR, "04_FIRMWARE_SRC", "data")
OUT_PATH = os.path.join(OUT_DIR, "ecu_data.json")

SEV_MAP = {"Thấp": 0, "Trung Bình": 1, "Cao": 2}
BRAND_PRIORITY = {"Honda": 0, "Yamaha": 1, "Suzuki": 2}
BRAND_PREFIXES = {
    "Honda":  ["HO-P", "HO-C", "HO-B", "HO-U"],
    "Yamaha": ["YA-P", "YA-C", "YA-B", "YA-U"],
    "Suzuki": ["SU-P", "SU-C", "SU-B", "SU-U"],
}

def normalize_code(code, brand):
    """Chuẩn hóa: HO-P0100 → P0100, bỏ mã vendor-specific (HO-E001...)"""
    for prefix in BRAND_PREFIXES.get(brand, []):
        if code.startswith(prefix):
            return code[len(prefix) - 1:]  # giữ lại P/C/B/U
    # Mã không có prefix brand (P0100, C0xxx...) → giữ nguyên nếu chuẩn
    if code and code[0] in ("P", "C", "B", "U"):
        return code
    return None  # vendor-specific (HO-E001, YA-S001...) → bỏ

def main():
    if not os.path.exists(CSV_PATH):
        print(f"[ERR] Không tìm thấy: {CSV_PATH}")
        sys.exit(1)

    # brand_prio[code] = priority hiện tại (thấp = tốt hơn)
    dtc_db = {}
    brand_prio = {}
    skipped_vendor = 0
    skipped_brand  = 0

    with open(CSV_PATH, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            brand = row["hang_xe"].strip()
            if brand not in BRAND_PRIORITY:
                skipped_brand += 1
                continue

            raw_code = row["ma_loi"].strip()
            code = normalize_code(raw_code, brand)
            if code is None:
                skipped_vendor += 1
                continue

            prio = BRAND_PRIORITY[brand]
            if code in dtc_db and brand_prio[code] <= prio:
                continue  # đã có entry ưu tiên hơn hoặc bằng

            sev_str = row["muc_do_nguy_hiem"].strip()
            desc    = row["mo_ta_sach_cho_khach"].strip()

            dtc_db[code]    = {"d": desc, "s": SEV_MAP.get(sev_str, 1)}
            brand_prio[code] = prio

    os.makedirs(OUT_DIR, exist_ok=True)
    output = {"dtc": dtc_db}

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, separators=(",", ":"))

    size_kb = os.path.getsize(OUT_PATH) / 1024
    print(f"✅ Tạo thành công: {OUT_PATH}")
    print(f"   Số mã DTC   : {len(dtc_db)}")
    print(f"   Bỏ qua (SYM/Piaggio) : {skipped_brand} dòng")
    print(f"   Bỏ qua (vendor code) : {skipped_vendor} dòng")
    print(f"   Kích thước JSON      : {size_kb:.1f} KB")
    print(f"   LittleFS (1MB)       : {'✅ AN TOÀN' if size_kb < 900 else '⚠️ GẦN ĐẦY'}")
    print(f"   PSRAM (1MB alloc)    : {'✅ AN TOÀN' if size_kb < 800 else '⚠️ KIỂM TRA'}")

    # In vài mẫu để verify
    print("\n--- 3 mẫu đầu ---")
    for i, (k, v) in enumerate(list(dtc_db.items())[:3]):
        print(f"  {k}: sev={v['s']} | {v['d'][:60]}...")

if __name__ == "__main__":
    main()
