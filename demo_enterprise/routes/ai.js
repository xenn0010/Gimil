import express from 'express';

const router = express.Router();

/**
 * AI Inference Routes
 * 
 * BUGGY CODE:
 * 1. BUG: handleInference crashes on empty prompt.
 * 2. BUG: getModelStatus uses an undefined variable 'modelShardId'.
 */

router.post('/forecast', (req, res) => {
  try {
    const { prompt } = req.body;

    // BUG: Crashes if prompt is empty/null - length of undefined
    if (prompt.length === 0) {
      return res.status(400).json({ error: "Empty prompt" });
    }

    res.json({
      result: "AI Forecasting suggests 12% increase in Q3 inventory demand based on neural cluster MI300X shards.",
      confidence: 0.94
    });
  } catch (error) {
    res.status(500).json({ error: `AI Runtime Error: ${error.message}` });
  }
});

// Fixed: Define modelShardId
const modelShardId = 'shard-001';

router.get('/status', (req, res) => {
  try {
    // BUG: modelShardId is not defined
    const status = {
      model: "Gimil-Llama-3-Enterprise",
      shard: modelShardId, // ReferenceError
      active: true
    };
    res.json(status);
  } catch (error) {
    // This will be caught by the errorTracker middleware
    res.status(500).json({ error: `Hardware Mapping Error: ${error.message}` });
  }
});

export { router as aiRoutes };
