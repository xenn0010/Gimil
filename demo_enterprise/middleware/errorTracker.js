/**
 * Error Tracking Middleware
 *
 * Captures all errors and stores them for Gimil to analyze and fix.
 */

// Global error log
global.errorLog = [];

export function errorTracker(req, res, next) {
  // Wrap response to catch errors
  const originalJson = res.json.bind(res);

  res.json = function(body) {
    // Check if this is an error response
    if (res.statusCode >= 400 || body?.error) {
      const errorEntry = {
        id: `err_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
        timestamp: Date.now(),
        method: req.method,
        path: req.path,
        statusCode: res.statusCode,
        error: body?.error || body?.message || 'Unknown error',
        stack: body?.stack,
        request: {
          body: req.body,
          query: req.query,
          params: req.params
        }
      };

      global.errorLog.push(errorEntry);

      // Keep only last 50 errors
      if (global.errorLog.length > 50) {
        global.errorLog = global.errorLog.slice(-50);
      }

      console.log(`[GIMIL] Error captured: ${errorEntry.error}`);
    }

    return originalJson(body);
  };

  // Catch unhandled errors
  const originalEnd = res.end.bind(res);
  res.end = function(...args) {
    if (res.statusCode >= 500) {
      const errorEntry = {
        id: `err_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
        timestamp: Date.now(),
        method: req.method,
        path: req.path,
        statusCode: res.statusCode,
        error: 'Internal Server Error',
        request: {
          body: req.body,
          query: req.query
        }
      };
      global.errorLog.push(errorEntry);
    }
    return originalEnd(...args);
  };

  next();
}

export function getErrors() {
  return global.errorLog;
}

export function clearErrors() {
  global.errorLog = [];
}
