/* eslint-disable */
/**
 * Generated `api` utility.
 *
 * THIS CODE IS AUTOMATICALLY GENERATED.
 *
 * To regenerate, run `npx convex dev`.
 * @module
 */

import type * as agentRunner from "../agentRunner.js";
import type * as agents from "../agents.js";
import type * as apiKeys from "../apiKeys.js";
import type * as apiKeysDb from "../apiKeysDb.js";
import type * as demoHttp from "../demoHttp.js";
import type * as http from "../http.js";
import type * as integrationHttp from "../integrationHttp.js";
import type * as integrationRuns from "../integrationRuns.js";
import type * as integrations from "../integrations.js";
import type * as ping from "../ping.js";
import type * as tasks from "../tasks.js";

import type {
  ApiFromModules,
  FilterApi,
  FunctionReference,
} from "convex/server";

declare const fullApi: ApiFromModules<{
  agentRunner: typeof agentRunner;
  agents: typeof agents;
  apiKeys: typeof apiKeys;
  apiKeysDb: typeof apiKeysDb;
  demoHttp: typeof demoHttp;
  http: typeof http;
  integrationHttp: typeof integrationHttp;
  integrationRuns: typeof integrationRuns;
  integrations: typeof integrations;
  ping: typeof ping;
  tasks: typeof tasks;
}>;

/**
 * A utility for referencing Convex functions in your app's public API.
 *
 * Usage:
 * ```js
 * const myFunctionReference = api.myModule.myFunction;
 * ```
 */
export declare const api: FilterApi<
  typeof fullApi,
  FunctionReference<any, "public">
>;

/**
 * A utility for referencing Convex functions in your app's internal API.
 *
 * Usage:
 * ```js
 * const myFunctionReference = internal.myModule.myFunction;
 * ```
 */
export declare const internal: FilterApi<
  typeof fullApi,
  FunctionReference<any, "internal">
>;

export declare const components: {};
