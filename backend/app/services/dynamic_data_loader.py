"""
Dynamic Data Loader Service
Auto-fetches and caches data from CSV files whenever they're updated
Provides real-time access to hotels, reviews, and safety data
"""

import csv
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from app.core.config import settings

logger = logging.getLogger(__name__)


class DynamicDataLoader:
    """Loads and caches data from CSV files with auto-refresh capability"""

    def __init__(self):
        """Initialize data loader with file paths and cache"""
        self.data_dir = Path(settings.DATA_RAW_DIR)
        self.hotels_file = self.data_dir / "hotels.csv"
        self.reviews_file = self.data_dir / "reviews.csv"
        self.safety_file = self.data_dir / "safety.csv"

        # Cache storage
        self.hotels_cache: Dict = {"data": [], "timestamp": None}
        self.reviews_cache: Dict = {"data": [], "timestamp": None}
        self.safety_cache: Dict = {"data": [], "timestamp": None}

        # Load initial data
        self._load_all_data()

    def _get_file_timestamp(self, filepath: Path) -> Optional[float]:
        """Get file modification timestamp"""
        try:
            return filepath.stat().st_mtime if filepath.exists() else None
        except Exception as e:
            logger.error(f"Error getting file timestamp for {filepath}: {e}")
            return None

    def _should_refresh(self, cache: Dict, filepath: Path) -> bool:
        """Check if cache needs refresh"""
        if not cache["data"]:
            return True
        
        current_mtime = self._get_file_timestamp(filepath)
        cached_mtime = cache.get("timestamp")
        
        return current_mtime and current_mtime != cached_mtime

    def _load_csv(self, filepath: Path) -> Tuple[List[Dict], float]:
        """Load CSV file and return data with timestamp"""
        try:
            data = []
            if filepath.exists():
                with open(filepath, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    data = [row for row in reader if row]
                logger.info(f"✓ Loaded {len(data)} records from {filepath.name}")
            else:
                logger.warning(f"⚠ CSV file not found: {filepath}")
            
            return data, self._get_file_timestamp(filepath)
        except Exception as e:
            logger.error(f"Error loading CSV {filepath}: {e}")
            return [], None

    def _load_all_data(self):
        """Load all CSV data into cache"""
        logger.info("Loading data from CSV files...")
        
        hotels_data, hotels_ts = self._load_csv(self.hotels_file)
        reviews_data, reviews_ts = self._load_csv(self.reviews_file)
        safety_data, safety_ts = self._load_csv(self.safety_file)

        self.hotels_cache = {"data": hotels_data, "timestamp": hotels_ts}
        self.reviews_cache = {"data": reviews_data, "timestamp": reviews_ts}
        self.safety_cache = {"data": safety_data, "timestamp": safety_ts}

        logger.info(f"""
Data Load Summary:
  Hotels:  {len(hotels_data)} records
  Reviews: {len(reviews_data)} records
  Safety:  {len(safety_data)} records
""")

    def refresh_if_needed(self):
        """Refresh data if CSV files have changed"""
        # Check each file and reload if changed
        if self._should_refresh(self.hotels_cache, self.hotels_file):
            data, ts = self._load_csv(self.hotels_file)
            self.hotels_cache = {"data": data, "timestamp": ts}
            logger.info(f"↻ Refreshed hotels data ({len(data)} records)")

        if self._should_refresh(self.reviews_cache, self.reviews_file):
            data, ts = self._load_csv(self.reviews_file)
            self.reviews_cache = {"data": data, "timestamp": ts}
            logger.info(f"↻ Refreshed reviews data ({len(data)} records)")

        if self._should_refresh(self.safety_cache, self.safety_file):
            data, ts = self._load_csv(self.safety_file)
            self.safety_cache = {"data": data, "timestamp": ts}
            logger.info(f"↻ Refreshed safety data ({len(data)} records)")

    def get_hotels(self, filters: Optional[Dict] = None) -> List[Dict]:
        """
        Get hotels with optional filtering

        Args:
            filters: Dict with keys: country, city, area, min_price, max_price, rating, etc

        Returns:
            Filtered list of hotels
        """
        self.refresh_if_needed()  # Auto-refresh before returning
        
        hotels = self.hotels_cache["data"]
        
        if not filters:
            return hotels

        # Apply filters
        filtered = hotels
        
        if filters.get("country"):
            filtered = [h for h in filtered if h.get("country", "").lower() == filters["country"].lower()]
        
        if filters.get("city"):
            filtered = [h for h in filtered if h.get("city", "").lower() == filters["city"].lower()]
        
        if filters.get("area"):
            filtered = [h for h in filtered if h.get("area", "").lower() == filters["area"].lower()]
        
        if filters.get("min_price"):
            try:
                min_price = float(filters["min_price"])
                filtered = [h for h in filtered if float(h.get("price_usd", 999)) >= min_price]
            except (ValueError, TypeError):
                pass
        
        if filters.get("max_price"):
            try:
                max_price = float(filters["max_price"])
                filtered = [h for h in filtered if float(h.get("price_usd", 0)) <= max_price]
            except (ValueError, TypeError):
                pass
        
        if filters.get("rating"):
            try:
                min_rating = float(filters["rating"])
                filtered = [h for h in filtered if float(h.get("rating", 0)) >= min_rating]
            except (ValueError, TypeError):
                pass

        if filters.get("room_type"):
            room_type = filters["room_type"].lower()
            filtered = [h for h in filtered if h.get("room_type", "").lower() == room_type]

        if filters.get("english_friendly"):
            english = str(filters["english_friendly"]).lower()
            filtered = [h for h in filtered if h.get("english_friendly", "").lower() in [english, "yes", "excellent"]]

        if filters.get("solo_female_safe"):
            safe = str(filters["solo_female_safe"]).lower() in ["true", "yes"]
            if safe:
                filtered = [h for h in filtered if h.get("solo_female_safe", "").lower() == "yes"]

        if filters.get("family_friendly"):
            family = str(filters["family_friendly"]).lower() in ["true", "yes"]
            if family:
                filtered = [h for h in filtered if h.get("family_friendly", "").lower() == "yes"]

        logger.info(f"Returned {len(filtered)}/{len(hotels)} hotels after filtering")
        return filtered

    def get_reviews(self, hotel_name: Optional[str] = None) -> List[Dict]:
        """Get reviews with optional hotel filtering"""
        self.refresh_if_needed()
        
        reviews = self.reviews_cache["data"]
        
        if hotel_name:
            reviews = [r for r in reviews if r.get("hotel_name", "").lower() == hotel_name.lower()]
        
        return reviews

    def get_safety_data(self, filters: Optional[Dict] = None) -> List[Dict]:
        """
        Get safety data with optional filtering

        Args:
            filters: Dict with keys: country, city, area

        Returns:
            Filtered safety records
        """
        self.refresh_if_needed()
        
        safety_data = self.safety_cache["data"]
        
        if not filters:
            return safety_data

        filtered = safety_data

        if filters.get("country"):
            filtered = [s for s in filtered if s.get("country", "").lower() == filters["country"].lower()]

        if filters.get("city"):
            filtered = [s for s in filtered if s.get("city", "").lower() == filters["city"].lower()]

        if filters.get("area"):
            filtered = [s for s in filtered if s.get("area", "").lower() == filters["area"].lower()]

        return filtered

    def get_unique_values(self, field: str) -> List[str]:
        """Get all unique values for a field across all hotels"""
        self.refresh_if_needed()
        
        hotels = self.hotels_cache["data"]
        values = {h.get(field, "").strip() for h in hotels if h.get(field)}
        return sorted(list(values))

    def get_hotels_by_area(self, country: str, city: str, area: str) -> List[Dict]:
        """Get all hotels for a specific area"""
        return self.get_hotels({
            "country": country,
            "city": city,
            "area": area
        })

    def get_area_safety_score(self, country: str, city: str, area: str) -> Optional[Dict]:
        """Get safety score and details for an area"""
        safety_records = self.get_safety_data({
            "country": country,
            "city": city,
            "area": area
        })
        
        if safety_records:
            return safety_records[0]  # Return first match
        return None

    def merge_hotel_with_context(self, hotel: Dict) -> Dict:
        """
        Merge hotel data with reviews and safety context

        Args:
            hotel: Hotel data dict

        Returns:
            Enhanced hotel dict with related reviews and safety info
        """
        hotel_copy = hotel.copy()
        
        # Get reviews for this hotel
        reviews = self.get_reviews(hotel_copy.get("hotel_name"))
        hotel_copy["reviews_count"] = len(reviews)
        if reviews:
            hotel_copy["review_summary"] = reviews[0]  # Include first review's full details

        # Get safety info for this area
        safety = self.get_area_safety_score(
            hotel_copy.get("country"),
            hotel_copy.get("city"),
            hotel_copy.get("area")
        )
        if safety:
            hotel_copy["area_safety"] = {
                "crime_rate": safety.get("crime_rate"),
                "safety_score": safety.get("safety_score"),
                "night_safety": safety.get("night_safety"),
                "female_safety_rating": safety.get("female_safety_rating"),
                "local_behavior": safety.get("local_behavior"),
                "warning_areas": safety.get("warning_areas")
            }

        return hotel_copy

    def get_csv_file_stats(self) -> Dict:
        """Get statistics about loaded CSV files"""
        self.refresh_if_needed()
        
        return {
            "hotels": {
                "count": len(self.hotels_cache["data"]),
                "last_updated": self.hotels_cache["timestamp"],
                "filepath": str(self.hotels_file)
            },
            "reviews": {
                "count": len(self.reviews_cache["data"]),
                "last_updated": self.reviews_cache["timestamp"],
                "filepath": str(self.reviews_file)
            },
            "safety": {
                "count": len(self.safety_cache["data"]),
                "last_updated": self.safety_cache["timestamp"],
                "filepath": str(self.safety_file)
            },
            "countries": len(set(h.get("country") for h in self.hotels_cache["data"])),
            "cities": len(set(h.get("city") for h in self.hotels_cache["data"])),
            "areas": len(set(h.get("area") for h in self.hotels_cache["data"]))
        }


# Singleton instance
_loader_instance: Optional[DynamicDataLoader] = None


def get_data_loader() -> DynamicDataLoader:
    """Get or create data loader singleton"""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = DynamicDataLoader()
    return _loader_instance
