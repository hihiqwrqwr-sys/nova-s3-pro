"""
Task Runner — Thực thi lệnh trên PC cho Nova S3 Pro
Các action: file ops, git, PlatformIO build, mở VS Code, chạy Python...
"""
import os
import shutil
import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(r"D:\Smart\Nova-S3-Production")
FIRMWARE_DIR = PROJECT_ROOT / "04_FIRMWARE_SRC"
ECU_DB_DIR   = Path(r"D:\Smart\ecu_database")
LOG_DIR      = PROJECT_ROOT / "05_AI_ORCHESTRATION" / "sessions"


# ──────────────────────────────────────────────────────────────
# LOGGING
# ──────────────────────────────────────────────────────────────

def log(message: str, level: str = "INFO"):
    """Ghi log ra console và file session."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] [{level}] {message}"
    print(line)

    # Ghi vào file log ngày hôm nay
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = LOG_DIR / f"{today}_session.md"
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ──────────────────────────────────────────────────────────────
# FILE OPERATIONS
# ──────────────────────────────────────────────────────────────

def copy_file(src: str, dst: str) -> bool:
    """Copy file, tạo thư mục đích nếu chưa có."""
    try:
        dst_path = Path(dst)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        log(f"Copied: {src} → {dst}")
        return True
    except Exception as e:
        log(f"Copy failed: {e}", "ERROR")
        return False


def move_file(src: str, dst: str) -> bool:
    """Di chuyển file."""
    try:
        dst_path = Path(dst)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(src, dst)
        log(f"Moved: {src} → {dst}")
        return True
    except Exception as e:
        log(f"Move failed: {e}", "ERROR")
        return False


def write_file(path: str, content: str, encoding="utf-8") -> bool:
    """Ghi nội dung vào file."""
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding=encoding)
        log(f"Written: {path} ({len(content)} chars)")
        return True
    except Exception as e:
        log(f"Write failed {path}: {e}", "ERROR")
        return False


def rename_txt_to_cpp(source_dir: str, dest_dir: str) -> list:
    """
    Chuyển file .txt từ Qwen AI (dạng src*.cpp.txt) thành .cpp thực sự.
    Trả về danh sách file đã tạo.
    """
    created = []
    src = Path(source_dir)
    dst = Path(dest_dir)
    dst.mkdir(parents=True, exist_ok=True)

    for txt_file in src.rglob("*.txt"):
        name = txt_file.name
        # Pattern: srcmain.cpp.txt → main.cpp
        # Pattern: includeconfig.h.txt → config.h
        new_name = name
        if name.startswith("src") and name.endswith(".cpp.txt"):
            new_name = name[3:].replace(".txt", "")  # srcmain.cpp.txt → main.cpp
        elif name.startswith("src") and name.endswith(".h.txt"):
            new_name = name[3:].replace(".txt", "")
        elif name.startswith("include") and name.endswith(".h.txt"):
            new_name = name[7:].replace(".txt", "")
        elif name.endswith(".cpp.txt"):
            new_name = name.replace(".txt", "")
        elif name.endswith(".h.txt"):
            new_name = name.replace(".txt", "")
        else:
            continue  # Bỏ qua file không phải code

        dst_file = dst / new_name
        try:
            content = txt_file.read_text(encoding="utf-8", errors="ignore")
            dst_file.write_text(content, encoding="utf-8")
            log(f"Converted: {txt_file.name} → {new_name}")
            created.append(str(dst_file))
        except Exception as e:
            log(f"Convert failed {name}: {e}", "ERROR")

    return created


# ──────────────────────────────────────────────────────────────
# BUILD / PLATFORMIO
# ──────────────────────────────────────────────────────────────

def run_command(cmd: list, cwd: str = None, timeout: int = 300) -> tuple:
    """Chạy lệnh shell, trả về (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd or str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode == 0:
            log(f"CMD OK: {' '.join(cmd[:3])}")
        else:
            log(f"CMD FAIL (rc={result.returncode}): {' '.join(cmd[:3])}", "WARN")
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        log(f"CMD TIMEOUT: {' '.join(cmd[:3])}", "ERROR")
        return -1, "", "Timeout"
    except Exception as e:
        log(f"CMD ERROR: {e}", "ERROR")
        return -1, "", str(e)


def platformio_build() -> bool:
    """Build firmware bằng PlatformIO."""
    log("Bắt đầu PlatformIO build...")
    pio = shutil.which("pio") or shutil.which("platformio")
    if not pio:
        # Thử đường dẫn mặc định
        candidates = [
            r"C:\Users\Admin\.platformio\penv\Scripts\platformio.exe",
            r"C:\Users\Admin\AppData\Local\Programs\Python\Python312\Scripts\platformio.exe",
        ]
        for c in candidates:
            if Path(c).exists():
                pio = c
                break

    if not pio:
        log("PlatformIO không tìm thấy. Cài: pip install platformio", "ERROR")
        return False

    rc, out, err = run_command([pio, "run"], cwd=str(FIRMWARE_DIR), timeout=600)
    if rc == 0:
        log("✅ Build thành công!")
        return True
    else:
        log(f"❌ Build thất bại:\n{err[-500:]}", "ERROR")
        return False


def open_vscode(path: str = None):
    """Mở VS Code tại đường dẫn chỉ định."""
    target = path or str(PROJECT_ROOT)
    code = shutil.which("code")
    if not code:
        code = r"C:\Users\Admin\AppData\Local\Programs\Microsoft VS Code\bin\code"
    try:
        subprocess.Popen([code, target])
        log(f"Opened VS Code: {target}")
    except Exception as e:
        log(f"Cannot open VS Code: {e}", "ERROR")


# ──────────────────────────────────────────────────────────────
# ECU DATABASE
# ──────────────────────────────────────────────────────────────

def run_ecu_scan() -> dict:
    """Chạy scan.py để quét file ECU mới."""
    scan_py = ECU_DB_DIR / "scan.py"
    if not scan_py.exists():
        log(f"scan.py không tìm thấy tại {scan_py}", "ERROR")
        return {}

    rc, out, err = run_command(
        [sys.executable, str(scan_py)],
        cwd=str(ECU_DB_DIR),
        timeout=120,
    )
    log(f"ECU scan: rc={rc}, lines={len(out.splitlines())}")
    return {"rc": rc, "output": out, "error": err}


def run_ecu_analyze() -> str:
    """Chạy analyze.py để phân tích database."""
    analyze_py = ECU_DB_DIR / "analyze.py"
    if not analyze_py.exists():
        return "[analyze.py không tìm thấy]"

    rc, out, err = run_command(
        [sys.executable, str(analyze_py)],
        cwd=str(ECU_DB_DIR),
        timeout=120,
    )
    return out if rc == 0 else err


# ──────────────────────────────────────────────────────────────
# QUICK ACTIONS (dùng trong orchestrator)
# ──────────────────────────────────────────────────────────────

ACTIONS = {
    "build":         platformio_build,
    "open_vscode":   lambda: open_vscode(),
    "scan_ecu":      run_ecu_scan,
    "analyze_ecu":   run_ecu_analyze,
}


def run_action(action_name: str, **kwargs):
    """Thực thi action theo tên."""
    fn = ACTIONS.get(action_name)
    if fn:
        return fn(**kwargs)
    log(f"Action không tồn tại: {action_name}", "WARN")
    return None


if __name__ == "__main__":
    # Test: in cấu trúc thư mục
    log("Task Runner sẵn sàng.")
    log(f"Project root: {PROJECT_ROOT}")
    log(f"Firmware dir: {FIRMWARE_DIR}")
    log(f"ECU DB dir: {ECU_DB_DIR}")
