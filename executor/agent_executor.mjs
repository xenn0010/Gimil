/**
 * Gimil Agent Executor
 *
 * Polls Convex for pending work and executes using the OpenClaw-based Gimil agent.
 * This runs as a background process that:
 * 1. Fetches queued tasks (errors, features, missions)
 * 2. Executes Gimil agent on each task
 * 3. Updates status and creates PRs
 */

import { ConvexHttpClient } from "convex/browser";
import OpenAI from "openai";
import { execSync, spawn } from "child_process";
import fs from "fs";
import path from "path";

const CONVEX_URL = process.env.CONVEX_URL || "https://industrious-skunk-947.convex.cloud";
const POLL_INTERVAL = process.env.POLL_INTERVAL || 10000; // 10 seconds

const convex = new ConvexHttpClient(CONVEX_URL);
const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

const MODELS = {
  reasoning: "o3-mini",
  coding: "gpt-4o"
};

// Tool definitions for the agent
const tools = [
  {
    type: "function",
    function: {
      name: "read_file",
      description: "Read contents of a file",
      parameters: {
        type: "object",
        properties: {
          path: { type: "string", description: "File path" }
        },
        required: ["path"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "write_file",
      description: "Write content to a file",
      parameters: {
        type: "object",
        properties: {
          path: { type: "string", description: "File path" },
          content: { type: "string", description: "Content to write" }
        },
        required: ["path", "content"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "list_files",
      description: "List files in a directory",
      parameters: {
        type: "object",
        properties: {
          path: { type: "string", description: "Directory path" },
          pattern: { type: "string", description: "Glob pattern (optional)" }
        },
        required: ["path"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "run_command",
      description: "Run a shell command",
      parameters: {
        type: "object",
        properties: {
          command: { type: "string", description: "Command to run" }
        },
        required: ["command"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "search_code",
      description: "Search for a pattern in codebase",
      parameters: {
        type: "object",
        properties: {
          pattern: { type: "string", description: "Search pattern (regex)" },
          path: { type: "string", description: "Directory to search in" }
        },
        required: ["pattern"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "git_diff",
      description: "Get git diff of changes",
      parameters: {
        type: "object",
        properties: {},
        required: []
      }
    }
  },
  {
    type: "function",
    function: {
      name: "git_commit",
      description: "Commit changes with a message",
      parameters: {
        type: "object",
        properties: {
          message: { type: "string", description: "Commit message" }
        },
        required: ["message"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "create_pr",
      description: "Create a pull request",
      parameters: {
        type: "object",
        properties: {
          title: { type: "string", description: "PR title" },
          body: { type: "string", description: "PR description" },
          branch: { type: "string", description: "Branch name" }
        },
        required: ["title", "body", "branch"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "task_complete",
      description: "Mark the task as complete",
      parameters: {
        type: "object",
        properties: {
          summary: { type: "string", description: "Summary of what was done" },
          pr_url: { type: "string", description: "URL of created PR (if any)" }
        },
        required: ["summary"]
      }
    }
  }
];

// Tool implementations
function executeTool(name, args, workspace) {
  const cwd = workspace || process.cwd();

  switch (name) {
    case "read_file": {
      const filePath = path.resolve(cwd, args.path);
      if (!fs.existsSync(filePath)) {
        return { error: `File not found: ${args.path}` };
      }
      return { content: fs.readFileSync(filePath, "utf-8") };
    }

    case "write_file": {
      const filePath = path.resolve(cwd, args.path);
      const dir = path.dirname(filePath);
      if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
      }
      fs.writeFileSync(filePath, args.content);
      return { success: true, path: args.path };
    }

    case "list_files": {
      const dirPath = path.resolve(cwd, args.path);
      if (!fs.existsSync(dirPath)) {
        return { error: `Directory not found: ${args.path}` };
      }
      const files = fs.readdirSync(dirPath, { withFileTypes: true });
      return {
        files: files.map(f => ({
          name: f.name,
          type: f.isDirectory() ? "directory" : "file"
        }))
      };
    }

    case "run_command": {
      try {
        const output = execSync(args.command, {
          cwd,
          encoding: "utf-8",
          timeout: 60000
        });
        return { output };
      } catch (e) {
        return { error: e.message, stderr: e.stderr };
      }
    }

    case "search_code": {
      try {
        const searchPath = args.path ? path.resolve(cwd, args.path) : cwd;
        const output = execSync(
          `grep -rn "${args.pattern}" "${searchPath}" --include="*.py" --include="*.js" --include="*.ts" --include="*.tsx" 2>/dev/null | head -50`,
          { encoding: "utf-8", cwd }
        );
        return { matches: output };
      } catch (e) {
        return { matches: "" };
      }
    }

    case "git_diff": {
      try {
        const diff = execSync("git diff", { cwd, encoding: "utf-8" });
        const staged = execSync("git diff --staged", { cwd, encoding: "utf-8" });
        return { diff, staged };
      } catch (e) {
        return { error: e.message };
      }
    }

    case "git_commit": {
      try {
        execSync("git add -A", { cwd });
        execSync(`git commit -m "${args.message}\n\nCo-Authored-By: Codex <noreply@openai.com>"`, { cwd });
        return { success: true };
      } catch (e) {
        return { error: e.message };
      }
    }

    case "create_pr": {
      try {
        execSync(`git checkout -b ${args.branch}`, { cwd });
        execSync(`git push -u origin ${args.branch}`, { cwd });
        const pr = execSync(
          `gh pr create --title "${args.title}" --body "${args.body}"`,
          { cwd, encoding: "utf-8" }
        );
        return { pr_url: pr.trim() };
      } catch (e) {
        return { error: e.message };
      }
    }

    case "task_complete": {
      return { complete: true, summary: args.summary, pr_url: args.pr_url };
    }

    default:
      return { error: `Unknown tool: ${name}` };
  }
}

// Run agent loop
async function runAgent(task, workspace) {
  console.log(`[Agent] Starting task: ${task.objective}`);

  const systemPrompt = `You are Gimil, a Forward Deployed Engineer (FDE) agent.
Your job is to analyze issues, fix bugs, and implement features in codebases.

Current task: ${task.objective}

${task.payload?.error ? `Error details:
- Type: ${task.payload.error.type}
- Message: ${task.payload.error.message}
- Stack trace: ${task.payload.error.stack_trace || "N/A"}` : ""}

${task.payload?.feature ? `Feature request:
- Title: ${task.payload.feature.title}
- Description: ${task.payload.feature.description}
- Priority: ${task.payload.feature.priority || "medium"}` : ""}

Instructions:
1. Analyze the codebase to understand the issue
2. Make necessary changes to fix the problem or implement the feature
3. Test your changes if possible
4. Create a commit with a clear message
5. Call task_complete when done

Be thorough but efficient. Focus on minimal, targeted fixes.`;

  const messages = [
    { role: "system", content: systemPrompt },
    { role: "user", content: "Please analyze and fix this issue." }
  ];

  let iterations = 0;
  const maxIterations = 20;

  while (iterations < maxIterations) {
    iterations++;

    const response = await openai.chat.completions.create({
      model: MODELS.reasoning,
      messages,
      tools,
      max_completion_tokens: 4096
    });

    const choice = response.choices[0];
    messages.push(choice.message);

    // Check if done
    if (choice.finish_reason === "stop") {
      console.log(`[Agent] Completed after ${iterations} iterations`);
      return { success: true, message: choice.message.content };
    }

    // Process tool calls
    if (choice.message.tool_calls) {
      for (const toolCall of choice.message.tool_calls) {
        const name = toolCall.function.name;
        const args = JSON.parse(toolCall.function.arguments);

        console.log(`[Agent] Tool: ${name}`, args);
        const result = executeTool(name, args, workspace);

        messages.push({
          role: "tool",
          tool_call_id: toolCall.id,
          content: JSON.stringify(result)
        });

        // Check if task is complete
        if (name === "task_complete") {
          console.log(`[Agent] Task complete: ${result.summary}`);
          return { success: true, ...result };
        }
      }
    }
  }

  return { success: false, error: "Max iterations reached" };
}

// Process a single task
async function processTask(task) {
  console.log(`\n[Executor] Processing task ${task._id}`);
  console.log(`[Executor] Type: ${task.status}, Objective: ${task.objective}`);

  // Update status to running
  await convex.mutation("integrationRuns:updateRunStatus", {
    runId: task._id,
    status: "running"
  });

  try {
    // For demo, use current workspace
    // In production, would clone the startup's repo
    const workspace = process.cwd();

    const result = await runAgent(task, workspace);

    if (result.success) {
      await convex.mutation("integrationRuns:updateRunStatus", {
        runId: task._id,
        status: "completed",
        result: {
          summary: result.summary,
          pr_url: result.pr_url
        }
      });
      console.log(`[Executor] Task completed successfully`);
    } else {
      await convex.mutation("integrationRuns:updateRunStatus", {
        runId: task._id,
        status: "failed",
        error: result.error
      });
      console.log(`[Executor] Task failed: ${result.error}`);
    }
  } catch (e) {
    console.error(`[Executor] Error:`, e);
    await convex.mutation("integrationRuns:updateRunStatus", {
      runId: task._id,
      status: "failed",
      error: e.message
    });
  }
}

// Main loop
async function main() {
  console.log("=".repeat(50));
  console.log("GIMIL AGENT EXECUTOR");
  console.log("=".repeat(50));
  console.log(`Convex URL: ${CONVEX_URL}`);
  console.log(`Poll interval: ${POLL_INTERVAL}ms`);
  console.log("Waiting for tasks...\n");

  while (true) {
    try {
      // Fetch pending work
      const pending = await convex.query("integrationRuns:listPendingWork", {});

      if (pending.length > 0) {
        console.log(`[Executor] Found ${pending.length} pending tasks`);

        // Process first task
        const task = pending[0];
        await processTask(task);
      }
    } catch (e) {
      console.error("[Executor] Poll error:", e.message);
    }

    // Wait before next poll
    await new Promise(resolve => setTimeout(resolve, POLL_INTERVAL));
  }
}

// Run if called directly
if (process.argv[1].includes("agent_executor")) {
  main().catch(console.error);
}

export { runAgent, processTask };
