/**
 * Rider tracking map — WebSocket live driver updates + status polling fallback.
 * Module 6: connects to ws/ride/<id>/ for real-time driver GPS.
 */

(function () {
    'use strict';

    const config = window.TRACKING_MAP_CONFIG || {};
    const mapEl = document.getElementById('map');
    if (!mapEl) return;

    const layers = { pickupMarker: null, dropMarker: null, routeLine: null, driverMarker: null };
    let driverCoords = config.driver ? { lat: config.driver.lat, lng: config.driver.lng } : null;
    let ws = null;
    let pollTimer = null;

    const map = L.map('map').setView([config.pickup.lat, config.pickup.lng], 14);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);

    const driverIcon = L.divIcon({
        className: 'driver-marker',
        html: '<div style="background:#0d6efd;width:16px;height:16px;border-radius:50%;border:3px solid #fff;box-shadow:0 0 6px rgba(0,0,0,.5)"></div>',
        iconSize: [16, 16],
        iconAnchor: [8, 8],
    });

    renderMap(map, layers, config.pickup, config.drop);

    const liveStatus = document.getElementById('liveStatus');

    /** Smoothly animate driver marker to new coordinates */
    function updateDriverMarker(lat, lng, smooth = true) {
        if (lat == null || lng == null) return;

        const target = { lat, lng };

        if (!layers.driverMarker) {
            layers.driverMarker = L.marker([lat, lng], { icon: driverIcon })
                .addTo(map)
                .bindPopup('<strong>Your Driver</strong>');
            driverCoords = target;
            return;
        }

        if (!smooth || !driverCoords) {
            layers.driverMarker.setLatLng([lat, lng]);
            driverCoords = target;
            return;
        }

        // Linear interpolation over ~500ms for smooth movement
        const start = { ...driverCoords };
        const steps = 10;
        let step = 0;
        const interval = setInterval(() => {
            step += 1;
            const t = step / steps;
            const curLat = start.lat + (target.lat - start.lat) * t;
            const curLng = start.lng + (target.lng - start.lng) * t;
            layers.driverMarker.setLatLng([curLat, curLng]);
            if (step >= steps) {
                clearInterval(interval);
                driverCoords = target;
            }
        }, 50);
    }

    if (driverCoords) {
        updateDriverMarker(driverCoords.lat, driverCoords.lng, false);
    }

    /** Build WebSocket URL from current page protocol/host */
    function getWebSocketUrl(rideId) {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        return `${protocol}//${window.location.host}/ws/ride/${rideId}/`;
    }

    /** Connect to ride WebSocket for live driver location */
    function connectWebSocket() {
        if (!config.rideId || !config.isActive) return;

        const wsUrl = getWebSocketUrl(config.rideId);
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            if (liveStatus) {
                liveStatus.textContent = 'Live tracking connected';
                liveStatus.classList.add('text-success');
            }
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.type === 'driver_location') {
                    updateDriverMarker(data.lat, data.lng, true);
                    if (liveStatus) {
                        liveStatus.textContent = `Live · Driver: ${data.driver || 'en route'}`;
                    }
                    // Dispatch custom event for real-time dashboard calculations (Module 9)
                    const trackingEvent = new CustomEvent('driver_coords_updated', {
                        detail: { lat: data.lat, lng: data.lng }
                    });
                    document.dispatchEvent(trackingEvent);
                } else if (data.type === 'status_update') {
                    // Handle real-time status changes from websocket
                    const statusEvent = new CustomEvent('ride_status_updated', {
                        detail: { status: data.status, status_display: data.status_display }
                    });
                    document.dispatchEvent(statusEvent);
                }
            } catch (err) {
                console.warn('WebSocket message parse error:', err);
            }
        };

        ws.onclose = () => {
            if (liveStatus) liveStatus.classList.remove('text-success');
            // Reconnect after 3 seconds if ride still active
            if (config.isActive) {
                setTimeout(connectWebSocket, 3000);
            }
        };

        ws.onerror = () => ws.close();
    }

    /** Poll ride status for non-location updates (status changes) */
    async function refreshRideStatus() {
        if (!config.statusApiUrl) return;

        try {
            const response = await fetch(config.statusApiUrl, {
                headers: { 'Accept': 'application/json' },
            });
            if (!response.ok) return;

            const data = await response.json();

            // Dispatch status updates from polling
            const statusEvent = new CustomEvent('ride_status_updated', {
                detail: { status: data.status, status_display: data.status_display }
            });
            document.dispatchEvent(statusEvent);

            if (!ws || ws.readyState !== WebSocket.OPEN) {
                liveStatus.textContent = `Status: ${data.status_display}${data.driver ? ' · ' + data.driver : ''}`;
                if (data.driver_lat != null && data.driver_lng != null) {
                    updateDriverMarker(data.driver_lat, data.driver_lng, true);
                    
                    const trackingEvent = new CustomEvent('driver_coords_updated', {
                        detail: { lat: data.driver_lat, lng: data.driver_lng }
                    });
                    document.dispatchEvent(trackingEvent);
                }
            }

            if (!data.is_active) {
                config.isActive = false;
                if (pollTimer) clearInterval(pollTimer);
                if (ws) ws.close();
                liveStatus.textContent = `Ride ${data.status_display}.`;
            }
        } catch (err) {
            console.warn('Status poll failed:', err);
        }
    }

    connectWebSocket();
    refreshRideStatus();
    pollTimer = setInterval(refreshRideStatus, 15000); // status only; location via WebSocket

})();
