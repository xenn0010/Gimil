/**
 * Gimil HTTP Actions
 *
 * External API endpoints for OpenClaw integration
 */

import { httpRouter } from "convex/server";
import { httpAction } from "./_generated/server";
import { handleIntegrationRun } from "./integrationHttp";
import { handleApiKeyCreate, handleApiKeyList, handleDemoBootstrap } from "./demoHttp";

const http = httpRouter();

/**
 * Health check
 */
http.route({
  path: "/health",
  method: "GET",
  handler: httpAction(async () => {
    return new Response(
      JSON.stringify({
        status: "ok",
        service: "gimil-convex",
        timestamp: Date.now(),
      }),
      {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }
    );
  }),
});

/**
 * Agent execution webhook (for OpenClaw to report status)
 */
http.route({
  path: "/agent/status",
  method: "POST",
  handler: httpAction(async (ctx, request) => {
    const body = await request.json();
    const { agentId, executionId, status, message, model } = body;

    if (executionId) {
      await ctx.runMutation("agentRunner:addLog" as any, {
        executionId,
        level: "info",
        message: message || `Agent ${status}`,
        model,
      });
    }

    return new Response(
      JSON.stringify({ received: true }),
      {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }
    );
  }),
});

/**
 * Create task via HTTP
 */
http.route({
  path: "/tasks/create",
  method: "POST",
  handler: httpAction(async (ctx, request) => {
    const body = await request.json();
    const { taskId, title, description, priority } = body;

    const id = await ctx.runMutation("tasks:create" as any, {
      taskId: taskId || `task-${Date.now()}`,
      title,
      description,
      priority,
    });

    return new Response(
      JSON.stringify({ taskId: id }),
      {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }
    );
  }),
});

// Integration run endpoint (API key auth)
http.route({
  path: "/integration/run",
  method: "POST",
  handler: handleIntegrationRun,
});

// Legacy path
http.route({
  path: "/integrations/run",
  method: "POST",
  handler: handleIntegrationRun,
});

/**
 * SDK: Report error endpoint
 */
http.route({
  path: "/integration/report",
  method: "POST",
  handler: httpAction(async (ctx, request) => {
    const authHeader = request.headers.get("Authorization");
    if (!authHeader?.startsWith("Bearer ")) {
      return new Response("Missing API key", { status: 401 });
    }

    const body = await request.json();

    // Store the error report for Gimil to process
    const reportId = await ctx.runMutation("integrationRuns:createErrorReport" as any, {
      error: body.error,
      context: body.context,
      sdk: body.sdk,
      timestamp: body.timestamp,
    });

    return new Response(
      JSON.stringify({ reportId, status: "received" }),
      {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }
    );
  }),
});

/**
 * SDK: Request feature endpoint
 */
http.route({
  path: "/integration/feature",
  method: "POST",
  handler: httpAction(async (ctx, request) => {
    const authHeader = request.headers.get("Authorization");
    if (!authHeader?.startsWith("Bearer ")) {
      return new Response("Missing API key", { status: 401 });
    }

    const body = await request.json();

    // Store the feature request
    const requestId = await ctx.runMutation("integrationRuns:createFeatureRequest" as any, {
      feature: body.feature,
      context: body.context,
      sdk: body.sdk,
      timestamp: body.timestamp,
    });

    return new Response(
      JSON.stringify({ requestId, status: "received" }),
      {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }
    );
  }),
});

// Demo bootstrap + API key helpers (admin protected)
http.route({
  path: "/demo/bootstrap",
  method: "POST",
  handler: handleDemoBootstrap,
});

http.route({
  path: "/api-keys/create",
  method: "POST",
  handler: handleApiKeyCreate,
});

http.route({
  path: "/api-keys/list",
  method: "POST",
  handler: handleApiKeyList,
});

export default http;
