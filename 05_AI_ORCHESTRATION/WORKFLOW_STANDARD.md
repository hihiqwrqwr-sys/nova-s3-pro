# WORKFLOW CHUẨN — Claude × Qwen Agent
> Nova S3 Pro | Cập nhật: 2026-04-13
> **ĐÂY LÀ TÀI LIỆU VẬN HÀNH — CẢ HAI AI ĐỌC KHI BẮT ĐẦU PHIÊN**

---

## 1. PHÂN CHIA VAI TRÒ

### Claude (Điều phối — Orchestrator)
| Làm | Không làm |
|-----|-----------|
| Đọc SESSION_STATE.md đầu phiên | Viết code C++ firmware chi tiết |
| Phân tích task → quyết định AI nào làm | Lặp lại code Qwen đã sinh |
| Review logic + kiến trúc code | Gọi Ollama trực tiếp |
| Viết tài liệu, WORKFLOW, README | Compile/build firmware |
| Phối hợp nhiều file cùng lúc | |
| Phân tích lỗi phức tạp, đề xuất giải pháp | |
| Cập nhật SESSION_STATE + PROGRESS_LOG | |
| Giao tiếp với anh (tiếng Việt ngắn gọn) | |

### Qwen (Thực thi — Executor)
| Làm | Không làm |
|-----|-----------|
| Viết code C++ firmware (ESP32-S3) | Quyết định kiến trúc tổng thể |
| Implement protocol K-Line / CAN | Đọc/ghi SESSION_STATE |
| Refactor, tối ưu code có sẵn | Giao tiếp trực tiếp với anh |
| Sinh code Python cho tools/scripts | Quyết định file nào cần sửa |
| Debug lỗi compile cụ thể | |
| Viết unit test firmware | |
| Sinh boilerplate code | |

---

## 2. QUY TRÌNH CHUẨN — LUỒNG XỬ LÝ TASK

```
Anh ra lệnh (tiếng Việt ngắn)
         │
         ▼
   Claude nhận lệnh
         │
         ├─── Phân tích Task Type (xem Bảng 3)
         │
         ├─── [CLAUDE_ONLY] → Claude tự làm → log → done
         │
         ├─── [QWEN_ONLY]   → Claude soạn prompt đầy đủ
         │                   → Gửi Qwen qua orchestrator.py
         │                   → Qwen sinh code/output
         │                   → Claude review output
         │                   → Nếu OK: lưu file + log
         │                   → Nếu lỗi: Claude sửa → gửi lại Qwen
         │
         └─── [HYBRID]      → Claude chia nhỏ task
                            → Giao từng phần cho Qwen
                            → Ghép kết quả
                            → Claude final review
                                    │
                                    ▼
                          Cập nhật SESSION_STATE.md
                          Cập nhật PROGRESS_LOG.md
                                    │
                                    ▼
                          Báo cáo kết quả cho anh
```

---

## 3. BẢNG PHÂN LOẠI TASK

### CLAUDE_ONLY (Claude tự xử lý)
- Từ khóa: `kiến trúc`, `thiết kế`, `review`, `phân tích`, `kế hoạch`, `tài liệu`, `readme`, `workflow`, `cập nhật session`, `trạng thái`, `tiếp theo là gì`
- Đặc điểm: cần suy luận cao, không cần sinh code

### QWEN_ONLY (Giao Qwen — Claude soạn prompt)
- Từ khóa: `viết code`, `implement`, `thêm function`, `sửa lỗi compile`, `refactor`, `tối ưu code`, `tạo file .cpp`, `tạo file .h`, `thêm protocol`
- Đặc điểm: task kỹ thuật cụ thể, output là code

### HYBRID (Cả hai phối hợp)
- Từ khóa: `hoàn thiện module`, `xây dựng tính năng`, `làm cho firmware hỗ trợ`, `tích hợp`
- Đặc điểm: task lớn, cần phân rã trước khi implement

---

## 4. PROTOCOL GIAO TIẾP CLAUDE → QWEN

Khi Claude giao task cho Qwen, prompt PHẢI có đủ 4 phần:

```
[1] NGỮ CẢNH: Tóm tắt project context (từ SESSION_STATE)
[2] NHIỆM VỤ: Mô tả cụ thể, rõ ràng (không mơ hồ)
[3] RÀNG BUỘC: Pinout, timing, protocol specs, memory limits
[4] OUTPUT FORMAT: Code C++/Python, file name, không thêm text thừa
```

**Ví dụ prompt chuẩn:**
```
[NGỮ CẢNH] Nova S3 Pro, ESP32-S3, K-Line Honda KWP2000, PIN_TX=17, PIN_RX=16
[NHIỆM VỤ] Viết hàm `kline_init()` trong kline_honda.cpp để khởi tạo UART K-Line
[RÀNG BUỘC] Baud 10400, 8N1, 5V logic, timeout 100ms, không blocking
[OUTPUT] Chỉ code C++, có comment tiếng Anh, compile được với ESP-IDF v5.x
```

---

## 5. PROTOCOL QWEN → CLAUDE (Khi Qwen cần hướng dẫn)

Qwen không giao tiếp trực tiếp với anh. Nếu Qwen cần làm rõ:
1. Qwen trả về response với prefix `[NEED_CLARIFICATION]`
2. Claude đọc → hỏi anh → trả lời lại cho Qwen

---

## 6. LỆNH NHANH (Quick Commands)

```bash
# Khởi động phiên mới (Claude đọc state)
python orchestrator.py --status

# Giao task cho AI phù hợp (auto-route)
python orchestrator.py --task "mô tả task"

# Ép Qwen làm (bỏ qua routing)
python orchestrator.py --task "..." --force-qwen

# Ép Claude làm (tự Claude xử lý, không gọi Qwen)
python orchestrator.py --task "..." --force-claude

# Build firmware
python orchestrator.py --action build

# Flash ESP32
python orchestrator.py --action flash

# Xem tiến độ
python orchestrator.py --log

# Phiên làm việc đầy đủ (interactive)
python orchestrator.py
```

---

## 7. VÒNG LẶP TỰ ĐỘNG (Auto Loop)

Khi anh ra lệnh lớn (vd: "làm cho K-Line Yamaha hoạt động"):

```
Claude phân rã → danh sách sub-tasks
    │
    ├─ Sub-task 1 → route → Qwen → review → ✅
    ├─ Sub-task 2 → route → Claude → ✅
    ├─ Sub-task 3 → route → Qwen → lỗi → Claude fix → Qwen retry → ✅
    └─ Sub-task N → ...
    
    → Tổng hợp kết quả → báo cáo anh → cập nhật SESSION_STATE
```

---

## 8. SKILL REGISTRY — Claude Code Skills

| Skill | Trigger | Mô tả |
|-------|---------|-------|
| `nova-flash` | "flash board" | Build + flash firmware lên ESP32 |
| `nova-build` | "build", "compile" | PlatformIO build |
| `nova-review` | "review code" | Claude review toàn bộ firmware |
| `nova-kline` | "test K-Line" | Chạy K-Line diagnostic |
| `nova-status` | "tiếp tục", "status" | Đọc SESSION_STATE + tóm tắt |
| `nova-qwen` | "hỏi Qwen", "giao Qwen" | Gửi task trực tiếp cho Qwen |
| `nova-plan` | "lên kế hoạch" | Claude lập kế hoạch chi tiết |
| `nova-log` | "xem log" | Hiện PROGRESS_LOG |

---

## 9. QUY TẮC VÀNG

1. **Không bao giờ mất context** — SESSION_STATE.md là nguồn sự thật
2. **Qwen chỉ code** — Claude mới quyết định logic tổng thể
3. **Mọi output lưu D:\Smart** — không lưu C:\
4. **Log sau mỗi task quan trọng** — không để mất công sức
5. **Lỗi compile → Qwen fix** — lỗi logic → Claude phân tích trước
6. **Task mơ hồ → Claude hỏi anh trước** — không đoán mò
