/**
 * API Keys Database Operations (Convex Runtime)
 */

import { internalMutation, internalQuery, mutation, query } from "./_generated/server";
import { v } from "convex/values";

export const insertApiKey = internalMutation({
  args: {
    prefix: v.string(),
    keyHash: v.string(),
    label: v.optional(v.string()),
    startupId: v.id("startups"),
    enterpriseId: v.optional(v.id("enterprises")),
    integrationId: v.optional(v.id("integrations")),
    scopes: v.array(v.string()),
  },
  handler: async (ctx, args) => {
    return await ctx.db.insert("apiKeys", {
      prefix: args.prefix,
      keyHash: args.keyHash,
      label: args.label,
      startupId: args.startupId,
      enterpriseId: args.enterpriseId,
      integrationId: args.integrationId,
      scopes: args.scopes,
      status: "active",
      createdAt: Date.now(),
    });
  },
});

export const revokeApiKey = mutation({
  args: {
    apiKeyId: v.id("apiKeys"),
  },
  handler: async (ctx, args) => {
    await ctx.db.patch(args.apiKeyId, {
      status: "revoked",
      revokedAt: Date.now(),
    });
  },
});

export const listApiKeys = query({
  args: {
    startupId: v.optional(v.id("startups")),
    integrationId: v.optional(v.id("integrations")),
  },
  handler: async (ctx, args) => {
    let queryBuilder = ctx.db.query("apiKeys");
    if (args.startupId) {
      queryBuilder = queryBuilder.withIndex("by_startup", (q) =>
        q.eq("startupId", args.startupId!)
      );
    } else if (args.integrationId) {
      queryBuilder = queryBuilder.withIndex("by_integration", (q) =>
        q.eq("integrationId", args.integrationId!)
      );
    }

    const keys = await queryBuilder.order("desc").collect();
    return keys.map((key) => ({
      _id: key._id,
      prefix: key.prefix,
      label: key.label,
      scopes: key.scopes,
      status: key.status,
      createdAt: key.createdAt,
      lastUsedAt: key.lastUsedAt,
      revokedAt: key.revokedAt,
    }));
  },
});

export const getByPrefix = internalQuery({
  args: {
    prefix: v.string(),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("apiKeys")
      .withIndex("by_prefix", (q) => q.eq("prefix", args.prefix))
      .first();
  },
});

export const markKeyUsed = internalMutation({
  args: {
    apiKeyId: v.id("apiKeys"),
  },
  handler: async (ctx, args) => {
    await ctx.db.patch(args.apiKeyId, {
      lastUsedAt: Date.now(),
    });
  },
});
