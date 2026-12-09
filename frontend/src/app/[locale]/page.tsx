import Link from "next/link";
import { getTranslations } from "next-intl/server";
import { Database, MessageSquareQuote, Settings2 } from "lucide-react";

import type { Locale } from "@/i18n";
import { APP_NAME, ROUTES } from "@/lib/constants";
import { pageMetadata } from "@/lib/seo";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: Locale }>;
}) {
  const { locale } = await params;
  return pageMetadata({
    title: APP_NAME,
    description:
      "基于 RAG 与 AI Agent 的智能知识库问答平台，支持文档管理、引用溯源、工具调用与后台管理。",
    path: "/",
    locale,
  });
}

export default async function HomePage() {
  const t = await getTranslations("home");

  const features = [
    { icon: Database, title: t("featureKb"), body: t("featureKbDesc") },
    { icon: MessageSquareQuote, title: t("featureChat"), body: t("featureChatDesc") },
    { icon: Settings2, title: t("featureAdmin"), body: t("featureAdminDesc") },
  ];

  return (
    <main id="main" className="mx-auto flex min-h-screen max-w-5xl flex-col px-6 py-16">
      <header className="flex items-center justify-between">
        <span className="text-lg font-semibold tracking-tight">{APP_NAME}</span>
        <nav className="flex items-center gap-3 text-sm" aria-label="KnowPilot">
          <Link href={ROUTES.LOGIN} className="text-foreground/70 hover:text-foreground">
            {t("login")}
          </Link>
          <Link
            href={ROUTES.REGISTER}
            className="bg-foreground text-background rounded-full px-4 py-2 font-medium"
          >
            {t("register")}
          </Link>
        </nav>
      </header>

      <section className="mt-20 max-w-2xl">
        <p className="text-foreground/50 text-xs font-medium tracking-[0.2em] uppercase">
          {t("eyebrow")}
        </p>
        <h1 className="mt-3 text-4xl font-semibold tracking-tight sm:text-5xl">{t("title")}</h1>
        <p className="text-foreground/70 mt-4 text-lg leading-relaxed">{t("subtitle")}</p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href={ROUTES.CHAT}
            className="bg-foreground text-background rounded-full px-5 py-2.5 text-sm font-medium"
          >
            {t("enter")}
          </Link>
          <Link
            href={ROUTES.LOGIN}
            className="border-foreground/15 rounded-full border px-5 py-2.5 text-sm font-medium"
          >
            {t("login")}
          </Link>
        </div>
      </section>

      <section className="mt-16 grid gap-4 sm:grid-cols-3">
        {features.map((feature) => (
          <article key={feature.title} className="border-foreground/10 rounded-2xl border p-5">
            <feature.icon className="text-foreground/70 h-5 w-5" aria-hidden />
            <h2 className="mt-3 text-base font-semibold">{feature.title}</h2>
            <p className="text-foreground/65 mt-2 text-sm leading-relaxed">{feature.body}</p>
          </article>
        ))}
      </section>
    </main>
  );
}
