import { httpAction } from "./_generated/server";
import { internal } from "./_generated/api";

function getTokenFromRequest(request: Request): string | null {
  const authHeader = request.headers.get("authorization");
  if (authHeader?.toLowerCase().startsWith("bearer ")) {
    return authHeader.slice(7).trim();
  }
  const apiKey = request.headers.get("x-api-key");
  return apiKey?.trim() || null;
}

function hasScope(scopes: string[], required: string[]): boolean {
  return required.some((scope) => scopes.includes(scope));
}

export const handleIntegrationRun = httpAction(async (ctx, request) => {
  if (request.method !== "POST") {
    return new Response("Method Not Allowed", { status: 405 });
  }

  const token = getTokenFromRequest(request);
  if (!token) {
    return new Response("Missing API key", { status: 401 });
  }

  const apiKey = await ctx.runAction(internal.apiKeys.getApiKeyByToken, { token });
  if (!apiKey) {
    return new Response("Invalid API key", { status: 401 });
  }

  if (!hasScope(apiKey.scopes, ["missions:run", "integrations:run"])) {
    return new Response("Insufficient scope", { status: 403 });
  }

  let body: any;
  try {
    body = await request.json();
  } catch {
    body = null;
  }

  if (!body || typeof body.objective !== "string" || body.objective.trim().length === 0) {
    return new Response("Invalid request body", { status: 400 });
  }

  const integrationId = body.integrationId || apiKey.integrationId;
  if (!integrationId) {
    return new Response("Missing integrationId", { status: 400 });
  }

  const runId = await ctx.runMutation(internal.integrationRuns.createRun, {
    integrationId,
    startupId: apiKey.startupId,
    enterpriseId: apiKey.enterpriseId,
    objective: body.objective,
    payload: body.payload,
  });

  await ctx.runMutation(internal.apiKeysDb.markKeyUsed, { apiKeyId: apiKey._id });

  return new Response(
    JSON.stringify({
      runId,
      status: "queued",
    }),
    {
      status: 200,
      headers: { "Content-Type": "application/json" },
    }
  );
});
