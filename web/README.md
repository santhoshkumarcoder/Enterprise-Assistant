# Enterprise Assistant — frontend

Next.js UI for the Enterprise Multi-Agent Assistant: a chat screen (streamed
answers, citations, SQL/chart viewers, clarification prompts) and an "office"
screen that visualizes the Supervisor/agent workflow live, in both 2D and 3D
(`@react-three/fiber`).

This is the frontend half only. The FastAPI backend lives at the repo root —
see the root [`README.md`](../README.md) for how to run it, including the
`API_TOKENS` and `CORS_ALLOW_ORIGINS` settings this app depends on.

## Prerequisites

- Node.js 20+
- The backend running locally (see root README's "Local dev setup" section)

## Setup

    npm install
    copy .env.example .env.local    # Windows (cp on macOS / Linux)
    npm run dev

Open [http://localhost:3000](http://localhost:3000). The app starts on a login
screen asking for a bearer token — use one of the tokens configured in the
backend's `API_TOKENS` (e.g. `tok_alice`).

### Environment variables (`.env.local`)

    NEXT_PUBLIC_API_BASE_URL   Base URL of the FastAPI backend (default: http://localhost:8000)

## Scripts

    npm run dev          Start the dev server (Turbopack)
    npm run build         Production build + type-check
    npm run start         Serve a production build
    npm run lint          ESLint
    npm run test          Run the vitest suite once
    npm run test:watch    Run vitest in watch mode

## Layout

    src/app/              Next.js App Router pages (/, /chat)
    src/components/chat/   Chat screen: message list, composer, citations, SQL/chart viewers
    src/components/office/ Office screen: 2D graphic and 3D (react-three-fiber) agent status view
    src/components/ui/    Shared primitives (button, card, tabs, ...)
    src/lib/               API client, auth, chat state reducer, shared types

## WebGL fallback

The office screen's 3D view needs WebGL (`src/lib/webgl.ts`). If it's
unavailable, the 3D toggle is disabled and the screen falls back to the 2D
view automatically.
