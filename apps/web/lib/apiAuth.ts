import { getAccessToken } from "@privy-io/react-auth";
import { isPrivyConfigured } from "@/lib/privy/config";

export async function authHeaders(): Promise<Record<string, string>> {
  if (!isPrivyConfigured()) return {};
  const token = await getAccessToken();
  if (!token) return {};
  return { Authorization: `Bearer ${token}` };
}
