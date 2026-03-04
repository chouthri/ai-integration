# AI Integration Platform - Project Structure

## Complete File Tree

```
/Users/cpalanis/Documents/Development/ai-integration/
├── README.md                           # Main documentation
├── PROJECT_STRUCTURE.md                # This file
├── .env.example                        # Environment variables template
├── .gitignore                          # Git ignore rules
├── docker-compose.yml                  # Docker orchestration
│
├── backend/                            # FastAPI Backend
│   ├── Dockerfile                      # Backend container configuration
│   ├── .dockerignore                   # Docker ignore rules
│   ├── requirements.txt                # Python dependencies
│   │
│   └── app/                            # Application code
│       ├── __init__.py                 # Package initialization
│       ├── main.py                     # FastAPI application entry point
│       ├── config.py                   # Pydantic settings configuration
│       ├── database.py                 # Oracle connection management
│       │
│       ├── api/                        # REST API endpoints
│       │   ├── __init__.py
│       │   ├── integrations.py         # Integration CRUD operations
│       │   ├── connectors.py           # Connector management
│       │   ├── workflows.py            # Workflow execution
│       │   ├── schedules.py            # Schedule management
│       │   ├── documents.py            # Document processing
│       │   └── logs.py                 # Transaction logs
│       │
│       ├── connectors/                 # Connector implementations
│       │   ├── __init__.py
│       │   ├── base.py                 # BaseConnector abstract class
│       │   ├── registry.py             # Available connectors registry
│       │   ├── primavera_unifier.py    # Unifier connector
│       │   └── primavera_p6.py         # P6 EPPM connector
│       │
│       ├── services/                   # Business logic services
│       │   ├── __init__.py
│       │   ├── ai_code_generator.py    # Claude AI code generation
│       │   ├── document_processor.py   # PDF/URL text extraction
│       │   ├── vector_store.py         # Oracle vector operations
│       │   ├── scheduler.py            # Celery Beat schedule management
│       │   ├── transaction_logger.py   # Logging service
│       │   ├── connector_manager.py    # Connector instantiation
│       │   └── encryption.py           # Credential encryption
│       │
│       └── workers/                    # Celery async tasks
│           ├── __init__.py
│           ├── celery_app.py           # Celery configuration
│           ├── workflow_executor.py    # Workflow execution tasks
│           └── document_processor.py   # Document processing tasks
│
├── frontend/                           # React Frontend
│   ├── Dockerfile                      # Frontend container configuration
│   ├── nginx.conf                      # Nginx web server configuration
│   ├── package.json                    # Node.js dependencies
│   ├── tsconfig.json                   # TypeScript configuration
│   ├── tsconfig.node.json              # TypeScript config for Vite
│   ├── vite.config.ts                  # Vite build configuration
│   ├── tailwind.config.js              # TailwindCSS configuration
│   ├── postcss.config.js               # PostCSS configuration
│   ├── index.html                      # HTML entry point
│   │
│   └── src/                            # Source code
│       ├── main.tsx                    # React application entry
│       ├── App.tsx                     # Main app component with routing
│       ├── index.css                   # Global styles with Tailwind
│       │
│       ├── types/                      # TypeScript type definitions
│       │   └── index.ts                # All type interfaces
│       │
│       ├── services/                   # API service layer
│       │   └── api.ts                  # Axios API client
│       │
│       ├── pages/                      # Page components
│       │   ├── IntegrationsList.tsx    # Main integrations page
│       │   ├── CreateIntegration.tsx   # Create integration form
│       │   ├── ConfigureWorkflow.tsx   # Workflow configuration
│       │   ├── ScheduleManager.tsx     # Schedule management
│       │   ├── DocumentManager.tsx     # Document upload/management
│       │   └── ExecutionMonitor.tsx    # Execution tracking
│       │
│       └── components/                 # Reusable components
│           ├── ConnectorGrid.tsx       # Connector selection grid
│           ├── ObjectSelector.tsx      # Object picker component
│           ├── AIChatInterface.tsx     # AI assistant chat UI
│           ├── CodeEditor.tsx          # Monaco code editor wrapper
│           ├── DocumentUpload.tsx      # File/URL upload modal
│           ├── ScheduleForm.tsx        # Schedule creation form
│           └── ExecutionControl.tsx    # Execute/Cancel/Retry buttons
│
└── database/                           # Database schemas
    ├── schema.sql                      # Complete Oracle schema with vectors
    └── init_data.sql                   # Sample seed data
```

## Key Components Description

### Backend (`backend/app/`)

#### Core Files
- **main.py**: FastAPI application with all routers, CORS, error handling
- **config.py**: Pydantic settings from environment variables
- **database.py**: Oracle connection pool and query execution helpers

#### API Endpoints (`api/`)
- **integrations.py**: CRUD operations for integrations
- **connectors.py**: Connector management, test connection, get objects
- **workflows.py**: Execute workflows, cancel, retry, view logs
- **schedules.py**: Create/manage schedules, trigger manually
- **documents.py**: Upload documents, process with RAG
- **logs.py**: View transaction logs and statistics

#### Connectors (`connectors/`)
- **base.py**: Abstract BaseConnector class with auth, HTTP methods
- **registry.py**: Available connector types and metadata
- **primavera_unifier.py**: Full Unifier API implementation
- **primavera_p6.py**: Full P6 REST API implementation

#### Services (`services/`)
- **ai_code_generator.py**: Claude integration for code generation, RAG
- **vector_store.py**: Oracle vector operations, similarity search
- **document_processor.py**: PDF/URL text extraction and chunking
- **scheduler.py**: Register/unregister Celery Beat schedules
- **transaction_logger.py**: Log workflow execution events
- **encryption.py**: Encrypt/decrypt connector credentials

#### Workers (`workers/`)
- **celery_app.py**: Celery configuration and beat schedule
- **workflow_executor.py**: Execute workflow integration tasks
- **document_processor.py**: Process documents asynchronously

### Frontend (`frontend/src/`)

#### Core Files
- **main.tsx**: React DOM render
- **App.tsx**: Router configuration and navigation
- **index.css**: Global styles with Tailwind directives

#### Type Definitions (`types/`)
- **index.ts**: All TypeScript interfaces for data models

#### API Layer (`services/`)
- **api.ts**: Axios client with all API service methods

#### Pages (`pages/`)
- **IntegrationsList.tsx**: Browse, filter, execute integrations
- **CreateIntegration.tsx**: Create new integration wizard
- **ConfigureWorkflow.tsx**: Edit transformation code with AI
- **ExecutionMonitor.tsx**: Real-time execution tracking
- **ScheduleManager.tsx**: Create/manage recurring schedules
- **DocumentManager.tsx**: Upload/manage documentation for RAG

#### Components (`components/`)
- **ConnectorGrid.tsx**: Grid view of connectors
- **CodeEditor.tsx**: Monaco editor for Python code
- **AIChatInterface.tsx**: Chat with Claude for code generation
- **DocumentUpload.tsx**: Drag-and-drop file upload
- **ScheduleForm.tsx**: Cron/interval schedule creator
- **ExecutionControl.tsx**: Execute/Cancel/Retry buttons

### Database (`database/`)

#### Schema (`schema.sql`)
- Tables: connectors, integrations, workflow_executions, schedules, documents, document_chunks, transaction_logs
- Vector index on document_chunks for similarity search
- Views for statistics and monitoring
- Triggers for automatic timestamp updates
- Procedures for cleanup and archiving

#### Sample Data (`init_data.sql`)
- Sample connectors for Unifier, P6, Salesforce, ServiceNow
- Sample integration with transformation code
- Sample schedule
- Sample document records

## Technology Stack

### Backend
- **FastAPI**: Modern async Python web framework
- **oracledb**: Oracle Database 23c Python driver
- **Celery**: Distributed task queue
- **Redis**: Message broker and cache
- **Anthropic**: Claude AI API
- **httpx**: Async HTTP client
- **cryptography**: Credential encryption
- **PyPDF2**: PDF text extraction
- **BeautifulSoup4**: HTML parsing

### Frontend
- **React 18**: UI framework
- **TypeScript**: Type-safe JavaScript
- **Vite**: Build tool
- **React Router**: Client-side routing
- **TailwindCSS**: Utility-first CSS
- **Axios**: HTTP client
- **Monaco Editor**: Code editor
- **Lucide React**: Icon library
- **react-dropzone**: File upload

### Database
- **Oracle 23c**: RDBMS with vector search
- **VECTOR type**: Native vector embeddings
- **VECTOR_DISTANCE**: Cosine similarity search

### Infrastructure
- **Docker**: Containerization
- **Docker Compose**: Multi-container orchestration
- **Nginx**: Web server for frontend

## Environment Variables

All configuration is managed through environment variables defined in `.env`:

- **ORACLE_USER/PASSWORD/DSN**: Database connection
- **ANTHROPIC_API_KEY**: Claude API access
- **CELERY_BROKER_URL**: Redis for Celery
- **SECRET_KEY**: Application secret
- **ENCRYPTION_KEY**: Credential encryption key

## Running the Application

### Development
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Access services
Frontend: http://localhost:3000
Backend API: http://localhost:8000
API Docs: http://localhost:8000/docs
Flower: http://localhost:5555
```

### Production Deployment
1. Update all secrets in `.env`
2. Configure SSL/TLS certificates
3. Set up reverse proxy
4. Enable database backups
5. Configure monitoring

## API Documentation

Full interactive API documentation is available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Next Steps

1. Configure connectors for your systems
2. Upload API documentation for better AI code generation
3. Create your first integration
4. Schedule recurring workflows
5. Monitor execution statistics

For more information, see README.md
