import React, { useState } from 'react';
import '../claude.css';
import { Copy, Eye, EyeOff, Plus, Trash2 } from 'lucide-react';

const ApiKeysPage = () => {
    const [keys, setKeys] = useState([
        { id: 'pk_live_...', name: 'Production Key', created: 'Oct 24, 2024', lastUsed: 'Just now' },
        { id: 'sk_test_...', name: 'Test Environment', created: 'Nov 02, 2024', lastUsed: '2 hours ago' }
    ]);

    return (
        <div style={{ maxWidth: '800px', margin: '0 auto' }}>
            <div className="page-title-row">
                <h1 className="page-title">API Keys</h1>
                <p className="page-subtitle">Manage secret keys for accessing the Gimil Agent API. Treat these keys like passwords.</p>
            </div>

            <div className="flex justify-end mb-6">
                <button className="claude-btn claude-btn-primary flex items-center gap-2">
                    <Plus size={16} /> Create Secret Key
                </button>
            </div>

            <div className="grid gap-4">
                {keys.map((key, index) => (
                    <div key={index} className="claude-card" style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '1.25rem' }}>
                        <div>
                            <div className="flex items-center gap-3 mb-1">
                                <span className="font-medium text-[#f2f0ed]">{key.name}</span>
                                <span className="text-xs bg-[#2d2b28] text-[#9e9a95] px-2 py-0.5 rounded border border-[#383532]">
                                    {key.id.startsWith('pk') ? 'Public' : 'Secret'}
                                </span>
                            </div>
                            <div className="font-mono text-sm text-[#9e9a95]">{key.id}•••••••••••••</div>
                        </div>

                        <div className="flex items-center gap-6">
                            <div className="text-right hidden sm:block">
                                <div className="text-xs text-[#75716c] uppercase tracking-wide">Last Used</div>
                                <div className="text-sm text-[#9e9a95]">{key.lastUsed}</div>
                            </div>
                            <div className="flex gap-2">
                                <button className="claude-btn p-2" title="Copy Key">
                                    <Copy size={16} />
                                </button>
                                <button className="claude-btn p-2 text-red-400 hover:text-red-300 hover:border-red-900" title="Revoke Key">
                                    <Trash2 size={16} />
                                </button>
                            </div>
                        </div>
                    </div>
                ))}
            </div>

            <div className="mt-8 p-4 bg-[#22201d] border border-[#383532] rounded-lg">
                <h3 className="text-[#f2f0ed] font-serif text-lg mb-2">Security Notice</h3>
                <p className="text-sm text-[#9e9a95] leading-relaxed">
                    Do not share your API keys with others or expose them in client-side code (browsers, apps).
                    Production keys should only be stored associated with your backend environment variables.
                </p>
            </div>
        </div>
    );
};

export default ApiKeysPage;
