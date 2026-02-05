/**
 * Gimil Agent - Full FDE with Tools
 *
 * OpenClaw + Convex + Git/GitHub capabilities
 * Uses O3 for reasoning, Codex for code generation
 */

import OpenAI from "openai";
import { ConvexHttpClient } from "convex/browser";
import { execSync } from "child_process";
import fs from "fs";
import path from "path";

const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });
const convex = new ConvexHttpClient("https://industrious-skunk-947.convex.cloud");

const MODELS = { chat: "o3", coding: "gpt-5.1-codex-mini" };
const WORKSPACE = process.env.WORKSPACE || process.cwd();

// ============== TOOLS ==============

const tools = [
  {
    type: "function",
    function: {
      name: "read_file",
      description: "Read contents of a file",
      parameters: {
        type: "object",
        properties: {
          path: { type: "string", description: "File path relative to workspace" }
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
          path: { type: "string", description: "File path relative to workspace" },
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
          path: { type: "string", description: "Directory path", default: "." }
        }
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
      name: "git_status",
      description: "Get git status of the repository",
      parameters: { type: "object", properties: {} }
    }
  },
  {
    type: "function",
    function: {
      name: "git_diff",
      description: "Get git diff of changes",
      parameters: {
        type: "object",
        properties: {
          file: { type: "string", description: "Specific file to diff (optional)" }
        }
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
          message: { type: "string", description: "Commit message" },
          files: { type: "array", items: { type: "string" }, description: "Files to add (optional, defaults to all)" }
        },
        required: ["message"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "git_branch",
      description: "Create and checkout a new branch",
      parameters: {
        type: "object",
        properties: {
          name: { type: "string", description: "Branch name" }
        },
        required: ["name"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "create_pr",
      description: "Create a GitHub pull request",
      parameters: {
        type: "object",
        properties: {
          title: { type: "string", description: "PR title" },
          body: { type: "string", description: "PR description" },
          base: { type: "string", description: "Base branch (default: main)" }
        },
        required: ["title", "body"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "search_code",
      description: "Search for pattern in codebase",
      parameters: {
        type: "object",
        properties: {
          pattern: { type: "string", description: "Search pattern (regex)" },
          path: { type: "string", description: "Directory to search in" }
        },
        required: ["pattern"]
      }
    }
  }
];

// ============== TOOL EXECUTION ==============

function executeTool(name, args) {
  const fullPath = (p) => path.resolve(WORKSPACE, p || ".");

  try {
    switch (name) {
      case "read_file":
        return fs.readFileSync(fullPath(args.path), "utf-8");

      case "write_file":
        fs.writeFileSync(fullPath(args.path), args.content);
        return `Wrote ${args.path}`;

      case "list_files":
        return execSync(`ls -la ${fullPath(args.path)}`, { encoding: "utf-8" });

      case "run_command":
        return execSync(args.command, { cwd: WORKSPACE, encoding: "utf-8", timeout: 30000 });

      case "git_status":
        return execSync("git status", { cwd: WORKSPACE, encoding: "utf-8" });

      case "git_diff":
        const diffCmd = args.file ? `git diff ${args.file}` : "git diff";
        return execSync(diffCmd, { cwd: WORKSPACE, encoding: "utf-8" }) || "No changes";

      case "git_commit":
        const files = args.files?.join(" ") || ".";
        execSync(`git add ${files}`, { cwd: WORKSPACE });
        execSync(`git commit -m "${args.message}"`, { cwd: WORKSPACE });
        return `Committed: ${args.message}`;

      case "git_branch":
        execSync(`git checkout -b ${args.name}`, { cwd: WORKSPACE });
        return `Created and checked out branch: ${args.name}`;

      case "create_pr":
        const base = args.base || "main";
        execSync(`git push -u origin HEAD`, { cwd: WORKSPACE });
        const prResult = execSync(
          `gh pr create --title "${args.title}" --body "${args.body}" --base ${base}`,
          { cwd: WORKSPACE, encoding: "utf-8" }
        );
        return prResult;

      case "search_code":
        const searchPath = args.path || ".";
        return execSync(`grep -rn "${args.pattern}" ${searchPath} --include="*.ts" --include="*.js" --include="*.py" --include="*.tsx" --include="*.jsx" | head -50`,
          { cwd: WORKSPACE, encoding: "utf-8" }) || "No matches";

      default:
        return `Unknown tool: ${name}`;
    }
  } catch (e) {
    return `Error: ${e.message}`;
  }
}

// ============== AGENT LOOP ==============

async function runGimilAgent(task) {
  const systemPrompt = `You are Gimil, an autonomous Forward Deployed Engineer agent.

You have access to tools for:
- Reading and writing files
- Running shell commands
- Git operations (status, diff, commit, branch)
- Creating GitHub pull requests
- Searching code

When given a task:
1. Analyze what needs to be done
2. Use tools to investigate the codebase
3. Make necessary changes
4. Commit and create a PR if requested

Be thorough but efficient. Always verify your changes work before committing.
Current workspace: ${WORKSPACE}`;

  console.log(`\n${"=".repeat(60)}`);
  console.log(`GIMIL FDE Agent`);
  console.log(`Task: ${task}`);
  console.log(`${"=".repeat(60)}\n`);

  // Register with Convex
  await convex.mutation("agents:register", { agentId: "gimil-fde", name: "Gimil FDE", type: "fde" });
  const executionId = await convex.mutation("agentRunner:createExecution", {
    agentId: "gimil-fde", startTime: Date.now(), model: MODELS.chat
  });

  const messages = [{ role: "user", content: task }];
  let totalToolCalls = 0;

  for (let turn = 0; turn < 20; turn++) {
    console.log(`\n--- Turn ${turn + 1} ---`);
    await convex.mutation("agentRunner:addLog", { executionId, level: "info", message: `Turn ${turn + 1}` });

    const response = await openai.chat.completions.create({
      model: MODELS.chat,
      messages: [{ role: "system", content: systemPrompt }, ...messages],
      tools,
      max_completion_tokens: 4096
    });

    const choice = response.choices[0];
    messages.push(choice.message);

    // Handle tool calls
    if (choice.message.tool_calls) {
      for (const toolCall of choice.message.tool_calls) {
        const name = toolCall.function.name;
        const args = JSON.parse(toolCall.function.arguments);

        console.log(`[Tool] ${name}(${JSON.stringify(args).substring(0, 100)}...)`);
        await convex.mutation("agentRunner:addLog", {
          executionId, level: "tool", message: `${name}: ${JSON.stringify(args).substring(0, 200)}`
        });

        const result = executeTool(name, args);
        console.log(`[Result] ${result.substring(0, 200)}...`);

        messages.push({
          role: "tool",
          tool_call_id: toolCall.id,
          content: result.substring(0, 10000) // Limit result size
        });
        totalToolCalls++;
      }
      continue; // Process tool results
    }

    // Check for completion
    if (choice.finish_reason === "stop") {
      const finalResponse = choice.message.content;
      console.log(`\n[Complete] ${finalResponse}`);

      await convex.mutation("agentRunner:updateExecution", {
        executionId,
        endTime: Date.now(),
        status: "completed",
        turns: turn + 1,
        toolCalls: totalToolCalls,
        finalResponse: finalResponse?.substring(0, 1000)
      });

      return { success: true, response: finalResponse, toolCalls: totalToolCalls, executionId };
    }
  }

  return { success: false, error: "Max turns reached" };
}

// ============== MAIN ==============

const task = process.argv[2] || `
Look at the Gimil convex folder and add a simple "ping" query function that returns "pong" with a timestamp.
Then commit the change and create a PR titled "feat(convex): Add ping health check query".
`;

runGimilAgent(task).then(result => {
  console.log("\n" + "=".repeat(60));
  console.log("Result:", result.success ? "SUCCESS" : "FAILED");
  console.log("Tool calls:", result.toolCalls);
  console.log("Execution:", result.executionId);
}).catch(console.error);
