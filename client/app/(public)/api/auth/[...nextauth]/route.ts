import { handlers } from "@/auth" // Referring to the auth.ts we just created
import { NextRequest } from "next/server";

export const GET = (req: NextRequest) => {
    const patchedUrl = patchUrl(req.url)
    console.log("GET patched Url: ", patchedUrl)
    return handlers.GET(new NextRequest(patchedUrl, req))
}

export const POST = (req: NextRequest) => {
    const patchedUrl = patchUrl(req.url)
    console.log("POST patched Url: ", patchedUrl)
    return handlers.POST(new NextRequest(patchedUrl, req))
}

/**
 * Next doesn't properly handle requests when behind a proxy (e.g. Cloud Run).
 * There's an existing env var, but it's not used in all places.
 *
 * Here, we patch the url to use the NEXTAUTH_URL env var and leave the rest of the request intact.
 * Hopefully it doesn't break anything, but it's only used for the auth routes.
 */
function patchUrl(url: string) {
    const urlObj = new URL(url)
    const origin = process.env.NEXTAUTH_URL ?? urlObj.origin
    return url.replace(urlObj.origin, origin)
}