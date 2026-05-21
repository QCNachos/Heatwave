import { NextResponse } from "next/server";

/** Minimal middleware so Next emits middleware-manifest during build (no routing logic yet). */
export function middleware() {
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
