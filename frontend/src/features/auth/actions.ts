"use server";

import { redirect } from "next/navigation";
import { supabaseConfig } from "@/lib/supabase/config";
import { serverSupabase } from "@/lib/supabase/server";

export type FormState = { error?: string; success?: string };

export async function submitAuth(_previous: FormState, form: FormData): Promise<FormState> {
  if (!supabaseConfig()) return { error: "Authentication is currently unavailable." };

  const mode = String(form.get("mode"));
  const email = String(form.get("email") ?? "").trim();
  const password = String(form.get("password") ?? "");
  const supabase = await serverSupabase();

  if (mode === "signin") {
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) return { error: "Check your credentials and confirm your email before signing in." };
    redirect("/onboarding");
  }

  if (mode === "update") {
    const { data: { user } } = await supabase.auth.getUser();
    if (!user) return { error: "Request a new password reset email and follow its link." };
    if (password.length < 8) return { error: "Use at least eight characters." };
    const { error } = await supabase.auth.updateUser({ password });
    if (error) return { error: "The password could not be updated. Try a different password." };
    redirect("/onboarding");
  }

  const origin = process.env.APP_URL;
  if (!origin) return { error: "Email links are currently unavailable." };

  if (mode === "signup") {
    if (password.length < 8) return { error: "Use at least eight characters." };
    const { error } = await supabase.auth.signUp({
      email,
      password,
      options: { emailRedirectTo: new URL("/auth/confirm", origin).href },
    });
    if (error) return { error: "Registration could not be completed. Check the email and password, then try again." };
    return { success: "Check your email for a confirmation link." };
  }

  if (mode === "recover") {
    const { error } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: new URL("/auth/confirm", origin).href,
    });
    if (error && error.status !== 400 && error.status !== 404) {
      return { error: "The reset request could not be completed. Try again later." };
    }
    return { success: "If this address is registered, a password reset link will arrive shortly." };
  }

  return { error: "This action is unavailable." };
}

export async function signOut() {
  const supabase = await serverSupabase();
  const { error } = await supabase.auth.signOut({ scope: "local" });
  if (error) redirect("/onboarding?error=signout");
  redirect("/auth/sign-in");
}
