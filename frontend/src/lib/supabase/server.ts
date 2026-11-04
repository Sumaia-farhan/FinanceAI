import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { supabaseConfig } from "./config";

export async function serverSupabase() {
  const config = supabaseConfig();
  if (!config) {
    throw new Error("Supabase authentication is not configured.");
  }

  const store = await cookies();
  return createServerClient(config.url, config.key, {
    cookies: {
      getAll: () => store.getAll(),
      setAll: (updates) => {
        try {
          updates.forEach(({ name, value, options }) => store.set(name, value, options));
        } catch (error) {
          // Server Components cannot write cookies. The request proxy handles refresh there.
          if (!(error instanceof Error) || !error.message.includes("Cookies can only be modified")) {
            throw error;
          }
        }
      },
    },
  });
}
