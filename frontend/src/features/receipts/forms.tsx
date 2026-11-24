"use client";

import { createBrowserClient } from "@supabase/ssr";
import { useRouter } from "next/navigation";
import { useActionState, useState, type FormEvent } from "react";
import type { FormState } from "@/features/auth/actions";
import { supabaseConfig } from "@/lib/supabase/config";
import { changeReceipt } from "./actions";

function UploadForm({ orgId }: { orgId: string }) {
  const router = useRouter();
  const [state, setState] = useState<FormState>({});
  const [pending, setPending] = useState(false);

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = new FormData(form);
    const image = body.get("image");
    if (!(image instanceof File) || image.size < 1 || image.size > 5 * 1024 * 1024) {
      setState({ error: "Choose a receipt image up to 5 MB." });
      return;
    }
    const config = supabaseConfig();
    const base = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "");
    if (!config || !base) {
      setState({ error: "Receipt uploads are unavailable." });
      return;
    }
    setPending(true);
    setState({});
    try {
      const { data: { session } } = await createBrowserClient(config.url, config.key).auth.getSession();
      if (!session) {
        router.push("/auth/sign-in");
        return;
      }
      const result = await fetch(`${base}/organizations/${encodeURIComponent(orgId)}/receipts`, {
        method: "POST", headers: { Authorization: `Bearer ${session.access_token}` }, body,
      });
      if (!result.ok) {
        const error = await result.json().catch(() => null);
        setState({ error: error?.error?.message ?? "The receipt could not be uploaded." });
        return;
      }
      form.reset();
      setState({ success: "Receipt submitted." });
      router.refresh();
    } catch {
      setState({ error: "The receipt could not be uploaded. Try again." });
    } finally {
      setPending(false);
    }
  }

  return <form onSubmit={upload} className="space-y-3 text-sm">
    <label className="block">Receipt image (JPEG, PNG or WebP, up to 5 MB)
      <input className="mt-2 block w-full" type="file" name="image" accept="image/jpeg,image/png,image/webp" required />
    </label>
    {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
    {state.success && <p role="status" className="text-teal-800">{state.success}</p>}
    <button disabled={pending} className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">
      {pending ? "Uploading..." : "Upload receipt"}
    </button>
  </form>;
}

function RetryForm({ orgId, receiptId }: { orgId: string; receiptId: string }) {
  const [state, action, pending] = useActionState(changeReceipt.bind(null, orgId, receiptId), {} as FormState);
  return <form action={action} className="space-y-3 text-sm">
    {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
    {state.success && <p role="status" className="text-teal-800">{state.success}</p>}
    <button disabled={pending} className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">
      {pending ? "Submitting..." : "Retry processing"}
    </button>
  </form>;
}

export function ReceiptForm({ orgId, receiptId }: { orgId: string; receiptId?: string }) {
  return receiptId ? <RetryForm orgId={orgId} receiptId={receiptId} /> : <UploadForm orgId={orgId} />;
}
