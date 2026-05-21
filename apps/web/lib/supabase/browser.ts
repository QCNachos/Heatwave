"use client";

import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";
import { supabaseConfig } from "./config";

let browserClient: SupabaseClient | null = null;

export function getSupabaseBrowserClient() {
  const { url, key, isConfigured } = supabaseConfig();
  if (!isConfigured || !url || !key) return null;
  browserClient ??= createBrowserClient(url, key);
  return browserClient;
}
