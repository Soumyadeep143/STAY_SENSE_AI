import { useEffect, useState } from 'react';
import { travelAPI } from '../services/api';

export default function SystemStats() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await travelAPI.stats();
        setStats(data.data_stats);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
  }, []);

  if (loading) return <div className="stats-loader">📊 Loading system statistics...</div>;
  if (error) return <div className="stats-error">❌ {error}</div>;

  return (
    <div className="system-stats">
      <h3>📊 Travel Database Overview</h3>
      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-icon">🏨</span>
          <div className="stat-content">
            <strong>{stats?.hotels?.count || 0}</strong>
            <p>Hotels in Database</p>
          </div>
        </div>

        <div className="stat-card">
          <span className="stat-icon">⭐</span>
          <div className="stat-content">
            <strong>{stats?.reviews?.count || 0}</strong>
            <p>Guest Reviews</p>
          </div>
        </div>

        <div className="stat-card">
          <span className="stat-icon">🔒</span>
          <div className="stat-content">
            <strong>{stats?.safety?.count || 0}</strong>
            <p>Safety Records</p>
          </div>
        </div>

        <div className="stat-card">
          <span className="stat-icon">🌍</span>
          <div className="stat-content">
            <strong>{stats?.countries || 0}</strong>
            <p>Countries</p>
          </div>
        </div>

        <div className="stat-card">
          <span className="stat-icon">🏙️</span>
          <div className="stat-content">
            <strong>{stats?.cities || 0}</strong>
            <p>Cities</p>
          </div>
        </div>

        <div className="stat-card">
          <span className="stat-icon">📍</span>
          <div className="stat-content">
            <strong>{stats?.areas || 0}</strong>
            <p>Areas</p>
          </div>
        </div>
      </div>
    </div>
  );
}
