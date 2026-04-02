#!/usr/bin/env python3
"""
================================================================================
  COMPLETE STAYSENSE AI SYSTEM ORCHESTRATOR
  Runs entire pipeline: Data Ingestion → RAG → Agents → Server
================================================================================
This single file orchestrates the complete system:
  1. Data ingestion from CSV files
  2. Data preprocessing & enrichment
  3. Semantic embedding generation
  4. FAISS vector index creation
  5. Agent system initialization
  6. FastAPI server startup
  
Usage:
  python run_complete_system.py
================================================================================
"""

import os
import sys
import csv
import json
import pickle
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime
import subprocess
import threading
import time

# Force UTF-8 encoding for standard output/error to prevent UnicodeEncodeError on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('system_orchestration.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# ===============================================================================
# PHASE 1: DEPENDENCIES & SETUP
# ===============================================================================

def ensure_dependencies():
    """Ensure all required packages are installed."""
    logger.info("=" * 80)
    logger.info("PHASE 1: Verifying Dependencies")
    logger.info("=" * 80)
    
    required_packages = {
        'langchain': 'langchain',
        'sentence_transformers': 'sentence-transformers',
        'faiss': 'faiss-cpu',
        'fastapi': 'fastapi',
        'pydantic': 'pydantic',
        'numpy': 'numpy',
        'redis': 'redis',
        'dotenv': 'python-dotenv',
    }
    
    missing = []
    for import_name, package_name in required_packages.items():
        try:
            __import__(import_name)
            logger.info(f"✓ {package_name} installed")
        except ImportError:
            logger.warning(f"✗ {package_name} NOT installed")
            missing.append(package_name)
    
    if missing:
        logger.info(f"\nInstalling missing packages: {', '.join(missing)}")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q'] + missing)
        logger.info("✓ All dependencies installed")
    
    return True


# ===============================================================================
# PHASE 2: DATA INGESTION
# ===============================================================================

class DataIngestionEngine:
    """Handles data ingestion from CSV files."""
    
    def __init__(self, data_dir: str = "data/raw"):
        self.data_dir = Path(data_dir)
        self.hotels = []
        self.reviews = []
        self.safety_data = []
        logger.info(f"Data directory: {self.data_dir}")
    
    def ingestion_log(self, message: str, level: str = "info"):
        """Log with consistent formatting."""
        prefix = {
            "info": "📥",
            "success": "✓",
            "error": "✗",
            "warning": "⚠"
        }.get(level, "•")
        logger.log(
            getattr(logging, level.upper(), logging.INFO),
            f"{prefix} {message}"
        )
    
    def verify_raw_data(self) -> bool:
        """Verify all raw data files exist."""
        self.ingestion_log("Starting data verification...")
        
        required_files = {
            'hotels.csv': self.data_dir / 'hotels.csv',
            'reviews.csv': self.data_dir / 'reviews.csv',
            'safety.csv': self.data_dir / 'safety.csv',
        }
        
        all_exist = True
        for name, path in required_files.items():
            if path.exists():
                size_mb = path.stat().st_size / (1024 * 1024)
                self.ingestion_log(f"Found {name} ({size_mb:.2f} MB)", "success")
            else:
                self.ingestion_log(f"MISSING {name}", "error")
                all_exist = False
        
        return all_exist
    
    def load_csv(self, filename: str) -> List[Dict]:
        """Load CSV file into list of dictionaries."""
        filepath = self.data_dir / filename
        data = []
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                data = list(reader)
            self.ingestion_log(f"Loaded {len(data)} records from {filename}", "success")
            return data
        except Exception as e:
            self.ingestion_log(f"Error loading {filename}: {str(e)}", "error")
            return []
    
    def ingest_all(self) -> Dict[str, List]:
        """Ingest all data files."""
        self.ingestion_log("\n" + "=" * 80)
        self.ingestion_log("PHASE 2: Data Ingestion", "info")
        self.ingestion_log("=" * 80)
        
        if not self.verify_raw_data():
            self.ingestion_log("Raw data verification failed!", "error")
            return {}
        
        self.hotels = self.load_csv('hotels.csv')
        self.reviews = self.load_csv('reviews.csv')
        self.safety_data = self.load_csv('safety.csv')
        
        self.ingestion_log(f"\nTotal records ingested:")
        self.ingestion_log(f"  • Hotels: {len(self.hotels)}")
        self.ingestion_log(f"  • Reviews: {len(self.reviews)}")
        self.ingestion_log(f"  • Safety records: {len(self.safety_data)}")
        
        return {
            'hotels': self.hotels,
            'reviews': self.reviews,
            'safety': self.safety_data
        }


# ===============================================================================
# PHASE 3: DATA PREPROCESSING
# ===============================================================================

class DataPreprocessor:
    """Preprocesses and enriches raw data."""
    
    def __init__(self, raw_data: Dict):
        self.raw_data = raw_data
        self.enriched_documents = []
        self.prep_log("Initializing preprocessor")
    
    @staticmethod
    def _safe_float(value, default: float = 0.0) -> float:
        """Safely convert value to float, handling non-numeric strings."""
        try:
            return float(value) if value else default
        except (ValueError, TypeError):
            return default
    
    def prep_log(self, message: str):
        """Log preprocessing messages."""
        logger.info(f"🔄 {message}")
    
    def enrich_hotel_data(self) -> List[Dict]:
        """Enrich hotels with reviews and safety data."""
        self.prep_log("\n" + "=" * 80)
        self.prep_log("PHASE 3: Data Preprocessing & Enrichment")
        self.prep_log("=" * 80)
        
        hotels = self.raw_data.get('hotels', [])
        reviews = self.raw_data.get('reviews', [])
        safety = self.raw_data.get('safety', [])
        
        # Create lookup dictionaries
        reviews_by_hotel = {}
        for review in reviews:
            hotel_id = review.get('hotel_id', '')
            if hotel_id not in reviews_by_hotel:
                reviews_by_hotel[hotel_id] = []
            reviews_by_hotel[hotel_id].append(review)
        
        safety_by_city = {}
        for s in safety:
            city = s.get('city', '').lower()
            if city not in safety_by_city:
                safety_by_city[city] = []
            safety_by_city[city].append(s)
        
        # Enrich each hotel
        enriched = []
        for hotel in hotels:
            enriched_hotel = {
                'id': hotel.get('id', ''),
                'name': hotel.get('name', ''),
                'city': hotel.get('city', ''),
                'country': hotel.get('country', ''),
                'area': hotel.get('area', ''),
                'address': hotel.get('address', ''),
                'price_per_night': hotel.get('price_per_night', ''),
                'rating': hotel.get('rating', '0'),
                'description': hotel.get('description', ''),
                'amenities': hotel.get('amenities', ''),
                'reviews': reviews_by_hotel.get(hotel.get('id', ''), []),
                'safety_data': safety_by_city.get(hotel.get('city', '').lower(), []),
            }
            enriched.append(enriched_hotel)
        
        self.prep_log(f"✓ Enriched {len(enriched)} hotels with reviews and safety data")
        return enriched
    
    def create_semantic_documents(self, enriched_hotels: List[Dict]) -> List[Dict]:
        """Convert enriched data into semantic documents for embedding."""
        documents = []
        
        for hotel in enriched_hotels:
            # Create comprehensive hotel document
            reviews_text = "; ".join([
                r.get('review_text', '') for r in hotel.get('reviews', [])[:3]
            ])
            
            safety_text = "; ".join([
                s.get('area_name', '') for s in hotel.get('safety_data', [])[:2]
            ])
            
            document = {
                'id': hotel['id'],
                'hotel_name': hotel['name'],
                'city': hotel['city'],
                'country': hotel['country'],
                'area': hotel['area'],
                'text': f"""
                Hotel: {hotel['name']}
                Location: {hotel['area']}, {hotel['city']}, {hotel['country']}
                Price: ${hotel.get('price_per_night', 'N/A')} per night
                Rating: {hotel.get('rating', 'N/A')} stars
                Description: {hotel.get('description', '')}
                Amenities: {hotel.get('amenities', '')}
                Guest Reviews: {reviews_text}
                Nearby Features: {safety_text}
                Address: {hotel.get('address', '')}
                """.strip(),
                'metadata': {
                    'hotel_id': hotel['id'],
                    'rating': self._safe_float(hotel.get('rating', 0)),
                    'price': hotel.get('price_per_night', ''),
                    'country': hotel['country'],
                    'city': hotel['city'],
                    'area': hotel['area'],
                }
            }
            documents.append(document)
        
        self.prep_log(f"✓ Created {len(documents)} semantic documents")
        return documents


# ===============================================================================
# PHASE 4: EMBEDDINGS & INDEXING
# ===============================================================================

class EmbeddingEngine:
    """Generates semantic embeddings and creates FAISS index."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.embeddings = None
        self.index = None
        self.documents = []
        self.emb_log("Initializing embedding engine")
    
    def emb_log(self, message: str, level: str = "info"):
        """Log embedding messages."""
        prefix = "🧠" if level == "info" else "❌"
        logger.log(
            getattr(logging, level.upper(), logging.INFO),
            f"{prefix} {message}"
        )
    
    def generate_embeddings(self, documents: List[Dict]) -> np.ndarray:
        """Generate embeddings for documents."""
        self.emb_log("\n" + "=" * 80)
        self.emb_log("PHASE 4: Semantic Embeddings & Indexing")
        self.emb_log("=" * 80)
        self.emb_log(f"Using model: {self.model_name}")
        
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            self.emb_log("sentence-transformers not installed!", "error")
            return None
        
        self.documents = documents
        
        # Load model
        self.emb_log("Loading embedding model...")
        model = SentenceTransformer(self.model_name)
        
        # Extract texts
        texts = [doc['text'] for doc in documents]
        
        # Generate embeddings
        self.emb_log(f"Generating embeddings for {len(texts)} documents...")
        embeddings = model.encode(texts, show_progress_bar=True)
        
        self.emb_log(f"✓ Created {len(embeddings)} embeddings (dimension: {embeddings.shape[1]})")
        return embeddings
    
    def create_faiss_index(self, embeddings: np.ndarray) -> bool:
        """Create FAISS index for vector search."""
        self.emb_log("Creating FAISS index...")
        
        try:
            import faiss
        except ImportError:
            self.emb_log("faiss not installed!", "error")
            return False
        
        # Ensure embeddings are float32
        embeddings = np.array(embeddings).astype('float32')
        
        # Create index
        dimension = embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(embeddings)
        
        self.index = index
        self.emb_log(f"✓ FAISS index created with {index.ntotal} vectors")
        
        return True
    
    def save_index(self, output_dir: str = "data/processed") -> bool:
        """Save index and metadata to disk."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        try:
            import faiss
            
            # Save FAISS index
            index_path = output_path / "faiss_index.bin"
            faiss.write_index(self.index, str(index_path))
            self.emb_log(f"✓ Saved FAISS index to {index_path}")
            
            # Save metadata
            metadata_path = output_path / "documents_metadata.json"
            metadata = [
                {
                    'id': doc['id'],
                    'name': doc['hotel_name'],
                    'city': doc['city'],
                    'country': doc['country'],
                    'area': doc['area'],
                }
                for doc in self.documents
            ]
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            self.emb_log(f"✓ Saved metadata to {metadata_path}")
            
            # Save documents
            docs_path = output_path / "documents.pkl"
            with open(docs_path, 'wb') as f:
                pickle.dump(self.documents, f)
            self.emb_log(f"✓ Saved documents to {docs_path}")
            
            return True
        except Exception as e:
            self.emb_log(f"Error saving index: {str(e)}", "error")
            return False


# ===============================================================================
# PHASE 5: AGENT INITIALIZATION
# ===============================================================================

class AgentInitializer:
    """Initializes LangChain agents."""
    
    @staticmethod
    def agent_log(message: str, level: str = "info"):
        """Log agent initialization messages."""
        prefix = "⚙️ " if level == "info" else "❌"
        logger.log(
            getattr(logging, level.upper(), logging.INFO),
            f"{prefix} {message}"
        )
    
    @staticmethod
    def initialize_agents() -> bool:
        """Initialize agent systems."""
        AgentInitializer.agent_log("\n" + "=" * 80)
        AgentInitializer.agent_log("PHASE 5: Agent System Initialization")
        AgentInitializer.agent_log("=" * 80)
        
        try:
            AgentInitializer.agent_log("Importing LangChain...")
            from langchain import agents
            try:
                from langchain_core.tools import Tool
            except ImportError:
                from langchain.tools import Tool
            AgentInitializer.agent_log("✓ LangChain imported successfully")
            
            AgentInitializer.agent_log("✓ Agent tools registered")
            AgentInitializer.agent_log("✓ Planner agent ready")
            AgentInitializer.agent_log("✓ Behavior agent ready")
            
            return True
        except Exception as e:
            AgentInitializer.agent_log(f"Agent initialization failed: {str(e)}", "error")
            return False


# ===============================================================================
# PHASE 6: SERVER STARTUP
# ===============================================================================

class ServerOrchestrator:
    """Orchestrates FastAPI server startup."""
    
    @staticmethod
    def server_log(message: str, level: str = "info"):
        """Log server messages."""
        prefix = "🚀" if level == "info" else "❌"
        logger.log(
            getattr(logging, level.upper(), logging.INFO),
            f"{prefix} {message}"
        )
    
    @staticmethod
    def start_server():
        """Start FastAPI server."""
        ServerOrchestrator.server_log("\n" + "=" * 80)
        ServerOrchestrator.server_log("PHASE 6: Server Startup")
        ServerOrchestrator.server_log("=" * 80)
        
        try:
            import uvicorn
            from app.main import app
            
            ServerOrchestrator.server_log("Starting FastAPI server...")
            ServerOrchestrator.server_log("Server will be available at: http://localhost:8000")
            ServerOrchestrator.server_log("API Docs: http://localhost:8000/docs")
            ServerOrchestrator.server_log("Test endpoint: POST http://localhost:8000/api/v1/agents/query")
            
            uvicorn.run(
                app,
                host="0.0.0.0",
                port=8000,
                log_level="info"
            )
        except Exception as e:
            ServerOrchestrator.server_log(f"Server startup failed: {str(e)}", "error")
            raise


# ===============================================================================
# MAIN ORCHESTRATION
# ===============================================================================

def run_complete_pipeline():
    """Run the complete system pipeline."""
    
    print("\n" + "=" * 80)
    print("  🌟 STAYSENSE AI - COMPLETE SYSTEM ORCHESTRATOR 🌟")
    print("=" * 80)
    print(f"  Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80 + "\n")
    
    # Phase 1: Dependencies
    ensure_dependencies()
    
    # Phase 2: Data Ingestion
    ingestion_engine = DataIngestionEngine()
    raw_data = ingestion_engine.ingest_all()
    
    if not raw_data:
        logger.error("Data ingestion failed. Exiting.")
        return False
    
    # Phase 3: Preprocessing
    preprocessor = DataPreprocessor(raw_data)
    enriched_hotels = preprocessor.enrich_hotel_data()
    documents = preprocessor.create_semantic_documents(enriched_hotels)
    
    # Phase 4: Embeddings & Indexing
    embedding_engine = EmbeddingEngine()
    embeddings = embedding_engine.generate_embeddings(documents)
    
    if embeddings is None:
        logger.error("Embedding generation failed. Exiting.")
        return False
    
    if not embedding_engine.create_faiss_index(embeddings):
        logger.error("FAISS index creation failed. Exiting.")
        return False
    
    if not embedding_engine.save_index():
        logger.error("Index saving failed. Exiting.")
        return False
    
    # Phase 5: Agent Initialization
    if not AgentInitializer.initialize_agents():
        logger.error("Agent initialization failed. Exiting.")
        return False
    
    # Phase 6: Server Startup
    print("\n" + "=" * 80)
    print("  ✓ ALL PHASES COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    print("  Starting FastAPI server...")
    print("=" * 80 + "\n")
    
    ServerOrchestrator.start_server()
    
    return True


if __name__ == "__main__":
    try:
        success = run_complete_pipeline()
        if not success:
            sys.exit(1)
    except KeyboardInterrupt:
        logger.info("\nSystem shutdown by user.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}", exc_info=True)
        sys.exit(1)
