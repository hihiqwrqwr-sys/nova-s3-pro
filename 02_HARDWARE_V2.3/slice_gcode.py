"""
Nova S3 Pro - Slice STL -> GCode via CuraEngine 5.8
====================================================
In cho Ender 3 / Prusa i3 / bất ky FDM nozzle 0.4mm
Material: PLA+ hoac PETG
"""
import subprocess, os, json, tempfile, shutil

CURA_DIR   = r"C:\Program Files\UltiMaker Cura 5.8.1"
CURA_EXE   = os.path.join(CURA_DIR, "CuraEngine.exe")
DEFS_DIR   = os.path.join(CURA_DIR, r"share\cura\resources\definitions")
FDMPRINTER = os.path.join(DEFS_DIR, "fdmprinter.def.json")
OUT_DIR    = os.path.dirname(os.path.abspath(__file__))

STL_BOTTOM = os.path.join(OUT_DIR, "nova_s3_bottom.stl")
STL_TOP    = os.path.join(OUT_DIR, "nova_s3_top.stl")
GCODE_BOTTOM = os.path.join(OUT_DIR, "nova_s3_bottom.gcode")
GCODE_TOP    = os.path.join(OUT_DIR, "nova_s3_top.gcode")

# ── CAI DAT SLICE TOI UU CHO VO HOP DIEN TU ──
SETTINGS = {
    # Printer (Ender 3 / Prusa i3 compatible)
    "machine_width":                  "235",
    "machine_depth":                  "235",
    "machine_height":                 "250",
    "machine_heated_bed":             "true",
    "machine_nozzle_size":            "0.4",

    # Material: PLA+ (doi PETG: nozzle=240, bed=80, fan=30)
    "material_print_temperature":     "215",
    "material_bed_temperature":       "60",
    "material_diameter":              "1.75",

    # Quality
    "layer_height":                   "0.2",
    "layer_height_0":                 "0.28",   # first layer day hon -> bam tot hon

    # Walls
    "wall_line_count":                "3",
    "wall_thickness":                 "1.2",

    # Top/Bottom
    "top_layers":                     "4",
    "bottom_layers":                  "4",
    "top_bottom_thickness":           "0.8",

    # Infill
    "infill_sparse_density":          "25",
    "infill_pattern":                 "gyroid",

    # Speed (chon nhanh nhung chat luong tot)
    "speed_print":                    "60",
    "speed_wall":                     "40",
    "speed_infill":                   "80",
    "speed_topbottom":                "30",
    "speed_travel":                   "120",
    "speed_layer_0":                  "25",

    # Support
    "support_enable":                 "true",
    "support_type":                   "buildplate",   # chi support tu san
    "support_angle":                  "60",
    "support_pattern":                "zigzag",
    "support_infill_rate":            "15",
    "support_z_distance":             "0.2",
    "support_xy_distance":            "0.8",

    # Adhesion
    "adhesion_type":                  "brim",
    "brim_line_count":                "6",

    # Cooling
    "cool_fan_enabled":               "true",
    "cool_fan_full_at_height":        "0.6",
    "cool_fan_speed":                 "100",

    # Retraction
    "retraction_enable":              "true",
    "retraction_amount":              "6.0",
    "retraction_speed":               "45",

    # Combing (giam seo)
    "retraction_combing":             "no_outer_surfaces",
}


def slice_stl(stl_path: str, gcode_path: str, part_name: str) -> bool:
    """Chay CuraEngine de slice 1 file STL thanh GCode."""
    print(f"\nSlicing {part_name}...")
    print(f"  STL  : {stl_path}")
    print(f"  GCode: {gcode_path}")

    # Build CuraEngine command (v5.x syntax)
    # -j fdmprinter.def.json : load all setting definitions + defaults
    # -d defs_dir            : so CuraEngine finds inherited definitions
    # -s key=value           : override specific settings
    cmd = [CURA_EXE, "slice", "-p",
           "-d", DEFS_DIR,
           "-j", FDMPRINTER,
           "-o", gcode_path,
    ]
    # Append all settings as -s key=value
    for k, v in SETTINGS.items():
        cmd += ["-s", f"{k}={v}"]
    # Add model last
    cmd += ["-l", stl_path]
    tmp_json = None

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300
        )
        if tmp_json and os.path.exists(tmp_json):
            os.unlink(tmp_json)

        if result.returncode == 0:
            size_kb = os.path.getsize(gcode_path) / 1024
            # Doc thong tin tu GCode
            stats = parse_gcode_stats(gcode_path)
            print(f"  OK! File: {size_kb:.0f} KB")
            for k, v in stats.items():
                print(f"  {k}: {v}")
            return True
        else:
            print(f"  CuraEngine error (code {result.returncode})")
            print("  STDERR:", result.stderr[:500])
            return False
    except subprocess.TimeoutExpired:
        print("  Timeout! (>5 min)")
        return False
    except Exception as e:
        print(f"  Exception: {e}")
        return False


def parse_gcode_stats(gcode_path: str) -> dict:
    """Doc thong ke tu GCode header."""
    stats = {}
    try:
        with open(gcode_path, "r", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line.startswith(";"):
                    if len(stats) > 0:
                        break
                    continue
                # Cura GCode comments
                if "TIME:" in line:
                    secs = int(line.split("TIME:")[-1].strip())
                    h, m, s = secs//3600, (secs%3600)//60, secs%60
                    stats["Thoi gian in"] = f"{h}h {m}m {s}s"
                elif "Filament used:" in line or "FILAMENT_USED" in line.upper():
                    stats["Filament"] = line.split(":")[-1].strip()
                elif "Layer height:" in line:
                    stats["Layer"] = line.split(":")[-1].strip()
    except Exception:
        pass
    return stats


# ── CHAY SLICE ──────────────────────────────────────────
print("=" * 55)
print("Nova S3 Pro -- GCode Generator (CuraEngine 5.8)")
print("=" * 55)
print("Printer : Ender 3 / Prusa i3 compatible (235x235x250)")
print("Nozzle  : 0.4 mm | Material: PLA+ 215C/60C")
print("Layer   : 0.2 mm | Infill: 25% Gyroid | Walls: 3x")

ok1 = slice_stl(STL_BOTTOM, GCODE_BOTTOM, "BOTTOM (than hop)")
ok2 = slice_stl(STL_TOP,    GCODE_TOP,    "TOP (nap day)")

print("\n" + "=" * 55)
if ok1 and ok2:
    print("XONG! 2 file GCode san sang in:")
    print(f"  1. {GCODE_BOTTOM}")
    print(f"  2. {GCODE_TOP}")
    print()
    print("GHI CHU IN:")
    print("  - In BOTTOM truoc (thoi gian hon)")
    print("  - In TOP sau, co the in cung luc neu bed du lon")
    print("  - Sau khi in: remove brim bang dao, bop nap vao than")
    print("  - Khoet lo OBD2 va USB bang dao sau khi in neu can")
    print("  - PETG: doi nhiet len nozzle=240 bed=80 fan=30%")
elif ok1:
    print("BOTTOM OK. TOP that bai - kiem tra STL.")
elif ok2:
    print("TOP OK. BOTTOM that bai - kiem tra STL.")
else:
    print("Ca 2 slice that bai.")
    print("Thu mo Cura GUI va import STL thu cong.")
    print(f"  STL files: {OUT_DIR}")
print("=" * 55)
