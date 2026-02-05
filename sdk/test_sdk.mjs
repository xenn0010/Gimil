/**
 * Test the Gimil JavaScript SDK
 */

import { Gimil } from "./javascript/gimil.js";

console.log("Testing Gimil JavaScript SDK...");
console.log("=".repeat(50));

// Create client with test API key
const gimil = new Gimil({
  apiKey: "fde_test1234_abcdefghijklmnop",
  autoCapture: false
});

// Test 1: Report an error
console.log("\n[1] Testing error reporting...");
try {
  const error = new TypeError("Test error: Invalid data format");
  error.stack = "TypeError: Invalid data format\n    at parseData (file.js:42)\n    at main (file.js:10)";

  const result = await gimil.reportError(error, {
    function: "parseData",
    broker_id: "BRK-456"
  });
  console.log("    Result:", JSON.stringify(result));
} catch (e) {
  console.log("    Error:", e.message);
}

// Test 2: Request a feature
console.log("\n[2] Testing feature request...");
try {
  const result = await gimil.requestFeature(
    "Add vision plan comparison",
    "Enterprise clients need to compare vision insurance plans",
    { priority: "medium" }
  );
  console.log("    Result:", JSON.stringify(result));
} catch (e) {
  console.log("    Error:", e.message);
}

// Test 3: Run a mission
console.log("\n[3] Testing mission run...");
try {
  const result = await gimil.runMission(
    "Optimize database queries",
    { payload: { files: ["src/db.js", "src/queries.js"] } }
  );
  console.log("    Result:", JSON.stringify(result));
} catch (e) {
  console.log("    Error:", e.message);
}

// Test 4: Wrap function
console.log("\n[4] Testing gimil.wrap()...");
const buggyFunction = async () => {
  throw new Error("Simulated JS bug!");
};

const safeFn = gimil.wrap(buggyFunction);
try {
  await safeFn();
} catch (e) {
  console.log("    Error was caught and reported (wrap works)");
}

console.log("\n" + "=".repeat(50));
console.log("SDK tests complete!");
