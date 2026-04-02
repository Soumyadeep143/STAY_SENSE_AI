import { formatCurrency } from "../utils/formatter";

export default function ResultCard({ stay }) {
  const hotelName = stay.hotel_name || stay.hotel || 'Unknown Hotel';
  const price = stay.price_usd || stay.price || 0;
  const rating = stay.rating || stay.score || 'N/A';
  const safety = stay.safety_score || stay.safety || 'N/A';
  const roomType = stay.room_type || '';
  const amenities = stay.amenities || '';

  return (
    <article className="result-card">
      <div className="card-header">
        <h3>{hotelName}</h3>
        <span className="rating">⭐ {rating}</span>
      </div>
      
      <div className="card-body">
        <div className="info-row">
          <span className="label">Price:</span>
          <span className="price">${price}/night</span>
        </div>
        
        <div className="info-row">
          <span className="label">Safety Score:</span>
          <span>{typeof safety === 'number' ? safety.toFixed(1) : safety}/10</span>
        </div>

        {roomType && (
          <div className="info-row">
            <span className="label">Room Type:</span>
            <span>{roomType}</span>
          </div>
        )}

        {amenities && (
          <div className="info-row">
            <span className="label">Amenities:</span>
            <span>{amenities}</span>
          </div>
        )}
      </div>
    </article>
  );
}
