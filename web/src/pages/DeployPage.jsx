import React, { useState } from 'react';
import { Rocket, Zap, ShieldCheck, Terminal, Cpu, Database, Server, Plus, Info, ChevronDown, Share2 } from 'lucide-react';
import '../dashboard.css';

const DeployPage = () => {
    const [deployState, setDeployState] = useState('idle'); // idle, deploying, success
    const [config, setConfig] = useState({
        name: '',
        enterpriseEnv: '',
        startupWorkspace: '',
        accessMode: 'PROPOSE_PR',
        toolset: 'MCP_STANDARD',
        sandbox: 'MEDIUM'
    });

    const handleDeploy = (e) => {
        e.preventDefault();
        if (!config.name) return;
        setDeployState('deploying');
        setTimeout(() => setDeployState('success'), 2500);
    };

    if (deployState === 'success') {
        return (
            <div className="flex flex-col items-center justify-center min-h-[60vh] gap-8">
                <div className="bento-card items-center text-center" style={{ maxWidth: '600px', padding: '80px 40px' }}>
                    <div style={{ width: '80px', height: '80px', backgroundColor: 'white', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyCenter: 'center', color: 'black', marginBottom: '40px' }}>
                        <ShieldCheck size={40} />
                    </div>
                    <h2 className="text-4xl font-black text-white uppercase tracking-tighter mb-4">Runner Activated</h2>
                    <p className="text-xs font-black uppercase tracking-widest leading-relaxed mb-10" style={{ color: 'var(--s-text-secondary)' }}>
                        Runner <span className="text-white">{config.name}</span> is now linked to <span className="text-white">{config.enterpriseEnv || 'enterprise environment'}</span>. Sandbox and MCP bridge are live.
                    </p>
                    <div className="flex gap-4">
                        <button onClick={() => setDeployState('idle')} className="flex items-center gap-2 bg-white text-black px-8 py-3 rounded-full text-[10px] font-black uppercase tracking-widest">
                            Provision Next Runner
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="flex flex-col gap-10" style={{ maxWidth: '1200px', margin: '0 auto' }}>
            <div className="flex justify-between items-end">
                <div className="flex flex-col gap-1">
                    <h1 className="text-4xl font-black text-white uppercase tracking-tight">Bridge Deployment</h1>
                    <span className="text-[10px] text-[var(--s-text-muted)] font-black uppercase tracking-widest font-mono">Mission control / FDE provision portal</span>
                </div>
            </div>

            <div className="bento-grid">
                {/* Configuration Matrix */}
                <div className="bento-card" style={{ gridColumn: 'span 8' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">FDE Integration Protocol</span>
                        <Terminal size={16} style={{ color: 'var(--s-text-muted)' }} />
                    </div>

                    <div className="space-y-12">
                        {/* Unit Name & Bridge Target */}
                        <div className="grid grid-cols-2 gap-8">
                            <div>
                                <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>Runner Identifier</label>
                                <input
                                    type="text"
                                    placeholder="E.G. RUNNER-ENTERPRISE-B-01"
                                    className="w-full bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-full px-8 py-4 text-sm font-black text-white uppercase tracking-widest focus:border-white focus:outline-none transition-all placeholder:opacity-20"
                                    value={config.name}
                                    onChange={(e) => setConfig({ ...config, name: e.target.value })}
                                />
                            </div>
                            <div>
                                <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>Enterprise Environment</label>
                                <input
                                    type="text"
                                    placeholder="E.G. ENTERPRISE-B / PROD-VPC"
                                    className="w-full bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-full px-8 py-4 text-sm font-black text-white uppercase tracking-widest focus:border-white focus:outline-none transition-all placeholder:opacity-20"
                                    value={config.enterpriseEnv}
                                    onChange={(e) => setConfig({ ...config, enterpriseEnv: e.target.value })}
                                />
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-8">
                            <div>
                                <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>Startup Workspace</label>
                                <input
                                    type="text"
                                    placeholder="E.G. STARTUP-A / CORE-PLATFORM"
                                    className="w-full bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-full px-8 py-4 text-sm font-black text-white uppercase tracking-widest focus:border-white focus:outline-none transition-all placeholder:opacity-20"
                                    value={config.startupWorkspace}
                                    onChange={(e) => setConfig({ ...config, startupWorkspace: e.target.value })}
                                />
                            </div>
                            <div>
                                <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>Runner Scope</label>
                                <input
                                    type="text"
                                    placeholder="E.G. REPO + DB + MCP TOOLS"
                                    className="w-full bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-full px-8 py-4 text-sm font-black text-white uppercase tracking-widest focus:border-white focus:outline-none transition-all placeholder:opacity-20"
                                />
                            </div>
                        </div>

                        {/* Model & Role */}
                        <div className="grid grid-cols-2 gap-8">
                            <div>
                                <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>Access Mode</label>
                                <div className="relative">
                                    <select
                                        className="w-full bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-full px-8 py-4 text-xs font-black text-white uppercase tracking-widest appearance-none focus:border-white focus:outline-none"
                                        value={config.accessMode}
                                        onChange={(e) => setConfig({ ...config, accessMode: e.target.value })}
                                    >
                                        <option value="READ_ONLY">Read Only</option>
                                        <option value="PROPOSE_PR">Propose PR</option>
                                        <option value="OPEN_PR">Open PR</option>
                                    </select>
                                    <ChevronDown size={14} className="absolute right-6 top-1/2 -translate-y-1/2 text-[var(--s-text-muted)] pointer-events-none" />
                                </div>
                            </div>
                            <div>
                                <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>MCP Toolset</label>
                                <div className="relative">
                                    <select
                                        className="w-full bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-full px-8 py-4 text-xs font-black text-white uppercase tracking-widest appearance-none focus:border-white focus:outline-none"
                                        value={config.toolset}
                                        onChange={(e) => setConfig({ ...config, toolset: e.target.value })}
                                    >
                                        <option value="MCP_STANDARD">Standard (Repo + DB)</option>
                                        <option value="MCP_EXTENDED">Extended (UI + CLI)</option>
                                        <option value="MCP_CUSTOM">Custom Legacy Tooling</option>
                                    </select>
                                    <ChevronDown size={14} className="absolute right-6 top-1/2 -translate-y-1/2 text-[var(--s-text-muted)] pointer-events-none" />
                                </div>
                            </div>
                        </div>

                        {/* Resource Allocation */}
                        <div>
                            <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>Sandbox Profile</label>
                            <div className="grid grid-cols-4 gap-4">
                                {['SMALL', 'MEDIUM', 'LARGE', 'ISOLATED'].map((profile) => (
                                    <button
                                        key={profile}
                                        onClick={() => setConfig({ ...config, sandbox: profile })}
                                        className={`py-4 rounded-full text-[10px] font-black uppercase tracking-widest border transition-all ${config.sandbox === profile ? 'bg-white text-black border-white' : 'bg-transparent border-[var(--s-border)] text-[var(--s-text-muted)] hover:border-white hover:text-white'}`}
                                    >
                                        {profile}
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Action */}
                        <button
                            onClick={handleDeploy}
                            disabled={!config.name || deployState === 'deploying'}
                            className="w-full py-5 rounded-full bg-white text-black font-black uppercase text-[12px] tracking-[0.2em] hover:bg-opacity-90 transition-all flex items-center justify-center gap-4 disabled:opacity-20 disabled:cursor-not-allowed"
                        >
                            {deployState === 'deploying' ? (
                                <>
                                    <div className="w-4 h-4 border-2 border-black border-t-transparent rounded-full animate-spin"></div>
                                    Provisioning Runner...
                                </>
                            ) : (
                                <>Deploy Runner →</>
                            )}
                        </button>
                    </div>
                </div>

                {/* Info / Safety Sidebar */}
                <div className="col-span-4 flex flex-col gap-6">
                    <div className="bento-card">
                        <div className="bento-card-header">
                            <span className="bento-title">FDE Specification</span>
                            <Cpu size={16} className="text-[var(--s-accent-orange)]" />
                        </div>
                        <div className="space-y-6">
                            <div className="flex justify-between items-end border-b border-[var(--s-border)] pb-3">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Backbone Cluster</span>
                                <span className="text-xs font-black text-white font-mono">{config.accessMode}</span>
                            </div>
                            <div className="flex justify-between items-end border-b border-[var(--s-border)] pb-3">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Neural Shard</span>
                                <span className="text-xs font-black text-white font-mono">{config.sandbox}</span>
                            </div>
                            <div className="flex justify-between items-end border-b border-[var(--s-border)] pb-3">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Bridging Target</span>
                                <span className="text-xs font-black text-white font-mono">{config.enterpriseEnv || 'PENDING'}</span>
                            </div>
                            <div className="flex justify-between items-end border-b border-[var(--s-border)] pb-3">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Startup Workspace</span>
                                <span className="text-xs font-black text-white font-mono">{config.startupWorkspace || 'PENDING'}</span>
                            </div>
                        </div>
                    </div>

                    <div className="bento-card flex-1" style={{ backgroundColor: 'transparent', border: '1px solid var(--s-border)', borderStyle: 'dashed' }}>
                        <div className="flex gap-4 items-start">
                            <div className="p-3 bg-[var(--s-bg-pill)] rounded-full text-[var(--s-accent-orange)]">
                                <Share2 size={18} />
                            </div>
                            <div className="flex flex-col gap-2">
                                <span className="text-[10px] font-black text-white uppercase tracking-widest">Enterprise Runner</span>
                                <p className="text-[10px] font-bold text-[var(--s-text-muted)] leading-relaxed uppercase tracking-tighter">
                                    Runners live inside the enterprise boundary with sandboxed access to code, data, and internal tools.
                                    Every change is gated and shipped via PR.
                                </p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default DeployPage;
