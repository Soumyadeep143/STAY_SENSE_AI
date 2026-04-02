import { useEffect, useState } from 'react';
import { travelAPI } from '../services/api';

export default function AreaDetails({ country, city, area }) {
  const [details, setDetails] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!country || !city || !area) return;

    const fetchAreaDetails = async () => {
      try {
        setLoading(true);
        const data = await travelAPI.areaDetails(country, city, area);
        setDetails(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchAreaDetails();
  }, [country, city, area]);

  if (!country || !city || !area) {
    return <div className="area-details-placeholder">📍 Select an area to view details</div>;
  }

  if (loading) return <div className="loader">📍 Loading area details...</div>;
  if (error) return <div className="error">❌ {error}</div>;

  const location = details?.location;
  const safety = details?.safety_info;

  return (
    <div className="area-details">
      <h2>📍 {area}, {city}, {country}</h2>

      {safety && (
        <div className="safety-section">
          <h3>🔒 Safety Information</h3>
          <div className="safety-grid">
            <div className="safety-item">
              <span className="label">Crime Rate</span>
              <span className="value">{safety.crime_rate || 'N/A'}</span>
            </div>
            <div className="safety-item">
              <span className="label">Safety Score</span>
              <span className="value">⭐ {safety.safety_score || 'N/A'}</span>
            </div>
            <div className="safety-item">
              <span className="label">Night Safety</span>
              <span className="value">{safety.night_safety || 'N/A'}</span>
            </div>
            <div className="safety-item">
              <span className="label">Female Safety Rating</span>
              <span className="value">{safety.female_safety_rating || 'N/A'}</span>
            </div>
          </div>
        </div>
      )}

      {details?.hotels && details.hotels.length > 0 && (
        <div className="hotels-section">
          <h3>🏨 Hotels in {area}</h3>
          <div className="hotels-grid">
            {details.hotels.map(hotel => (
              <div key={hotel.hotel_name} className="hotel-card">
                <h4>{hotel.hotel_name}</h4>
                <div className="hotel-info">
                  <p><strong>Price:</strong> ${hotel.price_usd}</p>
                  <p><strong>Rating:</strong> ⭐ {hotel.rating}</p>
                  {hotel.amenities && (
                    <p><strong>Amenities:</strong> {hotel.amenities}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!details?.hotels || details.hotels.length === 0 && (
        <div className="empty-section">
          <p>📭 No hotels found in this area</p>
        </div>
      )}
    </div>
  );
}
