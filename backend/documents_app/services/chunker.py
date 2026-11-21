from langchain_text_splitters import RecursiveCharacterTextSplitter


class Chunker:
    """
    تقسیم‌بندی متن برای مدل intfloat/multilingual-e5-large

    تنظیمات:
    - chunk_size=900:    هر chunk تقریباً ۲۰۰–۳۰۰ توکن → زیر سقف ۵۱۲ توکن مدل
    - chunk_overlap=150: همپوشانی کافی برای حفظ context مرزی بین chunk‌ها
    - separators: اولویت‌بندی برای متون فارسی/عربی/انگلیسی
    """

    def __init__(self, text):
        self.text = text
        self.chunker = RecursiveCharacterTextSplitter(
            chunk_size=900,
            chunk_overlap=150,
            separators=["\n\n", "\n", "۔", ".", "؟", "!", "،", "؛", " ", ""],
        )

    def chunking(self):
        return self.chunker.split_text(self.text)