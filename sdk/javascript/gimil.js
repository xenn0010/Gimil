/**
 * Gimil SDK for JavaScript/TypeScript
 *
 * Install: npm install gimil
 * Usage:
 *   import { Gimil } from 'gimil';
 *
 *   const gimil = new Gimil({ apiKey: 'fde_xxx' });
 *
 *   // Report errors
 *   try {
 *     riskyOperation();
 *   } catch (e) {
 *     gimil.reportError(e);
 *   }
 *
 *   // Or use wrapper
 *   const safeOp = gimil.wrap(riskyOperation);
 */

const DEFAULT_URL = "https://industrious-skunk-947.convex.site";

class GimilError extends Error {
  constructor(message) {
    super(message);
    this.name = "GimilError";
  }
}

class Gimil {
  constructor(options = {}) {
    this.apiKey = options.apiKey || process.env.GIMIL_API_KEY;

    if (!this.apiKey) {
      throw new GimilError(
        "API key required. Set GIMIL_API_KEY or pass apiKey option."
      );
    }

    if (!this.apiKey.startsWith("fde_")) {
      throw new GimilError("Invalid API key format. Must start with 'fde_'");
    }

    this.baseUrl = options.baseUrl || process.env.GIMIL_URL || DEFAULT_URL;
    this.context = options.context || {};
    this.autoCapture = options.autoCapture !== false;

    if (this.autoCapture && typeof process !== "undefined") {
      this._installErrorHandlers();
    }
  }

  _installErrorHandlers() {
    // Node.js uncaught exception handler
    if (typeof process !== "undefined" && process.on) {
      process.on("uncaughtException", (error) => {
        this.reportError(error, { uncaught: true });
      });

      process.on("unhandledRejection", (reason) => {
        const error = reason instanceof Error ? reason : new Error(String(reason));
        this.reportError(error, { unhandledRejection: true });
      });
    }

    // Browser error handler
    if (typeof window !== "undefined") {
      window.addEventListener("error", (event) => {
        this.reportError(event.error || new Error(event.message), {
          filename: event.filename,
          lineno: event.lineno,
          colno: event.colno,
        });
      });

      window.addEventListener("unhandledrejection", (event) => {
        const error =
          event.reason instanceof Error
            ? event.reason
            : new Error(String(event.reason));
        this.reportError(error, { unhandledRejection: true });
      });
    }
  }

  async reportError(error, context = {}) {
    const payload = {
      type: "error",
      error: {
        type: error.name || "Error",
        message: error.message,
        stack_trace: error.stack || "",
      },
      context: { ...this.context, ...context },
      timestamp: new Date().toISOString(),
      sdk: "javascript",
      sdk_version: "1.0.0",
    };

    return this._send("/integration/report", payload);
  }

  async requestFeature(title, description, options = {}) {
    const payload = {
      type: "feature_request",
      feature: {
        title,
        description,
        priority: options.priority || "medium",
      },
      context: { ...this.context, ...(options.context || {}) },
      timestamp: new Date().toISOString(),
      sdk: "javascript",
    };

    return this._send("/integration/feature", payload);
  }

  async runMission(objective, options = {}) {
    const body = {
      objective,
      payload: options.payload || {},
    };

    if (options.integrationId) {
      body.integrationId = options.integrationId;
    }

    return this._send("/integration/run", body);
  }

  async getStatus(runId) {
    return this._send("/integration/status", { runId });
  }

  async _send(endpoint, data) {
    const url = `${this.baseUrl}${endpoint}`;

    try {
      const response = await fetch(url, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${this.apiKey}`,
          "Content-Type": "application/json",
          "User-Agent": "gimil-javascript/1.0.0",
        },
        body: JSON.stringify(data),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      return response.json();
    } catch (e) {
      // Don't throw on reporting errors - just log
      console.warn(`[Gimil] Failed to send to ${endpoint}:`, e.message);
      return { error: e.message, sent: false };
    }
  }

  wrap(fn, context = {}) {
    const gimil = this;

    return async function (...args) {
      try {
        return await fn.apply(this, args);
      } catch (e) {
        await gimil.reportError(e, { function: fn.name, ...context });
        throw e;
      }
    };
  }

  wrapSync(fn, context = {}) {
    const gimil = this;

    return function (...args) {
      try {
        return fn.apply(this, args);
      } catch (e) {
        gimil.reportError(e, { function: fn.name, ...context });
        throw e;
      }
    };
  }
}

// Factory function
function init(options = {}) {
  return new Gimil(options);
}

// CommonJS export
if (typeof module !== "undefined" && module.exports) {
  module.exports = { Gimil, GimilError, init };
}

// ES module export
export { Gimil, GimilError, init };
export default Gimil;
