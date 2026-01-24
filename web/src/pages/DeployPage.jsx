import React, { useState } from 'react';
import { Rocket, Zap, ShieldCheck } from 'lucide-react';
import '../dashboard.css';

const DeployPage = () => {
    const [deployState, setDeployState] = useState('idle'); // idle, deploying, success

    const handleDeploy = (e) => {
        e.preventDefault();
        setDeployState('deploying');

        // Simulate deployment process
        setTimeout(() => {
            setDeployState('success');
        }, 2000);
    };

    if (deployState === 'success') {
        return (
            <div className="deploy-container">
                <div className="deploy-card text-center py-16">
                    <div className="w-20 h-20 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-6">
                        <ShieldCheck size={40} className="text-green-500" />
                    </div>
                    <h2 className="text-2xl font-bold text-white mb-2">Deployment Successful</h2>
                    <p className="text-gray-400 mb-8 max-w-md mx-auto">
                        Your new engineering agent "AG-05" has been provisioned and is currently onboarding to the repository.
                    </p>
                    <div className="flex gap-4 justify-center">
                        <button
                            onClick={() => setDeployState('idle')}
                            className="px-6 py-3 bg-white text-black rounded-lg font-medium hover:opacity-90 transition-opacity"
                        >
                            Deploy Another
                        </button>
                        <button className="px-6 py-3 border border-gray-700 text-white rounded-lg font-medium hover:border-gray-500 transition-colors">
                            View Agent Logs
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="deploy-container">
            <h2 className="section-title text-center mb-8">Deploy New Engineer</h2>
            <div style={{ maxWidth: '800px', margin: '0 auto' }}>
                <div className="page-title-row">
                    <h1 className="page-title">Deploy New Unit</h1>
                    <p className="page-subtitle">Configure the parameters for a new autonomous agent instance. Provisioning takes approximately 30 seconds.</p>
                </div>

                <div className="claude-card">
                    <div className="grid gap-6">
                        <div>
                            <label className="block text-sm font-medium text-[#9e9a95] mb-2 uppercase tracking-wide">Unit Identifier</label>
                            <input
                                type="text"
                                className="claude-input"
                                placeholder="e.g. AG-OPS-04"
                                value={config.name}
                                onChange={(e) => setConfig({ ...config, name: e.target.value })}
                            />
                            <p className="text-xs text-[#75716c] mt-2">Must be unique within your organization scope.</p>
                        </div>

                        <div className="grid grid-cols-2 gap-6">
                            <div>
                                <label className="block text-sm font-medium text-[#9e9a95] mb-2 uppercase tracking-wide">Role Archetype</label>
                                <select
                                    className="claude-select"
                                    value={config.role}
                                    onChange={(e) => setConfig({ ...config, role: e.target.value })}
                                >
                                    <option value="general">General Assistant</option>
                                    <option value="dev">Software Engineer</option>
                                    <option value="sec">Security Analyst</option>
                                    <option value="data">Data Scientist</option>
                                </select>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-[#9e9a95] mb-2 uppercase tracking-wide">Base Model</label>
                                <select
                                    className="claude-select"
                                    value={config.model}
                                    onChange={(e) => setConfig({ ...config, model: e.target.value })}
                                >
                                    <option value="gpt-4-turbo">Claude 3.5 Sonnet</option>
                                    <option value="gpt-4">Claude 3 Opus</option>
                                    <option value="gpt-3.5">Claude 3 Haiku</option>
                                </select>
                            </div>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-[#9e9a95] mb-2 uppercase tracking-wide">Memory Allocation</label>
                            <div className="flex gap-3">
                                {['8GB', '16GB', '32GB', '64GB'].map((mem) => (
                                    <button
                                        key={mem}
                                        className={`claude-btn ${config.memory === mem ? 'claude-btn-primary' : ''}`}
                                        onClick={() => setConfig({ ...config, memory: mem })}
                                        style={{ flex: 1 }}
                                    >
                                        {mem}
                                    </button>
                                ))}
                            </div>
                        </div>

                        <div className="pt-4 border-t border-[#383532] flex justify-end gap-3">
                            <button className="claude-btn">Cancel</button>
                            <button
                                onClick={handleDeploy}
                                className="claude-btn claude-btn-primary"
                                disabled={deployState === 'deploying'}
                            >
                                {deployState === 'deploying' ? (
                                    <>
                                        <Zap size={16} className="animate-pulse mr-2" /> Provisioning...
                                    </>
                                ) : (
                                    <>Provision Agent →</>
                                )}
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default DeployPage;
