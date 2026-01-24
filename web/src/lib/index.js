/**
 * Gimil API - Combined export
 * 
 * Usage:
 * 
 * // Direct API calls
 * import api from '@/lib/api';
 * const missions = await api.missions.list();
 * 
 * // React hooks
 * import { useApiQuery, useAgentLogs } from '@/lib/hooks';
 * const { data, loading } = useApiQuery(() => api.agents.list());
 */

export { default as api } from './api';
export * from './api';
export * from './hooks';
