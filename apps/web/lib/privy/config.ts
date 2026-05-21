export function getPrivyAppId(): string | null {
  const id = process.env.NEXT_PUBLIC_PRIVY_APP_ID?.trim();
  return id || null;
}

export function isPrivyConfigured(): boolean {
  return Boolean(getPrivyAppId());
}
