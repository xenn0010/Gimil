import React from 'react';
import '../App.css';

const LandingPage = () => {
    return (
        <div className="app-container">
            <nav className="navbar">
                <div className="nav-logo">Gimil</div>
                <div className="nav-links">
                    <a href="#product">Product</a>
                    <a href="#solution">Solution</a>
                    <a href="#company">Company</a>
                </div>
                <a href="/dashboard" className="nav-cta">Get Started</a>
            </nav>

            <section className="hero-section">
                <div className="hero-image-wrapper">
                    <h1 className="hero-title newsreader-italic">Gimil</h1>
                    <p className="hero-subtitle">
                        Your engineering army. Deployed in seconds.
                    </p>
                    <img src="/sandbox.png" alt="Agent Office" className="hero-office-img" />
                </div>
            </section>
            <section className="scroll-section">
                <div className="info-block">
                    <h2>Scalable Agency.</h2>
                    <p>
                        Gimil isn't just a tool; it's a workforce. Deploy a phalanx of
                        engineers to handle your most complex tasks with precision and
                        speed.
                    </p>
                </div>

                <div className="info-block">
                    <p>
                        Seamlessly integrating into your existing infrastructure, Gimil agents handle the difficult solutions so you don't have to.
                        From forward deployment to end-user support, the boundary between service provider and customer is dissolved.
                    </p>
                </div>
            </section>
        </div>
    );
};

export default LandingPage;
