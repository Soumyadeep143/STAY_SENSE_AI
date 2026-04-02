# infra/docker/frontend.Dockerfile

FROM node:18

WORKDIR /app

COPY frontend/ ./frontend/

RUN cd frontend && npm install && npm run build

CMD ["npm", "run", "preview"]