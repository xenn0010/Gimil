import { httpAction } from "./_generated/server";
import { api } from "./_generated/api";

function requireAdminKey(request: Request): Response | null {
  const required = process.env.INTEGRATION_ADMIN_KEY;
  if (!required) {
    return null;
  }
  const provided = request.headers.get("x-admin-key");
  if (!provided || provided !== required) {
    return new Response("Unauthorized", { status: 401 });
  }
  return null;
}

function jsonResponse(payload: unknown, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

export const handleDemoBootstrap = httpAction(async (ctx, request) => {
  const authError = requireAdminKey(request);
  if (authError) {
    return authError;
  }

  if (request.method !== "POST") {
    return new Response("Method Not Allowed", { status: 405 });
  }

  let body: any = {};
  try {
    body = await request.json();
  } catch {
    body = {};
  }

  const startupSlug = body.startupSlug || "startup-a";
  const enterpriseSlug = body.enterpriseSlug || "enterprise-b";

  let startup = await ctx.runQuery(api.integrations.getStartupBySlug, {
    slug: startupSlug,
  });
  if (!startup) {
    await ctx.runMutation(api.integrations.createStartup, {
      name: body.startupName || "Startup A",
      slug: startupSlug,
    });
    startup = await ctx.runQuery(api.integrations.getStartupBySlug, {
      slug: startupSlug,
    });
  }

  let enterprise = await ctx.runQuery(api.integrations.getEnterpriseBySlug, {
    slug: enterpriseSlug,
  });
  if (!enterprise) {
    await ctx.runMutation(api.integrations.createEnterprise, {
      name: body.enterpriseName || "Enterprise B",
      slug: enterpriseSlug,
    });
    enterprise = await ctx.runQuery(api.integrations.getEnterpriseBySlug, {
      slug: enterpriseSlug,
    });
  }

  const integrations = await ctx.runQuery(api.integrations.listIntegrationsByStartup, {
    startupId: startup!._id,
  });
  let integration = integrations.find((item) => item.enterpriseId === enterprise!._id);
  if (!integration) {
    const integrationId = await ctx.runMutation(api.integrations.createIntegration, {
      startupId: startup!._id,
      enterpriseId: enterprise!._id,
      name: body.integrationName || "Legacy System Bridge",
    });
    integration = await ctx.runQuery(api.integrations.getIntegration, {
      integrationId,
    });
  }

  const apiKeys = await ctx.runQuery(api.apiKeysDb.listApiKeys, {
    startupId: startup!._id,
  });

  return jsonResponse({
    startup,
    enterprise,
    integration,
    apiKeys,
  });
});

export const handleApiKeyCreate = httpAction(async (ctx, request) => {
  const authError = requireAdminKey(request);
  if (authError) {
    return authError;
  }

  if (request.method !== "POST") {
    return new Response("Method Not Allowed", { status: 405 });
  }

  let body: any;
  try {
    body = await request.json();
  } catch {
    return new Response("Invalid JSON", { status: 400 });
  }

  if (!body?.startupId || !body?.integrationId) {
    return new Response("Missing startupId or integrationId", { status: 400 });
  }

  const result = await ctx.runAction(api.apiKeys.createApiKey, {
    startupId: body.startupId,
    enterpriseId: body.enterpriseId || undefined,
    integrationId: body.integrationId,
    label: body.label || "Demo key",
    scopes: body.scopes || ["missions:run"],
  });

  return jsonResponse(result);
});

export const handleApiKeyList = httpAction(async (ctx, request) => {
  const authError = requireAdminKey(request);
  if (authError) {
    return authError;
  }

  if (request.method !== "POST") {
    return new Response("Method Not Allowed", { status: 405 });
  }

  let body: any = {};
  try {
    body = await request.json();
  } catch {
    body = {};
  }

  const apiKeys = await ctx.runQuery(api.apiKeysDb.listApiKeys, {
    startupId: body.startupId,
    integrationId: body.integrationId,
  });

  return jsonResponse({ apiKeys });
});
