const baseUrl = import.meta.env.VITE_CONVEX_HTTP_URL;
const adminKey = import.meta.env.VITE_INTEGRATION_ADMIN_KEY;

async function postJson(path, payload) {
  if (!baseUrl) {
    throw new Error("Missing VITE_CONVEX_HTTP_URL");
  }
  const response = await fetch(`${baseUrl}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(adminKey ? { "x-admin-key": adminKey } : {}),
    },
    body: JSON.stringify(payload || {}),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed with ${response.status}`);
  }

  return response.json();
}

export async function bootstrapDemo(payload) {
  return postJson("/demo/bootstrap", payload);
}

export async function listApiKeys(payload) {
  return postJson("/api-keys/list", payload);
}

export async function createApiKey(payload) {
  return postJson("/api-keys/create", payload);
}

export async function runIntegration(apiKey, payload) {
  if (!baseUrl) {
    throw new Error("Missing VITE_CONVEX_HTTP_URL");
  }
  if (!apiKey) {
    throw new Error("Missing API key");
  }
  const response = await fetch(`${baseUrl}/integrations/run`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${apiKey}`,
    },
    body: JSON.stringify(payload || {}),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed with ${response.status}`);
  }

  return response.json();
}
