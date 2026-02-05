/**
 * Gimil Agents Registry
 */

import { mutation, query } from "./_generated/server";
import { v } from "convex/values";

/**
 * Register a new agent
 */
export const register = mutation({
  args: {
    agentId: v.string(),
    name: v.string(),
    type: v.string(),
    config: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    const existing = await ctx.db
      .query("agents")
      .withIndex("by_agent_id", (q) => q.eq("agentId", args.agentId))
      .first();

    if (existing) {
      await ctx.db.patch(existing._id, {
        name: args.name,
        type: args.type,
        config: args.config,
        updatedAt: Date.now(),
      });
      return existing._id;
    }

    return await ctx.db.insert("agents", {
      agentId: args.agentId,
      name: args.name,
      type: args.type,
      status: "idle",
      config: args.config,
      createdAt: Date.now(),
      updatedAt: Date.now(),
    });
  },
});

/**
 * Update agent status
 */
export const updateStatus = mutation({
  args: {
    agentId: v.string(),
    status: v.string(),
  },
  handler: async (ctx, args) => {
    const agent = await ctx.db
      .query("agents")
      .withIndex("by_agent_id", (q) => q.eq("agentId", args.agentId))
      .first();

    if (agent) {
      await ctx.db.patch(agent._id, {
        status: args.status,
        updatedAt: Date.now(),
      });
    }
  },
});

/**
 * Get agent by ID
 */
export const get = query({
  args: {
    agentId: v.string(),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("agents")
      .withIndex("by_agent_id", (q) => q.eq("agentId", args.agentId))
      .first();
  },
});

/**
 * List all agents
 */
export const list = query({
  args: {},
  handler: async (ctx) => {
    return await ctx.db.query("agents").collect();
  },
});

/**
 * List agents by type
 */
export const listByType = query({
  args: {
    type: v.string(),
  },
  handler: async (ctx, args) => {
    const all = await ctx.db.query("agents").collect();
    return all.filter((a) => a.type === args.type);
  },
});
