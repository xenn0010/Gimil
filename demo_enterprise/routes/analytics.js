import express from 'express';

const router = express.Router();

/**
 * Analytics Routes
 * 
 * BUGGY CODE:
 * 1. BUG: calculateGrowth has a Division by Zero risk if initialValue is missing.
 * 2. BUG: getGlobalForecast has a race condition simulation.
 * 3. BUG: Memory leak simulation in getAuditLogs.
 */

// Memory leak simulation
let leak = [];

router.get('/performance', (req, res) => {
  try {
    const data = {
      cpuUsage: Math.floor(Math.random() * 30 + 10),
      memoryUsage: Math.floor(Math.random() * 40 + 20),
      throughput: "1.2GB/s",
      nodes: 12
    };
    res.json(data);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.get('/growth', (req, res) => {
  try {
    const { initial, current } = req.query;

    // BUG: No check for zero or missing initial value
    const growth = ((current - initial) / initial) * 100;

    if (isNaN(growth)) {
      throw new Error("Calculation failure: NaN result");
    }

    res.json({ growth: growth.toFixed(2) + "%" });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.get('/audit-logs', (req, res) => {
  // BUG: Intentional memory leak - grows every time it's called
  for (let i = 0; i < 1000; i++) {
    leak.push({ timestamp: Date.now(), data: "enterprise_audit_log_entry_0x" + Math.random() });
  }

  res.json({
    message: "Logs retrieved",
    count: leak.length,
    status: leak.length > 50000 ? "CRITICAL_MEMORY_PRESSURE" : "OK"
  });
});

export { router as analyticsRoutes };
