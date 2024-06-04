/**
 * An array of routes that are accessible to the public
 * These routes do not require authentication
 * @type {string[]}
 */
export const publicRoutes = [
    "/auth/new-verification"
];

/**
 * An array of routes that are used for authentication
 * These routes will redirect logged in users to redirect url or home page
 * @type {string[]}
 */
export const authRoutes = [
    "/login",
];

/**
 * The prefix for API authentication routes
 * Routes that start with this prefix are used for API authentication purposes
 * @type {string}
 */
export const apiAuthPrefix = "/api/auth";

/**
 * The prefix for ADMIN routes
 * Routes that start with this prefix are used for ADMIN users
 * @type {string}
 */
export const adminRoutePrefix = "/admin";

/**
 * The prefix for SUPER routes
 * Routes that start with this prefix are used for SUPER users
 * @type {string}
 */
export const superRoutePrefix = "/api-management";

/**
 * The default redirect path after logging in
 * @type {string}
 */
export const DEFAULT_LOGIN_REDIRECT = "/";