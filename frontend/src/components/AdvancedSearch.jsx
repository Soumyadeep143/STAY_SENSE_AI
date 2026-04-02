import { useState } from 'react';
import './advanced-search.css';

export default function AdvancedSearch({ onSearch, loading }) {
  const [searchParams, setSearchParams] = useState({
    query: '',
    city: '',
    country: '',
    area: '',
    travelType: 'family', // family, solo, solo_female, business, backpacker
    budget: 'medium', // budget, medium, luxury
    safetyPriority: 5,
    behaviorAnalysis: true,
    languagePreference: '',
  });

  const countries = [
    'Thailand', 'Singapore', 'France', 'Germany', 'United States',
    'Japan', 'United Arab Emirates', 'Australia', 'Vietnam', 'Cambodia',
    'Malaysia', 'Indonesia', 'South Korea', 'India', 'Mexico',
  ];

  const cityMap = {
    'Thailand': ['Bangkok', 'Chiang Mai', 'Phuket', 'Pattaya'],
    'Singapore': ['Singapore'],
    'France': ['Paris', 'Lyon', 'Marseille', 'Nice'],
    'Germany': ['Berlin', 'Munich', 'Hamburg', 'Frankfurt'],
    'United States': ['New York', 'Los Angeles', 'Chicago', 'Miami', 'San Francisco'],
    'Japan': ['Tokyo', 'Osaka', 'Kyoto', 'Yokohama'],
    'United Arab Emirates': ['Dubai', 'Abu Dhabi'],
    'Australia': ['Sydney', 'Melbourne', 'Brisbane', 'Gold Coast'],
    'Vietnam': ['Hanoi', 'Ho Chi Minh City', 'Da Nang'],
    'Cambodia': ['Phnom Penh', 'Siem Reap'],
    'Malaysia': ['Kuala Lumpur', 'Penang', 'Johor Bahru'],
    'Indonesia': ['Jakarta', 'Bali', 'Surabaya'],
    'South Korea': ['Seoul', 'Busan', 'Gangnam'],
    'India': ['Mumbai', 'Delhi', 'Bangalore', 'Goa'],
    'Mexico': ['Mexico City', 'Cancun', 'Playa del Carmen'],
  };

  const areaMap = {
    'Bangkok': ['Silom', 'Sukhumvit', 'Bangkapi', 'Dusit', 'Samphanthawong'],
    'Paris': ['Marais', 'Latin Quarter', 'Champs Élysées', 'Montmartre', 'Bastille'],
    'New York': ['Manhattan', 'Brooklyn', 'Queens', 'Williamsburg', 'Times Square'],
    'Tokyo': ['Shibuya', 'Shinjuku', 'Ginza', 'Asakusa', 'Harajuku'],
    'Dubai': ['Downtown', 'Marina', 'Jumeirah', 'DIFC', 'Emirates Hills'],
    'Sydney': ['CBD', 'Surry Hills', 'Darling Harbour', 'Bondi', 'North Sydney'],
  };

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setSearchParams(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    // Build comprehensive query
    const builtQuery = [
      searchParams.query,
      searchParams.city && `in ${searchParams.city}`,
      searchParams.area && `${searchParams.area} area`,
      searchParams.country && `(${searchParams.country})`,
      `${searchParams.travelType} traveler`,
      `${searchParams.budget} budget`,
    ].filter(Boolean).join(', ');

    const payload = {
      query: builtQuery,
      parameters: {
        city: searchParams.city,
        country: searchParams.country,
        area: searchParams.area,
        travel_type: searchParams.travelType,
        budget: searchParams.budget,
        safety_priority: searchParams.safetyPriority,
        behavior_analysis: searchParams.behaviorAnalysis,
        language_preference: searchParams.languagePreference,
      }
    };

    onSearch(payload);
  };

  const citiesForCountry = searchParams.country ? cityMap[searchParams.country] : [];
  const areasForCity = searchParams.city ? areaMap[searchParams.city] : [];

  return (
    <div className="advanced-search">
      <form onSubmit={handleSubmit}>
        <div className="search-section">
          <h3>What are you looking for?</h3>
          <textarea
            name="query"
            value={searchParams.query}
            onChange={handleChange}
            placeholder="e.g., Safe hotel with good English speakers, near metro, quiet neighborhood"
            rows="3"
          />
        </div>

        <div className="filter-grid">
          <div className="filter-group">
            <label>Country</label>
            <select
              name="country"
              value={searchParams.country}
              onChange={handleChange}
            >
              <option value="">Select Country...</option>
              {countries.map(c => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label>City</label>
            <select
              name="city"
              value={searchParams.city}
              onChange={handleChange}
              disabled={!searchParams.country}
            >
              <option value="">Select City...</option>
              {citiesForCountry.map(c => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label>Area/District</label>
            <select
              name="area"
              value={searchParams.area}
              onChange={handleChange}
              disabled={!searchParams.city}
            >
              <option value="">Select Area...</option>
              {areasForCity?.map(a => (
                <option key={a} value={a}>{a}</option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label>Traveler Type</label>{areasForCity?.map(a => (
              <option key={a} value={a}>{a}</option>
            ))}
            
            <select
              name="travelType"
              value={searchParams.travelType}
              onChange={handleChange}
            >
              <option value="family">Family</option>
              <option value="solo">Solo Traveler</option>
              <option value="solo_female">Solo Female</option>
              <option value="business">Business</option>
              <option value="backpacker">Backpacker</option>
            </select>
          </div>

          <div className="filter-group">
            <label>Budget</label>
            <select
              name="budget"
              value={searchParams.budget}
              onChange={handleChange}
            >
              <option value="budget">Budget ($12-$50/night)</option>
              <option value="medium">Medium ($50-$150/night)</option>
              <option value="luxury">Luxury ($150+/night)</option>
            </select>
          </div>

          <div className="filter-group">
            <label>Safety Priority (1-10)</label>
            <input
              type="range"
              name="safetyPriority"
              min="1"
              max="10"
              value={searchParams.safetyPriority}
              onChange={handleChange}
            />
            <span className="range-value">{searchParams.safetyPriority}</span>
          </div>
        </div>

        <div className="advanced-options">
          <div className="checkbox-group">
            <input
              type="checkbox"
              name="behaviorAnalysis"
              checked={searchParams.behaviorAnalysis}
              onChange={handleChange}
              id="behavior"
            />
            <label htmlFor="behavior">Enable Behavior Analysis</label>
          </div>

          <div className="filter-group">
            <label>Language Preference</label>
            <input
              type="text"
              name="languagePreference"
              value={searchParams.languagePreference}
              onChange={handleChange}
              placeholder="e.g., English, French, Spanish"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="search-button"
        >
          {loading ? '🔄 Searching with AI Agents...' : '🚀 Search with AI Agents'}
        </button>
      </form>

      <div className="info-box">
        <p>💡 Our AI agents analyze: hotel quality, safety metrics, local behavior patterns, language barriers, and traveler compatibility.</p>
      </div>
    </div>
  );
}
