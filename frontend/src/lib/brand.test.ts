import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

import { APP_DESCRIPTION, APP_NAME } from "@/lib/constants";

describe("KnowPilot brand and locales", () => {
  it("uses the KnowPilot name", () => {
    expect(APP_NAME).toBe("KnowPilot");
    expect(APP_DESCRIPTION).toContain("RAG");
  });

  it("defaults to Simplified Chinese and drops Polish", () => {
    const source = readFileSync(path.join(process.cwd(), "src/i18n.ts"), "utf8");
    expect(source).toContain('locales = ["zh", "en"]');
    expect(source).toContain('defaultLocale: Locale = "zh"');
    expect(source).not.toContain('"pl"');
  });
});
