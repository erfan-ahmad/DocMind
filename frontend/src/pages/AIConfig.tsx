import { useEffect, useState } from "react";
import client from "../api/client";
import type { UserAIConfig, UserAIConfigPayload } from "../types";

const DEFAULT_BASE_URL = "https://openrouter.ai/api/v1";
const DEFAULT_MODEL = "openrouter/free";

export default function AIConfig() {
  const [config, setConfig] = useState<UserAIConfig | null>(null);
  const [hasCustom, setHasCustom] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [form, setForm] = useState<UserAIConfigPayload>({
    api_key: "",
    base_url: DEFAULT_BASE_URL,
    model_name: DEFAULT_MODEL,
    top_k: 5,
  });

  // ─── Load current config ───────────────────────────────────────────────────
  useEffect(() => {
    setLoading(true);
    client
      .get<{ has_custom_api: boolean; config: UserAIConfig | null }>(
        "/ai-config/"
      )
      .then((res) => {
        setHasCustom(res.data.has_custom_api);
        if (res.data.config) {
          setConfig(res.data.config);
          setForm((prev) => ({
            ...prev,
            base_url: res.data.config!.base_url,
            model_name: res.data.config!.model_name,
            top_k: res.data.config!.top_k ?? 5,
          }));
        }
      })
      .catch(() => setError("خطا در دریافت تنظیمات"))
      .finally(() => setLoading(false));
  }, []);

  // ─── Save ──────────────────────────────────────────────────────────────────
  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (!hasCustom && !form.api_key?.trim()) {
      setError("کلید API برای ثبت اولیه الزامی است.");
      return;
    }

    setSaving(true);
    try {
      const payload: UserAIConfigPayload = {
        base_url: form.base_url,
        model_name: form.model_name,
        top_k: Number(form.top_k) || 5,
      };
      if (form.api_key?.trim()) {
        payload.api_key = form.api_key.trim();
      }

      const res = await client.put<{
        message: string;
        config: UserAIConfig;
      }>("/ai-config/", payload);
      setConfig(res.data.config);
      setHasCustom(true);
      setSuccess(res.data.message);
      setForm((prev) => ({ ...prev, api_key: "" })); // پاک کردن کلید از فرم
    } catch (err: unknown) {
      const anyErr = err as { response?: { data?: Record<string, string[]> } };
      const data = anyErr?.response?.data;
      if (data) {
        const msgs = Object.values(data).flat().join(" — ");
        setError(msgs);
      } else {
        setError("خطا در ذخیره تنظیمات.");
      }
    } finally {
      setSaving(false);
    }
  };

  // ─── Delete ────────────────────────────────────────────────────────────────
  const handleDelete = async () => {
    if (!confirm("آیا مطمئنید؟ تنظیمات API شخصی حذف می‌شود و سیستم از API پیش‌فرض استفاده خواهد کرد."))
      return;

    setDeleting(true);
    setError(null);
    setSuccess(null);
    try {
      const res = await client.delete<{ message: string }>("/ai-config/");
      setConfig(null);
      setHasCustom(false);
      setForm({ api_key: "", base_url: DEFAULT_BASE_URL, model_name: DEFAULT_MODEL, top_k: 5 });
      setSuccess(res.data.message);
    } catch {
      setError("خطا در حذف تنظیمات.");
    } finally {
      setDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center py-24 text-slate-500">
        در حال بارگذاری...
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-800">تنظیمات API هوش مصنوعی</h1>
        <p className="text-sm text-slate-500 mt-1">
          می‌توانید از API شخصی خود (OpenAI، Groq، OpenRouter و غیره) استفاده کنید.
          در صورت عدم تنظیم، از API پیش‌فرض سیستم استفاده می‌شود.
        </p>
      </div>

      {/* Status Badge */}
      <div
        className={`flex items-center gap-2 px-4 py-3 rounded-xl border text-sm font-medium ${
          hasCustom
            ? "bg-emerald-50 border-emerald-200 text-emerald-700"
            : "bg-amber-50 border-amber-200 text-amber-700"
        }`}
      >
        <span
          className={`w-2 h-2 rounded-full ${
            hasCustom ? "bg-emerald-500" : "bg-amber-400"
          }`}
        />
        {hasCustom
          ? `API شخصی فعال — مدل: ${config?.model_name}`
          : "در حال استفاده از API پیش‌فرض سیستم"}
      </div>

      {/* Alert messages */}
      {error && (
        <div className="px-4 py-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-sm">
          {error}
        </div>
      )}
      {success && (
        <div className="px-4 py-3 bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-xl text-sm">
          {success}
        </div>
      )}

      {/* Form */}
      <form
        onSubmit={handleSave}
        className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5"
      >
        <h2 className="font-semibold text-slate-700">
          {hasCustom ? "ویرایش تنظیمات" : "ثبت API شخصی"}
        </h2>

        {/* API Key */}
        <div className="space-y-1">
          <label className="block text-sm font-medium text-slate-700">
            کلید API
            <span className="text-rose-500 mr-1">*</span>
          </label>
          <input
            type="password"
            value={form.api_key}
            onChange={(e) => setForm((p) => ({ ...p, api_key: e.target.value }))}
            placeholder={hasCustom ? "برای تغییر کلید، مقدار جدید وارد کنید" : "sk-..."}
            className="w-full px-4 py-2.5 border border-slate-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          />
          {hasCustom && (
            <p className="text-xs text-slate-400">
              کلید قبلی فعال است. برای تغییر، کلید جدید وارد کنید.
            </p>
          )}
        </div>

        {/* Base URL */}
        <div className="space-y-1">
          <label className="block text-sm font-medium text-slate-700">
            آدرس API (Base URL)
          </label>
          <input
            type="url"
            value={form.base_url}
            onChange={(e) => setForm((p) => ({ ...p, base_url: e.target.value }))}
            className="w-full px-4 py-2.5 border border-slate-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          />
          <p className="text-xs text-slate-400">
            مثال: https://api.openai.com/v1 | https://api.groq.com/openai/v1
          </p>
        </div>

        {/* Model Name */}
        <div className="space-y-1">
          <label className="block text-sm font-medium text-slate-700">
            نام مدل
          </label>
          <input
            type="text"
            value={form.model_name}
            onChange={(e) => setForm((p) => ({ ...p, model_name: e.target.value }))}
            placeholder="gpt-4o | llama-3-8b-instruct | ..."
            className="w-full px-4 py-2.5 border border-slate-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          />
          <p className="text-xs text-slate-400">
            مثال: gpt-4o، gpt-3.5-turbo، llama-3-8b-instruct، openrouter/free
          </p>
        </div>

        {/* Quick presets */}
        <div className="space-y-1">
          <p className="text-xs font-medium text-slate-500">پیش‌تنظیمات سریع:</p>
          <div className="flex flex-wrap gap-2">
            {[
              { label: "OpenRouter (رایگان)", url: "https://openrouter.ai/api/v1", model: "openrouter/free" },
              { label: "OpenAI GPT-4o", url: "https://api.openai.com/v1", model: "gpt-4o" },
              { label: "Groq Llama3", url: "https://api.groq.com/openai/v1", model: "llama3-8b-8192" },
            ].map((preset) => (
              <button
                key={preset.label}
                type="button"
                onClick={() =>
                  setForm((p) => ({
                    ...p,
                    base_url: preset.url,
                    model_name: preset.model,
                  }))
                }
                className="px-3 py-1.5 text-xs border border-slate-200 rounded-lg hover:bg-indigo-50 hover:border-indigo-300 hover:text-indigo-700 transition-colors"
              >
                {preset.label}
              </button>
            ))}
          </div>
        </div>

        {/* Top-K Ranking Selection */}
        <div className="space-y-2 pt-2 border-t border-slate-100">
          <div className="flex items-center justify-between">
            <label className="block text-sm font-medium text-slate-700">
              تعداد پیش‌فرض رنکینگ‌های برتر (Top-K)
            </label>
            <span className="px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 font-bold text-xs border border-indigo-100">
              {form.top_k || 5} رتبه برتر
            </span>
          </div>
          <div className="flex items-center gap-3">
            <input
              type="range"
              min={1}
              max={20}
              step={1}
              value={form.top_k || 5}
              onChange={(e) => setForm((p) => ({ ...p, top_k: Number(e.target.value) }))}
              className="w-full accent-indigo-600 cursor-pointer"
            />
            <input
              type="number"
              min={1}
              max={20}
              value={form.top_k || 5}
              onChange={(e) => {
                const val = Math.min(20, Math.max(1, Number(e.target.value) || 1));
                setForm((p) => ({ ...p, top_k: val }));
              }}
              className="w-16 px-2.5 py-1.5 border border-slate-300 rounded-lg text-center text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            تعداد بخش‌هایی که پس از جستجوی معنایی از اسناد استخراج شده و به مدل ارسال می‌شوند. برای پاسخ‌گویی دقیق‌تر به <span className="text-indigo-600 font-medium">سؤالات مفهومی و مقایسه‌ای</span>، مقادیر بالاتر (مثلاً ۸ تا ۱۵ رتبه) توصیه می‌شود.
          </p>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-between pt-2 border-t border-slate-100">
          <button
            type="submit"
            disabled={saving}
            className="px-5 py-2 bg-indigo-600 text-white text-sm font-medium rounded-xl hover:bg-indigo-700 disabled:opacity-60 transition-colors"
          >
            {saving ? "در حال ذخیره..." : hasCustom ? "ذخیره تغییرات" : "ثبت API"}
          </button>

          {hasCustom && (
            <button
              type="button"
              onClick={handleDelete}
              disabled={deleting}
              className="px-4 py-2 text-sm text-rose-600 hover:bg-rose-50 rounded-xl border border-transparent hover:border-rose-200 disabled:opacity-60 transition-colors"
            >
              {deleting ? "در حال حذف..." : "حذف و بازگشت به پیش‌فرض"}
            </button>
          )}
        </div>
      </form>

      {/* Info box */}
      <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-xs text-slate-500 space-y-1">
        <p className="font-medium text-slate-600">نکات مهم:</p>
        <ul className="list-disc list-inside space-y-0.5 pr-1">
          <li>کلید API شما رمزنگاری‌شده ذخیره می‌شود و قابل مشاهده مجدد نیست.</li>
          <li>هر کاربر تنظیمات مستقل خود را دارد.</li>
          <li>پس از حذف، بلافاصله از API پیش‌فرض سیستم استفاده می‌شود.</li>
          <li>سرویس باید با OpenAI SDK سازگار باشد (OpenAI-compatible API).</li>
        </ul>
      </div>
    </div>
  );
}
