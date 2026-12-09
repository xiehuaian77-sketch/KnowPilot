"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { LoadingState } from "@/components/states";
import { Button, Input, Label } from "@/components/ui";
import { apiClient, ApiError } from "@/lib/api-client";

interface KnowledgeBase {
  id: string;
  name: string;
  description: string | null;
  collection_name: string;
  document_count: number;
}

export default function AdminKnowledgePage() {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const query = useQuery({
    queryKey: ["admin", "knowledge-bases"],
    queryFn: () => apiClient.get<{ items: KnowledgeBase[] }>("/v1/knowledge-bases"),
  });

  const create = useMutation({
    mutationFn: () =>
      apiClient.post<KnowledgeBase>("/v1/knowledge-bases", {
        name,
        description: description || null,
      }),
    onSuccess: () => {
      setName("");
      setDescription("");
      queryClient.invalidateQueries({ queryKey: ["admin", "knowledge-bases"] });
    },
  });

  const remove = useMutation({
    mutationFn: (id: string) => apiClient.delete(`/v1/knowledge-bases/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "knowledge-bases"] }),
  });

  async function upload(id: string, file: File) {
    const body = new FormData();
    body.append("file", file);
    const response = await fetch(`/api/v1/knowledge-bases/${id}/documents`, {
      method: "POST",
      body,
    });
    if (!response.ok) {
      const detail = await response.json().catch(() => ({ detail: "上传失败" }));
      throw new Error(detail.detail || "上传失败");
    }
    await queryClient.invalidateQueries({ queryKey: ["admin", "knowledge-bases"] });
  }

  return (
    <section className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold">知识库</h2>
        <p className="text-foreground/60 text-sm">
          创建知识库、上传 UTF-8 文本或 Markdown。对话检索会引用这些文档。
        </p>
      </div>

      <form
        className="grid max-w-xl gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          if (name.trim()) create.mutate();
        }}
      >
        <div className="space-y-1">
          <Label htmlFor="kb-name">名称</Label>
          <Input id="kb-name" value={name} onChange={(e) => setName(e.target.value)} required />
        </div>
        <div className="space-y-1">
          <Label htmlFor="kb-desc">说明</Label>
          <Input
            id="kb-desc"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>
        <Button type="submit" disabled={create.isPending}>
          {create.isPending ? "创建中…" : "创建知识库"}
        </Button>
        {create.isError && (
          <p className="text-destructive text-sm">
            {create.error instanceof ApiError ? create.error.message : "创建失败"}
          </p>
        )}
      </form>

      {query.isLoading ? (
        <LoadingState variant="skeleton-list" rows={3} />
      ) : query.isError ? (
        <p className="text-destructive text-sm">无法加载知识库。</p>
      ) : !query.data?.items.length ? (
        <p className="text-foreground/60 text-sm">还没有知识库。</p>
      ) : (
        <ul className="divide-border border-border divide-y rounded-xl border">
          {query.data.items.map((kb) => (
            <li key={kb.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
              <div>
                <p className="font-medium">{kb.name}</p>
                <p className="text-foreground/55 text-xs">
                  {kb.document_count} 个文档
                  {kb.description ? ` · ${kb.description}` : ""}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <label className="text-sm">
                  <span className="sr-only">上传到 {kb.name}</span>
                  <input
                    type="file"
                    accept=".txt,.md,text/plain,text/markdown"
                    className="text-xs"
                    onChange={(event) => {
                      const file = event.target.files?.[0];
                      if (file) upload(kb.id, file).catch((err: Error) => alert(err.message));
                      event.target.value = "";
                    }}
                  />
                </label>
                <Button variant="outline" onClick={() => remove.mutate(kb.id)}>
                  删除
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
