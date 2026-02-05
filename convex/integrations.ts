import { mutation, query } from "./_generated/server";
import { v } from "convex/values";

export const createStartup = mutation({
  args: {
    name: v.string(),
    slug: v.string(),
    ownerEmail: v.optional(v.string()),
    metadata: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    const existing = await ctx.db
      .query("startups")
      .withIndex("by_slug", (q) => q.eq("slug", args.slug))
      .first();

    if (existing) {
      throw new Error(`Startup slug already exists: ${args.slug}`);
    }

    return await ctx.db.insert("startups", {
      name: args.name,
      slug: args.slug,
      ownerEmail: args.ownerEmail,
      metadata: args.metadata,
      createdAt: Date.now(),
    });
  },
});

export const createEnterprise = mutation({
  args: {
    name: v.string(),
    slug: v.string(),
    ownerEmail: v.optional(v.string()),
    metadata: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    const existing = await ctx.db
      .query("enterprises")
      .withIndex("by_slug", (q) => q.eq("slug", args.slug))
      .first();

    if (existing) {
      throw new Error(`Enterprise slug already exists: ${args.slug}`);
    }

    return await ctx.db.insert("enterprises", {
      name: args.name,
      slug: args.slug,
      ownerEmail: args.ownerEmail,
      metadata: args.metadata,
      createdAt: Date.now(),
    });
  },
});

export const createIntegration = mutation({
  args: {
    startupId: v.id("startups"),
    enterpriseId: v.id("enterprises"),
    name: v.string(),
    metadata: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    return await ctx.db.insert("integrations", {
      startupId: args.startupId,
      enterpriseId: args.enterpriseId,
      name: args.name,
      status: "active",
      metadata: args.metadata,
      createdAt: Date.now(),
      updatedAt: Date.now(),
    });
  },
});

export const getIntegration = query({
  args: {
    integrationId: v.id("integrations"),
  },
  handler: async (ctx, args) => {
    return await ctx.db.get(args.integrationId);
  },
});

export const listIntegrationsByStartup = query({
  args: {
    startupId: v.id("startups"),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("integrations")
      .withIndex("by_startup", (q) => q.eq("startupId", args.startupId))
      .order("desc")
      .collect();
  },
});

export const listIntegrationsByEnterprise = query({
  args: {
    enterpriseId: v.id("enterprises"),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("integrations")
      .withIndex("by_enterprise", (q) => q.eq("enterpriseId", args.enterpriseId))
      .order("desc")
      .collect();
  },
});

export const getStartupBySlug = query({
  args: {
    slug: v.string(),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("startups")
      .withIndex("by_slug", (q) => q.eq("slug", args.slug))
      .first();
  },
});

export const getEnterpriseBySlug = query({
  args: {
    slug: v.string(),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("enterprises")
      .withIndex("by_slug", (q) => q.eq("slug", args.slug))
      .first();
  },
});
