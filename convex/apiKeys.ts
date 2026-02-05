"use node";

/**
 * API Keys Actions (Node.js Runtime)
 * Uses crypto for key generation and hashing
 */

import crypto from "crypto";
import { action, internalAction } from "./_generated/server";
import { v } from "convex/values";
import { internal } from "./_generated/api";

const KEY_PREFIX = "fde";
const PREFIX_LEN = 8;
const SECRET_BYTES = 24;

type GeneratedKey = {
  key: string;
  prefix: string;
  hash: string;
};

function generateKey(): GeneratedKey {
  const prefix = crypto.randomBytes(4).toString("hex").slice(0, PREFIX_LEN);
  const secret = crypto.randomBytes(SECRET_BYTES).toString("base64url");
  const key = `${KEY_PREFIX}_${prefix}_${secret}`;
  const hash = crypto.createHash("sha256").update(key).digest("hex");
  return { key, prefix, hash };
}

function parseToken(token: string): { prefix: string; hash: string } | null {
  if (!token || !token.startsWith(`${KEY_PREFIX}_`)) {
    return null;
  }
  const parts = token.split("_");
  if (parts.length !== 3) {
    return null;
  }
  const prefix = parts[1];
  if (prefix.length < 4) {
    return null;
  }
  const hash = crypto.createHash("sha256").update(token).digest("hex");
  return { prefix, hash };
}

export const createApiKey = action({
  args: {
    startupId: v.id("startups"),
    enterpriseId: v.optional(v.id("enterprises")),
    integrationId: v.optional(v.id("integrations")),
    label: v.optional(v.string()),
    scopes: v.array(v.string()),
  },
  handler: async (ctx, args) => {
    const generated = generateKey();
    await ctx.runMutation(internal.apiKeysDb.insertApiKey, {
      prefix: generated.prefix,
      keyHash: generated.hash,
      label: args.label,
      startupId: args.startupId,
      enterpriseId: args.enterpriseId,
      integrationId: args.integrationId,
      scopes: args.scopes,
    });

    return {
      apiKey: generated.key,
      prefix: generated.prefix,
    };
  },
});

export const getApiKeyByToken = internalAction({
  args: {
    token: v.string(),
  },
  handler: async (ctx, args) => {
    const parsed = parseToken(args.token);
    if (!parsed) {
      return null;
    }

    const record = await ctx.runQuery(internal.apiKeysDb.getByPrefix, {
      prefix: parsed.prefix,
    });

    if (!record || record.status !== "active") {
      return null;
    }

    if (record.keyHash !== parsed.hash) {
      return null;
    }

    return record;
  },
});
