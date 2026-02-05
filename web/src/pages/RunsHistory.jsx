import React from 'react';
import { useRuns, useUpcomingRuns } from '../lib/schedule-hooks';
import { Clock, CheckCircle2, AlertCircle, PlayCircle, RotateCcw, MoreHorizontal, Calendar } from 'lucide-react';
import '../dashboard.css';

/**
 * Professional V7 Mission Log (Runs History)
 */
export default function RunsHistory() {
    const { runs, loading: runsLoading, error, refresh } = useRuns({ limit: 50 });
    const { upcoming, loading: upcomingLoading } = useUpcomingRuns();

    const formatDuration = (seconds) => {
        if (!seconds) return '-';
        if (seconds < 60) return `${seconds.toFixed(1)}S`;
        return `${Math.floor(seconds / 60)}M ${Math.floor(seconds % 60)}S`;
    };

    const formatDate = (isoString) => {
        if (!isoString) return '-';
        return new Date(isoString).toLocaleString('en-US', {
            month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false
        }).toUpperCase();
    };

    return (
        <div className="flex flex-col gap-10" style={{ maxWidth: '1400px', margin: '0 auto' }}>
            <div className="flex justify-between items-end">
                <div className="flex flex-col gap-1">
                    <h1 className="text-4xl font-black text-white uppercase tracking-tight">Mission Logs</h1>
                    <span className="text-[10px] text-[var(--s-text-muted)] font-black uppercase tracking-widest font-mono">Operations / Execution History</span>
                </div>
                <button
                    onClick={refresh}
                    className="flex items-center gap-2 bg-[var(--s-bg-panel)] text-white px-8 py-3 rounded-full text-[10px] font-black uppercase tracking-widest border border-[var(--s-border)] hover:border-white transition-all"
                >
                    <RotateCcw size={14} /> Synch Logs
                </button>
            </div>

            <div className="bento-grid">

                {/* Upcoming Schedule */}
                <div className="bento-card" style={{ gridColumn: 'span 12' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">Scheduled Mission Bursts</span>
                        <Calendar size={16} style={{ color: 'var(--s-text-muted)' }} />
                    </div>

                    <div className="grid grid-cols-4 gap-6">
                        {upcoming.length === 0 ? (
                            <div className="col-span-4 p-12 text-center border-2 border-dashed border-[var(--s-border)] rounded-[32px]">
                                <span className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">No scheduled operations detected</span>
                            </div>
                        ) : upcoming.map((run, i) => (
                            <div key={i} className="bg-black border border-[var(--s-border)] rounded-[24px] p-8 flex flex-col gap-4">
                                <span className="text-xs font-black text-white uppercase tracking-tight">{run.workflow_name}</span>
                                <div className="flex flex-col gap-1">
                                    <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Next Burst</span>
                                    <span className="text-[10px] font-black text-white font-mono">{formatDate(run.next_run)}</span>
                                </div>
                                <div className="mt-2 py-2 px-4 bg-[var(--s-bg-pill)] rounded-full w-fit">
                                    <span className="text-[9px] font-bold text-[var(--s-text-secondary)] font-mono">{run.cron_expression}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* History Table */}
                <div className="bento-card" style={{ gridColumn: 'span 12' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">Historical Execution Matrix</span>
                        <Clock size={16} style={{ color: 'var(--s-text-muted)' }} />
                    </div>

                    <div className="overflow-x-auto">
                        <table className="w-full text-left" style={{ borderCollapse: 'separate', borderSpacing: '0 8px' }}>
                            <thead>
                                <tr className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">
                                    <th className="pb-6 pl-6">Mission ID</th>
                                    <th className="pb-6">Workflow Backbone</th>
                                    <th className="pb-6">Status</th>
                                    <th className="pb-6">Timestamp</th>
                                    <th className="pb-6">Duration</th>
                                    <th className="pb-6 text-right pr-6">Telemetry</th>
                                </tr>
                            </thead>
                            <tbody>
                                {runs.map((run) => (
                                    <tr key={run.run_id} className="group">
                                        <td className="bg-[var(--s-bg-pill)] py-6 pl-6 rounded-l-[20px] border-y border-l border-[var(--s-border)] group-hover:border-white/20 transition-all">
                                            <span className="font-mono text-[10px] font-black text-white">{run.run_id.slice(0, 8)}</span>
                                        </td>
                                        <td className="bg-[var(--s-bg-pill)] border-y border-[var(--s-border)] group-hover:border-white/20 transition-all">
                                            <span className="text-[10px] font-black text-[var(--s-text-secondary)] uppercase tracking-tight">{run.workflow_id}</span>
                                        </td>
                                        <td className="bg-[var(--s-bg-pill)] border-y border-[var(--s-border)] group-hover:border-white/20 transition-all">
                                            <div className="flex items-center gap-2">
                                                <div style={{
                                                    width: '6px', height: '6px', borderRadius: '50%',
                                                    backgroundColor: run.status === 'completed' ? 'white' : run.status === 'failed' ? 'var(--s-accent-orange)' : 'var(--s-text-muted)'
                                                }}></div>
                                                <span className="text-[9px] font-black text-white uppercase tracking-widest">{run.status}</span>
                                            </div>
                                        </td>
                                        <td className="bg-[var(--s-bg-pill)] border-y border-[var(--s-border)] group-hover:border-white/20 transition-all">
                                            <span className="font-mono text-[10px] text-[var(--s-text-muted)] font-black">{formatDate(run.started_at)}</span>
                                        </td>
                                        <td className="bg-[var(--s-bg-pill)] border-y border-[var(--s-border)] group-hover:border-white/20 transition-all">
                                            <span className="font-mono text-[10px] text-[var(--s-text-muted)] font-black">{formatDuration(run.duration_seconds)}</span>
                                        </td>
                                        <td className="bg-[var(--s-bg-pill)] py-6 pr-6 rounded-r-[20px] border-y border-r border-[var(--s-border)] group-hover:border-white/20 transition-all text-right">
                                            <button className="text-[var(--s-text-muted)] hover:text-white transition-colors">
                                                <MoreHorizontal size={16} />
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                        {runs.length === 0 && !runsLoading && (
                            <div className="p-20 text-center">
                                <span className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">No historical data available</span>
                            </div>
                        )}
                    </div>
                </div>

            </div>
        </div>
    );
}
