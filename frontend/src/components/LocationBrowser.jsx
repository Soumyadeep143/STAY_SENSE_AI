import { useEffect, useState } from 'react';
import { travelAPI } from '../services/api';

export default function LocationBrowser({ onSelectLocation }) {
  const [countries, setCountries] = useState([]);
  const [cities, setCities] = useState([]);
  const [areas, setAreas] = useState([]);
  const [selectedCountry, setSelectedCountry] = useState('');
  const [selectedCity, setSelectedCity] = useState('');
  const [loading, setLoading] = useState(false);

  // Load countries on mount
  useEffect(() => {
    const loadCountries = async () => {
      try {
        setLoading(true);
        const data = await travelAPI.getCountries();
        setCountries(data.countries || []);
      } catch (err) {
        console.error('Failed to load countries:', err);
      } finally {
        setLoading(false);
      }
    };
    loadCountries();
  }, []);

  // Load cities when country changes
  useEffect(() => {
    if (!selectedCountry) {
      setCities([]);
      setSelectedCity('');
      return;
    }

    const loadCities = async () => {
      try {
        setLoading(true);
        const data = await travelAPI.getCities(selectedCountry);
        setCities(data.cities || []);
      } catch (err) {
        console.error('Failed to load cities:', err);
      } finally {
        setLoading(false);
      }
    };
    loadCities();
  }, [selectedCountry]);

  // Load areas when city changes
  useEffect(() => {
    if (!selectedCity) {
      setAreas([]);
      return;
    }

    const loadAreas = async () => {
      try {
        setLoading(true);
        const data = await travelAPI.getAreas(selectedCountry, selectedCity);
        setAreas(data.areas || []);
      } catch (err) {
        console.error('Failed to load areas:', err);
      } finally {
        setLoading(false);
      }
    };
    loadAreas();
  }, [selectedCity, selectedCountry]);

  const handleAreaSelect = (area) => {
    onSelectLocation({
      country: selectedCountry,
      city: selectedCity,
      area: area,
    });
  };

  const handleCitySelect = (city) => {
    onSelectLocation({
      country: selectedCountry,
      city: city,
    });
  };

  return (
    <div className="location-browser">
      <h3>🗺️ Browse Destinations</h3>

      <div className="location-selectors">
        <div className="selector-group">
          <label>Country</label>
          <select 
            value={selectedCountry}
            onChange={(e) => setSelectedCountry(e.target.value)}
            disabled={loading}
          >
            <option value="">Select a country...</option>
            {countries.map(country => (
              <option key={country} value={country}>{country}</option>
            ))}
          </select>
        </div>

        {selectedCountry && (
          <div className="selector-group">
            <label>City</label>
            <select 
              value={selectedCity}
              onChange={(e) => setSelectedCity(e.target.value)}
              disabled={loading || cities.length === 0}
            >
              <option value="">Select a city...</option>
              {cities.map(city => (
                <option key={city} value={city}>{city}</option>
              ))}
            </select>
          </div>
        )}
      </div>

      {selectedCity && (
        <div className="areas-section">
          <p className="section-label">📍 Areas in {selectedCity}</p>
          <div className="areas-list">
            {loading ? (
              <p>Loading areas...</p>
            ) : areas.length > 0 ? (
              areas.map(area => (
                <button
                  key={area}
                  className="area-button"
                  onClick={() => handleAreaSelect(area)}
                >
                  📍 {area}
                </button>
              ))
            ) : (
              <p>No areas found</p>
            )}
          </div>
        </div>
      )}

      {selectedCity && (
        <button 
          className="view-city-btn"
          onClick={() => handleCitySelect(selectedCity)}
        >
          View {selectedCity} Recommendations →
        </button>
      )}
    </div>
  );
}
