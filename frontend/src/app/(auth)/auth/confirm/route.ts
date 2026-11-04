import { type NextRequest, NextResponse } from "next/server";
import { supabaseConfig } from "@/lib/supabase/config";
import { serverSupabase } from "@/lib/supabase/server";

export async function GET(request: NextRequest) {
  const params = request.nextUrl.searchParams;
  const tokenHash = params.get("token_hash");
  const type = params.get("type");
  let destination = "/auth/confirm/error";

  if (supabaseConfig() && tokenHash && (type === "email" || type === "recovery")) {
    const supabase = await serverSupabase();
    const { error } = await supabase.auth.verifyOtp({ token_hash: tokenHash, type });
    if (!error) destination = type === "recovery" ? "/auth/update-password" : "/onboarding";
  }

  const response = NextResponse.redirect(new URL(destination, process.env.APP_URL || request.url));
  response.headers.set("Cache-Control", "private, no-store");
  response.headers.set("Referrer-Policy", "no-referrer");
  return response;
}
