import React, { useState, useEffect } from 'react';
import { Terminal, Shield, Code, Cpu } from 'lucide-react';
import '../dashboard.css';

const AgentsPage = () => {
    const [agents, setAgents] = useState([
        { id: 'AG-01', name: 'Frontend Arch', role: 'UI/UX Specialist', status: 'active', avatar: 'F', logs: [] },
        { id: 'AG-02', name: 'Backend Ops', role: 'Infrastructure', status: 'busy', avatar: 'B', logs: [] },
        { id: 'AG-03', name: 'Security Sentinel', role: 'Security', status: 'active', avatar: 'S', logs: [] },
        { id: 'AG-04', name: 'Data Pipeline', role: 'Data Engineer', status: 'active', avatar: 'D', logs: [] },
    ]);

    // Simulate live logs (simplified for clean UI)
    useEffect(() => {
        const interval = setInterval(() => {
            setAgents(prevAgents => prevAgents.map(agent => {
                const newLog = generateLog(agent.role);
                return {
                    ...agent,
                    logs: [newLog, ...agent.logs].slice(0, 10) // Keep fewer logs for cleaner UI
                };
            }));
        }, 3000); // Slower updates for calmness

        return () => clearInterval(interval);
    }, []);

    const generateLog = (role) => {
        const actions = {
            'UI/UX Specialist': ['Compiling assets...', 'Optimizing rendering path', 'Hot reloading module...', 'Updating DOM tree'],
            'Infrastructure': ['Scaling pod AG-92', 'Database replication sync', 'Health check passed', 'Latency optimization in progress'],
            'Security': ['Scanning incoming packets', 'Firewall rule updated', 'Token validation success', 'Encryption key rotation'],
            'Data Engineer': ['Ingesting event stream', 'ETL process integration', 'Query optimization', 'Cache invalidation']
        };

        const roleActions = actions[role] || ['Processing...', 'Idle loop'];
        const action = roleActions[Math.floor(Math.random() * roleActions.length)];
        const time = new Date().toLocaleTimeString('en-US', { hour12: false });

        return { time, message: action };
    };

    return (
        <div>
            <div className="flex justify-between items-center mb-6">
                <div>
                    <h2 className="page-title" style={{ fontSize: '1.8rem' }}>Personnel</h2>
                    <p className="page-subtitle">Manage active autonomous units and monitor their real-time output.</p>
                </div>
                <div className="flex gap-2">
                    <button className="claude-btn claude-btn-primary">
                        + New Agent
                    </button>
                </div>
            </div>

            <div className="grid gap-6">
                {agents.map((agent) => (
                    <div key={agent.id} className="claude-card">
                        <div className="flex justify-between items-start mb-4">
                            <div className="flex items-center">
                                <div className="agent-avatar-circle">{agent.avatar}</div>
                                <div>
                                    <h3 className="text-xl font-medium text-[#f2f0ed] font-serif">{agent.name}</h3>
                                    <div className="text-sm text-[#9e9a95]">{agent.role}</div>
                                </div>
                            </div>
                            <div className={`status-badge ${agent.status}`}>
                                {agent.status.charAt(0).toUpperCase() + agent.status.slice(1)}
                            </div>
                        </div>

                        <div className="agent-console-log">
                            <div className="text-xs text-[#75716c] mb-2 uppercase tracking-wider font-semibold">Live Output Stream</div>
                            {agent.logs.map((log, i) => (
                                <div key={i} className="mb-1">
                                    <span className="text-[#75716c] mr-2">{log.time}</span>
                                    <span className="text-[#9e9a95]">{log.message}</span>
                                </div>
                            ))}
                            {agent.logs.length === 0 && <span className="text-[#555]">Waiting for output...</span>}
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default AgentsPage;
