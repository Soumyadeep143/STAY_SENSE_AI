import { useState } from 'react';
import { travelAPI } from '../services/api';

export default function HotelComparison({ hotels = [] }) {
  const [selectedHotels, setSelectedHotels] = useState([]);
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleCheckboxChange = (hotelName) => {
    setSelectedHotels(prev => {
      if (prev.includes(hotelName)) {
        return prev.filter(h => h !== hotelName);
      } else {
        return [...prev, hotelName];
      }
    });
  };

  const handleCompare = async () => {
    if (selectedHotels.length < 2) {
      setError('Please select at least 2 hotels to compare');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const data = await travelAPI.compareHotels(selectedHotels);
      setComparison(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="hotel-comparison">
      <h3>🏨 Compare Hotels</h3>

      {hotels.length > 0 && (
        <>
          <div className="hotel-selection">
            <p className="section-label">Select hotels to compare (minimum 2)</p>
            <div className="hotel-checkboxes">
              {hotels.map(hotel => (
                <label key={hotel.hotel_name} className="hotel-checkbox">
                  <input
                    type="checkbox"
                    checked={selectedHotels.includes(hotel.hotel_name)}
                    onChange={() => handleCheckboxChange(hotel.hotel_name)}
                  />
                  <span>{hotel.hotel_name}</span>
                </label>
              ))}
            </div>

            <button
              className="compare-btn"
              onClick={handleCompare}
              disabled={loading || selectedHotels.length < 2}
            >
              {loading ? 'Comparing...' : `Compare ${selectedHotels.length} Hotels`}
            </button>
          </div>

          {error && <div className="error-message">❌ {error}</div>}

          {comparison && (
            <div className="comparison-results">
              <h4>Comparison Results</h4>
              <div className="comparison-table">
                <table>
                  <thead>
                    <tr>
                      <th>Hotel</th>
                      <th>Price</th>
                      <th>Rating</th>
                      <th>Amenities</th>
                      <th>Safety</th>
                    </tr>
                  </thead>
                  <tbody>
                    {comparison.comparison?.map(hotel => {
                      const amenitiesText = typeof hotel.amenities === 'string' 
                        ? hotel.amenities 
                        : Array.isArray(hotel.amenities) 
                        ? hotel.amenities.join(', ')
                        : 'N/A';
                      return (
                        <tr key={hotel.hotel_name}>
                          <td><strong>{hotel.hotel_name}</strong></td>
                          <td>${hotel.price_usd}</td>
                          <td>⭐ {hotel.rating}</td>
                          <td>{amenitiesText}</td>
                          <td>{hotel.safety_score || 'N/A'}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {comparison.comparison_metrics && (
                <div className="comparison-insights">
                  <h5>📊 Comparison Insights</h5>
                  <div className="insights-grid">
                    {comparison.comparison_metrics.price_range && (
                      <div className="insight">
                        <strong>Price Range:</strong> {comparison.comparison_metrics.price_range}
                      </div>
                    )}
                    {comparison.comparison_metrics.avg_rating && (
                      <div className="insight">
                        <strong>Average Rating:</strong> ⭐ {comparison.comparison_metrics.avg_rating}
                      </div>
                    )}
                    {comparison.comparison_metrics.best_for_families && (
                      <div className="insight">
                        <strong>Best for Families:</strong> {comparison.comparison_metrics.best_for_families}
                      </div>
                    )}
                    {comparison.comparison_metrics.best_value && (
                      <div className="insight">
                        <strong>Best Value:</strong> {comparison.comparison_metrics.best_value}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
        </>
      )}

      {hotels.length === 0 && (
        <p className="empty-message">🔍 No hotels available to compare</p>
      )}
    </div>
  );
}
