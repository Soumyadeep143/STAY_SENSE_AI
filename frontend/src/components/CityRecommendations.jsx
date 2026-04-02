import { useEffect, useState } from 'react';
import { travelAPI } from '../services/api';

export default function CityRecommendations({ country, city }) {
  const [recommendations, setRecommendations] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filters, setFilters] = useState({
    minPrice: null,
    maxPrice: null,
    soloFemale: false,
    family: false,
  });

  useEffect(() => {
    if (!country || !city) return;

    const fetchRecommendations = async () => {
      try {
        setLoading(true);
        const data = await travelAPI.cityRecommendations(country, city, filters);
        setRecommendations(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchRecommendations();
  }, [country, city, filters]);

  if (!country || !city) {
    return <div className="city-recs-placeholder">🏙️ Select a city to view recommendations</div>;
  }

  if (loading) return <div className="loader">🏙️ Loading recommendations...</div>;
  if (error) return <div className="error">❌ {error}</div>;

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({
      ...prev,
      [key]: value,
    }));
  };

  return (
    <div className="city-recommendations">
      <h2>🏙️ Recommendations for {city}, {country}</h2>

      <div className="filter-section">
        <h3>Filter Results</h3>
        <div className="filters-grid">
          <div className="filter-group">
            <label>Min Price ($)</label>
            <input
              type="number"
              value={filters.minPrice || ''}
              onChange={(e) => handleFilterChange('minPrice', e.target.value ? parseInt(e.target.value) : null)}
              placeholder="0"
            />
          </div>

          <div className="filter-group">
            <label>Max Price ($)</label>
            <input
              type="number"
              value={filters.maxPrice || ''}
              onChange={(e) => handleFilterChange('maxPrice', e.target.value ? parseInt(e.target.value) : null)}
              placeholder="500"
            />
          </div>

          <div className="filter-group checkbox">
            <label>
              <input
                type="checkbox"
                checked={filters.soloFemale}
                onChange={(e) => handleFilterChange('soloFemale', e.target.checked)}
              />
              Solo Female Travelers
            </label>
          </div>

          <div className="filter-group checkbox">
            <label>
              <input
                type="checkbox"
                checked={filters.family}
                onChange={(e) => handleFilterChange('family', e.target.checked)}
              />
              Family Friendly
            </label>
          </div>
        </div>
      </div>

      {recommendations?.city_safety_overview && (
        <div className="safety-overview">
          <h3>🔒 City Safety Overview</h3>
          <div className="overview-grid">
            <div className="overview-item">
              <strong>Avg Safety Score:</strong> {recommendations.city_safety_overview.average_safety}
            </div>
            <div className="overview-item">
              <strong>Areas Covered:</strong> {recommendations.city_safety_overview.areas}
            </div>
          </div>
        </div>
      )}

      {recommendations?.hotels && recommendations.hotels.length > 0 && (
        <div className="hotels-section">
          <h3>🏨 Available Hotels ({recommendations.hotels_found || recommendations.hotels.length})</h3>
          <div className="hotels-list">
            {recommendations.hotels.map(hotel => (
              <div key={hotel.hotel_name} className="recommendation-card">
                <div className="card-header">
                  <h4>{hotel.hotel_name}</h4>
                  <span className="rating">⭐ {hotel.rating}</span>
                </div>

                <div className="card-body">
                  <div className="info-row">
                    <span className="label">Location:</span>
                    <span>{hotel.area}, {hotel.city}</span>
                  </div>

                  <div className="info-row">
                    <span className="label">Price:</span>
                    <span className="price">${hotel.price_usd}/night</span>
                  </div>

                  {hotel.amenities && (
                    <div className="info-row">
                      <span className="label">Amenities:</span>
                      <span>{Array.isArray(hotel.amenities) ? hotel.amenities.join(', ') : hotel.amenities}</span>
                    </div>
                  )}

                  {hotel.area_safety && (
                    <div className="info-row">
                      <span className="label">Area Safety:</span>
                      <span>🔒 {hotel.area_safety.safety_score || 'N/A'}</span>
                    </div>
                  )}

                  {hotel.reviews_count && (
                    <div className="info-row">
                      <span className="label">Reviews:</span>
                      <span>{hotel.reviews_count} reviews</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!recommendations?.hotels || recommendations.hotels.length === 0 && (
        <div className="empty-section">
          <p>📭 No hotels found matching your criteria</p>
        </div>
      )}
    </div>
  );
}
