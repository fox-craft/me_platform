# Stage 1: Install dependencies
FROM node:26-alpine AS dependencies
WORKDIR /app
COPY package*.json ./
# Cache the npm download cache across builds and retry flaky registry fetches
RUN --mount=type=cache,target=/root/.npm \
    npm ci --fetch-retries=5 --fetch-retry-mintimeout=20000 --fetch-retry-maxtimeout=120000

# Stage 2: Build the project
FROM node:26-alpine AS builder
WORKDIR /app

# Define Build Arguments for App
ARG NEXT_PUBLIC_API_URL

# Expose them to the Node build environment
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL

COPY . .
COPY --from=dependencies /app/node_modules ./node_modules
RUN npm run build

# Stage 3: Production Runtime Image
FROM node:26-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production

COPY --from=dependencies /app/node_modules ./node_modules
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY package.json ./

EXPOSE 3000

CMD ["npm", "start"]