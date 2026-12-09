"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";

import { LoadingState } from "@/components/states";
import { Button } from "@/components/ui";
import { ROUTES } from "@/lib/constants";
import { listCollections } from "@/lib/rag-api";

export default function AdminKnowledgePage() {
  const query = useQuery({
    queryKey: ["admin", "knowledge-bases"],
    queryFn: listCollections,
  });

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">知识库</h2>
          <p className="text-foreground/60 text-sm">
            检索使用的集合。文档的上传、解析与切块在知识库页面完成。
          </p>
        </div>
        <Button asChild variant="outline">
          <Link href={ROUTES.RAG}>打开知识库</Link>
        </Button>
      </div>

      {query.isLoading ? (
        <LoadingState variant="skeleton-list" rows={4} />
      ) : query.isError ? (
        <p className="text-destructive text-sm">无法加载知识库。请确认你拥有管理员权限且数据库已启用 pgvector。</p>
      ) : !query.data?.items.length ? (
        <p className="text-foreground/60 text-sm">还没有知识库。</p>
      ) : (
        <ul className="divide-border border-border divide-y rounded-xl border">
          {query.data.items.map((name) => (
            <li key={name} className="flex items-center justify-between px-4 py-3 text-sm">
              <span className="font-medium">{name}</span>
              <Link href={ROUTES.RAG} className="text-foreground/60 hover:text-foreground">
                管理文档
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
