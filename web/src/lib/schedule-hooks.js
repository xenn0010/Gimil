import { useState, useEffect, useCallback } from 'react';
import api from './api';

/**
 * Schedule Management Hooks
 * React hooks for interacting with the workflow scheduling system.
 */

// ============================================================================
// Types
// ============================================================================

/**
 * @typedef {Object} Schedule
 * @property {string} schedule_id
 * @property {string} workflow_id
 * @property {string} cron_expression
 * @property {boolean} enabled
 * @property {string|null} next_run
 * @property {string} created_at
 */

/**
 * @typedef {Object} Run
 * @property {string} run_id
 * @property {string} workflow_id
 * @property {string} schedule_id
 * @property {string} status
 * @property {string|null} started_at
 * @property {string|null} completed_at
 * @property {number|null} duration_seconds
 * @property {string|null} error
 */

/**
 * @typedef {Object} UpcomingRun
 * @property {string} workflow_id
 * @property {string} workflow_name
 * @property {string} schedule_id
 * @property {string} next_run
 * @property {string} cron_expression
 */


// ============================================================================
// Custom API Methods for Schedules
// ============================================================================

const scheduleApi = {
    /**
     * Create a new schedule
     * @param {Object} config
     * @param {string} config.workflow_id
     * @param {string} config.workflow_name
     * @param {string} config.cron_expression
     * @param {string} [config.timezone]
     * @param {boolean} [config.notify_on_complete]
     * @param {string[]} [config.notify_channels]
     * @returns {Promise<Schedule>}
     */
    async create(config) {
        return api._request('/schedules', {
            method: 'POST',
            body: JSON.stringify(config),
        });
    },

    /**
     * List all schedules
     * @param {string} [workflowId] - Filter by workflow ID
     * @returns {Promise<Schedule[]>}
     */
    async list(workflowId = null) {
        const params = workflowId ? `?workflow_id=${workflowId}` : '';
        return api._request(`/schedules${params}`);
    },

    /**
     * Get a specific schedule
     * @param {string} scheduleId
     * @returns {Promise<Schedule>}
     */
    async get(scheduleId) {
        return api._request(`/schedules/${scheduleId}`);
    },

    /**
     * Update a schedule
     * @param {string} scheduleId
     * @param {Object} updates
     * @returns {Promise<Schedule>}
     */
    async update(scheduleId, updates) {
        return api._request(`/schedules/${scheduleId}`, {
            method: 'PATCH',
            body: JSON.stringify(updates),
        });
    },

    /**
     * Delete a schedule
     * @param {string} scheduleId
     * @returns {Promise<void>}
     */
    async delete(scheduleId) {
        return api._request(`/schedules/${scheduleId}`, {
            method: 'DELETE',
        });
    },

    /**
     * Pause a schedule
     * @param {string} scheduleId
     * @returns {Promise<void>}
     */
    async pause(scheduleId) {
        return api._request(`/schedules/${scheduleId}/pause`, {
            method: 'POST',
        });
    },

    /**
     * Resume a paused schedule
     * @param {string} scheduleId
     * @returns {Promise<void>}
     */
    async resume(scheduleId) {
        return api._request(`/schedules/${scheduleId}/resume`, {
            method: 'POST',
        });
    },

    /**
     * List workflow runs
     * @param {Object} [filters]
     * @param {string} [filters.workflowId]
     * @param {string} [filters.status]
     * @param {number} [filters.limit]
     * @returns {Promise<Run[]>}
     */
    async listRuns(filters = {}) {
        const params = new URLSearchParams();
        if (filters.workflowId) params.append('workflow_id', filters.workflowId);
        if (filters.status) params.append('status', filters.status);
        if (filters.limit) params.append('limit', filters.limit.toString());

        const query = params.toString();
        return api._request(`/schedules/runs${query ? '?' + query : ''}`);
    },

    /**
     * Get a specific run
     * @param {string} runId
     * @returns {Promise<Run>}
     */
    async getRun(runId) {
        return api._request(`/schedules/runs/${runId}`);
    },

    /**
     * Get upcoming scheduled runs
     * @param {number} [limit=10]
     * @returns {Promise<UpcomingRun[]>}
     */
    async getUpcoming(limit = 10) {
        return api._request(`/schedules/upcoming?limit=${limit}`);
    },

    /**
     * Validate a cron expression
     * @param {string} expression
     * @returns {Promise<{valid: boolean, next_runs: string[], human_readable: string}>}
     */
    async validateCron(expression) {
        return api._request(`/schedules/cron/validate?expression=${encodeURIComponent(expression)}`);
    },
};


// ============================================================================
// React Hooks
// ============================================================================

/**
 * Hook to manage schedules for a workflow
 * @param {string} [workflowId] - Optional filter by workflow
 * @returns {{schedules: Schedule[], loading: boolean, error: Error|null, refresh: Function, create: Function, pause: Function, resume: Function, remove: Function}}
 */
export function useSchedules(workflowId = null) {
    const [schedules, setSchedules] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const refresh = useCallback(async () => {
        try {
            setLoading(true);
            const data = await scheduleApi.list(workflowId);
            setSchedules(data);
            setError(null);
        } catch (err) {
            setError(err);
        } finally {
            setLoading(false);
        }
    }, [workflowId]);

    useEffect(() => {
        refresh();
    }, [refresh]);

    const create = async (config) => {
        const schedule = await scheduleApi.create(config);
        setSchedules(prev => [...prev, schedule]);
        return schedule;
    };

    const pause = async (scheduleId) => {
        await scheduleApi.pause(scheduleId);
        setSchedules(prev =>
            prev.map(s => s.schedule_id === scheduleId ? { ...s, enabled: false } : s)
        );
    };

    const resume = async (scheduleId) => {
        await scheduleApi.resume(scheduleId);
        setSchedules(prev =>
            prev.map(s => s.schedule_id === scheduleId ? { ...s, enabled: true } : s)
        );
    };

    const remove = async (scheduleId) => {
        await scheduleApi.delete(scheduleId);
        setSchedules(prev => prev.filter(s => s.schedule_id !== scheduleId));
    };

    return { schedules, loading, error, refresh, create, pause, resume, remove };
}


/**
 * Hook to view workflow run history
 * @param {Object} [filters]
 * @param {string} [filters.workflowId]
 * @param {string} [filters.status]
 * @param {number} [filters.limit]
 * @returns {{runs: Run[], loading: boolean, error: Error|null, refresh: Function}}
 */
export function useRuns(filters = {}) {
    const [runs, setRuns] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const refresh = useCallback(async () => {
        try {
            setLoading(true);
            const data = await scheduleApi.listRuns(filters);
            setRuns(data);
            setError(null);
        } catch (err) {
            setError(err);
        } finally {
            setLoading(false);
        }
    }, [filters.workflowId, filters.status, filters.limit]);

    useEffect(() => {
        refresh();
    }, [refresh]);

    return { runs, loading, error, refresh };
}


/**
 * Hook to poll for upcoming runs
 * @param {number} [interval=30000] - Poll interval in ms
 * @returns {{upcoming: UpcomingRun[], loading: boolean}}
 */
export function useUpcomingRuns(interval = 30000) {
    const [upcoming, setUpcoming] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchUpcoming = async () => {
            try {
                const data = await scheduleApi.getUpcoming();
                setUpcoming(data);
            } catch (err) {
                console.error('Failed to fetch upcoming runs:', err);
            } finally {
                setLoading(false);
            }
        };

        fetchUpcoming();
        const timer = setInterval(fetchUpcoming, interval);

        return () => clearInterval(timer);
    }, [interval]);

    return { upcoming, loading };
}


/**
 * Hook for cron expression validation with debounce
 * @param {string} expression
 * @param {number} [debounceMs=500]
 * @returns {{valid: boolean|null, nextRuns: string[], humanReadable: string, loading: boolean}}
 */
export function useCronValidation(expression, debounceMs = 500) {
    const [result, setResult] = useState({
        valid: null,
        nextRuns: [],
        humanReadable: '',
        loading: false,
    });

    useEffect(() => {
        if (!expression || expression.trim().length === 0) {
            setResult({ valid: null, nextRuns: [], humanReadable: '', loading: false });
            return;
        }

        setResult(prev => ({ ...prev, loading: true }));

        const timer = setTimeout(async () => {
            try {
                const data = await scheduleApi.validateCron(expression);
                setResult({
                    valid: data.valid,
                    nextRuns: data.next_runs || [],
                    humanReadable: data.human_readable || '',
                    loading: false,
                });
            } catch (err) {
                setResult({
                    valid: false,
                    nextRuns: [],
                    humanReadable: '',
                    loading: false,
                });
            }
        }, debounceMs);

        return () => clearTimeout(timer);
    }, [expression, debounceMs]);

    return result;
}


/**
 * Hook to watch a specific run for completion
 * @param {string} runId
 * @param {number} [pollInterval=2000]
 * @returns {{run: Run|null, loading: boolean, completed: boolean}}
 */
export function useRunWatch(runId, pollInterval = 2000) {
    const [run, setRun] = useState(null);
    const [loading, setLoading] = useState(true);
    const [completed, setCompleted] = useState(false);

    useEffect(() => {
        if (!runId) return;

        const fetchRun = async () => {
            try {
                const data = await scheduleApi.getRun(runId);
                setRun(data);

                if (data.status === 'completed' || data.status === 'failed') {
                    setCompleted(true);
                }
            } catch (err) {
                console.error('Failed to fetch run:', err);
            } finally {
                setLoading(false);
            }
        };

        fetchRun();

        // Poll until complete
        if (!completed) {
            const timer = setInterval(fetchRun, pollInterval);
            return () => clearInterval(timer);
        }
    }, [runId, pollInterval, completed]);

    return { run, loading, completed };
}


// Export the API for direct use
export { scheduleApi };
export default scheduleApi;
