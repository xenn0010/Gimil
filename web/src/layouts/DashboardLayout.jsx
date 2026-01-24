import React, { useState } from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { LayoutGrid, Users, Command, Settings, LogOut, Bell, Search, Hexagon, Key } from 'lucide-react';
import '../claude.css'; // Cinematic Void Theme

const DashboardLayout = () => {
    const navigate = useNavigate();
    const location = useLocation();

    const menuItems = [
        { label: 'Workbench', path: '/dashboard', icon: LayoutGrid },
        { label: 'Agents', path: '/dashboard/agents', icon: Users },
        { label: 'Deployments', path: '/dashboard/deploy', icon: Command },
    ];

    const sysItems = [
        { label: 'Settings', path: '/dashboard/settings', icon: Settings },
        { label: 'API Keys', path: '/dashboard/api-keys', icon: Key },
    ];

    return (
        <div className="dashboard-container">
            {/* Claude Style Sidebar */}
            <aside className="sidebar">
                <div className="sidebar-header">
                    <div className="logo-icon">G</div>
                    <span className="logo-text">Gimil</span>
                </div>

                <div className="nav-section-label">Platform</div>
                <nav className="sidebar-nav">
                    {menuItems.map((item) => (
                        <button
                            key={item.path}
                            className={`nav-item ${location.pathname === item.path ? 'active' : ''}`}
                            onClick={() => navigate(item.path)}
                        >
                            {/* Icons optional in minimal theme, but good for UX */}
                            <item.icon size={16} />
                            <span>{item.label}</span>
                        </button>
                    ))}
                </nav>

                <div className="nav-section-label">Account</div>
                <nav className="sidebar-nav">
                    {sysItems.map((item) => (
                        <button
                            key={item.path}
                            className={`nav-item ${location.pathname === item.path ? 'active' : ''}`}
                            onClick={() => navigate(item.path)}
                        >
                            <item.icon size={16} />
                            <span>{item.label}</span>
                        </button>
                    ))}
                </nav>

                <div className="sidebar-footer">
                    <button className="nav-item">
                        <LogOut size={16} />
                        <span>Log out</span>
                    </button>
                </div>
            </aside>

            {/* Main Content Area */}
            <main className="main-content">
                <header className="dashboard-header">
                    <div className="breadcrumbs">
                        <span>Organization</span>
                        <span style={{ color: '#666' }}>/</span>
                        <span className="breadcrumb-active">Default Project</span>
                    </div>

                    <div className="header-actions">
                        <button className="action-link">Docs</button>
                        <button className="action-link">Support</button>
                        <div className="user-avatar">AD</div>
                    </div>
                </header>

                <div className="content-scroll-area">
                    <Outlet />
                </div>
            </main>
        </div>
    );
};

export default DashboardLayout;
