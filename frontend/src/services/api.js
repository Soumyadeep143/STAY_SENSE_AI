import axios from 'axios';

const API_BASE_URL =
    import.meta.env.VITE_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
    baseURL: API_BASE_URL,
    timeout: 60000,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Request interceptor
apiClient.interceptors.request.use(
    (config) => {
        console.log(`📤 API Request: ${config.method.toUpperCase()} ${config.url}`);
        return config;
    },
    (error) => Promise.reject(error)
);

// Response interceptor
apiClient.interceptors.response.use(
    (response) => {
        console.log(`📥 API Response: ${response.status}`, response.data);
        return response;
    },
    (error) => {
        console.error('❌ API Error:', error.response?.data || error.message);
        return Promise.reject(error);
    }
);

export const travelAPI = {
    // ================= SYSTEM ENDPOINTS =================

    // GET / - Root endpoint
    root: async() => {
        try {
            const response = await apiClient.get('/');
            return response.data;
        } catch (error) {
            throw {
                message: 'Failed to connect to system',
                error: error.response?.data || error.message,
            };
        }
    },

    // GET /health - Health check
    health: async() => {
        try {
            const response = await apiClient.get('/health');
            return response.data;
        } catch (error) {
            throw {
                message: 'API health check failed',
                error: error.response?.data || error.message,
            };
        }
    },

    // ================= AGENT ENDPOINTS =================

    // GET /api/v1/agents/status - Agent system status
    agentStatus: async() => {
        try {
            const response = await apiClient.get('/api/v1/agents/status');
            return response.data;
        } catch (error) {
            throw {
                message: 'Failed to get agent status',
                error: error.response?.data || error.message,
            };
        }
    },

    // POST /api/v1/agents/query - Query agents naturally
    query: async(query, persona = 'solo', useBehavior = false) => {
        try {
            const response = await apiClient.post('/api/v1/agents/query', null, {
                params: {
                    query,
                    persona,
                    use_behavior: useBehavior,
                },
            });
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Query failed',
                error: error.response?.data || error.message,
            };
        }
    },

    // POST /api/v1/agents/planner/analyze - Planner Agent analysis
    plannerAnalyze: async(query, persona = 'solo', budget = 'medium', country = null, city = null, area = null) => {
        try {
            const response = await apiClient.post('/api/v1/agents/planner/analyze', {
                query,
                persona,
                budget,
                country,
                city,
                area,
            });
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Planner analysis failed',
                error: error.response?.data || error.message,
            };
        }
    },

    // POST /api/v1/agents/behavior/analyze - Behavior Agent analysis
    behaviorAnalyze: async(location, persona = 'solo', hotel = null) => {
        try {
            const response = await apiClient.post('/api/v1/agents/behavior/analyze', {
                location,
                hotel,
                persona,
            });
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Behavior analysis failed',
                error: error.response?.data || error.message,
            };
        }
    },

    // POST /api/v1/agents/recommendations/advanced - Advanced recommendations
    advancedRecommendations: async(query, persona = 'solo', budget = 'medium', options = {}) => {
        try {
            const response = await apiClient.post('/api/v1/agents/recommendations/advanced', {
                query,
                persona,
                budget,
                priority_safety: options.prioritySafety || false,
                priority_language: options.priorityLanguage || false,
                required_amenities: options.requiredAmenities || [],
                country: options.country || null,
                city: options.city || null,
                area: options.area || null,
            });
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Advanced recommendations failed',
                error: error.response?.data || error.message,
            };
        }
    },

    // ================= TRAVEL ENDPOINTS =================

    // GET /api/v1/travel/stats - System statistics
    stats: async() => {
        try {
            const response = await apiClient.get('/api/v1/travel/stats');
            return response.data;
        } catch (error) {
            throw {
                message: 'Failed to fetch system statistics',
                error: error.response?.data || error.message,
            };
        }
    },

    // POST /api/v1/travel/search/advanced - Advanced search
    searchAdvanced: async(filters = {}) => {
        try {
            const response = await apiClient.post('/api/v1/travel/search/advanced', {
                country: filters.country || null,
                city: filters.city || null,
                area: filters.area || null,
                min_price: filters.minPrice || null,
                max_price: filters.maxPrice || null,
                min_rating: filters.minRating || null,
                room_type: filters.roomType || null,
                english_friendly: filters.englishFriendly || false,
                solo_female_safe: filters.soloFemaleSafe || false,
                family_friendly: filters.familyFriendly || false,
            });
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Advanced search failed',
                error: error.response?.data || error.message,
            };
        }
    },

    // POST /api/v1/travel/analyze - Travel query analysis
    analyze: async(query, parameters = {}) => {
        try {
            const response = await apiClient.post('/api/v1/travel/analyze', {
                query,
                parameters,
            });
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Analysis failed',
                error: error.response?.data || error.message,
            };
        }
    },

    // GET /api/v1/travel/recommendations/{country}/{city} - City recommendations
    cityRecommendations: async(country, city, filters = {}) => {
        try {
            const params = new URLSearchParams();
            if (filters.minPrice) params.append('min_price', filters.minPrice);
            if (filters.maxPrice) params.append('max_price', filters.maxPrice);
            if (filters.soloFemale) params.append('solo_female', filters.soloFemale);
            if (filters.family) params.append('family', filters.family);

            const response = await apiClient.get(
                `/api/v1/travel/recommendations/${country}/${city}`, { params: Object.fromEntries(params) }
            );
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Failed to fetch city recommendations',
                error: error.response?.data || error.message,
            };
        }
    },

    // GET /api/v1/travel/area/{country}/{city}/{area} - Area details
    areaDetails: async(country, city, area) => {
        try {
            const response = await apiClient.get(
                `/api/v1/travel/area/${country}/${city}/${area}`
            );
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Failed to fetch area details',
                error: error.response?.data || error.message,
            };
        }
    },

    // GET /api/v1/travel/locations/countries - List all countries
    getCountries: async() => {
        try {
            const response = await apiClient.get('/api/v1/travel/locations/countries');
            return response.data;
        } catch (error) {
            throw {
                message: 'Failed to fetch countries',
                error: error.response?.data || error.message,
            };
        }
    },

    // GET /api/v1/travel/locations/cities - List all cities
    getCities: async(country = null) => {
        try {
            const params = country ? { country } : {};
            const response = await apiClient.get('/api/v1/travel/locations/cities', { params });
            return response.data;
        } catch (error) {
            throw {
                message: 'Failed to fetch cities',
                error: error.response?.data || error.message,
            };
        }
    },

    // GET /api/v1/travel/locations/areas - List all areas
    getAreas: async(country = null, city = null) => {
        try {
            const params = {};
            if (country) params.country = country;
            if (city) params.city = city;
            const response = await apiClient.get('/api/v1/travel/locations/areas', { params });
            return response.data;
        } catch (error) {
            throw {
                message: 'Failed to fetch areas',
                error: error.response?.data || error.message,
            };
        }
    },

    // GET /api/v1/travel/hotels/comparison - Compare hotels
    compareHotels: async(hotelIds = []) => {
        try {
            const params = new URLSearchParams();
            hotelIds.forEach(id => params.append('hotel_ids', id));

            const response = await apiClient.get(
                '/api/v1/travel/hotels/comparison', { params: Object.fromEntries(params) }
            );
            return response.data;
        } catch (error) {
            throw {
                message: error.response?.data?.detail || 'Hotel comparison failed',
                error: error.response?.data || error.message,
            };
        }
    },
};

export async function analyzeQuery(query, location) {
    const response = await fetch("/api/v1/agents/planner/analyze", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ query, location, persona: "solo", budget: "medium" })
    });

    const payload = await response.json().catch(() => null);

    if (!response.ok) {
        throw new Error(
            payload?.detail || payload?.message || "Unable to fetch travel insights"
        );
    }

    return payload;
}

export default apiClient;