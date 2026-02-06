/**
 * Analytics Routes - Enterprise Business Intelligence
 *
 * CRITICAL BUGS:
 * 1. Division by zero in growth calculation
 * 2. Async callback hell with unhandled rejections
 * 3. Memory leak with closures holding large data
 * 4. Type confusion in aggregation
 * 5. Undefined method call on null
 * 6. Integer overflow risk
 * 7. Event emitter memory leak
 * 8. Callback not always called - data loss
 */

import express from 'express';
import { EventEmitter } from 'events';

const router = express.Router();

// BUG: Memory leak - closures holding references to large data
const reportCache = {};
let subscriptions = [];

// BUG: Event emitter without max listeners - memory leak warning
const analyticsEmitter = new EventEmitter();

// BUG: Global mutable state with no cleanup
let totalEvents = 0;
let sessionData = {};

// Performance metrics - BUG: Returns wrong data type
router.get('/performance', (req, res) => {
  try {
    // BUG: Forgot to convert string query param to number
    const nodeCount = req.query.nodes || "12";

    const data = {
      cpuUsage: Math.floor(Math.random() * 30 + 10),
      memoryUsage: Math.floor(Math.random() * 40 + 20),
      throughput: "1.2GB/s",
      // BUG: String concatenation instead of number multiplication
      totalCapacity: nodeCount * 100  // Will be NaN if nodeCount has letters
    };
    res.json(data);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Growth calculation - BUG: Division by zero
router.get('/growth', (req, res) => {
  try {
    const { initial, current } = req.query;

    // BUG: No check for zero, undefined, or non-numeric values
    // BUG: String subtraction/division produces NaN
    const growth = ((current - initial) / initial) * 100;

    // BUG: This check happens AFTER the division, too late
    if (initial === 0) {
      return res.status(400).json({ error: "Initial cannot be zero" });
    }

    res.json({ growth: growth.toFixed(2) + "%" });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Audit logs - BUG: Massive memory leak with closures
router.get('/audit-logs', (req, res) => {
  const largeData = new Array(10000).fill('x'.repeat(100));

  // BUG: Each call creates a new closure holding largeData forever
  subscriptions.push(() => {
    return largeData.filter(x => x.length > 0);
  });

  // BUG: reportCache grows indefinitely
  reportCache[Date.now()] = {
    logs: largeData.slice(0, 100),
    metadata: { timestamp: new Date(), size: largeData.length }
  };

  res.json({
    message: "Logs retrieved",
    cacheSize: Object.keys(reportCache).length,
    subscriptionCount: subscriptions.length,
    status: subscriptions.length > 100 ? "CRITICAL_MEMORY_PRESSURE" : "OK"
  });
});

// Aggregation endpoint - BUG: Type confusion and null pointer
router.post('/aggregate', (req, res) => {
  try {
    const { metrics, groupBy } = req.body;

    // BUG: Accessing .length on potentially undefined metrics
    if (metrics.length === 0) {
      return res.status(400).json({ error: "No metrics provided" });
    }

    // BUG: reduce on potentially undefined array
    const totals = metrics.reduce((acc, metric) => {
      // BUG: += on undefined initializes as NaN
      acc[metric.category] += metric.value;
      return acc;
    }, {});

    // BUG: Calling .toLowerCase() on potentially undefined groupBy
    const sortKey = groupBy.toLowerCase();

    res.json({
      totals,
      groupedBy: sortKey,
      count: metrics.length
    });
  } catch (error) {
    res.status(500).json({ error: `Aggregation failed: ${error.message}` });
  }
});

// Real-time subscription - BUG: Event emitter leak
router.get('/subscribe', (req, res) => {
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');

  // BUG: Adding listener without removing on disconnect - memory leak
  const handler = (data) => {
    res.write(`data: ${JSON.stringify(data)}\n\n`);
  };

  analyticsEmitter.on('metric', handler);
  totalEvents++;

  // BUG: No cleanup when client disconnects
  // Should have: req.on('close', () => analyticsEmitter.off('metric', handler));
});

// Emit test event
router.post('/emit', (req, res) => {
  const { metric, value } = req.body;

  // BUG: No validation - metric could be undefined
  analyticsEmitter.emit('metric', { metric, value, timestamp: Date.now() });

  res.json({ emitted: true, totalEvents });
});

// Session tracking - BUG: Callback not always called
router.post('/track', async (req, res) => {
  const { sessionId, event, data } = req.body;

  // BUG: Async function without try-catch
  // BUG: processEvent doesn't exist - ReferenceError
  const result = await processEvent(sessionId, event, data);

  // BUG: sessionData[sessionId] might not exist
  sessionData[sessionId].events.push(event);

  res.json({ tracked: true, result });
});

// Calculate ROI - BUG: Integer overflow and precision loss
router.get('/roi', (req, res) => {
  try {
    // BUG: parseInt without radix
    const investment = parseInt(req.query.investment);
    const returns = parseInt(req.query.returns);

    // BUG: Large numbers cause precision loss in JavaScript
    // BUG: No validation for NaN
    const roi = ((returns - investment) / investment) * 100;

    // BUG: Storing in session without checking if it exists
    sessionData.lastROI = roi;

    res.json({
      roi: roi.toFixed(4),
      investment,
      returns,
      // BUG: Potential integer overflow with large numbers
      projectedAnnual: investment * 365 * roi
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Export report - BUG: Synchronous heavy operation blocks event loop
router.get('/export-report', (req, res) => {
  try {
    // BUG: Blocking operation - generates huge string synchronously
    let report = "";
    for (let i = 0; i < 100000; i++) {
      report += `Row ${i}: ${JSON.stringify({ data: Math.random() })}\n`;
    }

    // BUG: Large response without streaming
    res.json({
      report,
      size: report.length,
      generated: new Date().toISOString()
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Forecast - BUG: Callback hell with unhandled errors
router.get('/forecast', (req, res) => {
  // BUG: Nested callbacks without error handling
  setTimeout(() => {
    // BUG: fetchHistoricalData doesn't exist
    fetchHistoricalData((data) => {
      // BUG: runModel doesn't exist
      runModel(data, (prediction) => {
        // BUG: saveResults doesn't exist
        saveResults(prediction, (saved) => {
          res.json({ forecast: prediction, saved });
        });
      });
    });
  }, 100);
});

export { router as analyticsRoutes };
