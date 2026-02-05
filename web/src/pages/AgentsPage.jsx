import React, { useState, useEffect } from 'react';
import { Terminal, Shield, Code, Cpu, Activity, Zap, Layers, Server, MoreHorizontal, ChevronDown, Plus } from 'lucide-react';
import '../dashboard.css';

const AgentsPage = () => {
    const [agents, setAgents] = useState([
        { id: 'RN-01', name: 'Enterprise Runner', role: 'Legacy System Bridge', status: 'active', avatar: 'ER', load: 62, compute: '8.4 TFLOPS', latency: '14s' },
        { id: 'RN-02', name: 'Startup Control', role: 'Mission Orchestrator', status: 'active', avatar: 'SC', load: 38, compute: '4.2 TFLOPS', latency: '2s' },
        { id: 'RN-03', name: 'MCP Tooling', role: 'Adapter Layer', status: 'busy', avatar: 'MT', load: 81, compute: '6.1 TFLOPS', latency: '6s' },
        { id: 'RN-04', name: 'PR Bot', role: 'Repo Delivery', status: 'active', avatar: 'PR', load: 22, compute: '1.9 TFLOPS', latency: '1s' },
    ]);

    const [logs, setLogs] = useState([
        { time: '13:30:02', agent: 'RN-01', msg: 'Pulled legacy schema snapshot (enterprise).'},
        { time: '13:30:45', agent: 'RN-03', msg: 'Wrapped internal CLI into MCP tool: legacy_etl.'},
        { time: '13:31:12', agent: 'RN-01', msg: 'Identified 4 broken joins, staged patch.'},
        { time: '13:32:05', agent: 'RN-04', msg: 'Prepared PR with tests and migration notes.'},
    ]);

    return (
        <div className="flex flex-col gap-10" style={{ maxWidth: '1600px', margin: '0 auto' }}>
            {/* Header Area */}
            <div className="flex justify-between items-center">
                <div className="flex flex-col gap-1">
                    <h1 className="text-4xl font-black text-white uppercase tracking-tight">Runner Workbench</h1>
                    <span className="text-[10px] text-[var(--s-text-muted)] font-black uppercase tracking-widest font-mono">Runners: 04 active</span>
                </div>
                <div className="flex gap-4">
                    <div className="flex items-center gap-3 bg-[var(--s-bg-panel)] rounded-full border border-[var(--s-border)] cursor-pointer" style={{ padding: '12px 24px' }}>
                        <span className="text-[10px] uppercase font-black tracking-widest" style={{ color: 'var(--s-text-muted)' }}>Sort by:</span>
                        <span className="text-xs font-black text-white">LOAD_ASC</span>
                        <ChevronDown size={14} style={{ color: 'var(--s-text-muted)' }} />
                    </div>
                    <button className="flex items-center gap-2 bg-white text-black px-6 py-2.5 rounded-full text-[10px] font-black uppercase tracking-widest border border-white">
                        <Plus size={14} /> Provision Runner
                    </button>
                </div>
            </div>

            {/* Main Workbench Grid */}
            <div className="bento-grid">

                {/* Individual Agent Cards */}
                {agents.map((agent) => (
                    <div key={agent.id} className="bento-card" style={{ gridColumn: 'span 3' }}>
                        <div className="flex justify-between items-center" style={{ marginBottom: '32px' }}>
                            <div style={{ width: '40px', height: '40px', backgroundColor: 'white', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'black', fontWeight: '900', fontSize: '10px' }}>
                                {agent.avatar}
                            </div>
                            <div className="flex items-center gap-2">
                                <div style={{ width: '6px', height: '6px', borderRadius: '50%', backgroundColor: agent.status === 'active' ? 'white' : 'var(--s-accent-orange)' }}></div>
                                <span className="text-[10px] font-black uppercase tracking-widest text-white">{agent.status}</span>
                            </div>
                        </div>

                        <div style={{ marginBottom: '32px' }}>
                            <h3 className="text-xl font-black text-white tracking-tight leading-none mb-1">{agent.name}</h3>
                            <span className="text-[10px] font-black uppercase tracking-widest" style={{ color: 'var(--s-text-muted)' }}>{agent.role}</span>
                        </div>

                        <div className="space-y-4" style={{ marginBottom: '32px' }}>
                            <div className="flex justify-between items-center">
                                <span className="text-[9px] font-black uppercase tracking-widest" style={{ color: 'var(--s-text-muted)' }}>Compute Power</span>
                                <span className="text-xs font-black text-white font-mono">{agent.compute}</span>
                            </div>
                            <div className="flex justify-between items-center">
                                <span className="text-[9px] font-black uppercase tracking-widest" style={{ color: 'var(--s-text-muted)' }}>Response Latency</span>
                                <span className="text-xs font-black text-white font-mono" style={{ color: parseInt(agent.latency) > 20 ? 'var(--s-accent-orange)' : 'white' }}>{agent.latency}</span>
                            </div>
                        </div>

                        {/* Visual Load Indicator */}
                        <div className="flex flex-col gap-2">
                            <div className="flex justify-between items-center">
                                <span className="text-[9px] font-black uppercase tracking-widest" style={{ color: 'var(--s-text-muted)' }}>Neural Load</span>
                                <span className="text-[10px] font-black text-white">{agent.load}%</span>
                            </div>
                            <div style={{ height: '6px', backgroundColor: 'rgba(255,255,255,0.05)', borderRadius: '3px', position: 'relative', overflow: 'hidden' }}>
                                <div style={{ height: '100%', width: `${agent.load}%`, backgroundColor: agent.load > 80 ? 'var(--s-accent-orange)' : 'white', borderRadius: '3px' }}></div>
                            </div>
                        </div>
                    </div>
                ))}

                {/* Central Intelligence Feed - Large Card */}
                <div className="bento-card" style={{ gridColumn: 'span 8' }}>
                    <div className="flex justify-between items-center" style={{ marginBottom: '40px' }}>
                        <div className="flex items-center gap-2">
                            <Terminal size={16} style={{ color: 'var(--s-text-muted)' }} />
                            <h3 className="text-[10px] font-black uppercase tracking-widest" style={{ color: 'var(--s-text-muted)' }}>Mission Event Stream</h3>
                        </div>
                        <div className="flex gap-2">
                            <div className="h-6 px-3 flex items-center bg-[var(--s-bg-pill)] rounded-full text-[8px] font-black text-white uppercase tracking-widest border border-[var(--s-border)]">Live</div>
                            <MoreHorizontal size={18} style={{ color: 'var(--s-text-muted)' }} />
                        </div>
                    </div>

                    <div className="flex-1 font-mono text-xs space-y-4">
                        {logs.map((log, i) => (
                            <div key={i} className="flex gap-6 items-start border-b border-[var(--s-border)] pb-4 last:border-0 hover:bg-white/5 transition-colors p-2 rounded-sm cursor-default">
                                <span style={{ color: 'var(--s-text-muted)', fontWeight: '700' }}>{log.time}</span>
                                <span style={{ color: 'white', fontWeight: '900', width: '60px' }}>{log.agent}</span>
                                <span style={{ color: 'var(--s-text-secondary)' }}>{log.msg}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Global Resource Summary */}
                <div className="bento-card" style={{ gridColumn: 'span 4' }}>
                    <div className="flex justify-between items-center" style={{ marginBottom: '40px' }}>
                        <h3 className="text-[10px] font-black uppercase tracking-widest" style={{ color: 'var(--s-text-muted)' }}>Bridge Health</h3>
                        <Activity size={18} style={{ color: 'var(--s-text-muted)' }} />
                    </div>
                    <div className="space-y-8">
                        <div className="flex flex-col gap-2">
                            <div className="flex justify-between">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Enterprise Runner Load</span>
                                <span className="text-xs font-black text-white">62%</span>
                            </div>
                            <div className="h-2 bg-white/5 rounded-full overflow-hidden">
                                <div className="h-full bg-white" style={{ width: '62%' }}></div>
                            </div>
                        </div>
                        <div className="flex flex-col gap-2">
                            <div className="flex justify-between">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Sandbox Utilization</span>
                                <span className="text-xs font-black text-white">54%</span>
                            </div>
                            <div className="h-2 bg-white/5 rounded-full overflow-hidden">
                                <div className="h-full bg-[var(--s-accent-orange)]" style={{ width: '54%' }}></div>
                            </div>
                        </div>
                        <div className="pt-6 border-t border-[var(--s-border)] flex items-center justify-between">
                            <div className="flex flex-col">
                                <span className="text-[20px] font-black text-white">2.3 <span className="text-[8px] text-[var(--s-text-muted)]">MIN</span></span>
                                <span className="text-[8px] font-bold text-[var(--s-text-muted)] uppercase tracking-widest">Avg Task Cycle</span>
                            </div>
                            <Server size={32} style={{ color: 'rgba(255,255,255,0.05)' }} />
                        </div>
                    </div>
                </div>

            </div>
        </div>
    );
};

export default AgentsPage;
