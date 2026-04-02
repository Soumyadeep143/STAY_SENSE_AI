import { useState } from "react";
import { analyzeQuery } from "../services/api";

export function useSearch() {
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSearch = async () => {
    if (!query.trim()) {
      setError("Please enter a travel query.");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const data = await analyzeQuery(query, location);
      setResult(data);
    } catch (err) {
      setError(err.message || "Search failed. Please try again.");
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return {
    query,
    location,
    result,
    loading,
    error,
    setQuery,
    setLocation,
    handleSearch
  };
}
