import { useState } from 'react';
import { travelAPI } from '../services/api';

export default function AdvancedFilters({ onResults }) {
  const [filters, setFilters] = useState({
    country: '',
    city: '',
    area: '',
    minPrice: null,
    maxPrice: null,
    minRating: 0,
    roomType: '',
    englishFriendly: false,
    soloFemaleSafe: false,
    familyFriendly: false,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFilters(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };

  const handleSearch = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const results = await travelAPI.searchAdvanced(filters);
      onResults(results);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFilters({
      country: '',
      city: '',
      area: '',
      minPrice: null,
      maxPrice: null,
      minRating: 0,
      roomType: '',
      englishFriendly: false,
      soloFemaleSafe: false,
      familyFriendly: false,
    });
    setError(null);
  };

  return (
    <div className="advanced-filters">
      <h3>🔍 Advanced Search</h3>

      <div className="filters-container">
        {/* Location Filters */}
        <div className="filter-section">
          <h4>📍 Location</h4>
          <div className="filter-grid">
            <div className="filter-group">
              <label>Country</label>
              <input
                type="text"
                name="country"
                value={filters.country}
                onChange={handleInputChange}
                placeholder="e.g., Thailand"
              />
            </div>

            <div className="filter-group">
              <label>City</label>
              <input
                type="text"
                name="city"
                value={filters.city}
                onChange={handleInputChange}
                placeholder="e.g., Bangkok"
              />
            </div>

            <div className="filter-group">
              <label>Area</label>
              <input
                type="text"
                name="area"
                value={filters.area}
                onChange={handleInputChange}
                placeholder="e.g., Sukhumvit"
              />
            </div>
          </div>
        </div>

        {/* Price Filters */}
        <div className="filter-section">
          <h4>💰 Price Range</h4>
          <div className="filter-grid">
            <div className="filter-group">
              <label>Min Price ($)</label>
              <input
                type="number"
                name="minPrice"
                value={filters.minPrice || ''}
                onChange={handleInputChange}
                placeholder="0"
              />
            </div>

            <div className="filter-group">
              <label>Max Price ($)</label>
              <input
                type="number"
                name="maxPrice"
                value={filters.maxPrice || ''}
                onChange={handleInputChange}
                placeholder="500"
              />
            </div>
          </div>
        </div>

        {/* Quality & Type Filters */}
        <div className="filter-section">
          <h4>⭐ Quality & Type</h4>
          <div className="filter-grid">
            <div className="filter-group">
              <label>Min Rating</label>
              <select
                name="minRating"
                value={filters.minRating}
                onChange={handleInputChange}
              >
                <option value={0}>Any</option>
                <option value={5}>5+</option>
                <option value={6}>6+</option>
                <option value={7}>7+</option>
                <option value={8}>8+</option>
                <option value={9}>9+</option>
              </select>
            </div>

            <div className="filter-group">
              <label>Room Type</label>
              <select
                name="roomType"
                value={filters.roomType}
                onChange={handleInputChange}
              >
                <option value="">All Types</option>
                <option value="budget">Budget</option>
                <option value="mid-range">Mid-Range</option>
                <option value="luxury">Luxury</option>
              </select>
            </div>
          </div>
        </div>

        {/* Preferences */}
        <div className="filter-section">
          <h4>🎯 Special Preferences</h4>
          <div className="filter-checkboxes">
            <label className="checkbox-label">
              <input
                type="checkbox"
                name="englishFriendly"
                checked={filters.englishFriendly}
                onChange={handleInputChange}
              />
              <span>English Friendly</span>
            </label>

            <label className="checkbox-label">
              <input
                type="checkbox"
                name="soloFemaleSafe"
                checked={filters.soloFemaleSafe}
                onChange={handleInputChange}
              />
              <span>Safe for Solo Female Travelers</span>
            </label>

            <label className="checkbox-label">
              <input
                type="checkbox"
                name="familyFriendly"
                checked={filters.familyFriendly}
                onChange={handleInputChange}
              />
              <span>Family Friendly</span>
            </label>
          </div>
        </div>
      </div>

      {error && <div className="error-message">❌ {error}</div>}

      <div className="filter-actions">
        <button
          className="search-btn"
          onClick={handleSearch}
          disabled={loading}
        >
          {loading ? '🔍 Searching...' : '🔍 Search Hotels'}
        </button>

        <button
          className="reset-btn"
          onClick={handleReset}
          disabled={loading}
        >
          ↺ Reset
        </button>
      </div>
    </div>
  );
}
