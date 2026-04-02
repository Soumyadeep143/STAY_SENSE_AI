# Google Maps Integration Setup Guide

## Overview
The StaySense AI frontend now features an interactive Google Map that displays hotel locations with real-time safety indicators. Hotels are color-coded based on their safety scores, making it easy to identify safe options at a glance.

## Features
- ✅ Interactive Google Map showing all hotels from search results
- ✅ Color-coded markers: Green (Very Safe) → Red (Unsafe)
- ✅ Safety score displayed on each marker
- ✅ Clickable info windows with hotel details
- ✅ Auto-zoom to fit all hotels in view
- ✅ Responsive design (works on mobile & desktop)
- ✅ Safety legend for quick reference

## Prerequisites
1. A Google Cloud account
2. A project with billing enabled

## Setup Steps

### 1. Create a Google Cloud Project & API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable these APIs:
   - Maps JavaScript API
   - Maps Embed API
   - (Optional) Places API for future enhancements

4. Go to **Credentials** → **Create Credentials** → **API Key**
5. Copy your API key

### 2. Restrict API Key (Recommended)
1. In Credentials, click on your API key
2. Go to **Application restrictions** → Select **HTTP referrers (web sites)**
3. Add:
   ```
   localhost:*
   localhost:5173
   your-domain.com/*
   ```
4. Go to **API restrictions** → Select only Maps and related APIs

### 3. Configure Environment Variables

#### For Development:
Create `.env` file in the frontend directory:
```env
VITE_GOOGLE_MAPS_API_KEY=your_api_key_here
```

#### For Production:
Set the environment variable in your hosting platform (Vercel, Netlify, etc.)

### 4. Install Dependencies

```bash
cd frontend
npm install
```

The `@googlemaps/js-api-loader` package has already been added to `package.json`.

### 5. Run Development Server

```bash
npm run dev
```

### 6. Test the Map Integration

1. Search for a hotel: e.g., "safe stay for family near MG Road"
2. Select a location: e.g., "Bangalore"
3. The map should load showing all hotels with color-coded markers

## Troubleshooting

### "Failed to load Google Maps" Error
- Check if Google Maps API key is set correctly in `.env`
- Verify API key has Maps JavaScript API enabled
- Check browser console for CORS errors
- Ensure API key restrictions allow your domain

### Markers Not Showing
- Verify hotels have valid location data
- Check browser console for JavaScript errors
- Ensure coordinates are within valid ranges

### Map Not Centered Correctly
- Edit `HotelMap.jsx` to add actual coordinates from your backend API
- Currently uses default coordinates for major Indian cities
- For production, pass hotel coordinates from backend

## Color Coding Reference

| Safety Score | Color  | Status      |
|--------------|--------|-------------|
| 8-10         | 🟢 Green | Very Safe   |
| 6-7          | 🔵 Blue  | Safe        |
| 4-5          | 🟠 Amber | Moderate    |
| 0-3          | 🔴 Red   | Unsafe      |

## API Integration Notes

### Current Implementation
- Uses estimated coordinates (offset from city center)
- Works with existing backend response format

### Future Enhancement
To use actual hotel coordinates:
1. Update backend to return `latitude` and `longitude` for each hotel
2. Modify `HotelMap.jsx` line where coordinates are generated:
   ```javascript
   const hotelLat = hotel.latitude || defaultCenter.lat;
   const hotelLng = hotel.longitude || defaultCenter.lng;
   ```

## Production Deployment Checklist

- [ ] Google Maps API key secured (environment variable only)
- [ ] API key restricted to your domain
- [ ] Only necessary APIs enabled
- [ ] Map loads and displays hotels correctly
- [ ] Safety markers display correct colors
- [ ] Info windows show correct hotel details
- [ ] Markers are clickable with hover effects
- [ ] Map is responsive on mobile devices
- [ ] No console errors in production

## Additional Resources

- [Google Maps API Documentation](https://developers.google.com/maps/documentation/javascript)
- [Advanced Markers Documentation](https://developers.google.com/maps/documentation/javascript/advanced-markers)
- [Maps Styling Guide](https://mapstyle.withgoogle.com/)

## Support

For issues or questions:
1. Check the browser console for error messages
2. Review Google Maps documentation
3. Verify API key permissions
4. Check network requests in DevTools
