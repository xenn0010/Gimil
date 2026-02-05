import React, { useState, useEffect, useRef } from 'react';
import { Terminal as TerminalIcon, Play, Square, RefreshCcw } from 'lucide-react';

const TerminalDemo = () => {
    const [lines, setLines] = useState([
        { type: 'command', text: 'gimil status --all' },
        { type: 'output', text: 'Checking autonomous unit health...' },
        { type: 'success', text: '✔ AG-01 (Frontend-Arch): Operational' },
        { type: 'success', text: '✔ AG-02 (Backend-Ops): Operational' },
        { type: 'warning', text: '⚠ AG-09 (Integrator): Critical latency detected in downstream API' },
        { type: 'command', text: 'gimil remediate AG-09' },
    ]);
    const [isTyping, setIsTyping] = useState(false);
    const scrollRef = useRef(null);

    const demoscript = [
        { type: 'output', text: 'Analyzing remediation path for AG-09...' },
        { type: 'output', text: 'Detected missing retry logic in upstream client.' },
        { type: 'output', text: 'Generating patch [patch-2026-01-25-x1]...' },
        { type: 'success', text: '✔ Patch generated.' },
        { type: 'output', text: 'Running regression tests...' },
        { type: 'success', text: '✔ All tests passed.' },
        { type: 'command', text: 'gimil deploy AG-09 --patch patch-2026-01-25-x1' },
        { type: 'output', text: 'Deploying to staging cluster...' },
        { type: 'success', text: '✔ Hot-swap complete. Latency normalized.' },
        { type: 'output', text: 'Monitoring traffic for anomalies...' },
        { type: 'success', text: '✔ Mission Successful.' },
    ];

    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [lines]);

    useEffect(() => {
        let timeout;
        const runDemo = async () => {
            for (const step of demoscript) {
                setIsTyping(true);
                await new Promise(r => setTimeout(r, 800 + Math.random() * 1000));
                setLines(prev => [...prev, step]);
                setIsTyping(false);
            }

            // Wait and reset
            await new Promise(r => setTimeout(r, 5000));
            setLines([
                { type: 'command', text: 'gimil status --all' },
                { type: 'output', text: 'Checking autonomous unit health...' },
                { type: 'success', text: '✔ AG-01 (Frontend-Arch): Operational' },
                { type: 'success', text: '✔ AG-02 (Backend-Ops): Operational' },
                { type: 'warning', text: '⚠ AG-09 (Integrator): Critical latency detected in downstream API' },
                { type: 'command', text: 'gimil remediate AG-09' },
            ]);
            runDemo();
        };

        timeout = setTimeout(runDemo, 2000);
        return () => clearTimeout(timeout);
    }, []);

    const getColor = (type) => {
        switch (type) {
            case 'command': return '#fff';
            case 'success': return '#4ade80';
            case 'warning': return '#fbbf24';
            case 'error': return '#f87171';
            default: return '#94a3b8';
        }
    };

    return (
        <div className="terminal-container" style={{
            background: '#0a0a0a',
            border: '1px solid #1f1f1f',
            borderRadius: '12px',
            overflow: 'hidden',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5)',
            fontFamily: 'JetBrains Mono, Menlo, monospace',
            fontSize: '14px',
            height: '400px',
            display: 'flex',
            flexDirection: 'column'
        }}>
            <div className="terminal-header" style={{
                background: '#141414',
                padding: '10px 16px',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                borderBottom: '1px solid #1f1f1f'
            }}>
                <div style={{ display: 'flex', gap: '6px' }}>
                    <div style={{ width: '12px', height: '12px', borderRadius: '50%', background: '#ff5f56' }}></div>
                    <div style={{ width: '12px', height: '12px', borderRadius: '50%', background: '#ffbd2e' }}></div>
                    <div style={{ width: '12px', height: '12px', borderRadius: '50%', background: '#27c93f' }}></div>
                </div>
                <div style={{ color: '#666', fontSize: '11px', marginLeft: '12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <TerminalIcon size={12} /> gimil — bash — 80x24
                </div>
            </div>
            <div
                ref={scrollRef}
                className="terminal-body"
                style={{
                    padding: '20px',
                    flex: 1,
                    overflowY: 'auto',
                    lineHeight: '1.6'
                }}
            >
                {lines.map((line, i) => (
                    <div key={i} style={{ marginBottom: '4px' }}>
                        {line.type === 'command' && (
                            <span style={{ color: '#666', marginRight: '8px' }}>$</span>
                        )}
                        <span style={{ color: getColor(line.type) }}>
                            {line.text}
                        </span>
                    </div>
                ))}
                {isTyping && (
                    <div style={{ display: 'inline-block', width: '8px', height: '18px', background: '#fff', marginLeft: '4px', verticalAlign: 'middle', animation: 'blink 1s step-end infinite' }}></div>
                )}
                <style>
                    {`
                        @keyframes blink {
                            0%, 100% { opacity: 1; }
                            50% { opacity: 0; }
                        }
                    `}
                </style>
            </div>
        </div>
    );
};

export default TerminalDemo;
