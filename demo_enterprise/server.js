/**
 * Enterprise Inventory Management API
 *
 * This is a messy enterprise codebase with real bugs that Gimil will fix.
 */

import 'dotenv/config';
import express from 'express';
import cors from 'cors';
import { inventoryRoutes } from './routes/inventory.js';
import { analyticsRoutes } from './routes/analytics.js';
import { aiRoutes } from './routes/ai.js';
import { errorTracker, clearErrors } from './middleware/errorTracker.js';
import { fixBugs, analyzeErrors, executeTask } from './services/gimil.js';

const app = express();
const PORT = process.env.PORT || 5174;

app.use(cors());
app.use(express.json());

// Error tracking middleware - reports to Gimil
app.use(errorTracker);

// Routes
app.use('/api/inventory', inventoryRoutes);
app.use('/api/analytics', analyticsRoutes);
app.use('/api/ai', aiRoutes);

// Health check
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', timestamp: Date.now() });
});

// Gimil status endpoint - returns error count for bubble
app.get('/api/gimil/status', (req, res) => {
  const errors = global.errorLog || [];
  const recentErrors = errors.filter(e => Date.now() - e.timestamp < 300000); // 5 min window

  res.json({
    errorCount: recentErrors.length,
    errors: recentErrors,
    glowing: recentErrors.length >= 3
  });
});

// Trigger Gimil fix - Server-Sent Events for real-time updates
app.get('/api/gimil/fix-stream', async (req, res) => {
  const errors = global.errorLog || [];

  if (errors.length === 0) {
    res.json({ message: 'No errors to fix' });
    return;
  }

  // Set up SSE
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');
  res.setHeader('Access-Control-Allow-Origin', '*');

  const send = (data) => {
    res.write(`data: ${JSON.stringify(data)}\n\n`);
  };

  try {
    send({ type: 'start', errorCount: errors.length });

    // Run the fixer agent
    for await (const event of fixBugs(errors)) {
      send(event);

      // Small delay for visual effect
      await new Promise(r => setTimeout(r, 100));
    }

    // Clear errors after fix
    clearErrors();

    send({ type: 'done' });
  } catch (error) {
    send({ type: 'error', message: error.message });
  }

  res.end();
});

// Quick fix status check
app.post('/api/gimil/fix', async (req, res) => {
  const errors = global.errorLog || [];

  if (errors.length === 0) {
    return res.json({ message: 'No errors to fix', fixing: false });
  }

  res.json({
    fixing: true,
    streamUrl: '/api/gimil/fix-stream',
    errorCount: errors.length,
    errors: errors.slice(0, 5) // Preview of errors
  });
});

// Analyze errors without fixing
app.get('/api/gimil/analyze', async (req, res) => {
  try {
    const errors = global.errorLog || [];

    if (errors.length === 0) {
      return res.json({ analysis: 'No errors detected' });
    }

    const analysis = await analyzeErrors(errors);
    res.json({ analysis, errorCount: errors.length });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Clear all tracked errors
app.delete('/api/gimil/errors', (req, res) => {
  clearErrors();
  res.json({ message: 'Errors cleared' });
});

// Execute custom task - SSE stream
app.get('/api/gimil/task-stream', async (req, res) => {
  const task = req.query.task;

  if (!task) {
    res.status(400).json({ error: 'No task provided' });
    return;
  }

  // Set up SSE
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');
  res.setHeader('Access-Control-Allow-Origin', '*');

  const send = (data) => {
    res.write(`data: ${JSON.stringify(data)}\n\n`);
  };

  try {
    send({ type: 'start', task });

    // Run the task agent
    for await (const event of executeTask(task)) {
      send(event);
      await new Promise(r => setTimeout(r, 100));
    }

    send({ type: 'done' });
  } catch (error) {
    send({ type: 'error', message: error.message });
  }

  res.end();
});

app.listen(PORT, () => {
  console.log(`Enterprise API running on port ${PORT}`);
  console.log(`Gimil integration active`);
  console.log(`\nEndpoints:`);
  console.log(`  GET  /api/health - Health check`);
  console.log(`  GET  /api/inventory/products - List products`);
  console.log(`  GET  /api/inventory/search?q=... - Search (buggy)`);
  console.log(`  GET  /api/inventory/value - Calculate value (buggy)`);
  console.log(`  GET  /api/analytics/dashboard - Dashboard (buggy)`);
  console.log(`  GET  /api/gimil/status - Error status for bubble`);
  console.log(`  GET  /api/gimil/fix-stream - SSE stream for live fixing`);
});
