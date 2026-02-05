/**
 * Ping Query
 *
 * Returns a simple "pong" response along with the current timestamp.
 */

import { query } from "./_generated/server";

export const ping = query({
  args: {},
  handler: async () => {
    return {
      message: "pong",
      timestamp: Date.now(),
    };
  },
});
