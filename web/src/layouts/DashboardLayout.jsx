import React from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
    LayoutGrid, Users, Key, Settings, Plus, LogOut, Search,
    Activity, Database, Cpu, Zap, Shield, Terminal,
    Box, MessageSquare, Bell, ChevronDown, Workflow, ListChecks
} from 'lucide-react';
import '../claude.css';
import TerminalBubble from '../components/TerminalBubble';

const DashboardLayout = () => {
    const navigate = useNavigate();
    const location = useLocation();

    return (
        <div className="dashboard-container">
            {/* High-Density Vertical System Rail */}
            <aside className="sidebar">
                <div className="logo-container" style={{ marginBottom: '40px' }}>
                    <div style={{ width: '32px', height: '32px', backgroundColor: 'white', borderRadius: '4px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'black', fontWeight: '900', fontSize: '12px' }}>
                        G
                    </div>
                </div>

                <nav className="flex flex-col">
                    <button className={`nav-item ${location.pathname === '/dashboard' ? 'active' : ''}`} onClick={() => navigate('/dashboard')} title="Bridge Control"><LayoutGrid size={18} /></button>
                    <button className={`nav-item ${location.pathname === '/dashboard/workbench' ? 'active' : ''}`} onClick={() => navigate('/dashboard/workbench')} title="Mission Control"><Workflow size={18} /></button>
                    <button className={`nav-item ${location.pathname === '/dashboard/agents' ? 'active' : ''}`} onClick={() => navigate('/dashboard/agents')} title="Agent Phalanx"><Users size={18} /></button>
                    <button className={`nav-item ${location.pathname === '/dashboard/logs' ? 'active' : ''}`} onClick={() => navigate('/dashboard/logs')} title="Mission Logs"><ListChecks size={18} /></button>
                    <button className={`nav-item ${location.pathname === '/dashboard/api-keys' ? 'active' : ''}`} onClick={() => navigate('/dashboard/api-keys')} title="Identity"><Key size={18} /></button>
                    <button className={`nav-item ${location.pathname === '/dashboard/settings' ? 'active' : ''}`} onClick={() => navigate('/dashboard/settings')} title="System"><Settings size={18} /></button>
                </nav>

                <button className="add-btn" onClick={() => navigate('/dashboard/deploy')} title="Provision Unit">
                    <Plus size={18} />
                </button>
            </aside>

            {/* Engineering Surface */}
            <main className="flex-1 flex flex-col">
                {/* Dribbble-Style Pill Header (Professional) */}
                <header className="flex justify-between items-center" style={{ height: '100px', padding: '0 40px' }}>
                    <div className="flex gap-4">
                        <button
                            onClick={() => navigate('/dashboard')}
                            className={`flex items-center gap-2 ${location.pathname === '/dashboard' ? 'text-black bg-white' : 'text-[var(--s-text-secondary)] bg-transparent border border-[var(--s-border)]'}`}
                            style={{ padding: '12px 24px', borderRadius: '9999px', fontSize: '10px', fontWeight: '900', textTransform: 'uppercase', letterSpacing: '0.1em', border: location.pathname === '/dashboard' ? 'none' : '1px solid var(--s-border)' }}
                        >
                            <Box size={14} /> Bridge Control
                        </button>
                        <button
                            onClick={() => navigate('/dashboard/workbench')}
                            className={`flex items-center gap-2 ${location.pathname === '/dashboard/workbench' ? 'text-black bg-white' : 'text-[var(--s-text-secondary)] bg-transparent border border-[var(--s-border)]'}`}
                            style={{ padding: '12px 24px', borderRadius: '9999px', fontSize: '10px', fontWeight: '900', textTransform: 'uppercase', letterSpacing: '0.1em', border: location.pathname === '/dashboard/workbench' ? 'none' : '1px solid var(--s-border)' }}
                        >
                            <Activity size={14} /> Mission Control
                        </button>
                        <button className="flex items-center gap-2" style={{ padding: '12px 24px', borderRadius: '9999px', fontSize: '10px', fontWeight: '900', textTransform: 'uppercase', letterSpacing: '0.1em', backgroundColor: 'transparent', border: '1px solid var(--s-border)', color: 'var(--s-text-secondary)' }}>
                            <Shield size={14} /> Security
                        </button>
                    </div>

                    <div className="flex items-center gap-6">
                        <div className="text-right">
                            <div className="text-white font-black uppercase tracking-tight" style={{ fontSize: '12px' }}>System Admin</div>
                            <div className="font-mono" style={{ fontSize: '10px', color: 'var(--s-text-muted)', fontWeight: '700' }}>ID: 0x7A...F4</div>
                        </div>
                        <div style={{ width: '44px', height: '44px', borderRadius: '50%', backgroundColor: 'var(--s-bg-pill)', border: '1px solid var(--s-border-strong)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'white', fontWeight: '900', fontSize: '12px' }}>
                            AD
                        </div>
                    </div>
                </header>

                <div className="flex-1 overflow-y-auto" style={{ padding: location.pathname === '/dashboard/workbench' ? '0' : '0 40px 40px 40px' }}>
                    <Outlet />
                </div>
            </main>
            <TerminalBubble />
        </div>
    );
};

export default DashboardLayout;
