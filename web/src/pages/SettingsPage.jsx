import React, { useState } from 'react';
import { Save, Bell, Lock, Globe, Shield, Terminal, Zap, MoreHorizontal, ChevronDown } from 'lucide-react';
import '../dashboard.css';

const SettingsPage = () => {
    return (
        <div className="flex flex-col gap-10" style={{ maxWidth: '1200px', margin: '0 auto' }}>
            <div className="flex justify-between items-end">
                <div className="flex flex-col gap-1">
                    <h1 className="text-4xl font-black text-white uppercase tracking-tight">System Configuration</h1>
                    <span className="text-[10px] text-[var(--s-text-muted)] font-black uppercase tracking-widest font-mono">Mission Control / Global Parameters</span>
                </div>
                <button className="flex items-center gap-2 bg-white text-black px-8 py-3 rounded-full text-[10px] font-black uppercase tracking-widest border border-white hover:bg-opacity-90 transition-all">
                    <Save size={14} /> Commit Changes
                </button>
            </div>

            <div className="bento-grid">

                {/* Network & Persistence */}
                <div className="bento-card" style={{ gridColumn: 'span 8' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">Backbone Connectivity</span>
                        <Globe size={16} style={{ color: 'var(--s-text-muted)' }} />
                    </div>

                    <div className="space-y-10">
                        <div>
                            <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>Integration Admin Key</label>
                            <div className="flex gap-4">
                                <input
                                    type="password"
                                    value="fde_admin_************"
                                    readOnly
                                    className="flex-1 bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-full px-8 py-4 text-xs font-mono font-black text-white focus:outline-none"
                                />
                                <button className="px-6 py-4 bg-transparent border border-[var(--s-border)] rounded-full text-[10px] font-black uppercase tracking-widest text-white hover:border-white transition-all">
                                    Reveal
                                </button>
                            </div>
                        </div>

                        <div>
                            <label className="text-[10px] font-black uppercase tracking-widest block mb-4" style={{ color: 'var(--s-text-secondary)' }}>Mission Callback URL</label>
                            <input
                                type="text"
                                placeholder="HTTPS://API.GIMIL.IO/MISSIONS/CALLBACK"
                                className="w-full bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-full px-8 py-4 text-xs font-mono font-black text-white uppercase focus:outline-none focus:border-white"
                            />
                        </div>
                    </div>
                </div>

                {/* Performance Tuning */}
                <div className="bento-card" style={{ gridColumn: 'span 4' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">Neural Tuning</span>
                        <Zap size={16} style={{ color: 'var(--s-accent-orange)' }} />
                    </div>
                    <div className="space-y-8">
                        <div className="flex flex-col gap-4">
                            <div className="flex justify-between items-center">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Inference Priority</span>
                                <span className="text-[10px] font-black text-white">MAX_EFFICIENCY</span>
                            </div>
                            <div className="grid grid-cols-2 gap-2">
                                <button className="py-3 bg-white text-black rounded-full text-[9px] font-black uppercase tracking-widest">Efficiency</button>
                                <button className="py-3 bg-transparent border border-[var(--s-border)] text-[var(--s-text-muted)] rounded-full text-[9px] font-black uppercase tracking-widest hover:border-white hover:text-white">Throughput</button>
                            </div>
                        </div>
                        <div className="flex flex-col gap-4">
                            <div className="flex justify-between items-center">
                                <span className="text-[9px] font-black text-[var(--s-text-muted)] uppercase tracking-widest">Temperature Sharding</span>
                                <span className="text-[10px] font-black text-white">0.72</span>
                            </div>
                            <div className="h-1 bg-[var(--s-bg-pill)] rounded-full relative">
                                <div className="absolute top-1/2 left-[72%] -translate-y-1/2 w-4 h-4 bg-white rounded-full border-4 border-black"></div>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Notifications Phalanx */}
                <div className="bento-card" style={{ gridColumn: 'span 12' }}>
                    <div className="bento-card-header">
                        <span className="bento-title">Event Notification Streams</span>
                        <Bell size={16} style={{ color: 'var(--s-text-muted)' }} />
                    </div>
                    <div className="grid grid-cols-3 gap-6">
                        {[
                            { title: 'PR Ready', desc: 'Notify when a runner opens a pull request', active: true },
                            { title: 'Run Failed', desc: 'Emergency broadcast for mission failure', active: true },
                            { title: 'Policy Violation', desc: 'Alert when a tool call breaks policy', active: false },
                        ].map((item, i) => (
                            <div key={i} className="p-8 bg-[var(--s-bg-pill)] border border-[var(--s-border)] rounded-[24px] flex flex-col gap-4 cursor-pointer hover:border-white/20 transition-all">
                                <div className="flex justify-between items-start">
                                    <h4 className="text-xs font-black text-white uppercase tracking-widest">{item.title}</h4>
                                    <div className={`w-8 h-4 rounded-full p-1 transition-all ${item.active ? 'bg-white' : 'bg-black border border-[var(--s-border)]'}`}>
                                        <div className={`w-2 h-2 rounded-full ${item.active ? 'bg-black' : 'bg-[var(--s-text-muted)]'} ${item.active ? 'translate-x-4' : 'translate-x-0'} transition-all`}></div>
                                    </div>
                                </div>
                                <p className="text-[10px] font-bold text-[var(--s-text-muted)] uppercase tracking-tighter leading-relaxed">
                                    {item.desc}
                                </p>
                            </div>
                        ))}
                    </div>
                </div>

            </div>
        </div>
    );
};

export default SettingsPage;
