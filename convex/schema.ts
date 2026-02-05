import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";

export default defineSchema({
  // Agent registry
  agents: defineTable({
    agentId: v.string(),
    name: v.string(),
    type: v.string(), // "fde", "analyst", "reviewer"
    status: v.string(), // "active", "idle", "busy"
    config: v.optional(v.any()),
    createdAt: v.number(),
    updatedAt: v.number(),
  }).index("by_agent_id", ["agentId"]),

  // Agent execution history
  agentExecutions: defineTable({
    agentId: v.string(),
    startTime: v.number(),
    endTime: v.optional(v.number()),
    status: v.string(), // "running", "completed", "failed"
    turns: v.number(),
    toolCalls: v.number(),
    model: v.optional(v.string()),
    finalResponse: v.optional(v.string()),
    error: v.optional(v.string()),
  }).index("by_agent", ["agentId", "startTime"]),

  // Agent execution logs
  agentLogs: defineTable({
    executionId: v.id("agentExecutions"),
    timestamp: v.number(),
    level: v.string(), // "info", "tool", "thinking", "error", "code"
    message: v.string(),
    model: v.optional(v.string()),
    data: v.optional(v.any()),
  }).index("by_execution", ["executionId", "timestamp"]),

  // Tasks/missions for agents
  tasks: defineTable({
    taskId: v.string(),
    title: v.string(),
    description: v.string(),
    assignedTo: v.optional(v.string()), // agentId
    status: v.string(), // "pending", "in_progress", "completed", "failed"
    priority: v.string(), // "low", "medium", "high", "critical"
    createdAt: v.number(),
    updatedAt: v.number(),
    completedAt: v.optional(v.number()),
    result: v.optional(v.any()),
  })
    .index("by_task_id", ["taskId"])
    .index("by_status", ["status", "createdAt"])
    .index("by_agent", ["assignedTo", "status"]),

  // Code artifacts produced by agents
  codeArtifacts: defineTable({
    executionId: v.id("agentExecutions"),
    filename: v.string(),
    language: v.string(),
    content: v.string(),
    createdAt: v.number(),
  }).index("by_execution", ["executionId"]),

  // Skills registry (OpenClaw skills)
  skills: defineTable({
    skillId: v.string(),
    name: v.string(),
    description: v.string(),
    category: v.string(), // "coding", "data", "devops", "analysis"
    enabled: v.boolean(),
  }).index("by_skill_id", ["skillId"]),

  // Startup <> Enterprise integrations
  startups: defineTable({
    name: v.string(),
    slug: v.string(),
    createdAt: v.number(),
    ownerEmail: v.optional(v.string()),
    metadata: v.optional(v.any()),
  }).index("by_slug", ["slug"]),

  enterprises: defineTable({
    name: v.string(),
    slug: v.string(),
    createdAt: v.number(),
    ownerEmail: v.optional(v.string()),
    metadata: v.optional(v.any()),
  }).index("by_slug", ["slug"]),

  integrations: defineTable({
    startupId: v.id("startups"),
    enterpriseId: v.id("enterprises"),
    name: v.string(),
    status: v.string(), // "active", "paused", "revoked"
    createdAt: v.number(),
    updatedAt: v.number(),
    metadata: v.optional(v.any()),
  })
    .index("by_startup", ["startupId", "createdAt"])
    .index("by_enterprise", ["enterpriseId", "createdAt"]),

  apiKeys: defineTable({
    prefix: v.string(),
    keyHash: v.string(),
    label: v.optional(v.string()),
    startupId: v.id("startups"),
    enterpriseId: v.optional(v.id("enterprises")),
    integrationId: v.optional(v.id("integrations")),
    scopes: v.array(v.string()),
    status: v.string(), // "active", "revoked"
    createdAt: v.number(),
    lastUsedAt: v.optional(v.number()),
    revokedAt: v.optional(v.number()),
  })
    .index("by_prefix", ["prefix"])
    .index("by_startup", ["startupId", "createdAt"])
    .index("by_integration", ["integrationId", "createdAt"]),

  integrationRuns: defineTable({
    integrationId: v.id("integrations"),
    startupId: v.id("startups"),
    enterpriseId: v.optional(v.id("enterprises")),
    status: v.string(), // "queued", "running", "completed", "failed"
    objective: v.string(),
    payload: v.optional(v.any()),
    createdAt: v.number(),
    updatedAt: v.number(),
    result: v.optional(v.any()),
    error: v.optional(v.string()),
  })
    .index("by_integration", ["integrationId", "createdAt"])
    .index("by_startup", ["startupId", "createdAt"]),
});
