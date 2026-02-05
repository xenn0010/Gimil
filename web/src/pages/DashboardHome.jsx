import React from 'react';
import { MoreHorizontal, ChevronDown, Sliders, Activity, Database, Cpu, Zap, Shield, Terminal, ArrowUpRight, Share2, Globe, Server, CheckCircle2, Circle, GitBranch, Layers, Clock } from 'lucide-react';
import '../dashboard.css';

const DashboardHome = () => {
    return (
        <div className="flex flex-col gap-10" style={{ maxWidth: '1600px', margin: '0 auto' }}>
            {/* Context Breadcrumbs & Controls */}
            <div className="flex justify-between items-center">
                <div className="flex flex-col gap-1">
                    <h1 className="text-4xl font-black text-white uppercase tracking-tighter">Bridge Command</h1>
                    <div className="flex items-center gap-2">
                        <div style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: 'white' }}></div>
                        <span className="text-[10px] font-black text-white uppercase tracking-widest">Startup ↔ Enterprise Bridge Online</span>
                    </div>
                </div>
                <div className="flex gap-4">
                    <div className="flex items-center gap-3 bg-[var(--s-bg-panel)] px-6 py-3 border border-[var(--s-border)] rounded-full cursor-pointer hover:bg-[var(--s-bg-pill)] transition-colors">
                        <span className="text-[10px] text-[var(--s-text-muted)] font-black uppercase tracking-widest">Integration:</span>
                        <span className="text-xs font-black text-white">STARTUP_A ↔ ENTERPRISE_B</span>
                        <ChevronDown size={14} className="text-[var(--s-text-muted)]" />
                    </div>
                    <div className="w-12 h-12 flex items-center justify-center bg-[var(--s-bg-panel)] border border-[var(--s-border)] rounded-full text-white hover:bg-[var(--s-bg-pill)] transition-all">
                        <Sliders size={20} />
                    </div>
                </div>
            </div>

            {/* Main Aesthetic Grid */}
            <div className="bento-grid">

                {/* Active Integration Bridges (Left Column) */}
                <div className="bento-card" style={{ gridColumn: 'span 4', gridRow: 'span 2' }}>
                    <div className="flex justify-between items-center" style={{ marginBottom: '40px' }}>
                        <h3 className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Active Connectors</h3>
                        <Share2 size={18} className="text-[var(--s-text-muted)]" />
                    </div>
                    <div className="flex-1 flex flex-col gap-6">
                        {[
                            { startup: 'Startup A', enterprise: 'Enterprise B', tasks: 3, status: 'ACTIVE' },
                            { startup: 'Startup A', enterprise: 'Enterprise C', tasks: 1, status: 'PAUSED' },
                            { startup: 'Startup A', enterprise: 'Enterprise D', tasks: 2, status: 'ACTIVE' },
                            { startup: 'Startup A', enterprise: 'Enterprise E', tasks: 0, status: 'BOOTSTRAP' }
                        ].map((bridge, i) => (
                            <div key={i} className="flex flex-col p-6 bg-black/40 border border-[var(--s-border)] rounded-[24px] hover:border-white transition-all group cursor-pointer">
                                <div className="flex items-center justify-between mb-4">
                                    <div className="flex items-center gap-3">
                                        <div className="w-8 h-8 rounded-full bg-[var(--s-bg-pill)] flex items-center justify-center border border-[var(--s-border)]">
                                            <Globe size={14} className="text-white" />
                                        </div>
                                        <div className="flex flex-col">
                                            <span className="text-xs font-black text-white uppercase tracking-tight">{bridge.startup}</span>
                                            <span className="text-[8px] font-black text-[var(--s-text-muted)] uppercase">Bridge Target: {bridge.enterprise}</span>
                                        </div>
                                    </div>
                                    <div className="text-right">
                                        <span className="text-[10px] font-black text-white uppercase tracking-widest">{bridge.status}</span>
                                        <div className="flex items-center gap-1 justify-end">
                                            <div style={{ width: '4px', height: '4px', borderRadius: '50%', backgroundColor: 'white' }}></div>
                                            <span className="text-[8px] font-black text-[var(--s-text-muted)] uppercase">{bridge.tasks} Tasks</span>
                                        </div>
                                    </div>
                                </div>
                                <div className="h-1 bg-[var(--s-bg-pill)] rounded-full overflow-hidden">
                                    <div style={{ width: `${(bridge.tasks / 20) * 100}%`, height: '100%', backgroundColor: 'white' }}></div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Mission Work Tree (The Heart of the Request) */}
                <div className="bento-card" style={{ gridColumn: 'span 8', gridRow: 'span 2' }}>
                    <div className="flex justify-between items-center" style={{ marginBottom: '40px' }}>
                        <div className="flex flex-col">
                            <h3 className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Autonomous Work Tree</h3>
                            <span className="text-xs font-black text-white uppercase tracking-tight">Active Mission: Legacy Data → Clean API</span>
                        </div>
                        <div className="flex gap-2">
                            <span className="px-4 py-2 bg-white text-black rounded-full text-[9px] font-black uppercase tracking-widest">6 Completed</span>
                            <span className="px-4 py-2 bg-[var(--s-bg-pill)] text-white rounded-full text-[9px] font-black uppercase tracking-widest border border-[var(--s-border)]">1 Running</span>
                        </div>
                    </div>

                    <div className="flex-1 relative pl-8 pb-4">
                        {/* Tree Line */}
                        <div className="absolute left-[7px] top-2 bottom-0 w-[1px] bg-[var(--s-border)]" />

                        <div className="flex flex-col gap-12">
                            {[
                                {
                                    title: 'Discovery & Mapping',
                                    status: 'DONE',
                                    tasks: [
                                        { name: 'Scan legacy schema', time: '13:40', status: 'OK' },
                                        { name: 'Identify data gaps', time: '13:42', status: 'OK' }
                                    ]
                                },
                                {
                                    title: 'Transform & Normalize',
                                    status: 'RUNNING',
                                    tasks: [
                                        { name: 'Normalize invoice fields', time: '13:55', status: 'EXECUTING' },
                                        { name: 'Deduplicate customers', time: '14:02', status: 'PENDING' }
                                    ]
                                },
                                {
                                    title: 'API & PR Delivery',
                                    status: 'PENDING',
                                    tasks: [
                                        { name: 'Generate API schema', status: 'WAITING' },
                                        { name: 'Open PR + report', status: 'LOCKED' }
                                    ]
                                }
                            ].map((branch, i) => (
                                <div key={i} className="relative">
                                    {/* Branch Node */}
                                    <div className="absolute -left-[32px] top-0 w-4 h-4 rounded-full bg-black border-2 border-white z-10 flex items-center justify-center">
                                        {branch.status === 'DONE' ? <CheckCircle2 size={8} className="text-white" /> : branch.status === 'RUNNING' ? <div className="w-1.5 h-1.5 bg-white rounded-full animate-pulse" /> : null}
                                    </div>

                                    <div className="flex flex-col gap-4">
                                        <div className="flex justify-between items-center">
                                            <span className="text-xs font-black text-white uppercase tracking-widest">{branch.title}</span>
                                            <span className={`text-[9px] font-black uppercase tracking-widest ${branch.status === 'RUNNING' ? 'text-[var(--s-accent-orange)]' : 'text-[var(--s-text-muted)]'}`}>{branch.status}</span>
                                        </div>

                                        <div className="grid grid-cols-2 gap-4">
                                            {branch.tasks.map((task, j) => (
                                                <div key={j} className="p-4 bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-[16px] flex justify-between items-center group hover:border-white/40 transition-all">
                                                    <div className="flex items-center gap-3">
                                                        <div className={`w-1.5 h-1.5 rounded-full ${task.status === 'OK' ? 'bg-white' : task.status === 'EXECUTING' ? 'bg-[var(--s-accent-orange)] animate-pulse' : 'bg-[var(--s-text-muted)]'}`} />
                                                        <span className="text-[10px] font-black text-[var(--s-text-secondary)] uppercase tracking-tight">{task.name}</span>
                                                    </div>
                                                    {task.time && <span className="font-mono text-[9px] text-[var(--s-text-muted)]">{task.time}</span>}
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>

                {/* Fleet Metrics (Bottom Row) */}
                <div className="bento-card" style={{ gridColumn: 'span 4' }}>
                    <div className="flex justify-between items-center mb-8">
                        <h3 className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Runner Utilization</h3>
                        <Cpu size={16} className="text-[var(--s-text-muted)]" />
                    </div>
                    <div className="flex gap-4 items-center">
                        <span className="text-5xl font-black text-white">57%</span>
                        <div className="flex flex-col">
                            <span className="text-[10px] font-black text-white uppercase tracking-widest">Healthy Load</span>
                            <span className="text-[8px] font-black text-[var(--s-text-muted)] uppercase">Auto-Scale Ready</span>
                        </div>
                    </div>
                </div>

                <div className="bento-card" style={{ gridColumn: 'span 4' }}>
                    <div className="flex justify-between items-center mb-8">
                        <h3 className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Run Latency</h3>
                        <Zap size={16} className="text-[var(--s-text-muted)]" />
                    </div>
                    <div className="flex gap-4 items-center">
                        <span className="text-5xl font-black text-white">18s</span>
                        <div className="flex flex-col">
                            <span className="text-[10px] font-black text-white uppercase tracking-widest">Cold Start</span>
                            <span className="text-[8px] font-black text-[var(--s-text-muted)] uppercase">Enterprise Runner</span>
                        </div>
                    </div>
                </div>

                <div className="bento-card" style={{ gridColumn: 'span 4' }}>
                    <div className="flex justify-between items-center mb-8">
                        <h3 className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Approval Rate</h3>
                        <Shield size={16} className="text-[var(--s-text-muted)]" />
                    </div>
                    <div className="flex gap-4 items-center">
                        <span className="text-5xl font-black text-white">96%</span>
                        <div className="flex flex-col">
                            <span className="text-[10px] font-black text-white uppercase tracking-widest">Human-Gated</span>
                            <span className="text-[8px] font-black text-[var(--s-text-muted)] uppercase">Zero Auto-Merge</span>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    );
};

export default DashboardHome;
