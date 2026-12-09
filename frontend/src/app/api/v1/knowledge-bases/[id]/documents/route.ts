import { NextRequest, NextResponse } from "next/server";

import { requireAdmin } from "@/lib/admin-auth";
import { BackendApiError, backendFetch } from "@/lib/server-api";

export async function POST(request: NextRequest, context: { params: Promise<{ id: string }> }) {
  try {
    const adminCheck = await requireAdmin(request);
    if ("error" in adminCheck) return adminCheck.error;
    const { id } = await context.params;
    const form = await request.formData();
    const data = await backendFetch(`/api/v1/knowledge-bases/${id}/documents`, {
      method: "POST",
      headers: { Authorization: `Bearer ${adminCheck.accessToken}` },
      body: form,
    });
    return NextResponse.json(data, { status: 201 });
  } catch (error) {
    if (error instanceof BackendApiError) {
      return NextResponse.json({ detail: error.message }, { status: error.status });
    }
    return NextResponse.json({ detail: "Internal server error" }, { status: 500 });
  }
}
