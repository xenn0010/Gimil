import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    ArrowLeft,
    ArrowRight,
    Shield,
    Zap,
    Cpu,
    Globe,
    Lock,
    Database,
    Server,
    Activity,
    Workflow,
    Layers,
    Binary,
    Code,
    Share2,
    CheckCircle2,
    AlertCircle,
    Terminal
} from 'lucide-react';
import '../claude.css';

const ExperienceDemo = () => {
    const [view, setView] = useState('startup'); // 'startup' or 'enterprise'
    const [syncLevel, setSyncLevel] = useState(0);
    const [isBridging, setIsBridging] = useState(false);

    useEffect(() => {
        const interval = setInterval(() => {
            setSyncLevel(prev => (prev < 100 ? prev + 1 : 100));
        }, 3000);
        return () => clearInterval(interval);
    }, []);

    const toggleView = () => {
        setIsBridging(true);
        setTimeout(() => {
            setView(prev => prev === 'startup' ? 'enterprise' : 'startup');
            setIsBridging(false);
        }, 800);
    };

    return (
        <div className="fixed inset-0 bg-black text-white font-sans overflow-hidden">
            {/* Top Navigation / Status */}
            <header className="absolute top-0 left-0 right-0 h-20 border-b border-white/5 backdrop-blur-md flex items-center justify-between px-10 z-50">
                <div className="flex items-center gap-6">
                    <button
                        onClick={() => window.location.href = '/'}
                        className="p-2 hover:bg-white/10 rounded-full transition-colors"
                    >
                        <ArrowLeft size={20} />
                    </button>
                    <div className="h-6 w-[1px] bg-white/10" />
                    <div className="flex flex-col">
                        <span className="text-[10px] uppercase font-black tracking-widest text-white/40">Bridge Experience</span>
                        <span className="text-xs font-black uppercase">GIMIL V1.4 // ACTIVE_PHALANX</span>
                    </div>
                </div>

                <div className="flex items-center gap-8">
                    <div className="flex items-center gap-3">
                        <div className="flex flex-col items-end">
                            <span className="text-[9px] uppercase font-black text-white/40 tracking-widest">Neural Sync</span>
                            <span className="text-xs font-mono font-bold">{syncLevel}%</span>
                        </div>
                        <div className="w-20 h-1 bg-white/10 rounded-full overflow-hidden">
                            <motion.div
                                className="h-full bg-white"
                                initial={{ width: 0 }}
                                animate={{ width: `${syncLevel}%` }}
                            />
                        </div>
                    </div>
                    <button
                        onClick={() => window.location.href = '/dashboard'}
                        className="bg-white text-black px-6 py-2 rounded-full text-[10px] font-black uppercase tracking-widest hover:scale-105 transition-all"
                    >
                        Enter Nexus →
                    </button>
                </div>
            </header>

            {/* Main Interactive Stage */}
            <main className="relative w-full h-full pt-20">
                <AnimatePresence mode="wait">
                    {view === 'startup' ? (
                        <motion.div
                            key="startup"
                            initial={{ opacity: 0, x: -50 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: 50 }}
                            transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                            className="w-full h-full flex"
                        >
                            {/* Startup Context (Origin) */}
                            <div className="w-1/2 h-full border-r border-white/5 p-12 flex flex-col justify-center">
                                <div className="max-w-[500px]">
                                    <div className="inline-flex items-center gap-3 px-4 py-1.5 bg-blue-500/10 border border-blue-500/20 rounded-full mb-8">
                                        <Zap size={14} className="text-blue-400" />
                                        <span className="text-[10px] font-black uppercase text-blue-400 tracking-widest">Origin: Startup Environment</span>
                                    </div>
                                    <h1 className="text-7xl font-black uppercase tracking-tighter leading-none mb-6">High Velocity <br /><span className="text-white/40">Neural Flow.</span></h1>
                                    <p className="text-sm font-medium text-white/60 leading-relaxed mb-10 max-w-[400px]">
                                        Startups move at the speed of thought. Gimil captures your proprietary neural IP and maintains high-velocity deployment cycles without infrastructure friction.
                                    </p>
                                    <div className="flex gap-4">
                                        <div className="p-6 bg-white/5 border border-white/10 rounded-[24px] flex-1">
                                            <Code size={20} className="mb-4 text-white/40" />
                                            <span className="block text-[10px] font-black uppercase tracking-widest mb-1">IP Integrity</span>
                                            <span className="block text-xl font-bold">Encrypted</span>
                                        </div>
                                        <div className="p-6 bg-white/5 border border-white/10 rounded-[24px] flex-1">
                                            <Workflow size={20} className="mb-4 text-white/40" />
                                            <span className="block text-[10px] font-black uppercase tracking-widest mb-1">CI/CD Speed</span>
                                            <span className="block text-xl font-bold">Instant</span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Bridge Visual Container */}
                            <div className="w-1/2 h-full relative overflow-hidden flex items-center justify-center">
                                <div className="absolute inset-0 bg-gradient-to-r from-transparent to-blue-500/5" />
                                <div className="relative z-10 text-center">
                                    <div className="mb-12 flex justify-center">
                                        <div className="w-64 h-64 rounded-full border border-white/5 flex items-center justify-center relative">
                                            <motion.div
                                                animate={{ rotate: 360 }}
                                                transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
                                                className="absolute inset-0 rounded-full border-t border-blue-400/40"
                                            />
                                            <Cpu size={80} className="text-white opacity-20" />
                                            <motion.div
                                                animate={{ scale: [1, 1.1, 1] }}
                                                transition={{ duration: 4, repeat: Infinity }}
                                                className="absolute inset-0 bg-blue-500/10 blur-3xl rounded-full"
                                            />
                                        </div>
                                    </div>
                                    <button
                                        onClick={toggleView}
                                        className="group relative px-10 py-5 bg-white text-black rounded-full text-xs font-black uppercase tracking-[0.3em] overflow-hidden transition-all hover:scale-105"
                                    >
                                        <span className="relative z-10 flex items-center gap-3">
                                            Initiate Bridge <ArrowRight size={16} />
                                        </span>
                                        <motion.div
                                            className="absolute inset-0 bg-blue-400"
                                            initial={{ x: '-100%' }}
                                            whileHover={{ x: 0 }}
                                            transition={{ duration: 0.4 }}
                                        />
                                    </button>
                                </div>
                            </div>
                        </motion.div>
                    ) : (
                        <motion.div
                            key="enterprise"
                            initial={{ opacity: 0, x: 50 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: -50 }}
                            transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                            className="w-full h-full flex flex-row-reverse"
                        >
                            {/* Enterprise Context (Destination) */}
                            <div className="w-1/2 h-full border-l border-white/5 p-12 flex flex-col justify-center bg-[#050505]">
                                <div className="max-w-[500px] ml-auto">
                                    <div className="inline-flex items-center gap-3 px-4 py-1.5 bg-orange-500/10 border border-orange-500/20 rounded-full mb-8">
                                        <Shield size={14} className="text-orange-400" />
                                        <span className="text-[10px] font-black uppercase text-orange-400 tracking-widest">Destination: Enterprise Cluster</span>
                                    </div>
                                    <h1 className="text-7xl font-black uppercase tracking-tighter leading-none mb-6">Bulletproof <br /><span className="text-white/40">Phalanx Controls.</span></h1>
                                    <p className="text-sm font-medium text-white/60 leading-relaxed mb-10 max-w-[400px]">
                                        Enterprises require strict compliance and zero-trust orchestration. Gimil provides the sovereign backbone for scaling into highly regulated environments.
                                    </p>
                                    <div className="flex gap-4">
                                        <div className="p-6 bg-white/5 border border-white/10 rounded-[24px] flex-1">
                                            <Lock size={20} className="mb-4 text-white/40" />
                                            <span className="block text-[10px] font-black uppercase tracking-widest mb-1">Compliance</span>
                                            <span className="block text-xl font-bold">Verified</span>
                                        </div>
                                        <div className="p-6 bg-white/5 border border-white/10 rounded-[24px] flex-1">
                                            <Server size={20} className="mb-4 text-white/40" />
                                            <span className="block text-[10px] font-black uppercase tracking-widest mb-1">Infrastructure</span>
                                            <span className="block text-xl font-bold">Sovereign</span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Bridge Visual Container */}
                            <div className="w-1/2 h-full relative overflow-hidden flex items-center justify-center">
                                <div className="absolute inset-0 bg-gradient-to-l from-transparent to-orange-500/5" />
                                <div className="relative z-10 text-center">
                                    <div className="mb-12 flex justify-center">
                                        <div className="w-64 h-64 rounded-full border border-white/5 flex items-center justify-center relative">
                                            <motion.div
                                                animate={{ rotate: -360 }}
                                                transition={{ duration: 15, repeat: Infinity, ease: "linear" }}
                                                className="absolute inset-3 rounded-full border-t border-orange-400/40"
                                            />
                                            <Layers size={80} className="text-white opacity-20" />
                                            <motion.div
                                                animate={{ scale: [1, 1.2, 1] }}
                                                transition={{ duration: 3, repeat: Infinity }}
                                                className="absolute inset-0 bg-orange-500/10 blur-3xl rounded-full"
                                            />
                                        </div>
                                    </div>
                                    <button
                                        onClick={toggleView}
                                        className="group relative px-10 py-5 bg-white text-black rounded-full text-xs font-black uppercase tracking-[0.3em] overflow-hidden transition-all hover:scale-105"
                                    >
                                        <span className="relative z-10 flex items-center gap-3">
                                            Return to Origin <ArrowLeft size={16} />
                                        </span>
                                        <motion.div
                                            className="absolute inset-0 bg-orange-400"
                                            initial={{ x: '100%' }}
                                            whileHover={{ x: 0 }}
                                            transition={{ duration: 0.4 }}
                                        />
                                    </button>
                                </div>
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* The Handshake Overlay */}
                <AnimatePresence>
                    {isBridging && (
                        <motion.div
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                            className="absolute inset-0 bg-black z-[100] flex flex-col items-center justify-center"
                        >
                            <motion.div
                                initial={{ scale: 0.8 }}
                                animate={{ scale: 1 }}
                                className="flex flex-col items-center"
                            >
                                <div className="flex gap-4 items-center mb-8">
                                    <motion.div
                                        animate={{ x: [0, 20, 0] }}
                                        className="w-12 h-12 bg-blue-500 rounded-lg"
                                    />
                                    <div className="w-16 h-[1px] bg-white/20 relative">
                                        <motion.div
                                            animate={{ x: [-20, 80] }}
                                            transition={{ duration: 0.8, repeat: Infinity }}
                                            className="absolute top-0 w-2 h-full bg-white shadow-[0_0_10px_white]"
                                        />
                                    </div>
                                    <motion.div
                                        animate={{ x: [0, -20, 0] }}
                                        className="w-12 h-12 bg-orange-500 rounded-lg"
                                    />
                                </div>
                                <span className="text-[10px] font-black uppercase tracking-[1em] text-white/50 animate-pulse">
                                    Synchronizing Phalanx Backbone
                                </span>
                            </motion.div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </main>

            {/* Bottom Telemetry Bar */}
            <footer className="absolute bottom-0 left-0 right-0 h-16 border-t border-white/5 flex items-center px-10">
                <div className="flex gap-10 items-center">
                    <div className="flex items-center gap-2">
                        <div className="w-1.5 h-1.5 bg-green-500 rounded-full animate-pulse" />
                        <span className="text-[9px] font-black uppercase tracking-widest text-white/40">Secure Bridge: Established</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <Activity size={12} className="text-white/40" />
                        <span className="text-[9px] font-black uppercase tracking-widest text-white/40">Throughput: 1.4 GB/S</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <Globe size={12} className="text-white/40" />
                        <span className="text-[9px] font-black uppercase tracking-widest text-white/40">Regions: GLOBAL_CLUSTER</span>
                    </div>
                </div>
                <div className="ml-auto flex items-center gap-6">
                    <span className="text-[9px] font-mono text-white/20">NODE_ID: 0x9f22...e8cc</span>
                    <div className="flex gap-1">
                        {[1, 2, 3, 4, 5].map(i => (
                            <div key={i} className="w-1 h-3 bg-white/10 rounded-full" />
                        ))}
                    </div>
                </div>
            </footer>
        </div>
    );
};

export default ExperienceDemo;
