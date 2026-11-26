from rest_framework import viewsets, permissions, parsers, filters
from rest_framework.views import APIView

from .services.document_processor import DocumentProcessor
from django_filters.rest_framework import DjangoFilterBackend
from .serializers import CategorySerilizer, DocumentSerializer, UserAIConfigSerializer
from .models import Category, Document, UserAIConfig
from .paginations import DocumentPagination
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status

from .serializers import AskSerializer
from .services.retriever import retrieve
from .services.llm import generate, build_prompt
from django.contrib.auth import get_user_model
User = get_user_model()


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerilizer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter, DjangoFilterBackend]
    filter_fields = ('category', 'status')
    search_fields = ['title', 'description']
    pagination_class = DocumentPagination

    def get_queryset(self):
        return Category.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = (parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser)

    def get_queryset(self):
        return Document.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        document = serializer.save(owner=self.request.user)
        try:
            DocumentProcessor(document).process()
        except Exception:
            pass
        document.refresh_from_db()


class AskView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AskSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        query = serializer.validated_data["query"]
        user_top_k = 5
        if request.user.is_authenticated:
            try:
                user_top_k = request.user.ai_config.top_k
            except Exception:
                pass
        k = serializer.validated_data.get("k") or user_top_k

        results = retrieve(query, user=request.user, k=k)
        if not results:
            return Response(
                {"query": query, "answer": "در اسناد موجود پاسخی یافت نشد.", "sources": [], "k": k},
                status=status.HTTP_200_OK,
            )

        chunks = [r["chunk"] for r in results]
        prompt = build_prompt(query, chunks)
        # کاربر جاری پاس داده می‌شود تا منطق Fallback در llm.py اجرا شود
        answer = generate(prompt, user=request.user)

        sources = [
            {
                "rank": idx + 1,
                "document_id": r["chunk"].document_id,
                "document_title": r["chunk"].document.title,
                "chunk_index": r["chunk"].index,
                "score": r["score"],
                "text": r["chunk"].text,
            }
            for idx, r in enumerate(results)
        ]

        return Response(
            {"query": query, "answer": answer, "sources": sources, "k": k},
            status=status.HTTP_200_OK,
        )


class UserAIConfigView(APIView):
    """
    GET  /api/ai-config/  → مشاهده تنظیمات فعلی (بدون نمایش کلید)
    PUT  /api/ai-config/  → ثبت یا ویرایش تنظیمات API شخصی
    DELETE /api/ai-config/ → حذف تنظیمات (بازگشت به API پیش‌فرض سیستم)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            config = request.user.ai_config
            serializer = UserAIConfigSerializer(config)
            return Response({
                "has_custom_api": bool(config.api_key),
                "config": serializer.data
            })
        except UserAIConfig.DoesNotExist:
            return Response({
                "has_custom_api": False,
                "config": {
                    "base_url": "https://openrouter.ai/api/v1",
                    "model_name": "openrouter/free",
                    "top_k": 5,
                    "has_api_key": False
                },
                "message": "شما API شخصی تنظیم نکرده‌اید. از API پیش‌فرض سیستم استفاده می‌شود."
            })

    def put(self, request):
        try:
            config = request.user.ai_config
            # ویرایش رکورد موجود
            serializer = UserAIConfigSerializer(config, data=request.data, partial=True)
        except UserAIConfig.DoesNotExist:
            # ساخت رکورد جدید
            serializer = UserAIConfigSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response({
                "message": "تنظیمات هوش مصنوعی با موفقیت ذخیره شد.",
                "config": serializer.data
            }, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request):
        try:
            request.user.ai_config.delete()
            return Response({
                "message": "تنظیمات API حذف شد. از این پس از API پیش‌فرض سیستم استفاده می‌شود."
            }, status=status.HTTP_200_OK)
        except UserAIConfig.DoesNotExist:
            return Response({
                "message": "تنظیمات API شخصی وجود ندارد."
            }, status=status.HTTP_404_NOT_FOUND)