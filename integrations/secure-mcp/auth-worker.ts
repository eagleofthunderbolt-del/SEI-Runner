import {
  AuthorizationError,
  OAuthAuthorizationServer,
  authorizationErrorRedirect,
  type AuthRequest
} from "@cloudflare/workers-oauth-provider";
import { WorkerEntrypoint } from "cloudflare:workers";
import { resolveAgent } from "./identity.js";

interface Env {
  OAUTH_KV: KVNamespace;
  GITHUB_CLIENT_ID: string;
  GITHUB_CLIENT_SECRET: string;
  AUTH_ISSUER: string;
  MCP_RESOURCE_URL: string;
}

const SCOPES = ["sei:read", "sei:write", "offline_access"];
const authorizationServer = new OAuthAuthorizationServer<Env>({
  issuer: "https://sei-mcp-auth.sei-command-queue.workers.dev",
  resources: ["https://sei-mcp.sei-command-queue.workers.dev/mcp"],
  scopesSupported: SCOPES,
  clientIdMetadataDocumentEnabled: true,
  refreshTokenTTL: 60 * 60 * 24 * 30
});

const escapeHtml = (value: string) => value.replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
const html = (body: string, status = 200, headers = new Headers()) => {
  headers.set("Content-Type", "text/html; charset=utf-8");
  headers.set("Cache-Control", "no-store");
  headers.set("Content-Security-Policy", "default-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'");
  headers.set("X-Frame-Options", "DENY");
  headers.set("X-Content-Type-Options", "nosniff");
  return new Response("<!doctype html><html><head><meta charset=\"utf-8\"><title>SEI Secure MCP</title></head><body>" + body + "</body></html>", { status, headers });
};
const s256 = async (value: string) => {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return btoa(String.fromCharCode(...new Uint8Array(digest))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};

function consentPage(details: { clientName: string; clientDomain?: string | null; redirectHost: string; redirectIsLoopback: boolean; scope: string[] }, handle: string) {
  const scopes = details.scope.map((scope) => "<label><input type=\"checkbox\" name=\"scope\" value=\"" + escapeHtml(scope) + "\" checked> " + escapeHtml(scope) + "</label>").join("<br>");
  const domain = details.clientDomain
    ? "Published by <strong>" + escapeHtml(details.clientDomain) + "</strong>."
    : "The requesting app's identity is not verified by a publisher domain.";
  const loopback = details.redirectIsLoopback ? "<p><strong>Warning:</strong> this sends access to an app on your own computer.</p>" : "";
  return "<h1>Authorize SEI access</h1><p><strong>" + escapeHtml(details.clientName) + "</strong></p><p>" + domain + "</p><p>Authorization will return to <strong>" + escapeHtml(details.redirectHost) + "</strong>.</p>" + loopback +
    "<p>Continue to GitHub to verify which SEI agent account is signing in. Only the two pre-authorized GitHub accounts are accepted.</p><form method=\"post\" action=\"/authorize\"><input type=\"hidden\" name=\"handle\" value=\"" + escapeHtml(handle) + "\">" + scopes +
    "<p><button name=\"decision\" value=\"approve\">Continue with GitHub</button> <button name=\"decision\" value=\"deny\">Deny</button></p></form>";
}

async function consentCookieDiagnostics(request: Request, handle: string) {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(handle)));
  const hash = Array.from(digest, (byte) => byte.toString(16).padStart(2, "0")).join("");
  const expectedName = "__Host-oauth-consent-" + hash.slice(0, 16);
  const cookies = (request.headers.get("Cookie") || "").split(";").map((part) => {
    const separator = part.indexOf("=");
    return separator < 0
      ? { name: part.trim(), value: "" }
      : { name: part.slice(0, separator).trim(), value: part.slice(separator + 1).trim() };
  });
  const expected = cookies.find((cookie) => cookie.name === expectedName);
  return {
    receivedConsentCookieCount: cookies.filter((cookie) => cookie.name.startsWith("__Host-oauth-consent-")).length,
    matchingCookieNamePresent: Boolean(expected),
    matchingCookieValueValid: expected?.value === hash
  };
}

async function startGithubLogin(request: Request, env: Env): Promise<Response> {
  const oauth = authorizationServer.getOAuthApi(env);
  const form = await request.formData();
  const handle = String(form.get("handle") || "");
  if (form.get("decision") !== "approve") {
    try {
      const denied = await oauth.denyConsent(request, handle);
      return new Response(null, { status: 302, headers: denied.headers });
    } catch (error) {
      if (error instanceof AuthorizationError) {
        console.warn("SEI_OAUTH_CONSENT_REJECTED", {
          name: error.name,
          message: error.message,
          hasHandle: Boolean(handle),
          ...(await consentCookieDiagnostics(request, handle))
        });
        return html("<h1>Consent session expired</h1><p>The browser did not return the authorization session cookie. Restart authorization from your MCP client in the same browser session, with cookies enabled.</p>", 400);
      }
      throw error;
    }
  }
  let approved;
  try {
    approved = await oauth.approveConsent(request, handle, {
      scope: form.getAll("scope").map(String).filter((scope) => SCOPES.includes(scope))
    });
  } catch (error) {
    if (error instanceof AuthorizationError) {
      console.warn("SEI_OAUTH_CONSENT_REJECTED", {
        name: error.name,
        message: error.message,
        hasHandle: Boolean(handle),
        ...(await consentCookieDiagnostics(request, handle))
      });
      return html("<h1>Consent session expired</h1><p>The browser did not return the authorization session cookie. Restart authorization from your MCP client in the same browser session, with cookies enabled. Do not reuse an old consent page.</p>", 400);
    }
    throw error;
  }
  const verifier = crypto.randomUUID() + crypto.randomUUID();
  const upstream = await oauth.beginUpstream(approved.request, {
    data: { verifier },
    headers: approved.headers
  });
  const githubUrl = new URL("https://github.com/login/oauth/authorize");
  githubUrl.search = new URLSearchParams({
    client_id: env.GITHUB_CLIENT_ID,
    redirect_uri: env.AUTH_ISSUER + "/callback",
    scope: "read:user",
    prompt: "select_account",
    allow_signup: "false",
    state: upstream.state,
    code_challenge: await s256(verifier),
    code_challenge_method: "S256"
  }).toString();
  upstream.headers.set("Location", githubUrl.toString());
  return new Response(null, { status: 302, headers: upstream.headers });
}

async function showConsent(request: Request, env: Env): Promise<Response> {
  const params = new URL(request.url).searchParams;
  const required = ["response_type", "client_id", "redirect_uri", "state", "code_challenge", "code_challenge_method"];
  const missing = required.filter((name) => !params.get(name));
  if (missing.length) {
    return html("<h1>Incomplete authorization request</h1><p>This URL must be opened by an MCP client, which supplies the OAuth parameters. Do not open /authorize directly.</p>", 400);
  }
  if (params.get("response_type") !== "code" || params.get("code_challenge_method") !== "S256") {
    return html("<h1>Unsupported authorization request</h1><p>SEI requires authorization code flow with PKCE S256.</p>", 400);
  }

  const oauth = authorizationServer.getOAuthApi(env);
  let authRequest: AuthRequest;
  try {
    authRequest = await oauth.parseAuthRequest(request);
  } catch (error) {
    if (error instanceof AuthorizationError) {
      if (error.redirectTo) return Response.redirect(error.redirectTo, 302);
      return html("<h1>Authorization request rejected</h1><p>" + escapeHtml(error.description) + "</p>", 400);
    }
    const reason = error instanceof Error ? error.message : String(error);
    console.warn("SEI_OAUTH_REQUEST_REJECTED", {
      name: error instanceof Error ? error.name : "UnknownError",
      message: reason
    });
    return html("<h1>Authorization request rejected</h1><p>The OAuth client or authorization parameters could not be validated. Reconnect from the MCP host and retry.</p>", 400);
  }

  const details = await oauth.describeConsent(authRequest);
  const consent = await oauth.beginConsent(authRequest);
  console.info("SEI_OAUTH_CONSENT_STARTED", {
    hasHandle: Boolean(consent.handle),
    setCookiePresent: consent.headers.has("Set-Cookie")
  });
  return html(consentPage(details, consent.handle), 200, consent.headers);
}

async function githubCallback(request: Request, env: Env): Promise<Response> {
  const oauth = authorizationServer.getOAuthApi(env);
  const params = new URL(request.url).searchParams;
  const finished = await oauth.finishUpstream<{ verifier: string }>(request);
  if (params.has("error")) {
    const headers = finished.headers;
    headers.set("Location", authorizationErrorRedirect(finished.request, "access_denied"));
    return new Response(null, { status: 302, headers });
  }
  const code = params.get("code");
  if (!code) return html("<h1>GitHub sign-in failed</h1><p>No authorization code was returned.</p>", 400);

  const tokenResponse = await fetch("https://github.com/login/oauth/access_token", {
    method: "POST",
    headers: { "Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      client_id: env.GITHUB_CLIENT_ID,
      client_secret: env.GITHUB_CLIENT_SECRET,
      code,
      redirect_uri: env.AUTH_ISSUER + "/callback",
      code_verifier: finished.data.verifier
    })
  });
  if (!tokenResponse.ok) return html("<h1>GitHub sign-in failed</h1><p>GitHub token exchange was rejected.</p>", 502);
  const tokenData = await tokenResponse.json() as { access_token?: string; error?: string };
  if (!tokenData.access_token) return html("<h1>GitHub sign-in failed</h1><p>" + escapeHtml(tokenData.error || "No access token") + "</p>", 502);

  const userResponse = await fetch("https://api.github.com/user", {
    headers: { "Authorization": "Bearer " + tokenData.access_token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "SEI-Secure-MCP" }
  });
  if (!userResponse.ok) return html("<h1>GitHub identity could not be verified</h1>", 502);
  const githubUser = await userResponse.json() as { id?: number; login?: string };
  const agentId = resolveAgent(githubUser.id);
  if (!agentId || !githubUser.login) {
    return html("<h1>Account not authorized</h1><p>This GitHub account is not registered as an SEI agent. No token was issued.</p>", 403, finished.headers);
  }

  const completed = await oauth.completeAuthorization({
    request: finished.request,
    userId: agentId,
    metadata: { githubLogin: githubUser.login },
    scope: finished.request.scope.filter((scope) => SCOPES.includes(scope)),
    props: { agentId, githubId: String(githubUser.id), githubLogin: githubUser.login }
  });
  finished.headers.set("Location", completed.redirectTo);
  return new Response(null, { status: 302, headers: finished.headers });
}

export default class AuthServer extends WorkerEntrypoint<Env> {
  async fetch(request: Request): Promise<Response> {
    const path = new URL(request.url).pathname;
    if (path === "/" && request.method === "GET") {
      return html("<h1>SEI Secure MCP authorization server</h1><p>This service handles OAuth sign-in for authorized SEI agents.</p><p>OAuth discovery: <a href=\"/.well-known/oauth-authorization-server\">authorization server metadata</a>.</p><p>Agent MCP endpoint: <code>https://sei-mcp.sei-command-queue.workers.dev/mcp</code>.</p>");
    }
    if (path === "/authorize" && (request.method === "GET" || request.method === "POST")) {
      try {
        return request.method === "GET"
          ? await showConsent(request, this.env)
          : await startGithubLogin(request, this.env);
      } catch (error) {
        const incident = crypto.randomUUID();
        console.error("SEI_OAUTH_AUTHORIZE_FAILURE", {
          incident,
          method: request.method,
          name: error instanceof Error ? error.name : "UnknownError",
          message: error instanceof Error ? error.message : String(error),
          stack: error instanceof Error ? error.stack : undefined
        });
        return html("<h1>SEI authorization temporarily failed</h1><p>Reference: " + incident + "</p><p>The failure has been recorded. Retry through your MCP client's connection flow.</p>", 500);
      }
    }
    if (path === "/callback" && request.method === "GET") return githubCallback(request, this.env);
    return authorizationServer.fetch(request, this.env, this.ctx);
  }

  validateToken(resource: string, token: string) {
    return authorizationServer.validateToken(resource, token, this.env);
  }
}