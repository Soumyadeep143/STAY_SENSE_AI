import { useEffect, useRef, useState } from "react";
import { Loader } from "@googlemaps/js-api-loader";

export default function HotelMap({ hotels, location, area }) {
  const mapRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersRef = useRef([]);
  const [mapLoaded, setMapLoaded] = useState(false);
  const [error, setError] = useState(null);

  // Default coordinates (fallback)
  const defaultCoordinates = {
    "bangalore": { lat: 12.9716, lng: 77.5946 },
    "delhi": { lat: 28.6139, lng: 77.2090 },
    "mumbai": { lat: 19.0760, lng: 72.8777 },
    "pune": { lat: 18.5204, lng: 73.8567 },
    "kolkata": { lat: 22.5726, lng: 88.3639 },
  };

  useEffect(() => {
    const loader = new Loader({
      apiKey: import.meta.env.VITE_GOOGLE_MAPS_API_KEY || "YOUR_GOOGLE_MAPS_API_KEY",
      version: "weekly",
      libraries: ["maps", "marker"],
    });

    loader
      .load()
      .then(() => {
        setMapLoaded(true);
        initializeMap();
      })
      .catch((err) => {
        console.error("Error loading Google Maps:", err);
        setError("Failed to load Google Maps. Please check your API key.");
      });
  }, []);

  const initializeMap = () => {
    if (!mapRef.current) return;

    // Determine center coordinates
    const centerLocation = (location || area || "bangalore").toLowerCase();
    const center = defaultCoordinates[centerLocation] || { lat: 12.9716, lng: 77.5946 };

    const map = new google.maps.Map(mapRef.current, {
      zoom: 13,
      center: center,
      mapTypeControl: true,
      fullscreenControl: true,
      streetViewControl: false,
      styles: [
        {
          featureType: "all",
          elementType: "labels.text.fill",
          stylers: [{ color: "#333333" }],
        },
      ],
    });

    mapInstanceRef.current = map;
    addHotelMarkers(map);
  };

  const addHotelMarkers = (map) => {
    // Clear previous markers
    markersRef.current.forEach((marker) => marker.setMap(null));
    markersRef.current = [];

    if (!hotels || hotels.length === 0) {
      setError("No hotels to display on the map.");
      return;
    }

    // Generate nearby coordinates for hotels (in real app, you'd get actual coordinates from API)
    const bounds = new google.maps.LatLngBounds();

    hotels.forEach((hotel, index) => {
      // Generate slightly offset coordinates around the center
      const offsetLat = (Math.random() - 0.5) * 0.1;
      const offsetLng = (Math.random() - 0.5) * 0.1;

      const hotelLat = map.getCenter().lat() + offsetLat;
      const hotelLng = map.getCenter().lng() + offsetLng;

      const safetyScore = hotel.safety || 3;
      const safetyColor = getSafetyColor(safetyScore);

      // Create custom marker using HTML
      const markerContent = document.createElement("div");
      markerContent.className = `hotel-marker safety-${safetyScore}`;
      markerContent.innerHTML = `
        <div class="marker-pin" style="background-color: ${safetyColor}; border-color: ${safetyColor};">
          <span class="marker-safety">${safetyScore}</span>
        </div>
        <div class="marker-label">${hotel.hotel_name || hotel.hotel}</div>
      `;

      const marker = new google.maps.marker.AdvancedMarkerElement({
        position: { lat: hotelLat, lng: hotelLng },
        map: map,
        content: markerContent,
        title: hotel.hotel,
      });

      // Create info window
      const infoWindow = new google.maps.InfoWindow({
        content: `
          <div class="info-window">
            <h3>${hotel.hotel_name || hotel.hotel}</h3>
            <p><strong>Score:</strong> ${hotel.score}</p>
            <p><strong>Safety:</strong> <span class="safety-badge safety-${safetyScore}">${safetyScore}/10</span></p>
            <p><strong>Amenities:</strong> ${hotel.amenities || 'N/A'}</p>
            <p><strong>Price:</strong> ₹${hotel.price}</p>
          </div>
        `,
        ariaLabel: hotel.hotel,
      });

      marker.addListener("click", () => {
        // Close all other info windows
        closeAllInfoWindows();
        infoWindow.open(map, marker);
      });

      markersRef.current.push(marker);
      bounds.extend({ lat: hotelLat, lng: hotelLng });
    });

    // Fit map to bounds
    map.fitBounds(bounds);

    // Add padding to bounds
    const padding = { top: 50, right: 50, bottom: 50, left: 50 };
    map.panToBounds(bounds, padding);
  };

  const closeAllInfoWindows = () => {
    // Google Maps info windows don't have a built-in close-all, handled via re-opening
  };

  const getSafetyColor = (safetyScore) => {
    if (safetyScore >= 8) return "#10b981"; // Green - Very Safe
    if (safetyScore >= 6) return "#3b82f6"; // Blue - Safe
    if (safetyScore >= 4) return "#f59e0b"; // Amber - Moderate
    return "#ef4444"; // Red - Unsafe
  };

  if (error) {
    return (
      <div className="map-error">
        <p>{error}</p>
        <p className="text-sm text-gray-500">
          To use maps, add your Google Maps API key to <code>.env</code> as:
          <br />
          <code>VITE_GOOGLE_MAPS_API_KEY=your_key_here</code>
        </p>
      </div>
    );
  }

  return (
    <div className="hotel-map-container">
      <div className="map-header">
        <h3>Hotel Locations & Safety</h3>
        <div className="legend">
          <div className="legend-item">
            <span class="legend-color" style={{ backgroundColor: "#10b981" }}></span>
            <span>Very Safe (8+)</span>
          </div>
          <div className="legend-item">
            <span class="legend-color" style={{ backgroundColor: "#3b82f6" }}></span>
            <span>Safe (6-7)</span>
          </div>
          <div className="legend-item">
            <span class="legend-color" style={{ backgroundColor: "#f59e0b" }}></span>
            <span>Moderate (4-5)</span>
          </div>
          <div className="legend-item">
            <span class="legend-color" style={{ backgroundColor: "#ef4444" }}></span>
            <span>Unsafe (&lt;4)</span>
          </div>
        </div>
      </div>
      <div ref={mapRef} className="map-container"></div>
    </div>
  );
}
