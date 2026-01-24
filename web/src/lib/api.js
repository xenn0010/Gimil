/**
 * Gimil API Client
 * A robust, type-safe client for connecting the frontend to the FDE Agent backend.
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8080';

// ============================================================================
// Types
// ============================================================================

/**
 * @typedef {Object} Mission
 * @property {string} mission_id
 * @property {'pending' | 'running' | 'completed' | 'failed'} status
 * @property {string} objective
 * @property {string[]} logs
 * @property {Object} [result]
 * @property {string} [error]
 */

/**
 * @typedef {Object} Agent
 * @property {string} id
 * @property {string} name
 * @property {string} role
 * @property {'active' | 'busy' | 'idle' | 'offline'} status
 * @property {string} created_at
 * @property {Object} [metrics]
 */

/**
 * @typedef {Object} ApiKey
 * @property {string} id
 * @property {string} name
 * @property {string} prefix
 * @property {string} created_at
 * @property {string} [last_used]
 */

/**
 * @typedef {Object} HealthStatus
 * @property {'ok' | 'degraded' | 'down'} status
 * @property {Object} components
 */

// ============================================================================
// Core API Client
// ============================================================================

class ApiError extends Error {
    constructor(message, status, data = null) {
        super(message);
        this.name = 'ApiError';
        this.status = status;
        this.data = data;
    }
}

/**
 * Makes an authenticated request to the API.
 * @param {string} endpoint - API endpoint (relative to base URL)
 * @param {Object} options - Fetch options
 * @returns {Promise<any>}
 */
async function request(endpoint, options = {}) {
    const apiKey = localStorage.getItem('gimil_api_key');

    const headers = {
        'Content-Type': 'application/json',
        ...(apiKey && { 'Authorization': `Bearer ${apiKey}` }),
        ...options.headers,
    };

    const config = {
        ...options,
        headers,
    };

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, config);

        // Handle non-JSON responses
        const contentType = response.headers.get('content-type');
        const isJson = contentType && contentType.includes('application/json');
        const data = isJson ? await response.json() : await response.text();

        if (!response.ok) {
            throw new ApiError(
                data?.detail || data?.message || 'Request failed',
                response.status,
                data
            );
        }

        return data;
    } catch (error) {
        if (error instanceof ApiError) throw error;

        // Network or parsing error
        throw new ApiError(
            error.message || 'Network error',
            0
        );
    }
}

// ============================================================================
// API Modules
// ============================================================================

/**
 * Health & Status endpoints
 */
export const health = {
    /**
     * Check API health status
     * @returns {Promise<HealthStatus>}
     */
    check: () => request('/health'),
};

/**
 * Mission management endpoints
 */
export const missions = {
    /**
     * Start a new mission
     * @param {string} objective - The mission objective
     * @param {string} [targetRepo] - Optional target repository
     * @returns {Promise<{mission_id: string, status: string}>}
     */
    create: (objective, targetRepo = null) =>
        request('/mission', {
            method: 'POST',
            body: JSON.stringify({ objective, target_repo: targetRepo }),
        }),

    /**
     * Get mission status by ID
     * @param {string} missionId
     * @returns {Promise<Mission>}
     */
    get: (missionId) => request(`/mission/${missionId}`),

    /**
     * Poll mission status until completion
     * @param {string} missionId
     * @param {function} onUpdate - Callback for status updates
     * @param {number} intervalMs - Polling interval in milliseconds
     * @returns {Promise<Mission>}
     */
    poll: async (missionId, onUpdate = () => { }, intervalMs = 2000) => {
        return new Promise((resolve, reject) => {
            const checkStatus = async () => {
                try {
                    const mission = await missions.get(missionId);
                    onUpdate(mission);

                    if (mission.status === 'completed' || mission.status === 'failed') {
                        resolve(mission);
                    } else {
                        setTimeout(checkStatus, intervalMs);
                    }
                } catch (error) {
                    reject(error);
                }
            };
            checkStatus();
        });
    },
};

/**
 * Agent management endpoints
 */
export const agents = {
    /**
     * List all agents
     * @returns {Promise<Agent[]>}
     */
    list: () => request('/agents'),

    /**
     * Get agent by ID
     * @param {string} agentId
     * @returns {Promise<Agent>}
     */
    get: (agentId) => request(`/agents/${agentId}`),

    /**
     * Create/provision a new agent
     * @param {Object} config - Agent configuration
     * @param {string} config.name
     * @param {string} config.role
     * @param {string} [config.model]
     * @param {string} [config.memory]
     * @returns {Promise<Agent>}
     */
    create: (config) =>
        request('/agents', {
            method: 'POST',
            body: JSON.stringify(config),
        }),

    /**
     * Delete an agent
     * @param {string} agentId
     * @returns {Promise<void>}
     */
    delete: (agentId) =>
        request(`/agents/${agentId}`, { method: 'DELETE' }),

    /**
     * Get agent logs (streaming)
     * @param {string} agentId
     * @param {function} onLog - Callback for each log entry
     * @returns {function} Cleanup function to stop streaming
     */
    streamLogs: (agentId, onLog) => {
        const eventSource = new EventSource(`${API_BASE_URL}/agents/${agentId}/logs/stream`);

        eventSource.onmessage = (event) => {
            const log = JSON.parse(event.data);
            onLog(log);
        };

        eventSource.onerror = () => {
            eventSource.close();
        };

        return () => eventSource.close();
    },
};

/**
 * API Key management endpoints
 */
export const apiKeys = {
    /**
     * List all API keys (masked)
     * @returns {Promise<ApiKey[]>}
     */
    list: () => request('/api-keys'),

    /**
     * Create a new API key
     * @param {string} name - Friendly name for the key
     * @returns {Promise<{id: string, key: string, name: string}>}
     */
    create: (name) =>
        request('/api-keys', {
            method: 'POST',
            body: JSON.stringify({ name }),
        }),

    /**
     * Revoke an API key
     * @param {string} keyId
     * @returns {Promise<void>}
     */
    revoke: (keyId) =>
        request(`/api-keys/${keyId}`, { method: 'DELETE' }),
};

/**
 * Settings & Configuration endpoints
 */
export const settings = {
    /**
     * Get current settings
     * @returns {Promise<Object>}
     */
    get: () => request('/settings'),

    /**
     * Update settings
     * @param {Object} updates
     * @returns {Promise<Object>}
     */
    update: (updates) =>
        request('/settings', {
            method: 'PATCH',
            body: JSON.stringify(updates),
        }),
};

/**
 * Analytics & Metrics endpoints
 */
export const analytics = {
    /**
     * Get dashboard overview metrics
     * @returns {Promise<Object>}
     */
    overview: () => request('/analytics/overview'),

    /**
     * Get usage over time
     * @param {string} [period='7d'] - Time period (1d, 7d, 30d)
     * @returns {Promise<Object[]>}
     */
    usage: (period = '7d') => request(`/analytics/usage?period=${period}`),
};

// ============================================================================
// Auth Helpers
// ============================================================================

/**
 * Store the API key in local storage
 * @param {string} key
 */
export function setApiKey(key) {
    localStorage.setItem('gimil_api_key', key);
}

/**
 * Clear the stored API key
 */
export function clearApiKey() {
    localStorage.removeItem('gimil_api_key');
}

/**
 * Check if an API key is stored
 * @returns {boolean}
 */
export function hasApiKey() {
    return !!localStorage.getItem('gimil_api_key');
}

// ============================================================================
// Default Export
// ============================================================================

const api = {
    health,
    missions,
    agents,
    apiKeys,
    settings,
    analytics,
    setApiKey,
    clearApiKey,
    hasApiKey,
    ApiError,
};

export default api;
