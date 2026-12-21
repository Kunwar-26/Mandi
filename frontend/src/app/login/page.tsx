"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { getSupabaseBrowserClient } from "@/lib/supabase";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    const supabase = getSupabaseBrowserClient();
    if (!supabase) {
      setError("Supabase credentials are not configured in frontend/.env.local.");
      return;
    }

    setLoading(true);
    try {
      if (mode === "signin") {
        const { error: signInErr } = await supabase.auth.signInWithPassword({
          email,
          password,
        });
        if (signInErr) throw signInErr;
        router.push("/dashboard");
      } else {
        const { data, error: signUpErr } = await supabase.auth.signUp({
          email,
          password,
        });
        if (signUpErr) throw signUpErr;
        if (data.session) {
          router.push("/dashboard");
        } else {
          setNotice("Account created. Check your email to confirm, then sign in.");
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#FAF9F6] px-6 text-[#1C1917]">
      <div className="w-full max-w-sm space-y-6 rounded-2xl border border-black/8 bg-white p-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#B83B24] text-xs font-semibold text-white">
            M
          </div>
          <div>
            <h1 className="text-base font-medium">Mandi workspace</h1>
            <p className="text-xs text-[#78716C]">
              {mode === "signin" ? "Sign in to your outlet" : "Create your outlet account"}
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs text-[#57534E]">Work email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="owner@kitchen.in"
              className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm focus:border-[#B83B24] focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs text-[#57534E]">Password</label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm focus:border-[#B83B24] focus:outline-none"
            />
          </div>

          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
              {error}
            </div>
          )}
          {notice && (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
              {notice}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-[#B83B24] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#9E311D] disabled:opacity-50"
          >
            {loading
              ? "Please wait"
              : mode === "signin"
                ? "Sign in"
                : "Create account"}
          </button>
        </form>

        <div className="flex items-center justify-between border-t border-black/8 pt-4 text-xs text-[#57534E]">
          <button
            type="button"
            onClick={() => {
              setMode(mode === "signin" ? "signup" : "signin");
              setError(null);
              setNotice(null);
            }}
            className="hover:text-[#1C1917]"
          >
            {mode === "signin" ? "New kitchen? Sign up" : "Already have an account?"}
          </button>
          <Link href="/dashboard" className="font-medium text-[#1C1917] hover:underline">
            Demo mode
          </Link>
        </div>
      </div>
    </div>
  );
}
