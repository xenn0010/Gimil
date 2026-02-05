import React, { useEffect, useMemo, useState } from 'react';
import { Copy, Plus, Trash2, Key, Shield, Lock, Server } from 'lucide-react';
import '../dashboard.css';
import { bootstrapDemo, createApiKey, listApiKeys } from '../lib/integrationApi';

const ApiKeysPage = () => {
    const [keys, setKeys] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [lastCreatedKey, setLastCreatedKey] = useState('');
    const [integration, setIntegration] = useState(null);
    const [startup, setStartup] = useState(null);
    const [enterprise, setEnterprise] = useState(null);

    const maskedKey = useMemo(() => {
        if (!lastCreatedKey) return '';
        const parts = lastCreatedKey.split('_');
        return `${parts[0]}_${parts[1]}_••••••••••••`;
    }, [lastCreatedKey]);

    useEffect(() => {
        let mounted = true;
        const init = async () => {
            try {
                setLoading(true);
                const bootstrap = await bootstrapDemo({
                    startupSlug: 'startup-a',
                    enterpriseSlug: 'enterprise-b',
                });
                if (!mounted) return;
                setStartup(bootstrap.startup);
                setEnterprise(bootstrap.enterprise);
                setIntegration(bootstrap.integration);
                setKeys(bootstrap.apiKeys || []);
            } catch (err) {
                if (!mounted) return;
                setError(err.message || 'Failed to load API keys.');
            } finally {
                if (mounted) setLoading(false);
            }
        };
        init();
        return () => {
            mounted = false;
        };
    }, []);

    const handleCreateKey = async () => {
        if (!startup?._id || !integration?._id) return;
        setError('');
        try {
            const result = await createApiKey({
                startupId: startup._id,
                enterpriseId: enterprise?._id,
                integrationId: integration._id,
                label: 'Demo Integration Key',
                scopes: ['missions:run', 'integrations:run'],
            });
            setLastCreatedKey(result.apiKey);
            const refreshed = await listApiKeys({ startupId: startup._id });
            setKeys(refreshed.apiKeys || []);
        } catch (err) {
            setError(err.message || 'Failed to create API key.');
        }
    };

    return (
        <div className="flex flex-col gap-10" style={{ maxWidth: '1200px', margin: '0 auto' }}>
            <div className="flex justify-between items-end">
                <div className="flex flex-col gap-1">
                    <h1 className="text-4xl font-black text-white uppercase tracking-tight">Identity & Access</h1>
                    <span className="text-[10px] text-[var(--s-text-muted)] font-black uppercase tracking-widest font-mono">Sovereign Protocol / Security Keys</span>
                </div>
                <button
                    onClick={handleCreateKey}
                    disabled={loading}
                    className="flex items-center gap-2 bg-white text-black px-8 py-3 rounded-full text-[10px] font-black uppercase tracking-widest border border-white disabled:opacity-40"
                >
                    <Plus size={14} /> Provision New Key
                </button>
            </div>

            <div className="bento-grid">

                {/* Protocol Keys List */}
                <div className="bento-card" style={{ gridColumn: 'span 12' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">Active Security Phalanx Keys</span>
                        <Lock size={16} style={{ color: 'var(--s-text-muted)' }} />
                    </div>

                    {error && (
                        <div className="text-[10px] font-black uppercase tracking-widest text-red-400">
                            {error}
                        </div>
                    )}

                    {lastCreatedKey && (
                        <div className="flex items-center justify-between p-6 bg-black/50 rounded-[24px] border border-[var(--s-border)]">
                            <div>
                                <div className="text-[9px] font-black uppercase tracking-widest text-[var(--s-text-muted)]">New API Key</div>
                                <div className="font-mono text-[12px] text-white tracking-widest mt-2">{maskedKey}</div>
                            </div>
                            <button
                                onClick={() => navigator.clipboard.writeText(lastCreatedKey)}
                                className="w-10 h-10 flex items-center justify-center bg-black border border-[var(--s-border)] rounded-full text-[var(--s-text-muted)] hover:text-white hover:border-white transition-all"
                            >
                                <Copy size={16} />
                            </button>
                        </div>
                    )}

                    <div className="space-y-4">
                        {(keys || []).map((key) => (
                            <div key={key._id} className="flex items-center justify-between p-8 bg-[var(--s-bg-pill)] rounded-[24px] border border-[var(--s-border)] hover:border-white/20 transition-all">
                                <div className="flex items-center gap-8">
                                    <div style={{ width: '48px', height: '48px', backgroundColor: 'black', borderRadius: '50%', border: '1px solid var(--s-border)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'white' }}>
                                        <Key size={18} />
                                    </div>
                                    <div>
                                        <div className="flex items-center gap-4 mb-1">
                                            <h4 className="text-sm font-black text-white uppercase tracking-widest">{key.label || 'Integration Key'}</h4>
                                            <span className="px-3 py-1 bg-black rounded-full text-[8px] font-black text-[var(--s-accent-orange)] border border-[var(--s-accent-orange)] uppercase tracking-widest">SECRET</span>
                                        </div>
                                        <div className="font-mono text-[11px] text-[var(--s-text-muted)] tracking-widest">
                                            {`fde_${key.prefix}_••••••••••••`}
                                        </div>
                                    </div>
                                </div>

                                <div className="flex items-center gap-10">
                                    <div className="text-right flex flex-col items-end gap-1">
                                        <span className="text-[8px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Handshake Status</span>
                                        <div className="flex items-center gap-2">
                                            <div style={{ width: '6px', height: '6px', borderRadius: '50%', backgroundColor: key.status === 'active' ? 'white' : 'var(--s-text-muted)' }}></div>
                                            <span className="text-[10px] font-black text-white uppercase tracking-widest">{key.status?.toUpperCase?.() || 'ACTIVE'}</span>
                                        </div>
                                    </div>
                                    <div className="flex gap-2">
                                        <button className="w-10 h-10 flex items-center justify-center bg-black border border-[var(--s-border)] rounded-full text-[var(--s-text-muted)] hover:text-white hover:border-white transition-all">
                                            <Copy size={16} />
                                        </button>
                                        <button className="w-10 h-10 flex items-center justify-center bg-black border border-[var(--s-border)] rounded-full text-[var(--s-text-muted)] hover:text-red-500 hover:border-red-500 transition-all">
                                            <Trash2 size={16} />
                                        </button>
                                    </div>
                                </div>
                            </div>
                        ))}
                        {!loading && keys.length === 0 && (
                            <div className="text-[10px] font-black uppercase tracking-widest text-[var(--s-text-muted)]">
                                No API keys yet. Provision one to begin.
                            </div>
                        )}
                    </div>
                </div>

                {/* Security Guidelines */}
                <div className="bento-card" style={{ gridColumn: 'span 7' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">Security Enforcement</span>
                        <Shield size={16} style={{ color: 'var(--s-accent-orange)' }} />
                    </div>
                    <p className="text-[11px] font-black text-[var(--s-text-secondary)] uppercase tracking-widest leading-loose">
                        Secret keys provide full administrative access to your mission nodes.
                        Keys should never be stored in hardcoded constants.
                        Use encrypted environment clusters for all production deployments.
                    </p>
                </div>

                {/* Infrastructure Info */}
                <div className="bento-card" style={{ gridColumn: 'span 5' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">Backbone Integration</span>
                        <Server size={16} style={{ color: 'var(--s-text-muted)' }} />
                    </div>
                    <div className="flex flex-col gap-4">
                        <div className="flex justify-between items-center bg-black/40 p-4 rounded-full border border-[var(--s-border)]">
                            <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Encryption</span>
                            <span className="text-[10px] font-black text-white uppercase tracking-widest">AES-256-GCM</span>
                        </div>
                        <div className="flex justify-between items-center bg-black/40 p-4 rounded-full border border-[var(--s-border)]">
                            <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Handshake</span>
                            <span className="text-[10px] font-black text-white uppercase tracking-widest">TLS 1.3</span>
                        </div>
                        {startup && enterprise && (
                            <div className="flex justify-between items-center bg-black/40 p-4 rounded-full border border-[var(--s-border)]">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Bridge</span>
                                <span className="text-[10px] font-black text-white uppercase tracking-widest">
                                    {startup?.name} → {enterprise?.name}
                                </span>
                            </div>
                        )}
                    </div>
                </div>

            </div>
        </div>
    );
};

export default ApiKeysPage;
