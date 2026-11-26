from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Document(models.Model):

    class Status(models.TextChoices):
        UPLOADED = "UPLOADED", "Uploaded"
        PROCESSING = "PROCESSING", "Processing"
        PROCESSED = "PROCESSED", "Processed"
        INDEXED = "INDEXED", "Indexed"
        FAILED = "FAILED", "Failed"

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE
    )

    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    file = models.FileField(
        upload_to="documents/%Y/%m/%d"
    )

    file_name = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField()
    mime_type = models.CharField(max_length=100)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPLOADED
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    extracted_text = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, default='')

    def __str__(self):
        return self.title








class chunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE,related_name='chunks')
    text = models.TextField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    index = models.PositiveIntegerField()
    embedding= models.JSONField(null=True)
    class Meta:
        ordering = ['index']
        unique_together = (('document', 'index'),)


class UserAIConfig(models.Model):
    """
    تنظیمات API هوش مصنوعی اختصاصی هر کاربر.
    اگر کاربر این رکورد را نداشت، سیستم از API پیش‌فرض استفاده می‌کند.
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='ai_config'
    )
    api_key = models.CharField(max_length=500)
    base_url = models.URLField(
        max_length=500,
        default='https://openrouter.ai/api/v1',
        help_text='آدرس پایه API (مثلاً https://api.openai.com/v1)'
    )
    model_name = models.CharField(
        max_length=200,
        default='openrouter/free',
        help_text='نام مدل (مثلاً gpt-4o یا llama-3-8b-instruct)'
    )
    top_k = models.PositiveSmallIntegerField(
        default=5,
        help_text='تعداد تکه‌های بازیابی‌شده برتر (Top-K Ranking)'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"AI Config for {self.user.username}"