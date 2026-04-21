# CLAUDE.md — Nova S3 Production
> Đọc file này + SESSION_STATE.md trước khi làm bất cứ việc gì.

## ĐỌC NGAY
1. `05_AI_ORCHESTRATION\SESSION_STATE.md` — việc đang dở, việc tiếp theo
2. `05_AI_ORCHESTRATION\PROGRESS_LOG.md` — lịch sử các phiên trước
3. `01_MASTER_CORE\NOVA_S3_CONTROL.md` — toàn bộ thông số kỹ thuật

## CẤU TRÚC THƯ MỤC
```
01_MASTER_CORE\     — NOVA_S3_CONTROL.md (đọc đầu tiên)
02_HARDWARE_V2.3\   — BOM_List.md, Wiring_Schematic.md
03_DOCUMENTATION\   — AUDIT_LOG.md, MARKET_ANALYSIS.md
04_FIRMWARE_SRC\    — src/*.cpp, include/config.h, platformio.ini
05_AI_ORCHESTRATION\— orchestrator.py, SESSION_STATE.md, PROGRESS_LOG.md
99_ARCHIVE\         — file cũ, KHÔNG xóa
```

## KHỞI ĐỘNG NHANH
```bash
# Kiểm tra Qwen
ollama list

# Chạy orchestrator (chat với Qwen)
python D:\Smart\Nova-S3-Production\05_AI_ORCHESTRATION\orchestrator.py

# Build firmware
cd D:\Smart\Nova-S3-Production\04_FIRMWARE_SRC
python -m platformio run

# Flash lên board
python -m platformio run --target upload
```
