/**
 * Driver GPS broadcaster — sends location via WebSocket every 5 seconds.
 * Used on the driver dashboard when an active ride is assigned.
 */

(function () {
    'use strict';

    const config = window.DRIVER_GPS_CONFIG || {};
    if (!config.rideId) return;

    const statusEl = document.getElementById('gpsStatus');
    let ws = null;
    let watchId = null;
    let sendInterval = null;
    let lastPosition = null;

    function getWebSocketUrl(rideId) {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        return `${protocol}//${window.location.host}/ws/ride/${rideId}/`;
    }

    function setStatus(text, ok = true) {
        if (statusEl) {
            statusEl.textContent = text;
            statusEl.className = ok ? 'small text-success' : 'small text-danger';
        }
    }

    function sendLocation() {
        if (!ws || ws.readyState !== WebSocket.OPEN || !lastPosition) return;

        ws.send(JSON.stringify({
            type: 'driver_location',
            lat: lastPosition.lat,
            lng: lastPosition.lng,
        }));

        const gpsDisplay = document.getElementById('gpsCoords');
        if (gpsDisplay) {
            gpsDisplay.textContent = `${lastPosition.lat.toFixed(5)}, ${lastPosition.lng.toFixed(5)}`;
        }
    }

    function startGeolocation() {
        if (!navigator.geolocation) {
            setStatus('Geolocation not supported by this browser.', false);
            return;
        }

        watchId = navigator.geolocation.watchPosition(
            (pos) => {
                lastPosition = {
                    lat: pos.coords.latitude,
                    lng: pos.coords.longitude,
                };
            },
            (err) => setStatus(`GPS error: ${err.message}`, false),
            { enableHighAccuracy: true, maximumAge: 5000, timeout: 10000 },
        );

        // Send coords via WebSocket every 5 seconds
        sendInterval = setInterval(sendLocation, 5000);
        setStatus('GPS active — broadcasting location every 5s');
    }

    function connectWebSocket() {
        ws = new WebSocket(getWebSocketUrl(config.rideId));

        ws.onopen = () => {
            setStatus('Connected — sharing live location');
            startGeolocation();
        };

        ws.onclose = () => {
            setStatus('Connection lost — reconnecting…', false);
            setTimeout(connectWebSocket, 3000);
        };

        ws.onerror = () => ws.close();
    }

    connectWebSocket();

    // Cleanup when leaving the page
    window.addEventListener('beforeunload', () => {
        if (watchId != null) navigator.geolocation.clearWatch(watchId);
        if (sendInterval) clearInterval(sendInterval);
        if (ws) ws.close();
    });

})();
