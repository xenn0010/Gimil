/**
 * Gimil Agent Runner
 *
 * Convex functions for agent execution tracking.
 * Works with OpenClaw orchestrator (O3 + Codex models).
 */

import { action, mutation, query } from "./_generated/server";
import { v } from "convex/values";

/**
 * Create execution record
 */
export const createExecution = mutation({
  args: {
    agentId: v.string(),
    startTime: v.number(),
    model: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    const id = await ctx.db.insert("agentExecutions", {
      agentId: args.agentId,
      startTime: args.startTime,
      status: "running",
      turns: 0,
      toolCalls: 0,
      model: args.model,
    });
    return id;
  },
});

/**
 * Update execution record
 */
export const updateExecution = mutation({
  args: {
    executionId: v.id("agentExecutions"),
    endTime: v.optional(v.number()),
    status: v.string(),
    turns: v.number(),
    toolCalls: v.number(),
    finalResponse: v.optional(v.string()),
    error: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    const { executionId, ...updates } = args;
    await ctx.db.patch(executionId, updates);
  },
});

/**
 * Add log entry
 */
export const addLog = mutation({
  args: {
    executionId: v.id("agentExecutions"),
    level: v.string(),
    message: v.string(),
    model: v.optional(v.string()),
    data: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    await ctx.db.insert("agentLogs", {
      executionId: args.executionId,
      timestamp: Date.now(),
      level: args.level,
      message: args.message,
      model: args.model,
      data: args.data,
    });
  },
});

/**
 * Get execution by ID
 */
export const getExecution = query({
  args: {
    executionId: v.id("agentExecutions"),
  },
  handler: async (ctx, args) => {
    return await ctx.db.get(args.executionId);
  },
});

/**
 * Get latest execution for an agent
 */
export const getLatestExecution = query({
  args: {
    agentId: v.string(),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("agentExecutions")
      .withIndex("by_agent", (q) => q.eq("agentId", args.agentId))
      .order("desc")
      .first();
  },
});

/**
 * Get logs for an execution
 */
export const getLogs = query({
  args: {
    executionId: v.id("agentExecutions"),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("agentLogs")
      .withIndex("by_execution", (q) => q.eq("executionId", args.executionId))
      .collect();
  },
});

/**
 * Get execution history
 */
export const getExecutionHistory = query({
  args: {
    agentId: v.string(),
    limit: v.optional(v.number()),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("agentExecutions")
      .withIndex("by_agent", (q) => q.eq("agentId", args.agentId))
      .order("desc")
      .take(args.limit || 20);
  },
});

/**
 * List all running executions
 */
export const listRunning = query({
  args: {},
  handler: async (ctx) => {
    const all = await ctx.db.query("agentExecutions").collect();
    return all.filter((e) => e.status === "running");
  },
});
