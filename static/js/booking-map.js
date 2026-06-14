/**
 * Booking page map — click-to-set locations, driver markers, AJAX refresh.
 * Module 3: depends on map-utils.js and Leaflet.
 */

(function () {
    'use strict';

    const config = window.BOOKING_MAP_CONFIG || {};
    const mapEl = document.getElementById('map');
    if (!mapEl) return;

    // --- State ---
    let pickupCoords = null;
    let dropCoords = null;
    const layers = { pickupMarker: null, dropMarker: null, routeLine: null };
    const driverMarkers = {}; // keyed by driver id

    // --- Initialise Leaflet map with OpenStreetMap tiles ---
    const map = L.map('map').setView([config.defaultLat, config.defaultLng], 13);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);

    // Try browser geolocation to centre map on rider
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            (pos) => map.setView([pos.coords.latitude, pos.coords.longitude], 14),
            () => {}, // silently fall back to default centre
            { enableHighAccuracy: true, timeout: 8000 },
        );
    }

    // --- DOM refs ---
    const pickupAddress = document.getElementById('pickupAddress');
    const dropAddress = document.getElementById('dropAddress');
    const pickupLatInput = document.getElementById('pickupLat');
    const pickupLngInput = document.getElementById('pickupLng');
    const dropLatInput = document.getElementById('dropLat');
    const dropLngInput = document.getElementById('dropLng');
    const distanceDisplay = document.getElementById('distanceDisplay');
    const fareDisplay = document.getElementById('fareDisplay');
    const driverCountBadge = document.getElementById('driverCount');
    const bookBtn = document.getElementById('bookBtn');
    const clearBtn = document.getElementById('clearLocations');

    /** Return currently selected click mode: 'pickup' or 'drop' */
    function getLocationMode() {
        const selected = document.querySelector('input[name="locationMode"]:checked');
        return selected ? selected.value : 'pickup';
    }

    /** Update distance and estimated fare in the sidebar */
    function updateDistanceAndFare() {
        if (!pickupCoords || !dropCoords) {
            distanceDisplay.textContent = '— km';
            fareDisplay.textContent = '₹ —';
            bookBtn.disabled = true;
            return;
        }

        const km = getDistanceKm(
            pickupCoords.lat, pickupCoords.lng,
            dropCoords.lat, dropCoords.lng,
        );
        distanceDisplay.textContent = `${km} km`;

        const fare = config.baseFare + km * config.perKmRate;
        fareDisplay.textContent = `₹ ${Math.round(fare)}`;
        bookBtn.disabled = false;
    }

    /** Handle map click — set pickup or drop based on mode toggle */
    async function onMapClick(e) {
        const mode = getLocationMode();
        const { lat, lng } = e.latlng;

        // Show loading hint in the address field
        const addressField = mode === 'pickup' ? pickupAddress : dropAddress;
        addressField.value = 'Looking up address…';
        addressField.classList.add('text-muted');

        const address = await reverseGeocode(lat, lng);

        if (mode === 'pickup') {
            pickupCoords = { lat, lng };
            pickupAddress.value = address;
            pickupLatInput.value = lat;
            pickupLngInput.value = lng;
        } else {
            dropCoords = { lat, lng };
            dropAddress.value = address;
            dropLatInput.value = lat;
            dropLngInput.value = lng;
        }

        addressField.classList.remove('text-muted');
        renderMap(map, layers, pickupCoords, dropCoords);
        updateDistanceAndFare();
    }

    map.on('click', onMapClick);

    // --- Available driver markers (AJAX every 10 seconds) ---
    const driverIcon = L.divIcon({
        className: 'driver-marker',
        html: '<div style="background:#0d6efd;width:12px;height:12px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 4px rgba(0,0,0,.5)"></div>',
        iconSize: [12, 12],
        iconAnchor: [6, 6],
    });

    /** Fetch available drivers and update markers on the map */
    async function refreshDriverMarkers() {
        try {
            const response = await fetch(config.driversApiUrl, {
                headers: { 'Accept': 'application/json' },
            });
            if (!response.ok) throw new Error('Driver API failed');

            const data = await response.json();
            const activeIds = new Set();

            data.drivers.forEach((driver) => {
                activeIds.add(driver.id);
                const pos = [driver.lat, driver.lng];

                if (driverMarkers[driver.id]) {
                    // Smoothly move existing marker
                    driverMarkers[driver.id].setLatLng(pos);
                } else {
                    const marker = L.marker(pos, { icon: driverIcon }).addTo(map);
                    marker.bindPopup(
                        `<div class="driver-popup">` +
                        `<strong>${driver.username}</strong><br>` +
                        `<span class="vehicle-type">${driver.vehicle_type}</span> · ${driver.vehicle_plate}` +
                        `</div>`,
                    );
                    driverMarkers[driver.id] = marker;
                }
            });

            // Remove markers for drivers no longer available
            Object.keys(driverMarkers).forEach((id) => {
                if (!activeIds.has(Number(id))) {
                    map.removeLayer(driverMarkers[id]);
                    delete driverMarkers[id];
                }
            });

            driverCountBadge.textContent = `${data.count} driver${data.count !== 1 ? 's' : ''} nearby`;
            driverCountBadge.className = data.count > 0 ? 'badge bg-success' : 'badge bg-secondary';
        } catch (err) {
            console.warn('Failed to refresh driver markers:', err);
        }
    }

    // Initial fetch + poll every 10 seconds
    refreshDriverMarkers();
    setInterval(refreshDriverMarkers, 10000);

    // --- Clear all locations ---
    clearBtn.addEventListener('click', () => {
        pickupCoords = null;
        dropCoords = null;
        pickupAddress.value = '';
        dropAddress.value = '';
        pickupLatInput.value = '';
        pickupLngInput.value = '';
        dropLatInput.value = '';
        dropLngInput.value = '';
        renderMap(map, layers, null, null);
        updateDistanceAndFare();
        document.getElementById('modePickup').checked = true;
    });

    // Validate form before submit — server handles ride creation
    document.getElementById('bookingForm').addEventListener('submit', (e) => {
        if (!pickupCoords || !dropCoords) {
            e.preventDefault();
            alert('Please set both pickup and drop locations on the map.');
        }
    });

})();
