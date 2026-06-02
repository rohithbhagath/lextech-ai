# Build stage using Node
FROM node:20-alpine as build

WORKDIR /app

# Copy package config and lockfile if present
COPY package.json ./

# Install packages
RUN npm install

# Copy application files
COPY . .

# Build Vite application for production
RUN npm run build

# Serve stage using Nginx
FROM nginx:stable-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 3000

# Start Nginx
CMD ["nginx", "-g", "daemon off;"]
