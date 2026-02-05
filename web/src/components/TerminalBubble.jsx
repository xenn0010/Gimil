import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Terminal, Send, X } from 'lucide-react';
import { runIntegration } from '../lib/integrationApi';

const STORAGE_POS = 'fde_terminal_pos_v1';
const STORAGE_KEY = 'fde_api_key_v1';

const clamp = (value, min, max) => Math.min(Math.max(value, min), max);

const TerminalBubble = () => {
    const bubbleRef = useRef(null);
    const dragRef = useRef({ dragging: false, offsetX: 0, offsetY: 0 });
    const [expanded, setExpanded] = useState(false);
    const [position, setPosition] = useState({ x: 0, y: 0 });
    const [apiKey, setApiKey] = useState(() => localStorage.getItem(STORAGE_KEY) || '');
    const [input, setInput] = useState('');
    const [messages, setMessages] = useState([
        { id: 'm1', role: 'system', text: 'Bridge terminal online. Ask for a mission or status.' },
    ]);
    const [sending, setSending] = useState(false);

    useEffect(() => {
        const saved = localStorage.getItem(STORAGE_POS);
        if (saved) {
            try {
                const parsed = JSON.parse(saved);
                setPosition(parsed);
                return;
            } catch {
                // ignore parse errors
            }
        }
        const defaultX = window.innerWidth - 120;
        const defaultY = window.innerHeight - 140;
        setPosition({ x: defaultX, y: defaultY });
    }, []);

    useEffect(() => {
        localStorage.setItem(STORAGE_POS, JSON.stringify(position));
    }, [position]);

    useEffect(() => {
        localStorage.setItem(STORAGE_KEY, apiKey);
    }, [apiKey]);

    useEffect(() => {
        const handleMove = (event) => {
            if (!dragRef.current.dragging) return;
            const bubble = bubbleRef.current;
            if (!bubble) return;
            const width = bubble.offsetWidth || 320;
            const height = bubble.offsetHeight || 64;
            const nextX = clamp(event.clientX - dragRef.current.offsetX, 12, window.innerWidth - width - 12);
            const nextY = clamp(event.clientY - dragRef.current.offsetY, 12, window.innerHeight - height - 12);
            setPosition({ x: nextX, y: nextY });
        };

        const handleUp = () => {
            dragRef.current.dragging = false;
        };

        window.addEventListener('pointermove', handleMove);
        window.addEventListener('pointerup', handleUp);
        return () => {
            window.removeEventListener('pointermove', handleMove);
            window.removeEventListener('pointerup', handleUp);
        };
    }, []);

    useEffect(() => {
        const bubble = bubbleRef.current;
        if (!bubble) return;
        const width = bubble.offsetWidth || 320;
        const height = bubble.offsetHeight || 64;
        setPosition((prev) => ({
            x: clamp(prev.x, 12, window.innerWidth - width - 12),
            y: clamp(prev.y, 12, window.innerHeight - height - 12),
        }));
    }, [expanded]);

    const handleDragStart = (event) => {
        const bubble = bubbleRef.current;
        if (!bubble) return;
        dragRef.current.dragging = true;
        dragRef.current.offsetX = event.clientX - bubble.getBoundingClientRect().left;
        dragRef.current.offsetY = event.clientY - bubble.getBoundingClientRect().top;
    };

    const handleSend = async () => {
        if (!input.trim()) return;
        const text = input.trim();
        setInput('');
        const messageId = `${Date.now()}-${Math.random()}`;
        setMessages((prev) => [...prev, { id: messageId, role: 'user', text }]);

        if (!apiKey) {
            setMessages((prev) => [
                ...prev,
                { id: `${messageId}-err`, role: 'system', text: 'Add an API key to run a mission.' },
            ]);
            return;
        }

        try {
            setSending(true);
            const response = await runIntegration(apiKey, {
                objective: text,
            });
            setMessages((prev) => [
                ...prev,
                { id: `${messageId}-ok`, role: 'system', text: `Run queued: ${response.runId}` },
            ]);
        } catch (error) {
            setMessages((prev) => [
                ...prev,
                { id: `${messageId}-fail`, role: 'system', text: error.message || 'Run failed.' },
            ]);
        } finally {
            setSending(false);
        }
    };

    const bubbleStyle = useMemo(
        () => ({
            left: `${position.x}px`,
            top: `${position.y}px`,
        }),
        [position]
    );

    return (
        <div ref={bubbleRef} className={`terminal-bubble ${expanded ? 'expanded' : 'collapsed'}`} style={bubbleStyle}>
            <div className="terminal-bubble-handle" onPointerDown={handleDragStart}>
                <div className="terminal-bubble-icon">
                    <Terminal size={18} />
                </div>
                <div className="terminal-bubble-title">{expanded ? 'Bridge Terminal' : '>_'}</div>
                {expanded && (
                    <button
                        className="terminal-bubble-close"
                        onPointerDown={(event) => event.stopPropagation()}
                        onClick={() => setExpanded(false)}
                    >
                        <X size={14} />
                    </button>
                )}
                {!expanded && (
                    <button
                        className="terminal-bubble-open"
                        onPointerDown={(event) => event.stopPropagation()}
                        onClick={() => setExpanded(true)}
                    >
                        Open
                    </button>
                )}
            </div>

            {expanded && (
                <div className="terminal-bubble-body">
                    <div className="terminal-bubble-row">
                        <span className="terminal-bubble-label">API key</span>
                        <input
                            type="password"
                            value={apiKey}
                            onChange={(event) => setApiKey(event.target.value)}
                            placeholder="paste integration key"
                            onPointerDown={(event) => event.stopPropagation()}
                        />
                    </div>
                    <div className="terminal-bubble-messages">
                        {messages.map((message) => (
                            <div key={message.id} className={`terminal-bubble-msg ${message.role}`}>
                                {message.text}
                            </div>
                        ))}
                    </div>
                    <div className="terminal-bubble-input">
                        <input
                            type="text"
                            value={input}
                            onChange={(event) => setInput(event.target.value)}
                            placeholder="Ask the bridge..."
                            onPointerDown={(event) => event.stopPropagation()}
                            onKeyDown={(event) => {
                                if (event.key === 'Enter') handleSend();
                            }}
                        />
                        <button onPointerDown={(event) => event.stopPropagation()} onClick={handleSend} disabled={sending}>
                            <Send size={14} />
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
};

export default TerminalBubble;
