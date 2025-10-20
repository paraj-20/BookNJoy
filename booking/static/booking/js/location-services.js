/**
 * Location Services JavaScript
 * Handles user location detection, distance-based filtering, and map integration
 */

class LocationServices {
    constructor() {
        this.userLocation = null;
        this.maxDistance = 50; // Default max distance in km
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadUserPreferences();
        this.detectUserLocation();
    }

    setupEventListeners() {
        // Location detection button
        const locationBtn = document.getElementById('detectLocationBtn');
        if (locationBtn) {
            locationBtn.addEventListener('click', () => this.detectUserLocation());
        }

        // Distance preference slider
        const distanceSlider = document.getElementById('distanceSlider');
        if (distanceSlider) {
            distanceSlider.addEventListener('input', (e) => {
                this.maxDistance = parseInt(e.target.value);
                this.updateDistanceDisplay();
                this.saveUserPreferences();
            });
        }

        // City filter
        const cityFilter = document.getElementById('cityFilter');
        if (cityFilter) {
            cityFilter.addEventListener('change', (e) => {
                this.filterByCity(e.target.value);
            });
        }

        // Distance filter
        const distanceFilter = document.getElementById('distanceFilter');
        if (distanceFilter) {
            distanceFilter.addEventListener('change', (e) => {
                this.maxDistance = parseInt(e.target.value);
                this.applyDistanceFilter();
            });
        }
    }

    async detectUserLocation() {
        const locationBtn = document.getElementById('detectLocationBtn');
        if (locationBtn) {
            locationBtn.innerHTML = '<i class="bi bi-geo-alt-fill me-2"></i>Detecting...';
            locationBtn.disabled = true;
        }

        try {
            if (navigator.geolocation) {
                const position = await this.getCurrentPosition();
                this.userLocation = {
                    latitude: position.coords.latitude,
                    longitude: position.coords.longitude
                };

                // Update UI
                this.updateLocationDisplay();
                this.saveUserLocation();
                this.applyDistanceFilter();

                // Show success message
                this.showNotification('Location detected successfully!', 'success');
            } else {
                throw new Error('Geolocation not supported');
            }
        } catch (error) {
            console.error('Error detecting location:', error);
            this.showNotification('Could not detect your location. Please enter manually.', 'error');
        } finally {
            if (locationBtn) {
                locationBtn.innerHTML = '<i class="bi bi-geo-alt me-2"></i>Detect My Location';
                locationBtn.disabled = false;
            }
        }
    }

    getCurrentPosition() {
        return new Promise((resolve, reject) => {
            navigator.geolocation.getCurrentPosition(resolve, reject, {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 60000
            });
        });
    }

    updateLocationDisplay() {
        const locationDisplay = document.getElementById('userLocationDisplay');
        if (locationDisplay && this.userLocation) {
            locationDisplay.innerHTML = `
                <div class="d-flex align-items-center text-success">
                    <i class="bi bi-geo-alt-fill me-2"></i>
                    <span>Location: ${this.userLocation.latitude.toFixed(4)}, ${this.userLocation.longitude.toFixed(4)}</span>
                </div>
            `;
            locationDisplay.style.display = 'block';
        }
    }

    updateDistanceDisplay() {
        const distanceDisplay = document.getElementById('distanceDisplay');
        if (distanceDisplay) {
            distanceDisplay.textContent = `${this.maxDistance} km`;
        }
    }

    async saveUserLocation() {
        if (!this.userLocation) return;

        try {
            const response = await fetch('/location/update-location/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify({
                    latitude: this.userLocation.latitude,
                    longitude: this.userLocation.longitude
                })
            });

            if (response.ok) {
                console.log('User location saved successfully');
            }
        } catch (error) {
            console.error('Error saving user location:', error);
        }
    }

    saveUserPreferences() {
        try {
            localStorage.setItem('locationPreferences', JSON.stringify({
                maxDistance: this.maxDistance,
                lastUpdated: new Date().toISOString()
            }));
        } catch (error) {
            console.error('Error saving preferences:', error);
        }
    }

    loadUserPreferences() {
        try {
            const preferences = localStorage.getItem('locationPreferences');
            if (preferences) {
                const data = JSON.parse(preferences);
                this.maxDistance = data.maxDistance || 50;
                this.updateDistanceDisplay();
            }
        } catch (error) {
            console.error('Error loading preferences:', error);
        }
    }

    applyDistanceFilter() {
        if (!this.userLocation) return;

        const turfCards = document.querySelectorAll('.turf-card');
        turfCards.forEach(card => {
            const lat = parseFloat(card.dataset.latitude);
            const lon = parseFloat(card.dataset.longitude);
            
            if (lat && lon) {
                const distance = this.calculateDistance(
                    this.userLocation.latitude,
                    this.userLocation.longitude,
                    lat,
                    lon
                );

                if (distance <= this.maxDistance) {
                    card.style.display = 'block';
                    // Update distance display if it exists
                    const distanceElement = card.querySelector('.distance-info');
                    if (distanceElement) {
                        distanceElement.innerHTML = `
                            <span class="badge bg-success">
                                <i class="bi bi-geo-alt me-1"></i>${distance.toFixed(1)} km away
                            </span>
                        `;
                    }
                } else {
                    card.style.display = 'none';
                }
            }
        });
    }

    filterByCity(city) {
        const turfCards = document.querySelectorAll('.turf-card');
        turfCards.forEach(card => {
            const cardCity = card.dataset.city;
            if (!city || city === 'all' || cardCity === city) {
                card.style.display = 'block';
            } else {
                card.style.display = 'none';
            }
        });
    }

    calculateDistance(lat1, lon1, lat2, lon2) {
        // Haversine formula for calculating distance between two coordinates
        const R = 6371; // Earth's radius in kilometers
        const dLat = this.deg2rad(lat2 - lat1);
        const dLon = this.deg2rad(lon2 - lon1);
        const a = 
            Math.sin(dLat/2) * Math.sin(dLat/2) +
            Math.cos(this.deg2rad(lat1)) * Math.cos(this.deg2rad(lat2)) * 
            Math.sin(dLon/2) * Math.sin(dLon/2);
        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
        return R * c;
    }

    deg2rad(deg) {
        return deg * (Math.PI/180);
    }

    getCSRFToken() {
        const token = document.querySelector('[name=csrfmiddlewaretoken]');
        return token ? token.value : '';
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show position-fixed`;
        notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(notification);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, 5000);
    }

    // Method to get nearby turfs via API
    async getNearbyTurfs() {
        if (!this.userLocation) return [];

        try {
            const response = await fetch(`/location/nearby-turfs/?max_distance=${this.maxDistance}`);
            if (response.ok) {
                const data = await response.json();
                return data.turfs || [];
            }
        } catch (error) {
            console.error('Error fetching nearby turfs:', error);
        }
        return [];
    }

    // Method to update distance preference
    async updateDistancePreference(distance) {
        try {
            const formData = new FormData();
            formData.append('max_distance', distance);

            const response = await fetch('/location/update-distance-preference/', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': this.getCSRFToken()
                }
            });

            if (response.ok) {
                this.maxDistance = distance;
                this.updateDistanceDisplay();
                this.saveUserPreferences();
                this.showNotification('Distance preference updated!', 'success');
            }
        } catch (error) {
            console.error('Error updating distance preference:', error);
            this.showNotification('Failed to update distance preference', 'error');
        }
    }
}

// Initialize location services when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.locationServices = new LocationServices();
});

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = LocationServices;
}
