#!/bin/bash
# Production Deployment Script for StaySense AI
# Sets up the complete system for production

set -e

echo "=================================="
echo "🚀 StaySense AI - Production Setup"
echo "=================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check prerequisites
echo -e "\n${YELLOW}📋 Checking prerequisites...${NC}"

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found${NC}"
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js not found${NC}"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo -e "${RED}⚠️  Docker not found (optional for containerization)${NC}"
fi

echo -e "${GREEN}✅ Prerequisites checked${NC}"

# Setup Backend
echo -e "\n${YELLOW}📦 Setting up Backend...${NC}"

cd backend

# Create virtual environment
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    echo -e "${GREEN}✅ Virtual environment created${NC}"
fi

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
echo -e "${GREEN}✅ Backend dependencies installed${NC}"

# Setup RAG pipeline
echo -e "\n${YELLOW}🔄 Setting up RAG Pipeline...${NC}"
python3 scripts/setup_rag_pipeline.py

# Collect static files (if needed)
if [ -d "static" ]; then
    echo -e "${YELLOW}📁 Collecting static files...${NC}"
fi

echo -e "${GREEN}✅ Backend setup complete${NC}"

# Setup Frontend
echo -e "\n${YELLOW}🎨 Setting up Frontend...${NC}"

cd ../frontend

# Install dependencies
npm install
echo -e "${GREEN}✅ Frontend dependencies installed${NC}"

# Build for production
npm run build
echo -e "${GREEN}✅ Frontend built${NC}"

# Return to root
cd ..

# Setup Database
echo -e "\n${YELLOW}🗄️  Setting up Database...${NC}"

# Create necessary directories
mkdir -p backend/data/raw
mkdir -p backend/data/processed
mkdir -p backend/data/embeddings
mkdir -p backend/logs

# Generate production environment file
echo -e "\n${YELLOW}⚙️  Configuring environment...${NC}"

if [ ! -f ".env.production.local" ]; then
    echo -e "${YELLOW}📝 Creating .env.production.local${NC}"
    cp .env.production .env.production.local
    echo -e "${YELLOW}⚠️  Update .env.production.local with your settings!${NC}"
fi

# Create systemd service files (optional)
echo -e "\n${YELLOW}🔧 Creating systemd services...${NC}"

# Backend service
cat > /tmp/staystay-backend.service << 'EOF'
[Unit]
Description=StaySense AI Backend
After=network.target redis.service

[Service]
Type=notify
User=staystay
WorkingDirectory=/opt/staystay-ai/backend
Environment="PATH=/opt/staystay-ai/backend/.venv/bin"
ExecStart=/opt/staystay-ai/backend/.venv/bin/gunicorn -w 4 -b 0.0.0.0:8000 app.main:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

echo -e "${GREEN}✅ Systemd services created (located in /tmp)${NC}"

# Create nginx configuration
echo -e "\n${YELLOW}🌐 Creating nginx configuration...${NC}"

cat > /tmp/staystay-nginx.conf << 'EOF'
upstream backend {
    server 127.0.0.1:8000;
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    
    server_name yourdomain.com www.yourdomain.com;
    
    ssl_certificate /etc/ssl/certs/your-cert.pem;
    ssl_certificate_key /etc/ssl/private/your-key.pem;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Root for frontend
    root /opt/staystay-ai/frontend/dist;
    
    # Frontend routes
    location / {
        try_files $uri $uri/ /index.html;
        expires 1h;
    }
    
    # API routes
    location /api/ {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # Caching
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}

# HTTP redirect
server {
    listen 80;
    listen [::]:80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}
EOF

echo -e "${GREEN}✅ Nginx configuration created (located in /tmp)${NC}"

# Docker setup
echo -e "\n${YELLOW}🐳 Creating Docker configuration...${NC}"

cat > docker-compose.prod.yml << 'EOF'
version: '3.8'

services:
  redis:
    image: redis:7-alpine
    container_name: staystay-redis
    restart: always
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  backend:
    build:
      context: .
      dockerfile: infra/docker/backend.Dockerfile
    container_name: staystay-backend
    restart: always
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
      - DEBUG=false
    depends_on:
      - redis
    volumes:
      - ./backend/data:/app/data
      - ./backend/logs:/app/logs

  frontend:
    build:
      context: .
      dockerfile: infra/docker/frontend.Dockerfile
    container_name: staystay-frontend
    restart: always
    ports:
      - "3000:80"

  nginx:
    image: nginx:alpine
    container_name: staystay-nginx
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./infra/nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - ./frontend/dist:/var/www/html:ro
      - /etc/ssl/certs:/etc/ssl/certs:ro
      - /etc/ssl/private:/etc/ssl/private:ro
    depends_on:
      - backend
      - frontend

volumes:
  redis_data:
    driver: local
EOF

echo -e "${GREEN}✅ Docker Compose production config created${NC}"

# Health check setup
echo -e "\n${YELLOW}❤️  Setting up health checks...${NC}"

mkdir -p scripts/health-checks

cat > scripts/health-checks/check.sh << 'EOF'
#!/bin/bash
# Health check script

BACKEND_HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/v1/travel/health)
FRONTEND_HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000)
REDIS_HEALTH=$(redis-cli ping 2>/dev/null || echo "FAIL")

if [ "$BACKEND_HEALTH" != "200" ] || [ "$FRONTEND_HEALTH" != "200" ] || [ "$REDIS_HEALTH" != "PONG" ]; then
    echo "❌ Health check failed"
    exit 1
else
    echo "✅ All services healthy"
    exit 0
fi
EOF

chmod +x scripts/health-checks/check.sh

echo -e "${GREEN}✅ Health checks configured${NC}"

# Summary
echo -e "\n${GREEN}=================================="
echo "✅ Production Setup Complete!"
echo "==================================${NC}\n"

echo -e "📋 ${YELLOW}Next Steps:${NC}"
echo "1. Update .env.production.local with your configuration"
echo "2. Set up your domain and SSL certificates"
echo "3. Configure nginx (copy from /tmp/staystay-nginx.conf)"
echo "4. Start services:"
echo "   - With Docker: docker-compose -f docker-compose.prod.yml up -d"
echo "   - Manually:"
echo "     cd backend && source .venv/bin/activate"
echo "     gunicorn -w 4 -b 0.0.0.0:8000 app.main:app"
echo "5. Test with: scripts/health-checks/check.sh"
echo ""
echo -e "📚 ${YELLOW}Documentation:${NC}"
echo "   - Backend: backend/QUICK_START_RAG.md"
echo "   - Architecture: backend/RAG_SYSTEM_ARCHITECTURE.md"
echo "   - API Docs: http://yourdomain.com/docs"
echo ""
