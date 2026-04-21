@echo off
chcp 65001 >nul
title Nova S3 — Cài đặt Qwen AI
echo.
echo ==========================================
echo   NOVA S3 PRO — SETUP QWEN AI
echo ==========================================
echo.
echo Bước 1: Kiểm tra Ollama...
curl -s http://localhost:11434/ >nul 2>&1
if errorlevel 1 (
    echo [LỖI] Ollama chưa chạy! Mở Ollama app trước.
    pause
    exit /b 1
)
echo [OK] Ollama đang chạy.
echo.
echo Bước 2: Tải Qwen2.5-Coder 7B (~4.7 GB)
echo Đây là model tốt nhất cho code ESP32/C++
echo.
echo Nhấn ENTER để bắt đầu tải, hoặc Ctrl+C để hủy...
pause >nul

ollama pull qwen2.5-coder:7b

if errorlevel 1 (
    echo.
    echo [LỖI] Tải thất bại. Thử lại với model nhỏ hơn:
    echo   ollama pull qwen2:1.5b
    pause
    exit /b 1
)

echo.
echo ==========================================
echo   HOÀN TẤT! Qwen đã sẵn sàng.
echo ==========================================
echo.
echo Chạy orchestrator:
echo   python D:\Smart\Nova-S3-Production\05_AI_ORCHESTRATION\orchestrator.py
echo.
pause
