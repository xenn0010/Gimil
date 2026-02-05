import React from 'react';
import '../App.css';

const LegalPage = ({ title }) => {
    return (
        <div className="app-container" style={{ background: '#000', minHeight: '100vh', padding: '100px 20px' }}>
            <nav className="navbar">
                <div className="nav-logo" onClick={() => window.location.href = '/'} style={{ cursor: 'pointer' }}>Gimil</div>
                <div className="nav-links">
                    <a href="/#product">Product</a>
                    <a href="/#demo">Live Demo</a>
                    <a href="/#solution">Solution</a>
                </div>
                <a href="/dashboard" className="nav-cta">Deploy Agent</a>
            </nav>

            <div style={{ maxWidth: '800px', margin: '0 auto', color: '#fff' }}>
                <h1 className="newsreader-italic" style={{ fontSize: '3rem', marginBottom: '2rem' }}>{title}</h1>
                <div style={{ color: '#9e9a95', lineHeight: '1.8', fontSize: '1.1rem' }}>
                    <p style={{ marginBottom: '1.5rem' }}>
                        Last updated: January 25, 2026
                    </p>
                    <p style={{ marginBottom: '1.5rem' }}>
                        This is a placeholder for the {title.toLowerCase()} of Gimil Systems Inc. In a production environment,
                        this page would contain detailed legal information regarding your rights and our obligations.
                    </p>
                    <h2 style={{ color: '#fff', fontSize: '1.5rem', marginTop: '3rem', marginBottom: '1rem' }}>1. Scope of Service</h2>
                    <p style={{ marginBottom: '1.5rem' }}>
                        Gimil provides autonomous forward deployed engineering agents. These agents are designed to operate
                        within your specified parameters and environment.
                    </p>
                    <h2 style={{ color: '#fff', fontSize: '1.5rem', marginTop: '3rem', marginBottom: '1rem' }}>2. Data Privacy</h2>
                    <p style={{ marginBottom: '1.5rem' }}>
                        Our agents are designed to be "Secure by Design," meaning they prioritize the protection of your
                        codebase and sensitive data.
                    </p>
                </div>
            </div>
        </div>
    );
};

export default LegalPage;
