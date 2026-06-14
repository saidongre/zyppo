/**
 * Map utility functions — Leaflet + OpenStreetMap + Nominatim
 * Module 3: shared helpers for booking and tracking pages.
 */

/**
 * Haversine formula — distance between two GPS points in kilometres.
 * @param {number} lat1
 * @param {number} lng1
 * @param {number} lat2
 * @param {number} lng2
 * @returns {number} Distance in km (2 decimal places)
 */
function getDistanceKm(lat1, lng1, lat2, lng2) {
    const R = 6371; // Earth radius in km
    const toRad = (deg) => (deg * Math.PI) / 180;

    const dLat = toRad(lat2 - lat1);
    const dLng = toRad(lng2 - lng1);

    const a =
        Math.sin(dLat / 2) ** 2 +
        Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;

    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return Math.round(R * c * 100) / 100;
}

/**
 * Reverse geocode coordinates to a human-readable address via Nominatim.
 * Respects OSM usage policy: one request per user action (click).
 * @param {number} lat
 * @param {number} lng
 * @returns {Promise<string>} Display address or fallback coordinate string
 */
async function reverseGeocode(lat, lng) {
    const url = new URL('https://nominatim.openstreetmap.org/reverse');
    url.searchParams.set('lat', lat);
    url.searchParams.set('lon', lng);
    url.searchParams.set('format', 'json');
    url.searchParams.set('addressdetails', '1');

    try {
        const response = await fetch(url.toString(), {
            headers: {
                'Accept': 'application/json',
                'Accept-Language': 'en',
            },
        });

        if (!response.ok) {
            throw new Error(`Nominatim error: ${response.status}`);
        }

        const data = await response.json();
        return data.display_name || `${lat.toFixed(5)}, ${lng.toFixed(5)}`;
    } catch (err) {
        console.warn('Reverse geocode failed:', err);
        return `${lat.toFixed(5)}, ${lng.toFixed(5)}`;
    }
}

/**
 * Render or update pickup/drop markers and route line on a Leaflet map.
 * @param {L.Map} map - Leaflet map instance
 * @param {Object} layers - Mutable layer refs { pickupMarker, dropMarker, routeLine }
 * @param {{lat: number, lng: number}|null} pickupCoords
 * @param {{lat: number, lng: number}|null} dropCoords
 * @returns {Object} Updated layer references
 */
function renderMap(map, layers, pickupCoords, dropCoords) {
    const pickupIcon = L.divIcon({
        className: 'pickup-marker',
        html: '<div style="background:#28a745;width:14px;height:14px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 4px rgba(0,0,0,.4)"></div>',
        iconSize: [14, 14],
        iconAnchor: [7, 7],
    });

    const dropIcon = L.divIcon({
        className: 'drop-marker',
        html: '<div style="background:#dc3545;width:14px;height:14px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 4px rgba(0,0,0,.4)"></div>',
        iconSize: [14, 14],
        iconAnchor: [7, 7],
    });

    // Remove existing pickup marker
    if (layers.pickupMarker) {
        map.removeLayer(layers.pickupMarker);
        layers.pickupMarker = null;
    }
    if (pickupCoords) {
        layers.pickupMarker = L.marker([pickupCoords.lat, pickupCoords.lng], { icon: pickupIcon })
            .addTo(map)
            .bindPopup('<strong>Pickup</strong>');
    }

    // Remove existing drop marker
    if (layers.dropMarker) {
        map.removeLayer(layers.dropMarker);
        layers.dropMarker = null;
    }
    if (dropCoords) {
        layers.dropMarker = L.marker([dropCoords.lat, dropCoords.lng], { icon: dropIcon })
            .addTo(map)
            .bindPopup('<strong>Drop</strong>');
    }

    // Draw / update route polyline between pickup and drop
    if (layers.routeLine) {
        map.removeLayer(layers.routeLine);
        layers.routeLine = null;
    }
    if (pickupCoords && dropCoords) {
        layers.routeLine = L.polyline(
            [[pickupCoords.lat, pickupCoords.lng], [dropCoords.lat, dropCoords.lng]],
            { color: '#ffc107', weight: 4, opacity: 0.8, dashArray: '8 6' },
        ).addTo(map);

        // Fit map to show both points
        map.fitBounds(layers.routeLine.getBounds(), { padding: [60, 60] });
    }

    return layers;
}

// Expose helpers globally for other scripts (booking-map.js, tracking in Module 6)
window.getDistanceKm = getDistanceKm;
window.reverseGeocode = reverseGeocode;
window.renderMap = renderMap;
