# Jump AI - Financial Advisor Assistant

An AI-powered assistant for financial advisors that integrates with Gmail, Google Calendar, and HubSpot CRM to provide intelligent automation and insights.

## Features

- **Gmail Integration**: Read and send emails, search through email history
- **Google Calendar Integration**: Schedule meetings, find available time slots
- **HubSpot CRM Integration**: Manage contacts, add notes, create new contacts
- **AI-Powered Chat Interface**: Natural language queries and commands
- **RAG (Retrieval Augmented Generation)**: Search across emails and contact data
- **Tool Calling**: AI can take actions like sending emails, scheduling meetings
- **Ongoing Instructions**: Set up automated behaviors triggered by events
- **Real-time Webhooks**: Respond to new emails, calendar events, and CRM changes

## Quick Start

### Prerequisites

1. **Google OAuth App**: Create a Google Cloud Project with Gmail and Calendar APIs
2. **HubSpot OAuth App**: Create a HubSpot developer app
3. **OpenAI API Key**: Get an API key from OpenAI
4. **PostgreSQL with pgvector**: Database with vector search capabilities

### Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
# Database
DATABASE_URL=postgresql://username:password@localhost/jump_ai
REDIS_URL=redis://localhost:6379

# Google OAuth
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# HubSpot OAuth
HUBSPOT_CLIENT_ID=your_hubspot_client_id
HUBSPOT_CLIENT_SECRET=your_hubspot_client_secret

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# App Settings
SECRET_KEY=your_secret_key_for_jwt
FRONTEND_URL=http://localhost:3000
BACKEND_URL=http://localhost:8000
```

### Running with Docker

```bash
# Build and start all services
docker-compose up --build

# The app will be available at:
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
```

### Running Locally

#### Backend
```bash
# Install dependencies
pip install -r requirements.txt

# Run the backend
uvicorn backend.main:app --reload --port 8000
```

#### Frontend
```bash
cd frontend

# Install dependencies
npm install

# Run the frontend
npm run dev
```

## OAuth Setup

### Google OAuth Configuration

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Gmail API and Calendar API
4. Create OAuth 2.0 credentials
5. Add authorized redirect URI: `http://localhost:8000/api/auth/google/callback`
6. Add test user: `webshookeng@gmail.com`

### HubSpot OAuth Configuration

1. Go to [HubSpot Developer Portal](https://developers.hubspot.com/)
2. Create a new app
3. Configure OAuth with scopes: `contacts`, `oauth`, `timeline`
4. Set redirect URI: `http://localhost:8000/api/auth/hubspot/callback`

## Usage

1. **Authentication**: Sign in with Google OAuth
2. **Connect HubSpot**: Link your HubSpot account
3. **Initial Data Import**: Import emails and contacts
4. **Start Chatting**: Ask questions or request actions

### Example Queries

- "Who mentioned their kid plays baseball?"
- "Why did Greg want to sell AAPL stock?"
- "Schedule a meeting with Sara Smith"
- "Create a contact for john@example.com"
- "Send a thank you email to recent contacts"

### Setting Ongoing Instructions

- "When someone emails me that is not in HubSpot, create a contact"
- "When I create a contact in HubSpot, send them a thank you email"
- "When I add a calendar event, email the attendees"

## API Endpoints

### Authentication
- `GET /api/auth/google` - Initiate Google OAuth
- `GET /api/auth/hubspot` - Initiate HubSpot OAuth
- `GET /api/auth/me` - Get current user info

### Chat
- `POST /api/chat/message` - Send message to AI agent
- `GET /api/conversations` - Get user conversations

### Integrations
- `POST /api/integrations/sync` - Sync data from APIs
- `GET /api/integrations/status` - Get integration status
- `POST /api/integrations/instructions` - Create ongoing instruction

### Webhooks
- `POST /api/webhooks/gmail` - Gmail webhook endpoint
- `POST /api/webhooks/calendar` - Calendar webhook endpoint
- `POST /api/webhooks/hubspot` - HubSpot webhook endpoint

## Deployment

### Render (Recommended)

1. Connect your GitHub repository to Render
2. Use the provided `render.yaml` configuration
3. Set environment variables in Render dashboard
4. Deploy both backend and frontend services

### Manual Deployment

1. Set up PostgreSQL with pgvector extension
2. Set up Redis instance
3. Deploy backend with environment variables
4. Deploy frontend with API URL configuration

## Architecture

- **Backend**: FastAPI with async SQLAlchemy
- **Database**: PostgreSQL with pgvector for vector search
- **Frontend**: Next.js with TypeScript and Tailwind CSS
- **AI**: OpenAI GPT-4 with function calling
- **Vector Search**: Sentence Transformers + pgvector
- **Authentication**: OAuth 2.0 with JWT tokens

## Security

- OAuth 2.0 for secure API access
- JWT tokens for session management
- Environment-based secrets management
- CORS configuration for frontend-backend communication

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is created for the Jump AI competition and follows the competition guidelines.