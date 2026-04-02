export default function SearchBar({ query, location, setQuery, setLocation, onSearch, loading }) {
  return (
    <div className="search-bar">
      <div className="field-group">
        <label htmlFor="query">Travel request</label>
        <input
          id="query"
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="e.g. safe stay for duo families in New York"
        />
      </div>
      <div className="field-group">
        <label htmlFor="location">Location (optional)</label>
        <input
          id="location"
          type="text"
          value={location}
          onChange={(e) => setLocation(e.target.value)}
          placeholder="e.g. Gangnam, Seoul"
        />
      </div>
      <button onClick={onSearch} disabled={loading}>
        {loading ? "Searching..." : "Search"}
      </button>
    </div>
  );
}
