import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Search, Cpu, Workflow, ListChecks, Play, CheckCircle,
    Terminal, Bell, ArrowRight, Zap, Layers, Activity,
    Database, Shield, RotateCcw, LayoutGrid
} from 'lucide-react';
import './WorkflowCanvas.css';

const Node = ({ type, title, status, x, y, delay = 0, isActive = false }) => {
    const getIcon = () => {
        switch (type) {
            case 'agent': return <Cpu size={16} />;
            case 'scan': return <Search size={16} />;
            case 'plan': return <ListChecks size={16} />;
            case 'exec': return <Play size={16} />;
            case 'success': return <CheckCircle size={16} />;
            case 'discovery': return <Layers size={14} />;
            case 'database': return <Database size={14} />;
            case 'security': return <Shield size={14} />;
            default: return <Workflow size={16} />;
        }
    };

    return (
        <motion.div
            initial={{ scale: 0.8, opacity: 0, x, y }}
            animate={{ scale: 1, opacity: 1, x, y }}
            transition={{ type: "spring", stiffness: 300, damping: 25, delay }}
            className={`canvas-node ${isActive ? 'active' : ''}`}
            style={{ position: 'absolute' }}
        >
            <div className="node-header">
                <div className="flex justify-between items-start">
                    <div className="node-title text-white">{title}</div>
                    <div className={`node-pulse ${isActive ? 'active' : ''}`} />
                </div>
                <div className="node-tag">{status}</div>
            </div>

            <div className="node-telemetry">
                <div className="telemetry-item">
                    <span className="tel-label">Resource</span>
                    <span className="tel-value">v-Node_08</span>
                </div>
                <div className="telemetry-item">
                    <span className="tel-label">Load</span>
                    <span className="tel-value">12.4%</span>
                </div>
            </div>
        </motion.div>
    );
};

const Connection = ({ start, end, isActive, isDone }) => {
    const midX = (start.x + end.x) / 2;
    const path = `M ${start.x + 250} ${start.y + 60} C ${midX + 125} ${start.y + 60}, ${midX + 125} ${end.y + 60}, ${end.x} ${end.y + 60}`;

    return (
        <svg style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none', zIndex: 0 }}>
            <motion.path
                d={path}
                className={`connection-line ${isActive ? 'active' : ''}`}
                initial={{ pathLength: 0, opacity: 0 }}
                animate={{ pathLength: 1, opacity: 1 }}
                transition={{ duration: 1.5 }}
                stroke={isDone ? "white" : isActive ? "var(--s-accent-orange)" : "rgba(255,255,255,0.05)"}
            />
        </svg>
    );
};

const WorkflowCanvas = () => {
    const [prompt, setPrompt] = useState('');
    const [phase, setPhase] = useState('idle');
    const [nodes, setNodes] = useState([]);
    const [logs, setLogs] = useState([]);

    const startSimulation = () => {
        if (!prompt) return;
        setPhase('mission_authorized');
        setNodes([
            { id: 'gimil', type: 'agent', title: 'Orchestrator', status: 'SYNCHRONIZING', x: 50, y: 250 }
        ]);
        setLogs([{ time: '15:16:31', text: `MISSION_RECEIVED: ${prompt.toUpperCase()}` }]);
    };

    useEffect(() => {
        if (phase === 'mission_authorized') {
            const timer = setTimeout(() => {
                setNodes(prev => [
                    ...prev,
                    { id: 'scan-infra', type: 'scan', title: 'Infra Sentinel', status: 'SCANNING', x: 400, y: 250, parent: 'gimil' },
                    { id: 'scan-k8s', type: 'discovery', title: 'Cluster_Alpha', status: 'VERIFIED', x: 750, y: 100, parent: 'scan-infra' },
                    { id: 'scan-db', type: 'database', title: 'Vault_Store', status: 'LOCKED', x: 750, y: 250, parent: 'scan-infra' },
                    { id: 'scan-sec', type: 'security', title: 'Proxy_Wall', status: 'NOMINAL', x: 750, y: 400, parent: 'scan-infra' }
                ]);
                setLogs(prev => [...prev, { time: '15:16:45', text: 'INFRA_SENTINEL complete. Handshake verified.' }]);
                setPhase('analysis');
            }, 2000);
            return () => clearTimeout(timer);
        }
    }, [phase]);

    return (
        <div className="workflow-canvas-root">
            <div className="canvas-header">
                <div className="canvas-status">
                    <div className="status-dot" style={{ backgroundColor: phase === 'idle' ? 'var(--s-text-muted)' : 'white' }} />
                    <span>MISSION: {phase.replace('_', ' ').toUpperCase()}</span>
                </div>
                <div className="canvas-controls">
                    <button className="canvas-btn" onClick={() => { setPhase('idle'); setNodes([]); setLogs([]); }}>
                        <RotateCcw size={12} /> SYNC_RESET
                    </button>
                    <button className="canvas-btn highlight">
                        <LayoutGrid size={12} /> VIEW_MATRIX
                    </button>
                </div>
            </div>

            <div className="canvas-viewport" style={{ overflow: 'hidden' }}>
                {nodes.map(node => node.parent && (
                    <Connection
                        key={`conn-${node.id}`}
                        start={nodes.find(n => n.id === node.parent)}
                        end={node}
                        isActive={node.status !== 'completed'}
                        isDone={node.status === 'completed'}
                    />
                ))}
                {nodes.map(node => (
                    <Node
                        key={node.id}
                        {...node}
                        isActive={node.status.includes('ING') || node.status === 'RUNNING'}
                    />
                ))}
            </div>

            {/* Tactical Input Overlay */}
            <div style={{ position: 'absolute', bottom: '40px', left: '50%', transform: 'translateX(-50%)', width: '100%', maxWidth: '800px', padding: '0 40px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
                <div className="flex gap-4">
                    <div className="flex-1 bg-black/60 backdrop-blur-xl border border-white/10 rounded-full flex items-center px-8 py-2">
                        <Terminal size={16} style={{ color: 'var(--s-text-muted)', marginRight: '16px' }} />
                        <input
                            type="text"
                            placeholder="INITIALIZE MISSION PARAMETERS..."
                            className="bg-transparent border-none outline-none text-white font-mono text-xs font-black uppercase tracking-widest flex-1 py-4"
                            value={prompt}
                            onChange={(e) => setPrompt(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && startSimulation()}
                        />
                        <button
                            onClick={startSimulation}
                            className="w-10 h-10 bg-white rounded-full flex items-center justify-center text-black hover:scale-105 transition-all"
                        >
                            <ArrowRight size={20} />
                        </button>
                    </div>
                </div>
                <div className="flex justify-center gap-6">
                    <span className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest cursor-pointer hover:text-white transition-colors">/optimize_pipeline</span>
                    <span className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest cursor-pointer hover:text-white transition-colors">/fix_production_spike</span>
                    <span className="text-[10px] font-black text-[var(--s-text-muted)] uppercase tracking-widest cursor-pointer hover:text-white transition-colors">/security_audit</span>
                </div>
            </div>

            {/* Event Log Overlay (Minimal) */}
            <div style={{ position: 'absolute', right: '40px', top: '120px', width: '300px', bottom: '200px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
                <div className="flex items-center gap-2 mb-2">
                    <span className="text-[10px] font-black text-white uppercase tracking-widest">Global Telemetry</span>
                    <div className="flex-1 h-[1px] bg-white/10" />
                </div>
                <div className="flex-1 overflow-y-auto font-mono text-[9px] space-y-4 pr-4">
                    {logs.map((log, i) => (
                        <div key={i} className="flex gap-4 items-start opacity-70 hover:opacity-100 transition-opacity">
                            <span style={{ color: 'var(--s-text-muted)' }}>{log.time}</span>
                            <span style={{ color: 'white' }}>{log.text}</span>
                        </div>
                    ))}
                    {phase !== 'idle' && <div className="text-white animate-pulse">_</div>}
                </div>
            </div>
        </div>
    );
};

export default WorkflowCanvas;
