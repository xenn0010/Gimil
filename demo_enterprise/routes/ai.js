/**
 * AI Inference Routes - Enterprise ML Platform
 *
 * CRITICAL BUGS:
 * 1. Undefined variable reference (modelShardId)
 * 2. Null pointer on empty request body
 * 3. Hardcoded credentials in source
 * 4. Async/await without error handling
 * 5. Prototype pollution vulnerability
 * 6. Infinite loop potential
 */

import express from 'express';

// Gimil Fix: Define modelShardId
const modelShardId = process.env.MODEL_SHARD_ID || 'shard-primary-001';

const router = express.Router();

// BUG: Hardcoded API key in source code - security vulnerability
const API_KEY = "sk-enterprise-12345-LEAKED-KEY-DO-NOT-COMMIT";

// BUG: Global mutable state - not thread safe
let inferenceCount = 0;
let lastError = null;

// AI Forecast endpoint - BUG: Null pointer exception
router.post('/forecast', (req, res) => {
  try {
    const { prompt, temperature, maxTokens } = req.body;

    // BUG: Accessing .length on potentially undefined/null prompt
    // This crashes if prompt is missing from request body
    if (prompt.length === 0) {
      return res.status(400).json({ error: "Empty prompt" });
    }

    // BUG: No validation on temperature - could be string or out of range
    const temp = temperature || 0.7;

    // BUG: maxTokens used without parsing - could be string "100" which behaves differently
    inferenceCount++;

    res.json({
      result: "AI Forecasting suggests 12% increase in Q3 inventory demand.",
      confidence: 0.94,
      tokensUsed: maxTokens,
      temperature: temp
    });
  } catch (error) {
    lastError = error;
    res.status(500).json({ error: `AI Runtime Error: ${error.message}` });
  }
});

// Model status - BUG: Undefined variable
router.get('/status', (req, res) => {
  try {
    // BUG: modelShardId is referenced but never defined
    // This will throw: ReferenceError: modelShardId is not defined
    const status = {
      model: "Gimil-Llama-3-Enterprise",
      shard: modelShardId,
      active: true,
      inferenceCount: inferenceCount
    };
    res.json(status);
  } catch (error) {
    res.status(500).json({ error: `Hardware Mapping Error: ${error.message}` });
  }
});

// Configure model - BUG: Prototype pollution
router.post('/configure', (req, res) => {
  try {
    const config = {};

    // BUG: Prototype pollution vulnerability
    // Attacker can send {"__proto__": {"isAdmin": true}}
    for (const key in req.body) {
      config[key] = req.body[key];
    }

    res.json({ message: "Configuration updated", config });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Batch inference - BUG: Unhandled promise and potential infinite loop
router.post('/batch', async (req, res) => {
  const { prompts, retryOnFailure } = req.body;

  // BUG: No try-catch around async code
  // BUG: If retryOnFailure is true and processBatch always fails, this loops forever
  let results = [];
  let attempts = 0;

  while (results.length === 0) {
    // BUG: processBatch is not defined - ReferenceError
    results = await processBatch(prompts);

    if (results.length === 0 && retryOnFailure) {
      attempts++;
      // BUG: No max retry limit - infinite loop if it keeps failing
      continue;
    }
    break;
  }

  res.json({ results, attempts });
});

// Stream inference - BUG: Resource leak
router.get('/stream/:sessionId', (req, res) => {
  // BUG: EventSource created but never cleaned up on disconnect
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');

  const interval = setInterval(() => {
    // BUG: Interval never cleared if client disconnects
    res.write(`data: ${JSON.stringify({ token: "thinking...", time: Date.now() })}\n\n`);
  }, 100);

  // BUG: No cleanup on connection close - memory/resource leak
});

// Get metrics - BUG: Exposes sensitive info
router.get('/metrics', (req, res) => {
  // BUG: Exposes internal API key in response
  res.json({
    inferenceCount,
    lastError: lastError?.message,
    apiKeyPrefix: API_KEY.substring(0, 20),  // BUG: Leaking part of API key
    memoryUsage: process.memoryUsage()
  });
});

export { router as aiRoutes };
