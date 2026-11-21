import os
import shutil
import sys
import time
from pathlib import Path

# تنظیم میرور پرسرعت و حذف هشدارهای سیم‌لینک ویندوز
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

from sentence_transformers import SentenceTransformer

MODEL_ID = "intfloat/multilingual-e5-base"
ROOT_DIR = Path(__file__).resolve().parent
SAVE_DIR = ROOT_DIR / "model"
TEMP_DIR = ROOT_DIR / "model_base_temp"
BACKUP_DIR = ROOT_DIR / "model_backup"

print(f"[1/3] شروع دانلود و لود مدل بهینه {MODEL_ID} از میرور ...", flush=True)
start_time = time.time()

try:
    model = SentenceTransformer(MODEL_ID)
    elapsed = time.time() - start_time
    print(f"[1/3] دانلود و بارگذاری موفق در مدت {elapsed:.1f} ثانیه انجام شد.", flush=True)

    print(f"[2/3] ذخیره فایل‌ها در پوشه موقت {TEMP_DIR} ...", flush=True)
    if TEMP_DIR.exists():
        shutil.rmtree(TEMP_DIR, ignore_errors=True)

    model.save(str(TEMP_DIR))

    # جایگزینی امن با پوشه نهایی model
    if SAVE_DIR.exists():
        if BACKUP_DIR.exists():
            shutil.rmtree(BACKUP_DIR, ignore_errors=True)
        try:
            SAVE_DIR.rename(BACKUP_DIR)
        except Exception as e:
            print(f"نکته در تغییر نام پوشه فعلی: {e}", flush=True)
            shutil.rmtree(SAVE_DIR, ignore_errors=True)

    TEMP_DIR.rename(SAVE_DIR)

    # پاک‌سازی بکاپ
    if BACKUP_DIR.exists():
        shutil.rmtree(BACKUP_DIR, ignore_errors=True)

    print("[2/3] ذخیره‌سازی مدل در پوشه model با موفقیت تکمیل شد.", flush=True)

    print("[3/3] اجرای تست نهایی و سنجش ابعاد وکتور ...", flush=True)
    test_vec = model.encode(["query: تست سیستم جستجوی معنایی هوشمند"], normalize_embeddings=True)
    dim = test_vec.shape[1]
    print(f"      ابعاد وکتور تولیدی: {dim} (استاندارد e5-base: 768) ✅", flush=True)
    print("پایان: مدل intfloat/multilingual-e5-base با موفقیت مستقر شد.", flush=True)

except Exception as ex:
    print(f"خطا در مراحل استقرار مدل: {ex}", flush=True)
    sys.exit(1)
