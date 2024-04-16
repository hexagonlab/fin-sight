import { createClient } from "@/utils/supabase/server";
import { NextResponse } from "next/server";

export async function GET(request: Request) {
  // The `/auth/callback` route is required for the server-side auth flow implemented
  // by the SSR package. It exchanges an auth code for the user's session.
  // https://supabase.com/docs/guides/auth/server-side/nextjs
  const requestUrl = new URL(request.url);
  const code = requestUrl.searchParams.get("code");
  const origin = requestUrl.origin;


  const host = requestUrl.host;
  const hostName = requestUrl.hostname;

  console.log({
    origin,
    host,
    hostName
  })

  if (code) {
    const supabase = createClient();
    try {
      await supabase.auth.exchangeCodeForSession(code);
    } catch (error) { }

  }

  // URL to redirect to after sign up process completes
  return NextResponse.redirect('https://finsight.gopay.mn/');
}
