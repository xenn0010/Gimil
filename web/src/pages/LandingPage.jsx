import React, { useEffect } from 'react';
import { motion, useAnimation } from 'framer-motion';
import { useInView } from 'react-intersection-observer';
import {
    ArrowRight,
    Bot,
    ChevronRight,
    Binary,
    Activity,
    ShieldCheck,
    Globe,
    Cpu,
    Zap,
    Share2,
    Terminal
} from 'lucide-react';
import '../App.css';
import TerminalDemo from '../components/TerminalDemo';

const FadeInWhenVisible = ({ children, delay = 0 }) => {
    const controls = useAnimation();
    const [ref, inView] = useInView({
        triggerOnce: true,
        threshold: 0.1,
    });

    useEffect(() => {
        if (inView) {
            controls.start('visible');
        }
    }, [controls, inView]);

    return (
        <motion.div
            ref={ref}
            animate={controls}
            initial="hidden"
            transition={{ duration: 0.8, delay, ease: [0.16, 1, 0.3, 1] }}
            variants={{
                visible: { opacity: 1, y: 0 },
                hidden: { opacity: 0, y: 40 }
            }}
            style={{ width: '100%', display: 'flex', justifyContent: 'center' }}
        >
            {children}
        </motion.div>
    );
};

const LandingPage = () => {
    return (
        <div className="app-container">
            {/* Header Navigation */}
            <nav className="navbar">
                <div className="nav-logo">GIMIL</div>
                <div className="nav-links">
                    <a href="#product">Bridge Engine</a>
                    <a href="#demo">Live Phalanx</a>
                    <a href="#vision">The Phalanx Protocol</a>
                </div>
                <button onClick={() => window.location.href = '/dashboard'} className="nav-cta">
                    Deploy FDE Shard
                </button>
            </nav>

            {/* Hero Section */}
            <section className="hero-section">
                <div className="hero-image-wrapper">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1] }}
                    >
                        <h1 className="hero-title newsreader-italic">Gimil</h1>
                        <p className="hero-subtitle">
                            THE FIRST AUTONOMOUS BRIDGE BETWEEN STARTUP IP & ENTERPRISE INFRA
                        </p>
                    </motion.div>

                    <motion.div
                        className="hero-actions"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.8, duration: 1 }}
                    >
                        <button className="cta-button" onClick={() => window.location.href = '/dashboard'}>
                            INITIALIZE PROTOCOL <ArrowRight size={18} />
                        </button>
                    </motion.div>

                    <FadeInWhenVisible delay={0.4}>
                        <div className="hero-office-container">
                            <img src="/sandbox.png" alt="Agent Office" className="hero-office-img" />
                        </div>
                    </FadeInWhenVisible>
                </div>
            </section>

            {/* Strategy / Stats Section */}
            <section id="product" className="scroll-section">
                <div className="max-w-[1300px] mx-auto w-full">
                    <FadeInWhenVisible>
                        <div className="center-text">
                            <h2 className="newsreader-italic" style={{ fontSize: '6rem', color: '#fff', lineHeight: '0.9' }}>The Forward Deployed Phalanx.</h2>
                            <p className="large-text">
                                SCALE YOUR ENGINEERING PRESENCE INTO ENTERPRISE CLUSTERS INSTANTLY.
                            </p>
                        </div>
                    </FadeInWhenVisible>

                    <div className="features-grid">
                        {[
                            { icon: <Bot size={24} />, title: "Autonomous Integration", desc: "Our agents embed into client k8s clusters, remediating legacy bottlenecks without human intervention." },
                            { icon: <Binary size={24} />, title: "MI300X Backbone", desc: "Powered by a distributed cluster of AMD MI300X accelerators for low-latency neural reasoning." },
                            { icon: <ShieldCheck size={24} />, title: "PHALANX Security", desc: "Enterprise-grade isolation. Your startup IP remains sovereign; client infra remains compliant." }
                        ].map((f, i) => (
                            <FadeInWhenVisible key={i} delay={i * 0.1}>
                                <div className="feature-card">
                                    <div className="feature-icon">{f.icon}</div>
                                    <h3>{f.title}</h3>
                                    <p>{f.desc}</p>
                                </div>
                            </FadeInWhenVisible>
                        ))}
                    </div>
                </div>
            </section>

            {/* Live Demo Section */}
            <section id="demo" className="demo-section">
                <div className="demo-container">
                    <FadeInWhenVisible>
                        <div className="demo-text">
                            <h2 className="newsreader-italic">Mission Sync.</h2>
                            <p>
                                Watch as Gimil AG-09 identifies a production failure in the bridge target and generates an autonomous hot-fix.
                            </p>
                            <div className="flex gap-12 mt-12">
                                <div>
                                    <div className="text-3xl font-black text-white">12MS</div>
                                    <div className="text-[9px] font-black text-[#444] uppercase tracking-widest mt-2">Backbone Latency</div>
                                </div>
                                <div>
                                    <div className="text-3xl font-black text-white">100%</div>
                                    <div className="text-[9px] font-black text-[#444] uppercase tracking-widest mt-2">Trust Compliance</div>
                                </div>
                            </div>
                        </div>
                    </FadeInWhenVisible>
                    <FadeInWhenVisible delay={0.2}>
                        <div className="demo-visual">
                            <TerminalDemo />
                        </div>
                    </FadeInWhenVisible>
                </div>
            </section>

            {/* Vision Section */}
            <section id="vision" className="scroll-section" style={{ borderTop: '1px solid rgba(255,255,255,0.05)' }}>
                <div className="max-w-[900px] mx-auto text-center">
                    <FadeInWhenVisible>
                        <h2 className="newsreader-italic" style={{ fontSize: '6rem', color: '#fff' }}>Phalanx Protocol</h2>
                        <p className="large-text" style={{ opacity: 0.5, marginBottom: '4rem' }}>
                            Gimil is the evolution of the FDE model—shattering the boundary between startup speed and enterprise stability.
                        </p>
                        <button className="cta-button" style={{ margin: '0 auto' }} onClick={() => window.location.href = '/dashboard'}>
                            JOIN THE PHALANX <ChevronRight size={18} />
                        </button>
                    </FadeInWhenVisible>
                </div>
            </section>

            {/* Footer */}
            <footer className="footer">
                <div className="footer-content">
                    <div className="footer-logo">GIMIL</div>
                    <div className="footer-links">
                        <a href="#product">Bridge Engine</a>
                        <a href="#demo">Documentation</a>
                        <a href="#vision">The Phalanx Protocol</a>
                        <a href="/privacy">Privacy</a>
                        <a href="/terms">Terms</a>
                    </div>
                </div>
                <div className="footer-bottom" style={{ textAlign: 'center', marginTop: '4rem', opacity: 0.1, fontSize: '8px', textTransform: 'uppercase', letterSpacing: '4px' }}>
                    © 2026 Gimil Systems Inc. Powered by AMD MI300X Cluster.
                </div>
            </footer>
        </div>
    );
};

export default LandingPage;
