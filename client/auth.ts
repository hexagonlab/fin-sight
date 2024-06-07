import NextAuth, { type DefaultSession } from "next-auth"
import Keycloak from "next-auth/providers/keycloak"

declare module "next-auth" {
  /**
   * Returned by `auth`, `useSession`, `getSession` and received as a prop on the `SessionProvider` React Context
   */
  interface Session {
    user: {
      /** The user's postal address. */
      group_membership: string[]
      access_token: string
      /**
       * By default, TypeScript merges new interface properties and overwrites existing ones.
       * In this case, the default session user properties will be overwritten,
       * with the new ones defined above. To keep the default session user properties,
       * you need to add them back into the newly declared interface.
       */
    } & DefaultSession["user"]
  }
}

export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [Keycloak({
    clientId: process.env.AUTH_KEYCLOAK_ID,
    clientSecret: process.env.AUTH_KEYCLOAK_SECRET,
    issuer: process.env.AUTH_KEYCLOAK_ISSUER,
    authorization: `${process.env.AUTH_KEYCLOAK_ISSUER}/protocol/openid-connect/auth`,
    wellKnown: `${process.env.AUTH_KEYCLOAK_ISSUER}/.well-known/openid-configuration`,
    token: `${process.env.AUTH_KEYCLOAK_ISSUER}/protocol/openid-connect/token`,
    userinfo: `${process.env.AUTH_KEYCLOAK_ISSUER}/protocol/openid-connect/userinfo`,
  })],
  callbacks: {
    async redirect({ url, baseUrl }) {
      console.log("redirect callback")
      console.log("url", url)
      console.log("baseUrl", baseUrl)
      // Allows relative callback URLs
      if (url.startsWith("/")) return `${baseUrl}${url}`

      // Allows callback URLs on the same origin
      if (new URL(url).origin === baseUrl) return url

      return baseUrl
    },
    jwt({ token, user, profile, account }) {
      if (account && account.access_token) {
        token.access_token = account.access_token
      }
      if (profile && profile.group_membership) {
        token.group_membership = profile.group_membership
      }
      if (user && user.id) { // User is available during sign-in
        token.id = user.id
      }
      return token
    },
    session({ session, token }) {
      session.user.id = token.sub as string ?? ''
      session.user.group_membership = token.group_membership as string[] ?? []
      session.user.access_token = token.access_token as string ?? ''

      console.log("Session: ")
      console.log(session)
      return session
    }
  },
  trustHost: true,
  debug: true,
  logger: {
    error(code, ...message) {
      console.error(`NEXAUTH - ${code}`, message)
    },
    warn(code, ...message) {
      console.warn(`NEXAUTH - ${code}`, message)
    },
    debug(code, ...message) {
      console.debug(`NEXAUTH - ${code}`, message)
    },
  },
})