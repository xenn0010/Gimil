/**
 * Gimil FDE Agent - Full OpenClaw Integration
 *
 * Uses OpenAI for reasoning with full git/GitHub capabilities.
 * Creates branches, commits changes, and opens PRs.
 */

import OpenAI from 'openai';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { execSync } from 'child_process';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WORKSPACE = path.join(__dirname, '..');

// Check for API key
const HAS_API_KEY = !!process.env.OPENAI_API_KEY;

// Real OpenAI client
const openai = HAS_API_KEY ? new OpenAI({ apiKey: process.env.OPENAI_API_KEY }) : null;

// Model config
const MODEL = 'gpt-4o';

// Full tool set - matching gimil_agent.mjs
const tools = [
  {
    type: 'function',
    function: {
      name: 'read_file',
      description: 'Read contents of a source file',
      parameters: {
        type: 'object',
        properties: { path: { type: 'string', description: 'File path relative to workspace' } },
        required: ['path']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'write_file',
      description: 'Write/update a source file with new content',
      parameters: {
        type: 'object',
        properties: {
          path: { type: 'string', description: 'File path relative to workspace' },
          content: { type: 'string', description: 'Full file content to write' }
        },
        required: ['path', 'content']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'list_files',
      description: 'List files in a directory',
      parameters: {
        type: 'object',
        properties: { path: { type: 'string', description: 'Directory path' } }
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'search_code',
      description: 'Search for a pattern in the codebase',
      parameters: {
        type: 'object',
        properties: { pattern: { type: 'string', description: 'Search pattern' } },
        required: ['pattern']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'run_command',
      description: 'Run a shell command (npm test, etc)',
      parameters: {
        type: 'object',
        properties: { command: { type: 'string', description: 'Command to execute' } },
        required: ['command']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'git_status',
      description: 'Get git status of the repository',
      parameters: { type: 'object', properties: {} }
    }
  },
  {
    type: 'function',
    function: {
      name: 'git_diff',
      description: 'Get git diff of changes',
      parameters: {
        type: 'object',
        properties: { file: { type: 'string', description: 'Specific file to diff (optional)' } }
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'git_branch',
      description: 'Create and checkout a new branch',
      parameters: {
        type: 'object',
        properties: { name: { type: 'string', description: 'Branch name' } },
        required: ['name']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'git_commit',
      description: 'Stage and commit changes with a message',
      parameters: {
        type: 'object',
        properties: {
          message: { type: 'string', description: 'Commit message' },
          files: { type: 'array', items: { type: 'string' }, description: 'Files to add (optional, defaults to all changed)' }
        },
        required: ['message']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'create_pr',
      description: 'Push branch and create a GitHub pull request',
      parameters: {
        type: 'object',
        properties: {
          title: { type: 'string', description: 'PR title' },
          body: { type: 'string', description: 'PR description with details of changes' },
          base: { type: 'string', description: 'Base branch (default: main)' }
        },
        required: ['title', 'body']
      }
    }
  }
];

/**
 * Execute a tool and return the result
 */
function executeTool(name, args) {
  const fullPath = (p) => path.resolve(WORKSPACE, p || '.');

  try {
    switch (name) {
      case 'read_file':
        return fs.readFileSync(fullPath(args.path), 'utf-8');

      case 'write_file':
        const dir = path.dirname(fullPath(args.path));
        if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
        fs.writeFileSync(fullPath(args.path), args.content);
        return `Successfully wrote ${args.path} (${args.content.length} bytes)`;

      case 'list_files':
        return execSync(`ls -la ${fullPath(args.path || '.')}`, { cwd: WORKSPACE, encoding: 'utf-8' });

      case 'search_code':
        try {
          const result = execSync(
            `grep -rn "${args.pattern}" . --include="*.js" --include="*.ts" --include="*.jsx" --include="*.tsx" | head -30`,
            { cwd: WORKSPACE, encoding: 'utf-8' }
          );
          return result || 'No matches found';
        } catch {
          return 'No matches found';
        }

      case 'run_command':
        return execSync(args.command, { cwd: WORKSPACE, encoding: 'utf-8', timeout: 60000 });

      case 'git_status':
        return execSync('git status', { cwd: WORKSPACE, encoding: 'utf-8' });

      case 'git_diff':
        const diffCmd = args.file ? `git diff ${args.file}` : 'git diff';
        const diff = execSync(diffCmd, { cwd: WORKSPACE, encoding: 'utf-8' });
        return diff || 'No changes';

      case 'git_branch':
        // First check if branch exists
        try {
          execSync(`git rev-parse --verify ${args.name}`, { cwd: WORKSPACE, encoding: 'utf-8', stdio: 'pipe' });
          execSync(`git checkout ${args.name}`, { cwd: WORKSPACE, encoding: 'utf-8' });
          return `Switched to existing branch: ${args.name}`;
        } catch {
          execSync(`git checkout -b ${args.name}`, { cwd: WORKSPACE, encoding: 'utf-8' });
          return `Created and switched to new branch: ${args.name}`;
        }

      case 'git_commit':
        const files = args.files?.join(' ') || '.';
        execSync(`git add ${files}`, { cwd: WORKSPACE, encoding: 'utf-8' });
        execSync(`git commit -m "${args.message.replace(/"/g, '\\"')}"`, { cwd: WORKSPACE, encoding: 'utf-8' });
        return `Committed: ${args.message}`;

      case 'create_pr':
        const base = args.base || 'main';
        // Push the branch
        execSync('git push -u origin HEAD', { cwd: WORKSPACE, encoding: 'utf-8' });
        // Create PR using gh CLI
        const prBody = args.body.replace(/"/g, '\\"').replace(/\n/g, '\\n');
        const prResult = execSync(
          `gh pr create --title "${args.title.replace(/"/g, '\\"')}" --body "${prBody}" --base ${base}`,
          { cwd: WORKSPACE, encoding: 'utf-8' }
        );
        return `PR Created: ${prResult.trim()}`;

      default:
        return `Unknown tool: ${name}`;
    }
  } catch (e) {
    return `Error: ${e.message}`;
  }
}

/**
 * Analyze errors using OpenAI
 */
export async function analyzeErrors(errors) {
  if (!HAS_API_KEY) {
    return 'Gimil Analysis: API key not configured. Set OPENAI_API_KEY in .env';
  }

  const errorSummary = errors.map(e => `- ${e.method} ${e.path}: ${e.error}`).join('\n');

  try {
    const response = await openai.chat.completions.create({
      model: MODEL,
      messages: [
        { role: 'system', content: 'You are Gimil, an expert code analyst. Analyze these runtime errors and identify root causes concisely.' },
        { role: 'user', content: `Analyze these errors:\n\n${errorSummary}` }
      ],
      max_tokens: 500
    });

    return response.choices[0].message.content;
  } catch (e) {
    return `Analysis failed: ${e.message}`;
  }
}

/**
 * Run the full Gimil FDE agent - creates branch, fixes bugs, commits, opens PR
 */
export async function* fixBugs(errors) {
  if (!HAS_API_KEY) {
    yield* runDemoMode(errors);
    return;
  }

  yield { type: 'status', message: 'Initializing Gimil FDE Agent...' };

  const errorSummary = errors.map(e => `- ${e.method} ${e.path}: ${e.error}`).join('\n');
  const branchName = `gimil/fix-bugs-${Date.now()}`;

  const systemPrompt = `You are Gimil, an autonomous Forward Deployed Engineer agent.

MISSION: Fix the following runtime errors and create a Pull Request with your changes.

ERRORS TO FIX:
${errorSummary}

WORKSPACE: ${WORKSPACE} (a Node.js/Express application)

WORKFLOW:
1. First, create a new git branch using git_branch with name "${branchName}"
2. Use list_files to understand the project structure
3. Read the buggy source files (look in routes/ directory)
4. Identify and fix each bug by writing corrected code
5. Use git_diff to review your changes
6. Use git_commit to commit with a descriptive message
7. Use create_pr to open a Pull Request with title "fix: Gimil auto-fix for runtime errors" and detailed body

ERROR ANALYSIS HINTS:
- "Invalid regular expression" = need to escape special regex characters in user input
- "modelShardId is not defined" = variable used before declaration, need to define it
- "NaN result" = division by zero or undefined arithmetic

Be thorough. Fix ALL the bugs. Create ONE PR with all fixes.`;

  const messages = [{
    role: 'user',
    content: 'Execute the full workflow: create branch, fix all bugs, commit, and open a PR. Start now.'
  }];

  const filesFixed = [];
  let prUrl = null;

  try {
    for (let turn = 0; turn < 25; turn++) {
      yield { type: 'thinking', content: `Agent reasoning... (turn ${turn + 1})` };

      const response = await openai.chat.completions.create({
        model: MODEL,
        messages: [{ role: 'system', content: systemPrompt }, ...messages],
        tools,
        tool_choice: 'auto'
      });

      const choice = response.choices[0];
      messages.push(choice.message);

      // Handle tool calls
      if (choice.message.tool_calls && choice.message.tool_calls.length > 0) {
        for (const toolCall of choice.message.tool_calls) {
          const name = toolCall.function.name;
          let args;
          try {
            args = JSON.parse(toolCall.function.arguments);
          } catch {
            args = {};
          }

          // Emit tool event
          yield {
            type: 'tool',
            name,
            args: name === 'write_file'
              ? { path: args.path, content: '[code content]' }
              : args
          };

          const result = executeTool(name, args);

          // Track specific events
          if (name === 'write_file' && !result.startsWith('Error')) {
            filesFixed.push(args.path);
            yield { type: 'file_fixed', path: args.path };
          }

          if (name === 'git_branch') {
            yield { type: 'branch_created', name: args.name };
          }

          if (name === 'git_commit') {
            yield { type: 'committed', message: args.message };
          }

          if (name === 'create_pr') {
            if (!result.startsWith('Error')) {
              prUrl = result.replace('PR Created: ', '').trim();
              yield { type: 'pr_created', url: prUrl };
            } else {
              yield { type: 'thinking', content: `PR creation failed: ${result}` };
            }
          }

          messages.push({
            role: 'tool',
            tool_call_id: toolCall.id,
            content: typeof result === 'string' ? result.substring(0, 8000) : JSON.stringify(result)
          });
        }
        continue;
      }

      // Agent finished
      if (choice.finish_reason === 'stop' || !choice.message.tool_calls) {
        const finalResponse = choice.message.content || 'Fixes applied.';
        yield { type: 'thinking', content: finalResponse.substring(0, 300) };
        yield {
          type: 'complete',
          summary: finalResponse,
          filesFixed: [...new Set(filesFixed)],
          prUrl
        };
        return;
      }
    }

    yield { type: 'complete', summary: 'Max iterations reached.', filesFixed, prUrl };
  } catch (e) {
    console.error('Gimil agent error:', e);
    yield { type: 'error', message: `Agent error: ${e.message}` };
  }
}

/**
 * Demo mode - simulates the agent with real file modifications
 */
async function* runDemoMode(errors) {
  yield { type: 'status', message: 'Running in DEMO MODE (set OPENAI_API_KEY for real AI)' };

  await sleep(500);
  const branchName = `gimil/demo-fix-${Date.now()}`;

  // Create branch
  yield { type: 'tool', name: 'git_branch', args: { name: branchName } };
  try {
    execSync(`git checkout -b ${branchName}`, { cwd: WORKSPACE, encoding: 'utf-8' });
    yield { type: 'branch_created', name: branchName };
  } catch (e) {
    yield { type: 'thinking', content: `Branch creation skipped: ${e.message}` };
  }

  await sleep(600);
  yield { type: 'tool', name: 'list_files', args: { path: '.' } };
  yield { type: 'thinking', content: 'Found: routes/, services/, middleware/, data/' };

  await sleep(500);
  yield { type: 'tool', name: 'read_file', args: { path: 'routes/inventory.js' } };
  yield { type: 'thinking', content: 'Bug found: Line 23 - RegExp(q) crashes on special characters like "("' };

  await sleep(500);
  yield { type: 'tool', name: 'read_file', args: { path: 'routes/ai.js' } };
  yield { type: 'thinking', content: 'Bug found: Line 34 - modelShardId referenced before definition' };

  // Actually fix inventory.js
  await sleep(600);
  try {
    const invPath = path.join(WORKSPACE, 'routes/inventory.js');
    let content = fs.readFileSync(invPath, 'utf-8');

    if (content.includes('new RegExp(q,') && !content.includes('escapeRegex')) {
      // Add escape function and fix the regex
      const escapeFunc = `
// Gimil Fix: Escape special regex characters
function escapeRegex(str) {
  return str.replace(/[.*+?^\${}()|[\\]\\\\]/g, '\\\\$&');
}
`;
      content = content.replace(
        "import express from 'express';",
        "import express from 'express';" + escapeFunc
      );
      content = content.replace(
        /new RegExp\(q,\s*'i'\)/g,
        "new RegExp(escapeRegex(q), 'i')"
      );
      fs.writeFileSync(invPath, content);
      yield { type: 'tool', name: 'write_file', args: { path: 'routes/inventory.js' } };
      yield { type: 'file_fixed', path: 'routes/inventory.js' };
    }
  } catch (e) {
    yield { type: 'thinking', content: `Could not fix inventory.js: ${e.message}` };
  }

  // Actually fix ai.js
  await sleep(500);
  try {
    const aiPath = path.join(WORKSPACE, 'routes/ai.js');
    let content = fs.readFileSync(aiPath, 'utf-8');

    if (content.includes('modelShardId') && !content.includes("const modelShardId = ")) {
      content = content.replace(
        "import express from 'express';",
        `import express from 'express';

// Gimil Fix: Define modelShardId
const modelShardId = process.env.MODEL_SHARD_ID || 'shard-primary-001';`
      );
      fs.writeFileSync(aiPath, content);
      yield { type: 'tool', name: 'write_file', args: { path: 'routes/ai.js' } };
      yield { type: 'file_fixed', path: 'routes/ai.js' };
    }
  } catch (e) {
    yield { type: 'thinking', content: `Could not fix ai.js: ${e.message}` };
  }

  // Git operations
  await sleep(500);
  yield { type: 'tool', name: 'git_diff', args: {} };
  yield { type: 'thinking', content: 'Changes ready: 2 files modified with bug fixes' };

  await sleep(400);
  try {
    execSync('git add .', { cwd: WORKSPACE });
    execSync('git commit -m "fix: Gimil auto-fix for runtime errors\\n\\n- Fixed regex injection in inventory search\\n- Added modelShardId definition in AI routes"', { cwd: WORKSPACE });
    yield { type: 'tool', name: 'git_commit', args: { message: 'fix: Gimil auto-fix for runtime errors' } };
    yield { type: 'committed', message: 'fix: Gimil auto-fix for runtime errors' };
  } catch (e) {
    yield { type: 'thinking', content: `Commit skipped: ${e.message}` };
  }

  // Try to create PR (will work if gh is configured)
  await sleep(400);
  try {
    execSync('git push -u origin HEAD', { cwd: WORKSPACE, encoding: 'utf-8' });
    const prResult = execSync(
      'gh pr create --title "fix: Gimil auto-fix for runtime errors" --body "## Summary\\n- Fixed regex injection vulnerability in inventory search\\n- Added missing modelShardId definition\\n\\n_Automated fix by Gimil FDE Agent_"',
      { cwd: WORKSPACE, encoding: 'utf-8' }
    );
    yield { type: 'tool', name: 'create_pr', args: { title: 'fix: Gimil auto-fix for runtime errors' } };
    yield { type: 'pr_created', url: prResult.trim() };
  } catch (e) {
    yield { type: 'thinking', content: `PR creation skipped (gh CLI not configured or no remote): ${e.message.substring(0, 100)}` };
  }

  await sleep(300);
  yield {
    type: 'complete',
    summary: 'Demo mode: Fixed 2 bugs (inventory.js, ai.js), committed changes, attempted PR creation.',
    filesFixed: ['routes/inventory.js', 'routes/ai.js'],
    prUrl: null
  };
}

function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

/**
 * Get current error count
 */
export function getErrorCount() {
  return global.errorLog?.length || 0;
}

/**
 * Execute a custom task - no PR creation, direct modifications
 */
export async function* executeTask(task) {
  if (!HAS_API_KEY) {
    yield* runDemoTask(task);
    return;
  }

  yield { type: 'status', message: 'Initializing Gimil FDE Agent...' };
  yield { type: 'thinking', content: `Task: ${task}` };

  const systemPrompt = `You are Gimil, an autonomous Forward Deployed Engineer agent.

MISSION: Execute the following task directly in the codebase.

TASK: ${task}

WORKSPACE: ${WORKSPACE} (a Node.js/Express application with routes/, services/, middleware/, data/ directories)

IMPORTANT RULES:
1. Make changes DIRECTLY - no need to create branches or PRs
2. Use the tools to read, understand, and modify the code
3. Be thorough and complete the task fully
4. After making changes, verify they work by reading the modified files

AVAILABLE FILES:
- routes/inventory.js - Inventory management endpoints
- routes/analytics.js - Analytics and reporting endpoints
- routes/ai.js - AI inference endpoints
- services/gimil.js - This agent's code
- data/inventory.json - Sample inventory data

Start by exploring the codebase, then make the necessary changes.`;

  const messages = [{
    role: 'user',
    content: `Execute this task: ${task}`
  }];

  const filesModified = [];

  try {
    for (let turn = 0; turn < 20; turn++) {
      yield { type: 'thinking', content: `Agent reasoning... (turn ${turn + 1})` };

      const response = await openai.chat.completions.create({
        model: MODEL,
        messages: [{ role: 'system', content: systemPrompt }, ...messages],
        tools,
        tool_choice: 'auto'
      });

      const choice = response.choices[0];
      messages.push(choice.message);

      // Handle tool calls
      if (choice.message.tool_calls && choice.message.tool_calls.length > 0) {
        for (const toolCall of choice.message.tool_calls) {
          const name = toolCall.function.name;
          let args;
          try {
            args = JSON.parse(toolCall.function.arguments);
          } catch {
            args = {};
          }

          // Emit tool event
          yield {
            type: 'tool',
            name,
            args: name === 'write_file'
              ? { path: args.path, content: '[code content]' }
              : args
          };

          const result = executeTool(name, args);

          // Track file modifications
          if (name === 'write_file' && !result.startsWith('Error')) {
            filesModified.push(args.path);
            yield { type: 'file_fixed', path: args.path };
          }

          messages.push({
            role: 'tool',
            tool_call_id: toolCall.id,
            content: typeof result === 'string' ? result.substring(0, 8000) : JSON.stringify(result)
          });
        }
        continue;
      }

      // Agent finished
      if (choice.finish_reason === 'stop' || !choice.message.tool_calls) {
        const finalResponse = choice.message.content || 'Task completed.';
        yield { type: 'thinking', content: finalResponse.substring(0, 300) };
        yield {
          type: 'complete',
          summary: finalResponse,
          filesModified: [...new Set(filesModified)]
        };
        return;
      }
    }

    yield { type: 'complete', summary: 'Max iterations reached.', filesModified };
  } catch (e) {
    console.error('Gimil agent error:', e);
    yield { type: 'error', message: `Agent error: ${e.message}` };
  }
}

/**
 * Demo mode for custom tasks
 */
async function* runDemoTask(task) {
  yield { type: 'status', message: 'Running in DEMO MODE (set OPENAI_API_KEY for real AI)' };
  yield { type: 'thinking', content: `Processing: ${task}` };

  await sleep(500);
  yield { type: 'tool', name: 'list_files', args: { path: '.' } };
  yield { type: 'thinking', content: 'Analyzing codebase structure...' };

  await sleep(400);

  // Simple pattern matching for demo
  const taskLower = task.toLowerCase();

  if (taskLower.includes('endpoint') || taskLower.includes('route') || taskLower.includes('api')) {
    yield { type: 'tool', name: 'read_file', args: { path: 'routes/inventory.js' } };
    await sleep(400);
    yield { type: 'thinking', content: 'Found routes file, adding new endpoint...' };

    // Add a simple endpoint
    try {
      const routePath = path.join(WORKSPACE, 'routes/inventory.js');
      let content = fs.readFileSync(routePath, 'utf-8');

      const newEndpoint = `
// Added by Gimil: ${task}
router.get('/gimil-demo', (req, res) => {
  res.json({
    message: 'Gimil added this endpoint!',
    task: '${task.replace(/'/g, "\\'")}',
    timestamp: Date.now()
  });
});

`;
      // Insert before the export
      content = content.replace(
        "export { router as inventoryRoutes };",
        newEndpoint + "export { router as inventoryRoutes };"
      );
      fs.writeFileSync(routePath, content);

      yield { type: 'tool', name: 'write_file', args: { path: 'routes/inventory.js' } };
      yield { type: 'file_fixed', path: 'routes/inventory.js' };
    } catch (e) {
      yield { type: 'thinking', content: `Could not modify file: ${e.message}` };
    }
  } else if (taskLower.includes('log') || taskLower.includes('debug')) {
    yield { type: 'tool', name: 'read_file', args: { path: 'server.js' } };
    await sleep(400);
    yield { type: 'thinking', content: 'Adding logging middleware...' };

    try {
      const serverPath = path.join(WORKSPACE, 'server.js');
      let content = fs.readFileSync(serverPath, 'utf-8');

      if (!content.includes('Gimil Request Logger')) {
        const logger = `
// Gimil Request Logger
app.use((req, res, next) => {
  console.log(\`[\${new Date().toISOString()}] \${req.method} \${req.path}\`);
  next();
});

`;
        content = content.replace(
          "app.use(express.json());",
          "app.use(express.json());\n" + logger
        );
        fs.writeFileSync(serverPath, content);

        yield { type: 'tool', name: 'write_file', args: { path: 'server.js' } };
        yield { type: 'file_fixed', path: 'server.js' };
      }
    } catch (e) {
      yield { type: 'thinking', content: `Could not modify file: ${e.message}` };
    }
  } else {
    yield { type: 'thinking', content: 'In demo mode, I can add endpoints or logging. Try: "add a health check endpoint" or "add request logging"' };
  }

  await sleep(300);
  yield {
    type: 'complete',
    summary: `Demo mode completed task: ${task}. Set OPENAI_API_KEY for full capabilities.`,
    filesModified: []
  };
}
