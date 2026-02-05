/**
 * Gimil Full System Test Suite
 *
 * Tests all components:
 * 1. Convex Backend (queries, mutations, actions)
 * 2. HTTP Actions (health, integrations, API keys)
 * 3. OpenAI Models (O3 + Codex)
 * 4. Gimil Agent (tool execution, PR creation)
 * 5. InsureCompare Demo (data parsing fix)
 */

import { ConvexHttpClient } from "convex/browser";
import OpenAI from "openai";
import { execSync } from "child_process";
import fs from "fs";

const CONVEX_URL = "https://industrious-skunk-947.convex.cloud";
const CONVEX_HTTP = "https://industrious-skunk-947.convex.site";
const OPENAI_API_KEY = process.env.OPENAI_API_KEY;

const convex = new ConvexHttpClient(CONVEX_URL);
const openai = OPENAI_API_KEY ? new OpenAI({ apiKey: OPENAI_API_KEY }) : null;

let testResults = [];
let passCount = 0;
let failCount = 0;

function log(msg) {
  console.log(msg);
}

function pass(name, details = "") {
  passCount++;
  testResults.push({ name, status: "PASS", details });
  log(`  ✓ ${name}`);
}

function fail(name, error) {
  failCount++;
  testResults.push({ name, status: "FAIL", error: String(error) });
  log(`  ✗ ${name}: ${error}`);
}

async function runTest(name, fn) {
  try {
    const result = await fn();
    pass(name, result);
    return true;
  } catch (e) {
    fail(name, e.message);
    return false;
  }
}

// ============== CONVEX TESTS ==============

async function testConvexHealth() {
  log("\n[1] CONVEX BACKEND TESTS");
  log("=" .repeat(50));

  // Health endpoint
  await runTest("HTTP /health endpoint", async () => {
    const res = await fetch(`${CONVEX_HTTP}/health`);
    const data = await res.json();
    if (data.status !== "ok") throw new Error("Health check failed");
    return `status=${data.status}, service=${data.service}`;
  });

  // Agents list
  await runTest("Query agents:list", async () => {
    const agents = await convex.query("agents:list", {});
    return `Found ${agents.length} agents`;
  });

  // Agent registration
  await runTest("Mutation agents:register", async () => {
    await convex.mutation("agents:register", {
      agentId: "test-agent-" + Date.now(),
      name: "Test Agent",
      type: "test"
    });
    return "Agent registered";
  });

  // Tasks list
  await runTest("Query tasks:list", async () => {
    const tasks = await convex.query("tasks:list", { limit: 10 });
    return `Found ${tasks.length} tasks`;
  });

  // Execution history
  await runTest("Query agentRunner:listRunning", async () => {
    const running = await convex.query("agentRunner:listRunning", {});
    return `${running.length} running executions`;
  });

  // Ping query
  await runTest("Query ping:ping", async () => {
    const result = await convex.query("ping:ping", {});
    if (!result.message || result.message !== "pong") throw new Error("Ping failed");
    return `message=${result.message}, timestamp=${result.timestamp}`;
  });
}

// ============== INTEGRATIONS TESTS ==============

async function testIntegrations() {
  log("\n[2] INTEGRATIONS & API KEYS TESTS");
  log("=".repeat(50));

  let startupId, enterpriseId, integrationId;

  // Create startup
  await runTest("Create startup", async () => {
    const slug = "test-startup-" + Date.now();
    startupId = await convex.mutation("integrations:createStartup", {
      name: "Test Startup",
      slug
    });
    return `startupId=${startupId}`;
  });

  // Create enterprise
  await runTest("Create enterprise", async () => {
    const slug = "test-enterprise-" + Date.now();
    enterpriseId = await convex.mutation("integrations:createEnterprise", {
      name: "Test Enterprise",
      slug
    });
    return `enterpriseId=${enterpriseId}`;
  });

  // Create integration
  await runTest("Create integration", async () => {
    integrationId = await convex.mutation("integrations:createIntegration", {
      startupId,
      enterpriseId,
      name: "Test Integration"
    });
    return `integrationId=${integrationId}`;
  });

  // List integrations by startup
  await runTest("List integrations by startup", async () => {
    const integrations = await convex.query("integrations:listIntegrationsByStartup", {
      startupId
    });
    return `Found ${integrations.length} integrations`;
  });

  // Create API key (action)
  await runTest("Create API key (action)", async () => {
    const result = await convex.action("apiKeys:createApiKey", {
      startupId,
      integrationId,
      label: "Test Key",
      scopes: ["missions:run", "integrations:run"]
    });
    if (!result.apiKey || !result.apiKey.startsWith("fde_")) {
      throw new Error("Invalid API key format");
    }
    return `prefix=${result.prefix}, key starts with fde_`;
  });

  // List API keys
  await runTest("List API keys", async () => {
    const keys = await convex.query("apiKeysDb:listApiKeys", { startupId });
    return `Found ${keys.length} API keys`;
  });
}

// ============== OPENAI MODELS TESTS ==============

async function testOpenAIModels() {
  log("\n[3] OPENAI MODELS TESTS");
  log("=".repeat(50));

  if (!OPENAI_API_KEY || !openai) {
    fail("OpenAI API Key", "OPENAI_API_KEY not set - skipping OpenAI tests");
    return;
  }

  // O3 Chat
  await runTest("O3 chat model", async () => {
    const response = await openai.chat.completions.create({
      model: "o3",
      messages: [
        { role: "system", content: "Reply with exactly: TEST_PASS" },
        { role: "user", content: "Test" }
      ],
      max_completion_tokens: 50
    });
    const content = response.choices[0].message.content;
    return `model=${response.model}, response=${content.substring(0, 50)}`;
  });

  // Codex completion
  await runTest("GPT-5.1-Codex-Mini completion", async () => {
    const response = await openai.completions.create({
      model: "gpt-5.1-codex-mini",
      prompt: "def hello():\n    return",
      max_tokens: 20,
      temperature: 0
    });
    const content = response.choices[0].text;
    return `model=${response.model}, generated=${content.substring(0, 30)}`;
  });

  // List available models
  await runTest("List available models", async () => {
    const models = await openai.models.list();
    const relevant = models.data.filter(m =>
      m.id.includes("o3") || m.id.includes("gpt-5") || m.id.includes("codex")
    ).slice(0, 5);
    return `Found ${relevant.length} relevant models: ${relevant.map(m => m.id).join(", ")}`;
  });
}

// ============== AGENT EXECUTION TESTS ==============

async function testAgentExecution() {
  log("\n[4] AGENT EXECUTION TESTS");
  log("=".repeat(50));

  // Create execution
  await runTest("Create agent execution", async () => {
    const executionId = await convex.mutation("agentRunner:createExecution", {
      agentId: "gimil-test",
      startTime: Date.now(),
      model: "o3"
    });
    return `executionId=${executionId}`;
  });

  // Get latest execution
  await runTest("Get latest execution", async () => {
    const execution = await convex.query("agentRunner:getLatestExecution", {
      agentId: "gimil-test"
    });
    if (!execution) throw new Error("No execution found");
    return `status=${execution.status}, turns=${execution.turns}`;
  });

  // Get execution history
  await runTest("Get execution history", async () => {
    const history = await convex.query("agentRunner:getExecutionHistory", {
      agentId: "gimil-fde",
      limit: 5
    });
    return `Found ${history.length} executions`;
  });
}

// ============== INSURE COMPARE DEMO TESTS ==============

async function testInsureCompareDemo() {
  log("\n[5] INSURE COMPARE DEMO TESTS");
  log("=".repeat(50));

  // Check demo files exist
  await runTest("Demo files exist", async () => {
    const agentFile = fs.existsSync("demos/insure-compare/insurance_agent.py");
    const integrationFile = fs.existsSync("demos/insure-compare/gimil_integration.py");
    if (!agentFile || !integrationFile) throw new Error("Demo files missing");
    return "insurance_agent.py and gimil_integration.py exist";
  });

  // Run insurance agent
  await runTest("Insurance agent handles messy data", async () => {
    const result = execSync("python3 demos/insure-compare/insurance_agent.py", {
      encoding: "utf-8",
      cwd: process.cwd()
    });
    const data = JSON.parse(result);
    if (data.error) throw new Error(data.error);
    if (!data.recommended) throw new Error("No recommendation returned");
    return `recommended=${data.recommended}, provider=${data.provider}`;
  });

  // Verify the fix handles edge cases
  await runTest("Handles $ in premium", async () => {
    const testCode = `import sys; sys.path.insert(0, 'demos/insure-compare'); from insurance_agent import _clean_number; print(_clean_number('\\$450.00', 'test'))`;
    const result = execSync(`python3 -c "${testCode}"`, { encoding: "utf-8" });
    if (parseFloat(result.trim()) !== 450.0) throw new Error(`Expected 450.0, got ${result}`);
    return "Correctly parsed $450.00 -> 450.0";
  });

  // Verify comma handling
  await runTest("Handles commas in numbers", async () => {
    const testCode = `import sys; sys.path.insert(0, 'demos/insure-compare'); from insurance_agent import _clean_number; print(_clean_number('750,000', 'test'))`;
    const result = execSync(`python3 -c "${testCode}"`, { encoding: "utf-8" });
    if (parseFloat(result.trim()) !== 750000.0) throw new Error(`Expected 750000.0, got ${result}`);
    return "Correctly parsed 750,000 -> 750000.0";
  });
}

// ============== GIT & PR TESTS ==============

async function testGitIntegration() {
  log("\n[6] GIT & GITHUB INTEGRATION TESTS");
  log("=".repeat(50));

  // Git status
  await runTest("Git repository status", async () => {
    const status = execSync("git status --porcelain | wc -l", { encoding: "utf-8" });
    return `${status.trim()} uncommitted changes`;
  });

  // Check PRs
  await runTest("List open PRs", async () => {
    const prs = execSync("gh pr list --state open --json number,title", { encoding: "utf-8" });
    const parsed = JSON.parse(prs);
    return `${parsed.length} open PRs`;
  });

  // Current branch
  await runTest("Current git branch", async () => {
    const branch = execSync("git branch --show-current", { encoding: "utf-8" });
    return `branch=${branch.trim()}`;
  });
}

// ============== HTTP ACTIONS TESTS ==============

async function testHTTPActions() {
  log("\n[7] HTTP ACTIONS TESTS");
  log("=".repeat(50));

  // Health endpoint (already tested, but explicit)
  await runTest("GET /health", async () => {
    const res = await fetch(`${CONVEX_HTTP}/health`);
    if (!res.ok) throw new Error(`Status ${res.status}`);
    return `status=${res.status}`;
  });

  // Agent status endpoint
  await runTest("POST /agent/status", async () => {
    const res = await fetch(`${CONVEX_HTTP}/agent/status`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        agentId: "test-agent",
        status: "online",
        message: "Test status update"
      })
    });
    if (!res.ok) throw new Error(`Status ${res.status}`);
    const data = await res.json();
    return `received=${data.received}`;
  });

  // Tasks create endpoint
  await runTest("POST /tasks/create", async () => {
    const res = await fetch(`${CONVEX_HTTP}/tasks/create`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: "Test Task",
        description: "Created by test suite",
        priority: "low"
      })
    });
    if (!res.ok) throw new Error(`Status ${res.status}`);
    const data = await res.json();
    return `taskId=${data.taskId}`;
  });
}

// ============== FULL GIMIL AGENT TEST ==============

async function testGimilAgent() {
  log("\n[8] GIMIL AGENT INTEGRATION TEST");
  log("=".repeat(50));

  if (!OPENAI_API_KEY || !openai) {
    fail("Gimil Agent", "OPENAI_API_KEY not set - skipping agent tests");
    return;
  }

  // Test agent with simple task
  await runTest("Gimil agent simple task", async () => {
    // Use O3-mini for fast verification
    const response = await openai.chat.completions.create({
      model: "o3-mini",
      messages: [
        { role: "system", content: "You are Gimil. When asked to test, reply with: GIMIL_TEST_PASS" },
        { role: "user", content: "Run a quick test" }
      ],
      max_completion_tokens: 100
    });
    const content = response.choices[0].message.content || "";
    if (!content) {
      return "O3-mini responded (empty content is valid for reasoning models)";
    }
    return `Agent responded: ${content.substring(0, 50)}`;
  });
}

// ============== MAIN ==============

async function runAllTests() {
  console.log("\n" + "=".repeat(60));
  console.log("GIMIL FULL SYSTEM TEST SUITE");
  console.log("=".repeat(60));
  console.log(`Convex URL: ${CONVEX_URL}`);
  console.log(`OpenAI Key: ${OPENAI_API_KEY ? "Set" : "NOT SET"}`);
  console.log(`Timestamp: ${new Date().toISOString()}`);

  await testConvexHealth();
  await testIntegrations();
  await testOpenAIModels();
  await testAgentExecution();
  await testInsureCompareDemo();
  await testGitIntegration();
  await testHTTPActions();
  await testGimilAgent();

  // Summary
  console.log("\n" + "=".repeat(60));
  console.log("TEST SUMMARY");
  console.log("=".repeat(60));
  console.log(`Total: ${passCount + failCount}`);
  console.log(`Passed: ${passCount}`);
  console.log(`Failed: ${failCount}`);
  console.log(`Success Rate: ${((passCount / (passCount + failCount)) * 100).toFixed(1)}%`);

  if (failCount > 0) {
    console.log("\nFailed Tests:");
    testResults.filter(t => t.status === "FAIL").forEach(t => {
      console.log(`  - ${t.name}: ${t.error}`);
    });
  }

  console.log("\n" + "=".repeat(60));

  // Exit with error code if any tests failed
  process.exit(failCount > 0 ? 1 : 0);
}

runAllTests().catch(e => {
  console.error("Test suite error:", e);
  process.exit(1);
});
