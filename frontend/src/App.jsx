import { useState, useEffect } from 'react';
import { useSearch } from "./hooks/useSearch";
import AdvancedSearch from "./components/AdvancedSearch";
import ResultCard from "./components/ResultCard";
import BehaviorTag from "./components/BehaviorTag";
import LanguageBadge from "./components/LanguageBadge";
import SafetyIndicator from "./components/SafetyIndicator";
import HotelMap from "./components/HotelMap";
import SystemStats from "./components/SystemStats";
import LocationBrowser from "./components/LocationBrowser";
import CityRecommendations from "./components/CityRecommendations";
import AreaDetails from "./components/AreaDetails";
import HotelComparison from "./components/HotelComparison";
import AdvancedFilters from "./components/AdvancedFilters";
import { travelAPI } from "./services/api";

function App() {
  const [activeTab, setActiveTab] = useState('search');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [agentThinking, setAgentThinking] = useState('');
  const [apiHealth, setApiHealth] = useState(false);
  
  // Location browse state
  const [selectedLocation, setSelectedLocation] = useState(null);
  const [selectedCity, setSelectedCity] = useState(null);
  
  // Advanced search results
  const [searchResults, setSearchResults] = useState(null);

  // Check API health on mount
  useEffect(() => {
    const checkHealth = async () => {
      try {
        await travelAPI.health();
        setApiHealth(true);
      } catch (err) {
        console.warn('API not available:', err);
        setApiHealth(false);
      }
    };
    checkHealth();
  }, []);

  const handleSearch = async (payload) => {
    setLoading(true);
    setError(null);
    setAgentThinking('🤖 Activating AI Agents...');
    setActiveTab('search');
    
    try {
      const response = await travelAPI.analyze(payload.query, payload.parameters);
      setResult(response);
      setAgentThinking('');
    } catch (err) {
      setError(err.message || 'Search failed. Please try again.');
      setAgentThinking('');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleLocationSelect = (location) => {
    setSelectedLocation(location);
    setSelectedCity(location);
    setActiveTab('city');
  };

  const handleAdvancedSearch = (results) => {
    setSearchResults(results);
    setActiveTab('results');
  };

  const renderTabContent = () => {
    switch (activeTab) {
      case 'search':
        return (
          <>
            <AdvancedSearch onSearch={handleSearch} loading={loading} />
            {result && (
              <section className="results">
                <div className="agent-metadata">
                  <p className="agent-badge">
                    🤖 Powered by: Planner Agent + Behavior Agent + Vector DB (FAISS)
                  </p>
                </div>

                <div className="summary-panel">
                  <div className="panel-card primary">
                    <h2>🎯 Recommendation Insight</h2>
                    <p>{result.data?.insight || result.insight || "Analyzing your travel preferences..."}</p>
                  </div>

                  <div className="panel-card">
                    <h2>✅ Verdict</h2>
                    <p>{result.data?.verdict || result.verdict || "Based on your criteria and priorities..."}</p>
                  </div>

                  <div className="panel-card">
                    <h2>📍 Location & Local Context</h2>
                    <div className="context-grid">
                      <div className="context-item">
                        <strong>Area:</strong> {result.data?.area || result.area || 'N/A'}
                      </div>
                      <div className="context-item">
                        <BehaviorTag persona={result.data?.persona || result.persona || "general"} />
                      </div>
                      <div className="context-item">
                        <LanguageBadge languages={result.data?.details?.language || result.languages || ["English"]} />
                      </div>
                      <div className="context-item">
                        <SafetyIndicator
                          safety={result.data?.details?.safety?.safety_score || result.safety_score}
                          crimeRate={result.data?.details?.safety?.crime_rate || result.crime_rate}
                        />
                      </div>
                    </div>
                  </div>
                </div>

                {(result.data?.top_stays || result.hotels)?.length > 0 && (
                  <div className="map-and-cards-wrapper">
                    <div className="map-section">
                      <HotelMap 
                        hotels={result.data?.top_stays || result.hotels || []} 
                        location={result.data?.area || result.area}
                      />
                    </div>

                    <div className="cards-grid">
                      {(result.data?.top_stays || result.hotels || []).map((stay, idx) => (
                        <ResultCard key={stay.hotel_name || stay.hotel || idx} stay={stay} />
                      ))}
                    </div>

                    {(result.data?.top_stays || result.hotels)?.length > 1 && (
                      <HotelComparison hotels={result.data?.top_stays || result.hotels} />
                    )}
                  </div>
                )}
              </section>
            )}
          </>
        );

      case 'browse':
        return (
          <div className="tab-content">
            <SystemStats />
            <LocationBrowser onSelectLocation={handleLocationSelect} />
          </div>
        );

      case 'advanced':
        return (
          <div className="tab-content">
            <AdvancedFilters onResults={handleAdvancedSearch} />
            
            {searchResults && (
              <div className="search-results-section">
                <h3>🔍 Search Results</h3>
                {searchResults.hotels && searchResults.hotels.length > 0 ? (
                  <>
                    <p className="results-summary">Found {searchResults.total_results || searchResults.hotels.length} hotels</p>
                    <div className="results-grid">
                      {searchResults.hotels.map(hotel => (
                        <div key={hotel.hotel_name} className="result-card">
                          <h4>{hotel.hotel_name}</h4>
                          <p><strong>Location:</strong> {hotel.area || 'N/A'}, {hotel.city}</p>
                          <p><strong>Price:</strong> ${hotel.price_usd}</p>
                          <p><strong>Rating:</strong> ⭐ {hotel.rating}</p>
                          {hotel.amenities && <p><strong>Amenities:</strong> {hotel.amenities}</p>}
                        </div>
                      ))}
                    </div>

                    {searchResults.hotels.length > 1 && (
                      <HotelComparison hotels={searchResults.hotels} />
                    )}
                  </>
                ) : (
                  <div className="no-results-section">
                    <p>❌ No hotels found matching your criteria</p>
                    <div className="suggestions">
                      <h4>💡 Tips to find hotels:</h4>
                      <ul>
                        <li>Try adjusting your price range (many hotels are $30-$100/night)</li>
                        <li>Remove some filters - try searching just by country/city first</li>
                        <li>Check the Browse tab to see available locations</li>
                        <li>Uncheck optional filters (English Friendly, Solo Female Safe) to broaden search</li>
                        <li>Available countries: Thailand, Singapore, France, Germany, US, Japan, UAE, Australia, Vietnam, Cambodia, Malaysia, Indonesia, S. Korea, India, Mexico</li>
                      </ul>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        );

      case 'city':
        return (
          <div className="tab-content">
            {selectedCity ? (
              <>
                <CityRecommendations country={selectedCity.country} city={selectedCity.city} />
                {selectedCity.area && (
                  <AreaDetails country={selectedCity.country} city={selectedCity.city} area={selectedCity.area} />
                )}
              </>
            ) : (
              <p>📍 Select a location from the Browse tab</p>
            )}
          </div>
        );

      case 'results':
      default:
        return null;
    }
  };

  return (
    <div className="app-shell">
      <header className="hero">
        <div className="hero-content">
          <span className="eyebrow">🌍 StaySense AI</span>
          <h1>Intelligent Travel Stays, Anywhere.</h1>
          <p>✨ Multi-Source RAG + Agentic AI → Hotel Recommendations with Safety, Behavior & Language Insights</p>
        </div>

        {!apiHealth && (
          <div className="api-warning">
            ⚠️ Backend API not available. Make sure the server is running on http://localhost:8000
          </div>
        )}
      </header>

      <nav className="tab-navigation">
        <button 
          className={`tab-button ${activeTab === 'search' ? 'active' : ''}`}
          onClick={() => setActiveTab('search')}
        >
          🔍 Search
        </button>
        <button 
          className={`tab-button ${activeTab === 'advanced' ? 'active' : ''}`}
          onClick={() => setActiveTab('advanced')}
        >
          ⚙️ Advanced Search
        </button>
        <button 
          className={`tab-button ${activeTab === 'browse' ? 'active' : ''}`}
          onClick={() => setActiveTab('browse')}
        >
          🗺️ Browse
        </button>
        <button 
          className={`tab-button ${activeTab === 'city' ? 'active' : ''}`}
          onClick={() => setActiveTab('city')}
        >
          🏙️ City Details
        </button>
      </nav>

      <main className="container">
        {agentThinking && <div className="toast info">{agentThinking}</div>}
        {error && <div className="toast error">❌ {error}</div>}

        {renderTabContent()}

        {!result && !searchResults && activeTab === 'search' && (
          <section className="info-section">
            <h2>💡 How It Works</h2>
            <div className="features-grid">
              <div className="feature">
                <span className="icon">🧠</span>
                <h3>Planner Agent</h3>
                <p>Understands your travel intent and dynamically selects data sources</p>
              </div>
              <div className="feature">
                <span className="icon">👥</span>
                <h3>Behavior Agent</h3>
                <p>Analyzes human behavior patterns and traveler compatibility</p>
              </div>
              <div className="feature">
                <span className="icon">🔍</span>
                <h3>Vector Search (FAISS)</h3>
                <p>Semantic search across 400+ hotels using embeddings</p>
              </div>
              <div className="feature">
                <span className="icon">🛡️</span>
                <h3>Safety Intelligence</h3>
                <p>Crime rates, night safety, female traveler ratings</p>
              </div>
              <div className="feature">
                <span className="icon">🗣️</span>
                <h3>Language Support</h3>
                <p>Identifies communication barriers in each location</p>
              </div>
              <div className="feature">
                <span className="icon">🌏</span>
                <h3>Global Coverage</h3>
                <p>50+ countries with comprehensive local context</p>
              </div>
            </div>
          </section>
        )}
      </main>

      <footer className="footer">
        <p>🚀 StaySense AI - Multi-Source RAG with Agentic Intelligence | Built with LangChain + Google Gemini + FAISS Vector DB | All 16 API Endpoints Integrated</p>
      </footer>
    </div>
  );
}

export default App;
