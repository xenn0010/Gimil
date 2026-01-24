import React from 'react';
import { Activity, CheckCircle, Clock, Server, Play, Hexagon } from 'lucide-react';
import '../dashboard.css';

const DashboardHome = () => {
    return (
        <div>
            <div className="page-title-row">
                <h1 className="page-title">Welcome back, Agent</h1>
                <p className="page-subtitle">
                    Your engineering phalanx is active and operational. Unit efficiency has increased by 12% over the last 24 hours.
                </p>
            </div>

            <div className="claude-grid">
                {/* Metric Card 1 */}
                <div className="claude-card">
                    <div className="card-header-row">
                        <span className="card-label">Active Units</span>
                        <div className="status-badge active">Operational</div>
                    </div>
                    <div className="card-value">14</div>
                    <div className="card-subtext">2 units currently compiling</div>
                </div>

                {/* Metric Card 2 */}
                <div className="claude-card">
                    <div className="card-header-row">
                        <span className="card-label">Tasks Completed</span>
                        <span style={{ color: '#86efac', fontSize: '0.8rem' }}>+4.2%</span>
                    </div>
                    <div className="card-value">1,284</div>
                    <div className="card-subtext">Since last deployment cycle</div>
                </div>

                {/* Metric Card 3 */}
                <div className="claude-card">
                    <div className="card-header-row">
                        <span className="card-label">Credits Remaining</span>
                    </div>
                    <div className="card-value">$420.50</div>
                    <div className="card-subtext">Estimated 14 days remaining</div>
                    <a href="#" className="card-link">Manage billing →</a>
                </div>

                {/* Recent Activity Table (Spans 2 cols on wide screens if needed, but for now 3 cols uniform is cleaner) */}
                <div className="claude-card col-span-3">
                    <div className="card-header-row" style={{ marginBottom: '1.5rem' }}>
                        <span className="card-label">Recent Agent Activity</span>
                        <a href="#" className="card-link" style={{ margin: 0, padding: 0 }}>View all logs</a>
                    </div>

                    <table className="activity-table">
                        <thead>
                            <tr>
                                <th>Agent ID</th>
                                <th>Action</th>
                                <th>Duration</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td className="font-mono">AG-07</td>
                                <td>Deployed microservice architecture</td>
                                <td>2m 45s</td>
                                <td><span className="status-badge active">Success</span></td>
                            </tr>
                            <tr>
                                <td className="font-mono">AG-14</td>
                                <td>Database optimization</td>
                                <td>12m 10s</td>
                                <td><span className="status-badge active">Success</span></td>
                            </tr>
                            <tr>
                                <td className="font-mono">AG-09</td>
                                <td>Integration test suite</td>
                                <td>4m 02s</td>
                                <td><span style={{ color: '#fcd34d' }}>Running</span></td>
                            </tr>
                            <tr>
                                <td className="font-mono">AG-01</td>
                                <td>Frontend dependency audit</td>
                                <td>1m 20s</td>
                                <td><span className="status-badge active">Success</span></td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
};

export default DashboardHome;
