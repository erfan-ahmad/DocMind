import os
import logging
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

logger = logging.getLogger(__name__)

# کلاینت پیش‌فرض سیستم (Singleton — فقط یک بار ساخته می‌شود)
_default_client = None


def _get_default_client() -> OpenAI:
    """کلاینت پیش‌فرض سیستم با کلید تعریف‌شده در .env"""
    global _default_client
    if _default_client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY تعریف نشده است و کاربر هم API شخصی ندارد.")
        _default_client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
        )
    return _default_client


def _get_user_client(user_config) -> tuple:
    """
    کلاینت اختصاصی کاربر را بر اساس تنظیمات ذخیره‌شده‌اش می‌سازد.
    Returns: (client, model_name)
    """
    client = OpenAI(
        api_key=user_config.api_key,
        base_url=user_config.base_url,
    )
    return client, user_config.model_name


def get_client_for_user(user=None) -> tuple:
    """
    منطق Fallback:
    - اگر کاربر UserAIConfig داشت → از API شخصی کاربر استفاده می‌شود
    - در غیر این صورت → از API پیش‌فرض سیستم استفاده می‌شود

    Returns: (client, model_name)
    """
    if user is not None and user.is_authenticated:
        try:
            config = user.ai_config  # OneToOneField reverse accessor
            logger.info("کاربر %s از API شخصی خود استفاده می‌کند (مدل: %s)", user.username, config.model_name)
            return _get_user_client(config)
        except Exception:
            # کاربر ai_config ندارد → Fallback
            logger.info("کاربر %s API شخصی ندارد، از API پیش‌فرض سیستم استفاده می‌شود.", user.username if user else "ناشناس")

    return _get_default_client(), "openrouter/free"


def generate(prompt, user=None):
    """
    پاسخ را با LLM مناسب (شخصی یا پیش‌فرض) تولید می‌کند.
    """
    client, model_name = get_client_for_user(user)
    completion = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "system",
                "content": (
                    "تو یک دستیار حقوقی هستی. فقط بر اساس context داده‌شده جواب بده. "
                    "اگر جواب در context نبود، بگو «در اسناد موجود پاسخی یافت نشد». "
                    "هیچ اطلاعاتی از خودت اضافه نکن."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
    )
    return completion.choices[0].message.content


def build_prompt(query, chunks):
    context = "\n\n".join([c.text for c in chunks])
    return f"""بر اساس اسناد زیر به سؤال پاسخ بده.

سؤال: {query}

اسناد:
{context}

پاسخ:"""