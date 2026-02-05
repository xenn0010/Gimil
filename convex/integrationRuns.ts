import { internalMutation, mutation, query } from "./_generated/server";
import { v } from "convex/values";

export const createRun = internalMutation({
  args: {
    integrationId: v.id("integrations"),
    startupId: v.id("startups"),
    enterpriseId: v.optional(v.id("enterprises")),
    objective: v.string(),
    payload: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    const now = Date.now();
    return await ctx.db.insert("integrationRuns", {
      integrationId: args.integrationId,
      startupId: args.startupId,
      enterpriseId: args.enterpriseId,
      status: "queued",
      objective: args.objective,
      payload: args.payload,
      createdAt: now,
      updatedAt: now,
    });
  },
});

export const updateRunStatus = internalMutation({
  args: {
    runId: v.id("integrationRuns"),
    status: v.string(),
    result: v.optional(v.any()),
    error: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    const { runId, ...updates } = args;
    await ctx.db.patch(runId, { ...updates, updatedAt: Date.now() });
  },
});

export const getRun = query({
  args: {
    runId: v.id("integrationRuns"),
  },
  handler: async (ctx, args) => {
    return await ctx.db.get(args.runId);
  },
});

export const listRunsByIntegration = query({
  args: {
    integrationId: v.id("integrations"),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("integrationRuns")
      .withIndex("by_integration", (q) => q.eq("integrationId", args.integrationId))
      .order("desc")
      .collect();
  },
});
