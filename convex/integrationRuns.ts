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

// SDK: Create error report
export const createErrorReport = mutation({
  args: {
    error: v.object({
      type: v.string(),
      message: v.string(),
      stack_trace: v.optional(v.string()),
    }),
    context: v.optional(v.any()),
    sdk: v.optional(v.string()),
    timestamp: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    return await ctx.db.insert("integrationRuns", {
      status: "error_reported",
      objective: `Fix error: ${args.error.type} - ${args.error.message}`,
      payload: {
        type: "error_report",
        error: args.error,
        context: args.context,
        sdk: args.sdk,
      },
      createdAt: Date.now(),
      updatedAt: Date.now(),
    } as any);
  },
});

// SDK: Create feature request
export const createFeatureRequest = mutation({
  args: {
    feature: v.object({
      title: v.string(),
      description: v.string(),
      priority: v.optional(v.string()),
    }),
    context: v.optional(v.any()),
    sdk: v.optional(v.string()),
    timestamp: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    return await ctx.db.insert("integrationRuns", {
      status: "feature_requested",
      objective: `Feature: ${args.feature.title}`,
      payload: {
        type: "feature_request",
        feature: args.feature,
        context: args.context,
        sdk: args.sdk,
      },
      createdAt: Date.now(),
      updatedAt: Date.now(),
    } as any);
  },
});

// List pending work (errors + features + runs)
export const listPendingWork = query({
  args: {},
  handler: async (ctx) => {
    return await ctx.db
      .query("integrationRuns")
      .filter((q) =>
        q.or(
          q.eq(q.field("status"), "queued"),
          q.eq(q.field("status"), "error_reported"),
          q.eq(q.field("status"), "feature_requested")
        )
      )
      .order("desc")
      .take(50);
  },
});
