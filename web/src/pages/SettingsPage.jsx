import React, { useState } from 'react';
import { Save, Bell, Lock, Globe } from 'lucide-react';
import '../dashboard.css';

const SettingsPage = () => {
    const [apiKey, setApiKey] = useState('sk_live_51M...');

    return (
        <div className="max-w-4xl mx-auto">
            <h2 className="section-title">Settings</h2>

            <div className="grid gap-6">
                {/* API Configuration */}
                <div className="deploy-card">
                    <div className="flex items-center gap-3 mb-6">
                        <Globe className="text-blue-500" size={24} />
                        <h3 className="text-lg font-semibold text-white">API Configuration</h3>
                    </div>

                    <div className="form-group">
                        <label className="form-label">API Key</label>
                        <div className="flex gap-3">
                            <input
                                type="text"
                                value={apiKey}
                                onChange={(e) => setApiKey(e.target.value)}
                                className="form-input font-mono"
                            />
                            <button className="px-4 py-2 bg-[#222] text-white rounded-lg border border-[#333] hover:bg-[#333]">
                                Regenerate
                            </button>
                        </div>
                    </div>

                    <div className="form-group">
                        <label className="form-label">Webhook URL</label>
                        <input
                            type="text"
                            placeholder="https://api.yourcompany.com/webhooks/gimil"
                            className="form-input font-mono"
                        />
                    </div>
                </div>

                {/* Notifications */}
                <div className="deploy-card">
                    <div className="flex items-center gap-3 mb-6">
                        <Bell className="text-yellow-500" size={24} />
                        <h3 className="text-lg font-semibold text-white">Notifications</h3>
                    </div>

                    <div className="space-y-4">
                        <label className="flex items-center justify-between p-3 rounded-lg hover:bg-[#1a1a1a] cursor-pointer">
                            <div>
                                <div className="text-white font-medium">Deployment Alerts</div>
                                <div className="text-sm text-gray-500">Notify when an agent successfully deploys</div>
                            </div>
                            <input type="checkbox" defaultChecked className="w-5 h-5 accent-blue-500" />
                        </label>

                        <label className="flex items-center justify-between p-3 rounded-lg hover:bg-[#1a1a1a] cursor-pointer">
                            <div>
                                <div className="text-white font-medium">Critical Errors</div>
                                <div className="text-sm text-gray-500">Immediate alerts for agent failures</div>
                            </div>
                            <input type="checkbox" defaultChecked className="w-5 h-5 accent-blue-500" />
                        </label>

                        <label className="flex items-center justify-between p-3 rounded-lg hover:bg-[#1a1a1a] cursor-pointer">
                            <div>
                                <div className="text-white font-medium">Daily Reports</div>
                                <div className="text-sm text-gray-500">Summary of agent activity and costs</div>
                            </div>
                            <input type="checkbox" className="w-5 h-5 accent-blue-500" />
                        </label>
                    </div>
                </div>

                {/* Security */}
                <div className="deploy-card">
                    <div className="flex items-center gap-3 mb-6">
                        <Lock className="text-green-500" size={24} />
                        <h3 className="text-lg font-semibold text-white">Security</h3>
                    </div>

                    <div className="flex items-center justify-between p-4 bg-[#1a1a1a] rounded-lg border border-[#333]">
                        <div>
                            <div className="text-white font-medium">Two-Factor Authentication</div>
                            <div className="text-sm text-green-500 flex items-center gap-2">
                                <span className="w-2 h-2 rounded-full bg-green-500"></span>
                                Enabled
                            </div>
                        </div>
                        <button className="px-4 py-2 text-sm text-gray-400 hover:text-white">Configure</button>
                    </div>
                </div>

                <div className="flex justify-end pt-4">
                    <button className="deploy-btn bg-blue-600 hover:bg-blue-700 text-white w-auto px-8">
                        <Save size={18} />
                        Save Changes
                    </button>
                </div>
            </div>
        </div>
    );
};

export default SettingsPage;
