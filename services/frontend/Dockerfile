# --- Étape 1 : compilation de l'application React ---
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# --- Étape 2 : Nginx sert React et redirige /api vers FastAPI ---
FROM nginx:1.27-alpine
# Adresse interne du service FastAPI dans le réseau Docker Compose.
ENV API_UPSTREAM=http://api:8000
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
