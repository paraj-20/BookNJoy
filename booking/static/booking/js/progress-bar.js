// Progress Bar Component for Admin and Owner Dashboards
class ProgressBar {
    constructor(containerId, options = {}) {
        this.container = document.getElementById(containerId);
        this.options = {
            showPercentage: true,
            showStepInfo: true,
            showTimeEstimate: true,
            autoCleanup: true,
            cleanupDelay: 5000,
            ...options
        };
        this.operationId = null;
        this.pollInterval = null;
        this.isVisible = false;
        
        this.init();
    }
    
    init() {
        if (!this.container) {
            console.error('Progress bar container not found');
            return;
        }
        
        this.createProgressHTML();
        this.hide();
    }
    
    createProgressHTML() {
        this.container.innerHTML = `
            <div class="progress-overlay" id="progress-overlay">
                <div class="progress-modal">
                    <div class="progress-header">
                        <h3 class="progress-title">Processing...</h3>
                        <button class="progress-close" onclick="this.closest('.progress-overlay').style.display='none'">
                            <svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor">
                                <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd"></path>
                            </svg>
                        </button>
                    </div>
                    
                    <div class="progress-body">
                        <div class="progress-step-info">
                            <span class="progress-step-text">Initializing...</span>
                            <span class="progress-step-count" id="progress-step-count">0 / 0</span>
                        </div>
                        
                        <div class="progress-bar-container">
                            <div class="progress-bar">
                                <div class="progress-fill" id="progress-fill" style="width: 0%"></div>
                            </div>
                            <div class="progress-percentage" id="progress-percentage">0%</div>
                        </div>
                        
                        <div class="progress-details">
                            <div class="progress-time" id="progress-time">
                                <span class="time-label">Elapsed:</span>
                                <span class="time-value">00:00</span>
                            </div>
                            <div class="progress-eta" id="progress-eta" style="display: none;">
                                <span class="eta-label">ETA:</span>
                                <span class="eta-value">--:--</span>
                            </div>
                        </div>
                        
                        <div class="progress-results" id="progress-results" style="display: none;">
                            <div class="results-content"></div>
                        </div>
                    </div>
                    
                    <div class="progress-footer">
                        <button class="btn btn-secondary" onclick="this.closest('.progress-overlay').style.display='none'" id="progress-close-btn">
                            Close
                        </button>
                        <button class="btn btn-primary" onclick="window.location.reload()" id="progress-refresh-btn" style="display: none;">
                            Refresh Page
                        </button>
                    </div>
                </div>
            </div>
        `;
        
        this.addStyles();
    }
    
    addStyles() {
        const style = document.createElement('style');
        style.textContent = `
            .progress-overlay {
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                background: rgba(0, 0, 0, 0.7);
                display: flex;
                align-items: center;
                justify-content: center;
                z-index: 9999;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }
            
            .progress-modal {
                background: white;
                border-radius: 12px;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
                max-width: 500px;
                width: 90%;
                max-height: 90vh;
                overflow: hidden;
                animation: slideIn 0.3s ease-out;
            }
            
            @keyframes slideIn {
                from {
                    opacity: 0;
                    transform: translateY(-20px) scale(0.95);
                }
                to {
                    opacity: 1;
                    transform: translateY(0) scale(1);
                }
            }
            
            .progress-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 20px 24px 16px;
                border-bottom: 1px solid #e5e7eb;
            }
            
            .progress-title {
                margin: 0;
                font-size: 18px;
                font-weight: 600;
                color: #111827;
            }
            
            .progress-close {
                background: none;
                border: none;
                color: #6b7280;
                cursor: pointer;
                padding: 4px;
                border-radius: 4px;
                transition: all 0.2s;
            }
            
            .progress-close:hover {
                background: #f3f4f6;
                color: #374151;
            }
            
            .progress-body {
                padding: 24px;
            }
            
            .progress-step-info {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 16px;
            }
            
            .progress-step-text {
                font-size: 14px;
                color: #374151;
                font-weight: 500;
            }
            
            .progress-step-count {
                font-size: 12px;
                color: #6b7280;
                background: #f3f4f6;
                padding: 2px 8px;
                border-radius: 12px;
            }
            
            .progress-bar-container {
                margin-bottom: 16px;
            }
            
            .progress-bar {
                width: 100%;
                height: 8px;
                background: #e5e7eb;
                border-radius: 4px;
                overflow: hidden;
                position: relative;
            }
            
            .progress-fill {
                height: 100%;
                background: linear-gradient(90deg, #3b82f6, #1d4ed8);
                border-radius: 4px;
                transition: width 0.3s ease;
                position: relative;
            }
            
            .progress-fill::after {
                content: '';
                position: absolute;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
                animation: shimmer 2s infinite;
            }
            
            @keyframes shimmer {
                0% { transform: translateX(-100%); }
                100% { transform: translateX(100%); }
            }
            
            .progress-percentage {
                text-align: center;
                font-size: 14px;
                font-weight: 600;
                color: #3b82f6;
                margin-top: 8px;
            }
            
            .progress-details {
                display: flex;
                justify-content: space-between;
                font-size: 12px;
                color: #6b7280;
                margin-bottom: 16px;
            }
            
            .progress-results {
                background: #f9fafb;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                padding: 16px;
                margin-top: 16px;
            }
            
            .results-content {
                font-size: 14px;
                color: #374151;
            }
            
            .progress-footer {
                display: flex;
                justify-content: flex-end;
                gap: 12px;
                padding: 16px 24px;
                border-top: 1px solid #e5e7eb;
                background: #f9fafb;
            }
            
            .btn {
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 500;
                cursor: pointer;
                transition: all 0.2s;
                border: none;
            }
            
            .btn-secondary {
                background: #f3f4f6;
                color: #374151;
            }
            
            .btn-secondary:hover {
                background: #e5e7eb;
            }
            
            .btn-primary {
                background: #3b82f6;
                color: white;
            }
            
            .btn-primary:hover {
                background: #2563eb;
            }
            
            /* Mobile Responsive */
            @media (max-width: 640px) {
                .progress-modal {
                    width: 95%;
                    margin: 20px;
                }
                
                .progress-header {
                    padding: 16px 20px 12px;
                }
                
                .progress-body {
                    padding: 20px;
                }
                
                .progress-footer {
                    padding: 12px 20px;
                    flex-direction: column;
                }
                
                .btn {
                    width: 100%;
                    margin-bottom: 8px;
                }
            }
        `;
        document.head.appendChild(style);
    }
    
    show(operationId) {
        this.operationId = operationId;
        this.isVisible = true;
        this.container.style.display = 'flex';
        this.startPolling();
    }
    
    hide() {
        this.isVisible = false;
        this.container.style.display = 'none';
        this.stopPolling();
    }
    
    startPolling() {
        if (this.pollInterval) {
            clearInterval(this.pollInterval);
        }
        
        this.pollInterval = setInterval(() => {
            this.updateProgress();
        }, 1000); // Poll every second
    }
    
    stopPolling() {
        if (this.pollInterval) {
            clearInterval(this.pollInterval);
            this.pollInterval = null;
        }
    }
    
    async updateProgress() {
        if (!this.operationId) return;
        
        try {
            const response = await fetch(`/api/progress/${this.operationId}/`);
            const data = await response.json();
            
            if (response.ok) {
                this.updateUI(data);
                
                // Auto-cleanup if completed or errored
                if (data.status === 'completed' || data.status === 'error') {
                    this.stopPolling();
                    
                    if (this.options.autoCleanup) {
                        setTimeout(() => {
                            this.cleanup();
                        }, this.options.cleanupDelay);
                    }
                }
            } else {
                console.error('Failed to fetch progress:', data.error);
                this.showError('Failed to fetch progress status');
            }
        } catch (error) {
            console.error('Error fetching progress:', error);
            this.showError('Network error while fetching progress');
        }
    }
    
    updateUI(data) {
        // Update title
        const title = document.querySelector('.progress-title');
        if (title) {
            title.textContent = data.operation_name || 'Processing...';
        }
        
        // Update step info
        const stepText = document.querySelector('.progress-step-text');
        const stepCount = document.querySelector('.progress-step-count');
        if (stepText) {
            stepText.textContent = data.current_step_name || 'Processing...';
        }
        if (stepCount) {
            stepCount.textContent = `${data.current_step || 0} / ${data.total_steps || 0}`;
        }
        
        // Update progress bar
        const fill = document.getElementById('progress-fill');
        const percentage = document.getElementById('progress-percentage');
        const progress = data.percentage || 0;
        
        if (fill) {
            fill.style.width = `${progress}%`;
        }
        if (percentage) {
            percentage.textContent = `${Math.round(progress)}%`;
        }
        
        // Update time info
        this.updateTimeInfo(data);
        
        // Update results if completed
        if (data.status === 'completed') {
            this.showResults(data);
        } else if (data.status === 'error') {
            this.showError(data.error_message || 'An error occurred');
        }
    }
    
    updateTimeInfo(data) {
        const timeValue = document.querySelector('.time-value');
        const etaValue = document.querySelector('.eta-value');
        const etaContainer = document.getElementById('progress-eta');
        
        if (timeValue && data.elapsed_time) {
            timeValue.textContent = this.formatTime(data.elapsed_time);
        }
        
        // Calculate ETA if we have enough data
        if (data.percentage > 0 && data.percentage < 100 && data.elapsed_time) {
            const remainingPercentage = 100 - data.percentage;
            const estimatedTotalTime = (data.elapsed_time / data.percentage) * 100;
            const estimatedRemainingTime = estimatedTotalTime - data.elapsed_time;
            
            if (etaValue && etaContainer) {
                etaValue.textContent = this.formatTime(estimatedRemainingTime);
                etaContainer.style.display = 'flex';
            }
        }
    }
    
    showResults(data) {
        const resultsContainer = document.getElementById('progress-results');
        const resultsContent = document.querySelector('.results-content');
        const refreshBtn = document.getElementById('progress-refresh-btn');
        
        if (resultsContainer && resultsContent) {
            let resultsHTML = '<h4 style="margin: 0 0 12px 0; color: #059669;">✅ Operation Completed Successfully!</h4>';
            
            if (data.result_data) {
                const result = data.result_data;
                
                if (result.created !== undefined) {
                    resultsHTML += `<p><strong>Slots Created:</strong> ${result.created}</p>`;
                }
                if (result.skipped !== undefined) {
                    resultsHTML += `<p><strong>Slots Skipped:</strong> ${result.skipped}</p>`;
                }
                if (result.entries_created !== undefined) {
                    resultsHTML += `<p><strong>Pricing Entries Created:</strong> ${result.entries_created}</p>`;
                }
                if (result.slots_updated !== undefined) {
                    resultsHTML += `<p><strong>Slots Updated:</strong> ${result.slots_updated}</p>`;
                }
                if (result.turf_name) {
                    resultsHTML += `<p><strong>Turf:</strong> ${result.turf_name}</p>`;
                }
                if (result.units_count) {
                    resultsHTML += `<p><strong>Units Processed:</strong> ${result.units_count}</p>`;
                }
                if (result.date_range) {
                    resultsHTML += `<p><strong>Date Range:</strong> ${result.date_range}</p>`;
                }
            }
            
            if (data.duration) {
                resultsHTML += `<p><strong>Total Time:</strong> ${this.formatTime(data.duration)}</p>`;
            }
            
            resultsContent.innerHTML = resultsHTML;
            resultsContainer.style.display = 'block';
        }
        
        if (refreshBtn) {
            refreshBtn.style.display = 'inline-block';
        }
    }
    
    showError(message) {
        const resultsContainer = document.getElementById('progress-results');
        const resultsContent = document.querySelector('.results-content');
        
        if (resultsContainer && resultsContent) {
            resultsContent.innerHTML = `
                <h4 style="margin: 0 0 12px 0; color: #dc2626;">❌ Operation Failed</h4>
                <p style="color: #dc2626;">${message}</p>
            `;
            resultsContainer.style.display = 'block';
        }
    }
    
    formatTime(seconds) {
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = Math.floor(seconds % 60);
        return `${minutes.toString().padStart(2, '0')}:${remainingSeconds.toString().padStart(2, '0')}`;
    }
    
    async cleanup() {
        if (this.operationId) {
            try {
                await fetch(`/api/progress/${this.operationId}/cleanup/`, {
                    method: 'POST'
                });
            } catch (error) {
                console.error('Error cleaning up progress:', error);
            }
        }
        this.hide();
    }
}

// Global function to start progress tracking
window.startProgressTracking = function(operationId, containerId = 'progress-container') {
    const progressBar = new ProgressBar(containerId);
    progressBar.show(operationId);
    return progressBar;
};

// Auto-initialize if container exists
document.addEventListener('DOMContentLoaded', function() {
    const container = document.getElementById('progress-container');
    if (container) {
        window.progressBar = new ProgressBar('progress-container');
    }
});
