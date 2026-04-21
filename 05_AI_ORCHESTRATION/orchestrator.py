"""
NOVA S3 PRO — AI ORCHESTRATOR (v2 — Smart Routing)
====================================================
Claude (não chính) đọc SESSION_STATE.md → phân tích task → route đúng AI → log kết quả

Routing tự động:
  CLAUDE_ONLY  → Task kiến trúc, review, kế hoạch, tài liệu
  QWEN_ONLY    → Task code C++/Python, implement, refactor, sửa lỗi compile
  HYBRID       → Task lớn: Claude phân rã → Qwen implement → Claude review

Cách dùng:
  python orchestrator.py                          # Khởi động interactive (auto-route)
  python orchestrator.py --task "mô tả task"     # Giao task — tự động chọn AI
  python orchestrator.py --task "..." --force-qwen    # Ép Qwen làm
  python orchestrator.py --task "..." --force-claude  # Ép Claude làm (không gọi Qwen)
  python orchestrator.py --action build           # Thực thi action trực tiếp
  python orchestrator.py --status                 # In trạng thái hiện tại
  python orchestrator.py --log                    # Xem log phiên hôm nay
  python orchestrator.py --setup                  # Cài đặt lần đầu (pull Qwen)
  python orchestrator.py --route "task"           # Chỉ xem routing decision (dry-run)
"""

import sys
import os
import json
import argparse
import subprocess
import time
import requests
from pathlib import Path
from datetime import datetime

# Fix Unicode output trên Windows terminal
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

OLLAMA_EXE_CANDIDATES = [
    r"C:\Users\Admin\AppData\Local\Programs\Ollama\ollama app.exe",
    r"C:\Program Files\Ollama\ollama app.exe",
    r"C:\Users\Admin\AppData\Local\Ollama\ollama app.exe",
]

def check_ollama() -> bool:
    """Kiểm tra Ollama có đang chạy không."""
    try:
        r = requests.get("http://localhost:11434/", timeout=3)
        return r.text.strip() == "Ollama is running"
    except Exception:
        return False

def start_ollama() -> bool:
    """Tự khởi động Ollama nếu chưa chạy."""
    for exe in OLLAMA_EXE_CANDIDATES:
        if Path(exe).exists():
            subprocess.Popen([exe], creationflags=subprocess.DETACHED_PROCESS)
            print("[Ollama] Dang khoi dong", end="", flush=True)
            for _ in range(15):          # Chờ tối đa 15 giây
                time.sleep(1)
                print(".", end="", flush=True)
                if check_ollama():
                    print(" OK!")
                    return True
            print(" TIMEOUT")
            return False
    return False

def ensure_ollama() -> bool:
    """Đảm bảo Ollama chạy — tự bật nếu cần. Trả về True nếu sẵn sàng."""
    if check_ollama():
        return True
    print("[Ollama] Chua chay. Dang tu dong khoi dong...")
    if start_ollama():
        return True
    print("[Ollama] Khong the tu khoi dong.")
    print("  → Mo Ollama app thu cong, sau do chay lai lenh nay.")
    return False

# ── Đường dẫn ────────────────────────────────────────────────
BASE_DIR      = Path(__file__).parent
PROJECT_ROOT  = BASE_DIR.parent
SESSION_FILE  = BASE_DIR / "SESSION_STATE.md"
PROGRESS_FILE = BASE_DIR / "PROGRESS_LOG.md"
SESSION_DIR   = BASE_DIR / "sessions"

sys.path.insert(0, str(BASE_DIR))
import qwen_client as qwen
import task_runner as runner
import task_router as router


# ──────────────────────────────────────────────────────────────
# SESSION STATE
# ──────────────────────────────────────────────────────────────

def read_session_state() -> str:
    """Đọc toàn bộ SESSION_STATE.md."""
    if SESSION_FILE.exists():
        return SESSION_FILE.read_text(encoding="utf-8")
    return "[SESSION_STATE.md chưa tồn tại]"


def update_session_state(section: str, content: str):
    """Cập nhật 1 phần trong SESSION_STATE.md."""
    state = read_session_state()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Cập nhật timestamp
    lines = state.splitlines()
    new_lines = []
    for line in lines:
        if line.startswith("| Cập nhật lần cuối"):
            new_lines.append(f"| Cập nhật lần cuối | {timestamp} |")
        else:
            new_lines.append(line)

    SESSION_FILE.write_text("\n".join(new_lines), encoding="utf-8")
    runner.log(f"Session state updated: {section}")


def log_to_progress(task: str, result: str, ai_used: str = "Qwen"):
    """Ghi vào PROGRESS_LOG.md — lịch sử toàn bộ."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    entry = f"""
---
### {timestamp} | AI: {ai_used}
**Task:** {task}

**Kết quả:**
{result[:1000]}{"..." if len(result) > 1000 else ""}
"""
    try:
        PROGRESS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(PROGRESS_FILE, "a", encoding="utf-8") as f:
            if not PROGRESS_FILE.stat().st_size if PROGRESS_FILE.exists() else True:
                f.write("# PROGRESS LOG — Nova S3 Pro\n> Tự động cập nhật sau mỗi task\n")
            f.write(entry)
    except Exception as e:
        runner.log(f"Progress log error: {e}", "ERROR")

    # Ghi vào session ngày hôm nay
    today = datetime.now().strftime("%Y-%m-%d")
    session_log = SESSION_DIR / f"{today}_session.md"
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    with open(session_log, "a", encoding="utf-8") as f:
        f.write(entry)


# ──────────────────────────────────────────────────────────────
# TASK PROCESSING — Smart Routing Engine
# ──────────────────────────────────────────────────────────────

def process_task_smart(task: str, force: str = None) -> str:
    """
    Smart task processor với auto-routing:
      1. Đọc SESSION_STATE
      2. Router phân tích task → CLAUDE_ONLY | QWEN_ONLY | HYBRID
      3. Thực thi theo route
      4. Log kết quả

    Args:
        task: Mô tả task
        force: None | "claude" | "qwen" — override routing
    """
    runner.log(f"Task mới (smart route): {task[:80]}")

    session_ctx = read_session_state()

    # ── Routing decision ──
    decision = router.route_task(task, session_context=session_ctx, force=force)
    router.print_routing_decision(decision, task)

    # ── CLAUDE_ONLY: không gọi Qwen, trả về hướng dẫn cho Claude xử lý ──
    if decision.route == router.CLAUDE_ONLY:
        result = f"[CLAUDE_ONLY] Task này Claude tự xử lý:\n{task}\n\nLý do: {decision.reason}"
        log_to_progress(task, result, ai_used="Claude")
        update_session_state("last_task", task)
        return result

    # ── QWEN_ONLY: gọi Qwen với prompt đã format ──
    elif decision.route == router.QWEN_ONLY:
        return _process_qwen_task(task, decision.qwen_prompt, session_ctx)

    # ── HYBRID: chia subtasks, chạy từng cái ──
    elif decision.route == router.HYBRID:
        return _process_hybrid_task(task, decision.subtasks, session_ctx)

    return "[ERROR] Route không xác định"


def _process_qwen_task(task: str, qwen_prompt: str, session_ctx: str) -> str:
    """Gửi task cho Qwen và lấy kết quả."""
    model = qwen.find_best_model()
    if not model:
        runner.log("Không có Qwen model. Chạy --setup trước.", "WARN")
        return "[Cần cài Qwen trước. Chạy: python orchestrator.py --setup]"

    system_prompt = """Bạn là Qwen — AI kỹ thuật chuyên firmware ESP32-S3 cho dự án Nova S3 Pro.
Trả lời ngắn gọn, chính xác. Code phải compile được ngay với PlatformIO + ESP-IDF v5.x.
Không giải thích thừa. Ưu tiên code hoạt động được ngay."""

    runner.log(f"[Qwen] Gửi task: {task[:60]}...")
    response = qwen.ask_qwen(qwen_prompt, system_prompt=system_prompt, model=model)

    log_to_progress(task, response, ai_used=f"Qwen ({model})")
    update_session_state("last_task", task)
    return response


def _process_hybrid_task(task: str, subtasks: list, session_ctx: str) -> str:
    """Xử lý HYBRID: chạy từng subtask theo route của nó."""
    runner.log(f"[HYBRID] Bắt đầu xử lý {len(subtasks)} subtasks")
    results = []

    for i, st in enumerate(subtasks, 1):
        runner.log(f"[HYBRID] Subtask {i}/{len(subtasks)}: {st['task'][:60]}")

        if st["ai"] == router.CLAUDE_ONLY:
            # Claude subtask — ghi nhận để Claude xử lý sau
            result = f"[Claude cần xử lý]: {st['task']}"
            results.append(f"\n### Subtask {i} (Claude)\n{result}")

        elif st["ai"] == router.QWEN_ONLY:
            # Qwen subtask
            sub_decision = router.route_task(st["task"], force="qwen")
            qwen_result = _process_qwen_task(st["task"], sub_decision.qwen_prompt, session_ctx)
            results.append(f"\n### Subtask {i} (Qwen)\n{qwen_result}")

        log_to_progress(f"[HYBRID-{i}] {st['task']}", results[-1], ai_used=st["ai"])

    combined = f"## Kết quả HYBRID task: {task}\n" + "\n".join(results)
    update_session_state("last_task", task)
    return combined


# Giữ backward compat
def process_task_with_qwen(task: str) -> str:
    """Backward compat: gọi smart router với force Qwen."""
    return process_task_smart(task, force="qwen")


def execute_action(action_name: str) -> str:
    """Thực thi action trực tiếp qua task_runner."""
    runner.log(f"Thực thi action: {action_name}")
    result = runner.run_action(action_name)
    log_to_progress(f"ACTION: {action_name}", str(result), ai_used="TaskRunner")
    return str(result)


# ──────────────────────────────────────────────────────────────
# SETUP — cài đặt lần đầu
# ──────────────────────────────────────────────────────────────

def run_setup():
    """Cài đặt lần đầu: pull Qwen model."""
    print("\n=== NOVA S3 PRO — AI ORCHESTRATOR SETUP ===\n")

    # Kiểm tra Ollama
    models = qwen.get_available_models()
    if models:
        print(f"✅ Ollama OK. Models có sẵn: {', '.join(models)}")
        return

    print("⚠️  Ollama đang chạy nhưng chưa có model Qwen.")
    print("\nChọn model để tải:")
    print("  1. qwen2.5-coder:7b  (~4.7 GB) — KHUYÊN DÙNG cho code ESP32")
    print("  2. qwen2.5-coder:14b (~9 GB)   — Mạnh hơn, cần RAM nhiều")
    print("  3. qwen2.5:7b        (~4.7 GB) — Đa năng")
    print("  4. Bỏ qua\n")

    choice = input("Chọn [1/2/3/4]: ").strip()
    model_map = {
        "1": "qwen2.5-coder:7b",
        "2": "qwen2.5-coder:14b",
        "3": "qwen2.5:7b",
    }

    if choice in model_map:
        model = model_map[choice]
        print(f"\nĐang tải {model}...")
        print("(Mở Task Manager để theo dõi nếu muốn)\n")
        success = qwen.pull_model(model)
        if success:
            print(f"\n✅ Xong! Model {model} sẵn sàng.")
            print("Chạy lại: python orchestrator.py --status")
        else:
            print("\n❌ Tải thất bại. Kiểm tra kết nối internet.")
    else:
        print("Bỏ qua. Chạy lại sau khi có internet.")


# ──────────────────────────────────────────────────────────────
# INTERACTIVE MODE
# ──────────────────────────────────────────────────────────────

def print_resume_brief():
    """In tóm tắt ngữ cảnh khi bắt đầu phiên mới."""
    state = read_session_state()
    lines = state.splitlines()

    # Lấy ngày cập nhật cuối
    updated = next((l for l in lines if "Cập nhật lần cuối" in l), "")
    session_no = next((l for l in lines if "Phiên số" in l), "")

    # Việc đang dở
    todo = [l.strip() for l in lines if "- [ ]" in l]
    done_today = [l.strip() for l in lines if "- [x]" in l]

    print("\n" + "="*55)
    print("  NOVA S3 PRO — RESUME FROM LAST SESSION")
    print("="*55)
    if updated:
        print(f"  {updated.strip('|').strip()}")
    if session_no:
        print(f"  {session_no.strip('|').strip()}")
    print()

    if done_today:
        print(f"  Da hoan thanh ({len(done_today)} tasks):")
        for t in done_today[:4]:
            print(f"    {t}")
    print()

    if todo:
        print(f"  Can lam tiep theo ({len(todo)} tasks):")
        for t in todo[:5]:
            print(f"    {t}")
    else:
        print("  Khong co viec dang do!")
    print("="*55 + "\n")


def interactive_mode():
    """Chế độ chat tương tác với Qwen."""
    model = qwen.find_best_model()
    if not model:
        print("Chua co model. Chay: python orchestrator.py --setup")
        return

    print(f"\n=== NOVA S3 — AI CHAT (model: {model}) ===")
    print("Go lenh cho Qwen. 'exit' thoat. 'status' xem tien do.\n")

    # In resume brief tự động
    print_resume_brief()

    while True:
        try:
            user_input = input("Anh: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nThoát.")
            break

        if not user_input:
            continue
        if user_input.lower() == "exit":
            break
        if user_input.lower() == "status":
            print(read_session_state())
            continue
        if user_input.lower().startswith("action:"):
            action = user_input[7:].strip()
            result = execute_action(action)
            print(f"Kết quả: {result}\n")
            continue

        if user_input.lower().startswith("route:"):
            # Dry-run routing check
            check_task = user_input[6:].strip()
            session_ctx = read_session_state()
            decision = router.route_task(check_task, session_context=session_ctx)
            router.print_routing_decision(decision, check_task)
            continue

        if user_input.lower().startswith("qwen:"):
            # Force Qwen
            response = process_task_smart(user_input[5:].strip(), force="qwen")
        elif user_input.lower().startswith("claude:"):
            # Force Claude
            response = process_task_smart(user_input[7:].strip(), force="claude")
        else:
            # Auto-route
            response = process_task_smart(user_input)

        print(f"\nKết quả: {response}\n")


# ──────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Nova S3 Pro — AI Orchestrator v2 (Smart Routing)"
    )
    parser.add_argument("--task",         type=str, help="Giao task — tự động route đúng AI")
    parser.add_argument("--force-qwen",   action="store_true", help="Ép Qwen xử lý task")
    parser.add_argument("--force-claude", action="store_true", help="Ép Claude xử lý (không gọi Qwen)")
    parser.add_argument("--route",        type=str, help="Dry-run: xem routing decision cho task")
    parser.add_argument("--action",       type=str, help="Thực thi action: build|flash|open_vscode|scan_ecu|analyze_ecu")
    parser.add_argument("--status",       action="store_true", help="Xem SESSION_STATE hien tai")
    parser.add_argument("--log",          action="store_true", help="Xem log phien hom nay")
    parser.add_argument("--setup",        action="store_true", help="Cai dat lan dau (pull Qwen model)")
    args = parser.parse_args()

    # Xác định force override
    force_override = None
    if args.force_qwen:
        force_override = "qwen"
    elif args.force_claude:
        force_override = "claude"

    # Luôn kiểm tra Ollama trước — trừ --status và --log không cần Qwen
    if not (args.status or args.log):
        ollama_ok = ensure_ollama()
        if ollama_ok:
            models = []
            try:
                import qwen_client as qwen
                models = qwen.get_available_models()
            except Exception:
                pass
            status_icon = "OK" if models else "no model"
            print(f"[Ollama] {status_icon} | Model: {', '.join(models) if models else 'chua co — chay --setup'}")
        else:
            print("[Ollama] Khong the ket noi. Kiem tra lai Ollama app.")

    if args.setup:
        run_setup()

    elif args.status:
        print(read_session_state())

    elif args.log:
        from datetime import date
        today = date.today().strftime("%Y-%m-%d")
        log_file = SESSION_DIR / f"{today}_session.md"
        if log_file.exists():
            print(log_file.read_text(encoding="utf-8"))
        else:
            print(f"Chưa có log hôm nay ({today})")
        if PROGRESS_FILE.exists():
            print("\n=== PROGRESS LOG (50 dòng cuối) ===")
            lines = PROGRESS_FILE.read_text(encoding="utf-8").splitlines()
            print("\n".join(lines[-50:]))

    elif args.route:
        # Dry-run: chỉ xem routing decision
        session_ctx = read_session_state()
        decision = router.route_task(args.route, session_context=session_ctx)
        router.print_routing_decision(decision, args.route)
        if decision.qwen_prompt:
            print("\n--- Qwen Prompt Preview ---")
            print(decision.qwen_prompt[:500] + "...")

    elif args.task:
        result = process_task_smart(args.task, force=force_override)
        print("\n" + "="*60)
        print(result)
        print("="*60)

    elif args.action:
        result = execute_action(args.action)
        print(f"Kết quả: {result}")

    else:
        interactive_mode()


if __name__ == "__main__":
    main()
