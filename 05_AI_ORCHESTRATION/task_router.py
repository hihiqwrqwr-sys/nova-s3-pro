"""
TASK ROUTER -- Phan tich task -> Route dung AI
Nova S3 Pro | 05_AI_ORCHESTRATION

Logic:
  1. Phân tích từ khóa + ngữ cảnh task
  2. Quyết định: CLAUDE_ONLY | QWEN_ONLY | HYBRID
  3. Nếu HYBRID: chia task thành subtasks
  4. Trả về routing decision + prompt đã format sẵn cho Qwen (nếu cần)
"""

import re
import sys
from dataclasses import dataclass
from typing import Optional

# Fix Unicode output tren Windows terminal
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ─── Định nghĩa route types ───────────────────────────────────
CLAUDE_ONLY = "CLAUDE_ONLY"
QWEN_ONLY   = "QWEN_ONLY"
HYBRID      = "HYBRID"


@dataclass
class RoutingDecision:
    route: str                  # CLAUDE_ONLY | QWEN_ONLY | HYBRID
    reason: str                 # Giải thích tại sao chọn route này
    qwen_prompt: Optional[str]  # Prompt đã format cho Qwen (nếu cần)
    subtasks: list              # Danh sách subtasks nếu HYBRID
    confidence: float           # 0.0 - 1.0


# ─── Keyword maps ─────────────────────────────────────────────

CLAUDE_KEYWORDS = [
    # Planning & architecture
    r"\b(kiến trúc|thiết kế|kế hoạch|phân tích|đánh giá|quyết định)\b",
    r"\b(tổng thể|overview|roadmap|strategy|approach)\b",
    r"\b(review|kiểm tra logic|đánh giá code|nhận xét)\b",
    # Documentation
    r"\b(tài liệu|readme|document|ghi chú|giải thích)\b",
    r"\b(workflow|quy trình|hướng dẫn|instructions)\b",
    # Session management
    r"\b(tiếp tục|resume|trạng thái|status|tiến độ|progress)\b",
    r"\b(cập nhật session|update log|lưu trạng thái)\b",
    # High-level tasks
    r"\b(lên lịch|schedule|ưu tiên|priority|next step|tiếp theo)\b",
    r"\b(lỗi logic|bug phức tạp|analyze error)\b",
    # User communication
    r"\b(giải thích cho tôi|tại sao|how does|so sánh|compare)\b",
]

QWEN_KEYWORDS = [
    # Code generation
    r"\b(viết code|write code|generate code|tạo code|sinh code)\b",
    r"\b(implement|thêm function|thêm hàm|tạo hàm|viết hàm)\b",
    r"\b(tạo file \.cpp|tạo file \.h|tạo file \.py|create file)\b",
    r"\b(refactor|tối ưu code|optimize code|clean up)\b",
    # Specific C++ tasks
    r"\b(k.?line|can bus|uart|spi|i2c|protocol|driver)\b",
    r"\b(esp32|arduino|platformio|freertos|esp.idf)\b",
    r"\b(firmware|flash|ecu|obd|diagnostic)\b",
    # Bug fixing (compile-level)
    r"\b(sửa lỗi compile|fix compile|build error|linker error)\b",
    r"\b(undefined reference|syntax error|type error)\b",
    # Python scripts
    r"\b(viết script|tạo script|python script|automation script)\b",
    r"\b(parser|converter|formatter|generator)\b",
]

HYBRID_KEYWORDS = [
    r"\b(hoàn thiện|hoàn chỉnh|complete|full implementation)\b",
    r"\b(xây dựng tính năng|build feature|tính năng mới)\b",
    r"\b(làm cho.*hoạt động|make.*work|get.*working)\b",
    r"\b(tích hợp|integrate|kết hợp|combine)\b",
    r"\b(toàn bộ module|entire module|whole feature)\b",
    r"\b(từ đầu đến cuối|end.to.end|end2end|full workflow)\b",
]

# ─── Project context mặc định cho Qwen ───────────────────────

DEFAULT_CONTEXT = """=== Nova S3 Pro — Project Context ===
Board: ESP32-S3 WROOM-1 N8R16 (8MB Flash, 16MB PSRAM)
Framework: ESP-IDF v5.x + FreeRTOS (via Arduino/PlatformIO)
Protocols: K-Line (Honda/Yamaha/Suzuki ISO 14230), CAN (Harley ISO 15765-4)
Pins: KLINE_TX=17, KLINE_RX=16, CAN_TX=12, CAN_RX=11
Firebase: nova-s3-default-rtdb.asia-southeast1.firebasedatabase.app
Build: PlatformIO 6.1.19 | Firmware: FINAL_AUTOSCAN v4.0.0
Output dir: D:\\Smart\\Nova-S3-Production\\04_FIRMWARE_SRC\\src\\
===================================="""


def _score_keywords(task: str, patterns: list) -> float:
    """Tính điểm khớp keyword cho 1 nhóm pattern."""
    task_lower = task.lower()
    hits = sum(1 for p in patterns if re.search(p, task_lower, re.IGNORECASE))
    return hits / len(patterns)


def _build_qwen_prompt(task: str, session_context: str = "") -> str:
    """Build prompt chuẩn 4 phần cho Qwen."""
    ctx = session_context[:1500] if session_context else DEFAULT_CONTEXT

    return f"""[NGỮ CẢNH]
{ctx}

[NHIỆM VỤ]
{task}

[RÀNG BUỘC]
- Code phải compile được với ESP-IDF v5.x / PlatformIO 6.x
- Không dùng blocking delay (dùng vTaskDelay hoặc millis())
- Memory: tối đa 512KB stack/task, PSRAM có thể dùng cho buffer lớn
- C++17, không dùng STL exceptions
- Comment bằng tiếng Anh, giải thích bằng tiếng Việt

[OUTPUT FORMAT]
- Chỉ trả về code + giải thích ngắn
- Ghi rõ: file nào, thêm vào đâu (function name / line)
- Không thêm markdown thừa nếu không cần"""


def _decompose_hybrid(task: str) -> list:
    """Chia task HYBRID thành subtasks."""
    subtasks = []

    # Phân tích cơ bản dựa trên cấu trúc task
    if any(kw in task.lower() for kw in ["k-line", "kline", "honda", "yamaha", "suzuki"]):
        subtasks = [
            {"ai": CLAUDE_ONLY, "task": f"Phân tích yêu cầu và thiết kế interface cho: {task}"},
            {"ai": QWEN_ONLY,   "task": f"Implement code dựa trên thiết kế: {task}"},
            {"ai": CLAUDE_ONLY, "task": "Review code Qwen sinh ra, kiểm tra logic và pinout"},
        ]
    elif any(kw in task.lower() for kw in ["can", "harley", "obd2"]):
        subtasks = [
            {"ai": CLAUDE_ONLY, "task": f"Thiết kế CAN frame structure cho: {task}"},
            {"ai": QWEN_ONLY,   "task": f"Implement CAN driver code: {task}"},
            {"ai": CLAUDE_ONLY, "task": "Review và tích hợp vào FINAL_AUTOSCAN"},
        ]
    else:
        # Generic hybrid decomposition
        subtasks = [
            {"ai": CLAUDE_ONLY, "task": f"[PLAN] Lập kế hoạch chi tiết: {task}"},
            {"ai": QWEN_ONLY,   "task": f"[IMPLEMENT] Thực thi theo kế hoạch: {task}"},
            {"ai": CLAUDE_ONLY, "task": f"[REVIEW] Review và tích hợp kết quả"},
        ]

    return subtasks


def route_task(task: str, session_context: str = "",
               force: str = None) -> RoutingDecision:
    """
    Phân tích task và quyết định AI nào làm.

    Args:
        task: Mô tả task từ anh
        session_context: Nội dung SESSION_STATE.md (tùy chọn)
        force: None | "claude" | "qwen" — ép buộc route

    Returns:
        RoutingDecision với route, reason, và prompt đã format
    """
    if force == "claude":
        return RoutingDecision(
            route=CLAUDE_ONLY,
            reason="Force-Claude: anh chỉ định Claude làm",
            qwen_prompt=None,
            subtasks=[],
            confidence=1.0,
        )

    if force == "qwen":
        return RoutingDecision(
            route=QWEN_ONLY,
            reason="Force-Qwen: anh chỉ định Qwen làm",
            qwen_prompt=_build_qwen_prompt(task, session_context),
            subtasks=[],
            confidence=1.0,
        )

    # Tính điểm cho từng route
    score_claude  = _score_keywords(task, CLAUDE_KEYWORDS)
    score_qwen    = _score_keywords(task, QWEN_KEYWORDS)
    score_hybrid  = _score_keywords(task, HYBRID_KEYWORDS)

    # Quyết định
    if score_hybrid > 0.05 and len(task.split()) > 8:
        # Task đủ phức tạp và có hybrid keywords
        route = HYBRID
        reason = f"Task phức tạp (hybrid score={score_hybrid:.2f}) — cần Claude + Qwen phối hợp"
        subtasks = _decompose_hybrid(task)
        confidence = 0.7 + score_hybrid * 0.3
        qwen_prompt = None

    elif score_qwen > score_claude:
        route = QWEN_ONLY
        reason = f"Task kỹ thuật cụ thể (qwen score={score_qwen:.2f}) — giao Qwen implement"
        qwen_prompt = _build_qwen_prompt(task, session_context)
        subtasks = []
        confidence = 0.6 + (score_qwen - score_claude) * 0.4

    elif score_claude > score_qwen:
        route = CLAUDE_ONLY
        reason = f"Task cần suy luận/kiến trúc (claude score={score_claude:.2f}) — Claude tự xử lý"
        qwen_prompt = None
        subtasks = []
        confidence = 0.6 + (score_claude - score_qwen) * 0.4

    else:
        # Không rõ → mặc định hỏi Claude phân tích trước
        route = CLAUDE_ONLY
        reason = "Không xác định rõ task type — Claude phân tích và quyết định"
        qwen_prompt = None
        subtasks = []
        confidence = 0.4

    return RoutingDecision(
        route=route,
        reason=reason,
        qwen_prompt=qwen_prompt,
        subtasks=subtasks,
        confidence=confidence,
    )


def print_routing_decision(decision: RoutingDecision, task: str):
    """In routing decision ra console (ASCII-safe cho Windows terminal)."""
    icons = {CLAUDE_ONLY: "[Claude]", QWEN_ONLY: "[Qwen]", HYBRID: "[Hybrid]"}
    icon = icons.get(decision.route, "[?]")

    sep = "-" * 55
    print(f"\n{sep}")
    print(f"{icon} ROUTE: {decision.route} (confidence: {decision.confidence:.0%})")
    print(f"   Task: {task[:80]}{'...' if len(task) > 80 else ''}")
    print(f"   Ly do: {decision.reason}")

    if decision.route == HYBRID and decision.subtasks:
        print(f"   Subtasks ({len(decision.subtasks)}):")
        for i, st in enumerate(decision.subtasks, 1):
            ai_label = "Claude" if st["ai"] == CLAUDE_ONLY else "Qwen"
            print(f"     {i}. [{ai_label}] {st['task'][:60]}")
    print(f"{sep}\n")


# ─── Standalone test ──────────────────────────────────────────
if __name__ == "__main__":
    test_tasks = [
        "viết hàm kline_init() cho Honda KWP2000 trong kline_honda.cpp",
        "review kiến trúc firmware hiện tại và đề xuất cải tiến",
        "làm cho K-Line Yamaha hoạt động hoàn toàn từ init đến đọc DTC",
        "tiếp tục phiên làm việc, trạng thái hiện tại thế nào?",
        "implement CAN driver cho Harley-Davidson ISO 15765-4",
        "tích hợp ECU database vào module autoscan",
        "sửa lỗi compile: undefined reference to kline_send_byte",
        "lên kế hoạch cho giai đoạn test firmware trên xe thực",
    ]

    for task in test_tasks:
        decision = route_task(task)
        print_routing_decision(decision, task)
