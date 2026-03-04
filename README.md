# AI Integration Platform

A production-ready enterprise integration platform with AI-powered code generation, RAG (Retrieval-Augmented Generation) using Oracle 23c vector store, task scheduling with Celery Beat, and comprehensive workflow execution monitoring.

## Features

### Core Capabilities
- **AI-Powered Code Generation**: Use Claude to automatically generate transformation code
- **RAG with Vector Search**: Store and search documentation using Oracle 23c VECTOR types
- **Workflow Automation**: Execute data integrations between various systems
- **Task Scheduling**: Schedule recurring integrations with Celery Beat
- **Document Processing**: Upload PDFs and URLs for AI context enhancement
- **Real-time Monitoring**: Track execution status and logs

### Supported Connectors
- Primavera Unifier (Oracle capital planning)
- Primavera P6 EPPM (project scheduling)
- Salesforce CRM
- ServiceNow ITSM
- Atlassian Jira
- Generic REST APIs

## Architecture

### Technology Stack
- **Backend**: FastAPI (Python 3.11)
- **Database**: Oracle Database 23c with Vector Search
- **Task Queue**: Celery with Redis broker
- **Frontend**: React 18 with TypeScript and TailwindCSS
- **AI**: Anthropic Claude (Opus 4.5)
- **Containerization**: Docker & Docker Compose

### Components
1. **FastAPI Backend** - REST API server
2. **Celery Workers** - Async task execution
3. **Celery Beat** - Scheduled task management
4. **Flower** - Celery monitoring dashboard
5. **Oracle 23c** - Primary database with vector search
6. **Redis** - Message broker and cache
7. **React Frontend** - Modern web interface

## Quick Start

### Prerequisites
- Docker Desktop installed
- Anthropic API key
- At least 8GB RAM available
- 20GB disk space

### Installation

1. **Clone the repository**
```bash
cd /Users/cpalanis/Documents/Development/ai-integration
```

2. **Create environment file**
```bash
cp .env.example .env
```

3. **Edit .env and add your Anthropic API key**
```bash
# Required: Add your Anthropic API key
ANTHROPIC_API_KEY=your-api-key-here

# Generate secure keys
SECRET_KEY=$(openssl rand -hex 32)
ENCRYPTION_KEY=$(openssl rand -base64 32)
```

4. **Start the platform**
```bash
docker-compose up -d
```

5. **Wait for Oracle initialization** (first time only, ~5-10 minutes)
```bash
docker-compose logs -f oracle
# Wait for "DATABASE IS READY TO USE!"
```

6. **Initialize database schema**
```bash
docker exec -it ai-integration-oracle sqlplus system/YourStrongPassword123@FREEPDB1 @/docker-entrypoint-initdb.d/schema.sql
docker exec -it ai-integration-oracle sqlplus system/YourStrongPassword123@FREEPDB1 @/docker-entrypoint-initdb.d/init_data.sql
```

7. **Access the application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Flower (Celery Monitor): http://localhost:5555

## Usage Guide

### 1. Create Connectors
Navigate to the integrations page and click "Create Integration". First, you'll need connectors configured for your source and target systems.

### 2. Build Integration
1. Select source and target connectors
2. Give your integration a name and description
3. Click "Create & Configure"

### 3. Configure Transformation
1. Use the AI Assistant to generate transformation code
2. Describe your data mapping requirements
3. Review and edit the generated Python code
4. Save the transformation

### 4. Execute Integration
- **Manual Execution**: Click "Run" on any integration
- **Scheduled Execution**: Create a schedule with cron or interval
- **Monitor Progress**: View execution status in real-time

### 5. Upload Documentation
Upload API documentation, user guides, or reference materials to enhance AI code generation with relevant context via RAG.

## API Endpoints

### Integrations
- `GET /api/v1/integrations` - List all integrations
- `POST /api/v1/integrations` - Create new integration
- `GET /api/v1/integrations/{id}` - Get integration details
- `PUT /api/v1/integrations/{id}` - Update integration
- `DELETE /api/v1/integrations/{id}` - Delete integration

### Workflows
- `POST /api/v1/workflows/execute` - Execute workflow
- `GET /api/v1/workflows` - List executions
- `POST /api/v1/workflows/{id}/cancel` - Cancel execution

### Schedules
- `GET /api/v1/schedules` - List schedules
- `POST /api/v1/schedules` - Create schedule
- `POST /api/v1/schedules/{id}/toggle` - Enable/disable schedule
- `POST /api/v1/schedules/{id}/run-now` - Trigger immediately

### Documents
- `POST /api/v1/documents/upload` - Upload document
- `POST /api/v1/documents/from-url` - Add from URL
- `POST /api/v1/documents/search` - Vector similarity search

See full API documentation at http://localhost:8000/docs

## Configuration

### Connector Configuration
Each connector requires:
- **Base URL**: API endpoint URL
- **Auth Type**: basic, bearer, oauth2, api_key, or session
- **Credentials**: Authentication credentials (encrypted)

### Schedule Configuration
**Cron Schedule** (recommended):
```
# Format: minute hour day month weekday
0 0 * * *     # Daily at midnight
0 */6 * * *   # Every 6 hours
0 9 * * 1-5   # Weekdays at 9am
```

**Interval Schedule**:
- Specify interval in seconds (minimum 60)

## Development

### Backend Development
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

### Database Migrations
```bash
# Connect to Oracle
docker exec -it ai-integration-oracle sqlplus system/YourStrongPassword123@FREEPDB1

# Run migrations
@/path/to/migration.sql
```

## Monitoring

### Celery Tasks (Flower)
Access http://localhost:5555 to monitor:
- Active workers
- Task status
- Success/failure rates
- Task history

### Application Logs
```bash
# Backend logs
docker-compose logs -f backend

# Worker logs
docker-compose logs -f celery-worker

# All logs
docker-compose logs -f
```

### Database Monitoring
```sql
-- View execution statistics
SELECT * FROM v_integration_stats;

-- View connector usage
SELECT * FROM v_connector_usage;

-- View document processing status
SELECT * FROM v_document_stats;
```

## Troubleshooting

### Oracle Connection Issues
```bash
# Check Oracle status
docker exec ai-integration-oracle ps -ef | grep ora_

# Check Oracle listener
docker exec ai-integration-oracle lsnrctl status

# Restart Oracle
docker-compose restart oracle
```

### Celery Worker Issues
```bash
# Check worker status
docker exec ai-integration-worker celery -A app.workers.celery_app inspect active

# Restart workers
docker-compose restart celery-worker celery-beat
```

### Clear Redis Cache
```bash
docker exec ai-integration-redis redis-cli FLUSHALL
```

## Production Deployment

### Security Checklist
- [ ] Change all default passwords
- [ ] Generate secure SECRET_KEY and ENCRYPTION_KEY
- [ ] Configure HTTPS/SSL certificates
- [ ] Set up firewall rules
- [ ] Enable Oracle Advanced Security
- [ ] Configure backup strategy
- [ ] Set up monitoring and alerting
- [ ] Review and update CORS_ORIGINS

### Performance Tuning
- Adjust Oracle connection pool size
- Configure Celery worker concurrency
- Enable Redis persistence
- Set up database indexes
- Configure CDN for frontend

### Backup Strategy
```bash
# Backup Oracle database
docker exec ai-integration-oracle expdp system/password directory=backup dumpfile=backup.dmp

# Backup Redis
docker exec ai-integration-redis redis-cli BGSAVE
```

## Contributing

Contributions are welcome! Please follow these guidelines:
1. Fork the repository
2. Create a feature branch
3. Write tests for new features
4. Submit a pull request

## License

Copyright (c) 2024. All rights reserved.

## Support

For questions or issues:
- Check documentation at http://localhost:8000/docs
- Review logs: `docker-compose logs`
- Open an issue on the repository

## Acknowledgments

- Built with Claude (Anthropic)
- Oracle Database 23c for vector search
- FastAPI framework
- React and TailwindCSS
- Celery distributed task queue
