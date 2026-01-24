import { useState, useEffect, useCallback, useRef } from 'react';
import api from './api';

/**
 * Hook for fetching data with loading, error, and refetch states.
 * 
 * @template T
 * @param {() => Promise<T>} fetchFn - The API function to call
 * @param {any[]} deps - Dependencies array (like useEffect)
 * @returns {{ data: T | null, loading: boolean, error: Error | null, refetch: () => void }}
 */
export function useApiQuery(fetchFn, deps = []) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const fetch = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const result = await fetchFn();
            setData(result);
        } catch (err) {
            setError(err);
        } finally {
            setLoading(false);
        }
    }, [fetchFn]);

    useEffect(() => {
        fetch();
    }, [...deps, fetch]);

    return { data, loading, error, refetch: fetch };
}

/**
 * Hook for mutations (POST, PUT, DELETE operations).
 * 
 * @template T
 * @template P
 * @param {(params: P) => Promise<T>} mutateFn - The API function to call
 * @returns {{ mutate: (params: P) => Promise<T>, loading: boolean, error: Error | null, data: T | null }}
 */
export function useApiMutation(mutateFn) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    const mutate = useCallback(async (params) => {
        setLoading(true);
        setError(null);
        try {
            const result = await mutateFn(params);
            setData(result);
            return result;
        } catch (err) {
            setError(err);
            throw err;
        } finally {
            setLoading(false);
        }
    }, [mutateFn]);

    return { mutate, loading, error, data };
}

/**
 * Hook for real-time log streaming via SSE.
 * 
 * @param {string} agentId - The agent ID to stream logs from
 * @param {boolean} enabled - Whether streaming is enabled
 * @returns {{ logs: Object[], connected: boolean, error: Error | null }}
 */
export function useAgentLogs(agentId, enabled = true) {
    const [logs, setLogs] = useState([]);
    const [connected, setConnected] = useState(false);
    const [error, setError] = useState(null);
    const cleanupRef = useRef(null);

    useEffect(() => {
        if (!enabled || !agentId) {
            setConnected(false);
            return;
        }

        try {
            cleanupRef.current = api.agents.streamLogs(agentId, (log) => {
                setLogs((prev) => [log, ...prev].slice(0, 100)); // Keep last 100 logs
            });
            setConnected(true);
        } catch (err) {
            setError(err);
            setConnected(false);
        }

        return () => {
            if (cleanupRef.current) {
                cleanupRef.current();
            }
        };
    }, [agentId, enabled]);

    return { logs, connected, error, clearLogs: () => setLogs([]) };
}

/**
 * Hook for polling mission status until completion.
 * 
 * @param {string} missionId - The mission ID to poll
 * @param {boolean} enabled - Whether polling is enabled
 * @returns {{ mission: Object | null, loading: boolean, error: Error | null }}
 */
export function useMissionPolling(missionId, enabled = true) {
    const [mission, setMission] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        if (!enabled || !missionId) {
            setLoading(false);
            return;
        }

        setLoading(true);

        api.missions.poll(missionId, (status) => {
            setMission(status);
            if (status.status !== 'pending' && status.status !== 'running') {
                setLoading(false);
            }
        }).catch((err) => {
            setError(err);
            setLoading(false);
        });
    }, [missionId, enabled]);

    return { mission, loading, error };
}

/**
 * Hook for checking API health status.
 * 
 * @param {number} intervalMs - Polling interval in milliseconds (0 to disable)
 * @returns {{ status: Object | null, loading: boolean, error: Error | null }}
 */
export function useHealthCheck(intervalMs = 30000) {
    const [status, setStatus] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const check = async () => {
            try {
                const result = await api.health.check();
                setStatus(result);
                setError(null);
            } catch (err) {
                setError(err);
                setStatus({ status: 'down', components: {} });
            } finally {
                setLoading(false);
            }
        };

        check();

        let interval;
        if (intervalMs > 0) {
            interval = setInterval(check, intervalMs);
        }

        return () => {
            if (interval) clearInterval(interval);
        };
    }, [intervalMs]);

    return { status, loading, error };
}

/**
 * Hook for managing authentication state.
 * 
 * @returns {{ isAuthenticated: boolean, login: (key: string) => void, logout: () => void }}
 */
export function useAuth() {
    const [isAuthenticated, setIsAuthenticated] = useState(api.hasApiKey());

    const login = useCallback((key) => {
        api.setApiKey(key);
        setIsAuthenticated(true);
    }, []);

    const logout = useCallback(() => {
        api.clearApiKey();
        setIsAuthenticated(false);
    }, []);

    return { isAuthenticated, login, logout };
}
