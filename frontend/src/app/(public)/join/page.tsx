import { JoinForm } from "@/features/access/forms";
import { supabaseConfig } from "@/lib/supabase/config";
import { serverSupabase } from "@/lib/supabase/server";

export default async function JoinPage() {
  const supabase = supabaseConfig() ? await serverSupabase() : null;
  const signedIn = supabase ? Boolean((await supabase.auth.getUser()).data.user) : false;
  return <main className="mx-auto max-w-lg space-y-4 px-6 py-16">
    <h1 className="text-3xl font-semibold">Join a FinanceAI workspace</h1>
    <JoinForm signedIn={signedIn} />
  </main>;
}
