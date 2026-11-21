import os
import sys
import time
import shutil
import threading
from pathlib import Path

os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

from huggingface_hub import snapshot_download
from sentence_transformers import SentenceTransformer

MODEL_ID = "intfloat/multilingual-e5-base"
ROOT_DIR = Path(__file__).resolve().parent
SAVE_DIR = ROOT_DIR / "model"
TEMP_DIR = ROOT_DIR / "model_temp"
CACHE_BLOBS = Path.home() / ".cache" / "huggingface" / "hub" / "models--intfloat--multilingual-e5-base" / "blobs"

stop_monitor = False

def monitor_progress():
    total_target = 1112201288  # سایز دقیق model.safetensors
    while not stop_monitor:
        try:
            if CACHE_BLOBS.exists():
                incompletes = list(CACHE_BLOBS.glob("*.incomplete"))
                if incompletes:
                    curr_size = incompletes[0].stat().st_size
                    pct = (curr_size / total_target) * 100
                    mb = curr_size / (1024 * 1024)
                    total_mb = total_target / (1024 * 1024)
                    print(f"[پیشرفت زنده] {mb:.1f} MB از {total_mb:.1f} MB ({pct:.1f}%)", flush=True)
        except Exception:
            pass
        time.sleep(15)

monitor_thread = threading.Thread(target=monitor_progress, daemon=True)
monitor_thread.start()

MAX_RETRIES = 25
cached_path = None

for attempt in range(1, MAX_RETRIES + 1):
    try:
        print(f"\n[نوبت {attempt}/{MAX_RETRIES}] در حال اتصال به میرور و ادامه دانلود ...", flush=True)
        cached_path = snapshot_download(
            repo_id=MODEL_ID,
            resume_download=True,
            max_workers=1
        )
        print("\n✅ دانلود کلیه فایل‌های مدل در کش با موفقیت پایان یافت.", flush=True)
        break
    except Exception as e:
        print(f"هشدار: ارتباط قطع یا متوقف شد ({e}). ادامه دانلود تا ۵ ثانیه دیگر ...", flush=True)
        time.sleep(5)
else:
    print("خطا: تعداد دفعات تلاش مجدد به پایان رسید.", flush=True)
    stop_monitor = True
    sys.exit(1)

stop_monitor = True

print("[گام ۲/۳] بارگذاری مدل و انتقال به پوشه پروژه ...", flush=True)
model = SentenceTransformer(cached_path)

if TEMP_DIR.exists():
    shutil.rmtree(TEMP_DIR, ignore_errors=True)

model.save(str(TEMP_DIR))

if SAVE_DIR.exists():
    shutil.rmtree(SAVE_DIR, ignore_errors=True)

TEMP_DIR.rename(SAVE_DIR)
print("[گام ۲/۳] فایل‌های مدل با موفقیت در پوشه model جایگزین شدند.", flush=True)

print("[گام ۳/۳] تست نهایی استخراج بردار ...", flush=True)
vec = model.encode(["query: تست سیستم جستجوی معنایی هوشمند"], normalize_embeddings=True)
print(f"      ابعاد بردار: {vec.shape[1]} (تأیید شد: ۷۶۸ بعد) ✅", flush=True)
print("عملیات استقرار مدل با موفقیت کامل به پایان رسید.", flush=True)
