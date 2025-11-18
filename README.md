# Automated Podcast to Video Pipeline

An end-to-end system for converting podcast audio into engaging YouTube videos and TikTok clips with automated visualizations, audiograms, highlight detection, and multi-format publishing.

## Features

### Core Capabilities

- **Audio-to-Video Conversion**: Transform podcast episodes into professional videos with waveform visualizations, audiograms, and dynamic text display
- **Automatic Transcription**: Full episode transcription with word-level timestamps and speaker detection
- **Highlight Detection**: AI-powered identification of viral moments, key quotes, and emotional peaks
- **Multi-Format Output**: Generate videos for YouTube (landscape), TikTok/Shorts (portrait), and Instagram (square)
- **Automated Publishing**: Schedule and publish directly to YouTube, TikTok, and other platforms

### Video Generation

- Waveform visualizations (multiple styles)
- Audiogram generation
- Speaker photo display
- Dynamic captions
- Progress indicators
- Custom branding and templates

### Highlight Detection

- Emotion analysis in speech
- Laughter detection
- Key quote identification
- Topic shift detection
- Energy level analysis
- Viral moment scoring

## Tech Stack

### Backend
- **FastAPI** - Async Python web framework
- **PostgreSQL** - Primary database
- **Redis** - Caching and task queue
- **Celery** - Background task processing
- **SQLAlchemy** - ORM
- **Faster-Whisper** - Speech-to-text transcription
- **MoviePy** - Video generation
- **librosa** - Audio analysis

### Frontend
- **React 18** - UI framework
- **TypeScript** - Type safety
- **TailwindCSS** - Styling
- **React Query** - Server state management
- **Zustand** - Client state management
- **React Router** - Navigation

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Node.js 20+ (for local frontend development)
- Python 3.11+ (for local backend development)
- FFmpeg

### Quick Start with Docker

1. Clone the repository:
   ```bash
   git clone https://github.com/your-repo/Automated-Podcast-to-Video-Pipeline.git
   cd Automated-Podcast-to-Video-Pipeline
   ```

2. Copy environment file:
   ```bash
   cp backend/.env.example backend/.env
   ```

3. Start all services:
   ```bash
   docker-compose up -d
   ```

4. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Local Development

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start PostgreSQL and Redis (or use Docker)
docker-compose up -d db redis

# Run the API
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── endpoints/     # API route handlers
│   │   ├── models/            # SQLAlchemy models
│   │   ├── schemas/           # Pydantic schemas
│   │   ├── services/          # Business logic
│   │   ├── config.py          # Configuration
│   │   ├── database.py        # Database setup
│   │   └── main.py           # FastAPI application
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── pages/            # Page components
│   │   ├── lib/              # API client
│   │   └── stores/           # State management
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get token
- `GET /api/auth/me` - Get current user

### Podcasts
- `GET /api/podcasts` - List podcasts
- `POST /api/podcasts/from-rss` - Create from RSS feed
- `POST /api/podcasts/{id}/sync` - Sync episodes from RSS

### Episodes
- `GET /api/episodes` - List episodes
- `POST /api/episodes/{id}/process` - Start processing
- `GET /api/episodes/{id}/status` - Get processing status

### Transcriptions
- `GET /api/transcriptions/episode/{id}` - Get transcription
- `GET /api/transcriptions/episode/{id}/chapters` - Get chapters
- `GET /api/transcriptions/episode/{id}/export` - Export (txt, srt, vtt)

### Highlights
- `GET /api/highlights/episode/{id}` - List highlights
- `PATCH /api/highlights/{id}` - Update/approve highlight
- `POST /api/highlights/{id}/generate-clip` - Generate clip

### Videos
- `POST /api/videos/generate` - Generate video
- `GET /api/videos/{id}/status` - Get render status
- `GET /api/videos/{id}/download` - Download video

### Clips
- `GET /api/clips` - List clips
- `POST /api/clips` - Create clip
- `POST /api/clips/batch` - Batch generate from highlights

### Publishing
- `POST /api/publishing/schedule` - Schedule publication
- `POST /api/publishing/publish-now` - Publish immediately
- `GET /api/publishing` - List jobs

## Configuration

Key environment variables:

```env
# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/podcast_pipeline

# Redis
REDIS_URL=redis://localhost:6379/0

# Transcription
WHISPER_MODEL=base  # tiny, base, small, medium, large
USE_FASTER_WHISPER=true

# Video rendering
FFMPEG_PATH=ffmpeg
MAX_CONCURRENT_RENDERS=2

# Platform APIs (optional)
YOUTUBE_CLIENT_ID=
YOUTUBE_CLIENT_SECRET=
TIKTOK_CLIENT_KEY=
TIKTOK_CLIENT_SECRET=
```

## Processing Pipeline

1. **Audio Download**: Fetch episode audio from RSS feed or uploaded file
2. **Transcription**: Generate word-level transcription with Whisper
3. **Analysis**: Detect chapters, keywords, and topics
4. **Highlight Detection**: Identify viral moments and key quotes
5. **Video Generation**: Render videos with visualizations
6. **Publishing**: Distribute to connected platforms

## Cost Estimates

| Item | Monthly Cost |
|------|-------------|
| Transcription API | $30-80 |
| Video rendering (cloud) | $50-150 |
| Storage | $30-80 |
| VPS hosting | $30-60 |
| Platform APIs | $0-20 |
| **Total** | **$140-390** |

Per-episode cost: $1-5 depending on length

## Roadmap

- [ ] Advanced speaker diarization
- [ ] Custom waveform styles
- [ ] B-roll suggestion engine
- [ ] A/B thumbnail testing
- [ ] Analytics dashboard
- [ ] Team collaboration
- [ ] Webhook integrations

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - see LICENSE file for details
