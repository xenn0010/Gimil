/**
 * Gimil Task Management
 */

import { mutation, query } from "./_generated/server";
import { v } from "convex/values";

/**
 * Create a new task
 */
export const create = mutation({
  args: {
    taskId: v.string(),
    title: v.string(),
    description: v.string(),
    priority: v.optional(v.string()),
    assignedTo: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    return await ctx.db.insert("tasks", {
      taskId: args.taskId,
      title: args.title,
      description: args.description,
      assignedTo: args.assignedTo,
      status: "pending",
      priority: args.priority || "medium",
      createdAt: Date.now(),
      updatedAt: Date.now(),
    });
  },
});

/**
 * Assign task to agent
 */
export const assign = mutation({
  args: {
    taskId: v.string(),
    agentId: v.string(),
  },
  handler: async (ctx, args) => {
    const task = await ctx.db
      .query("tasks")
      .withIndex("by_task_id", (q) => q.eq("taskId", args.taskId))
      .first();

    if (task) {
      await ctx.db.patch(task._id, {
        assignedTo: args.agentId,
        status: "in_progress",
        updatedAt: Date.now(),
      });
    }
  },
});

/**
 * Update task status
 */
export const updateStatus = mutation({
  args: {
    taskId: v.string(),
    status: v.string(),
    result: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    const task = await ctx.db
      .query("tasks")
      .withIndex("by_task_id", (q) => q.eq("taskId", args.taskId))
      .first();

    if (task) {
      const updates: any = {
        status: args.status,
        updatedAt: Date.now(),
      };
      if (args.status === "completed") {
        updates.completedAt = Date.now();
      }
      if (args.result) {
        updates.result = args.result;
      }
      await ctx.db.patch(task._id, updates);
    }
  },
});

/**
 * Get task by ID
 */
export const get = query({
  args: {
    taskId: v.string(),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("tasks")
      .withIndex("by_task_id", (q) => q.eq("taskId", args.taskId))
      .first();
  },
});

/**
 * List pending tasks
 */
export const listPending = query({
  args: {},
  handler: async (ctx) => {
    return await ctx.db
      .query("tasks")
      .withIndex("by_status", (q) => q.eq("status", "pending"))
      .collect();
  },
});

/**
 * List tasks for agent
 */
export const listForAgent = query({
  args: {
    agentId: v.string(),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("tasks")
      .withIndex("by_agent", (q) => q.eq("assignedTo", args.agentId))
      .collect();
  },
});

/**
 * List all tasks
 */
export const list = query({
  args: {
    limit: v.optional(v.number()),
  },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("tasks")
      .order("desc")
      .take(args.limit || 50);
  },
});
