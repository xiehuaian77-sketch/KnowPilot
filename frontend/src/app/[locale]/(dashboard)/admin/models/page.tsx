"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";

import { LoadingState } from "@/components/states";
import { Button, Input, Label } from "@/components/ui";
import { apiClient, ApiError } from "@/lib/api-client";

interface ModelConfig {
  base_url: string;
  ai_model: string;
  temperature: number;
  available_models: string[];
  embedding_model: string;
  embedding_dim: number;
  web_search_enabled: boolean;
  tavily_configured: boolean;
  restart_required_for: string[];
}

export default function AdminModelsPage() {
  const [config, setConfig] = useState<ModelConfig | null>(null);
  const [modelsText, setModelsText] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    apiClient
      .get<ModelConfig>("/admin/model-config")
      .then((data) => {
        setConfig(data);
        setModelsText((data.available_models ?? []).join("\n"));
      })
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "无法加载模型配置");
      });
  }, []);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!config) return;
    setSaving(true);
    try {
      const saved = await apiClient.patch<ModelConfig>("/admin/model-config", {
        base_url: config.base_url,
        ai_model: config.ai_model,
        temperature: Number(config.temperature),
        embedding_model: config.embedding_model,
        embedding_dim: Number(config.embedding_dim),
        web_search_enabled: config.web_search_enabled,
        available_models: modelsText
          .split("\n")
          .map((line) => line.trim())
          .filter(Boolean),
      });
      setConfig(saved);
      toast.success("已保存。修改嵌入模型后需要重启后端。");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "保存失败");
    } finally {
      setSaving(false);
    }
  }

  if (error) {
    return <p className="text-destructive text-sm">{error}</p>;
  }
  if (!config) {
    return <LoadingState variant="skeleton-list" rows={4} />;
  }

  return (
    <form onSubmit={onSubmit} className="max-w-xl space-y-5">
      <div>
        <h2 className="text-lg font-semibold">模型配置</h2>
        <p className="text-foreground/60 text-sm">
          可指向 OpenAI 或 Ollama、vLLM 等兼容接口。API 密钥只放在环境变量里，这里不会保存。
          {config.tavily_configured ? " 已检测到 Tavily 密钥。" : " 未配置 Tavily，可选 DuckDuckGo 搜索。"}
        </p>
      </div>

      <Field label="接口地址" htmlFor="base_url">
        <Input
          id="base_url"
          value={config.base_url}
          onChange={(e) => setConfig({ ...config, base_url: e.target.value })}
          placeholder="http://localhost:11434/v1"
        />
      </Field>
      <Field label="对话模型" htmlFor="ai_model">
        <Input
          id="ai_model"
          value={config.ai_model}
          onChange={(e) => setConfig({ ...config, ai_model: e.target.value })}
          placeholder="qwen2.5"
        />
      </Field>
      <Field label="温度" htmlFor="temperature">
        <Input
          id="temperature"
          type="number"
          min={0}
          max={2}
          step={0.1}
          value={config.temperature}
          onChange={(e) => setConfig({ ...config, temperature: Number(e.target.value) })}
        />
      </Field>
      <Field label="可选模型（每行一个）" htmlFor="available_models">
        <textarea
          id="available_models"
          value={modelsText}
          onChange={(e) => setModelsText(e.target.value)}
          className="border-input min-h-24 w-full rounded-md border bg-transparent px-3 py-2 text-sm"
        />
      </Field>
      <Field label="嵌入模型" htmlFor="embedding_model">
        <Input
          id="embedding_model"
          value={config.embedding_model}
          onChange={(e) => setConfig({ ...config, embedding_model: e.target.value })}
          placeholder="nomic-embed-text"
        />
      </Field>
      <Field label="嵌入维度" htmlFor="embedding_dim">
        <Input
          id="embedding_dim"
          type="number"
          min={1}
          value={config.embedding_dim}
          onChange={(e) => setConfig({ ...config, embedding_dim: Number(e.target.value) })}
        />
      </Field>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={config.web_search_enabled}
          onChange={(e) => setConfig({ ...config, web_search_enabled: e.target.checked })}
        />
        启用无密钥的 DuckDuckGo 网页搜索（未设置 Tavily 时生效）
      </label>
      <Button type="submit" disabled={saving}>
        {saving ? "保存中…" : "保存"}
      </Button>
    </form>
  );
}

function Field({
  label,
  htmlFor,
  children,
}: {
  label: string;
  htmlFor: string;
  children: React.ReactNode;
}) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={htmlFor}>{label}</Label>
      {children}
    </div>
  );
}
