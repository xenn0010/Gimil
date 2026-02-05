import { useState, useCallback } from 'react';
import { useCronValidation } from '../lib/schedule-hooks';
import './ScheduleModal.css';

/**
 * Modal for scheduling a workflow with cron configuration.
 * 
 * @param {Object} props
 * @param {boolean} props.isOpen
 * @param {Function} props.onClose
 * @param {Function} props.onSchedule - Called with schedule config
 * @param {Object} props.workflow - The workflow being scheduled
 */
export default function ScheduleModal({ isOpen, onClose, onSchedule, workflow }) {
    const [cronExpression, setCronExpression] = useState('0 9 * * *');
    const [timezone, setTimezone] = useState('UTC');
    const [notifyOnComplete, setNotifyOnComplete] = useState(true);
    const [notifyChannels, setNotifyChannels] = useState(['email']);
    const [isSubmitting, setIsSubmitting] = useState(false);

    // Real-time cron validation
    const { valid, nextRuns, humanReadable, loading: validating } = useCronValidation(cronExpression);

    const handleSubmit = useCallback(async (e) => {
        e.preventDefault();

        if (!valid) return;

        setIsSubmitting(true);
        try {
            await onSchedule({
                workflow_id: workflow.id,
                workflow_name: workflow.name,
                cron_expression: cronExpression,
                timezone,
                notify_on_complete: notifyOnComplete,
                notify_channels: notifyChannels,
            });
            onClose();
        } catch (err) {
            console.error('Failed to create schedule:', err);
        } finally {
            setIsSubmitting(false);
        }
    }, [cronExpression, timezone, notifyOnComplete, notifyChannels, workflow, onSchedule, onClose, valid]);

    const toggleChannel = (channel) => {
        setNotifyChannels(prev =>
            prev.includes(channel)
                ? prev.filter(c => c !== channel)
                : [...prev, channel]
        );
    };

    // Quick presets
    const presets = [
        { label: 'Every hour', cron: '0 * * * *' },
        { label: 'Daily at 9am', cron: '0 9 * * *' },
        { label: 'Weekdays at 9am', cron: '0 9 * * 1-5' },
        { label: 'Weekly (Sunday)', cron: '0 0 * * 0' },
        { label: 'Monthly (1st)', cron: '0 0 1 * *' },
    ];

    if (!isOpen) return null;

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content schedule-modal" onClick={e => e.stopPropagation()}>
                <div className="modal-header">
                    <h2>Schedule Workflow</h2>
                    <button className="close-btn" onClick={onClose}>×</button>
                </div>

                <div className="modal-body">
                    <div className="workflow-info">
                        <span className="workflow-name">{workflow?.name || 'Workflow'}</span>
                    </div>

                    <form onSubmit={handleSubmit}>
                        {/* Cron Expression */}
                        <div className="form-group">
                            <label htmlFor="cron">Schedule (Cron Expression)</label>
                            <input
                                id="cron"
                                type="text"
                                value={cronExpression}
                                onChange={(e) => setCronExpression(e.target.value)}
                                placeholder="0 9 * * *"
                                className={valid === false ? 'invalid' : valid === true ? 'valid' : ''}
                            />

                            {/* Validation feedback */}
                            <div className="cron-feedback">
                                {validating && <span className="validating">Validating...</span>}
                                {!validating && valid === true && (
                                    <span className="valid-text">✓ {humanReadable}</span>
                                )}
                                {!validating && valid === false && (
                                    <span className="invalid-text">✗ Invalid cron expression</span>
                                )}
                            </div>

                            {/* Next runs preview */}
                            {valid && nextRuns.length > 0 && (
                                <div className="next-runs">
                                    <span className="next-runs-label">Next runs:</span>
                                    <ul>
                                        {nextRuns.slice(0, 3).map((run, i) => (
                                            <li key={i}>{new Date(run).toLocaleString()}</li>
                                        ))}
                                    </ul>
                                </div>
                            )}
                        </div>

                        {/* Presets */}
                        <div className="form-group">
                            <label>Quick Presets</label>
                            <div className="preset-buttons">
                                {presets.map(preset => (
                                    <button
                                        key={preset.cron}
                                        type="button"
                                        className={`preset-btn ${cronExpression === preset.cron ? 'active' : ''}`}
                                        onClick={() => setCronExpression(preset.cron)}
                                    >
                                        {preset.label}
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Timezone */}
                        <div className="form-group">
                            <label htmlFor="timezone">Timezone</label>
                            <select
                                id="timezone"
                                value={timezone}
                                onChange={(e) => setTimezone(e.target.value)}
                            >
                                <option value="UTC">UTC</option>
                                <option value="America/New_York">Eastern Time</option>
                                <option value="America/Chicago">Central Time</option>
                                <option value="America/Denver">Mountain Time</option>
                                <option value="America/Los_Angeles">Pacific Time</option>
                                <option value="Europe/London">London</option>
                                <option value="Europe/Paris">Paris</option>
                                <option value="Asia/Tokyo">Tokyo</option>
                            </select>
                        </div>

                        {/* Notifications */}
                        <div className="form-group">
                            <label className="checkbox-label">
                                <input
                                    type="checkbox"
                                    checked={notifyOnComplete}
                                    onChange={(e) => setNotifyOnComplete(e.target.checked)}
                                />
                                Notify when workflow completes
                            </label>

                            {notifyOnComplete && (
                                <div className="channel-buttons">
                                    {['email', 'slack', 'webhook'].map(channel => (
                                        <button
                                            key={channel}
                                            type="button"
                                            className={`channel-btn ${notifyChannels.includes(channel) ? 'active' : ''}`}
                                            onClick={() => toggleChannel(channel)}
                                        >
                                            {channel === 'email' && '📧'}
                                            {channel === 'slack' && '💬'}
                                            {channel === 'webhook' && '🔗'}
                                            {' '}{channel}
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* Actions */}
                        <div className="modal-actions">
                            <button type="button" className="btn-secondary" onClick={onClose}>
                                Cancel
                            </button>
                            <button
                                type="submit"
                                className="btn-primary"
                                disabled={!valid || isSubmitting}
                            >
                                {isSubmitting ? 'Creating...' : 'Create Schedule'}
                            </button>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    );
}
