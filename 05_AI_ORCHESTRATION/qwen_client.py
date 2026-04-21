"""
Qwen Client — Giao tiếp với Qwen qua Ollama local API
Nova S3 Pro | 05_AI_ORCHESTRATION
"""
import requests
import json
import sys
import subprocess
import time

OLLAMA_BASE = "http://localhost:11434"
PREFERRED_MODELS = [
    "qwen2.5-coder:7b",
    "qwen2.5-coder:14b",
    "qwen2.5:7b",
    "qwen2.5:14b",
    "qwen2:7b",
    "codellama:7b",   # fallback nếu không có Qwen
]


def get_available_models():
    """Lấy danh sách model đã cài trong Ollama."""
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=5)
        data = r.json()
        return [m["name"] for m in data.get("models", [])]
    except Exception:
        return []


def find_best_model():
    """Chọn model tốt nhất có sẵn."""
    available = get_available_models()
    if not available:
        return None
    for preferred in PREFERRED_MODELS:
        for avail in available:
            if preferred.split(":")[0] in avail:
                return avail
    return available[0] if available else None


def pull_model(model_name: str, silent=False):
    """Pull model từ Ollama registry."""
    if not silent:
        print(f"[Qwen] Đang tải model: {model_name} ...")
        print("[Qwen] Có thể mất 5-15 phút tùy internet. Vui lòng chờ...")
    try:
        r = requests.post(
            f"{OLLAMA_BASE}/api/pull",
            json={"name": model_name, "stream": True},
            stream=True,
            timeout=1800,
        )
        last_status = ""
        for line in r.iter_lines():
            if line:
                data = json.loads(line)
                status = data.get("status", "")
                if status != last_status and not silent:
                    print(f"  → {status}")
                    last_status = status
                if data.get("status") == "success":
                    print(f"[Qwen] ✅ Đã tải xong: {model_name}")
                    return True
        return True
    except Exception as e:
        print(f"[Qwen] ❌ Lỗi tải model: {e}")
        return False


def ensure_model_available():
    """Đảm bảo có ít nhất 1 model. Tự pull nếu chưa có."""
    model = find_best_model()
    if model:
        return model

    print("[Qwen] Chưa có model nào trong Ollama.")
    print("[Qwen] Tự động tải qwen2.5-coder:7b (~4.7GB)...")
    print("[Qwen] Gõ 'n' để bỏ qua, Enter để tiếp tục: ", end="")

    try:
        choice = input().strip().lower()
    except (EOFError, KeyboardInterrupt):
        choice = "y"

    if choice == "n":
        print("[Qwen] Bỏ qua. Sẽ dùng chế độ Claude-only.")
        return None

    if pull_model("qwen2.5-coder:7b"):
        return "qwen2.5-coder:7b"
    return None


def ask_qwen(prompt: str, system_prompt: str = None, model: str = None,
             temperature: float = 0.3, max_tokens: int = 4096) -> str:
    """
    Gửi prompt cho Qwen, trả về response text.

    Args:
        prompt: Nội dung câu hỏi / task
        system_prompt: Hướng dẫn vai trò cho Qwen
        model: Tên model (None = tự chọn)
        temperature: 0.0-1.0 (thấp = ổn định hơn)
        max_tokens: Giới hạn độ dài response
    """
    if model is None:
        model = find_best_model()

    if model is None:
        return "[ERROR] Không có model nào trong Ollama. Chạy setup_qwen.bat trước."

    if system_prompt is None:
        system_prompt = """Bạn là Qwen — AI kỹ thuật chuyên về firmware ESP32, C++, và ECU diagnostics.
Dự án: Nova S3 Pro — thiết bị chẩn đoán ECU xe máy (Honda/Yamaha/Suzuki/Harley).
Hardware: ESP32-S3 WROOM-1 N8R16, ESP-IDF v5.x, FreeRTOS.
Trả lời ngắn gọn, chính xác, code phải compile được ngay."""

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        },
        "stream": False,
    }

    try:
        print(f"[Qwen] Đang xử lý với model: {model}...")
        r = requests.post(
            f"{OLLAMA_BASE}/api/chat",
            json=payload,
            timeout=300,
        )
        r.raise_for_status()
        data = r.json()
        return data["message"]["content"]
    except requests.exceptions.Timeout:
        return "[ERROR] Qwen timeout. Model có thể đang khởi động lần đầu, thử lại."
    except Exception as e:
        return f"[ERROR] Qwen lỗi: {e}"


def ask_qwen_code(task_description: str, context_files: list = None) -> dict:
    """
    Yêu cầu Qwen sinh code cho 1 task cụ thể.
    Trả về dict: {code, explanation, files_to_create}
    """
    context = ""
    if context_files:
        for f in context_files:
            try:
                with open(f, "r", encoding="utf-8", errors="ignore") as fh:
                    content = fh.read()[:3000]  # Giới hạn 3000 ký tự/file
                context += f"\n\n=== File: {f} ===\n{content}"
            except Exception:
                pass

    prompt = f"""Task: {task_description}

{f'Context từ các file:{context}' if context else ''}

Yêu cầu:
1. Viết code C++/Python hoàn chỉnh, compile được ngay
2. Ghi rõ file nào cần tạo/sửa
3. Giải thích ngắn gọn logic chính
4. Format: trả về JSON với keys: "files" (list of {{name, content}}), "explanation"

Chỉ trả về JSON, không thêm text ngoài JSON."""

    response = ask_qwen(prompt, temperature=0.1)

    # Parse JSON nếu có
    try:
        # Tìm JSON trong response
        start = response.find("{")
        end = response.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(response[start:end])
    except Exception:
        pass

    # Nếu không parse được, trả về raw
    return {"raw_response": response, "files": [], "explanation": response}


if __name__ == "__main__":
    # Test kết nối
    models = get_available_models()
    if models:
        print(f"✅ Ollama sẵn sàng. Models: {', '.join(models)}")
    else:
        print("⚠️  Ollama chạy nhưng chưa có model.")
        ensure_model_available()
